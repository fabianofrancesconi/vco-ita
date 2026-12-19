#!/usr/bin/env python3
"""Bring the translation in line with the current parent mod.

1. Rows in todo/*.tsv whose "italian" column is filled are merged into
   loc/ (the translation) and source/ (the English they were made from).
2. Every key of the parent mod is checked:
     - not translated yet               -> todo, status "new"
     - English empty                    -> skipped
     - English changed since translated -> todo, status "changed"
       (old English and current Italian are shown alongside, to revise from;
       the current Italian stays in loc/ until the revision is merged)
3. Keys that the parent no longer has are dropped from loc/ and source/.
4. loc/ and source/ are rewritten in the parent's table and row order, so
   git diffs stay small and keys follow the parent if it moves them.

Usage: tools/sync.py [--parent PATH_TO_victory_conditions_overhaul.pack]
"""
import argparse
import json
import datetime

from vcoloc import (LOC_DIR, SOURCE_DIR, TODO_DIR, ROOT, SOURCE_HEADER, TODO_HEADER,
                    Pack, load_loc_dir, load_source_dir, parent_pack_path, read_parent,
                    read_tsv, save_loc_table, write_tsv)



def steam_time_updated(parent_path):
    """Steam's update time for the parent version just synced, for
    tools/parent_update.py. Taken from the Workshop only if Steam's file
    size matches the local pack + preview (i.e. the local copy is the
    current one); otherwise the previous value is kept."""
    previous = None
    pj = ROOT / "parent.json"
    if pj.exists():
        previous = json.loads(pj.read_text(encoding="utf-8")).get("steam_time_updated")
    try:
        from parent_update import workshop_details
        d = workshop_details("3140200173")
    except Exception as e:
        print(f"note: could not ask Steam for VCO's update time ({e}); keeping the previous one")
        return previous
    local = parent_path.stat().st_size
    png = parent_path.with_suffix(".png")
    if png.exists():
        local += png.stat().st_size
    if int(d["file_size"]) != local:
        print("note: the local VCO pack is not the Workshop's current version "
              "(let Steam update it); keeping the previous update time")
        return previous
    return int(d["time_updated"])

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--parent", help="path to the parent mod's pack")
    args = ap.parse_args()

    parent_path = parent_pack_path(args.parent)
    parent = read_parent(Pack(parent_path))

    italian = {k: r for t in load_loc_dir().values() for k, r in t.items()}
    english = {k: en for t in load_source_dir().values() for k, en in t.items()}

    # 1. absorb finished todo rows
    merged = 0
    for p in sorted(TODO_DIR.glob("*.tsv")):
        for key, _status, en, _old_en, _old_it, it in read_tsv(p, TODO_HEADER):
            if it.strip():
                italian[key] = (key, it, False)   # tooltip flag is taken from the parent below
                english[key] = en
                merged += 1

    # 2-4. walk the parent
    parent_keys = set()
    counts = {"new": 0, "changed": 0, "translated": 0}
    TODO_DIR.mkdir(exist_ok=True)
    for old in TODO_DIR.glob("*.tsv"):
        old.unlink()
    for table, rows in parent.items():
        loc_rows, src_rows, todo_rows = [], [], []
        for key, en, tooltip in rows:
            parent_keys.add(key)
            if not en.strip() and key not in italian:
                continue   # nothing to translate: the parent's empty string is used
            if key in italian:
                done_en = english.get(key)
                if done_en is not None and done_en != en:
                    todo_rows.append([key, "changed", en, done_en, italian[key][1], ""])
                    counts["changed"] += 1
                else:
                    counts["translated"] += 1
                # keep the Italian until a revision replaces it
                loc_rows.append((key, italian[key][1], tooltip))
                src_rows.append([key, done_en if done_en is not None else en])
            else:
                todo_rows.append([key, "new", en, "", "", ""])
                counts["new"] += 1
        if loc_rows:
            save_loc_table(table, loc_rows)
            write_tsv(SOURCE_DIR / f"{table}.tsv", SOURCE_HEADER, src_rows)
        else:
            for d in (LOC_DIR, SOURCE_DIR):
                (d / f"{table}.tsv").unlink(missing_ok=True)
        if todo_rows:
            write_tsv(TODO_DIR / f"{table}.tsv", TODO_HEADER, todo_rows)

    for d in (LOC_DIR, SOURCE_DIR):   # tables the parent dropped entirely
        for p in d.glob("*.tsv"):
            if p.stem not in parent:
                p.unlink()

    removed = sorted(k for k in italian if k not in parent_keys)
    (ROOT / "parent.json").write_text(json.dumps({
        "workshop_id": "3140200173",
        "pack_size": parent_path.stat().st_size,
        "pack_mtime": datetime.datetime.fromtimestamp(parent_path.stat().st_mtime).isoformat(timespec="seconds"),
        "keys": len(parent_keys),
        "steam_time_updated": steam_time_updated(parent_path),
    }, indent=2) + "\n", encoding="utf-8")

    print(f"merged from todo: {merged}")
    print(f"translated: {counts['translated']}  new: {counts['new']}  "
          f"changed: {counts['changed']}  removed: {len(removed)}")
    for k in removed:
        print(f"  removed (no longer in parent): {k}")


if __name__ == "__main__":
    main()
