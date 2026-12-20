"""Find pointer tables into a run of FF-terminated strings (recon).

Lists the string starts in START..END (file offsets), then every ROM place where 16-bit LE pointers (bank-local
LoROM addresses) or 24-bit pointers to those starts sit in runs of --run or more consecutive table slots
(stride 2, 3 or 4 bytes).
    python -X utf8 tools/ptrfind.py START END [--run 3] [--rom rom/hyakkiyakou.sfc]
"""
import argparse
from collections import defaultdict


def starts(rom, a, b):
    out, p = [a], a
    while p < b:
        if rom[p] == 0xFF:
            if p + 1 < b:
                out.append(p + 1)
        elif rom[p] in (0xF1, 0xF8):
            p += 1
        p += 1
    return out


def cpu(off):
    return (0x80 + off // 0x8000) << 16 | 0x8000 | (off & 0x7FFF)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("start")
    ap.add_argument("end")
    ap.add_argument("--run", type=int, default=3)
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    s = starts(rom, int(a.start, 16), int(a.end, 16))
    targets = {cpu(o) & 0xFFFF: o for o in s}
    print(f"{len(s)} strings")
    for stride in (2, 3, 4):
        for phase in range(stride):
            run = []
            for p in range(phase, len(rom) - 1, stride):
                v = rom[p] | rom[p + 1] << 8
                if v in targets:
                    run.append(p)
                    continue
                if len(run) >= a.run:
                    print(f"stride {stride}: table {run[0]:06X} ({cpu(run[0]):06X}) .. {run[-1]:06X}, {len(run)} hits, "
                          f"first -> {targets[rom[run[0]] | rom[run[0] + 1] << 8]:06X}")
                run = []


if __name__ == "__main__":
    main()
