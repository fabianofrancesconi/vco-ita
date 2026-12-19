#!/usr/bin/env python3
"""Terminology aids for translators. Nothing produced here is committed.

  tools/glossary.py build
      Pair the game's official English and Italian texts (local_en.pack and
      local_it.pack from your WH3 install) by key into cache/official.tsv.
      The texts are Creative Assembly's: keep them local (cache/ is
      git-ignored).

  tools/glossary.py context TABLE [--limit N] [--offset N]
      For every row of todo/TABLE.tsv print the English, the game's own Italian
      when VCO overrides a string of the game, the official Italian
      for names and terms found in it (lords, factions, regions, units,
      items...), and the closest strings already translated in this mod
      (translation memory), so new text reuses the established wording.

  tools/glossary.py term WORDS...
      Look up an English term: official Italian renderings and how this
      mod's translation already says it.
"""
import argparse
import re
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from vcoloc import (DEFAULT_GAME_DATA, ROOT, TODO_DIR, TODO_HEADER, Pack, decode_loc,
                    load_loc_dir, load_source_dir, read_tsv, write_tsv)

CACHE = ROOT / "cache"
OFFICIAL = CACHE / "official.tsv"
MARKUP = re.compile(r"\[\[[^\]]*\]\]|\{\{[^}]*\}\}|%[a-zA-Z0-9]")


def build():
    en = {}
    p = Pack(DEFAULT_GAME_DATA / "local_en.pack")
    for name in p.names(".loc"):
        for k, t, _ in decode_loc(p.read(name)):
            en[k] = t
    p = Pack(DEFAULT_GAME_DATA / "local_it.pack")
    rows = []
    for name in p.names(".loc"):
        for k, t, _ in decode_loc(p.read(name)):
            if k in en and en[k].strip() and t.strip():
                rows.append([k, en[k], t])
    write_tsv(OFFICIAL, ["key", "english", "italian"], rows)
    print(f"{len(rows)} official string pairs -> {OFFICIAL}")


def clean(s):
    return MARKUP.sub("", s).strip()


def load_terms():
    """English term -> Counter of official Italian renderings (short strings only)."""
    terms = defaultdict(Counter)
    for _k, en, it in read_tsv(OFFICIAL, ["key", "english", "italian"]):
        en, it = clean(en), clean(it)
        if not en or len(en) > 40 or len(en.split()) > 5 or not en[0].isupper():
            continue
        if any(c in en for c in ".:!?") or "\n" in en:
            continue
        terms[en][it] += 1
    return terms


def find_terms(text, terms, max_words=5):
    words = re.findall(r"[A-Za-zÀ-ÿ'’-]+", clean(text))
    found, i = [], 0
    while i < len(words):
        for n in range(min(max_words, len(words) - i), 0, -1):
            cand = " ".join(words[i:i + n])
            if cand in terms and (n > 1 or cand[0].isupper()):
                found.append(cand)
                i += n
                break
        else:
            i += 1
    return list(dict.fromkeys(found))


def memory():
    """(english, italian, key) pairs already translated in this mod."""
    src = load_source_dir()
    out = []
    for table, rows in load_loc_dir().items():
        for k, (_, it, _) in rows.items():
            en = src.get(table, {}).get(k)
            if en and en != "?":
                out.append((en, it, k))
    return out


def similar(text, mem, n=2):
    t = clean(text)
    tw = set(t.lower().split())
    scored = []
    for en, it, k in mem:
        ew = set(clean(en).lower().split())
        if not ew or not tw:
            continue
        j = len(tw & ew) / len(tw | ew)
        if j > 0.25:
            scored.append((j, en, it, k))
    scored.sort(reverse=True)
    best = []
    for j, en, it, k in scored[:12]:
        r = SequenceMatcher(None, t, clean(en)).ratio()
        best.append((r, en, it, k))
    best.sort(reverse=True)
    return [b for b in best[:n] if b[0] > 0.45]


def official_for(term, terms):
    off = ", ".join(f"{it}" + (f" ×{c}" if c > 1 else "") for it, c in terms[term].most_common(3))
    return off


def official_indexes():
    by_key, by_en = {}, defaultdict(Counter)
    for k, en, it in read_tsv(OFFICIAL, ["key", "english", "italian"]):
        by_key[k] = (en, it)
        by_en[en][it] += 1
    return by_key, by_en


def context(table, limit, offset):
    terms = load_terms()
    mem = memory()
    by_key, by_en = official_indexes()
    path = TODO_DIR / f"{table}.tsv"
    if not path.exists():
        print(f"nothing left to translate in {table}")
        return
    rows = read_tsv(path, TODO_HEADER)
    rows = [r for r in rows if not r[5].strip()][offset:offset + limit]
    seen = {}
    for key, status, en, old_en, old_it, _ in rows:
        if en in seen and status == "new":
            print(f"### {key} [{status}] same English as {seen[en]}\n")
            continue
        seen[en] = key
        print(f"### {key} [{status}]")
        print(f"EN: {en}")
        if status == "changed":
            print(f"OLD-IT: {old_it}")
        if key in by_key:   # VCO overrides one of the game's own strings
            oen, oit = by_key[key]
            if oen != en:
                print(f"  GAME-EN: {oen}")
            print(f"  GAME-IT: {oit}")
        elif en in by_en:   # the game has the very same English text
            print(f"  GAME-SAME-EN: {by_en[en].most_common(1)[0][0]}")
        for term in find_terms(en, terms):
            print(f"  term: {term} => {official_for(term, terms)}")
        for r, men, mit, mk in similar(en, mem, n=1):
            if men == en:
                print(f"  EXACT: {mit}")
            else:
                print(f"  tm {r:.2f}: {men}\n        => {mit}")
        print()


def term(words):
    q = " ".join(words)
    terms = load_terms()
    for t in [t for t in terms if q.lower() in t.lower()][:15]:
        print(f"official: {t} => {official_for(t, terms)}")
    ql = q.lower()
    hits = [(en, it) for en, it, _ in memory() if ql in en.lower()]
    print(f"\nin this mod: {len(hits)} strings contain '{q}'")
    for en, it in hits[:8]:
        print(f"  EN: {clean(en)[:160]}\n  IT: {clean(it)[:160]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    c = sub.add_parser("context")
    c.add_argument("table")
    c.add_argument("--limit", type=int, default=50)
    c.add_argument("--offset", type=int, default=0)
    t = sub.add_parser("term")
    t.add_argument("words", nargs="+")
    a = ap.parse_args()
    if a.cmd == "build":
        build()
    elif a.cmd == "context":
        context(a.table, a.limit, a.offset)
    else:
        term(a.words)


if __name__ == "__main__":
    main()
