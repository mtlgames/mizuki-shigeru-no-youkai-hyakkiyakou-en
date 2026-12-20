"""Print a board area's square-type grid from the ROM (read-only analysis).

The landing code reads the square under a player through the area table $8B:801C (4 bytes per area, indexed by
$7F:9C04): [ptr+2] -> map; map[0] = width; square (x, y) = map[2 + y*width + x], low 5 bits = type
(0x10-0x15 shop, 0x16-0x1D path markers, docs/re/debug.md).

    python -X utf8 tools/boardmap.py [AREA ...] [--rom rom/hyakkiyakou.sfc] [--find 0x10-0x15]
"""
import argparse


def lorom(addr):
    return ((addr >> 16) & 0x7F) * 0x8000 + (addr & 0x7FFF)


def word(d, o):
    return d[o] | d[o + 1] << 8


def area_map(d, area):
    e = lorom(0x8B801C) + area * 4
    ptr = word(d, e) | d[e + 2] << 16
    hdr = word(d, lorom(ptr) + 2)  # [ptr+2]: 16-bit pointer to the map, same bank
    m = lorom((ptr & 0xFF0000) | hdr)
    width = d[m]
    return m, width


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("areas", nargs="*", type=lambda s: int(s, 0), default=list(range(8)))
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    ap.add_argument("--rows", type=int, default=40)
    ap.add_argument("--find", default="", help="type range lo-hi: list squares with that type")
    a = ap.parse_args()
    d = open(a.rom, "rb").read()
    lo = hi = None
    if a.find:
        lo, hi = (int(x, 0) for x in a.find.split("-"))
    for area in a.areas:
        try:
            m, w = area_map(d, area)
        except IndexError:
            print(f"area {area}: not a valid area (pointer outside the ROM)")
            continue
        print(f"area {area}: map at file 0x{m:06X}, width {w}")
        if not w:
            continue
        for y in range(a.rows):
            row = d[m + 2 + y * w: m + 2 + (y + 1) * w]
            if lo is not None:
                for x, b in enumerate(row):
                    if lo <= (b & 0x1F) <= hi:
                        print(f"  x={x} y={y} byte=0x{b:02X} type=0x{b & 0x1F:02X}")
            else:
                print("  " + " ".join(f"{b & 0x1F:02X}" if b else ".." for b in row))


if __name__ == "__main__":
    main()
