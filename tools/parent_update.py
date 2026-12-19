#!/usr/bin/env python3
"""Has VCO been updated on the Workshop since the translation was synced?

Asks Steam's public API (no key needed) for the parent mod's last update
time and compares it with "steam_time_updated" in parent.json, which
tools/sync.py records. Used daily by .github/workflows/vco-update.yml; it
also works by hand.

Exit status: 0 = up to date, 10 = VCO has been updated, 1 = error.
With --github-output FILE, writes updated=/date=/title= lines for Actions.

Usage: tools/parent_update.py [--github-output FILE]
"""
import argparse
import datetime
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.steampowered.com/ISteamRemoteStorage/GetPublishedFileDetails/v1/"


def workshop_details(workshop_id: str) -> dict:
    data = urllib.parse.urlencode({"itemcount": 1, "publishedfileids[0]": workshop_id}).encode()
    with urllib.request.urlopen(API, data=data, timeout=30) as r:
        details = json.load(r)["response"]["publishedfiledetails"][0]
    if details.get("result") != 1:
        raise RuntimeError(f"Steam did not return item {workshop_id} (result {details.get('result')})")
    return details


def day(ts: int) -> str:
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--github-output", type=Path)
    args = ap.parse_args()

    parent = json.loads((ROOT / "parent.json").read_text(encoding="utf-8"))
    synced = parent.get("steam_time_updated")
    if not synced:
        print("parent.json has no steam_time_updated: run tools/sync.py first", file=sys.stderr)
        return 1
    try:
        d = workshop_details(parent["workshop_id"])
    except Exception as e:  # network or API trouble: report, don't open an issue
        print(f"error: {e}", file=sys.stderr)
        return 1

    now = int(d["time_updated"])
    updated = now > int(synced)
    print(f"{d['title']}: last updated {day(now)}, translation synced to {day(int(synced))}"
          + (" -> UPDATE AVAILABLE" if updated else " -> up to date"))
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as f:
            f.write(f"updated={'true' if updated else 'false'}\n")
            f.write(f"date={day(now)}\n")
            f.write(f"synced={day(int(synced))}\n")
    return 10 if updated else 0


if __name__ == "__main__":
    sys.exit(main())
