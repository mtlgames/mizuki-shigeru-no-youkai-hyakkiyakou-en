"""Write decompressed asset blocks by directory index, for graphics work.

    python -X utf8 tools/assetdump.py 213 238 220-22C --out work/gfx/src

Each asset goes to OUT/<idx>.bin (hex index, decoded bytes); prints index, ROM address, size and VRAM word (w2).
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import romimg  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def ids(specs):
    for spec in specs:
        a, _, b = spec.partition("-")
        yield from range(int(a, 16), int(b or a, 16) + 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--rom", default=ROOT / "rom" / "hyakkiyakou.sfc")
    ap.add_argument("--out", default=ROOT / "work" / "gfx" / "src")
    a = ap.parse_args()
    entries, blocks = romimg.unpack(Path(a.rom).read_bytes())
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for i in ids(a.ids):
        e = entries[i]
        if not e.in_rom:
            print(f"{i:03X} WRAM {e.addr:06X}")
            continue
        data = blocks[e.addr].data
        (out / f"{i:03X}.bin").write_bytes(data)
        print(f"{i:03X} {e.addr:06X} {len(data):#x} bytes vram_w {e.w2:04X} {'raw' if e.w4 else 'packed'}")


if __name__ == "__main__":
    main()
