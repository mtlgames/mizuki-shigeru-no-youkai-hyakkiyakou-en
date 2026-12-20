"""Graphics-text redraws (docs/re/graphics.md rows): English from gfx/text.tsv -> tiles, maps and code patches.

    python -X utf8 tools/gfx.py preview [ROW ..]     gfx/out/<row>.png: original beside English, 2x
    python -X utf8 tools/gfx.py list                 rows, status and what each patch writes

Every row is a function returning a Patch: decoded replacements for asset blocks (index -> bytes; the build
recompresses and repoints them) and raw ROM writes (headerless file offset -> bytes, for maps and code operands).
The phase-7 build applies them with apply(); this module never writes the ROM itself.
Lettering: the game's own Latin bitmap (tools/latin.py), 1x, ink index 3 with a 1px shadow in index 1.
"""
import argparse
import struct
import sys
import zlib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import latin  # noqa: E402
import romimg  # noqa: E402

TEXT = ROOT / "gfx" / "text.tsv"
OUT = ROOT / "gfx" / "out"
ROM = ROOT / "rom" / "hyakkiyakou.sfc"


@dataclass
class Patch:
    assets: dict = field(default_factory=dict)   # asset index -> decoded bytes
    rom: list = field(default_factory=list)      # (file offset, bytes)
    previews: list = field(default_factory=list)  # (name, original canvas, english canvas, palette)


def text():
    rows = {}
    for line in TEXT.read_text(encoding="utf8").splitlines()[1:]:
        row, key, _jp, en = line.split("\t")
        rows[(row, key)] = en
    return rows


# ---------- lettering ----------

SMALL = {}  # the Latin font's unstretched 5x7 source rows (9 with descenders), left-aligned like BITMAP
for _row in latin.GLYPHS.strip().splitlines():
    _ch, _hex = _row.split()
    _px = bytes.fromhex(_hex)
    _span = max(_px).bit_length()
    SMALL[latin.CODES[chr(96) if _ch == "grave" else _ch]] = bytes(v << (8 - _span) for v in _px)


def render(s, small=False):
    """Pixel rows (12 high, or 9 for small, 0/1) and width of s in the game's Latin font."""
    codes = latin.encode(s)
    w = sum(latin.WIDTH[c] for c in codes)
    px = [[0] * w for _ in range(9 if small else 12)]
    x = 0
    for c in codes:
        for y, bits in enumerate((SMALL if small else latin.BITMAP).get(c, b"")):
            for b in range(8):
                if bits & (0x80 >> b) and x + b < w:
                    px[y][x + b] = 1
        x += latin.WIDTH[c]
    return px, w


def canvas(w, h):
    return [[0] * w for _ in range(h)]


def draw(cv, s, x, y, ink=3, shadow=1, center=False, small=False):
    px, w = render(s, small)
    if center:
        x = x - w // 2
    for dy, row in enumerate(px):
        for dx, v in enumerate(row):
            if not v:
                continue
            if shadow is not None:
                yy, xx = y + dy + 1, x + dx + 1
                if 0 <= yy < len(cv) and 0 <= xx < len(cv[0]) and cv[yy][xx] == 0:
                    cv[yy][xx] = shadow
            cv[y + dy][x + dx] = ink
    return w


# ---------- tiles ----------

