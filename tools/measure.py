"""Verify that actual SNES ink matches the build's advance widths, including the last glyph."""
from functools import lru_cache

from PIL import Image

from latin import BITMAP, WIDTH, encode, width
from marker import ROOT


@lru_cache(maxsize=64)
def raster(path):
    with Image.open(path) as image:
        # The text palette's foreground is pale pink. Exclude the red cursor.
        data = image.convert("L").point(lambda p: int(p > 160)).tobytes()
        return tuple(data[i:i+image.width] for i in range(0, len(data), image.width))


def find(path, text):
    """Exact match of the scanlines, including spaces. Return the physical screen position."""
    rows = [bytearray(width(text)) for _ in range(12)]
    x = 0
    for code in encode(text):
        for y, bits in enumerate(BITMAP.get(code, ())):
            for bit in range(8):
                if bits & (128 >> bit):
                    rows[y][x+bit] = 1
        x += WIDTH[code]
    screen = raster(path)
    anchor = max(range(len(rows)), key=lambda n: sum(rows[n]))
    for y in range(len(screen)-len(rows)+1):
        x = screen[y+anchor].find(rows[anchor])
        while x >= 0:
            if all(screen[y+n][x:x+len(row)] == row for n, row in enumerate(rows)):
                return x, y
            x = screen[y+anchor].find(rows[anchor], x+1)
    return None


def check(text, limits):
    raster.cache_clear()
    proofs, failures = {}, []
    for record in text.read_text(encoding="utf8").splitlines()[1:]:
        ident, group, jp, en = record.split("\t")
        pixels, height, path = limits[group]
        lines = en.split(r"\n")
        extra = 8 if group in ("inventory", "shop_item", "item", "item_list") else 0
        if any(width(line)+extra > pixels for line in lines):
            failures.append(f"{ident} exceeds {pixels}px in {group}")
        if len(lines) > height*(1+jp.count("{wait}")) and not ident.endswith("#14F"):
            failures.append(f"{ident} exceeds {height} lines per page in {group}")
        if group in proofs:
            continue
        for line in lines:
            # Grid cells have individual bearings. Check the hint in its reserved space.
            sample = "Select>" if group == "grid" else line.lstrip()
            pos = find(ROOT/path, sample)
            if pos:
                proofs[group] = (ident, *pos, width(sample), sample)
                break
    for group in limits.keys()-proofs.keys():
        failures.append(f"{group}: no complete marker line found in {limits[group][2]}")
    folder = ROOT/"work"/"qa"/"marker"
    torture = "".join(map(chr, range(32, 127)))+"  End"
    for i, sample in enumerate((torture[:32], torture[32:64], torture[64:])):
        pos = find(folder/"opening_page2"/"final.png", sample)
        if pos != (32, 169+16*i):
            failures.append(f"ASCII row {i+1} at {pos}, missing or misplaced ink")
    with (folder/"measured.tsv").open("w", encoding="utf8", newline="\n") as out:
        print("group\tid\tx\ty\tadvance\tline", file=out)
        for key, proof in sorted(proofs.items()):
            print(key, *proof, file=out, sep="\t")
    if failures:
        raise ValueError("\n".join(failures))
    print(f"matched {len(proofs)} in-game markers and all 95 printable ASCII glyphs")
