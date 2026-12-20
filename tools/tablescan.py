"""Blind scan for 16-bit pointer tables into FF-terminated text in the same LoROM bank (recon).

A table is --min or more consecutive 16-bit LE words, each pointing ($8000-$FFFF) into its own bank at a string
that decodes through tbl/jp.tbl to {end} within 96 bytes, holds no unknown byte, and is mostly kana/kanji.
    python -X utf8 tools/tablescan.py [--min 4] [--out work/tablescan.tsv]
Output: one line per table (offset, CPU address, entries, first/last string offset, first string) and a summary
of the text ranges the tables cover.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tbl import Table  # noqa: E402


def good_string(t, rom, off, cache):
    if off in cache:
        return cache[off]
    r = None
    try:
        s, n = t.decode(rom, off, maxlen=96)
        body = s[:-5] if s.endswith("{end}") else s
        if "[" not in body and n >= 2 and body:
            jp = sum(1 for c in body if "\u3040" <= c <= "\u30ff" or "\u4e00" <= c <= "\u9fff")
            if jp >= max(1, len(body.replace("{", "").replace("}", "")) // 3):
                r = (s, n)
    except ValueError:
        pass
    cache[off] = r
    return r


def packed(run, cache):
    """Real tables point at strings stored back to back: most sorted targets start where the previous one ended."""
    offs = sorted({x[1] for x in run})
    links = sum(1 for a, b in zip(offs, offs[1:]) if 0 <= b - (a + cache[a][1]) <= 2)
    return links >= 0.75 * (len(offs) - 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    ap.add_argument("--min", type=int, default=4)
    ap.add_argument("--out", default="work/tablescan.tsv")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    t = Table.load(Path(__file__).resolve().parent.parent / "tbl" / "jp.tbl")
    cache = {}
    tables = []
    for bank in range(len(rom) // 0x8000):
        base = bank * 0x8000
        for phase in (0, 1):
            run = []
            p = base + phase
            while p < base + 0x8000 - 1:
                v = rom[p] | rom[p + 1] << 8
                ok = v >= 0x8000 and good_string(t, rom, base + (v & 0x7FFF), cache)
                if ok:
                    run.append((p, base + (v & 0x7FFF)))
                if not ok or p + 2 >= base + 0x8000 - 1:
                    if len(run) >= a.min and packed(run, cache) and len({x[1] for x in run}) >= a.min // 2:
                        tables.append(run)
                    if not ok:
                        run = []
                p += 2
    tables.sort()
    covered = set()
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("table\tcpu\tentries\tstr_lo\tstr_hi\tfirst\n")
        for run in tables:
            offs = [x[1] for x in run]
            for o in offs:
                covered.update(range(o, o + cache[o][1]))
            p = run[0][0]
            cpu = (0x80 + p // 0x8000) << 16 | 0x8000 | (p & 0x7FFF)
            f.write(f"{p:06X}\t{cpu:06X}\t{len(run)}\t{min(offs):06X}\t{max(offs):06X}\t{cache[offs[0]][0][:40]}\n")
    # merge covered bytes into ranges
    rng, prev = [], None
    for o in sorted(covered):
        if prev is not None and o <= prev + 8:
            rng[-1][1] = o
        else:
            rng.append([o, o])
        prev = o
    print(f"{len(tables)} tables -> {a.out}")
    for lo, hi in rng:
        if hi - lo >= 16:
            print(f"text {lo:06X}-{hi:06X} ({hi - lo + 1} bytes)")


if __name__ == "__main__":
    main()
