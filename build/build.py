#!/usr/bin/env python3
"""Builds the static, search-friendly site for the five Penn State papers.

Input:  papers/<slug>/{index.html, articles.json}, site.json
Output: _site/  (hub page, one folder per paper, one page per article,
        RSS feeds, sitemap.xml, news-sitemap.xml, robots.txt, share images)
"""
import html, json, os, re, sys, shutil, datetime as dt
from pathlib import Path
from email.utils import format_datetime
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
FONTS = ROOT / "build" / "fonts"
ET = ZoneInfo("America/New_York")
SITE = json.loads((ROOT / "site.json").read_text())
BASE = os.environ.get("SITE_BASE_URL", SITE["base_url"]).rstrip("/")          # e.g. https://happyvalleypress.github.io
PATH = SITE.get("base_path", "").rstrip("/")  # e.g. "" or "/repo-name"
NET = SITE["network_name"]
sys.path.insert(0, str(ROOT / "build"))
import brands, ig_order, photos as photolib
PINS = json.loads((ROOT / "photos.json").read_text()) if (ROOT / "photos.json").exists() else {}
e = lambda s: html.escape(str(s if s is not None else ""), quote=True)


def url(p=""):
    return f"{BASE}{PATH}/{p}".rstrip("/") + ("/" if not p or p.endswith("/") else "")


def pub_time(a):
    d = dt.date.fromisoformat(a["date"])
    return dt.datetime(d.year, d.month, d.day, 7, 0, tzinfo=ET)


def plain(a):
    return [p[3:] if p.startswith("## ") else p for p in a.get("body", [])]


def is_sponsored(a):
    return bool(a.get("sponsored"))


# ---------- photos ----------
def load_photo(path):
    try:
        from PIL import Image
        return Image.open(path).convert("RGB") if path and Path(path).exists() else None
    except Exception:
        return None


def attach_photo(p, a, dest_dir, history):
    """Finds an openly licensed photo for an article, saves photo.jpg + card.jpg next to it and
    returns (local path, public metadata) or (None, None)."""
    try:
        info = (photolib.resolve(a, p, PINS, set()) if a["id"] == "_house"
                else photolib.pick(a, p, PINS, history))
    except Exception as err:
        print(f"photo lookup failed for {a.get('id')}: {err}")
        info = None
    dest = dest_dir / "photo.jpg"
    for _ in range(3):  # a failed download (Commons rate limits) moves on to the next best photo
        if not info:
            return None, None
        if photolib.download(info, dest):
            break
        if a["id"] == "_house":
            return None, None
        history = {**history, info["file"]: [a["date"]]}
        info = photolib.pick(a, p, PINS, history)
    else:
        return None, None
    from PIL import Image
    im = Image.open(dest)
    card = im.copy(); card.thumbnail((720, 720)); card.save(dest_dir / "card.jpg", "JPEG", quality=80, progressive=True)
    meta = {"src": f'{a["id"]}/photo.jpg', "card": f'{a["id"]}/card.jpg', "w": im.width, "h": im.height,
            "alt": info.get("alt") or info.get("description") or a.get("headline", ""),
            "caption": info.get("caption") or "",
            "author": info["author"], "license": info["license"], "license_url": info.get("license_url", ""),
            "page": info["page"], "file": info["file"], "source": "Wikimedia Commons"}
    return dest, meta


def credit_html(ph):
    lic = (f'<a href="{e(ph["license_url"])}" rel="license noopener" target="_blank">{e(ph["license"])}</a>'
           if ph.get("license_url") else e(ph["license"]))
    return (f'Photo: {e(ph["author"])} / <a href="{e(ph["page"])}" target="_blank" rel="noopener">{e(ph.get("source", "Wikimedia Commons"))}</a>'
            f', {lic}')


# ---------- page assembly ----------
def head_block(title, desc, canonical, image, kind="website", article=None, paper=None, feed=None):
    t = [f'<link rel="canonical" href="{e(canonical)}">',
         f'<meta name="description" content="{e(desc)}">',
         '<meta name="robots" content="index, follow, max-image-preview:large">',
         f'<meta property="og:type" content="{kind}">',
         f'<meta property="og:title" content="{e(title)}">',
         f'<meta property="og:description" content="{e(desc)}">',
         f'<meta property="og:url" content="{e(canonical)}">',
         f'<meta property="og:site_name" content="{e(paper["name"] if paper else NET)}">',
         f'<meta property="og:image" content="{e(image)}">',
         '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">',
         '<meta name="twitter:card" content="summary_large_image">',
         f'<meta name="twitter:title" content="{e(title)}">',
         f'<meta name="twitter:description" content="{e(desc)}">',
         f'<meta name="twitter:image" content="{e(image)}">']
    if feed:
        t.append(f'<link rel="alternate" type="application/rss+xml" title="{e(paper["name"] if paper else NET)}" href="{e(feed)}">')
    if article:
        a = article
        t.append(f'<meta property="article:published_time" content="{pub_time(a).isoformat()}">')
        t.append(f'<meta property="article:section" content="{e(a.get("section"))}">')
        ld = {"@context": "https://schema.org", "@type": "NewsArticle",
              "headline": a["headline"][:110], "description": a.get("dek", ""),
              "datePublished": pub_time(a).isoformat(),
              "dateModified": a.get("updated", pub_time(a).isoformat()),
              "image": [image], "mainEntityOfPage": canonical,
              "articleSection": a.get("section"),
              "author": [{"@type": "Person", "name": a.get("byline", "")}],
              "publisher": {"@type": "Organization", "name": paper["name"],
                            "logo": {"@type": "ImageObject", "url": url(f'{paper["slug"]}/og.jpg')}}}
        t.append('<script type="application/ld+json">' + json.dumps(ld).replace("</", "<\\/") + "</script>")
    elif paper:
        ld = {"@context": "https://schema.org", "@type": "NewsMediaOrganization", "name": paper["name"],
              "url": url(paper["slug"] + "/"), "description": paper["tagline"],
              "parentOrganization": {"@type": "Organization", "name": NET, "url": url()}}
        t.append('<script type="application/ld+json">' + json.dumps(ld).replace("</", "<\\/") + "</script>")
    return "\n".join(t)


