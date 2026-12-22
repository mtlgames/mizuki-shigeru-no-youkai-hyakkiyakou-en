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

import extract  # noqa: E402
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
# Default player names. The game's name fields hold 4 characters, so each full name is one code, $E4 + index, that the
# text engine prints from ROM (tools/vwf.asm name_codes). A typed name of 1-4 letters stays letters; one of 5-7 is
# $E9 + player followed by the letters in that player's 8-byte slot.
DEFAULT_NAMES = ("Yukinko", "Kappa", "Hitotsume", "Karakasa")
NAME_CODE = 0xE4
TYPED_CODE = 0xE9
TYPED_MAX = 7
PLAYER_NAMES_OFF = 0x1E8800     # $BD8800, player_names in tools/vwf.asm
SCORE_COLUMN = 0xE8             # code: move to the score column of a "name score" row
SCORE_ROW = 0x013               # main message {str_9DEC} {str_9E00}: high scores, interim and final results
BANK_PATCHES = (
    (0x82, 0xB0, (
        0x1AD1, 0x1B93, 0x1C0F, 0x8AB7,
        0xE6EF, 0xE715, 0xE73B, 0xE761, 0xE787,
        0x11DBC, 0x12357, 0x22E16,
    )),
    (0x82, 0xB1, (0x11C82, 0x12318)),
    (0x84, 0xB1, (0x1CB5, 0xA844, 0xA874, 0xF112, 0xF122, 0xF18E, 0xF19D, 0xF219, 0xF228)),
    (0x81, 0xB1, (0xA969, 0xE523, 0xE882, 0xE8C6, 0x22DE3)),
    (0xA5, 0xB1, (0x11D1D,)),
)
# Reserved mirror of $82:A7AC (519 u16 pointers) at $B0:A7AC for the six ADC #$A7AC yokai readers.
B0_MIRROR_START = 0x1827AC
B0_MIRROR_END = 0x182BBA
# Exact original bytes at each fixed tools/vwf.asm hook site, asserted before assembling.
HOOK_SIGNATURES = (
    (0x009A96, bytes.fromhex("a9c29a8570a9"), "81:9A96 menu cursor ptr"),
    (0x00E4C6, bytes.fromhex("ad6ca38d6fa3"), "81:E4C6 status days left"),
    (0x00E8FB, bytes.fromhex("ad6ca38d6fa3"), "81:E8FB moves left"),
    (0x011FE3, bytes.fromhex("a78029ff000a0a"), "82:9FE3 buffered glyph fetch"),
    (0x01257E, bytes.fromhex("a78029ff000a0a"), "82:A57E timed glyph fetch"),
    (0x01202F, bytes.fromhex("ad18d8290700d0"), "82:A02F buffered stamp"),
    (0x0120F5, bytes.fromhex("e680ad18d81869"), "82:A0F5 buffered advance"),
    (0x0125C0, bytes.fromhex("ad18d8290700d0"), "82:A5C0 timed stamp"),
    (0x012755, bytes.fromhex("e680ad18d81869"), "82:A755 timed advance"),
    (0x02281F, bytes.fromhex("a9f1cb8d6ca3"), "84:A81F confirm days"),
    (0x0217EC, bytes.fromhex("e220b9509f9f"), "84:97EC high-score name store"),
    (0x0223FF, bytes.fromhex("a9ffff99e89d"), "84:A3FF high-score name load"),
    (0x0224C4, bytes.fromhex("a900008d509f"), "84:A4C4 file 1 name"),
    (0x022537, bytes.fromhex("a900008d609f"), "84:A537 file 2 name"),
    (0x0235E1, bytes.fromhex("a900fa8d2870"), "84:B5E1 typing buffer init"),
    (0x0236E7, bytes.fromhex("a00600a92870"), "84:B6E7 name commit"),
    (0x023923, bytes.fromhex("c90400b003"), "84:B923 next cell limit"),
    (0x02393F, bytes.fromhex("ad22700aaaa900fa9d2870"), "84:B93F erase letter"),
    (0x02396D, bytes.fromhex("e00400f036"), "84:B96D full name"),
    (0x023976, bytes.fromhex("0aaa68"), "84:B976 letter index"),
    (0x02398F, bytes.fromhex("c90400d006"), "84:B98F cursor hide"),
    (0x02399A, bytes.fromhex("ad22700a0a0a"), "84:B99A cursor position"),
)


