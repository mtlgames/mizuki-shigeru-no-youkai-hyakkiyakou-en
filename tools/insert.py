"""Phase 7 English text, font, VWF and graphics inserter with full write logging.

Encodes every translated script entry from script/*.json into expanded banks $B0/$B1, repoints all
pointer tables in place (after asserting each slot's original word matches the extracted string's
address), installs the pre-shifted Latin font ($B4-$BB) and width table ($BC), widens the three D10
windows, applies all redrawn graphics via tools/gfx.py, assembles tools/vwf.asm, and logs every single
ROM write for romdiff.py --writes verification.
"""
import re
import struct
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.append(str(TOOLS))

import gfx  # noqa: E402
import latin  # noqa: E402
import marker  # noqa: E402

TOKEN = re.compile(r"\{[^}\n]*\}|<[^>\n]*>")
CODES = {
    "{str_9E28}": b"\xf3",
    "{str_9E14}": b"\xf4",
    "{str_9E00}": b"\xf5",
    "{str_9DEC}": b"\xf6",
    "{str_A36A}": b"\xf7",
    "{str_7028}": b"\xf9",
    "{sp4}": b"\xfa",
    "{br}": b"\xfb",
    "{br3}": b"\xfc",
    "{wait}": b"\xfd",
    "{nl}": b"\xfe",
    "{end}": b"\xff",
    "<icon_BE>": b"\xbe",
    "<icon_BF>": b"\xbf",
}
COPY_LIMITS = {"place": 10, "detail": 50, "element": 18, "ally": 16}
DEFAULT_NAMES = ("Yuki", "Kapa", "Hito", "Kasa")
BANK_PATCHES = (
    (0x82, 0xB0, (0x1AD1, 0x1B93, 0x1C0F, 0x8AB7, 0x11DBC, 0x12357)),
    (0x82, 0xB1, (0x11C82, 0x12318)),
    (0x84, 0xB1, (0x1CB5, 0xA844, 0xA874, 0xF112, 0xF122, 0xF18E, 0xF19D, 0xF219, 0xF228)),
    (0x81, 0xB1, (0xA969, 0xE523, 0xE882, 0xE8C6, 0x22DE3)),
    (0xA5, 0xB1, (0x11D1D,)),
)


class WriteLog:
    """Tracks every byte range written against the clean original ROM for romdiff.py --writes."""

    def __init__(self, orig):
        self.orig = orig
        self.entries = []

    def put(self, rom, off, data, by):
        data = bytes(data)
        if not data:
            return
        if off < 0 or off + len(data) > len(rom):
            raise ValueError(f"{by}: write {off:#x}+{len(data)} out of ROM bounds ({len(rom):#x})")
        o = self.orig[off:off + len(data)]
        if len(o) < len(data):
            o = o + b"\xff" * (len(data) - len(o))
        self.entries.append((off, o, data, by))
        rom[off:off + len(data)] = data

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"{off:06X} {o.hex()} {n.hex()} {by}" for off, o, n, by in self.entries]
        path.write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")


def bearings(px):
    """Exact invisible bearing bytes ($80-$8F, 1-16 px each) summing to px pixels."""
    out = bytearray()
    while px > 0:
        step = min(16, px)
        out.append(0x7F + step)
        px -= step
    return bytes(out)


def encode_en(text, group=None):
    """Encode an English script string into game bytes (Latin VWF codes + stock F3-FF / BE-BF codes)."""
    if group == "level":
        # Window 5F straddles two frames (left 60px, 8px divider, right 68px). Pad to exact x=68 so the
        # right half ("Assists: N") starts cleanly inside the right frame and leaves the divider blank.
        body = text[:-5] if text.endswith("{end}") else text
        left, right = body.split("  ", 1)
        # {str_9E28} is a single 1-digit level ($81:8932 ORA #$FFC0), 6px wide.
        left_px = sum(6 if p == "{str_9E28}" else latin.width(p)
                      for p in re.split(f"({TOKEN.pattern})", left) if p)
        pad = 68 - left_px
        assert pad >= 8, f"level left half too wide ({left_px}px): {text!r}"
        return encode_en(left) + bearings(pad) + encode_en(right) + (b"\xff" if text.endswith("{end}") else b"")

    out = bytearray()
    for part in re.split(f"({TOKEN.pattern})", text):
        if not part:
            continue
        if part in CODES:
            out += CODES[part]
        elif part.startswith("{str8:") and part.endswith("}"):
            out += bytes((0xF8, int(part[6:-1], 16)))
        elif TOKEN.fullmatch(part):
            raise ValueError(f"unknown control token {part!r} in {text!r}")
        else:
            out += latin.encode(part)
    if group == "element":
        assert len(out) >= 4 and out[3] == 0xC0, f"element byte 3 must be '0' (0xC0): {text!r}"
    return bytes(out)


