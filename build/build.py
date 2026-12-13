#!/usr/bin/env python3
"""Builds the static, search-friendly site for the five Penn State papers.

Input:  papers/<slug>/{index.html, articles.json}, site.json
Output: _site/  (hub page, one folder per paper, one page per article,
        RSS feeds, sitemap.xml, news-sitemap.xml, robots.txt, share images)
"""
import html, json, re, sys, shutil, datetime as dt
from pathlib import Path
from email.utils import format_datetime
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "_site"
FONTS = ROOT / "build" / "fonts"
ET = ZoneInfo("America/New_York")
SITE = json.loads((ROOT / "site.json").read_text())
BASE = SITE["base_url"].rstrip("/")          # e.g. https://happyvalleypress.github.io
PATH = SITE.get("base_path", "").rstrip("/")  # e.g. "" or "/repo-name"
NET = SITE["network_name"]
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


# ---------- share images ----------
def og_image(paper, title, kicker, dest):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), paper["bg"])
    d = ImageDraw.Draw(im)
    label = ImageFont.truetype(str(FONTS / "Barlow-SemiBold.ttf"), 34)
    d.rectangle([0, 0, W, 14], fill=paper["accent"])
    d.text((70, 60), paper["name"].upper(), font=label, fill=paper["accent"])
    if kicker:
        d.text((70, H - 90), kicker, font=label, fill=paper["fg"])
    size = 84
    while size > 40:
        f = ImageFont.truetype(str(FONTS / paper["font"]), size)
        lines, line = [], ""
        for w in title.split():
            t = (line + " " + w).strip()
            if d.textlength(t, font=f) <= W - 140:
                line = t
            else:
                lines.append(line); line = w
        lines.append(line)
        if len(lines) * size * 1.08 <= H - 260:
            break
        size -= 4
    y = 140
    for ln in lines:
        d.text((70, y), ln, font=f, fill=paper["fg"])
        y += int(size * 1.08)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "PNG", optimize=True)
    return True


# ---------- Instagram images (JPEG, 1080x1350) ----------
def _wrap(d, text, font, width):
    lines, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) <= width:
            line = t
        else:
            lines.append(line); line = w
    lines.append(line)
    return lines


def _fit(d, text, fontfile, width, max_h, start, minsize=36):
    from PIL import ImageFont
    size = start
    while size > minsize:
        f = ImageFont.truetype(str(FONTS / fontfile), size)
        lines = _wrap(d, text, f, width)
        if len(lines) * size * 1.1 <= max_h:
            return f, lines, size
        size -= 4
    f = ImageFont.truetype(str(FONTS / fontfile), size)
    return f, _wrap(d, text, f, width), size


def ig_article(paper, a, dest):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return False
    W, H = 1080, 1350
    im = Image.new("RGB", (W, H), paper["bg"]); d = ImageDraw.Draw(im)
    lab = ImageFont.truetype(str(FONTS / "Barlow-SemiBold.ttf"), 40)
    small = ImageFont.truetype(str(FONTS / "Barlow-SemiBold.ttf"), 34)
    d.rectangle([0, 0, W, 18], fill=paper["accent"])
    d.text((80, 90), paper["name"].upper(), font=lab, fill=paper["accent"])
    d.text((80, 150), (a.get("section") or "").upper(), font=small, fill=paper["fg"])
    f, lines, size = _fit(d, a["headline"], paper["font"], W - 160, 620, 96)
    y = 260
    for ln in lines:
        d.text((80, y), ln, font=f, fill=paper["fg"]); y += int(size * 1.1)
    y += 40
    body = ImageFont.truetype(str(FONTS / "Barlow-SemiBold.ttf"), 36)
    for ln in _wrap(d, a.get("dek", ""), body, W - 160)[:6]:
        d.text((80, y), ln, font=body, fill=paper["fg"]); y += 50
    d.rectangle([0, H - 130, W, H], fill=paper["accent"])
    tag = "FROM THE PUBLISHER" if a.get("sponsored") else "FULL STORY: LINK IN BIO"
    d.text((80, H - 95), tag, font=lab, fill=paper["bg"])
    d.text((W - 80 - d.textlength("HVP", font=lab), H - 95), "HVP", font=lab, fill=paper["bg"])
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=90)
    return True


