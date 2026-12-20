"""List free-space candidates: runs of 0x00 or 0xFF of at least --min bytes (LoROM banks of 0x8000).

A run is a candidate, not free space: trap-fill it and tour before use (docs/re/freespace.md).
    python -X utf8 tools/freespace.py [--rom rom/hyakkiyakou.sfc] [--min 0x100]
"""
import argparse


def runs(rom, minlen):
    i, n = 0, len(rom)
    while i < n:
        b = rom[i]
        if b in (0x00, 0xFF):
            j = i
            while j < n and rom[j] == b and (j // 0x8000) == (i // 0x8000):
                j += 1
            if j - i >= minlen:
                yield i, j - i, b
            i = j
        else:
            i += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    ap.add_argument("--min", default="0x100")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    total = 0
    for off, ln, b in runs(rom, int(a.min, 0)):
        bank = 0x80 + off // 0x8000
        cpu = bank << 16 | 0x8000 | (off & 0x7FFF)
        end_of_bank = (off + ln) % 0x8000 == 0
        print(f"{off:06X}\t${cpu:06X}\t{ln:#06x}\t{b:02X}\t{'bank end' if end_of_bank else ''}")
        total += ln
    print(f"total {total:#x} bytes in candidates")


if __name__ == "__main__":
    main()
