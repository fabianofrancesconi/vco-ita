#!/usr/bin/env python3
"""Compare every Italian string with the English it was translated from.

ERROR  markup differs: [[col:..]], [[img:..]], [[url:..]], {{tr:..}}, %n/%s/%d/%2
       and closing tags must be identical and in the same quantity, or the
       game shows broken text, missing icons or dead links.
WARN   the numbers differ (usually an outdated value: the parent changed a
       bonus or a turn count), or the string is still in English.

Checks loc/ against source/, plus the filled rows in todo/.
--requeue sends every flagged loc/ string back to todo/ (as "changed", with
the current Italian alongside) by marking its English baseline as unknown.

Usage: tools/check.py [--warnings] [--requeue]   (exit status 1 if there are errors)
"""
import argparse
import re
import sys
from collections import Counter

from vcoloc import (SOURCE_DIR, SOURCE_HEADER, TODO_DIR, TODO_HEADER, load_loc_dir,
                    load_source_dir, read_tsv, write_tsv)

UNKNOWN = "?"   # English baseline of a string that must be revised

MARKUP = re.compile(r"\[\[(?:col|img|url):[^\]]*\]\]|\[\[/?(?:col|img|url|i|b)\]\]|\{\{tr:[^}]*\}\}|%[a-zA-Z0-9]")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def numbers(s: str) -> Counter:
    # "1,000" / "1.000" / "1000" all count as 1000; markup is ignored
    s = MARKUP.sub(" ", s)
    return Counter(n.replace(",", "").replace(".", "") for n in NUMBER.findall(s))


# character names and epithets are kept in English, as in the original translation
KEEP_ENGLISH_TABLES = {"vco_names"}


def compare(key, en, it, table=""):
    issues = []
    a, b = Counter(MARKUP.findall(en)), Counter(MARKUP.findall(it))
    if a != b:
        missing = a - b
        extra = b - a
        issues.append(("ERROR", f"markup: missing {dict(missing)} extra {dict(extra)}"))
    na, nb = numbers(en), numbers(it)
    if na != nb:
        issues.append(("WARN", f"numbers: en {sorted(na.elements())} it {sorted(nb.elements())}"))
    if en == it and len(re.sub(MARKUP, "", en).split()) > 3 and table not in KEEP_ENGLISH_TABLES:
        issues.append(("WARN", "still in English"))
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--warnings", action="store_true", help="also list warnings, not just count them")
    ap.add_argument("--requeue", action="store_true", help="send flagged loc/ strings back to todo/ (run sync.py next)")
    args = ap.parse_args()

    pairs = []
    src = load_source_dir()
    for table, rows in load_loc_dir().items():
        for key, (_, it, _) in rows.items():
            if src.get(table, {}).get(key, UNKNOWN) != UNKNOWN:
                pairs.append((f"loc/{table}", key, src[table][key], it))
    for p in sorted(TODO_DIR.glob("*.tsv")):
        for key, _st, en, _oe, _oi, it in read_tsv(p, TODO_HEADER):
            if it.strip():
                pairs.append((f"todo/{p.stem}", key, en, it))

    errors = warnings = 0
    requeue = set()
    for where, key, en, it in pairs:
        for level, msg in compare(key, en, it, where.split("/", 1)[1]):
            if where.startswith("loc/"):
                requeue.add((where[4:], key))
            if level == "ERROR":
                errors += 1
            else:
                warnings += 1
            if level == "ERROR" or args.warnings:
                print(f"{level} {where} {key}: {msg}")
    print(f"checked {len(pairs)} strings: {errors} errors, {warnings} warnings")
    if args.requeue and requeue:
        for table in {t for t, _ in requeue}:
            rows = src[table]
            for t, key in requeue:
                if t == table:
                    rows[key] = UNKNOWN
            write_tsv(SOURCE_DIR / f"{table}.tsv", SOURCE_HEADER, [[k, v] for k, v in rows.items()])
        print(f"requeued {len(requeue)} strings; run tools/sync.py")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
