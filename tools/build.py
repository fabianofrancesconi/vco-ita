#!/usr/bin/env python3
"""Build dist/!vco_ita.pack from loc/*.tsv.

Each loc/<table>.tsv becomes text\\db\\!<table>.loc. The "!" keeps the files
separate from the parent's own text\\db\\<table>.loc: the game merges both,
our rows win for the keys we translate, and anything not translated yet
falls back to the parent's English.

Usage: tools/build.py [--out PATH] [--copy-to DIR]
"""
import argparse
import shutil
from pathlib import Path

from vcoloc import DIST_DIR, LOC_PREFIX, PACK_NAME, ROOT, encode_loc, load_loc_dir, write_pack


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DIST_DIR / PACK_NAME)
    ap.add_argument("--copy-to", type=Path, help="also copy the pack and its preview image into this folder (e.g. the game's data folder)")
    args = ap.parse_args()

    files = {"license.txt": (ROOT / "LICENSE").read_bytes()}
    count = 0
    for table, rows in load_loc_dir().items():
        if rows:
            files[f"{LOC_PREFIX}{table}.loc"] = encode_loc(list(rows.values()))
            count += len(rows)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_pack(args.out, files)
    print(f"wrote {args.out} ({count} strings, {len(files) - 1} tables, {args.out.stat().st_size} bytes)")
    if args.copy_to:
        shutil.copy2(args.out, args.copy_to / args.out.name)
        print(f"copied to {args.copy_to / args.out.name}")
        preview = ROOT / "workshop" / (args.out.stem + ".png")
        if preview.exists():
            shutil.copy2(preview, args.copy_to / preview.name)
            print(f"copied the preview image to {args.copy_to / preview.name}")


if __name__ == "__main__":
    main()
