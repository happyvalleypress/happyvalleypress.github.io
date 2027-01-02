#!/usr/bin/env python3
"""Daily order of the Instagram carousel, so the grid does not look the same every day.

1. Lead slide: the story most likely to get views opens the carousel (it is the post's
   thumbnail in the profile grid). Stories are scored on what tends to travel with Penn
   State students (big games, free stuff, prices and deals, deadlines and closures, food,
   AI, money), and a paper that led in the last few days is pushed down, so the grid
   rotates between papers and colours.
2. The newsstand summary (all five front pages) never goes first: its position follows a
   rotation (mostly 2nd or last, sometimes 3rd) so we can compare what works.
3. The other stories follow, strongest first.

Everything is deterministic from the articles and the date, so rebuilding a day gives the
same order.
"""
import datetime as dt
import random
import re

# Position of the summary in the carousel, by day. "last" = after every story.
SUMMARY_CYCLE = [2, "last", 3, 2, "last", 2, "last"]

# Words that tend to get taps and shares from a student audience; weight per hit.
HOOKS = [
    (r"\bfree\b|\bgiveaway\b|\$0\b", 3.0),
    (r"\$\d|\bprice|\bcheap|\bdeal|\bdiscount|\bcoupon", 2.0),
    (r"\bfinal four\b|\bchampionship|\btitle\b|\bplayoff|\bbowl\b|\bnfl draft\b|\bupset\b|\bunbeaten\b|\bperfect season\b|\bbeats?\b|\bsweeps?\b|\brivalry", 2.5),
    (r"\bfootball\b|\bbeaver stadium\b|\bwhite out\b|\bjames franklin\b", 2.0),
    (r"\bopen(s|ing)?\b|\bclos(e|es|ing|ed)\b|\bnew\b|\breturns?\b|\bleases?\b|\bparks?\b", 1.5),
    (r"\bfood\b|\bpizza|\btaco|\bburger|\blobster|\bcoffee|\bcreamery|\bice cream|\bbar\b|\btruck|\bdiner|\bpopeyes|\bchipotle|\bwings?\b", 2.0),
    (r"\bdeadline|\bon sale\b|\bsign[- ]?up|\btickets?\b|\btonight\b|\bthis week(end)?\b|\bsaturday\b|\bsunday\b|\bfriday\b", 1.5),
    (r"\bstudents?\b|\bfinals\b|\bdorms?\b|\bparking\b|\bbreak\b|\bgraduat|\bmove[- ]out\b|\bspring\b", 1.0),
    (r"\bai\b|\bchatgpt\b|\btiktok\b|\binstagram\b|\bviral\b", 2.0),
    (r"\btuition|\bmillion\b|\bbillion\b|\bcuts?\b|\blawsuit|\bjudge\b|\bscandal|\bfired\b|\bresign", 1.5),
    (r"\d", 0.5),  # concrete numbers read as news
]
# Sections that rarely lead well on Instagram.
SOFT = re.compile(r"administration|commonwealth|budget|health & medicine|environment", re.I)
# How each paper's slide tends to look as a grid thumbnail: sports and food photos pop,
# the Lab & Ladder duotone and the Record's building shots are quieter.
PAPER_BASE = {"happy-valley-ledger": 2.0, "allen-street-social": 1.0, "nittany-notebook": 0.0,
              "old-main-record": -0.5, "lab-and-ladder": -1.5}
# How hard a recent lead is pushed down: yesterday, two days ago, three days ago.
RECENT_PENALTY = [100.0, 7.0, 3.0]


def hook_score(a):
    text = f'{a.get("headline", "")} {a.get("dek", "")} {a.get("section", "")}'.lower()
    s = sum(w * min(2, len(re.findall(rx, text))) for rx, w in HOOKS)
    if SOFT.search(a.get("section") or ""):
        s -= 1.5
    if a.get("sponsored"):
        s -= 3  # a paid story should not be the post's face
    if not a.get("photo"):
        s -= 5  # the lead needs a photo
    head = a.get("headline", "")
    if len(head) > 95:
        s -= 1  # long headlines read badly on the thumbnail
    return s


def summary_position(day, n_stories):
    pos = SUMMARY_CYCLE[dt.date.fromisoformat(day).toordinal() % len(SUMMARY_CYCLE)]
    return n_stories + 1 if pos == "last" else min(pos, n_stories + 1)


def plan(days_items):
    """days_items: {day: [(paper, article), ...]} for consecutive past days (any order).
    Returns {day: {"stories": [(paper, article), ...] best first, "summary_pos": int}}."""
    out, recent = {}, []
    for day in sorted(days_items):
        items = days_items[day]
        base = {p["slug"]: hook_score(a) + PAPER_BASE.get(p["slug"], 0) for p, a in items}

        def score(pa):
            s = base[pa[0]["slug"]]
            for i, slug in enumerate(reversed(recent[-len(RECENT_PENALTY):])):
                if slug == pa[0]["slug"]:
                    s -= RECENT_PENALTY[i]
            return s

        ranked = sorted(items, key=lambda pa: (-score(pa), pa[0]["slug"]))
        lead = ranked[0]
        rest = sorted(ranked[1:], key=lambda pa: (-base[pa[0]["slug"]], pa[0]["slug"]))
        stories = [lead] + rest
        out[day] = {"stories": stories, "summary_pos": summary_position(day, len(stories)),
                    "scores": {p["slug"]: round(base[p["slug"]], 1) for p, _ in items}}
        recent.append(lead[0]["slug"])
    return out


