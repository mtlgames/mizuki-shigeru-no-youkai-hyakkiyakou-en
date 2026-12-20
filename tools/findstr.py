"""Find every ROM offset of a Japanese string encoded through tbl/jp.tbl.

    python -X utf8 tools/findstr.py WORD [WORD..] [--rom rom/hyakkiyakou.sfc] [--ctx 0]

--ctx N also decodes from N bytes before each hit through the next {end}.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tbl import Table  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words", nargs="+")
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    ap.add_argument("--ctx", type=int, default=0)
    a = ap.parse_args()
    rom = Path(a.rom).read_bytes()
    t = Table.load(Path(__file__).resolve().parent.parent / "tbl/jp.tbl")
    for w in a.words:
        pat = t.encode(w)
        i = rom.find(pat)
        hits = 0
        while i >= 0:
            hits += 1
            line = f"{w}\t{i:06X}"
            if a.ctx:
                try:
                    s, _ = t.decode(rom, i - a.ctx, maxlen=200)
                    line += "\t" + s
                except ValueError:
                    line += "\t(no end)"
            print(line)
            i = rom.find(pat, i + 1)
        if not hits:
            print(f"{w}\t-")


if __name__ == "__main__":
    main()
