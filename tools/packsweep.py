"""Pack tiles.py sweep sheets of one format into 1024x1024 review pages (recon, graphics survey).

Each sheet is a 128-px column strip; strips go top to bottom, then into the next of 8 columns, with a red bar
between sources. Writes OUT/pNN.png and OUT/pages.tsv (page, col, y0, y1, sheet, source, offset) so a reviewer's
"page 3, column 5, y 400" maps back to a source offset: offset + ((y - y0) // 8 * 16 + x // 8) * tile_bytes.
    python -X utf8 tools/packsweep.py work/sweep --fmt snes2 --out work/sweep_pages
"""
import argparse
import csv
import os

from PIL import Image, ImageDraw

W, H, COLS, BAR = 1024, 1024, 8, 2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sweep")
    ap.add_argument("--fmt", default="snes2")
    ap.add_argument("--out", default="work/sweep_pages")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = []
    with open(os.path.join(a.sweep, "index.tsv"), encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            if r["fmt"] == a.fmt:
                rows.append(r)
    page, col, y = 0, 0, 0
    img = Image.new("RGB", (W, H), (40, 0, 40))
    out = []

    def save():
        img.save(os.path.join(a.out, f"p{page:02d}.png"))

    for r in rows:
        sheet = Image.open(os.path.join(a.sweep, r["sheet"])).convert("RGB")
        sy = 0
        while sy < sheet.height:
            if y >= H:
                col += 1
                y = 0
                if col >= COLS:
                    save()
                    page += 1
                    col = 0
                    img = Image.new("RGB", (W, H), (40, 0, 40))
            h = min(sheet.height - sy, H - y)
            img.paste(sheet.crop((0, sy, 128, sy + h)), (col * 128, y))
            off = int(r["offset"], 16) +(sy // 8) * 16 * int(r["tile_bytes"])
            out.append((page, col, y, y + h, r["sheet"], r["source"], f"{off:X}"))
            y += h
            sy += h
        if y < H:
            ImageDraw.Draw(img).rectangle((col * 128, y, col * 128 + 127, min(H, y + BAR) - 1), fill=(255, 0, 0))
        y += BAR
    save()
    with open(os.path.join(a.out, "pages.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("page\tcol\ty0\ty1\tsheet\tsource\toffset_hex\n")
        for o in out:
            f.write("\t".join(map(str, o)) + "\n")
    print(f"{page + 1} pages -> {a.out}")


if __name__ == "__main__":
    main()