def static_article(a, paper):
    out = [f'<div class="wrap page"><article>',
           f'<p class="crumb"><a href="{e(url(paper["slug"] + "/"))}">{e(paper["name"])}</a> / {e(a.get("section"))}</p>']
    if is_sponsored(a):
        out.append('<p><strong>From the publisher (sponsored)</strong></p>')
    out += [f'<h1>{e(a["headline"])}</h1>', f'<p class="dek">{e(a.get("dek"))}</p>',
            f'<p class="meta">By {e(a.get("byline"))} · {pub_time(a):%B %-d, %Y}</p>']
    if a.get("photo"):
        ph = a["photo"]
        out.append(f'<figure><img src="{e(ph["src"])}" alt="{e(ph["alt"])}" width="{ph["w"]}" height="{ph["h"]}" style="max-width:100%;height:auto">'
                   f'<figcaption>{e(ph.get("caption"))} {credit_html(ph)}</figcaption></figure>')
    for p in a.get("body", []):
        out.append(f"<h2>{e(p[3:])}</h2>" if p.startswith("## ") else f"<p>{e(p)}</p>")
    if a.get("sources"):
        out.append("<h2>Sources</h2><ol>" + "".join(
            f'<li><a href="{e(s.get("url"))}">{e(s.get("name"))}</a></li>' for s in a["sources"]) + "</ol>")
    out.append("</article></div>")
    return "\n".join(out)


def static_list(arts, paper):
    rows = "".join(f'<li><a href="{e(url(paper["slug"] + "/" + a["id"] + "/"))}">{e(a["headline"])}</a> '
                   f'<small>{e(a["date"])} · {e(a.get("section"))}</small><p>{e(a.get("dek"))}</p></li>' for a in arts)
    return f'<div class="wrap page"><h1>{e(paper["name"])}</h1><p>{e(paper["tagline"])}</p><ol>{rows}</ol></div>'


def signup(dark=False):
    act = SITE.get("newsletter_action")
    if not act:
        return ""
    return (f'<form class="nl" action="{e(act)}" method="post" target="_blank" style="display:flex;flex-wrap:wrap;gap:8px;justify-content:center;align-items:center;margin:6px 0 10px;font:inherit">'
            '<label for="nl-email" style="font:inherit;font-weight:600">Get the morning stories by email, free:</label>'
            '<input id="nl-email" type="email" name="email" required placeholder="you@psu.edu" style="font:inherit;padding:9px 12px;border:1px solid currentColor;border-radius:2px;min-width:220px;background:transparent;color:inherit">'
            '<button type="submit" style="font:inherit;font-weight:700;padding:9px 18px;border:1px solid currentColor;border-radius:2px;background:currentColor;color:inherit;cursor:pointer"><span style="filter:invert(1)">Subscribe</span></button></form>')


PUBLISHER_NOTE = ('<div class="pubnote" style="text-align:center;font-size:14px;line-height:1.5;padding:14px 16px;'
                  'background:#00000010">{signup}Part of <a href="{hub}">{net}</a>, an independent publisher. '
                  '<a href="{hub}about/">About the publisher</a> · <a href="{feed}">RSS</a></div>')


