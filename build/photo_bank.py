#!/usr/bin/env python3
"""Refreshes photo_bank.json, the committed pool of openly licensed Wikimedia Commons photos
each paper rotates through (see photos.pick). Run by hand when the pool needs new photos:

    python3 build/photo_bank.py            # all papers
    python3 build/photo_bank.py lab-and-ladder

It reads build/photo_bank_queries.json, searches Commons slowly (the API rate-limits shared
IPs), keeps only reusable licenses (photos.search already filters them) and stores the
credit data with topic tags. Files listed under "_exclude" (wrong place,
logos, other schools) are never added. The daily build then needs no Commons searches to vary photos.
"""
import json, re, sys, time
from pathlib import Path
import photos

ROOT = Path(__file__).resolve().parent.parent
QUERIES = json.loads((ROOT / "build" / "photo_bank_queries.json").read_text())
OUT = ROOT / "photo_bank.json"


def main(only):
    photos.PATIENCE = 6
    bank = json.loads(OUT.read_text()) if OUT.exists() else {}
    for slug, entries in QUERIES.items():
        if slug.startswith("_") or (only and slug not in only):
            continue
        taken = {i["file"] for s, items in bank.items() if s != slug for i in items} | set(QUERIES.get("_exclude", []))
        pool, seen = [], set()
        for ent in entries:
            got = 0
            for info in photos.search(ent["q"], limit=30):
                if info["file"] in seen or info["file"] in taken:
                    continue
                tags = sorted(set(re.findall(r"[a-z0-9]+", ent["q"].lower())) - photos.STOP | set(ent.get("tags", [])))
                seen.add(info["file"])
                pool.append({**info, "query": ent["q"], "tags": tags})
                got += 1
                if got >= ent.get("n", 2):
                    break
            print(f"{slug}: {ent['q']!r} -> {got}", flush=True)
            time.sleep(1.5)
        if pool:
            bank[slug] = pool
            OUT.write_text(json.dumps(bank, indent=1, ensure_ascii=False) + "\n")
    print({s: len(v) for s, v in bank.items()})


if __name__ == "__main__":
    main(set(sys.argv[1:]))
