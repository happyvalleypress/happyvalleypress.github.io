"""Visual identities for the five papers: Instagram slides (1080x1350) and share images (1200x630).

Each paper has its own type, colour and photo treatment, matched to its readers:
  Ledger   (sports fans)        -> stadium energy: full-bleed photo, angled cut, condensed caps
  Record   (faculty, parents)   -> broadsheet: newsprint, Caslon, framed photo with caption
  Notebook (students)           -> campus notebook: sunflower paper, polaroid with tape, sticker
  Social   (going out)          -> magazine cover: full-bleed photo, DM Serif masthead, italics
  Lab      (research, careers)  -> journal figure: graph paper, teal duotone, mono labels
"""
import datetime as dt, math, re
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

FONTS = Path(__file__).resolve().parent / "fonts"
AXES = {b"Weight": "wght", b"Optical Size": "opsz", b"Optical size": "opsz", b"Softness": "SOFT",
        b"Wonky": "WONK", b"Width": "wdth"}


@lru_cache(maxsize=256)
def F(name, size, **axes):
    f = ImageFont.truetype(str(FONTS / name), size)
    if axes:
        try:
            vals = []
            for a in f.get_variation_axes():
                key = AXES.get(a["name"], "")
                vals.append(axes.get(key, a.get("default", a["minimum"])))
            f.set_variation_by_axes(vals)
        except Exception:
            pass
    return f


def hexrgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def wrap(d, text, font, width):
    lines, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) <= width or not line:
            line = t
        else:
            lines.append(line); line = w
    if line:
        lines.append(line)
    return lines


def fit(d, text, make_font, width, max_lines, start, minsize, lh=1.05, max_h=None):
    size = start
    while True:
        f = make_font(size)
        lines = wrap(d, text, f, width)
        h = len(lines) * size * lh
        if (len(lines) <= max_lines and (max_h is None or h <= max_h)) or size <= minsize:
            return f, lines, size
        size -= 2


def draw_lines(d, xy, lines, font, size, fill, lh=1.05, align="left", width=None, tracking=0):
    x, y = xy
    for ln in lines:
        lx = x
        if align == "center" and width:
            lx = x + (width - d.textlength(ln, font=font)) / 2
        d.text((lx, y), ln, font=font, fill=fill)
        y += int(size * lh)
    return y


def spaced(d, xy, text, font, fill, tracking=0.12, anchor_w=None, align="left"):
    """Letter-spaced small caps-style label."""
    size = font.size
    gap = size * tracking
    total = sum(d.textlength(c, font=font) for c in text) + gap * (len(text) - 1)
    x, y = xy
    if align == "center" and anchor_w:
        x = x + (anchor_w - total) / 2
    elif align == "right" and anchor_w:
        x = x + anchor_w - total
    for c in text:
        d.text((x, y), c, font=font, fill=fill)
        x += d.textlength(c, font=font) + gap
    return total


def cover(im, w, h, fy=0.42):
    """Crop-to-fill, keeping the upper-middle area (faces, buildings) in frame."""
    r = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * r)), max(h, round(im.height * r))), Image.LANCZOS)
    x = (im.width - w) // 2
    y = int((im.height - h) * fy)
    return im.crop((x, y, x + w, y + h))


def gradient(w, h, color, a0, a1, start=0.0):
    """Vertical alpha gradient overlay from a0 (top) to a1 (bottom), beginning at `start` (0-1)."""
    g = Image.new("L", (1, h))
    for y in range(h):
        t = max(0.0, (y / h - start) / max(1e-6, 1 - start))
        t = t * t * (3 - 2 * t)
        g.putpixel((0, y), int(a0 + (a1 - a0) * t))
    g = g.resize((w, h))
    layer = Image.new("RGBA", (w, h), hexrgb(color))
    layer.putalpha(g)
    return layer


def duotone(im, dark, light):
    g = ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=1)
    return ImageOps.colorize(g, dark, light)


