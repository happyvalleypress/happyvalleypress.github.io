#!/usr/bin/env python3
"""Instagram Reels (1080x1920, with an original beat) and "save this" guides (1080x1350 slides).

Both tell one story from the facts the paper already published with it (article["graphic"]):
hook with the photo and headline -> the key numbers -> the facts one by one -> a call to send or
save it. Nothing here writes new claims. The first frame already carries the headline, because
half the audience watches muted and decides in a second, and it is also the cover in the grid.
Text stays clear of the areas Instagram covers with its own buttons.

The music is synthesised here, so it is ours: Instagram's own songs can't be added automatically.
"""
import random
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from brands import F, STORY, cover, draw_lines, fit, gradient, hexrgb, short_credit

FPS = 30
BEAT = 0.6  # seconds (100 bpm): every cut and every new line lands on a beat
M = 84


def ffmpeg():
    path = shutil.which("ffmpeg")
    if path:
        return path
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def facts_of(a):
    return [(str(f[0]), str(f[1])) for f in (a.get("graphic") or {}).get("facts") or [] if len(f) > 1][:5]


def numbers_of(a):
    g = a.get("graphic") or {}
    if g.get("items"):
        pairs = [(i.get("big"), i.get("label")) for i in g["items"]]
    else:
        pairs = [(s.get("name"), s.get("note")) for s in (g.get("left"), g.get("right")) if s]
    return [(str(b), str(n or "")) for b, n in pairs if b][:2]


def usable(a):
    """A story works as a reel or guide only with enough published facts behind it."""
    return len(facts_of(a)) >= 3 and len(numbers_of(a)) >= 1


# ---------------------------------------------------------------- scenes
class Item:
    """A piece of artwork that slides and fades in at time `at` (seconds into its scene)."""
    def __init__(self, im, x, y, at=0.0, rise=46):
        self.im, self.x, self.y, self.at, self.rise = im, int(x), int(y), at, rise

    def draw(self, frame, t):
        if t < self.at:
            return
        k = min(1.0, (t - self.at) / 0.3)
        k = 1 - (1 - k) ** 3
        im = self.im
        if k < 1:
            im = im.copy()
            im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
        frame.paste(im, (self.x, self.y + int(self.rise * (1 - k))), im)


class Scene:
    def __init__(self, secs, base, items=(), photo=None, shade=None):
        self.secs, self.base, self.items, self.photo, self.shade = secs, base, list(items), photo, shade

    def frame(self, t):
        if self.photo is not None:  # slow push in; the photo is kept 12% larger than the frame
            W, H = self.base
            z = 1.12 - 0.10 * min(1.0, t / self.secs)
            w, h = W * z, H * z
            x, y = (self.photo.width - w) / 2, (self.photo.height - h) / 2
            f = self.photo.resize((W, H), Image.BILINEAR, box=(x, y, x + w, y + h))
            f.paste(self.shade, (0, 0), self.shade)
        else:
            f = self.base.copy()
        for i in self.items:
            i.draw(f, t)
        return f


def text_im(lines, font, size, fill, lh, width, align="left"):
    im = Image.new("RGBA", (int(width) + 8, int(len(lines) * size * lh + size * 0.4)), (0, 0, 0, 0))
    draw_lines(ImageDraw.Draw(im), (0, 0), lines, font, size, fill, lh, align, width)
    return im


def block(text, face, width, max_lines, start, smallest, fill, lh=1.08, max_h=None, align="left"):
    d = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    f, lines, size = fit(d, text, face, width, max_lines, start, smallest, lh, max_h)
    return text_im(lines, f, size, fill, lh, width, align), int(len(lines) * size * lh)


