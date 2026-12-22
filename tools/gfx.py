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
    masks: dict = field(default_factory=dict)    # asset index -> new skip mask (kss.decompress_mask form)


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


def render(s, small=False, scale=1):
    """Pixel rows (12 high, or 9 for small, 0/1) and width of s in the game's Latin font, scaled up by scale."""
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
    if scale > 1:
        px = [[v for v in row for _ in range(scale)] for row in px for _ in range(scale)]
    return px, w * scale


def canvas(w, h):
    return [[0] * w for _ in range(h)]


def draw(cv, s, x, y, ink=3, shadow=1, center=False, small=False, scale=1):
    px, w = render(s, small, scale)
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
    Prologue and intro story: see intro_pages(). Asset 0x238 (their shared Japanese glyph sheet) becomes blank.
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

    intro_pages(p, rom, assets[0x238], t)
    p.assets[0x238] = bytes(len(assets[0x238]))
    return p


# The story the game plays when nobody presses Start: 15 full-screen BG3 pages (prologue G4 + G14), 32x28 raw-word
# maps $A6:8394 + n*$700, each copied by its own `JSL $80E4A5` in the boot code. Code offset of each `LDA #map`:
INTRO_MAP, INTRO_MAP_SIZE = 0x8394, 0x700
INTRO_CODE = (0x2B7B, 0x2C7D, 0x2D0D, 0x2E55, 0x2EDB, 0x2F3C, 0x2F9D, 0x2FFE, 0x30D2, 0x3133, 0x3194, 0x31F5, 0x329C,
              0x3361, 0x3400)
INTRO_HOOK = 0xBD8400       # tools/vwf.asm intro_page: uploads the page's tiles, then does the $80:E4A5 map copy
INTRO_BANK = 0x1F8000       # $BF:8000: 15 x (map address, tile address, tile bytes) words, then the raw 2bpp tiles
INTRO_TILE_MAX = 0x0C00     # the NMI's VRAM queue stops a frame's transfers at this size ($80:8EC9)


def intro_text(t):
    """[(speaker, line, ..)] per page; G4 is page 1, G14 pages 2-15."""
    return [tuple(t[("G4", k)] for k in ("title", "line1", "line2"))] + [
        tuple(t[("G14", f"p{n:02d}")].split("/")) for n in range(2, len(INTRO_CODE) + 1)]