def fmt_day(day):
    return dt.date.fromisoformat(day).strftime("%A, %B %-d, %Y")


def short_credit(p):
    if not p:
        return ""
    lic = p["license"]
    return f'Photo: {p["author"]} / Wikimedia Commons / {lic}'


def no_photo(w, h, base):
    """Typographic fallback when no photo could be found: a subtle tonal field."""
    im = Image.new("RGB", (w, h), base)
    return im


def key_figure(a):
    g = a.get("graphic") or {}
    if g.get("items"):
        it = g["items"][0]
        return str(it.get("big", "")), str(it.get("label", ""))
    if g.get("left") and len(str(g["left"].get("name", ""))) <= 6:
        return str(g["left"]["name"]), str(g["left"].get("note", ""))
    return "", ""


# ---------------------------------------------------------------- Ledger (sports)
def ledger(a, photo, W=1080, H=1350, footer=True):
    navy, blue, white = "#0b2148", "#5fb0ff", "#ffffff"
    im = Image.new("RGB", (W, H), navy)
    ph_h = int(H * 0.52)
    if photo:
        im.paste(cover(photo, W, ph_h + 120, 0.38), (0, 0))
        im = im.convert("RGBA")
        im.alpha_composite(gradient(W, ph_h + 120, navy, 0, 150, 0.55), (0, 0))
        im = im.convert("RGB")
    d = ImageDraw.Draw(im)
    # angled cut into the navy panel
    cut = int(H * 0.08)
    d.polygon([(0, ph_h + cut), (W, ph_h - cut // 2), (W, H), (0, H)], fill=navy)
    d.polygon([(0, ph_h + cut - 14), (W, ph_h - cut // 2 - 14), (W, ph_h - cut // 2), (0, ph_h + cut)], fill=blue)
    # masthead chip on the photo
    mf = F("BarlowCondensed-ExtraBold.ttf", 44)
    tw = d.textlength("THE HAPPY VALLEY ", font=mf) + d.textlength("LEDGER", font=mf)
    d.rectangle([56, 56, 56 + tw + 40, 56 + 66], fill=navy)
    d.text((76, 60), "THE HAPPY VALLEY ", font=mf, fill=white)
    d.text((76 + d.textlength("THE HAPPY VALLEY ", font=mf), 60), "LEDGER", font=mf, fill=blue)
    # section "score bug"
    sec = (a.get("section") or "").upper()
    sf = F("BarlowCondensed-ExtraBold.ttf", 40)
    sw = d.textlength(sec, font=sf)
    y0 = ph_h + cut // 2 + 24
    d.polygon([(56, y0), (56 + sw + 54, y0), (56 + sw + 34, y0 + 58), (56, y0 + 58)], fill=blue)
    d.text((76, y0 + 6), sec, font=sf, fill=navy)
    # headline
    hf, lines, size = fit(d, a["headline"].upper(), lambda s: F("BarlowCondensed-ExtraBold.ttf", s), W - 112,
                          5, 124, 58, 0.98, max_h=H - (y0 + 84) - (130 if footer else 40))
    y = draw_lines(d, (56, y0 + 84), lines, hf, size, white, 0.98)
    if footer:
        lf = F("Barlow-SemiBold.ttf", 30)
        d.line([(56, H - 96), (W - 56, H - 96)], fill="#ffffff40", width=2)
        d.text((56, H - 78), "Full story · link in bio", font=lf, fill="#c9d6ee")
        t = fmt_day(a["date"]).upper()
        d.text((W - 56 - d.textlength(t, font=lf), H - 78), t, font=lf, fill=blue)
    return im, (W - 40, 70), white


# ---------------------------------------------------------------- Old Main Record (news)
def record(a, photo, W=1080, H=1350, footer=True):
    paper, ink, maroon, gold = "#f4eee3", "#1c1a1b", "#5c1426", "#b8862b"
    im = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(im)
    M = 64
    # masthead
    mf = F("LibreCaslonDisplay-Regular.ttf", 92)
    t = "The Old Main Record"
    d.text(((W - d.textlength(t, font=mf)) / 2, 58), t, font=mf, fill=ink)
    d.line([(M, 176), (W - M, 176)], fill=ink, width=3)
    d.line([(M, 184), (W - M, 184)], fill=ink, width=1)
    lf = F("PublicSans.ttf", 22, wght=600)
    spaced(d, (M, 196), "STATE COLLEGE, PA.", lf, ink, 0.14)
    spaced(d, (M, 196), fmt_day(a["date"]).upper(), lf, ink, 0.14, W - 2 * M, "right")
    d.line([(M, 232), (W - M, 232)], fill=ink, width=1)
    # section kicker + headline
    kf = F("PublicSans.ttf", 26, wght=700)
    spaced(d, (M, 262), (a.get("section") or "").upper(), kf, maroon, 0.12)
    hf, lines, size = fit(d, a["headline"], lambda s: F("LibreCaslonText.ttf", s, wght=700), W - 2 * M, 4, 74, 46, 1.08,
                          max_h=330)
    y = draw_lines(d, (M, 304), lines, hf, size, ink, 1.08)
    # framed photo
    y += 22
    bottom = H - (150 if footer else 70)
    ph_h = bottom - y - 50
    if photo:
        p = cover(photo, W - 2 * M, ph_h, 0.4)
        p = Image.blend(p, ImageOps.grayscale(p).convert("RGB"), 0.18)
        im.paste(p, (M, y))
    else:
        d.rectangle([M, y, W - M, y + ph_h], fill="#e6dccb")
    d.rectangle([M, y, W - M, y + ph_h], outline=ink, width=2)
    cf = F("LibreCaslonText-Italic.ttf", 22, wght=400)
    dek = wrap(d, a.get("dek", ""), cf, W - 2 * M)
    d.text((M, y + ph_h + 12), (dek[0] + ("…" if len(dek) > 1 else "")) if dek else "", font=cf, fill="#4a4442")
    if footer:
        d.line([(M, H - 112), (W - M, H - 112)], fill=ink, width=1)
        ff = F("LibreCaslonText.ttf", 30, wght=400)
        d.text((M, H - 92), "Continued at the link in bio", font=ff, fill=ink)
        spaced(d, (M, H - 92), "HVP", F("PublicSans.ttf", 26, wght=700), maroon, 0.2, W - 2 * M, "right")
    return im, (W - M - 14, y + 20), "#ffffff"


# ---------------------------------------------------------------- Nittany Notebook (student life)
def notebook(a, photo, W=1080, H=1350, footer=True):
    sun, ink, coral = "#ffd23f", "#1d1a24", "#e8432e"
    im = Image.new("RGB", (W, H), sun)
    d = ImageDraw.Draw(im)
    for y in range(140, H, 54):
        d.line([(0, y), (W, y)], fill="#f0bf2a", width=2)
    d.line([(96, 0), (96, H)], fill="#f08a6e", width=3)
    # masthead
    mf = F("Fraunces-VF.ttf", 58, opsz=72, wght=800, SOFT=100, WONK=0)
    it = F("Fraunces-Italic.ttf", 58, opsz=72, wght=500, SOFT=100, WONK=1)
    d.text((130, 50), "The Nittany ", font=mf, fill=ink)
    d.text((130 + d.textlength("The Nittany ", font=mf), 50), "Notebook", font=it, fill=ink)
    # polaroid
    pw, ph = 800, 600
    card = Image.new("RGBA", (pw + 48, ph + 150), "#fffdf7")
    if photo:
        card.paste(cover(photo, pw, ph, 0.4), (24, 24))
    else:
        ImageDraw.Draw(card).rectangle([24, 24, 24 + pw, 24 + ph], fill="#eadfbf")
    cd = ImageDraw.Draw(card)
    hand = F("Fraunces-Italic.ttf", 40, opsz=48, wght=400, SOFT=100, WONK=1)
    cap = dt.date.fromisoformat(a["date"]).strftime("%b. %-d").lower() + " · happy valley"
    cd.text((40, ph + 52), cap, font=hand, fill="#3a3550")
    shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rectangle([10, 14, card.width - 4, card.height], fill=(60, 40, 0, 90))
    shadow = shadow.filter(ImageFilter.GaussianBlur(12))
    ang = -3.2
    rot = card.rotate(ang, expand=True, resample=Image.BICUBIC)
    srot = shadow.rotate(ang, expand=True, resample=Image.BICUBIC)
    px, py = (W - rot.width) // 2 + 30, 150
    base = im.convert("RGBA")
    base.alpha_composite(srot, (px + 8, py + 12))
    base.alpha_composite(rot, (px, py))
    # tape
    for tx, ty, ta in [(px + 70, py - 8, 28), (px + rot.width - 230, py - 18, -22)]:
        tape = Image.new("RGBA", (190, 54), (255, 255, 240, 150))
        tape = tape.rotate(ta, expand=True, resample=Image.BICUBIC)
        base.alpha_composite(tape, (tx, ty))
    im = base.convert("RGB"); d = ImageDraw.Draw(im)
    # sticker
    sx, sy, r = W - 150, py + rot.height - 60, 92
    d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=coral)
    sf = F("Figtree.ttf", 26, wght=800)
    words = (a.get("section") or "").upper().split()[:3]
    yy = sy - len(words) * 16
    for w_ in words:
        d.text((sx - d.textlength(w_, font=sf) / 2, yy), w_, font=sf, fill="#ffffff"); yy += 32
    # headline
    top = py + rot.height + 20
    hf, lines, size = fit(d, a["headline"], lambda s: F("Fraunces-VF.ttf", s, opsz=96, wght=800, SOFT=100, WONK=0),
                          W - 190, 4, 70, 44, 1.06, max_h=H - top - (110 if footer else 40))
    draw_lines(d, (130, top), lines, hf, size, ink, 1.06)
    if footer:
        ff = F("Figtree.ttf", 28, wght=700)
        d.rounded_rectangle([130, H - 100, 130 + d.textlength("Read it: link in bio", font=ff) + 44, H - 46], 27, fill=ink)
        d.text((152, H - 92), "Read it: link in bio", font=ff, fill=sun)
        t = dt.date.fromisoformat(a["date"]).strftime("%b %-d").upper()
        d.text((W - 70 - d.textlength(t, font=ff), H - 90), t, font=ff, fill=ink)
    return im, (px + rot.width - 70, py + 50), "#ffffff"


# ---------------------------------------------------------------- Allen Street Social (food & nightlife)
def social(a, photo, W=1080, H=1350, footer=True):
    plum, butter, tomato = "#2a1240", "#ffd25a", "#e8432e"
    im = Image.new("RGB", (W, H), plum)
    if photo:
        p = cover(photo, W, H, 0.45)
        p = Image.blend(p, Image.new("RGB", p.size, plum), 0.12)
        im.paste(p, (0, 0))
    im = im.convert("RGBA")
    im.alpha_composite(gradient(W, 360, plum, 200, 0, 0.0), (0, 0))
    im.alpha_composite(gradient(W, int(H * 0.62), plum, 0, 248, 0.0), (0, H - int(H * 0.62)))
    im = im.convert("RGB"); d = ImageDraw.Draw(im)
    # magazine masthead
    mf = F("DMSerifDisplay-Regular.ttf", 132)
    t1, t2 = "Allen Street ", "Social"
    tw = d.textlength(t1 + t2, font=mf)
    while tw > W - 100:
        mf = F("DMSerifDisplay-Regular.ttf", mf.size - 4); tw = d.textlength(t1 + t2, font=mf)
    x = (W - tw) / 2
    d.text((x, 36), t1, font=mf, fill="#ffffff")
    d.text((x + d.textlength(t1, font=mf), 36), t2, font=F("DMSerifDisplay-Italic.ttf", mf.size), fill=butter)
    lf = F("WorkSans.ttf", 22, wght=600)
    spaced(d, (0, 194), "FOOD · DRINKS · NIGHTS OUT · STATE COLLEGE", lf, "#ffffffd0", 0.2, W, "center")
    # bottom cover lines
    hf, lines, size = fit(d, a["headline"], lambda s: F("DMSerifDisplay-Italic.ttf", s), W - 130, 5, 84, 50, 1.04,
                          max_h=420)
    yb = H - (150 if footer else 70)
    y0 = yb - len(lines) * int(size * 1.04)
    sec = (a.get("section") or "").upper()
    sf = F("WorkSans.ttf", 26, wght=700)
    sw = spaced(ImageDraw.Draw(Image.new("RGB", (1, 1))), (0, 0), sec, sf, "#000", 0.14)
    d.rounded_rectangle([64, y0 - 76, 64 + sw + 44, y0 - 26], 25, fill=tomato)
    spaced(d, (86, y0 - 66), sec, sf, "#ffffff", 0.14)
    draw_lines(d, (64, y0), lines, hf, size, "#ffffff", 1.04)
    if footer:
        d.line([(64, H - 112), (W - 64, H - 112)], fill=butter, width=2)
        ff = F("WorkSans.ttf", 28, wght=600)
        d.text((64, H - 90), "The full guide is at the link in bio", font=ff, fill=butter)
        t = dt.date.fromisoformat(a["date"]).strftime("%b %-d").upper()
        d.text((W - 64 - d.textlength(t, font=ff), H - 90), t, font=ff, fill="#ffffff")
    return im, (W - 40, 250), "#ffffff"


# ---------------------------------------------------------------- Lab & Ladder (research & careers)
def lab(a, photo, W=1080, H=1350, footer=True):
    page, teal, deep, orange, ink = "#f3f1ea", "#0c3b3e", "#072628", "#ff6b2c", "#0f1a1b"
    im = Image.new("RGB", (W, H), page)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 36):
        d.line([(x, 0), (x, H)], fill="#e3e0d6", width=1)
    for y in range(0, H, 36):
        d.line([(0, y), (W, y)], fill="#e3e0d6", width=1)
    M = 64
    mono = F("IBMPlexMono-Medium.ttf", 22)
    # masthead
    mf = F("InstrumentSerif-Regular.ttf", 80)
    d.text((M, 46), "Lab ", font=mf, fill=teal)
    x = M + d.textlength("Lab ", font=mf)
    d.text((x, 46), "&", font=F("InstrumentSerif-Italic.ttf", 80), fill=orange)
    d.text((x + d.textlength("& ", font=F("InstrumentSerif-Italic.ttf", 80)), 46), "Ladder", font=mf, fill=teal)
    d.text((W - M - d.textlength("VOL. 1 · " + a["date"], font=mono), 76), "VOL. 1 · " + a["date"], font=mono, fill=teal)
    d.line([(M, 148), (W - M, 148)], fill=teal, width=2)
    # duotone figure
    fy, fh = 182, 540
    if photo:
        im.paste(duotone(cover(photo, W - 2 * M, fh, 0.42), deep, "#e9f1ee"), (M, fy))
    else:
        d.rectangle([M, fy, W - M, fy + fh], fill=teal)
    d.rectangle([M, fy, W - M, fy + fh], outline=teal, width=2)
    d.rectangle([M, fy + fh - 44, M + 150, fy + fh], fill=orange)
    d.text((M + 16, fy + fh - 37), "FIG. 1", font=mono, fill=ink)
    # section label
    y = fy + fh + 34
    d.text((M, y), "§ " + (a.get("section") or "").upper(), font=F("IBMPlexMono-Medium.ttf", 24), fill=orange)
    y += 46
    big, label = key_figure(a)
    hw = W - 2 * M - (300 if big and len(big) <= 6 else 0)
    hf, lines, size = fit(d, a["headline"], lambda s: F("InstrumentSerif-Regular.ttf", s), hw, 5, 92, 48, 1.02,
                          max_h=H - y - (120 if footer else 40))
    draw_lines(d, (M, y), lines, hf, size, ink, 1.02)
    if big and len(big) <= 6:
        bf = F("InstrumentSerif-Regular.ttf", 132)
        while d.textlength(big, font=bf) > 260:
            bf = F("InstrumentSerif-Regular.ttf", bf.size - 4)
        bx = W - M - 260
        d.line([(bx - 24, y + 6), (bx - 24, y + 250)], fill=teal, width=1)
        d.text((bx, y + 104), big, font=bf, fill=orange, anchor="ls")
        lab_lines = wrap(d, label, F("IBMPlexMono-Medium.ttf", 20), 260)[:4]
        draw_lines(d, (bx, y + 128), lab_lines, F("IBMPlexMono-Medium.ttf", 20), 20, teal, 1.35)
    if footer:
        d.line([(M, H - 104), (W - M, H - 104)], fill=teal, width=2)
        d.text((M, H - 80), "READ THE FULL STUDY NOTES → LINK IN BIO", font=mono, fill=teal)
    return im, (W - M - 14, fy + 16), "#ffffff"


STYLES = {"happy-valley-ledger": ledger, "old-main-record": record, "nittany-notebook": notebook,
          "allen-street-social": social, "lab-and-ladder": lab}


def credit_on(im, xy, color, text, vertical=True, size=18):
    """Small photo credit set vertically along the photo edge."""
    if not text:
        return im
    f = F("IBMPlexSans.ttf", size, wght=500)
    tmp = Image.new("RGBA", (int(ImageDraw.Draw(im).textlength(text, font=f)) + 8, size + 10), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    for dx, dy in [(1, 1), (-1, 1), (1, -1), (-1, -1)]:
        td.text((4 + dx, 2 + dy), text, font=f, fill=(0, 0, 0, 120))
    td.text((4, 2), text, font=f, fill=color)
    if vertical:
        tmp = tmp.rotate(90, expand=True)
        x, y = xy[0] - tmp.width, xy[1]
    else:
        x, y = xy
    base = im.convert("RGBA")
    base.alpha_composite(tmp, (int(x), int(y)))
    return base.convert("RGB")


def ig_slide(paper, a, photo_img, photo_meta, dest):
    fn = STYLES.get(paper["slug"], ledger)
    im, cxy, ccol = fn(a, photo_img)
    im = credit_on(im, cxy, ccol, short_credit(photo_meta))
    if a.get("sponsored"):
        d = ImageDraw.Draw(im)
        f = F("IBMPlexSans.ttf", 26, wght=700)
        d.rectangle([0, 0, 1080, 44], fill="#000000")
        d.text((24, 7), "FROM THE PUBLISHER · SPONSORED", font=f, fill="#ffffff")
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=90)


# Story colours per paper: background, text, accent, and the display font at a given size
STORY = {
    "happy-valley-ledger": ("#0b2148", "#ffffff", "#5fb0ff", lambda s: F("BarlowCondensed-ExtraBold.ttf", s)),
    "old-main-record": ("#5c1426", "#ffffff", "#e8c987", lambda s: F("LibreCaslonText.ttf", s, wght=700)),
    "nittany-notebook": ("#ffd23f", "#1d1a24", "#e8432e", lambda s: F("Fraunces-VF.ttf", s, opsz=96, wght=800, SOFT=100, WONK=0)),
    "allen-street-social": ("#2a1240", "#ffffff", "#ffd25a", lambda s: F("DMSerifDisplay-Italic.ttf", s)),
    "lab-and-ladder": ("#0c3b3e", "#ffffff", "#ff6b2c", lambda s: F("InstrumentSerif-Regular.ttf", s)),
}


def ig_story(paper, a, photo_img, photo_meta, dest, kind="photo"):
    """1080x1920 Instagram Story. Text stays out of the top 250 px and bottom 300 px, which
    Instagram covers with its own buttons. "card" shares the post on a coloured background;
    "photo" is a full-screen photo with the headline."""
    W, H, M = 1080, 1920, 80
    bg, fg, accent, face = STORY[paper["slug"]]
    if photo_img is None:
        kind = "card"
    im = Image.new("RGB", (W, H), bg)
    if kind == "card":
        fn = STYLES[paper["slug"]]
        card, cxy, ccol = fn(a, photo_img)
        card = credit_on(card, cxy, ccol, short_credit(photo_meta))
        cw = 860
        card = card.resize((cw, cw * 1350 // 1080), Image.LANCZOS)
        mask = Image.new("L", card.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, card.width - 1, card.height - 1], 32, fill=255)
        x, y = (W - cw) // 2, 400
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(shadow).rounded_rectangle([x, y + 16, x + cw, y + 16 + card.height], 32, fill=(0, 0, 0, 110))
        im = im.convert("RGBA")
        im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(24)))
        im = im.convert("RGB")
        im.paste(card, (x, y), mask)
        d = ImageDraw.Draw(im)
        f = face(76)
        t = "New today"
        d.text(((W - d.textlength(t, font=f)) / 2, 280), t, font=f, fill=fg)
        f = F("Figtree.ttf", 38, wght=700)
        t = "Full story: link in bio"
        d.text(((W - d.textlength(t, font=f)) / 2, y + card.height + 44), t, font=f, fill=fg)
    else:
        dark = "#1d1a24" if paper["slug"] == "nittany-notebook" else bg
        im.paste(cover(photo_img, W, H, 0.42), (0, 0))
        im = im.convert("RGBA")
        im.alpha_composite(gradient(W, 1250, dark, 0, 240, 0.0), (0, H - 1250))
        im.alpha_composite(gradient(W, 460, dark, 170, 0, 0.0), (0, 0))
        im = im.convert("RGB")
        d = ImageDraw.Draw(im)
        f = face(58)
        d.text((M, 262), paper["name"], font=f, fill="#ffffff")
        hf, lines, size = fit(d, a["headline"], face, W - 2 * M, 6, 104, 58, 1.08, max_h=640)
        y = H - 430 - len(lines) * int(size * 1.08)
        d.rectangle([M, y - 40, M + 110, y - 30], fill=accent)
        draw_lines(d, (M, y), lines, hf, size, "#ffffff", 1.08)
        d.text((M, H - 384), "Full story: link in bio", font=F("Figtree.ttf", 38, wght=700),
               fill="#ffd23f" if paper["slug"] == "nittany-notebook" else accent)
        im = credit_on(im, (W - 24, 380), "#ffffff", short_credit(photo_meta))
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=90)


def og_card(paper, a, photo_img, photo_meta, dest, kicker=None):
    """1200x630 link-preview image in the paper's own type and colours, with the photo."""
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), "#000000")
    strip(im, paper, a, photo_img, 0, 0, W, H, ratio=0.46, scale=2.1, kicker=kicker)
    im = credit_on(im, (W - 8, 12), "#ffffff", short_credit(photo_meta), size=14)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=86)
    return True