def render(paper, template, title, head, app_html, article_id=None, ids=()):
    h = template
    h = re.sub(r"<title>.*?</title>", f"<title>{e(title)}</title>", h, count=1, flags=re.S)
    h = h.replace('<meta name="viewport" content="width=device-width, initial-scale=1">',
                  '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                  f'<base href="{e(PATH)}/{paper["slug"]}/">\n' + head, 1)
    h = re.sub(r'<div id="app">.*?</div></div>', lambda m: f'<div id="app">{app_html}</div>', h, count=1, flags=re.S)
    # Turn in-page "#article-id" links into real, crawlable article URLs; open the right story on article pages.
    boot = ("<script>"
            + (f"if(!location.hash)history.replaceState(null,'',location.pathname+'#'+{json.dumps(article_id)});" if article_id else "")
            + f"window.__ids=new Set({json.dumps(list(ids))});"
            + "</script>")
    fix = ("<script>(function(){var app=document.getElementById('app');"
           "function fix(){document.querySelectorAll('a[href^=\"#\"]').forEach(function(x){var id=decodeURIComponent(x.getAttribute('href').slice(1));"
           "if(window.__ids.has(id))x.setAttribute('href',id+'/');});}"
           "new MutationObserver(fix).observe(document.body,{childList:true,subtree:true});fix();})();</script>")
    note = PUBLISHER_NOTE.format(signup=signup(), hub=e(url()), net=e(NET), feed=e(url(paper["slug"] + "/feed.xml")))
    h = h.replace("<script>", boot + "\n<script>", 1)
    h = h.replace("</body>", note + fix + "\n</body>", 1)
    return h


def rss(items, title, link, desc, self_url):
    it = []
    for paper, a in items:
        u = url(f'{paper["slug"]}/{a["id"]}/')
        body = "".join(f"<p>{e(p)}</p>" for p in plain(a))
        if a.get("photo"):
            ph = a["photo"]
            body = (f'<figure><img src="{e(url(paper["slug"] + "/" + ph["src"]))}" alt="{e(ph["alt"])}"><figcaption>{credit_html(ph)}</figcaption></figure>' + body)
        t = ("[From the publisher] " if is_sponsored(a) else "") + a["headline"]
        it.append(f"<item><title>{e(t)}</title><link>{e(u)}</link><guid isPermaLink=\"true\">{e(u)}</guid>"
                  f"<pubDate>{format_datetime(pub_time(a))}</pubDate><category>{e(a.get('section'))}</category>"
                  f"<dc:creator>{e(a.get('byline'))}</dc:creator><description>{e(a.get('dek'))}</description>"
                  f"<content:encoded><![CDATA[{body}]]></content:encoded></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:content="http://purl.org/rss/1.0/modules/content/">'
            f"<channel><title>{e(title)}</title><link>{e(link)}</link><description>{e(desc)}</description>"
            f'<language>en-us</language><atom:link href="{e(self_url)}" rel="self" type="application/rss+xml"/>'
            + "".join(it) + "</channel></rss>")


HUB_FONTS = ("https://fonts.googleapis.com/css2?family=Bodoni+Moda:ital,opsz,wght@0,6..96,400..900;1,6..96,400..700"
             "&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;1,6..72,400&family=Barlow+Condensed:wght@600;800"
             "&family=Libre+Caslon+Display&family=Libre+Caslon+Text:wght@400;700&family=Public+Sans:wght@600;700"
             "&family=Fraunces:ital,opsz,wght@0,9..144,800;1,9..144,500&family=Figtree:wght@700;800"
             "&family=DM+Serif+Display:ital@0;1&family=Work+Sans:wght@600&family=Instrument+Serif:ital@0;1"
             "&family=IBM+Plex+Mono:wght@500&display=swap")

HUB_CSS = """
:root{--paper:#f3efe6;--ink:#141414;--mute:#5d574e;--rule:#141414}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--paper);color:var(--ink);font:18px/1.55 Newsreader,Georgia,serif}
a{color:inherit}
img{display:block;max-width:100%}
.w{max-width:1240px;margin:0 auto;padding:0 clamp(16px,4vw,40px)}
.strap{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font:600 12px/1 'Public Sans',sans-serif;letter-spacing:.14em;text-transform:uppercase;padding:14px 0;border-bottom:1px solid var(--rule)}
.mast{text-align:center;padding:26px 0 18px}
.mast a{text-decoration:none}
.mast h1{font:700 clamp(46px,9vw,118px)/.95 'Bodoni Moda',serif;font-optical-sizing:auto;letter-spacing:-.02em;margin:0}
.mast p{font:italic 400 clamp(17px,2.2vw,22px)/1.3 'Bodoni Moda',serif;margin:22px 0 0;color:#2b2722}
.dbl{border-top:3px solid var(--rule);border-bottom:1px solid var(--rule);height:7px}
.stand{display:flex;justify-content:center;gap:clamp(14px,3vw,36px);flex-wrap:wrap;padding:14px 0;border-bottom:1px solid var(--rule)}
.stand a{text-decoration:none;font-size:19px;line-height:1.1}
.stand a:hover{text-decoration:underline}
.n-ledger{font:800 21px 'Barlow Condensed',sans-serif!important;text-transform:uppercase;color:#0b2148}
.n-record{font:400 22px 'Libre Caslon Display',serif!important;color:#5c1426}
.n-notebook{font:italic 500 21px Fraunces,serif!important;color:#1d1a24}
.n-social{font:italic 400 22px 'DM Serif Display',serif!important;color:#2a1240}
.n-lab{font:500 15px 'IBM Plex Mono',monospace!important;letter-spacing:.06em;text-transform:uppercase;color:#0c3b3e}
h2.k{font:600 12px 'Public Sans',sans-serif;letter-spacing:.18em;text-transform:uppercase;margin:34px 0 14px;display:flex;align-items:center;gap:14px}
h2.k:after{content:"";flex:1;border-top:1px solid var(--rule)}
.fronts{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:18px}
.fp{text-decoration:none;display:flex;flex-direction:column;overflow:hidden;position:relative;min-height:100%}
.fp:nth-child(1),.fp:nth-child(2){grid-column:span 3}
.fp:nth-child(n+3){grid-column:span 2}
.fp .ph{position:relative;overflow:hidden}
.fp .ph img{width:100%;height:100%;object-fit:cover}
.fp .sc{align-self:flex-start}
.fp .cr{font:500 10.5px/1.3 'Public Sans',sans-serif;opacity:.75;margin-top:4px}
.fp:hover h3{text-decoration:underline;text-decoration-thickness:2px}
/* Ledger: stadium energy */
.fp.ledger{background:#0b2148;color:#fff}
.fp.ledger .ph{aspect-ratio:16/9;clip-path:polygon(0 0,100% 0,100% 86%,0 100%)}
.fp.ledger .mn{position:absolute;left:16px;top:16px;background:#0b2148;font:800 20px/1 'Barlow Condensed',sans-serif;padding:7px 10px;text-transform:uppercase;z-index:2}
.fp.ledger .mn b{color:#5fb0ff}
.fp.ledger .tx{padding:4px 22px 22px}
.fp.ledger .sc{display:inline-block;background:#5fb0ff;color:#0b2148;font:800 17px/1 'Barlow Condensed',sans-serif;text-transform:uppercase;padding:6px 18px 6px 10px;clip-path:polygon(0 0,100% 0,88% 100%,0 100%)}
.fp.ledger h3{font:800 clamp(28px,3.2vw,40px)/.98 'Barlow Condensed',sans-serif;text-transform:uppercase;margin:12px 0 10px}
.fp.ledger p{font:500 17px/1.5 'Public Sans',sans-serif;color:#c9d6ee;margin:0}
/* Record: broadsheet */
.fp.record{background:#fbf8f1;border:1px solid #1c1a1b;padding:18px;color:#1c1a1b}
.fp.record .mn{font:400 30px/1 'Libre Caslon Display',serif;text-align:center;border-bottom:3px double #1c1a1b;padding-bottom:10px}
.fp.record .dl{display:flex;justify-content:space-between;font:600 10.5px 'Public Sans',sans-serif;letter-spacing:.14em;text-transform:uppercase;border-bottom:1px solid #1c1a1b;padding:6px 0;margin-bottom:14px}
.fp.record .sc{font:700 12px 'Public Sans',sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#5c1426}
.fp.record h3{font:700 clamp(25px,2.6vw,33px)/1.12 'Libre Caslon Text',serif;margin:6px 0 12px}
.fp.record .ph{aspect-ratio:3/2;border:1px solid #1c1a1b}
.fp.record .ph img{filter:saturate(.8) sepia(.08)}
.fp.record .cr{font:italic 400 12px 'Libre Caslon Text',serif}
.fp.record p{font:400 16px/1.5 'Libre Caslon Text',serif;margin:10px 0 0;columns:2 14em;column-gap:22px}
/* Notebook: campus notebook */
.fp.notebook{background:#ffd23f repeating-linear-gradient(transparent 0 31px,#f0bf2a 31px 33px);color:#1d1a24;padding:18px 20px 22px 34px;border-left:0;box-shadow:inset 22px 0 0 -20px #f08a6e}
.fp.notebook .mn{font:800 24px/1 Fraunces,serif}.fp.notebook .mn i{font-weight:500}
.fp.notebook .ph{background:#fffdf7;padding:10px 10px 30px;transform:rotate(-2.2deg);margin:16px 6px 6px;box-shadow:0 6px 14px #5a3c0033;aspect-ratio:auto}
.fp.notebook .ph img{aspect-ratio:4/3}
.fp.notebook .ph:before,.fp.notebook .ph:after{content:"";position:absolute;width:86px;height:24px;background:#fffff0a8;top:-10px;z-index:2}
.fp.notebook .ph:before{left:18px;transform:rotate(-14deg)}.fp.notebook .ph:after{right:18px;transform:rotate(11deg)}
.fp.notebook .cr{position:absolute;bottom:7px;left:12px;right:12px;font:italic 500 11px/1.2 Fraunces,serif;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fp.notebook .sc{display:inline-block;background:#e8432e;color:#fff;font:800 12px/1 Figtree,sans-serif;text-transform:uppercase;letter-spacing:.06em;padding:7px 11px;border-radius:99px;transform:rotate(-3deg);margin-top:8px}
.fp.notebook h3{font:800 clamp(24px,2.4vw,30px)/1.08 Fraunces,serif;margin:10px 0 0}
/* Social: magazine cover */
.fp.social{background:#2a1240;color:#fff;min-height:520px;justify-content:space-between}
.fp.social .ph{position:absolute;inset:0}
.fp.social .ph:after{content:"";position:absolute;inset:0;background:linear-gradient(#2a1240d0,#2a124000 30%,#2a124000 40%,#2a1240f2 78%)}
.fp.social .mn{position:relative;text-align:center;font:400 40px/1 'DM Serif Display',serif;padding:18px 10px 0}
.fp.social .mn i{color:#ffd25a}
.fp.social .tx{position:relative;padding:0 22px 22px}
.fp.social .sc{display:inline-block;background:#e8432e;font:600 11px/1 'Work Sans',sans-serif;letter-spacing:.16em;text-transform:uppercase;padding:7px 11px;border-radius:99px}
.fp.social h3{font:italic 400 clamp(26px,2.5vw,32px)/1.05 'DM Serif Display',serif;margin:10px 0 0}
.fp.social .cr{position:relative;padding:0 22px 10px;text-align:right}
/* Lab: journal figure */
.fp.lab{background:#f3f1ea;background-image:linear-gradient(#e3e0d6 1px,transparent 1px),linear-gradient(90deg,#e3e0d6 1px,transparent 1px);background-size:24px 24px;color:#0f1a1b;padding:18px;border-top:3px solid #0c3b3e}
.fp.lab .mn{font:400 30px/1 'Instrument Serif',serif;color:#0c3b3e;border-bottom:1px solid #0c3b3e;padding-bottom:10px}
.fp.lab .mn i{color:#ff6b2c}
.fp.lab .ph{aspect-ratio:3/2;background:#0c3b3e;margin-top:14px}
.fp.lab .ph img{filter:grayscale(1) contrast(1.15) brightness(1.08);mix-blend-mode:screen;opacity:.92}
.fp.lab .ph b{position:absolute;left:0;bottom:0;background:#ff6b2c;font:500 11px 'IBM Plex Mono',monospace;padding:5px 9px}
.fp.lab .sc{font:500 12px 'IBM Plex Mono',monospace;color:#c4501d;text-transform:uppercase;margin-top:14px;display:block}
.fp.lab h3{font:400 clamp(27px,2.5vw,34px)/1.02 'Instrument Serif',serif;margin:6px 0 0}
.fp.lab .cr{font:500 10px 'IBM Plex Mono',monospace}
/* latest */
.latest{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,360px),1fr));gap:0 34px}
.row{display:grid;grid-template-columns:96px minmax(0,1fr);gap:14px;text-decoration:none;padding:14px 0;border-bottom:1px solid #14141433}
.row img{width:96px;height:72px;object-fit:cover}
.row small{display:block;font:600 11px 'Public Sans',sans-serif;letter-spacing:.12em;text-transform:uppercase;margin-bottom:4px}
.row:hover b{text-decoration:underline}
.row.ledger b{font:800 22px/1.02 'Barlow Condensed',sans-serif;text-transform:uppercase}.row.ledger small{color:#123066}
.row.record b{font:700 19px/1.2 'Libre Caslon Text',serif}.row.record small{color:#5c1426}
.row.notebook b{font:800 19px/1.15 Fraunces,serif}.row.notebook small{color:#c2321f}
.row.social b{font:italic 400 21px/1.1 'DM Serif Display',serif}.row.social small{color:#6b2a8a}
.row.lab b{font:400 23px/1.05 'Instrument Serif',serif}.row.lab small{color:#0c3b3e;font-family:'IBM Plex Mono',monospace;letter-spacing:.04em}
.mail{background:var(--ink);color:var(--paper);margin-top:44px;padding:36px 0;text-align:center}
.mail h2{font:italic 500 clamp(28px,4vw,42px)/1.1 'Bodoni Moda',serif;margin:0 0 6px}
.mail p{margin:0 0 12px;color:#d8d2c6}
.papers{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,210px),1fr));gap:22px;padding:8px 0 40px}
.papers a{text-decoration:none;border-top:2px solid var(--ink);padding-top:10px;display:block}
.papers span{display:block;font-size:15px;line-height:1.45;color:var(--mute);margin-top:6px}
footer{border-top:3px double var(--rule);font:500 13px 'Public Sans',sans-serif;padding:18px 0 30px}
footer a{margin-right:16px}
.page{max-width:760px;padding:34px 20px 50px}
.page h1,.page h2{font-family:'Bodoni Moda',serif}
@media(max-width:900px){.fp:nth-child(n){grid-column:span 6}}
@media(min-width:901px) and (max-width:1100px){.fp:nth-child(n+3){grid-column:span 3}.fp:nth-child(5){grid-column:span 6}}
"""

CLS = {"happy-valley-ledger": "ledger", "old-main-record": "record", "nittany-notebook": "notebook",
       "allen-street-social": "social", "lab-and-ladder": "lab"}
NAV_LABEL = {"happy-valley-ledger": "The Happy Valley Ledger", "old-main-record": "The Old Main Record",
             "nittany-notebook": "The Nittany Notebook", "allen-street-social": "Allen Street Social", "lab-and-ladder": "Lab &amp; Ladder"}


def hub_page(title, desc, canonical, body, day=None):
    head = head_block(title, desc, canonical, url("og.jpg"), feed=url("feed.xml"))
    when = dt.date.fromisoformat(day).strftime("%A, %B %-d, %Y") if day else ""
    stand = "".join(f'<a class="n-{CLS[p["slug"]]}" href="{e(url(p["slug"] + "/"))}">{NAV_LABEL[p["slug"]]}</a>' for p in SITE["papers"])
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{e(title)}</title>{head}<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
            f'<link href="{HUB_FONTS}" rel="stylesheet"><style>{HUB_CSS}</style></head><body>'
            f'<header class="w"><div class="strap"><span>{e(when)}</span><span>State College, Pa.</span><span>Five papers · new every morning at 7</span></div>'
            f'<div class="mast"><a href="{e(url())}"><h1>{e(NET)}</h1></a><p>Five independent papers about Penn State and State College</p></div>'
            f'<div class="dbl"></div><nav class="stand" aria-label="Our papers">{stand}</nav></header>'
            f"{body}<footer><div class=\"w\"><a href=\"{e(url())}\">All papers</a><a href=\"{e(url('about/'))}\">About the publisher</a>"
            f"<a href=\"{e(url('feed.xml'))}\">RSS</a> Independent. Not affiliated with Penn State University. "
            f"Photos are credited where they appear and used under their Creative Commons or public-domain licenses.</div></footer></body></html>")


