"""Recon dump of the main message table ($82:A7AC, 0x207 16-bit pointers into bank $82; docs/re/text.md).

    python -X utf8 tools/msgdump.py [ROM] [--out work/msgdump.tsv]

Prints the roundtrip result (encode(decode()) == ROM bytes) and writes id, file offset, text per line.
"""
import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tbl import Table  # noqa: E402

TABLE, COUNT = 0x127AC, 0x207


def lorom(addr):
    return ((addr & 0x7F0000) >> 1) | (addr & 0x7FFF)


def messages(rom):
    for i in range(COUNT):
        p = struct.unpack_from("<H", rom, TABLE + 2 * i)[0]
        yield i, lorom(0x820000 | p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", nargs="?", default="rom/hyakkiyakou.sfc")
    ap.add_argument("--out", default="work/msgdump.tsv")
    a = ap.parse_args()
    rom = Path(a.rom).read_bytes()
    t = Table.load(Path(__file__).resolve().parent.parent / "tbl/jp.tbl")
    lines, bad, lo, hi = [], 0, 1 << 30, 0
    for i, off in messages(rom):
        s, n = t.decode(rom, off)
        if t.encode(s) != rom[off:off + n]:
            bad += 1
            print(f"roundtrip mismatch {i:03X} @ {off:06X}")
        lo, hi = min(lo, off), max(hi, off + n)
        lines.append(f"{i:03X}\t{off:06X}\t{s}")
    Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{COUNT} messages, {bad} roundtrip mismatches, text {lo:06X}-{hi:06X} -> {a.out}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