# ---------------------------------------------------------------- daily carousel cover
def ig_cover(day, items, photos, dest):
    """Newsstand cover: five strips, each set in its paper's own type and colours."""
    W, H = 1080, 1350
    paper_bg, ink = "#f3efe6", "#141414"
    im = Image.new("RGB", (W, H), paper_bg)
    d = ImageDraw.Draw(im)
    M = 56
    mf = F("BodoniModa.ttf", 92, wght=700, opsz=96)
    t = "Happy Valley Press"
    d.text(((W - d.textlength(t, font=mf)) / 2, 34), t, font=mf, fill=ink)
    sub = F("BodoniModa-Italic.ttf", 34, wght=400, opsz=28)
    s = "The morning edition · " + dt.date.fromisoformat(day).strftime("%A, %B %-d")
    d.text(((W - d.textlength(s, font=sub)) / 2, 158), s, font=sub, fill=ink)
    d.line([(M, 214), (W - M, 214)], fill=ink, width=3)
    d.line([(M, 221), (W - M, 221)], fill=ink, width=1)
    top, bottom = 240, H - 96
    n = max(1, len(items))
    gap = 14
    sh = (bottom - top - gap * (n - 1)) // n
    y = top
    for (p, a), ph in zip(items, photos):
        strip(im, p, a, ph, M, y, W - 2 * M, sh)
        y += sh + gap
    d = ImageDraw.Draw(im)
    ff = F("BodoniModa-Italic.ttf", 34, wght=500, opsz=28)
    t = "Five papers, one morning. Swipe for the stories."
    d.text(((W - d.textlength(t, font=ff)) / 2, H - 76), t, font=ff, fill=ink)
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, "JPEG", quality=90)


