#!/usr/bin/env python3
"""Finds, downloads and credits openly licensed photos from Wikimedia Commons.

Only files under licenses that allow reuse (also commercial) with attribution are used:
CC0, public domain, CC BY and CC BY-SA. NC/ND, GFDL-only and unknown licenses are skipped.
Every photo carries its author, license, license link and the Commons file page, so the
site and the Instagram slides can credit it properly (TASL: title, author, source, license).

An article can ask for a photo in articles.json:
  "image": {"file": "File:Old Main, Penn State.jpg", "alt": "...", "caption": "..."}
  "image": {"queries": ["Penn State volleyball", "Rec Hall Penn State"], "alt": "..."}
Without one, photos.json (site-level pins) and the paper's section/default queries are used.
"""
import hashlib, html, json, re, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "build" / ".cache" / "photos"
API = "https://commons.wikimedia.org/w/api.php"
PATIENCE = 3  # API attempts; build/photo_bank.py raises it because Commons rate-limits shared IPs
UA = "HappyValleyPressBuild/1.0 (https://happyvalleypress.github.io/about/; static site builder)"
OK_LICENSE = re.compile(r"^(cc0|cc[- ]zero|public domain|pd|cc[- ]by([- ]sa)?[- ]?\d(\.\d)?)", re.I)
BAD_LICENSE = re.compile(r"nc|nd|gfdl only", re.I)
BAD_TITLE = re.compile(r"\b(map|logo|seal|diagram|chart|plan|svg|flag|coat of arms|signature|wordmark|locator)\b", re.I)


def _get(params):
    q = urllib.parse.urlencode({**params, "format": "json", "formatversion": "2"})
    key = CACHE / "api" / (hashlib.sha1(q.encode()).hexdigest() + ".json")
    if key.exists() and time.time() - key.stat().st_mtime < 7 * 86400:
        data = json.loads(key.read_text())
        if "error" not in data:  # older builds cached error answers
            return data
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    for attempt in range(PATIENCE):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                data = json.loads(r.read())
            if "error" in data:  # e.g. cirrussearch-too-busy-error: retry, never cache it
                raise RuntimeError(data["error"].get("code"))
            key.parent.mkdir(parents=True, exist_ok=True)
            key.write_text(json.dumps(data))
            return data
        except Exception as err:
            wait = 2 * (attempt + 1)
            if PATIENCE > 3 and (getattr(err, "code", 0) == 429 or "busy" in str(err)):
                wait = 15 + 10 * attempt
            time.sleep(wait)
    return None


def _strip(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _info(page):
    ii = (page.get("imageinfo") or [{}])[0]
    md = ii.get("extmetadata") or {}
    val = lambda k: (md.get(k) or {}).get("value", "")
    lic = _strip(val("LicenseShortName"))
    if not lic or BAD_LICENSE.search(lic) or not OK_LICENSE.search(lic):
        return None
    if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
        return None
    author = _strip(val("Artist")) or _strip(val("Credit")) or "Unknown author"
    author = re.sub(r"\s*\(talk\)|\s*\(\s*\)", "", author)[:80]
    return {
        "file": page["title"],
        "page": ii.get("descriptionurl") or f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(page['title'].replace(' ', '_'))}",
        "thumb": ii.get("thumburl") or ii.get("url"),
        "w": ii.get("width", 0), "h": ii.get("height", 0),
        "author": author,
        "license": "Public domain" if re.match(r"^(pd|public domain)", lic, re.I) else lic.replace("CC0 1.0", "CC0"),
        "license_url": val("LicenseUrl") or ("https://creativecommons.org/publicdomain/zero/1.0/" if "CC0" in lic else ""),
        "description": _strip(val("ImageDescription"))[:240],
    }


IIPROP = {"prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": "1280"}


def by_file(title):
    if not title.startswith("File:"):
        title = "File:" + title
    data = _get({"action": "query", "titles": title, **IIPROP})
    pages = (data or {}).get("query", {}).get("pages", [])
    return _info(pages[0]) if pages and "missing" not in pages[0] else None


