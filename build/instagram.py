#!/usr/bin/env python3
"""Publishes today's Happy Valley Press carousel to Instagram (Instagram API with Instagram Login).

Env: IG_TOKEN (long-lived Instagram user token), optional IG_USER_ID, DRY_RUN=1 to only print.
Reads the built site's ig/index.json (live URL) so image URLs are public before publishing.
"""
import json, os, sys, time, urllib.parse, urllib.request, datetime as dt
from zoneinfo import ZoneInfo

API = "https://graph.instagram.com/v23.0"
SITE = json.load(open(os.path.join(os.path.dirname(__file__), "..", "site.json")))
BASE = SITE["base_url"].rstrip("/")
TOKEN = os.environ.get("IG_TOKEN", "")
DRY = os.environ.get("DRY_RUN") == "1"


def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    if method == "GET":
        req = urllib.request.Request(f"{API}/{path}?{data.decode()}")
    else:
        req = urllib.request.Request(f"{API}/{path}", data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        raise SystemExit(f"Instagram API error {e.code} on {path}: {body}")


def get_json(u):
    with urllib.request.urlopen(u + f"?t={int(time.time())}", timeout=60) as r:
        return json.load(r)


def caption(day, items, tag=True):
    d = dt.date.fromisoformat(day)
    lines = [f"This morning in Happy Valley · {d:%A, %B %-d}", ""]
    icons = {"happy-valley-ledger": "🏈", "old-main-record": "🏛️", "nittany-notebook": "📓",
             "allen-street-social": "🍔", "lab-and-ladder": "🔬"}
    for it in items:
        flag = " [From the publisher]" if it.get("sponsored") else ""
        lines.append(f"{icons.get(it['slug'], '•')} {it['headline']}{flag}")
    credits = [f"{it['paper']}: {it['photo_credit']}" for it in items if it.get("photo_credit")]
    if credits:
        lines += ["", "📷 Photos (cropped): " + "; ".join(credits)]
    lines += ["", "Full stories free at the link in bio: happyvalleypress.github.io",
              "Independent. Not affiliated with Penn State University.", "",
              "#PennState #StateCollege #WeAre #PSU #HappyValley #NittanyLions",
              ] + ([f"hvp-{day}"] if tag else [])
    return "\n".join(lines)[:2150]


def main():
    day = os.environ.get("IG_DAY") or dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    idx = get_json(f"{BASE}/ig/index.json")
    pkg = idx.get(day)
    if not pkg or not pkg["items"]:
        print(f"No articles for {day}; nothing to post."); return
    items = pkg["items"]
    cap = caption(day, items)
    # carousel order (lead story, summary position) is decided at build time by ig_order
    images = [sl["image"] for sl in pkg["slides"]] if pkg.get("slides") else [pkg["cover"]] + [it["image"] for it in items]
    print(cap); print(images)
    if DRY:
        return
    if not TOKEN:
        raise SystemExit("IG_TOKEN secret is missing.")
    me = call("GET", "me", fields="user_id,username")
    uid = os.environ.get("IG_USER_ID") or me.get("user_id") or me.get("id")
    recent = call("GET", f"{uid}/media", fields="caption,timestamp", limit="10").get("data", [])
    if any(f"hvp-{day}" in (m.get("caption") or "") for m in recent):
        print("Already posted today; skipping."); return
    children = []
    for u in images[:10]:
        c = call("POST", f"{uid}/media", image_url=u, is_carousel_item="true")
        children.append(c["id"])
    car = call("POST", f"{uid}/media", media_type="CAROUSEL", children=",".join(children), caption=cap)
    for _ in range(30):
        st = call("GET", car["id"], fields="status_code")
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise SystemExit(f"Container error: {st}")
        time.sleep(5)
    pub = call("POST", f"{uid}/media_publish", creation_id=car["id"])
    print("Published media", pub.get("id"), "as", me.get("username"))
    # Extend the token's life (valid 60 days; refreshing keeps it alive).
    try:
        r = urllib.request.urlopen(f"https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token&access_token={TOKEN}", timeout=30)
        print("Token refreshed, expires_in:", json.load(r).get("expires_in"))
    except Exception as e:
        print("Token refresh failed:", e)


if __name__ == "__main__":
    main()