# ---------------------------------------------------------------- what goes out through the day
# The morning carousel is daily; the rest changes with the weekday so the account never feels like
# the same post over and over. Reels reach people who don't follow us yet, guides get saved and
# sent, single images do the least (only used as a fallback), and Stories keep followers close.
# Two feed posts a day at most: Instagram flagged the account as possible spam on Jan 2 2027,
# after several days of five or more.
WEEK = {0: ["reel"], 1: ["guide"], 2: ["reel"], 3: ["guide"], 4: ["reel"], 5: ["guide"], 6: ["recap"]}  # Monday = 0
# Base times (State College); each day moves them by up to JITTER minutes, so nothing is on the dot.
TIMES = {"single": ["10:30", "14:30"], "guide": ["11:45"], "reel": ["12:30", "19:30"], "recap": ["19:00"]}
STORY_TIMES = ["10:15", "17:45", "21:00"]
STORY_COUNT = ([1, 2], [55, 45])
JITTER = 25
# Never set these to a beat or sell them as "save this": a single image treats them with more respect.
SENSITIVE = re.compile(r"\b(dies|died|dead|death|deaths|killed|kills|murder|homicide|suicide|shooting|shot dead|stabb\w*|"
                       r"rape|sexual\w*|assault\w*|abuse\w*|hazing|crash\w*|fatal\w*|victims?|mourn\w*|obituary|funeral|overdose\w*|cancer)\b", re.I)
# Headlines about something still to come read wrong in a recap days later.
STALE = re.compile(r"\b(set to|will|today|tonight|tomorrow|this weekend|preview|expected to|on (mon|tues|wednes|thurs|fri|satur|sun)day)\b", re.I)
SAME_DAY = re.compile(r"\b(today|tonight|this (morning|afternoon|evening))\b", re.I)
GUIDE_PAPERS = ("allen-street-social", "nittany-notebook")


def _at(rng, day, hhmm):
    h, m = map(int, hhmm.split(":"))
    t = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(h, m)) + dt.timedelta(minutes=rng.randint(-JITTER, JITTER))
    return t.strftime("%Y-%m-%dT%H:%M")


def schedule(day):
    """The day's formats and local times. It depends only on the date, so a second run finds the
    same slots taken and never posts twice."""
    rng = random.Random("hvp-" + day)
    formats, feed = WEEK[dt.date.fromisoformat(day).weekday()], []
    for f in dict.fromkeys(formats):
        feed += [{"format": f, "at": _at(rng, day, t)} for t in sorted(rng.sample(TIMES[f], formats.count(f)))]
    times = sorted(rng.sample(STORY_TIMES, rng.choices(*STORY_COUNT)[0]))
    kinds = [rng.choice(["photo", "card"]) for _ in times]
    return {"feed": feed, "stories": [{"at": _at(rng, day, t), "kind": k} for t, k in zip(times, kinds)]}


def calm(a):
    return not a.get("sponsored") and not SENSITIVE.search(f'{a.get("headline", "")} {a.get("dek", "")}')


def assign(day, stories, usable):
    """Gives each slot of the day a different story (the carousel's lead is left out).
    stories: [(paper, article), ...] strongest first; usable(article): has enough facts for a reel or guide.
    Returns [(slot, paper, article)]; a recap slot has no story of its own."""
    left, out = list(stories[1:]), []
    slots = sorted(schedule(day)["feed"], key=lambda s: s["format"] == "single")  # the demanding formats choose first
    for slot in slots:
        if slot["format"] == "recap":
            out.append((slot, None, None))
            continue
        pick = left
        if slot["format"] in ("reel", "guide"):
            pick = [x for x in left if calm(x[1]) and x[1].get("photo") and usable(x[1])]
            if slot["format"] == "guide":
                pick.sort(key=lambda x: x[0]["slug"] not in GUIDE_PAPERS)
            if not pick:
                slot, pick = {**slot, "format": "single"}, left
        if pick:
            left.remove(pick[0])
            a = pick[0][1]
            if slot["at"][11:] > "14" and SAME_DAY.search(f'{a.get("headline", "")} {a.get("dek", "")}'):
                slot = {**slot, "at": slot["at"][:11] + "12" + slot["at"][13:]}  # before it is over
            out.append((slot, *pick[0]))
    return out


def week_best(day, days_items):
    """One story per paper from the seven days up to `day`, strongest first, for the Sunday recap."""
    first = (dt.date.fromisoformat(day) - dt.timedelta(days=6)).isoformat()
    best = {}
    for d, items in days_items.items():
        for p, a in items:
            if first <= d <= day and a.get("photo") and calm(a) and not STALE.search(a["headline"]):
                if p["slug"] not in best or hook_score(a) > hook_score(best[p["slug"]][1]):
                    best[p["slug"]] = (p, a)
    return sorted(best.values(), key=lambda x: -hook_score(x[1]) - PAPER_BASE.get(x[0]["slug"], 0))
