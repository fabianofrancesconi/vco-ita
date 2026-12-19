"""Shared helpers: PFH5 pack read/write, .loc encode/decode, TSV I/O.

Total War: WARHAMMER III packs (PFH5) are a header, a file index and the
concatenated file bodies. Mod packs written here are always uncompressed.
"""
from __future__ import annotations

import os
import struct
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOC_DIR = ROOT / "loc"          # Italian text, one TSV per .loc file
SOURCE_DIR = ROOT / "source"    # English text each translation was made from
TODO_DIR = ROOT / "todo"        # strings waiting for translation
DIST_DIR = ROOT / "dist"

PACK_NAME = "!vco_ita.pack"
LOC_PREFIX = "text\\db\\!"      # "!" so our loc files never collide with the parent's

DEFAULT_WORKSHOP = Path(os.environ.get(
    "WH3_WORKSHOP", "/mnt/d/SteamLibrary/steamapps/workshop/content/1142710"))
DEFAULT_GAME_DATA = Path(os.environ.get(
    "WH3_DATA", "/mnt/d/SteamLibrary/steamapps/common/Total War WARHAMMER III/data"))
PARENT_ID = "3140200173"
PARENT_PACK = "victory_conditions_overhaul.pack"

# ---------------------------------------------------------------- packs

PFH5 = b"PFH5"
FLAG_INDEX_TIMESTAMPS = 0x40
PACK_TYPE_MOD = 3


class Pack:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        if self.data[:4] != PFH5:
            raise ValueError(f"{path}: not a PFH5 pack ({self.data[:4]!r})")
        flags, pi_count, _pi_size, fi_count, _fi_size = struct.unpack_from("<5I", self.data, 4)
        off = 0x1C
        for _ in range(pi_count):  # dependency pack names
            off = self.data.index(b"\0", off) + 1
        entries = []
        for _ in range(fi_count):
            size, = struct.unpack_from("<I", self.data, off)
            off += 4
            if flags & FLAG_INDEX_TIMESTAMPS:
                off += 4
            compressed = self.data[off]
            off += 1
            end = self.data.index(b"\0", off)
            entries.append((self.data[off:end].decode("utf-8"), size, compressed))
            off = end + 1
        self.files: dict[str, tuple[int, int, int]] = {}
        for name, size, compressed in entries:
            self.files[name] = (off, size, compressed)
            off += size

    def names(self, suffix: str = "") -> list[str]:
        return [n for n in self.files if n.lower().endswith(suffix)]

    def read(self, name: str) -> bytes:
        pos, size, compressed = self.files[name]
        raw = self.data[pos:pos + size]
        if not compressed:
            return raw
        # CA compressed entries: u32 uncompressed size, then a zstd frame.
        if raw[4:8] != b"\x28\xb5\x2f\xfd":
            raise NotImplementedError(f"{name}: unsupported compression")
        return subprocess.run(["zstd", "-d", "-c", "-q"], input=raw[4:],
                              check=True, capture_output=True).stdout


def write_pack(path: Path, files: dict[str, bytes]) -> None:
    names = sorted(files, key=str.lower)
    index = bytearray()
    for n in names:
        index += struct.pack("<I", len(files[n])) + b"\0" + n.encode("utf-8") + b"\0"
    header = PFH5 + struct.pack("<6I", PACK_TYPE_MOD, 0, 0, len(names), len(index), int(time.time()))
    with open(path, "wb") as f:
        f.write(header)
        f.write(index)
        for n in names:
            f.write(files[n])

# ---------------------------------------------------------------- .loc

Row = tuple[str, str, bool]   # key, text, tooltip


def decode_loc(raw: bytes) -> list[Row]:
    if raw[:6] != b"\xff\xfeLOC\0":
        raise ValueError("not a .loc file")
    _version, count = struct.unpack_from("<II", raw, 6)
    off = 14
    rows = []
    for _ in range(count):
        fields = []
        for _ in range(2):
            n, = struct.unpack_from("<H", raw, off)
            off += 2
            fields.append(raw[off:off + 2 * n].decode("utf-16-le"))
            off += 2 * n
        rows.append((fields[0], fields[1], bool(raw[off])))
        off += 1
    return rows


def encode_loc(rows: list[Row]) -> bytes:
    out = bytearray(b"\xff\xfeLOC\0")
    out += struct.pack("<II", 1, len(rows))
    for key, text, tooltip in rows:
        for s in (key, text):
            enc = s.encode("utf-16-le")
            out += struct.pack("<H", len(enc) // 2) + enc
        out.append(1 if tooltip else 0)
    return bytes(out)

# ---------------------------------------------------------------- TSV
# One row per string: key <TAB> text [<TAB> extra...]. Newlines, tabs and
# backslashes inside text are escaped so every string stays on one line.

def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace("\t", "\\t").replace("\r", "\\r").replace("\n", "\\n")


def unesc(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == "\\" and i + 1 < len(s):
            out.append({"n": "\n", "t": "\t", "r": "\r", "\\": "\\"}.get(s[i + 1], "\\" + s[i + 1]))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def read_tsv(path: Path, header: list[str]) -> list[list[str]]:
    lines = Path(path).read_text(encoding="utf-8").split("\n")
    if lines[0].split("\t") != header:
        raise ValueError(f"{path}: expected header {header}, got {lines[0]!r}")
    rows = []
    for ln, line in enumerate(lines[1:], 2):
        if not line:
            continue
        cols = line.split("\t")
        if len(cols) != len(header):
            raise ValueError(f"{path}:{ln}: expected {len(header)} columns, got {len(cols)}")
        rows.append([unesc(c) for c in cols])
    return rows


def write_tsv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "\n".join("\t".join(esc(c) for c in r) for r in rows)
    path.write_text("\t".join(header) + "\n" + body + ("\n" if rows else ""), encoding="utf-8")


LOC_HEADER = ["key", "text", "tooltip"]
SOURCE_HEADER = ["key", "english"]
TODO_HEADER = ["key", "status", "english", "old_english", "old_italian", "italian"]


def load_loc_dir(d: Path = LOC_DIR) -> dict[str, dict[str, Row]]:
    """{table: {key: row}} from a directory of loc TSVs."""
    out = {}
    for p in sorted(d.glob("*.tsv")):
        out[p.stem] = {r[0]: (r[0], r[1], r[2] == "true") for r in read_tsv(p, LOC_HEADER)}
    return out


def save_loc_table(table: str, rows: list[Row], d: Path = LOC_DIR) -> None:
    write_tsv(d / f"{table}.tsv", LOC_HEADER, [[k, t, "true" if tip else "false"] for k, t, tip in rows])


def load_source_dir() -> dict[str, dict[str, str]]:
    out = {}
    for p in sorted(SOURCE_DIR.glob("*.tsv")):
        out[p.stem] = {k: en for k, en in read_tsv(p, SOURCE_HEADER)}
    return out


def table_of(pack_path: str) -> str:
    """text\\db\\!vco_effects.loc -> vco_effects"""
    name = pack_path.replace("/", "\\").rsplit("\\", 1)[-1]
    return name[:-4].lstrip("!")


def parent_pack_path(arg: str | None) -> Path:
    return Path(arg) if arg else DEFAULT_WORKSHOP / PARENT_ID / PARENT_PACK


def read_parent(pack: Pack) -> dict[str, list[Row]]:
    """{table: [rows in parent order]} for every .loc in the parent mod."""
    return {table_of(n): decode_loc(pack.read(n)) for n in sorted(pack.names(".loc"))}