def ig_cover(day, items, dest):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1080, 1350
    im = Image.new("RGB", (W, H), "#16181d"); d = ImageDraw.Draw(im)
    big = ImageFont.truetype(str(FONTS / "BarlowCondensed-ExtraBold.ttf"), 120)
    lab = ImageFont.truetype(str(FONTS / "Barlow-SemiBold.ttf"), 40)
    d.text((80, 90), "HAPPY VALLEY PRESS", font=lab, fill="#ffd23f")
    d.text((80, 150), "THIS MORNING", font=big, fill="#ffffff")
    d.text((80, 285), dt.date.fromisoformat(day).strftime("%A, %B %-d").upper(), font=lab, fill="#c8ccd4")
    y = 380
    hf = ImageFont.truetype(str(FONTS / "Barlow-SemiBold.ttf"), 34)
    for p, a in items[:5]:
        d.rectangle([80, y, 96, y + 150], fill=p["accent"])
        d.text((120, y), p["name"].upper(), font=ImageFont.truetype(str(FONTS / "Barlow-SemiBold.ttf"), 28), fill="#ffd23f")
        yy = y + 38
        for ln in _wrap(d, a["headline"], hf, W - 220)[:3]:
            d.text((120, yy), ln, font=hf, fill="#ffffff"); yy += 40
        y += 180
    d.text((80, H - 100), "SWIPE FOR TODAY'S STORIES  >>", font=lab, fill="#ffd23f")
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=90)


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
                            "logo": {"@type": "ImageObject", "url": url(f'{paper["slug"]}/og.png')}}}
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
    c = "inherit"
    return (f'<form action="{e(act)}" method="post" target="_blank" style="display:flex;flex-wrap:wrap;gap:8px;justify-content:center;align-items:center;margin:6px 0 10px">'
            f'<label for="nl-email" style="font:600 15px system-ui,sans-serif;color:{c}">Get the morning stories by email, free:</label>'
            '<input id="nl-email" type="email" name="email" required placeholder="you@psu.edu" style="font:15px system-ui,sans-serif;padding:9px 12px;border:1px solid #999;border-radius:4px;min-width:220px">'
            '<button type="submit" style="font:600 15px system-ui,sans-serif;padding:9px 16px;border:0;border-radius:4px;background:#16181d;color:#fff;cursor:pointer">Subscribe</button></form>')


