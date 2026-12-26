#!/usr/bin/env python3
"""Publishes today's Happy Valley Press carousel to Instagram through Buffer.

Buffer connects to Instagram with Instagram's own login, so no Meta developer app is needed.

Env: BUFFER_API_KEY (scopes: account, posts and assets, read and write), DRY_RUN=1 to only
print, IG_DAY=YYYY-MM-DD to post another day (default: today in State College).
Reads the published site's ig/index.json, so every image URL is public before posting.
Safe to run several times a day: a day that is already on Buffer is skipped.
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


def find_channel():
    for org in gql("query { account { organizations { id } } }")["account"]["organizations"]:
        q = "query($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service isDisconnected } }"
        for c in gql(q, o=org["id"])["channels"]:
            if c["service"] == "instagram" and c["name"].lstrip("@").lower() == HANDLE:
                if c["isDisconnected"]:
                    raise SystemExit(f"@{HANDLE} is disconnected in Buffer: reconnect it at https://publish.buffer.com/channels")
                return org["id"], c["id"]
    raise SystemExit(f"Instagram @{HANDLE} is not connected to this Buffer account.")


def already_posted(org, channel, day):
    q = """query($o: OrganizationId!, $c: [ChannelId!]) {
      posts(first: 20, input: {organizationId: $o, filter: {channelIds: $c},
            sort: [{field: createdAt, direction: desc}]}) { edges { node { text status } } } }"""
    return any(e["node"]["text"].startswith(title_line(day)) and e["node"]["status"] != "error"
               for e in gql(q, o=org, c=[channel])["posts"]["edges"])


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


def main():
    day = os.environ.get("IG_DAY") or dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    pkg = get_json(f"{BASE}/ig/index.json").get(day)
    n = len(pkg["items"]) if pkg else 0
    if n < MIN_STORIES:
        print(f"{n} stories for {day}, need {MIN_STORIES}; nothing posted.")
        return
    cap, slides = pkg["caption"], pkg["slides"]
    print(cap)
    for s in slides:
        print(s["n"], s["image"])
    if DRY:
        return
    if not KEY:
        raise SystemExit("The BUFFER_API_KEY secret is missing.")
    org, channel = find_channel()
    if already_posted(org, channel, day):
        print("Already posted today; skipping.")
        return
    assets = [{"image": {"id": upload(org, s["image"], s["file"])}} for s in slides]
    res = gql("""mutation($i: CreatePostInput!) { createPost(input: $i) {
        ... on PostActionSuccess { post { id } }
        ... on MutationError { message } } }""", i={
        "text": cap, "channelId": channel, "schedulingType": "automatic", "mode": "shareNow", "assets": assets,
        "metadata": {"instagram": {"type": "post", "shouldShareToFeed": True}}})["createPost"]
    if not res.get("post"):
        raise SystemExit(f"Buffer rejected the post: {res.get('message')}")
    for _ in range(40):
        p = gql("query($i: PostId!) { post(input: {id: $i}) { status externalLink error { message } } }",
                i=res["post"]["id"])["post"]
        if p["status"] == "sent":
            print("Published:", p["externalLink"])
            return
        if p["status"] == "error":
            raise SystemExit(f"Instagram did not publish it: {(p['error'] or {}).get('message')}")
        time.sleep(15)
    raise SystemExit("Buffer accepted the post but has not confirmed it after 10 minutes.")


if __name__ == "__main__":
    main()
