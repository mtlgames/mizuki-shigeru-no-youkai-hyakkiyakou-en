"""Decode consecutive FF-terminated strings in a ROM range through tbl/jp.tbl (recon).

    python -X utf8 tools/rangedump.py START END [--rom ROM]

START/END are hex file offsets. One line per string: offset, LoROM CPU address, text.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tbl import Table  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("start", type=lambda s: int(s, 16))
    ap.add_argument("end", type=lambda s: int(s, 16))
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    a = ap.parse_args()
    rom = Path(a.rom).read_bytes()
    t = Table.load(Path(__file__).resolve().parent.parent / "tbl/jp.tbl")
    p = a.start
    while p < a.end:
        s, n = t.decode(rom, p, maxlen=400)
        cpu = 0x800000 | ((p >> 15) << 16) | 0x8000 | (p & 0x7FFF)
        print(f"{p:06X}\t{cpu:06X}\t{s}")
        p += n


if __name__ == "__main__":
    main()