def pill(text, bg, fg, size=36):
    f = F("Figtree.ttf", size, wght=800)
    w = ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(text, font=f)
    im = Image.new("RGBA", (int(w + size * 1.5), int(size * 1.9)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], im.height // 2, fill=bg)
    d.text((size * 0.75, im.height / 2), text, font=f, fill=fg, anchor="lm")
    return im


def look(slug):
    """Background, text and accent colours plus display font. The Notebook's photos get a dark shade."""
    bg, fg, accent, face = STORY[slug]
    light = slug == "nittany-notebook"
    return dict(bg=bg, fg=fg, accent=accent, face=face, shade="#1d1a24" if light else bg,
                pop="#ffd23f" if light else accent, on_pop="#1d1a24")


def zones(H):
    """Top and bottom of the area free of Instagram's buttons: tall for reels, plain for slides."""
    return (290, H - 450) if H > 1500 else (90, H - 90)


def photo_scene(secs, size, photo, L, items, credit):
    W, H = size
    shade = Image.new("RGBA", size, (0, 0, 0, 0))
    shade.alpha_composite(gradient(W, int(H * 0.9), L["shade"], 0, 248), (0, H - int(H * 0.9)))
    shade.alpha_composite(gradient(W, int(H * 0.3), L["shade"], 170, 0), (0, 0))
    if photo is None:
        return Scene(secs, Image.new("RGB", size, L["shade"]), items)
    big = cover(photo, int(W * 1.13), int(H * 1.13), 0.42)
    # the credit is part of the shade layer, so it stays still and readable
    shade = credit_on_alpha(shade, (W - 22, zones(H)[0]), credit)
    return Scene(secs, size, items, big, shade)


def credit_on_alpha(layer, xy, text):
    if not text:
        return layer
    f = F("IBMPlexSans.ttf", 18, wght=500)
    w = int(ImageDraw.Draw(layer).textlength(text, font=f)) + 8
    t = Image.new("RGBA", (w, 28), (0, 0, 0, 0))
    ImageDraw.Draw(t).text((4, 2), text, font=f, fill="#ffffff", stroke_width=1, stroke_fill=(0, 0, 0, 120))
    t = t.rotate(90, expand=True)
    layer.alpha_composite(t.crop((0, max(0, t.height - (layer.height - xy[1])), t.width, t.height)), (xy[0] - t.width, xy[1]))
    return layer


def hook(paper, a, photo, size, tag, secs=5 * BEAT):
    W, H = size
    L = look(paper["slug"])
    top, bottom = zones(H)
    text = a["headline"].upper() if paper["slug"] == "happy-valley-ledger" else a["headline"]
    im, h = block(text, L["face"], W - 2 * M - 40, 7, 116 if H > 1500 else 104, 60, "#ffffff", max_h=H * 0.42)
    y = bottom - h - 20
    bar = Image.new("RGBA", (120, 12), hexrgb(L["pop"]))
    # everything is on screen from the first frame: it is the cover
    items = [Item(pill(tag, L["pop"], L["on_pop"]), M, y - 130, -1), Item(bar, M, y - 34, -1), Item(im, M, y, -1),
             Item(text_im([paper["name"]], L["face"](54), 54, "#ffffff", 1.1, W - 2 * M), M, top, -1)]
    return photo_scene(secs, size, photo, L, items, short_credit(a.get("photo")))


def numbers(paper, a, size):
    W, H = size
    L = look(paper["slug"])
    top, bottom = zones(H)
    nums = numbers_of(a)
    items, room = [], (bottom - top) // len(nums)
    label = lambda s: F("Figtree.ttf", s, wght=700)
    for i, (big, note) in enumerate(nums):
        b, bh = block(big, L["face"], W - 2 * M - 40, 2, 250, 90, L["accent"], 1.0, max_h=room * 0.55)
        n, nh = block(note, label, W - 2 * M - 40, 3, 54, 40, L["fg"], 1.2)
        y = top + i * room + (room - bh - nh - 30) // 2
        items += [Item(b, M, y, i * 3 * BEAT), Item(n, M, y + bh + 30, i * 3 * BEAT + BEAT / 2)]
        if i:
            items.append(Item(Image.new("RGBA", (W - 2 * M, 4), hexrgb(L["fg"], 70)), M, top + room, i * 3 * BEAT, 0))
    return Scene((3 * len(nums) + 1) * BEAT, Image.new("RGB", size, L["bg"]), items)


def facts(paper, a, size, rows=None, title="What to know"):
    W, H = size
    L = look(paper["slug"])
    top, bottom = zones(H)
    rows = rows or facts_of(a)
    t, th = block(title, L["face"], W - 2 * M, 1, 92, 60, L["accent"])
    items = [Item(t, M, top, 0)]
    y0 = top + th + 40
    room = min((bottom - y0) // len(rows), 260)
    for i, (k, v) in enumerate(rows):
        at = (i + 0.5) * 2 * BEAT
        y = y0 + i * room
        kb, kh = block(k, lambda s: F("Figtree.ttf", s, wght=600), W - 2 * M - 40, 1, 38, 28, L["fg"], 1.2)
        vb, _ = block(v, lambda s: F("Figtree.ttf", s, wght=800), W - 2 * M - 40, 2, 56, 36, L["fg"], 1.12, max_h=room - kh - 30)
        items += [Item(Image.new("RGBA", (10, room - 34), hexrgb(L["accent"])), M, y, at, 0),
                  Item(kb, M + 40, y - 4, at), Item(vb, M + 40, y + kh, at)]
    return Scene((2 * len(rows) + 3) * BEAT, Image.new("RGB", size, L["bg"]), items)


def outro(slug, size, line, sub="Full story free at the link in bio"):
    W, H = size
    L = look(slug)
    top, bottom = zones(H)
    w = W - 2 * M - 40
    a, ah = block(line, L["face"], w, 4, 128, 70, L["fg"], 1.06)
    y = (top + bottom) // 2 - ah // 2 - 120
    tag = pill("Follow @happyvalleypress", L["accent"], "#ffffff" if slug == "nittany-notebook" else "#1d1a24", 44)
    s, sh = block(sub, lambda z: F("Figtree.ttf", z, wght=700), w, 2, 42, 32, L["fg"], 1.2)
    n, _ = block("Independent. Not affiliated with Penn State.", lambda z: F("Figtree.ttf", z, wght=500), w, 1, 30, 24, L["fg"])
    return Scene(5 * BEAT, Image.new("RGB", size, L["bg"]),
                 [Item(a, M, y, 0), Item(tag, M, y + ah + 50, BEAT), Item(s, M, y + ah + 170, 1.5 * BEAT),
                  Item(n, M, y + ah + 180 + sh, 1.5 * BEAT)])


# ---------------------------------------------------------------- music
def music(secs, seed, dest, rate=44100):
    """A short lo-fi beat on a random four-chord loop, mixed quietly with a fade at the end."""
    rng = random.Random(seed)
    noise = np.random.default_rng(rng.randrange(2 ** 32))
    n = int(secs * rate)
    mix = np.zeros(n + rate * 2)

    def add(at, sound, gain):
        i = int(at * rate)
        if i < n:
            mix[i:i + len(sound)] += sound[:len(mix) - i] * gain

    def tone(midi, length, decay, harmonics=(1, .35, .12)):
        t = np.arange(int(length * rate)) / rate
        f = 440 * 2 ** ((midi - 69) / 12)
        wave_ = sum(g * np.sin(2 * np.pi * f * (k + 1) * t) for k, g in enumerate(harmonics))
        return wave_ * np.exp(-t * decay) * np.minimum(1, t / 0.006)

    t = np.arange(int(0.28 * rate)) / rate
    kick = np.sin(2 * np.pi * (46 * t + 9 * (1 - np.exp(-t * 32)))) * np.exp(-t * 13)
    hiss = np.diff(noise.standard_normal(int(0.16 * rate) + 1))
    th = np.arange(len(hiss)) / rate
    hat, clap = hiss * np.exp(-th * 75), hiss * np.exp(-th * 24)
    root = rng.choice([55, 57, 58, 60])
    loop = rng.choice([[0, 9, 5, 7], [9, 5, 0, 7], [0, 5, 9, 7], [5, 7, 9, 0]])
    steps = rng.choice([[0, 1, 2, 1], [0, 2, 1, 2], [2, 1, 0, 1]])
    for b in range(int(secs / BEAT) + 1):
        at, deg = b * BEAT, loop[(b // 4) % 4]
        chord = [0, 3, 7] if deg == 9 else [0, 4, 7]
        add(at, kick, 0.85 if b % 2 == 0 else 0.0)
        add(at + BEAT * 0.75, kick, 0.5 if b % 4 == 2 else 0.0)
        add(at, clap, 0.20 if b % 2 else 0.0)
        for h in (0, .5):
            add(at + h * BEAT + (0.02 if h else 0), hat, 0.10 if h else 0.06)
        if b % 2 == 0:
            add(at, tone(root - 24 + deg, BEAT * 1.8, 2.2, (1, .5, .25)), 0.34)
        if b % 4 == 0:
            for c in chord:
                add(at, tone(root + deg + c - 12, BEAT * 4, 1.1), 0.09)
        for k in range(2):
            add(at + k * BEAT / 2, tone(root + deg + chord[steps[(b * 2 + k) % 4]] + 12, 0.5, 7), 0.12)
    mix = np.tanh(mix[:n] * 1.1)
    fade = int(0.9 * rate)
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix *= 0.6 / max(1e-6, np.abs(mix).max())
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes((mix * 32767).astype("<i2").tobytes())


# ---------------------------------------------------------------- outputs
def render(scenes, dest, seed):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    total = sum(s.secs for s in scenes)
    wav = dest.with_suffix(".wav")
    music(total, seed, wav)
    W, H = 1080, 1920
    p = subprocess.Popen([ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(dest)],
                         stdin=subprocess.PIPE)
    frames, start = round(total * FPS), 0.0
    k = 0
    for s in scenes:
        while k < frames and k / FPS < start + s.secs - 1e-6:
            f = s.frame(k / FPS - start)
            ImageDraw.Draw(f).rectangle([0, 0, W * k // frames, 8], fill="#ffffff")
            p.stdin.write(f.tobytes())
            k += 1
        start += s.secs
    p.stdin.close()
    code = p.wait()
    wav.unlink()
    if code:
        raise RuntimeError(f"ffmpeg failed ({code}) on {dest.name}")
    return total


SEND = {"happy-valley-ledger": "Send this to a Penn State fan", "old-main-record": "Send this to someone in State College",
        "nittany-notebook": "Send this to your roommate", "allen-street-social": "Send this to your group chat",
        "lab-and-ladder": "Send this to a friend in the lab"}


def story_reel(paper, a, photo, dest):
    size = (1080, 1920)
    return render([hook(paper, a, photo, size, (a.get("section") or paper["beat"]).upper()), numbers(paper, a, size),
                   facts(paper, a, size), outro(paper["slug"], size, SEND[paper["slug"]])], dest, a["id"])


def recap_reel(day, items, photos, dest):
    """The week in one reel: one story per paper, two seconds and a half each."""
    size = (1080, 1920)
    n = len(items)
    scenes = [hook(p, a, ph, size, f"THIS WEEK IN HAPPY VALLEY · {i}/{n}", (5 if i == 1 else 4) * BEAT)
              for i, ((p, a), ph) in enumerate(zip(items, photos), 1)]
    return render(scenes + [outro("old-main-record", size, "Follow for what matters at Penn State", "Every story free at the link in bio")],
                  dest, "recap-" + day)


def guide(paper, a, photo, folder, stem):
    """Slides for a swipeable guide; returns the file names in order."""
    size = (1080, 1350)
    rows = facts_of(a)
    half = (len(rows) + 1) // 2 if len(rows) > 3 else len(rows)
    scenes = [hook(paper, a, photo, size, "SAVE THIS · SWIPE"), numbers(paper, a, size), facts(paper, a, size, rows[:half])]
    if rows[half:]:
        scenes.append(facts(paper, a, size, rows[half:], "Also good to know"))
    scenes.append(outro(paper["slug"], size, "Save it for later. " + SEND[paper["slug"]] + "."))
    Path(folder).mkdir(parents=True, exist_ok=True)
    names = []
    for i, s in enumerate(scenes, 1):
        names.append(f"{stem}-{i}.jpg")
        s.frame(99 if i > 1 else s.secs).save(Path(folder) / names[-1], "JPEG", quality=90)
    return names
