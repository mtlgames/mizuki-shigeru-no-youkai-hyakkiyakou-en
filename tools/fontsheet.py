"""Render the game's 16x16 2bpp text font (as decompressed to WRAM $7E:8000) as a labelled sheet.

Glyph layout (verified from the draw routine at $82:A583): 64 bytes per glyph; bytes 0-31 are the top two
8x8 SNES 2bpp tiles (left, right), bytes 32-63 the bottom two. Glyph n is text code n (0x00-0xEF) or F1 xx
(n = 0x100 + xx).

    python -X utf8 tools/fontsheet.py FONT.bin OUT.png [--from 0] [--to 0x200] [--cols 16] [--zoom 2]

FONT.bin: the 0x8000-byte font (e.g. a WRAM dump sliced at 0x8000), or a full 128 KiB WRAM dump.
"""
import argparse
from PIL import Image, ImageDraw


def tile2bpp(b, off):
    px = [[0] * 8 for _ in range(8)]
    for y in range(8):
        p0, p1 = b[off + y * 2], b[off + y * 2 + 1]
        for x in range(8):
            px[y][x] = ((p0 >> (7 - x)) & 1) | (((p1 >> (7 - x)) & 1) << 1)
    return px


def glyph(font, n):
    g = [[0] * 16 for _ in range(16)]
    base = n * 64
    for t, (ox, oy) in enumerate([(0, 0), (8, 0), (0, 8), (8, 8)]):
        tp = tile2bpp(font, base + t * 16)
        for y in range(8):
            for x in range(8):
                g[oy + y][ox + x] = tp[y][x]
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("font")
    ap.add_argument("out")
    ap.add_argument("--from", dest="lo", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--to", dest="hi", type=lambda s: int(s, 0), default=0x200)
    ap.add_argument("--cols", type=int, default=16)
    ap.add_argument("--zoom", type=int, default=2)
    a = ap.parse_args()
    data = open(a.font, "rb").read()
    if len(data) == 0x20000:
        data = data[0x8000:0x10000]
    n = a.hi - a.lo
    rows = (n + a.cols - 1) // a.cols
    cw, ch = 16 * a.zoom + 4, 16 * a.zoom + 14
    img = Image.new("RGB", (a.cols * cw, rows * ch), (40, 40, 60))
    dr = ImageDraw.Draw(img)
    shades = [(0, 0, 0), (110, 110, 110), (180, 180, 180), (255, 255, 255)]
    for i in range(n):
        code = a.lo + i
        cx, cy = (i % a.cols) * cw, (i // a.cols) * ch
        dr.text((cx + 2, cy), "%03X" % code, fill=(255, 220, 0))
        g = glyph(data, code)
        for y in range(16):
            for x in range(16):
                dr.rectangle([cx + 2 + x * a.zoom, cy + 12 + y * a.zoom,
                              cx + 2 + x * a.zoom + a.zoom - 1, cy + 12 + y * a.zoom + a.zoom - 1],
                             fill=shades[g[y][x]])
    img.save(a.out)
    print(a.out)


if __name__ == "__main__":
    main()