SPEC = {
    "happy-valley-ledger": dict(bg="#0b2148", fg="#ffffff", acc="#5fb0ff", name=("BarlowCondensed-ExtraBold.ttf", {}),
                                head=("BarlowCondensed-ExtraBold.ttf", {}), upper=True, label="THE HAPPY VALLEY LEDGER"),
    "old-main-record": dict(bg="#f4eee3", fg="#1c1a1b", acc="#5c1426", name=("LibreCaslonDisplay-Regular.ttf", {}),
                            head=("LibreCaslonText.ttf", {"wght": 700}), upper=False, label="The Old Main Record"),
    "nittany-notebook": dict(bg="#ffd23f", fg="#1d1a24", acc="#e8432e", name=("Fraunces-Italic.ttf", {"opsz": 48, "wght": 600, "SOFT": 100, "WONK": 1}),
                             head=("Fraunces-VF.ttf", {"opsz": 72, "wght": 800, "SOFT": 100}), upper=False, label="The Nittany Notebook"),
    "allen-street-social": dict(bg="#2a1240", fg="#ffffff", acc="#ffd25a", name=("DMSerifDisplay-Italic.ttf", {}),
                                head=("DMSerifDisplay-Regular.ttf", {}), upper=False, label="Allen Street Social"),
    "lab-and-ladder": dict(bg="#0c3b3e", fg="#ffffff", acc="#ff6b2c", name=("IBMPlexMono-Medium.ttf", {}),
                           head=("InstrumentSerif-Regular.ttf", {}), upper=False, label="LAB & LADDER"),
}


