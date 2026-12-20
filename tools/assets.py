"""List the asset directory at $8C:8000 (0x2B5 entries of 8 bytes; reader $80:D2FF).

Entry: +0 ptr (16-bit), +2 word -> $0604, +4 word -> $0602 (0 = take the compressed path), +6 bank (16-bit).
    python -X utf8 tools/assets.py [--rom rom/hyakkiyakou.sfc] [--out work/assets.tsv]
"""
import argparse
import struct

DIR_OFF = 0x60000  # $8C:8000
COUNT = 0x2B5


def lorom(addr):
    return ((addr & 0x7F0000) >> 1) | (addr & 0x7FFF)


def entries(rom):
    for i in range(COUNT):
        ptr, w2, w4, bank = struct.unpack_from("<HHHH", rom, DIR_OFF + i * 8)
        addr = (bank & 0xFF) << 16 | ptr
        yield i, addr, w2, w4, bank


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    ap.add_argument("--out", default="work/assets.tsv")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    rows = sorted(entries(rom), key=lambda e: e[1])
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("id\taddr\toff\tw2\tw4\tbank\tgap_to_next\n")
        for n, (i, addr, w2, w4, bank) in enumerate(rows):
            nxt = rows[n + 1][1] if n + 1 < len(rows) else None
            gap = (lorom(nxt) - lorom(addr)) if nxt and addr >= 0x800000 else ""
            f.write(f"{i:03X}\t{addr:06X}\t{lorom(addr):06X}\t{w2:04X}\t{w4:04X}\t{bank:04X}\t{gap}\n")
    print(f"{COUNT} entries -> {a.out}")


if __name__ == "__main__":
    main()