def intro_pages(p, rom, orig, t):
    """All pages share one 512-tile sheet in the original; English needs ~3x that, so each page brings its own tiles."""
    table, tiles = b"", b""
    base = (INTRO_BANK & 0x7FFF | 0x8000) + 6 * len(INTRO_CODE)
    for n, (code, lines) in enumerate(zip(INTRO_CODE, intro_text(t), strict=True)):
        addr = INTRO_MAP + n * INTRO_MAP_SIZE
        want = b"\xa9" + struct.pack("<H", addr) + b"\x85\x70\xa9\xa6\x00\x85\x72"
        call = code + 0x23
        if rom[code:code + len(want)] != want or rom[call:call + 4] != b"\x22\xa5\xe4\x80":
            raise ValueError(f"intro page {n + 1}: unexpected code at {code:#x}")
        cv = canvas(256, 224)
        for line, y in zip(lines, (76, 100, 116)):
            draw(cv, line, 128, y, center=True)
        sheet = Sheet(bytes(0x2000), 2)
        off = lorom(0xA6, addr)
        p.rom.append((off, sheet.map(cv, 0x2000)))
        used = sheet.data()[16:16 * len(sheet.index)]    # tile 0 stays the blank one already in VRAM
        if len(used) >= INTRO_TILE_MAX:
            raise ValueError(f"intro page {n + 1}: {len(used)} tile bytes, max {INTRO_TILE_MAX}")
        table += struct.pack("<3H", addr, base + len(tiles), len(used))
        tiles += used
        p.rom.append((call + 1, INTRO_HOOK.to_bytes(3, "little")))
        name = "G4" if n == 0 else f"G14_p{n + 1:02d}"
        p.previews.append((name, map_canvas(orig, rom[off:off + INTRO_MAP_SIZE], 32, 28), cv, GREY4))
    if len(table) + len(tiles) > 0x8000:
        raise ValueError(f"intro tiles: {len(table) + len(tiles):#x} bytes do not fit bank $BF")
    p.rom.append((INTRO_BANK, table + tiles))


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
    # right border = old columns 109-111 at x=118..120 (121px plate: 1px margin both sides of ink x=4..116)
    cv = [row[:104] + [row[60] if y < 4 or y > 11 else 0xB for _ in range(14)] + row[109:112] + [0] * 7
          for y, row in enumerate(old)]
    for y in range(3, 12):
        for x in range(40, 118):
            cv[y][x] = 0xB
    w = draw(cv, t[("G6", "rest")], 42, 4, ink=0xF, shadow=None, small=True)
    assert 42 + w <= 118, f"G6 text {w}px too wide"
    p.assets[0x23A] = unsprite(data, cv, 0xA0)
    rec = 0x10682  # after the count byte 0x0E
    assert rom[rec:rec + 4] == bytes((0xC8, 0x30, 0xA0, 0x02)) and rom[rec + 52:rec + 56] == bytes((0x28, 0x40, 0xCC, 2))
    for k in range(7):
        p.rom.append((rec + k * 4, bytes(((0xC4 + 16 * k) & 0xFF,))))
    p.rom.append((rec + 52, bytes((0x34, 0x30, 0xAE, 0x02))))
    p.previews.append(("G6", old, cv, GREY16))
    return p


STAFF4 = [(0, 0, 0), (240, 200, 200), (128, 128, 128), (0, 0, 0)]  # BG3 palette 0, ending_staff dump