def strip(im, p, a, ph, x, y, w, h, ratio=0.36, scale=1.0, kicker=None):
    sp = SPEC.get(p["slug"], SPEC["happy-valley-ledger"])
    d = ImageDraw.Draw(im)
    d.rectangle([x, y, x + w, y + h], fill=sp["bg"])
    pw = int(w * ratio)
    if ph:
        crop = cover(ph, pw, h, 0.4)
        if p["slug"] == "lab-and-ladder":
            crop = duotone(crop, "#072628", "#e9f1ee")
        im.paste(crop, (x + w - pw, y))
    pad = int(24 * scale)
    tx, tw = x + pad, w - pw - 2 * pad
    nf = F(sp["name"][0], int(26 * scale), **sp["name"][1])
    d.text((tx, y + int(16 * scale)), sp["label"], font=nf, fill=sp["acc"])
    top = y + int(54 * scale)
    text = a["headline"].upper() if sp["upper"] else a["headline"]
    room = h - (top - y) - int((70 if kicker else 18) * scale)
    hf, lines, size = fit(d, text, lambda s: F(sp["head"][0], s, **sp["head"][1]), tw, 5 if scale > 1 else 3,
                          int(40 * scale), int(22 * scale), 1.06, max_h=room)
    draw_lines(d, (tx, top), lines, hf, size, sp["fg"], 1.06)
    if kicker:
        kf = F("IBMPlexSans.ttf", int(14 * scale), wght=600)
        d.text((tx, y + h - int(44 * scale)), kicker, font=kf, fill=sp["acc"])