def install_font(rom, wlog):
    for shift in range(8):
        data = bytearray(256 * 64)
        for code, glyph in latin.BITMAP.items():
            for y, row in enumerate(glyph, 2):
                pos = code * 64 + (y // 8) * 32 + (y % 8) * 2
                data[pos] = row >> shift
                data[pos + 16] = (row << (8 - shift)) & 255
        wlog.put(rom, 0x1A0000 + shift * 0x8000, data, f"font:shift{shift}")
    wlog.put(rom, 0x1E0000, latin.WIDTH, "font:widths")


def patch_banks(rom, orig, wlog):
    for old, new, offsets in BANK_PATCHES:
        for off in offsets:
            assert orig[off - 1:off + 2] == bytes((0xA9, old, 0)), f"bank immediate mismatch at {off:#x}"
            wlog.put(rom, off, bytes((new,)), f"bank:{old:02X}->{new:02X}@{off:06X}")


def log_diff_hunks(before, after, orig, wlog, prefix):
    """Find minimal contiguous byte hunks where after != before and log them against orig."""
    i, n = 0, len(after)
    while i < n:
        if before[i] == after[i]:
            i += 1
            continue
        j = i + 1
        while j < n and before[j] != after[j]:
            j += 1
        # Record against orig without modifying after (already written)
        o = orig[i:j]
        if len(o) < j - i:
            o = o + b"\xff" * (j - i - len(o))
        wlog.entries.append((i, o, bytes(after[i:j]), f"{prefix}@{i:06X}"))
        i = j


def assemble_vwf(rom, orig, wlog):
    """Assemble tools/vwf.asm onto rom and log every changed byte hunk into wlog."""
    before = bytes(rom)
    with TemporaryDirectory() as td:
        tmp = Path(td) / "vwf.sfc"
        tmp.write_bytes(before)
        subprocess.run([TOOLS / "asar" / "asar.exe", "--fix-checksum=off", TOOLS / "vwf.asm", tmp], check=True)
        after = tmp.read_bytes()
    assert len(after) == len(before), "Asar changed ROM size"
    log_diff_hunks(before, after, orig, wlog, "asm:vwf")
    rom[:] = after


def insert(image, export_path=None, slots_path=None, writes_path=None):
    """Build the full English ROM bytes from a clean base ROM image."""
    orig = bytes(image)
    rom = bytearray(orig)
    rom.extend(b"\xff" * (0x200000 - len(rom)))
    assert rom[0x7FD7] == 11, f"unexpected ROM size byte {rom[0x7FD7]:#x}"

    wlog = WriteLog(orig)
    patch_banks(rom, orig, wlog)
    install_font(rom, wlog)
    marker.patch_windows(rom, wlog.put)

    # Detail copy buffer count: 38 -> 50 bytes so two full rows fit in $7F:A36A.
    assert orig[0xA84C:0xA84F] == b"\xa0\x24\x00", "detail copy count mismatch at 0xA84C"
    wlog.put(rom, 0xA84D, b"\x30", "code:detail_copy_50")

    # Skip redundant full message 008 prepaint in the 4-tile play-days scratch field.
    assert orig[0x115A6:0x115A8] == b"\x08\x00", "play-days init msg mismatch at 0x115A6"
    wlog.put(rom, 0x115A6, b"\xff\xff", "data:win27_init_ffff")

    # Empty-input default names (inline 16-bit words at $84:B7CD).
    for i, name in enumerate(DEFAULT_NAMES):
        start = 0x237CD + 8 * i
        for k, b in enumerate(latin.encode(name)):
            wlog.put(rom, start + 2 * k, bytes((b,)), f"data:default_name_{i}_{k}")

    # Text insertion across every script/*.json entry.
    cursor = [0x180000, 0x189000]
    report = ["#id\tgroup\tjp\ten"]
    slot_rows = ["#table\tindex\tcell\tbank\tptr\toff\tlen\tid\tgroup"]
    expected_tables = {}
    written_tables = {}
    written_cells = set()

    for entry in marker.script():
        off = int(entry["off"], 16)
        if entry.get("status") == "fixed":
            raw = latin.encode(entry["en"]).ljust(4, b"\x00")
            assert len(raw) == 4, f"{entry['id']} fixed name > 4 bytes: {entry['en']!r}"
            wlog.put(rom, off, raw, f"text:fixed:{entry['id']}")
            report.append(f"{entry['id']}\tscores\t{entry['jp']}\t{entry['en']}")

        for slot in entry["slots"]:
            table, i = slot["table"], slot["index"]
            expected_tables[table] = expected_tables.get(table, 0) + 1
            bank = int(table != "82:A7AC")
            orig_cell = int(slot["cell"], 16)
            # Assert the original pointer slot actually points to this entry's extracted offset.
            orig_ptr, = struct.unpack_from("<H", orig, orig_cell)
            want_ptr = 0x8000 | (off & 0x7FFF)
            assert orig_ptr == want_ptr, (
                f"{entry['id']} slot {table}[{i:#x}] at {orig_cell:#x}: "
                f"orig ptr {orig_ptr:#06x} != extracted {want_ptr:#06x}"
            )
            cell = 0x188000 + (orig_cell & 0x7FFF) if (table.startswith("81:") or table in ("84:8E80", "84:8EBC")) else orig_cell
            assert cell not in written_cells, f"duplicate pointer cell {cell:#x} for {entry['id']}"
            written_cells.add(cell)

            group = marker.group_for(table, i)
            if (not bank and i in marker.BUFFER) or entry["jp"] == "{end}":
                data = orig[off:off + entry["len"]]
            elif group == "grid":
                page = i - 0x74
                kb_buf = bytearray(rom)
                data, lines = marker.keyboard(kb_buf, page)
                # Log only the updated 55-byte keycode table at 0x23A8C + page*55.
                koff = 0x23A8C + page * 55
                wlog.put(rom, koff, bytes(kb_buf[koff:koff + 55]), f"data:keyboard_page{page}")
                report.append(f"{entry['id']}#{i:03X}\t{group}\t{entry['jp']}\t" + r"\n".join(lines))
            else:
                en = entry.get("en", "")
                assert en, f"{entry['id']} ({table}[{i:#x}]) has empty English"
                data = encode_en(en, group)
                if group in COPY_LIMITS:
                    assert len(data) <= COPY_LIMITS[group], (
                        f"{entry['id']} ({group}): {len(data)} bytes > {COPY_LIMITS[group]}"
                    )
                shown = re.sub(r"\{nl\}|\{wait\}|\{br3?\}", r"\\n", en.replace("{end}", ""))
                ident = f"{entry['id']}#{i:03X}"
                report.append(f"{ident}\t{group}\t{entry['jp']}\t{shown}")
                if group in ("item", "inventory"):
                    report.append(f"{ident}#shop\tshop_item\t{entry['jp']}\t{shown}")
                if group == "ally" and 0x82 <= i <= 0xC9:
                    report.append(f"{ident}#battle\tbattle_name\t{entry['jp']}\t{shown}")

            pos = cursor[bank]
            cursor[bank] += len(data)
            limit = (0x188000, 0x18F9AF)[bank]
            if cursor[bank] > limit:
                raise ValueError(f"text bank {'B0' if bank == 0 else 'B1'} full at {entry['id']} ({cursor[bank]:#x} > {limit:#x})")
            new_ptr = 0x8000 | (pos & 0x7FFF)
            wlog.put(rom, cell, struct.pack("<H", new_ptr), f"ptr:{table}[{i:03X}]")
            wlog.put(rom, pos, data, f"text:{entry['id']}#{i:03X}")
            written_tables[table] = written_tables.get(table, 0) + 1
            slot_rows.append(
                f"{table}\t{i:03X}\t{cell:06X}\t{0xB0 + bank:02X}\t{new_ptr:04X}\t{pos:06X}\t{len(data)}\t{entry['id']}\t{group}"
            )

    assert written_tables == expected_tables, f"table count mismatch: {written_tables} != {expected_tables}"

    # Apply redrawn graphics patches (recompressed in place or relocated into GFX_POOL $B2-$B3/$BE-$BF).
    relocate = gfx.pool_relocator(put=wlog.put)
    for name, patch in gfx.patches().items():
        rom = bytearray(gfx.apply(bytes(rom), patch, relocate=relocate, put=wlog.put))

    # Assemble VWF, menu cursor, and inline formatter hooks.
    assemble_vwf(rom, orig, wlog)

    if export_path:
        export_path = Path(export_path)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text("\n".join(report) + "\n", encoding="utf8", newline="\n")
    if slots_path:
        slots_path = Path(slots_path)
        slots_path.parent.mkdir(parents=True, exist_ok=True)
        slots_path.write_text("\n".join(slot_rows) + "\n", encoding="utf8", newline="\n")
    if writes_path:
        wlog.save(writes_path)

    return bytes(rom), wlog.entries