def staff(rom, assets, t):
    """G9: ten staff-credit pages. BG3 2bpp asset 0x213 (a kana font loaded only by the staff routine, $84:E269)
    and ten 32x28 maps listed at $84:E30C (long pointers, stride 4; $A5:9D5C.. stride $700), attr $2000.

    The asset is rebuilt from blank: each page is lettered on a 256x224 canvas, its lines centred on the rows
    the Japanese used (each line was a 16 px row pair), ink 1 with the shadow in index 2 like the original
    glyphs, and every map rewritten in place.
    """
    p = Patch()
    orig = assets[0x213]
    sheet = Sheet(bytes(len(orig)), 2)
    lst = lorom(0x84, 0xE30C)
    for k in range(10):
        lo, hi, bank = rom[lst + 4 * k:lst + 4 * k + 3]
        off = lorom(bank, lo | hi << 8)
        old = rom[off:off + 0x700]
        jp = map_canvas(orig, old, 32, 28)
        ink = [y for y in range(224) if any(jp[y])]
        spans = []  # (first, last) pixel rows of each Japanese line; a gap of 3+ blank rows ends a line
        for y in ink:
            if spans and y - spans[-1][1] <= 3:
                spans[-1][1] = y
            else:
                spans.append([y, y])
        lines = t[("G9", f"p{k}")].split("/")
        assert len(lines) == len(spans), f"G9 page {k}: {len(lines)} lines for {len(spans)} rows"
        cv = canvas(256, 224)
        for s, (y0, y1) in zip(lines, spans):
            w = draw(cv, s, 128, (y0 + y1) // 2 - 5, ink=1, shadow=2, center=True)
            assert w <= 240, f"G9 page {k}: {s!r} {w}px"
        p.rom.append((off, sheet.map(cv, 0x2000)))
        p.previews.append((f"G9_{k}", jp, cv, STAFF4))
    p.assets[0x213] = sheet.data()
    return p


BANNER4 = [(0, 0, 0), (248, 208, 208), (136, 136, 136), (0, 0, 0)]  # BG3 palette 0, turn_start f2400 dump


def wram_canvas(data, w=16):
    """Canvas of a WRAM tile buffer laid out w tiles per 0x100-byte row (2bpp)."""
    rows = (len(data) + w * 16 - 1) // (w * 16)
    cv = canvas(w * 8, rows * 8)
    data = data + bytes(rows * w * 16 - len(data))
    for ty in range(rows):
        for tx in range(w):
            for r, row in enumerate(untile(data, ty * w + tx)):
                cv[ty * 8 + r][tx * 8:tx * 8 + 8] = row
    return cv


def hours(rom, assets, t):
    """G10: hour banner at the start of each turn (子ノ刻 .. 亥ノ刻), BG3 2bpp in a 27x6 window.

    $82:905D decompresses asset 0x221 + hour ($7F:70F4) to $7E:8010, then $82:9076 the common 0x220 (ノ刻) to
    $7E:8050. The buffer at $7E:8000 is 16 tiles per $100-byte row and shows in the window at tile rows 1-4,
    columns 5-20; the streams write 4 rows of 4 (prefix) or 8 (suffix) tiles with T=7 skips between rows
    (32x32 glyphs). English: "Hour of the" over the animal (small font at 2x), all 16 x 4 tiles in each hour asset, loaded
    at $7E:8000 (operand patched); 0x220 becomes one skipped word, so it writes nothing.
    """
    p = Patch()
    rom_masks = masks(rom)
    lead = t[("G10", "lead")]
    for h in range(12):
        i = 0x221 + h
        old = bytearray(0x400)
        for idx, at in ((i, 0x10), (0x220, 0x50)):
            for k, (v, m) in enumerate(zip(assets[idx], rom_masks[idx])):
                if m and at + k < len(old):
                    old[at + k] = v
        cv = canvas(128, 32)
        # Buffer $7E:8000 displays at screen x=72..200 (8px right of center 128), so canvas x=56 centers in window.
        w = draw(cv, lead, 56, 1, ink=1, shadow=2, center=True)  # rows 1-10
        name = t[("G10", f"h{h}")]
        w2 = draw(cv, name, 56, 13, ink=1, shadow=2, center=True, small=True, scale=2)  # caps 13-26, tails to 30
        assert w <= 126 and w2 <= 126, f"G10 {name}: {w2}px"
        assert not any(any(row) for row in [r[:1] + r[127:] for r in cv]), f"G10 {name} touches the edge"
        data = b"".join(tile(cv, tx, ty) for ty in range(4) for tx in range(16))
        p.assets[i] = data
        p.masks[i] = b"\1" * len(data)
        p.previews.append((f"G10_{h:02d}", wram_canvas(bytes(old)), cv, BANNER4))
    p.assets[0x220] = bytes(2)
    p.masks[0x220] = bytes(2)
    # LDA #$8010 at $82:905D (file 0x1105D): the hour asset now fills the whole buffer from $7E:8000
    assert rom[0x1105D:0x11060] == bytes((0xA9, 0x10, 0x80))
    p.rom.append((0x1105E, struct.pack("<H", 0x8000)))
    return p


SHOP16 = [(0, 0, 0), (0, 0, 0), (88, 48, 0), (168, 112, 40), (64, 56, 48), (112, 112, 96), (144, 152, 136),
          (200, 200, 176), (0, 56, 0), (48, 24, 24), (16, 16, 0), (16, 16, 16), (48, 48, 56), (56, 56, 0),
          (56, 0, 0), (248, 248, 248)]  # BG2 palette 7, ev_shop_buy dump
ELEM16 = [(0, 0, 0), (248, 208, 208), (136, 136, 136), (0, 0, 0), (0, 0, 0), (64, 64, 64), (24, 24, 24),
          (0, 0, 0), (0, 0, 0), (96, 72, 80), (112, 88, 96), (120, 96, 104), (128, 104, 112), (144, 120, 128),
          (168, 144, 152), (192, 168, 176)]  # BG2 palette 0 (element cells use attr $22xx)

# 16x16 element pictograms (地 earth: mountain, 水 water: drop, 風 wind: gusts, 火 fire: flame); '#' ink, '+' shade
ELEMENTS = {
    0x0C: ["................", "................", "................", ".......##.......", "......####......",
           "......####......", ".....######.....", ".....##+###.....", "....##+#####....", "...###+######...",
           "...##+########..", "..##+##########.", "..#############.", "................", "................",
           "................"],
    0x2C: ["................", ".......#........", ".......#........", "......###.......", "......###.......",
           ".....#####......", ".....#####......", "....##+####.....", "....#+#####.....", "...##+######....",
           "...##+######....", "...##+######....", "....##+####.....", ".....#####......", "................",
           "................"],
    0x4C: ["................", "................", "..########......", "..........##....", "...........#....",
           "..#######..#....", "........##......", "................", "..###########...", "............##..",
           ".............#..", "..########...#..", "..........##....", "................", "................",
           "................"],
    0x6C: ["................", ".......#........", "......##........", "......###.......", ".....####..#....",
           ".....#####.##...", "....##+####.#...", "....#+######....", "...##+##++###...", "...#+##+..+##...",
           "...##+#...+##...", "....##+...##....", ".....######.....", "................", "................",
           "................"],
}


def shop(rom, assets, t):
    """G11: shop label plates and element cells, BG2 4bpp tiles $200+ = decompressed byte $4000 of assets 0xED and
    0xEF (one block, $93:9363) and 0xEE ($9C:9970; same tiles), 16 tiles per row.

    Plates are 6x2 tiles: $200 所持霊力, $206 お品書き, $220 お値段, $226 持ち物 (+$10 second row). Caps carry no
    text in English, so plates can share them: "Spirit Power" (63 px) gets a 10-tile plate in the shop map
    ($82:CCAD and its copy at $8B:D5C9, rows 13-14, x=18-27: caps $206/$20B, middle $200-$205, $220, $225) and the
    Price plate (rows 1-2) uses the shared caps, freeing $220/$225 (and $230/$235). Small 5x7 font, ink F, shadow 4.
    Elements 地水風火 (2x2 at $20C/$22C/$24C/$26C, drawn from the table $81:87D0 into a 2x2 cell): pictograms,
    since the cell is 16 px and its screen was not reached yet (see gfx/rows.tsv).
    """
    p = Patch()
    sheets = {}
    for i in (0xED, 0xEE):
        sheets[i] = bytearray(assets[i])
    base = sheets[0xED]
    assert base[0x4000:0x5000] == assets[0xEE][0x4000:0x5000]  # the label rows match; the rest differs
    orig = sprite_sheet(bytes(base[0x4000:0x5000]), 0, 16, 8)  # 128 x 64 px: tiles $200-$27F

    def plate_from(x0):
        return [row[x0:x0 + 48] for row in orig[:16]]

    ref = plate_from(48)  # お品書き
    fill = []
    for row in ref:
        vals = [v for v in row[3:45] if v not in (0xF, 0x7)]
        fill.append(max(set(vals), key=vals.count) if vals else row[3])

    def plate(cols, s):
        w = cols * 8
        cv = [ref[y][:3] + [fill[y]] * (w - 6) + ref[y][45:48] for y in range(16)]
        txt = canvas(w, 16)
        tw = draw(txt, s, w // 2, 3, ink=0xF, shadow=0x4, center=True, small=True)
        assert tw <= w - 16, f"G11 {s!r}: {tw}px in a {cols}-tile plate"
        for y in range(16):
            for x in range(w):
                if txt[y][x]:
                    cv[y][x] = txt[y][x]
        return cv

    def put(cv, col, tile):
        """Plate column col (8x16) -> sheet tiles tile (top) and tile+$10 (bottom)."""
        for k in range(2):
            t = tile - 0x200 + k * 0x10
            ty, tx = divmod(t, 16)
            for r in range(8):
                orig_row = cv[k * 8 + r][col * 8:col * 8 + 8]
                new[ty * 8 + r][tx * 8:tx * 8 + 8] = orig_row

    new = [row[:] for row in orig]
    labels = {k: t[("G11", k)] for k in ("power", "wares", "price", "items")}
    sp = plate(10, labels["power"])
    for col, tile in enumerate((0x206, 0x200, 0x201, 0x202, 0x203, 0x204, 0x205, 0x220, 0x225, 0x20B)):
        put(sp, col, tile)
    for s, tiles in ((labels["wares"], (0x206, 0x207, 0x208, 0x209, 0x20A, 0x20B)),
                     (labels["price"], (0x206, 0x221, 0x222, 0x223, 0x224, 0x20B)),
                     (labels["items"], (0x226, 0x227, 0x228, 0x229, 0x22A, 0x22B))):
        cv = plate(6, s)
        # shared caps must be pixel-identical in every plate (text never reaches them)
        assert [r[:8] for r in cv] == [r[:8] for r in sp] and [r[40:] for r in cv] == [r[72:] for r in sp], s
        for col, tile in enumerate(tiles):
            put(cv, col, tile)
    # element pictograms on the cell's own texture: kanji pixels (1, 9, A, E, F) become the texture's C
    for t0, art in ELEMENTS.items():
        ty, tx = divmod(t0, 16)
        for y in range(16):
            for x in range(16):
                yy, xx = ty * 8 + y, tx * 8 + x
                v = new[yy][xx]
                if 1 <= y <= 13 and 1 <= x <= 14 and v in (0x1, 0x9, 0xA, 0xE, 0xF):
                    new[yy][xx] = 0xC
                c = art[y][x]
                if c == "#":
                    new[yy][xx] = 0x1
                elif c == "+":
                    new[yy][xx] = 0xF
    data = unsprite(bytes(base[0x4000:0x5000]), new, 0)
    for i in (0xED, 0xEE):
        sheets[i][0x4000:0x5000] = data
        p.assets[i] = bytes(sheets[i])
    # maps: shop screen at $82:CCAD (file 0x14CAD) and its copy 0x48934 bytes later
    for m in (0x14CAD, 0x14CAD + 0x48934):
        row = lambda y, x: m + (y * 32 + x) * 2  # noqa: E731
        assert struct.unpack_from("<6H", rom, row(13, 20)) == tuple(range(0x3E00, 0x3E06))
        assert struct.unpack_from("<6H", rom, row(1, 20)) == tuple(range(0x3E20, 0x3E26))
        top = (0x206, 0x200, 0x201, 0x202, 0x203, 0x204, 0x205, 0x220, 0x225, 0x20B)
        p.rom.append((row(13, 18), struct.pack("<10H", *(0x3C00 | t for t in top))))
        p.rom.append((row(14, 18), struct.pack("<10H", *(0x3C10 | t for t in top))))
        price = (0x206, 0x221, 0x222, 0x223, 0x224, 0x20B)
        p.rom.append((row(1, 20), struct.pack("<6H", *(0x3C00 | t for t in price))))
        p.rom.append((row(2, 20), struct.pack("<6H", *(0x3C10 | t for t in price))))
    p.previews.append(("G11", orig, new, SHOP16))
    p.previews.append(("G11_elements", [r[96:112] for r in orig], [r[96:112] for r in new], ELEM16))
    return p


RESULTS16 = [(0, 0, 0), (0, 0, 0), (0, 8, 0), (16, 8, 8), (24, 24, 0), (32, 32, 0), (56, 48, 0), (64, 64, 0),
             (96, 88, 24), (8, 16, 8), (16, 24, 16), (24, 32, 24), (40, 48, 40), (64, 80, 56), (104, 120, 96),
             (176, 192, 176)]  # BG1 palette 1, results screen dump (day_report state, f450)


def signs(rom, assets, t):
    """G13: the two wooden signs behind the results scores (mid-game report and ending), 仲間 and 霊力.

    BG1 4bpp tiles of asset 0x24B (32 KiB, loaded at $84:9982), map 32x28 at $84:9BCD (file 0x21BCD, raw words, attr
    palette 1 for the signs). The signs sit in tiles x7-9 and x11-14, rows 5-12. Wood is indices 6-8, the kanji
    ink 1 and 4. The kanji are painted out with a wood pattern and the English lettered as stacked capitals in
    the small 5x7 font at an 8 px pitch: ALLIES on the left sign, SPIRIT | POWER in two columns on the right.
    Every changed tile must be used once in the map.
    """
    p = Patch()
    data = bytearray(assets[0x24B])
    moff = 0x21BCD
    words = struct.unpack_from("<896H", rom, moff)  # 32x28; the VRAM dump's second screen holds no 0x24B tiles
    count = {}
    for w in words:
        count[w & 0x3FF] = count.get(w & 0x3FF, 0) + 1
    X0, Y0, W, H = 6, 4, 10, 10
    cv = canvas(W * 8, H * 8)
    for ty in range(H):
        for tx in range(W):
            w = words[(Y0 + ty) * 32 + X0 + tx]
            assert not w & 0xC000, "flipped tile in the sign area"
            for r, row in enumerate(untile(data, w & 0x3FF, 4)):
                cv[ty * 8 + r][tx * 8:tx * 8 + 8] = row
    old = [row[:] for row in cv]
    # sign interiors (canvas px, between the index-8 borders): left x 10-30, right x 49-71; erase ink 1/4 in wood
    for x0, x1 in ((10, 30), (49, 71)):
        for y in range(H * 8):
            row = cv[y]
            if not any(v in (6, 7, 8) for v in row[x0:x1 + 1]):
                continue
            for x in range(x0, x1 + 1):
                near = old[y][max(x0, x - 2):x + 3]
                if row[x] == 4 and any(v in (3, 5) for v in near):
                    continue  # the floor (3, 4, 5) where it cuts the sign
                if row[x] in (1, 4) and any(v in (6, 7, 8) for v in row[max(x0, x - 3):x + 4]):
                    row[x] = 7 if (x * 3 + y * 5) % 4 else 6
    txt = canvas(W * 8, H * 8)

    def column(word, cx, y0, pitch=8):
        for k, ch in enumerate(word):
            draw(txt, ch, cx, y0 + pitch * k, ink=1, shadow=4, center=True, small=True)
    # the floor cuts the left sign diagonally: at x 13-17 the wood runs rows 21-62, so 6 letters need a 7 px pitch
    column(t[("G13", "allies")], 15, 21, pitch=7)
    sp, pw = t[("G13", "power")].split()
    column(sp.upper(), 55, 7)
    column(pw.upper(), 64, 7)
    for y in range(H * 8):
        for x in range(W * 8):
            if txt[y][x]:
                cv[y][x] = txt[y][x]
    for ty in range(H):
        for tx in range(W):
            tl = tile(cv, tx, ty, 4)
            w = words[(Y0 + ty) * 32 + X0 + tx] & 0x3FF
            if tl != bytes(data[w * 32:(w + 1) * 32]):
                assert count[w] == 1, f"G13: tile {w:03X} at ({X0 + tx},{Y0 + ty}) is shared"
                data[w * 32:(w + 1) * 32] = tl
    p.assets[0x24B] = bytes(data)
    p.previews.append(("G13", old, cv, RESULTS16))
    return p


def pad(cv, w, h, x, y):
    out = canvas(w, h)
    for r, row in enumerate(cv):
        out[y + r][x:x + len(row)] = row
    return out


ROWS = {"boot": boot, "title": title, "staff": staff, "hours": hours, "shop": shop, "signs": signs}


# ---------- driver ----------

def load():
    """(rom, {asset index: decoded bytes}); skipped (T=7) bytes read as 0, see masks()."""
    rom = ROM.read_bytes()
    entries, blocks = romimg.unpack(rom)
    assets = {e.index: blocks[e.addr].data for e in entries if e.in_rom}
    return rom, assets


def masks(rom):
    entries, blocks = romimg.unpack(rom)
    return {e.index: blocks[e.addr].mask for e in entries if e.in_rom}


def patches(names=None):
    rom, assets = load()
    t = text()
    return {n: f(rom, assets, t) for n, f in ROWS.items() if not names or n in names}


def apply(rom, patch, relocate=None, put=None):
    """Write a patch onto rom: raw writes, then each asset recompressed into its original stream's space.

    A stream that no longer fits is handed to relocate(rom, index, stream) -> bytes (the build's free-space
    writer); without one it is an error. Optional put(rom, off, data, by) logs every write.
    """
    import kss
    out = bytearray(rom)
    def write(off, data, by):
        if put:
            put(out, off, data, by)
        else:
            out[off:off + len(data)] = data
    for off, data in patch.rom:
        write(off, data, f"gfx:raw:{off:06X}")
    entries, blocks = romimg.unpack(rom)
    for index, data in patch.assets.items():
        block = blocks[entries[index].addr]
        # keep the original stream's T=7 skips (those destination bytes belong to other assets) unless the
        # patch gives its own mask
        if index in patch.masks:
            mask = patch.masks[index]
        else:
            mask = block.mask if block.mask and b"\0" in block.mask else None
            assert mask is None or len(mask) == len(data), f"asset {index:03X}: length changed under a skip mask"
        stream = kss.compress(data, mask)
        if len(stream) <= len(block.stream):
            write(block.off, stream, f"gfx:asset:{index:03X}")
        elif relocate:
            # short literal ops: a relocated stream then never holds a 64-byte run identical to the original's
            # (release patch audit); 24 words + header = 49 bytes between headers
            stream = kss.compress(data, mask, max_lit=24)
            out = bytearray(relocate(bytes(out), index, stream))
        else:
            raise ValueError(f"asset {index:03X}: {len(stream)} bytes > {len(block.stream)} in place")
        got, _ = kss.decompress(out, block.off) if len(stream) <= len(block.stream) else (data, 0)
        assert got == data, f"asset {index:03X} does not decode back"
    return bytes(out)


# banks $B2-$B3 and $BE of the 2 MiB image (marker: B0-B1 text pools, B4-BB:8000-BFFF font, BC-BD VWF; $BF:
# intro_pages)
GFX_POOL = ((0x190000, 0x1A0000), (0x1F0000, 0x1F8000))


def pool_relocator(pool=GFX_POOL, put=None):
    """relocate() for apply(): first-fit streams into the pool's banks (no bank crossing), repoint the directory."""
    free = [[b, b + 0x8000] for lo, hi in pool for b in range(lo, hi, 0x8000)]  # [next, end] per bank
    end = max(hi for _, hi in pool)

    def relocate(rom, index, stream):
        out = bytearray(rom) + bytes(max(0, end - len(rom)))
        def write(off, data, by):
            if put:
                put(out, off, data, by)
            else:
                out[off:off + len(data)] = data
        bank = next((f for f in free if f[0] + len(stream) <= f[1]), None)
        if bank is None:
            raise ValueError("graphics pool full")
        at = bank[0]
        write(at, stream, f"gfx:reloc:{index:03X}")
        entries = romimg.directory(rom)
        old = entries[index].addr
        addr = 0x800000 | (at // 0x8000) << 16 | 0x8000 | (at & 0x7FFF)
        for e in entries:
            if e.in_rom and e.addr == old:
                write(e.entry_off, struct.pack("<HH", addr & 0xFFFF, e.w2), f"gfx:dir:{e.index:03X}")
                write(e.entry_off + 6, struct.pack("<H", (e.bank & 0xFF00) | addr >> 16), f"gfx:dirbank:{e.index:03X}")
        bank[0] = at + len(stream)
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


def check_bounds():
    """Run rectcover boundary checks across all redrawn graphics that share artwork with the original.

    Documented intentional art overlaps (rectcover joins_art=True):
    - G11 plates: the 6-tile/10-tile plates share bevel borders on the packed 128x64 sheet; checked by ensuring
      zero pixels change outside the plate+element columns (x=0..112).
    - G11_elements: each 16x16 stone cell has a textured border around (1,1,14,13); verified both zero pixels
      changed outside (1,1,14,13) and zero residual kanji ink/shadow indices (1,9,A,E,F) outside the pictogram.
    - G13 signs: the dark wood grain and floor cut diagonally across the sign borders (joins_art=True in
      rectcover.spill); verified zero pixels changed outside the two sign interior bands x=10..30 and x=49..71.
    - G2, G3, G4, G9, G10: full-canvas rebuilt maps/banners with no preserved original pixels.
    Returns list of error strings (empty = OK).
    """
    from skill import SCRIPTS
    if SCRIPTS not in sys.path:
        sys.path.append(SCRIPTS)
    import rectcover

    ps = patches()
    errs = []
    # G6: title copyright plate preserves (c)1995 art (x < 40), clears (40,3,68,9) completely with zero spill
    g6_old, g6_new = ps["title"].previews[0][1:3]
    l, rt, tp, bt, art = rectcover.spill(g6_old, (40, 3, 68, 9), pad=4, diff=0)
    if (l or rt or tp or bt) and not art:
        errs.append(f"G6: original text spills past (40,3,68,9): l={l} r={rt} t={tp} b={bt}")
    bad = rectcover.outside(g6_old, g6_new, [(40, 0, 88, 16)])
    if bad:
        errs.append(f"G6: {len(bad)} pixels changed inside preserved (c)1995 art: {bad[:5]}")

    # G11: packed tile sheet — only plates (x=0..95) and the four element interiors (x=97..110, y=1..13+16k) change
    s_old, s_new = ps["shop"].previews[0][1:3]
    rects = [(0, 0, 96, 64)] + [(97, k * 16 + 1, 14, 13) for k in range(4)]
    bad = rectcover.outside(s_old, s_new, rects)
    if bad:
        errs.append(f"G11: {len(bad)} pixels changed outside plates and element interiors: {bad[:5]}")
    el_old, el_new = ps["shop"].previews[1][1:3]
    for k, (t0, name) in enumerate(((0x0C, "Earth"), (0x2C, "Water"), (0x4C, "Wind"), (0x6C, "Fire"))):
        art_rows = ELEMENTS[t0]
        leftover = [(x, y, el_new[k * 16 + y][x]) for y in range(16) for x in range(16)
                    if art_rows[y][x] == "." and el_new[k * 16 + y][x] in (0x1, 0x9, 0xA, 0xE, 0xF)]
        if leftover:
            errs.append(f"G11 {name}: residual kanji pixels {leftover[:5]}")

    # G13: wooden signs — only the two sign interior bands x=10..30 and x=49..71 change
    r_old, r_new = ps["signs"].previews[0][1:3]
    bad = rectcover.outside(r_old, r_new, [(10, 0, 21, 80), (49, 0, 23, 80)])
    if bad:
        errs.append(f"G13: {len(bad)} pixels changed outside sign interiors: {bad[:5]}")
    return errs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["preview", "list", "rom", "check"])
    ap.add_argument("rows", nargs="*")
    a = ap.parse_args()
    if a.cmd == "check":
        errs = check_bounds()
        for e in errs:
            print("FAIL:", e)
        print("gfx bounds:", "OK" if not errs else f"{len(errs)} failures")
        sys.exit(1 if errs else 0)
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