STOP = {"penn", "state", "university", "the", "and", "of", "at", "in", "on", "for", "with", "pennsylvania", "college", "a"}


def _relevant(query, info):
    """At least one distinctive query word must appear in the file title or description,
    so a search for "Penn State Mont Alto" cannot return an unrelated "Penn State" photo."""
    words = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if w not in STOP and len(w) > 2]
    if not words:
        return True
    hay = (info["file"] + " " + info["description"]).lower()
    return any(w in hay or w.rstrip("s") in hay for w in words)


def search(query, limit=12, landscape=True):
    data = _get({"action": "query", "generator": "search", "gsrnamespace": "6",
                 "gsrsearch": f"{query} filetype:bitmap", "gsrlimit": str(limit), **IIPROP})
    pages = sorted((data or {}).get("query", {}).get("pages", []), key=lambda p: p.get("index", 99))
    out = []
    for p in pages:
        if BAD_TITLE.search(p["title"]):
            continue
        i = _info(p)
        if not i or i["w"] < 1000:
            continue
        if landscape and i["w"] < i["h"] * 1.05:
            continue
        if not _relevant(query, i):
            continue
        out.append(i)
    return out


def download(info, dest):
    """Saves a rendition up to 1280px wide as JPEG at dest. Returns True on success."""
    from PIL import Image
    src = CACHE / "img" / (hashlib.sha1(info["file"].encode()).hexdigest() + ".jpg")
    if not src.exists():
        req = urllib.request.Request(info["thumb"], headers={"User-Agent": UA})
        for attempt in range(8):
            try:
                with urllib.request.urlopen(req, timeout=40) as r:
                    raw = r.read()
                src.parent.mkdir(parents=True, exist_ok=True)
                tmp = src.with_suffix(".part")
                tmp.write_bytes(raw)
                Image.open(tmp).convert("RGB").save(src, "JPEG", quality=88)
                tmp.unlink()
                break
            except Exception as err:
                wait = 4 + 3 * attempt
                if getattr(err, "code", 0) == 429:
                    wait = min(45, int(getattr(err, "headers", {}).get("Retry-After") or 0) or wait)
                time.sleep(wait)
        else:
            return False
        time.sleep(1)  # be polite to upload.wikimedia.org
    dest.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src).convert("RGB")
    if im.width > 1600:
        im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
    im.save(dest, "JPEG", quality=84, progressive=True)
    return True


def resolve(article, paper, pins, used):
    """Picks one photo for an article. `used` holds files already used by newer stories
    of the same paper, so a paper does not repeat a photo on consecutive days."""
    req = article.get("image") or {}
    pin = pins.get(article["id"]) or {}
    if isinstance(req, str):
        req = {"queries": [req]}
    meta = {"alt": req.get("alt") or pin.get("alt"), "caption": req.get("caption") or pin.get("caption")}
    for f in [pin.get("file"), req.get("file")]:
        if f:
            i = by_file(f)
            if i:
                return {**i, **{k: v for k, v in meta.items() if v}}
    queries = list(req.get("queries") or ([req["query"]] if req.get("query") else []))
    sec = (paper.get("photo_sections") or {}).get(article.get("section"), [])
    queries += sec + paper.get("photo_defaults", [])
    for q in queries:
        for i in search(q):
            if i["file"] not in used:
                return {**i, **{k: v for k, v in meta.items() if v}}
    for f in paper.get("photo_files", []):
        i = by_file(f)
        if i:
            return {**i, **{k: v for k, v in meta.items() if v}}
    return None


BANK_FILE = ROOT / "photo_bank.json"
BANK = json.loads(BANK_FILE.read_text()) if BANK_FILE.exists() else {}
REPEAT_WINDOWS = (28, 14, 7, 0)  # days a photo rests before any paper may use it again; relaxed only if a pool runs dry


