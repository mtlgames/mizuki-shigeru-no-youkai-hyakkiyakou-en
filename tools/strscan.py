"""Recon: scan the whole ROM for FF-terminated strings in the text encoding (tbl/jp.tbl), outside known ranges.

    python -X utf8 tools/strscan.py [ROM] [--min 3] [--out work/strscan.tsv]

A candidate is a run of glyph codes (kana 10-AF, F1 xx kanji, punctuation, digits) of at least --min glyphs,
at least half of them kana or kanji, ending in FF. Prints offset, length and decoded text. Data, not proof:
check each hit against a pointer table or a reader in the emulator before relying on it.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tbl import Table  # noqa: E402

KNOWN = [(0x12BBA, 0x14B75)]  # main message block (docs/re/text.md)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", nargs="?", default="rom/hyakkiyakou.sfc")
    ap.add_argument("--min", type=int, default=3)
    ap.add_argument("--out", default="work/strscan.tsv")
    a = ap.parse_args()
    rom = Path(a.rom).read_bytes()
    t = Table.load(Path(__file__).resolve().parent.parent / "tbl/jp.tbl")
    hits = []
    i = 0
    n = len(rom)
    while i < n:
        j, glyphs, kana = i, 0, 0
        ok = False
        while j < n:
            b = rom[j]
            if b == 0xFF:
                ok = True
                break
            if b == 0xF1 and j + 1 < n and rom[j + 1] < 0xF0:
                glyphs += 1
                kana += 1
                j += 2
                continue
            if 0x10 <= b <= 0xAF:
                glyphs += 1
                kana += 1
            elif b == 0x00 or 0xB0 <= b <= 0xE3 or b in (0xFA, 0xFB, 0xFC, 0xFD, 0xFE) or 0xF3 <= b <= 0xF7 or b == 0xF9:
                glyphs += 1
            else:
                break
            j += 1
        if ok and glyphs >= a.min and kana * 2 >= glyphs and not any(lo <= i < hi for lo, hi in KNOWN):
            s, used = t.decode(rom, i)
            hits.append((i, used, s))
            i = j + 1
        else:
            i += 1
    Path(a.out).write_text("".join(f"{o:06X}\t{u}\t{s}\n" for o, u, s in hits), encoding="utf-8")
    print(f"{len(hits)} candidates -> {a.out}")


if __name__ == "__main__":
    main()