def tile(cv, tx, ty, bpp=2):
    """SNES planar tile: plane pairs (0,1) in bytes 0-15, (2,3) in 16-31."""
    out = bytearray(8 * bpp)
    for r in range(8):
        for b in range(8):
            v = cv[ty * 8 + r][tx * 8 + b]
            for k in range(bpp):
                if v >> k & 1:
                    out[(k // 2) * 16 + r * 2 + (k & 1)] |= 0x80 >> b
    return bytes(out)


def untile(data, t, bpp=2):
    n = 8 * bpp
    return [[sum((data[t * n + (k // 2) * 16 + r * 2 + (k & 1)] >> (7 - b) & 1) << k for k in range(bpp))
             for b in range(8)] for r in range(8)]


class Sheet:
    """Deduplicated tile sheet over a base block: new tiles go only into the free slots; tile 0 stays blank."""

    def __init__(self, base, bpp=2, slots=None):
        self.bpp = bpp
        self.n = 8 * bpp
        self.data_ = bytearray(base)
        self.free = list(slots if slots is not None else range(1, len(base) // self.n))
        self.index = {bytes(self.n): 0}

    def add(self, t):
        if t not in self.index:
            if not self.free:
                raise ValueError("tile sheet full")
            slot = self.free.pop(0)
            self.data_[slot * self.n:(slot + 1) * self.n] = t
            self.index[t] = slot
        return self.index[t]

    def map(self, cv, attr, x0=0, y0=0, w=None, h=None):
        """Map words (row-major) for the w x h tile window of cv at tile (x0, y0)."""
        w = w or len(cv[0]) // 8
        h = h or len(cv) // 8
        words = bytearray()
        for ty in range(y0, y0 + h):
            for tx in range(x0, x0 + w):
                words += struct.pack("<H", self.add(tile(cv, tx, ty, self.bpp)) | attr)
        return bytes(words)

    def data(self):
        return bytes(self.data_)


def map_canvas(tiles, mapbytes, w, h, bpp=2):
    cv = canvas(w * 8, h * 8)
    for i in range(w * h):
        t = struct.unpack_from("<H", mapbytes, i * 2)[0] & 0x3FF
        for r, row in enumerate(untile(tiles, t, bpp)):
            cv[(i // w) * 8 + r][(i % w) * 8:(i % w) * 8 + 8] = row
    return cv


def map_tiles(rom, off, count):
    return {struct.unpack_from("<H", rom, off + i * 2)[0] & 0x3FF for i in range(count)}


# ---------- rows ----------

def lorom(bank, addr):
    return (bank & 0x7F) * 0x8000 + (addr & 0x7FFF)


GREY4 = [(0, 0, 0), (80, 64, 80), (176, 160, 160), (240, 240, 248)]  # boot palette 0, f1000 dump


CREDIT4 = [(0, 0, 0), (72, 72, 72), (144, 152, 144), (184, 184, 184)] + [(255, 0, 255)] * 12  # BG1 palette 6


def boot(rom, assets, t):
    """G2-G4: boot credits and prologue.

    Credits: BG1 4bpp tiles of asset 0x237 (shared with the KSS logo map at $A6:8000, whose tiles are kept), maps
    4x28 at x=14 (`$80:AAE7`, `$80:AB31`: LDA #imm / STA $48,$4A,$4C,$4E). English: a 32x2 map at y=13 (128 bytes,
    inside the original 224-byte map) and the x/y/w/h operands patched. Ink indices 1-3 as the original glyphs.
    Prologue: BG3 2bpp asset 0x238 (only these pages use it), 32x28 map `$A6:8394` rewritten in place.
    """
    p = Patch()
    a6 = lorom(0xA6, 0)
    logo = map_tiles(rom, a6, 18 * 11)
    slots = [i for i in range(1, len(assets[0x237]) // 32) if i not in logo]
    sheet = Sheet(assets[0x237], 4, slots)
    for addr, code, key in [(0x81D4, 0x2AE7, ("G2", "credit")), (0x82B4, 0x2B31, ("G3", "credit"))]:
        cv = canvas(256, 224)
        draw(cv, t[key], 128, 13 * 8 + 2, center=True)
        off = lorom(0xA6, addr)
        old = map_canvas(assets[0x237], rom[off:off + 0xE0], 4, 28, 4)
        p.rom.append((off, sheet.map(cv, 6 << 10, 0, 13, 32, 2)))
        # LDA #$addr at code; LDA #x at +10, #y +15, #w +20, #h +25 (operand one byte in)
        for k, v in enumerate((0, 13, 32, 2)):
            p.rom.append((code + 11 + k * 5, struct.pack("<H", v)))
        p.previews.append((key[0], pad(old, 256, 224, 14 * 8, 0), cv, CREDIT4))
    p.assets[0x237] = sheet.data()

    orig = assets[0x238]
    sheet = Sheet(bytes(len(orig)), 2)
    cv = canvas(256, 224)
    draw(cv, t[("G4", "title")], 128, 76, center=True)
    draw(cv, t[("G4", "line1")], 128, 100, center=True)
    draw(cv, t[("G4", "line2")], 128, 116, center=True)
    off = lorom(0xA6, 0x8394)
    p.rom.append((off, sheet.map(cv, 0x2000)))
    p.previews.append(("G4", map_canvas(orig, rom[off:off + 0x700], 32, 28), cv, GREY4))
    p.assets[0x238] = sheet.data()
    return p


GREY16 = [(i * 17, i * 17, i * 17) for i in range(16)]


def sprite_sheet(data, first, cols, rows, bpp=4, stride=16):
    """Canvas of a cols x rows block of OBJ tiles laid out in VRAM rows of `stride` tiles."""
    cv = canvas(cols * 8, rows * 8)
    for ty in range(rows):
        for tx in range(cols):
            for r, row in enumerate(untile(data, first + ty * stride + tx, bpp)):
                cv[ty * 8 + r][tx * 8:tx * 8 + 8] = row
    return cv


def unsprite(data, cv, first, stride=16, bpp=4):
    out = bytearray(data)
    n = 8 * bpp
    for ty in range(len(cv) // 8):
        for tx in range(len(cv[0]) // 8):
            t = first + ty * stride + tx
            out[t * n:(t + 1) * n] = tile(cv, tx, ty, bpp)
    return bytes(out)


def title(rom, assets, t):
    """G6: title copyright plate, OBJ 4bpp tiles $A0-$BF of asset 0x23A (16x16 sprites, rows 16 tiles apart).

    The plate was seven 16x16 sprites (112 px). Sprite list at file 0x10682 ($82:8682): records x, y, tile, attr;
    seven for the plate (tiles A0-AC, y=$30) then seven at y=$40 on tiles C0-CC, which are blank in this asset.
    English needs 128 px: the last blank record becomes an eighth plate sprite (tile AE) and all eight move 8 px
    left to stay centred. Keeps the original (c)1995 art (x < 40); letters the rest in the small 5x7 Latin font,
    ink F on fill B, no shadow.
    """
    p = Patch()
    data = assets[0x23A]
    old = sprite_sheet(data, 0xA0, 16, 2)
    # right border = old columns 109-111; columns 104-124 take the plain plate column 60 (fill B inside)
    cv = [row[:104] + [row[60] if y < 4 or y > 11 else 0xB for _ in range(21)] + row[109:112]
          for y, row in enumerate(old)]
    for y in range(4, 12):
        for x in range(40, 125):
            cv[y][x] = 0xB
    w = draw(cv, t[("G6", "rest")], 42, 4, ink=0xF, shadow=None, small=True)
    assert 42 + w <= 124, f"G6 text {w}px too wide"
    p.assets[0x23A] = unsprite(data, cv, 0xA0)
    rec = 0x10682  # after the count byte 0x0E
    assert rom[rec:rec + 4] == bytes((0xC8, 0x30, 0xA0, 0x02)) and rom[rec + 52:rec + 56] == bytes((0x28, 0x40, 0xCC, 2))
    for k in range(7):
        p.rom.append((rec + k * 4, bytes(((0xC0 + 16 * k) & 0xFF,))))
    p.rom.append((rec + 52, bytes((0x30, 0x30, 0xAE, 0x02))))
    p.previews.append(("G6", old, cv, GREY16))
    return p


def pad(cv, w, h, x, y):
    out = canvas(w, h)
    for r, row in enumerate(cv):
        out[y + r][x:x + len(row)] = row
    return out


ROWS = {"boot": boot, "title": title}


# ---------- driver ----------

def load():
    rom = ROM.read_bytes()
    entries, blocks = romimg.unpack(rom)
    assets = {e.index: blocks[e.addr].data for e in entries if e.in_rom}
    return rom, assets


def patches(names=None):
    rom, assets = load()
    t = text()
    return {n: f(rom, assets, t) for n, f in ROWS.items() if not names or n in names}


def apply(rom, patch, relocate=None):
    """Write a patch onto rom: raw writes, then each asset recompressed into its original stream's space.

    A stream that no longer fits is handed to relocate(rom, index, stream) -> bytes (the build's free-space
    writer); without one it is an error.
    """
    import kss
    out = bytearray(rom)
    for off, data in patch.rom:
        out[off:off + len(data)] = data
    entries, blocks = romimg.unpack(rom)
    for index, data in patch.assets.items():
        block = blocks[entries[index].addr]
        stream = kss.compress(data)
        if len(stream) <= len(block.stream):
            out[block.off:block.off + len(stream)] = stream
        elif relocate:
            out = bytearray(relocate(bytes(out), index, stream))
        else:
            raise ValueError(f"asset {index:03X}: {len(stream)} bytes > {len(block.stream)} in place")
        got, _ = kss.decompress(out, block.off) if len(stream) <= len(block.stream) else (data, 0)
        assert got == data, f"asset {index:03X} does not decode back"
    return bytes(out)


GFX_POOL = (0x1F0000, 0x200000)  # banks $BE-$BF of the 2 MiB image (marker: B0-B1 text pools, B4-BB font)


def pool_relocator(start=GFX_POOL[0], end=GFX_POOL[1]):
    """relocate() for apply(): bump-allocate streams in GFX_POOL (no bank crossing) and repoint the directory."""
    state = {"at": start}

    def relocate(rom, index, stream):
        out = bytearray(rom) + bytes(max(0, end - len(rom)))
        at = state["at"]
        if (at & 0x7FFF) + len(stream) > 0x8000:
            at = (at | 0x7FFF) + 1
        if at + len(stream) > end:
            raise ValueError("graphics pool full")
        out[at:at + len(stream)] = stream
        entries = romimg.directory(rom)
        old = entries[index].addr
        addr = 0x800000 | (at // 0x8000) << 16 | 0x8000 | (at & 0x7FFF)
        for e in entries:
            if e.in_rom and e.addr == old:
                struct.pack_into("<HH", out, e.entry_off, addr & 0xFFFF, e.w2)
                struct.pack_into("<H", out, e.entry_off + 6, (e.bank & 0xFF00) | addr >> 16)
        state["at"] = at + len(stream)
        import kss
        assert kss.decompress(out, at)[0] == kss.decompress(stream, 0)[0]
        return bytes(out)
    return relocate


def png(path, cvs, pal, zoom=2, gap=8):
    h = max(len(c) for c in cvs)
    w = sum(len(c[0]) for c in cvs) + gap * (len(cvs) - 1)
    raw = bytearray()
    for y in range(h * zoom):
        raw.append(0)
        line = bytearray()
        for i, c in enumerate(cvs):
            row = c[y // zoom] if y // zoom < len(c) else [0] * len(c[0])
            for v in row:
                line += bytes(pal[v]) * zoom
            if i < len(cvs) - 1:
                line += bytes((64, 0, 64)) * gap * zoom
        raw += line
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    w *= zoom
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h * zoom, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["preview", "list", "rom"])
    ap.add_argument("rows", nargs="*")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.cmd == "rom":
        # graphics-only test ROM (Japanese text): build/hyakkiyakou_gfx.sfc
        rom = ROM.read_bytes()
        relocate = pool_relocator()
        for p in patches(a.rows).values():
            rom = apply(rom, p, relocate)
        path = ROOT / "build" / "hyakkiyakou_gfx.sfc"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(rom)
        print(f"wrote {path.relative_to(ROOT)}")
        return
    for name, p in patches(a.rows).items():
        print(f"{name}: assets {', '.join(f'{i:03X}' for i in p.assets)}; {len(p.rom)} ROM writes")
        if a.cmd == "preview":
            for row, old, new, pal in p.previews:
                path = OUT / f"{row}.png"
                png(path, [old, new], pal)
                print(f"  {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