def independent_table_counts():
    """Authoritative pointer-table slot counts from tools/extract.py (independent of insert loop)."""
    counts = {}
    for blk in extract.BLOCKS:
        for tab in blk.get("tables", []):
            label = tab.get("label") or extract.table_label(tab["off"])
            counts[label] = tab["count"]
    return counts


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
        # Window 5F straddles two frames (left 60px, 8px divider, right 68px). Pad to exact x=72 so the
        # right half ("Assists: N") starts 4px inside the right frame (x=68) and leaves the divider blank.
        body = text[:-5] if text.endswith("{end}") else text
        left, right = body.split("  ", 1)
        # {str_9E28} is a single 1-digit level ($81:8932 ORA #$FFC0), 6px wide.
        left_px = sum(6 if p == "{str_9E28}" else latin.width(p)
                      for p in re.split(f"({TOKEN.pattern})", left) if p)
        pad = 72 - left_px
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


def name_field(name):
    """A default name as the 4-byte field of a high-score record (NUL-padded)."""
    return bytes((NAME_CODE + DEFAULT_NAMES.index(name), 0, 0, 0))


def default_name_words(name):
    """A default name as the four words the name-entry screen copies when nothing was typed (low bytes only)."""
    return bytes((NAME_CODE + DEFAULT_NAMES.index(name), 0xFF, 0xFF, 0xFF))


def verbatim(entry, index, orig):
    """Bytes of a main message kept as in the original; the score row's space becomes the score-column code."""
    off = int(entry["off"], 16)
    data = orig[off:off + entry["len"]]
    if index == SCORE_ROW:
        assert data == b"\xf6\x00\xf5\xff", f"unexpected score row {data.hex()}"
        data = bytes((0xF6, SCORE_COLUMN, 0xF5, 0xFF))
    return data


def install_player_names(rom, wlog):
    table, strings = b"", b""
    for name in DEFAULT_NAMES:
        table += struct.pack("<H", 0x8800 + 2 * len(DEFAULT_NAMES) + len(strings))
        strings += latin.encode(name) + b"\xff"
    wlog.put(rom, PLAYER_NAMES_OFF, table + strings, "data:player_names")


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


def vwf_written_spans(size):
    """Assemble tools/vwf.asm onto all-00 and all-FF images to find every written byte, including FF bytes."""
    asar = TOOLS / "asar" / "asar.exe"
    asm = TOOLS / "vwf.asm"
    with TemporaryDirectory() as td:
        p00 = Path(td) / "z00.sfc"
        pff = Path(td) / "zff.sfc"
        p00.write_bytes(b"\x00" * size)
        pff.write_bytes(b"\xff" * size)
        subprocess.run([asar, "--fix-checksum=off", "--no-title-check", asm, p00], check=True)
        subprocess.run([asar, "--fix-checksum=off", "--no-title-check", asm, pff], check=True)
        a00 = p00.read_bytes()
        aff = pff.read_bytes()
    assert len(a00) == size and len(aff) == size, "Asar changed ROM size"
    spans = []
    i = 0
    while i < size:
        if a00[i] == 0x00 and aff[i] == 0xFF:
            i += 1
            continue
        j = i + 1
        while j < size and not (a00[j] == 0x00 and aff[j] == 0xFF):
            j += 1
        assert a00[i:j] == aff[i:j], f"Asar output depends on background bytes at {i:#x}-{j:#x}"
        spans.append((i, a00[i:j]))
        i = j
    return spans


def assemble_vwf(rom, orig, wlog):
    """Verify original hook signatures, assemble tools/vwf.asm, and log every written span (including FF bytes)."""
    for off, want, label in HOOK_SIGNATURES:
        got = orig[off:off + len(want)]
        assert got == want, f"hook signature mismatch at {label} ({off:#x}): got {got.hex()}, want {want.hex()}"
    spans = vwf_written_spans(len(rom))
    before = bytes(rom)
    with TemporaryDirectory() as td:
        tmp = Path(td) / "vwf.sfc"
        tmp.write_bytes(before)
        subprocess.run([TOOLS / "asar" / "asar.exe", "--fix-checksum=off", TOOLS / "vwf.asm", tmp], check=True)
        after = tmp.read_bytes()
    assert len(after) == len(before), "Asar changed ROM size"
    for off, data in spans:
        assert after[off:off + len(data)] == data, f"Asar write mismatch at {off:#x}"
        wlog.put(rom, off, data, f"asm:vwf@{off:06X}")
    assert bytes(rom) == after, "Unlogged byte change from Asar"