def front(p, a):
    """One paper's front page on the newsstand, in that paper's own design."""
    c = CLS[p["slug"]]
    href = e(url(f'{p["slug"]}/{a["id"]}/'))
    ph = a.get("photo")
    img = (f'<img src="{e(url(p["slug"] + "/" + ph["src"]))}" alt="{e(ph["alt"])}" loading="lazy">' if ph else "")
    cr = f'<div class="cr">{e(photolib.credit_text(ph, cropped=True))}</div>' if ph else ""
    sec, h, dek = e(a.get("section")), e(a["headline"]), e(a.get("dek"))
    spons = '<span class="sc">From the publisher</span> ' if is_sponsored(a) else ""
    day = pub_time(a)
    if c == "ledger":
        return (f'<a class="fp ledger" href="{href}"><div class="ph"><span class="mn">The Happy Valley <b>Ledger</b></span>{img}</div>'
                f'<div class="tx">{spons}<span class="sc">{sec}</span><h3>{h}</h3><p>{dek}</p>{cr}</div></a>')
    if c == "record":
        return (f'<a class="fp record" href="{href}"><div class="mn">The Old Main Record</div>'
                f'<div class="dl"><span>State College, Pa.</span><span>{day:%B %-d, %Y}</span></div>{spons}<span class="sc">{sec}</span>'
                f'<h3>{h}</h3><div class="ph">{img}</div>{cr}<p>{dek}</p></a>')
    if c == "notebook":
        return (f'<a class="fp notebook" href="{href}"><div class="mn">The Nittany <i>Notebook</i></div>'
                f'<div class="ph">{img}<div class="cr">{e(photolib.credit_text(ph, True)) if ph else ""}</div></div>'
                f'{spons}<span class="sc">{sec}</span><h3>{h}</h3></a>')
    if c == "social":
        return (f'<a class="fp social" href="{href}"><div class="ph">{img}</div><div class="mn">Allen Street <i>Social</i></div>'
                f'<div><div class="tx">{spons}<span class="sc">{sec}</span><h3>{h}</h3></div>{cr}</div></a>')
    return (f'<a class="fp lab" href="{href}"><div class="mn">Lab <i>&amp;</i> Ladder</div><div class="ph">{img}<b>FIG. 1</b></div>'
            f'{cr}{spons}<span class="sc">§ {sec}</span><h3>{h}</h3></a>')