SPORTS = {"football", "basketball", "volleyball", "wrestling", "hockey", "soccer", "baseball", "softball",
          "lacrosse", "gymnastics", "fencing", "swimming", "tennis", "golf", "track"}


def _words(text):
    return {w[:-1] if len(w) > 4 and w.endswith("s") else w
            for w in re.findall(r"[a-z0-9]+", (text or "").lower()) if w not in STOP and len(w) > 1}


def topic_score(article, info):
    """How well a photo fits the story: shared words between the article (headline, dek,
    section, requested alt text) and the photo's topic tags (strong) or Commons title (weak)."""
    req = article.get("image") if isinstance(article.get("image"), dict) else {}
    text = _words(" ".join([article.get("headline", ""), article.get("dek", ""), article.get("section") or "",
                            req.get("alt") or "", " ".join(req.get("queries") or [])]))
    tags = _words(" ".join(info.get("tags", [])))
    title = _words(info["file"].replace("File:", "") + " " + info.get("description", ""))
    score = 3 * len(text & tags) + len(text & (title - tags))
    # a wrestling photo must not illustrate a volleyball story, and so on
    if title & SPORTS and not title & SPORTS & text:
        score -= 12
    return score


def _days(a, b):
    from datetime import date
    return abs((date.fromisoformat(a[:10]) - date.fromisoformat(b[:10])).days)


def pick(article, paper, pins, history):
    """Chooses a photo that fits the story and that no paper has used recently.

    Articles must be picked oldest first; `history` maps each Commons file to the dates it was
    used, so every new day gets photos that did not run in the previous weeks. Candidates are
    the story's own requested searches (when Commons answers) plus the paper's photo bank;
    the best topic match wins and ties are broken per article, so equal photos still rotate."""
    req = article.get("image") or {}
    if isinstance(req, str):
        req = {"queries": [req]}
    pin = pins.get(article["id"]) or {}
    meta = {k: v for k, v in {"alt": req.get("alt") or pin.get("alt"), "caption": req.get("caption") or pin.get("caption")}.items() if v}
    day = article.get("date", "")[:10]
    for f in [pin.get("file"), req.get("file")]:
        if f:
            i = by_file(f)
            if i:
                return {**i, **meta}
    queries = list(req.get("queries") or ([req["query"]] if req.get("query") else []))
    if not BANK.get(paper["slug"]):  # no bank yet: fall back to the section/default searches
        queries += (paper.get("photo_sections") or {}).get(article.get("section"), []) + paper.get("photo_defaults", [])
    cands = {}
    for rank, q in enumerate(queries):
        for i in search(q, limit=30):
            cands.setdefault(i["file"], (i, 6 - min(rank, 3)))  # asked-for photos get a bonus
    for i in BANK.get(paper["slug"], []):
        cands.setdefault(i["file"], (i, 0))
    if not cands:
        return resolve(article, paper, pins, set())
    salt = lambda f: hashlib.sha1((article["id"] + f).encode()).hexdigest()
    for window in REPEAT_WINDOWS:
        fresh = [(i, bonus) for f, (i, bonus) in cands.items()
                 if not any(_days(day, d) <= window for d in history.get(f, []))] if window else list(cands.values())
        if fresh:
            i, _ = max(fresh, key=lambda c: (topic_score(article, c[0]) + c[1], salt(c[0]["file"])))
            # captions written for a specific place only fit the photo that was asked for
            keep = meta if (cands[i["file"]][1] or not req.get("queries")) else {k: v for k, v in meta.items() if k != "caption"}
            if "alt" in keep and not cands[i["file"]][1] and req.get("queries"):
                keep = {k: v for k, v in keep.items() if k != "alt"}
            return {**i, **keep}
    return None


def credit_text(p, cropped=False):
    lic = p["license"]
    s = f'Photo: {p["author"]} / Wikimedia Commons, {lic}'
    return s + (" (cropped)" if cropped and lic != "Public domain" and not lic.startswith("CC0") else "")
