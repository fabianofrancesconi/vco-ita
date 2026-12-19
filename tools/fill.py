#!/usr/bin/env python3
"""Fill the "italian" column of todo/*.tsv from a translation list.

The list is a UTF-8 file of "key<TAB>italian" lines (escaped like the other
TSVs: \\n for a newline). Keys are looked up in every todo table. Lines
starting with "#" and blank lines are ignored.

Usage: tools/fill.py LIST.tsv [LIST2.tsv ...]
"""
import sys

from vcoloc import TODO_DIR, TODO_HEADER, read_tsv, unesc, write_tsv


def main():
    given = {}
    for path in sys.argv[1:]:
        for ln, line in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
            if not line.strip() or line.startswith("#"):
                continue
            key, sep, text = line.partition("\t")
            if not sep or not text.strip():
                sys.exit(f"{path}:{ln}: expected key<TAB>italian")
            given[key] = unesc(text)
    used = set()
    for p in sorted(TODO_DIR.glob("*.tsv")):
        rows = read_tsv(p, TODO_HEADER)
        changed = False
        for r in rows:
            if r[0] in given:
                r[5] = given[r[0]]
                used.add(r[0])
                changed = True
        if changed:
            write_tsv(p, TODO_HEADER, rows)
    unknown = sorted(set(given) - used)
    print(f"filled {len(used)} rows")
    for k in unknown:
        print(f"  not in todo: {k}")
    sys.exit(1 if unknown else 0)


if __name__ == "__main__":
    main()