def insert(image, export_path=None, slots_path=None, writes_path=None, strings_path=None):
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
    install_player_names(rom, wlog)
    for i, name in enumerate(DEFAULT_NAMES):
        start = 0x237CD + 8 * i
        for k, b in enumerate(default_name_words(name)):
            wlog.put(rom, start + 2 * k, bytes((b,)), f"data:default_name_{i}_{k}")

    # Text insertion across every script/*.json entry.
    cursor = [0x180000, 0x189000]
    report = ["#id\tgroup\tjp\ten"]
    slot_rows = ["#table\tindex\tcell\tbank\tptr\toff\tlen\tid\tgroup"]
    string_rows = []
    expected_tables = independent_table_counts()
    written_tables = {}
    written_cells = set()
    fixed_written = 0

    for entry in marker.script():
        off = int(entry["off"], 16)
        if entry.get("status") == "fixed":
            raw = name_field(entry["en"])
            wlog.put(rom, off, raw, f"text:fixed:{entry['id']}")
            report.append(f"{entry['id']}\tscores\t{entry['jp']}\t{entry['en']}")
            string_rows.append(f"{entry['id']}\t{0x800000 | 0x8000 | (off & 0x7FFF):06X}")
            fixed_written += 1

        for slot in entry["slots"]:
            table, i = slot["table"], slot["index"]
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
                data = verbatim(entry, None if bank else i, orig)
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
            if bank == 0 and pos < B0_MIRROR_END and pos + len(data) > B0_MIRROR_START:
                pos = B0_MIRROR_END
            cursor[bank] = pos + len(data)
            limit = (0x188000, 0x18F9AF)[bank]
            if cursor[bank] > limit:
                raise ValueError(f"text bank {'B0' if bank == 0 else 'B1'} full at {entry['id']} ({cursor[bank]:#x} > {limit:#x})")
            new_ptr = 0x8000 | (pos & 0x7FFF)
            ptr_bytes = struct.pack("<H", new_ptr)
            wlog.put(rom, cell, ptr_bytes, f"ptr:{table}[{i:03X}]")
            if table == "82:A7AC":
                mirror_cell = 0x180000 + (orig_cell & 0x7FFF)
                assert B0_MIRROR_START <= mirror_cell < B0_MIRROR_END
                assert mirror_cell not in written_cells, f"duplicate mirror cell {mirror_cell:#x}"
                written_cells.add(mirror_cell)
                wlog.put(rom, mirror_cell, ptr_bytes, f"ptr:B0:A7AC[{i:03X}]")
            wlog.put(rom, pos, data, f"text:{entry['id']}#{i:03X}")
            written_tables[table] = written_tables.get(table, 0) + 1
            slot_rows.append(
                f"{table}\t{i:03X}\t{cell:06X}\t{0xB0 + bank:02X}\t{new_ptr:04X}\t{pos:06X}\t{len(data)}\t{entry['id']}\t{group}"
            )
            if not ((not bank and i in marker.BUFFER) or entry["jp"] == "{end}"):
                string_rows.append(f"{entry['id']}#{i:03X}\t{0xB0 + bank:02X}{new_ptr:04X}")

    assert written_tables == expected_tables, f"table count mismatch: {written_tables} != {expected_tables}"
    assert fixed_written == 5, f"expected 5 fixed high-score names, wrote {fixed_written}"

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
    if strings_path:
        strings_path = Path(strings_path)
        strings_path.parent.mkdir(parents=True, exist_ok=True)
        strings_path.write_text("\n".join(string_rows) + "\n", encoding="utf8", newline="\n")
    if writes_path:
        wlog.save(writes_path)

    return bytes(rom), wlog.entries
