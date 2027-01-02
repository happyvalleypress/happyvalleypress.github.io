#!/usr/bin/env python3
"""Publishes the day's Happy Valley Press Instagram through Buffer: the carousel right away, and
Reels, guides, single posts and Stories scheduled for later the same day (mix and times in ig_order.py).

Buffer connects to Instagram with Instagram's own login, so no Meta developer app is needed.

Env: BUFFER_API_KEY (scopes: account, posts and assets, read and write), DRY_RUN=1 to only
print, IG_DAY=YYYY-MM-DD to post another day (default: today in State College), IG_NOW=reel (or
guide, single, recap) to publish only that format of the day, right away.
Reads the published site's ig/index.json, so every image URL is public before posting.
Safe to run several times a day: whatever is already on Buffer is skipped, and so are slots
whose time has passed. Buffer's free plan holds 10 scheduled posts at a time and allows about
1,000 API requests a month, so images are uploaded once and reused.
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from zoneinfo import ZoneInfo

API = "https://api.buffer.com"
UPLOADS = "https://uploads.buffer.com/uploads/url"
HANDLE = "happyvalleypress"  # never post to any other account connected to Buffer
TZ = ZoneInfo("America/New_York")
MIN_STORIES = 4  # fewer means the morning sync is incomplete; a later run tries again
SITE = json.load(open(os.path.join(os.path.dirname(__file__), "..", "site.json")))
BASE = SITE["base_url"].rstrip("/")
KEY = os.environ.get("BUFFER_API_KEY", "").strip()
DRY = os.environ.get("DRY_RUN") == "1"


def post_json(url, body, headers=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
        "User-Agent": "daily-carousel/1.0", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Buffer error {e.code} on {url}: {e.read().decode(errors='replace')[:1500]}")


def gql(query, **variables):
    r = post_json(API, {"query": query, "variables": variables})
    if r.get("errors"):
        raise SystemExit(f"Buffer API error: {json.dumps(r['errors'])[:1500]}")
    return r["data"]


def get_json(u):
    with urllib.request.urlopen(u + f"?t={int(time.time())}", timeout=60) as r:
        return json.load(r)


def title_line(day):
    return f"This morning in Happy Valley · {dt.date.fromisoformat(day):%A, %B %-d}"


def caption(day, items):
    lines = [title_line(day), ""]
    icons = {"happy-valley-ledger": "🏈", "old-main-record": "🏛️", "nittany-notebook": "📓",
             "allen-street-social": "🍔", "lab-and-ladder": "🔬"}
    for it in items:
        flag = " [From the publisher]" if it.get("sponsored") else ""
        lines.append(f"{icons.get(it['slug'], '•')} {it['headline']}{flag}")
    tail = ["", "Full stories free at the link in bio: happyvalleypress.github.io",
            "Independent. Not affiliated with Penn State University.", "",
            "#PennState #StateCollege #WeAre #PSU #HappyValley"]  # Instagram allows 5 hashtags
    credits = [f"{it['paper']}: {it['photo_credit']}" for it in items if it.get("photo_credit")]
    if credits:
        lines += ["", "📷 Photos (cropped): " + "; ".join(credits)]
    return "\n".join(lines + tail)[:2200]


TAGS = {"happy-valley-ledger": "#PennState #WeAre #PSUAthletics #NittanyLions",
        "old-main-record": "#PennState #StateCollege #HappyValley #PSU",
        "nittany-notebook": "#PennState #PSU #CollegeLife #HappyValley",
        "allen-street-social": "#StateCollege #HappyValley #PennState #DowntownStateCollege",
        "lab-and-ladder": "#PennState #Research #PSU #HappyValley"}


SEND = {"happy-valley-ledger": "Send this to a Penn State fan who needs to see it.",
        "old-main-record": "Send this to someone who lives in State College.",
        "nittany-notebook": "Send this to your roommate.", "allen-street-social": "Send this to your group chat.",
        "lab-and-ladder": "Send this to a friend who would want to know."}


def recap_caption(day, items):
    lines = [f"The week in Happy Valley, in under 20 seconds · {dt.date.fromisoformat(day):%B %-d}", ""]
    lines += [f"{i}. {it['headline']} ({it['paper']})" for i, it in enumerate(items, 1)]
    lines += ["", "Which one did you miss? Every Penn State and State College story is free at the link in bio.",
              "Independent. Not affiliated with Penn State University.", "",
              "📷 Wikimedia Commons, cropped: " + "; ".join(it["photo_credit"] for it in items), "",
              "#PennState #StateCollege #PSU #HappyValley"]
    return "\n".join(lines)[:2200]


def single_caption(it, fmt="single"):
    extra = {"reel": [SEND.get(it["slug"], ""), ""], "guide": ["Save this for later. " + SEND.get(it["slug"], ""), ""]}.get(fmt, [])
    lines = ["[From the publisher] " + it["headline"] if it.get("sponsored") else it["headline"], "",
             it["dek"], "", *extra, f"Full story in {it['paper']}, free at the link in bio.",
             "Independent. Not affiliated with Penn State University."]
    if it.get("photo_credit"):
        lines += ["", f"📷 {it['photo_credit']}, cropped"]
    return "\n".join(lines + ["", TAGS.get(it["slug"], "#PennState")])[:2200]


def find_channel():
    for org in gql("query { account { organizations { id } } }")["account"]["organizations"]:
        q = "query($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service isDisconnected } }"
        for c in gql(q, o=org["id"])["channels"]:
            if c["service"] == "instagram" and c["name"].lstrip("@").lower() == HANDLE:
                if c["isDisconnected"]:
                    raise SystemExit(f"@{HANDLE} is disconnected in Buffer: reconnect it at https://publish.buffer.com/channels")
                return org["id"], c["id"]
    raise SystemExit(f"Instagram @{HANDLE} is not connected to this Buffer account.")


def recent_posts(org, channel):
    q = """query($o: OrganizationId!, $c: [ChannelId!]) {
      posts(first: 40, input: {organizationId: $o, filter: {channelIds: $c},
            sort: [{field: createdAt, direction: desc}]}) { edges { node {
              text status dueAt error { message } metadata { ... on InstagramPostMetadata { type } } } } } }"""
    return [e["node"] for e in gql(q, o=org, c=[channel])["posts"]["edges"]]


def when(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))


def slot_utc(at):
    return dt.datetime.fromisoformat(at).replace(tzinfo=TZ).astimezone(dt.timezone.utc)


def is_taken(posts, kind, due, text=None):
    """True if this slot, or a post with this same text, is already on Buffer (failed ones included:
    a failed post may be half published, so it is reported, never repeated)."""
    for p in posts:
        same_kind = ((p.get("metadata") or {}).get("type") == "story") == (kind == "story")
        if same_kind and p.get("dueAt") and abs((when(p["dueAt"]) - due).total_seconds()) < 60:
            return True
        if text and p["text"].strip() == text.strip():
            return True
    return False


def upload(org, url, name):
    """Buffer copies the image from the site; returns its asset id once it is ready."""
    r = post_json(UPLOADS, {"url": url, "metadata": {"filename": name, "organizationId": org}}, {"Prefer": "wait=60"})
    wait = 5
    while r["status"] == "processing" and wait <= 60:
        time.sleep(wait)
        wait *= 2
        q = "query($o: OrganizationId!, $i: [AssetId!]!) { assets(input: {organizationId: $o, ids: $i}) { edges { node { id status } } } }"
        edges = gql(q, o=org, i=[r["id"]])["assets"]["edges"]
        r = edges[0]["node"] if edges else r
    if r["status"] != "ready":
        raise SystemExit(f"Buffer could not load {url}: {r}")
    return r["id"]


def create(channel, text, asset_ids, kind="post", due=None):
    """kind: post (one image or a carousel), story, or reel (one video; its first frame is the cover)."""
    i = {"text": text, "channelId": channel, "schedulingType": "automatic",
         "mode": "customScheduled" if due else "shareNow",
         "assets": [{"video": {"id": a, "metadata": {"thumbnailOffset": 0}}} if kind == "reel" else {"image": {"id": a}}
                    for a in asset_ids],
         "metadata": {"instagram": {"type": kind, "shouldShareToFeed": kind != "story"}}}
    if due:
        i["dueAt"] = due.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    res = gql("""mutation($i: CreatePostInput!) { createPost(input: $i) {
        ... on PostActionSuccess { post { id } }
        ... on MutationError { message } } }""", i=i)["createPost"]
    if not res.get("post"):
        raise SystemExit(f"Buffer rejected the {kind}: {res.get('message')}")
    return res["post"]["id"]


def wait_published(post_id):
    for _ in range(20):
        p = gql("query($i: PostId!) { post(input: {id: $i}) { status externalLink error { message } } }",
                i=post_id)["post"]
        if p["status"] == "sent":
            print("Published:", p["externalLink"])
            return
        if p["status"] == "error":
            raise SystemExit(f"Instagram did not publish it: {(p['error'] or {}).get('message')}")
        time.sleep(30)
    raise SystemExit("Buffer accepted the post but has not confirmed it after 10 minutes.")


def media(x):
    """URLs of a scheduled item: its video, its images in order, or its one image."""
    return [x["video"]] if x.get("video") else x.get("images") or [x["image"]]


def main():
    now = dt.datetime.now(dt.timezone.utc)
    day = os.environ.get("IG_DAY") or now.astimezone(TZ).date().isoformat()
    pkg = get_json(f"{BASE}/ig/index.json").get(day)
    n = len(pkg["items"]) if pkg else 0
    if n < MIN_STORIES:
        print(f"{n} stories for {day}, need {MIN_STORIES}; nothing posted.")
        return
    cap, slides = pkg["caption"], pkg["slides"]
    later = [(x.get("kind", "post"), x) for x in pkg.get("posts", [])] + [("story", x) for x in pkg.get("stories", [])]
    only = os.environ.get("IG_NOW", "").strip()
    if only:
        later = [(k, x) for k, x in later if x.get("format") == only]
        if not later:
            raise SystemExit(f"No {only} for {day}.")
    print(cap)
    for s in slides:
        print(s["n"], s["image"])
    for kind, x in later:
        print(x.get("format", kind), x["at"], *media(x))
    if DRY:
        return
    if not KEY:
        raise SystemExit("The BUFFER_API_KEY secret is missing.")
    org, channel = find_channel()
    posts = recent_posts(org, channel)
    uploaded, problems = {}, []

    def asset(u):
        if u not in uploaded:
            uploaded[u] = upload(org, u, u.rsplit("/", 1)[1])
        return uploaded[u]

    def attempt(label, fn):  # one failure must not stop the rest of the day
        try:
            fn()
        except SystemExit as err:
            problems.append(f"{label}: {err}")

    carousel = []
    if only:
        now_posts = [(k, x) for k, x in later if not is_taken(posts, k, slot_utc(x["at"]), x["caption"])]
        for kind, x in now_posts:
            attempt(only, lambda: carousel.append(create(channel, x["caption"], [asset(u) for u in media(x)], kind)))
        if not now_posts:
            print(f"The {only} is already on Buffer; skipping.")
        later = []
    elif any(p["text"].startswith(title_line(day)) and p["status"] != "error" for p in posts):
        print("Carousel already posted; skipping.")
    else:
        attempt("carousel", lambda: carousel.append(create(channel, cap, [asset(s["image"]) for s in slides])))
    for kind, x in later:
        due, text = slot_utc(x["at"]), x.get("caption", "")
        label = f"{x.get('format', kind)} {x['slug']} at {x['at']}"
        if is_taken(posts, kind, due, text):
            print(f"{label}: already on Buffer; skipping.")
        elif due < now + dt.timedelta(minutes=10):
            print(f"{label}: time has passed; skipping.")
        else:
            attempt(label, lambda: (create(channel, text, [asset(u) for u in media(x)], kind, due), print(f"Scheduled {label}")))
    for pid in carousel:
        attempt(only or "carousel", lambda: wait_published(pid))
    # Scheduled posts publish hours after this job ends, so a failure shows up in the next run.
    for p in posts:
        if p["status"] == "error" and p.get("dueAt") and now - when(p["dueAt"]) < dt.timedelta(hours=26):
            problems.append(f"not published ({p['dueAt']}): {p['text'][:60]!r}: {(p['error'] or {}).get('message')}")
    if problems:
        raise SystemExit("\n".join(problems))


if __name__ == "__main__":
    main()