def save_jpeg_variant(src, dest, w):
    from PIL import Image
    im = Image.open(src); im.thumbnail((w, w)); im.save(dest, "JPEG", quality=80, progressive=True)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    everything, sm = [], []
    papers = SITE["papers"]
    photo_files = {}  # (slug, id) -> local photo path
    for p in papers:
        arts = json.loads((ROOT / "papers" / p["slug"] / "articles.json").read_text())
        p["articles"] = sorted(arts, key=lambda a: a["date"], reverse=True)
    # Photos are chosen oldest story first across all papers, so each day avoids every photo
    # used in the weeks before it (any paper) and the daily carousel never looks like yesterday's.
    history = {}  # Commons file -> dates used
    queue = [(p, a) for p in papers for a in p["articles"]]
    queue.sort(key=lambda x: (x[1]["date"], papers.index(x[0])))
    for p, a in queue:
        path, meta = attach_photo(p, a, OUT / p["slug"] / a["id"], history)
        if meta:
            a["photo"] = meta
            photo_files[(p["slug"], a["id"])] = path
            history.setdefault(meta["file"], []).append(a["date"])

    for p in papers:
        src = ROOT / "papers" / p["slug"]
        template = (src / "index.html").read_text()
        arts = p["articles"]
        d = OUT / p["slug"]
        d.mkdir(exist_ok=True)
        (d / "articles.json").write_text(json.dumps(arts, ensure_ascii=False, indent=1))
        # paper-level share image
        house_path, house = attach_photo(p, {"id": "_house", "section": None, "headline": p["name"]}, d / "_house", {})
        brands.og_card(p, {"headline": p["tagline"], "section": p["beat"], "date": arts[0]["date"] if arts else "2026-01-01"},
                       load_photo(house_path), house, d / "og.jpg", kicker="New every morning at 7 a.m. ET")
        feed = url(p["slug"] + "/feed.xml")
        ids = [a["id"] for a in arts]
        home_head = head_block(f'{p["name"]}: {p["tagline"]}', p["description"], url(p["slug"] + "/"), url(p["slug"] + "/og.jpg"), paper=p, feed=feed)
        (d / "index.html").write_text(render(p, template, p["name"], home_head, static_list(arts, p), ids=ids))
        sm.append((url(p["slug"] + "/"), arts[0]["date"] if arts else None))
        for a in arts:
            ad = d / a["id"]
            ad.mkdir(exist_ok=True)
            ph_img = load_photo(photo_files.get((p["slug"], a["id"])))
            brands.og_card(p, a, ph_img, a.get("photo"), ad / "og.jpg", kicker=a.get("section"))
            brands.ig_slide(p, a, ph_img, a.get("photo"), ad / "ig.jpg")
            img = url(f'{p["slug"]}/{a["id"]}/og.jpg')
            title = ("From the publisher: " if is_sponsored(a) else "") + a["headline"]
            head = head_block(f'{title} | {p["name"]}', a.get("dek", ""), url(f'{p["slug"]}/{a["id"]}/'), img, "article", a, p, feed)
            (ad / "index.html").write_text(render(p, template, f'{title} | {p["name"]}', head, static_article(a, p), a["id"], ids))
            sm.append((url(f'{p["slug"]}/{a["id"]}/'), a.get("updated", a["date"])[:10]))
            everything.append((p, a))
        (d / "feed.xml").write_text(rss([(p, a) for a in arts[:30]], p["name"], url(p["slug"] + "/"), p["description"], feed))

    everything.sort(key=lambda x: x[1]["date"], reverse=True)
    # Instagram daily package: one slide per paper (newest article of that day) + the newsstand
    # summary. ig_order picks the lead story and where the summary goes, so the grid varies.
    all_days = sorted({a["date"] for _, a in everything}, reverse=True)
    days_items = {}
    for day in all_days[:14]:
        seen, items = set(), []
        for p, a in everything:
            if a["date"] == day and p["slug"] not in seen and not a.get("no_social"):
                seen.add(p["slug"]); items.append((p, a))
        if items:
            days_items[day] = items
    ig_plan = ig_order.plan(days_items)
    days = all_days[:3]
    ig_index = {}
    from instagram import caption as ig_caption, single_caption, recap_caption
    import reels
    for day in days:
        if day not in ig_plan:
            continue
        pl = ig_plan[day]
        # the summary keeps the papers' usual order; the carousel uses the planned order
        items = sorted(days_items[day], key=lambda x: [q["slug"] for q in papers].index(x[0]["slug"]))
        brands.ig_cover(day, items, [load_photo(photo_files.get((p["slug"], a["id"]))) for p, a in items], OUT / "ig" / f"{day}.jpg")
        story_items = [{"paper": p["name"], "slug": p["slug"], "id": a["id"], "headline": a["headline"],
                        "dek": a.get("dek", ""), "section": a.get("section", ""), "sponsored": bool(a.get("sponsored")),
                        "photo_credit": (f'{a["photo"]["author"]} ({a["photo"]["license"]}, Wikimedia Commons)' if a.get("photo") else ""),
                        "image": url(f'{p["slug"]}/{a["id"]}/ig.jpg'), "url": url(f'{p["slug"]}/{a["id"]}/')}
                       for p, a in pl["stories"]]
        slides = [{"kind": "story", "slug": it["slug"], "label": it["paper"], "image": it["image"],
                   "src": f'{it["slug"]}/{it["id"]}/ig.jpg'} for it in story_items]
        slides.insert(pl["summary_pos"] - 1, {"kind": "summary", "slug": "portada", "label": "Resumen (portada con los 5 periódicos)",
                                              "image": url(f"ig/{day}.jpg"), "src": f"ig/{day}.jpg"})
        for i, sl in enumerate(slides, 1):
            sl["n"] = i
            sl["file"] = f'{i}-{sl["slug"]}.jpg'
        cap = ig_caption(day, story_items)
        orden = "; ".join(f'{sl["n"]} = {sl["label"]}' for sl in slides)
        agent = (f"Publica en Instagram @happyvalleypress un carrusel con las {len(slides)} imágenes adjuntas, "
                 f"en este orden exacto (por el número del nombre de archivo): {orden}. "
                 "No cambies el orden ni pongas otra imagen primero. Usa esta descripción:\n\n" + cap)
        ig_index[day] = {"cover": url(f"ig/{day}.jpg"), "items": story_items, "slides": slides,
                         "lead": story_items[0]["slug"], "summary_position": pl["summary_pos"],
                         "scores": pl["scores"], "caption": cap, "agent_text": agent}
        # Through the day: a mix of formats that changes with the weekday (ig_order.WEEK), each with
        # a different story, plus Instagram Stories. Videos are only made for the newest day.
        sched = ig_order.schedule(day)
        by_slug = {it["slug"]: it for it in story_items}
        photo = lambda p, a: load_photo(photo_files.get((p["slug"], a["id"])))
        ig_index[day]["posts"] = []
        for slot, p, a in ig_order.assign(day, pl["stories"], reels.usable) if day == days[0] else []:
            fmt, post = slot["format"], {"at": slot["at"]}
            try:
                if fmt == "recap":
                    week = ig_order.week_best(day, days_items)
                    if len(week) < 3:
                        continue
                    name = f"{day}-recap.mp4"
                    reels.recap_reel(day, week, [photo(*x) for x in week], OUT / "ig" / name)
                    post.update(slug="recap", kind="reel", video=url(f"ig/{name}"), file=name, caption=recap_caption(
                        day, [{"headline": x["headline"], "paper": q["name"], "slug": q["slug"], "photo_credit":
                               f'{x["photo"]["author"]} ({x["photo"]["license"]})'} for q, x in week]))
                elif fmt == "reel":
                    name = f'{day}-reel-{p["slug"]}.mp4'
                    reels.story_reel(p, a, photo(p, a), OUT / "ig" / name)
                    post.update(slug=p["slug"], kind="reel", video=url(f"ig/{name}"), file=name)
                elif fmt == "guide":
                    names = reels.guide(p, a, photo(p, a), OUT / "ig", f'{day}-guide-{p["slug"]}')
                    post.update(slug=p["slug"], kind="post", images=[url(f"ig/{n}") for n in names])
            except Exception as err:  # a reel must never stop the newspapers from publishing
                print(f"::warning::{fmt} for {day} failed, using a single image: {err!r}")
                if fmt == "recap":
                    continue
                fmt = "single"
            if fmt == "single":
                post.update(slug=p["slug"], kind="post", images=[by_slug[p["slug"]]["image"]])
            post.setdefault("caption", single_caption(by_slug[p["slug"]], fmt) if p else "")
            ig_index[day]["posts"].append({"format": fmt, **post})
        ig_index[day]["stories"] = []
        unpaid = [(p, a) for p, a in pl["stories"] if not a.get("sponsored")]
        for st, (p, a) in zip(sched["stories"], unpaid):
            name = f'{day}-story-{p["slug"]}.jpg'
            brands.ig_story(p, a, load_photo(photo_files.get((p["slug"], a["id"]))), a.get("photo"), OUT / "ig" / name, st["kind"])
            ig_index[day]["stories"].append({"at": st["at"], "slug": p["slug"], "image": url(f"ig/{name}"), "file": name})
        # ready-to-send kit: numbered images in carousel order + caption + agent block
        kit = OUT / "ig" / day
        kit.mkdir(parents=True, exist_ok=True)
        for sl in slides:
            shutil.copyfile(OUT / sl["src"], kit / sl["file"])
        (kit / "texto.txt").write_text(cap + "\n")
        (kit / "agente.txt").write_text(agent + "\n")
    (OUT / "ig").mkdir(exist_ok=True)
    (OUT / "ig" / "index.json").write_text(json.dumps(ig_index, indent=1))
    blocks = []
    for day, pkg in ig_index.items():
        imgs = [sl["image"] for sl in pkg["slides"]]
        cap = pkg["caption"]
        order = " · ".join(f'{sl["n"]}. {sl["label"]}' for sl in pkg["slides"])
        blocks.append(f'<section><h2>{e(day)}</h2><p>1. Long-press each image and save it (in this order). 2. Copy the caption. 3. Post as one carousel on @happyvalleypress.</p>'
                      f'<p>Order: {e(order)}</p>'
                      f'<div class="imgs">' + "".join(f'<a href="{e(u)}" download><img src="{e(u)}" alt="slide {i+1}"></a>' for i, u in enumerate(imgs)) + '</div>'
                      f'<textarea id="c-{e(day)}" rows="14">{e(cap)}</textarea>'
                      f'<button onclick="navigator.clipboard.writeText(document.getElementById(\'c-{e(day)}\').value).then(()=>this.textContent=\'Copied!\')">Copy caption</button></section>')
    (OUT / "ig" / "index.html").write_text(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex, nofollow"><title>HVP Instagram kit</title><style>body{font:16px system-ui,sans-serif;margin:0 auto;max-width:720px;padding:16px;background:#111;color:#eee}'
        '.imgs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.imgs img{width:100%;border-radius:6px}textarea{width:100%;margin:12px 0;font:14px system-ui;padding:8px}'
        'button{font:600 18px system-ui;padding:14px;width:100%;border:0;border-radius:8px;background:#ffd23f}section{border-bottom:1px solid #333;padding-bottom:24px;margin-bottom:24px}</style></head><body>'
        '<h1>Instagram kit</h1>' + "".join(blocks) + '</body></html>')
    # hub: today's newsstand + latest from every paper
    today = everything[0][1]["date"] if everything else None
    fronts = "".join(front(p, p["articles"][0]) for p in papers if p["articles"])
    rows = "".join(
        f'<a class="row {CLS[p["slug"]]}" href="{e(url(p["slug"] + "/" + a["id"] + "/"))}">'
        + (f'<img src="{e(url(p["slug"] + "/" + a["photo"]["card"]))}" alt="" loading="lazy">' if a.get("photo") else '<span></span>')
        + f'<span><small>{e(p["name"])} · {pub_time(a):%b %-d}</small><b>{e(a["headline"])}</b></span></a>'
        for p, a in everything[:24])
    plist = "".join(f'<a href="{e(url(p["slug"] + "/"))}"><b class="n-{CLS[p["slug"]]}">{NAV_LABEL[p["slug"]]}</b><span>{e(p["description"])}</span></a>' for p in papers)
    body = (f'<main><div class="w"><h2 class="k">This morning\'s front pages</h2><div class="fronts">{fronts}</div>'
            f'<h2 class="k">Latest from every paper</h2><div class="latest">{rows}</div></div>'
            f'<section class="mail"><div class="w"><h2>The morning edition, by email</h2><p>One email a day with the new stories from all five papers. Free; unsubscribe anytime.</p>{signup()}</div></section>'
            f'<div class="w"><h2 class="k">The papers</h2><div class="papers">{plist}</div></div></main>')
    (OUT / "index.html").write_text(hub_page(f"{NET}: {SITE['network_tagline']}", SITE["network_description"], url(), body, today))
    # network share image = today's newsstand cover, letterboxed to 1200x630
    if today and (OUT / "ig" / f"{today}.jpg").exists():
        from PIL import Image
        cov = Image.open(OUT / "ig" / f"{today}.jpg"); bg = Image.new("RGB", (1200, 630), "#f3efe6")
        cov.thumbnail((1200, 630)); bg.paste(cov, ((1200 - cov.width) // 2, 0)); bg.save(OUT / "og.jpg", "JPEG", quality=86)
    about = (ROOT / "about.html").read_text()
    (OUT / "about").mkdir()
    (OUT / "about" / "index.html").write_text(hub_page(f"About the publisher | {NET}", "Who publishes these papers, how they are funded, and how sponsored content is labeled.", url("about/"), f'<main class="w page">{about}</main>', today))
    sm.insert(0, (url(), today))
    sm.insert(1, (url("about/"), None))
    (OUT / "feed.xml").write_text(rss(everything[:50], NET, url(), SITE["network_description"], url("feed.xml")))
    # sitemaps
    xs = "".join(f"<url><loc>{e(u)}</loc>" + (f"<lastmod>{m}</lastmod>" if m else "") + "</url>" for u, m in sm)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + xs + "</urlset>")
    cutoff = dt.datetime.now(ET) - dt.timedelta(days=2)
    news = "".join(
        f'<url><loc>{e(url(p["slug"] + "/" + a["id"] + "/"))}</loc><news:news><news:publication><news:name>{e(p["name"])}</news:name>'
        f"<news:language>en</news:language></news:publication><news:publication_date>{pub_time(a).isoformat()}</news:publication_date>"
        f"<news:title>{e(a['headline'])}</news:title></news:news></url>"
        for p, a in everything if pub_time(a) >= cutoff)
    (OUT / "news-sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                                         'xmlns:news="http://www.google.com/schemas/sitemap-news/0.9">' + news + "</urlset>")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /ig/\n\nSitemap: {url('sitemap.xml')}\nSitemap: {url('news-sitemap.xml')}\n")
    (OUT / ".nojekyll").write_text("")
    for f in ROOT.glob("google*.html"):
        shutil.copy(f, OUT / f.name)
    n_ph = sum(1 for _, a in everything if a.get("photo"))
    print(f"Built {len(everything)} articles ({n_ph} with photos) across {len(papers)} papers -> {OUT}")


if __name__ == "__main__":
    main()
