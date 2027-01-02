#!/usr/bin/env python3
"""Prints how the recent @happyvalleypress posts are doing (format, time, metrics), to decide what
to post more of. Read only. Run it from the "Post daily Instagram carousel" workflow, report = 1."""
import instagram as ig


def main():
    org, channel = ig.find_channel()
    q = """query($o: OrganizationId!, $c: [ChannelId!], $a: String) {
      posts(first: 50, after: $a, input: {organizationId: $o, filter: {channelIds: $c, status: [sent, error]},
            sort: [{field: dueAt, direction: desc}]}) { pageInfo { endCursor hasNextPage } edges { node {
              text status sentAt externalLink assets { type } error { message }
              metadata { ... on InstagramPostMetadata { type } }
              metrics { type value } } } } }"""
    after = None
    for _ in range(3):
        page = ig.gql(q, o=org, c=[channel], a=after)["posts"]
        for e in page["edges"]:
            p = e["node"]
            kind = (p.get("metadata") or {}).get("type") or "post"
            if kind == "post" and len(p["assets"]) > 1:
                kind = "carousel"
            when = ig.when(p["sentAt"]).astimezone(ig.TZ).strftime("%a %b %d %H:%M") if p["sentAt"] else "-"
            m = " ".join(f"{x['type']}={x['value']:g}" for x in p["metrics"] or [])
            print(f"{when} | {kind:8} | {p['status']} | {p['text'][:60]!r} | {m} | {p['externalLink'] or (p['error'] or {}).get('message')}")
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]


if __name__ == "__main__":
    main()
