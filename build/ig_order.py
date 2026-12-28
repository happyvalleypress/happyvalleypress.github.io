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


# ---------------------------------------------------------------- posts and stories through the day
# Base times (State College) for the single posts and for the Instagram Stories; each day moves
# them by up to JITTER minutes so the account does not post on the dot.
POST_TIMES = ["10:20", "13:05", "16:30", "19:25"]
STORY_TIMES = ["12:00", "17:45", "20:50"]
JITTER = 25
# Stories go out now and then, not daily: weights for 0, 1 or 2 stories in a day.
STORY_COUNT = ([0, 1, 2], [30, 45, 25])


def _at(rng, day, hhmm):
    h, m = map(int, hhmm.split(":"))
    t = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(h, m)) + dt.timedelta(minutes=rng.randint(-JITTER, JITTER))
    return t.strftime("%Y-%m-%dT%H:%M")


def schedule(day):
    """Local times for the day's single posts and stories. It depends only on the date, so a
    second run finds the same slots taken and never posts twice."""
    rng = random.Random("hvp-" + day)
    posts = [_at(rng, day, t) for t in POST_TIMES]
    n = rng.choices(*STORY_COUNT)[0]
    times = sorted(rng.sample(STORY_TIMES, n))
    kinds = rng.sample(["photo", "card"], 2)
    return {"posts": posts, "stories": [{"at": _at(rng, day, t), "kind": k} for t, k in zip(times, kinds)]}
