#!/usr/bin/env python3
"""Import the Italian strings of an existing translation pack into loc/.

Used once, to start from bonzo's "Victory Conditions Overhaul - Traduzione
in Italiano" (workshop 3586561916). Keys already in loc/ are overwritten.
The English baseline in source/ is taken from the parent pack given with
--parent (default: the subscribed workshop copy), because the English the
old pack was translated from is not stored in it. Run tools/check.py
afterwards to catch strings whose numbers or tags no longer match.

Usage: tools/import_pack.py PATH_TO_TRANSLATION.pack [--parent PATH]
"""
import argparse

from vcoloc import (SOURCE_DIR, SOURCE_HEADER, Pack, decode_loc, load_loc_dir,
                    load_source_dir, parent_pack_path, read_parent, save_loc_table,
                    table_of, write_tsv)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack")
    ap.add_argument("--parent")
    args = ap.parse_args()

    parent_en = {k: en for rows in read_parent(Pack(parent_pack_path(args.parent))).values()
                 for k, en, _ in rows}
    pack = Pack(args.pack)
    loc = load_loc_dir()
    src = load_source_dir()
    total = 0
    for name in pack.names(".loc"):
        table = table_of(name)
        rows = loc.setdefault(table, {})
        srows = src.setdefault(table, {})
        for key, text, tooltip in decode_loc(pack.read(name)):
            rows[key] = (key, text, tooltip)
            if key in parent_en:
                srows[key] = parent_en[key]
            total += 1
    for table, rows in loc.items():
        save_loc_table(table, list(rows.values()))
    for table, rows in src.items():
        if rows:
            write_tsv(SOURCE_DIR / f"{table}.tsv", SOURCE_HEADER, [[k, v] for k, v in rows.items()])
    print(f"imported {total} strings from {len(pack.names('.loc'))} tables; now run tools/sync.py")


if __name__ == "__main__":
    main()