PUBLISHER_NOTE = ('<div style="text-align:center;font:500 13px/1.5 system-ui,sans-serif;padding:12px 16px;'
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


HUB_CSS = """*{box-sizing:border-box}body{margin:0;font:17px/1.6 Georgia,serif;color:#16181d;background:#fbfaf7}
a{color:inherit}.w{max-width:1100px;margin:0 auto;padding:0 20px}header{background:#16181d;color:#fff;padding:36px 0 30px}
h1{font:800 clamp(36px,6vw,64px)/1 system-ui,sans-serif;margin:0 0 8px;letter-spacing:-1px}header p{margin:0;color:#c8ccd4;max-width:60ch}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr));gap:22px;padding:34px 0}
.p{border-radius:8px;padding:22px;text-decoration:none;display:flex;flex-direction:column;gap:10px;min-height:250px}
.p b{font:800 30px/1.05 system-ui,sans-serif}.p span{font:600 14px system-ui,sans-serif;opacity:.85}
.p em{font-style:normal;font:600 15px/1.35 system-ui,sans-serif;margin-top:auto;border-top:1px solid currentColor;padding-top:10px}
section.t{padding:0 0 40px}section.t h2{font:800 26px system-ui,sans-serif;border-top:2px solid #16181d;padding-top:10px}
.l a{display:block;text-decoration:none;padding:12px 0;border-bottom:1px solid #ddd}.l small{display:block;color:#666;font:600 13px system-ui,sans-serif}
.l b{font:700 20px/1.25 system-ui,sans-serif}footer{background:#16181d;color:#c8ccd4;font:500 14px system-ui,sans-serif;padding:22px 0}
footer a{color:#fff;margin-right:14px}.page{max-width:720px;padding:34px 20px 50px}"""


def hub_page(title, desc, canonical, body):
    head = head_block(title, desc, canonical, url("og.png"), feed=url("feed.xml"))
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{e(title)}</title>{head}<style>{HUB_CSS}</style></head><body>"
            f'<header><div class="w"><a href="{e(url())}" style="text-decoration:none"><h1>{e(NET)}</h1></a><p>{e(SITE["network_tagline"])}</p></div></header>'
            f"{body}<footer><div class=\"w\"><a href=\"{e(url())}\">All papers</a><a href=\"{e(url('about/'))}\">About the publisher</a>"
            f"<a href=\"{e(url('feed.xml'))}\">RSS</a> Independent. Not affiliated with Penn State University.</div></footer></body></html>")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    everything, sm = [], []
    papers = SITE["papers"]
    for p in papers:
        src = ROOT / "papers" / p["slug"]
        template = (src / "index.html").read_text()
        arts = json.loads((src / "articles.json").read_text())
        arts = sorted(arts, key=lambda a: a["date"], reverse=True)
        p["articles"] = arts
        d = OUT / p["slug"]
        d.mkdir()
        shutil.copy(src / "articles.json", d / "articles.json")
        og_image(p, p["tagline"], "Every morning at 7 a.m. ET", d / "og.png")
        feed = url(p["slug"] + "/feed.xml")
        ids = [a["id"] for a in arts]
        home_head = head_block(f'{p["name"]}: {p["tagline"]}', p["description"], url(p["slug"] + "/"), url(p["slug"] + "/og.png"), paper=p, feed=feed)
        (d / "index.html").write_text(render(p, template, p["name"], home_head, static_list(arts, p), ids=ids))
        sm.append((url(p["slug"] + "/"), arts[0]["date"] if arts else None))
        for a in arts:
            ad = d / a["id"]
            img = url(f'{p["slug"]}/{a["id"]}/og.png') if og_image(p, a["headline"], a.get("section", ""), ad / "og.png") else url(p["slug"] + "/og.png")
            title = ("From the publisher: " if is_sponsored(a) else "") + a["headline"]
            head = head_block(f'{title} | {p["name"]}', a.get("dek", ""), url(f'{p["slug"]}/{a["id"]}/'), img, "article", a, p, feed)
            ad.mkdir(exist_ok=True)
            ig_article(p, a, ad / "ig.jpg")
            (ad / "index.html").write_text(render(p, template, f'{title} | {p["name"]}', head, static_article(a, p), a["id"], ids))
            sm.append((url(f'{p["slug"]}/{a["id"]}/'), a.get("updated", a["date"])[:10]))
            everything.append((p, a))
        (d / "feed.xml").write_text(rss([(p, a) for a in arts[:30]], p["name"], url(p["slug"] + "/"), p["description"], feed))

    everything.sort(key=lambda x: x[1]["date"], reverse=True)
    # Instagram daily package: cover + one slide per paper (newest article of that day)
    days = sorted({a["date"] for _, a in everything}, reverse=True)[:3]
    ig_index = {}
    for day in days:
        seen, items = set(), []
        for p, a in everything:
            if a["date"] == day and p["slug"] not in seen and not a.get("no_social"):
                seen.add(p["slug"]); items.append((p, a))
        items.sort(key=lambda x: [q["slug"] for q in papers].index(x[0]["slug"]))
        if items:
            ig_cover(day, items, OUT / "ig" / f"{day}.jpg")
            ig_index[day] = {"cover": url(f"ig/{day}.jpg"),
                             "items": [{"paper": p["name"], "slug": p["slug"], "id": a["id"], "headline": a["headline"],
                                        "dek": a.get("dek", ""), "section": a.get("section", ""), "sponsored": bool(a.get("sponsored")),
                                        "image": url(f'{p["slug"]}/{a["id"]}/ig.jpg'), "url": url(f'{p["slug"]}/{a["id"]}/')} for p, a in items]}
    (OUT / "ig").mkdir(exist_ok=True)
    (OUT / "ig" / "index.json").write_text(json.dumps(ig_index, indent=1))
    sys.path.insert(0, str(ROOT / "build"))
    from instagram import caption as ig_caption
    blocks = []
    for day, pkg in ig_index.items():
        imgs = [pkg["cover"]] + [it["image"] for it in pkg["items"]]
        cap = ig_caption(day, pkg["items"], tag=False)
        blocks.append(f'<section><h2>{e(day)}</h2><p>1. Long-press each image and save it (in order). 2. Copy the caption. 3. Post as one carousel on @happyvalleypress.</p>'
                      f'<div class="imgs">' + "".join(f'<a href="{e(u)}" download><img src="{e(u)}" alt="slide {i+1}"></a>' for i, u in enumerate(imgs)) + '</div>'
                      f'<textarea id="c-{e(day)}" rows="14">{e(cap)}</textarea>'
                      f'<button onclick="navigator.clipboard.writeText(document.getElementById(\'c-{e(day)}\').value).then(()=>this.textContent=\'Copied!\')">Copy caption</button></section>')
    (OUT / "ig" / "index.html").write_text(
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex, nofollow"><title>HVP Instagram kit</title><style>body{font:16px system-ui,sans-serif;margin:0 auto;max-width:720px;padding:16px;background:#111;color:#eee}'
        '.imgs{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.imgs img{width:100%;border-radius:6px}textarea{width:100%;margin:12px 0;font:14px system-ui;padding:8px}'
        'button{font:600 18px system-ui;padding:14px;width:100%;border:0;border-radius:8px;background:#ffd23f}section{border-bottom:1px solid #333;padding-bottom:24px;margin-bottom:24px}</style></head><body>'
        '<h1>Instagram kit</h1>' + "".join(blocks) + '</body></html>')
    # hub
    cards = "".join(
        f'<a class="p" href="{e(url(p["slug"] + "/"))}" style="background:{p["bg"]};color:{p["fg"]}"><span>{e(p["beat"])}</span>'
        f'<b>{e(p["name"])}</b><span>{e(p["tagline"])}</span>'
        + (f'<em>Today: {e(p["articles"][0]["headline"])}</em>' if p["articles"] else "") + "</a>" for p in papers)
    latest = "".join(f'<a href="{e(url(p["slug"] + "/" + a["id"] + "/"))}"><small>{e(p["name"])} · {e(a["date"])}</small><b>{e(a["headline"])}</b></a>'
                     for p, a in everything[:20])
    body = f'<main class="w"><div class="g">{cards}</div><section class="t"><h2>Every morning in your inbox</h2><p>One email a day with the new stories from all five papers. Free; unsubscribe anytime.</p>{signup()}</section><section class="t"><h2>Latest from every paper</h2><div class="l">{latest}</div></section></main>'
    (OUT / "index.html").write_text(hub_page(f"{NET}: {SITE['network_tagline']}", SITE["network_description"], url(), body))
    og_image({"name": NET, "bg": "#16181d", "fg": "#ffffff", "accent": "#ffd23f", "font": "BarlowCondensed-ExtraBold.ttf"},
             SITE["network_tagline"], "Five independent papers · every morning", OUT / "og.png")
    about = (ROOT / "about.html").read_text()
    (OUT / "about").mkdir()
    (OUT / "about" / "index.html").write_text(hub_page(f"About the publisher | {NET}", "Who publishes these papers, how they are funded, and how sponsored content is labeled.", url("about/"), f'<main class="w page">{about}</main>'))
    sm.insert(0, (url(), everything[0][1]["date"] if everything else None))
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
    print(f"Built {len(everything)} articles across {len(papers)} papers -> {OUT}")


if __name__ == "__main__":
    main()
