"""Phase 7 English build checks: romdiff + write log, Asar spans, hook branch targets, reader audit,
pointer exactness, leftover-Japanese scan, assets, gfx bounds, and negative regressions.

Builds into a module-scoped temporary directory; never trusts build/*.sfc.
"""
import json
import struct
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import build as buildmod  # noqa: E402
import extract  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import jp_scan  # noqa: E402
import latin  # noqa: E402
import marker  # noqa: E402
import nameplates  # noqa: E402
import romdiff  # noqa: E402
import romimg  # noqa: E402
from skill import SCRIPTS  # noqa: E402

if SCRIPTS not in sys.path:
    sys.path.append(SCRIPTS)
import dis65816  # noqa: E402

# Assets intentionally replaced by tools/gfx.py (0ED/0EF share one block).
REDRAWN_ASSETS = {0x0ED, 0x0EE, 0x0EF, 0x213, 0x220, *range(0x221, 0x22D), 0x237, 0x238, 0x23A, 0x24B}
# Exact original code spans overwritten by tools/vwf.asm hooks: (lo, hi, verified_entries).
# Each entry is (file_offset, m8, x8) proving true instruction boundaries and register widths.
HOOK_SPECS = (
    (0x009A96, 0x009A9C, ((0x009A6B, False, False),)),             # 81:9A96 menu cursor ptr
    (0x00E4C6, 0x00E4CC, ((0x00E481, False, False),)),             # 81:E4C6 status days left
    (0x00E8FB, 0x00E901, ((0x00E8EE, False, False), (0x00E91D, False, False))),  # 81:E8FB moves left
    (0x011FE3, 0x011FE8, ((0x011DCA, False, False),)),             # 82:9FE3 buffered glyph fetch
    (0x01257E, 0x012583, ((0x012365, False, False),)),             # 82:A57E timed glyph fetch
    (0x01202F, 0x012036, ((0x011DCA, False, False),)),             # 82:A02F buffered stamp
    (0x0120F5, 0x0120FC, ((0x011DCA, False, False),)),             # 82:A0F5 buffered advance
    (0x0125C0, 0x0125C7, ((0x012365, False, False),)),             # 82:A5C0 timed stamp
    (0x012755, 0x01275C, ((0x012365, False, False),)),             # 82:A755 timed advance
    (0x02281F, 0x022825, ((0x022623, False, False),)),             # 84:A81F confirm days
    # Typed names of up to 7 letters: the spans the hooks jump over count as swallowed.
    (0x0217EC, 0x021816, ((0x021791, False, False),)),             # 84:97EC high-score name store
    (0x0223FF, 0x022405, ((0x0223C9, False, False),)),             # 84:A3FF high-score name load
    (0x0224C4, 0x022505, ((0x0224A7, False, False),)),             # 84:A4C4 file 1 name
    (0x022537, 0x022578, ((0x02251A, False, False),)),             # 84:A537 file 2 name
    (0x0235E1, 0x0235F9, ((0x0235C7, False, False),)),             # 84:B5E1 typing buffer init
    (0x0236E7, 0x023741, ((0x0236E7, False, False),)),             # 84:B6E7 name commit
    (0x023923, 0x023926, ((0x02391B, False, False),)),             # 84:B923 next cell limit
    (0x02393F, 0x02394A, ((0x023932, False, False),)),             # 84:B93F erase letter
    (0x02396D, 0x023970, ((0x02396A, False, False),)),             # 84:B96D full name
    (0x023976, 0x023977, ((0x023972, False, False),)),             # 84:B976 letter index
    (0x02398F, 0x023992, ((0x023986, False, False),)),             # 84:B98F cursor hide
    (0x02399A, 0x0239A8, ((0x023986, False, False),)),             # 84:B99A cursor position
)
# Six computed ADC #$A7AC yokai name readers (routine start, bank imm offset, dest WRAM addr).
YOKAI_NAME_READERS = (
    (0x00E6E2, 0x00E6EF, 0x9E28),  # $81:E6E2 -> $7F:9E28
    (0x00E708, 0x00E715, 0x9E14),  # $81:E708 -> $7F:9E14
    (0x00E72E, 0x00E73B, 0xA36A),  # $81:E72E -> $7F:A36A
    (0x00E754, 0x00E761, 0x9E00),  # $81:E754 -> $7F:9E00
    (0x00E77A, 0x00E787, 0x9DEC),  # $81:E77A -> $7F:9DEC
    (0x022E09, 0x022E16, 0x9E14),  # $84:AE09 -> $7F:9E14
)


def load_allowed_ranges():
    ranges = []
    for line in (ROOT / "tools/allowed_ranges.txt").read_text(encoding="utf8").splitlines():
        token = line.split("#", 1)[0].strip()
        if not token:
            continue
        lo, _, hi = token.partition("-")
        lo_i = int(lo, 16)
        hi_i = int(hi, 16) if hi else lo_i
        ranges.append(range(lo_i, hi_i + 1))
    return ranges


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    td = tmp_path_factory.mktemp("en_build")
    out = td / "en.sfc"
    export = td / "en.tsv"
    slots = td / "slots.tsv"
    writes = td / "writes.txt"
    image, stats = buildmod.build_en(out=out, export=export, slots=slots, writes=writes)
    orig = Path(buildmod.SRC).read_bytes()
    return {
        "orig": orig,
        "image": image,
        "stats": stats,
        "out": out,
        "export": export,
        "slots": slots,
        "writes": writes,
    }


def _decode_inst(rom, pc, m8, x8):
    op = rom[pc]
    mn, mode = dis65816.OPS[op]
    if mode in ("immM", "immX"):
        wide = not (m8 if mode == "immM" else x8)
        size = 3 if wide else 2
    else:
        size = dis65816.SIZE.get(mode, 2)
    raw = rom[pc:pc + size]
    val = int.from_bytes(raw[1:], "little") if size > 1 else 0
    bbase = (pc // 0x8000) * 0x8000
    cpu = 0x8000 | (pc & 0x7FFF)
    tgt_off = None
    if mode == "rel":
        d = val - 256 if val > 127 else val
        tgt_off = bbase + ((cpu + 2 + d) & 0x7FFF)
    elif mode == "rell":
        d = val - 65536 if val > 32767 else val
        tgt_off = bbase + ((cpu + 3 + d) & 0x7FFF)
    elif mn in ("JMP", "JSR") and mode == "abs" and val >= 0x8000:
        tgt_off = bbase + (val & 0x7FFF)
    elif mn in ("JML", "JSL") and mode == "long":
        tb = (val >> 16) & 0xFF
        ta = val & 0xFFFF
        if tb >= 0x80 and ta >= 0x8000:
            tgt_off = ((tb & 0x7F) * 0x8000) + (ta & 0x7FFF)
    nm, nx = m8, x8
    if mn == "REP":
        nm, nx = m8 and not (val & 0x20), x8 and not (val & 0x10)
    elif mn == "SEP":
        nm, nx = m8 or bool(val & 0x20), x8 or bool(val & 0x10)
    return size, mn, mode, tgt_off, nm, nx


def find_swallowed_branch_targets(rom, hook_specs=HOOK_SPECS):
    """Full-window (+-4 KB) 65816 branch-target verification with flow-established instruction boundaries.

    Stage 1 runs recursive-descent flow disassembly from verified routine entry points plus all
    JSL/JML call/jump targets from code banks $80-$8B into the window, tracking (m8, x8) across
    REP/SEP and asserting every hook start is a true instruction boundary.
    Stage 2 walks the entire [start_off, end_off) byte range with no instruction cap, syncing to
    verified flow boundaries and asserting 100% byte coverage.
    """
    bad = []
    # Collect all JSL/JML targets in banks $80-$8B once to seed flow analysis.
    long_targets = {}
    for i in range(0x060000 - 4):
        if rom[i] in (0x22, 0x5C):
            tb = rom[i + 3]
            ta = rom[i + 1] | (rom[i + 2] << 8)
            if 0x80 <= tb <= 0x8B and ta >= 0x8000:
                t_off = ((tb & 0x7F) * 0x8000) + (ta & 0x7FFF)
                long_targets.setdefault(tb, set()).add(t_off)

    for lo, hi, verified_entries in hook_specs:
        bank = 0x80 + (lo // 0x8000)
        bbase = (lo // 0x8000) * 0x8000
        start_off = max(bbase, lo - 0x1000)
        end_off = min(bbase + 0x8000, hi + 0x1000)

        # Stage 1: recursive-descent flow from verified entries + JSL/JML targets in window.
        inst_map = {}
        interior = set()
        seen = set()
        work = list(verified_entries)
        for t_off in sorted(long_targets.get(bank, ())):
            if start_off <= t_off < end_off:
                work.append((t_off, False, False))

        while work:
            pc, m8, x8 = work.pop()
            if not (start_off <= pc < end_off) or (pc, m8, x8) in seen:
                continue
            seen.add((pc, m8, x8))
            size, mn, mode, tgt_off, nm, nx = _decode_inst(rom, pc, m8, x8)
            if pc + size > len(rom):
                continue
            inst_map[pc] = (size, mn, mode, tgt_off)
            for b in range(pc + 1, pc + size):
                interior.add(b)
            nxt = pc + size
            if mode == "rel":
                work.append((tgt_off, nm, nx))
                if mn != "BRA":
                    work.append((nxt, nm, nx))
            elif mode == "rell":
                work.append((tgt_off, nm, nx))
            elif mn in ("JMP", "JSR") and mode == "abs" and tgt_off is not None:
                work.append((tgt_off, nm, nx))
                if mn == "JSR":
                    work.append((nxt, nm, nx))
            elif mn in ("RTS", "RTL", "RTI", "JML", "BRK", "COP", "STP") or mn == "JMP":
                pass
            else:
                work.append((nxt, nm, nx))

        assert lo in inst_map, f"hook start {lo:06X} not reached as verified instruction boundary"

        # Stage 2: walk every byte of [start_off, end_off) with no instruction cap.
        # Verified flow instructions advance by exact instruction size (skipping verified operand bytes);
        # any unverified byte offset is inspected at every byte phase so phase desync cannot hide a branch.
        cur = start_off
        inspected_bytes = 0
        while cur < end_off:
            if cur in inst_map:
                size, mn, mode, tgt_off = inst_map[cur]
                # A branch inside the replaced span itself never runs.
                if tgt_off is not None and lo < tgt_off < hi and not lo <= cur < hi:
                    bad.append(f"hook {lo:06X}-{hi:06X} swallowed target {tgt_off:06X} from flow {mn} @{cur:06X}")
                inspected_bytes += min(size, end_off - cur)
                cur += size
                continue
            if cur in interior:
                inspected_bytes += 1
                cur += 1
                continue
            size, mn, mode, tgt_off, _, _ = _decode_inst(rom, cur, False, False)
            if tgt_off is not None and lo < tgt_off < hi:
                bad.append(f"hook {lo:06X}-{hi:06X} swallowed target {tgt_off:06X} from sweep {mn} @{cur:06X}")
            inspected_bytes += 1
            cur += 1

        assert cur >= end_off and inspected_bytes == end_off - start_off, (
            f"hook {lo:06X}-{hi:06X} incomplete window coverage: {inspected_bytes}/{end_off - start_off}"
        )
    return bad


def verify_built_pointers(orig, image):
    """Independent exact-byte verification of every pointer slot (960 primary + 519 mirrored $B0:A7AC)."""
    expected_tables = insert.independent_table_counts()
    assert len(expected_tables) == 16 and sum(expected_tables.values()) == 960

    readers, r_errs = jp_scan.check_readers(orig, image)
    assert r_errs == [], "\n".join(r_errs)

    slots, s_errs = jp_scan.extract_built_slots(orig, image, readers)
    assert s_errs == [], "\n".join(s_errs)

    # Exact byte match against translated, generated, verbatim, fixed, and inline defaults.
    _, reach_errs = jp_scan.check_reached_strings(orig, image, slots)
    assert reach_errs == [], "\n".join(reach_errs[:20])

    # Verify per-table counts, copy bounds, element byte 3, and variable code counts match original.
    entries_by_id = {e["id"]: e for e in marker.script()}
    seen_tables = {}

    def var_codes(bs):
        out = []
        k = 0
        while k < len(bs):
            b = bs[k]
            if b == 0xF1:
                k += 2
                continue
            if b == 0xF8:
                out.append((0xF8, bs[k + 1]))
                k += 2
                continue
            if b in (0xF3, 0xF4, 0xF5, 0xF6, 0xF7, 0xF9):
                out.append((b,))
            k += 1
        return sorted(out)

    for cell, target, table, i, bank, eid, group, kind in slots:
        if kind == "primary":
            seen_tables[table] = seen_tables.get(table, 0) + 1
        entry = entries_by_id[eid]
        off = int(entry["off"], 16)
        raw = jp_scan.read_terminated_string(image, target)
        is_main = table in ("82:A7AC", "B0:A7AC")
        if (is_main and i in marker.BUFFER) or entry["jp"] == "{end}" or group == "grid":
            continue
        if group in insert.COPY_LIMITS:
            assert len(raw) <= insert.COPY_LIMITS[group], f"{eid} ({group}): {len(raw)}B > {insert.COPY_LIMITS[group]}"
        if group == "element":
            assert raw[3] == 0xC0, f"{eid} element byte 3 != 0xC0"
        orig_raw = orig[off:off + entry["len"]]
        assert var_codes(raw) == var_codes(orig_raw), f"{eid} variable codes mismatch"

    assert seen_tables == expected_tables


def test_romdiff_writes_allowed_ranges_and_full_asar_spans(built):
    writes = romdiff.load_writes(str(built["writes"]))
    # 1. Every byte change matches the write log (no overlaps, exact orig bytes, no overwritten writes, no unlogged diffs)
    errs, ok = romdiff.check(built["orig"], built["image"], [], writes)
    assert errs == [], "\n".join(errs[:20])
    assert ok > 0
    # 2. Every byte change also lies inside tools/allowed_ranges.txt
    allowed = load_allowed_ranges()
    errs2, _ = romdiff.check(built["orig"], built["image"], allowed, [])
    assert errs2 == [], "\n".join(errs2[:20])
    # 3. Asar log records COMPLETE spans from 00-filled and FF-filled assemblies (including FF bytes like 0x1E810D)
    want_spans = insert.vwf_written_spans(len(built["image"]))
    logged_asm = [(off, new) for off, _, new, by in writes if by.startswith("asm:vwf@")]
    assert logged_asm == want_spans
    total_asm_bytes = sum(len(data) for _, data in logged_asm)
    assert total_asm_bytes >= 371
    # Specifically verify the suffix terminator at 0x1E810D is covered by a logged asm span.
    assert any(off <= 0x1E810D < off + len(data) and data[0x1E810D - off] == 0xFF for off, data in logged_asm)


def test_hooks_do_not_swallow_branch_targets(built):
    bad = find_swallowed_branch_targets(built["orig"])
    assert bad == [], "\n".join(bad)


def test_branch_target_checker_catches_far_end_jump(built):
    # Negative regression 1: JMP at the far end of the $82:A755 window (0x013759, >647B past the old 3000-inst cap)
    # targeting hook interior 0x012757 ($82:A757).
    tampered = bytearray(built["orig"])
    tampered[0x013759:0x01375C] = bytes((0x4C, 0x57, 0xA7))  # JMP $A757
    spec = {lo: (lo, hi, entries) for lo, hi, entries in HOOK_SPECS}
    hits = find_swallowed_branch_targets(bytes(tampered), (spec[0x012755],))
    assert any("012757" in h and "013759" in h for h in hits), f"missed far-end jump: {hits}"

    # Negative regression 2: relative branch from inside verified $82:A0F5 routine targeting hook interior 0x0120F6.
    tampered2 = bytearray(built["orig"])
    # $82:A0E5 is `LDY #$0000` (3 bytes); replace with `BRA $A0F6` (80 0F, +0x0F from A0E7 -> A0F6).
    tampered2[0x0120E5:0x0120E7] = bytes((0x80, 0x0F))
    hits2 = find_swallowed_branch_targets(bytes(tampered2), (spec[0x0120F5],))
    assert any("0120F6" in h and "0120E5" in h for h in hits2), f"missed routine interior branch: {hits2}"


def test_every_pointer_slot_exact_bytes_and_swapped_regression(built):
    verify_built_pointers(built["orig"], built["image"])

    # Negative regression: swapping built pointers for slots 024 and 025 must FAIL.
    tampered = bytearray(built["image"])
    c24 = 0x0127AC + 2 * 0x024
    c25 = 0x0127AC + 2 * 0x025
    tampered[c24:c24 + 2], tampered[c25:c25 + 2] = tampered[c25:c25 + 2], tampered[c24:c24 + 2]
    with pytest.raises(AssertionError):
        verify_built_pointers(built["orig"], bytes(tampered))


def test_recompressed_assets_decode_and_only_intended_leaves_changed(built):
    orig_entries, orig_blocks = romimg.unpack(built["orig"])
    new_entries, new_blocks = romimg.unpack(built["image"])
    assert len(new_entries) == len(orig_entries) == 693
    assert len(new_blocks) == len(orig_blocks) == 620
    changed_indices = set()
    for oe, ne in zip(orig_entries, new_entries):
        assert oe.index == ne.index and oe.in_rom == ne.in_rom
        if not oe.in_rom:
            continue
        ob, nb = orig_blocks[oe.addr], new_blocks[ne.addr]
        if ob.data != nb.data:
            changed_indices.add(oe.index)
    assert changed_indices == REDRAWN_ASSETS


def test_all_readers_and_six_yokai_name_readers(built):
    """Independent reader scan + simulate all 6 ADC #$A7AC yokai readers across all 72 yokai
    on BOTH the English build and the marker build."""
    orig = built["orig"]
    en_img = built["image"]
    readers, errs = jp_scan.check_readers(orig, en_img)
    assert errs == [], "\n".join(errs)
    assert len(readers) == 29

    # Build marker ROM in memory to verify the same 6 readers work on marker builds too.
    with TemporaryDirectory() as td:
        mk_img = bytes(marker.insert(orig, Path(td) / "mk.tsv"))

    entries_by_slot = {
        slot["index"]: entry
        for entry in marker.script()
        for slot in entry["slots"]
        if slot["table"] == "82:A7AC"
    }

    for label, rom_img, check_exact in (("en", en_img, True), ("marker", mk_img, False)):
        for routine_off, bank_imm_off, want_wram in YOKAI_NAME_READERS:
            # Verify machine code structure of each reader directly from the built ROM.
            assert rom_img[routine_off:routine_off + 4] == b"\x5a\x18\x69\x24", f"{label} reader {routine_off:06X}"
            add_base, = struct.unpack_from("<H", rom_img, routine_off + 8)
            assert add_base == 0xA7AC
            bank = rom_img[bank_imm_off]
            assert bank == 0xB0, f"{label} reader {routine_off:06X} bank is ${bank:02X}, want $B0"
            copy_len, = struct.unpack_from("<H", rom_img, routine_off + 32)
            assert copy_len == 0x14
            dest_wram, = struct.unpack_from("<H", rom_img, routine_off + 27)
            assert dest_wram == want_wram

            # Simulate the exact 20-byte copy for all 72 yokai (indices 0..71 -> slots 024..06B).
            for yid in range(72):
                slot_idx = yid + 0x24
                tbl_cpu = add_base + 2 * slot_idx
                tbl_off = extract.bank_file(bank, tbl_cpu)
                str_ptr, = struct.unpack_from("<H", rom_img, tbl_off)
                assert 0x8000 <= str_ptr <= 0xFFFF
                str_off = extract.bank_file(bank, str_ptr)
                copied = rom_img[str_off:str_off + copy_len]
                assert 0xFF in copied, f"{label} reader {routine_off:06X} yokai {yid} (slot {slot_idx:03X}) missing FF in 20B copy"
                term_idx = copied.index(0xFF)
                got_str = copied[:term_idx + 1]
                assert len(got_str) <= 16, f"{label} yokai {yid} exceeds 16B copy limit"
                if check_exact:
                    want_str = insert.encode_en(entries_by_slot[slot_idx]["en"], "ally")
                    assert got_str == want_str, f"yokai {yid} mismatch via {routine_off:06X}: {got_str.hex()} != {want_str.hex()}"


def test_jp_scan_and_negative_leftover_jp_pointer(built):
    ok, summary, errs = jp_scan.scan(built["orig"], built["image"], built_path=built["out"])
    assert ok, f"{summary}\n" + "\n".join(errs[:20])

    # Negative test A: a two-column slots file with pointers left in original Japanese data
    # (0x012BBA single-kanji "２人" and 0x012BC6 prose "なん人であそびますか？") MUST be caught by jp_left.py (exit 1).
    with TemporaryDirectory() as td:
        bad_slots = Path(td) / "bad_slots.txt"
        bad_slots.write_text(
            "0127AC 012BBA # tampered pointer into original JP message 000\n"
            "0127AE 012BC6 # tampered pointer into original JP message 001\n",
            encoding="utf8",
        )
        jpl_ok, jpl_out = jp_scan.run_jp_left(built["out"], bad_slots)
        assert not jpl_ok, f"jp_left.py failed to catch pointer into original JP data: {jpl_out}"
        assert "0x012BBB" in jpl_out and "0x012BC6" in jpl_out

    # Negative test B: reverting one of the 6 yokai reader banks to $82 MUST fail jp_scan.scan().
    tampered_bank = bytearray(built["image"])
    tampered_bank[0x00E6EF] = 0x82
    ok_b, _, errs_b = jp_scan.scan(built["orig"], bytes(tampered_bank))
    assert not ok_b and any("00E6EF" in e for e in errs_b)

    # Negative test C: pointing slot 000 in $82:A7AC at untranslated Japanese bytes inside $B0 MUST fail.
    tampered_jp = bytearray(built["image"])
    # Write original Japanese message 000 into unused tail of $B0 and point slot 000 at it.
    jp_msg0 = built["orig"][0x012BBA:0x012BBA + 13]
    tampered_jp[0x187F00:0x187F00 + len(jp_msg0)] = jp_msg0
    struct.pack_into("<H", tampered_jp, 0x0127AC, 0xFF00)
    ok_c, _, errs_c = jp_scan.scan(built["orig"], bytes(tampered_jp))
    assert not ok_c and any("82:A7AC[000]" in e for e in errs_c)


def test_gfx_rectcover_bounds():
    assert gfx.check_bounds() == []


def test_nameplates_in_sync():
    assert nameplates.main(["--check"]) == 0


def test_kss_ops_fit_vram_staging_buffer(built):
    """Every KSS op in every built asset must write <= 0x800 words (4096 bytes) so the streaming VRAM
    decompressor ($80:DA98, $7F:4224 staging buffer) never overflows into $7F:5E34/$7F:5E36."""
    _, blocks = romimg.unpack(built["image"])
    for addr, blk in blocks.items():
        s = blk.stream
        if not s:
            continue
        p = 0
        while p < len(s):
            b0 = s[p]
            if b0 & 0x80:
                t = (b0 >> 4) & 7
                n = ((b0 & 0x0F) << 8) | s[p + 1]
                p += 2
            else:
                t = b0 >> 4
                n = b0 & 0x0F
                p += 1
                if n == 0:
                    break
            assert n <= 0x800, f"asset {addr:06X}: op T={t} writes {n} words (>0x800 VRAM staging cap)"
            if t == 0:
                p += 2 * n
            elif t in (1, 3):
                p += 1 + n
            elif t == 2:
                p += 2
            elif t == 4:
                p += 1


def test_intro_story_pages_draw_their_english(built):
    """Every $A6 text map the boot code copies goes through intro_page, and its map + own tiles give the English page
    (human QA 001: 14 pages kept their Japanese maps on a sheet redrawn for page 1 only)."""
    img, orig = built["image"], built["orig"]
    call = b"\x22\xa5\xe4\x80"
    copies = set()
    for code in range(0x2A00, 0x3500):    # LDA #map / STA $70 / LDA #$00A6 .. STA $50 (layer 3 = BG3 text) / JSL
        if orig[code] == 0xA9 and orig[code + 3:code + 10] == b"\x85\x70\xa9\xa6\x00\x85\x72":
            if orig[code + 0x1E:code + 0x27] == b"\xa9\x03\x00\x85\x50" + call:
                copies.add(code)
    assert copies == set(gfx.INTRO_CODE)
    pages = gfx.intro_text(gfx.text())
    assert len(pages) == 15 and all(pages)
    for n, (code, lines) in enumerate(zip(gfx.INTRO_CODE, pages, strict=True)):
        assert img[code + 0x23:code + 0x27] == b"\x22\x00\x84\xbd"
        addr, src, size = struct.unpack_from("<3H", img, gfx.INTRO_BANK + 6 * n)
        assert addr == struct.unpack_from("<H", img, code + 1)[0]
        tiles = bytes(16) + img[gfx.INTRO_BANK + (src & 0x7FFF):][:size]
        off = gfx.lorom(0xA6, addr)
        want = gfx.canvas(256, 224)
        for line, y in zip(lines, (76, 100, 116)):
            gfx.draw(want, line, 128, y, center=True)
        assert gfx.map_canvas(tiles, img[off:off + 0x700], 32, 28) == want, f"page {n + 1}"


def test_default_names_are_full_names_in_every_copy(built):
    """Human QA 002: the 4-byte name fields hold one code, $E4 + n, that prints the whole name from $BD:8800."""
    img = built["image"]
    names = []
    for n in range(4):
        ptr, = struct.unpack_from("<H", img, 0x1E8800 + 2 * n)
        start = 0x1E8000 + (ptr & 0x7FFF)
        names.append(img[start:img.index(b"\xff", start)])
        assert [img[0x237CD + 8 * n + 2 * k] for k in range(4)] == [0xE4 + n, 0xFF, 0xFF, 0xFF]
    assert names == [latin.encode(s) for s in ("Yukinko", "Kappa", "Hitotsume", "Karakasa")]
    scores = [img[0x2EE + 16 * r:0x2EE + 16 * r + 4] for r in range(5)]
    assert scores == [bytes((c, 0, 0, 0)) for c in (0xE4, 0xE5, 0xE6, 0xE7, 0xE4)]
    # no letter, icon or translated string may use the codes for anything else
    assert not set(range(0xE4, 0xED)) & (set(latin.CODES.values()) | set(latin.BITMAP))
    # 7 typed letters clear the score column too
    # the score column clears the widest name
    assert max(sum(latin.WIDTH[c] for c in s) for s in names) < 52
    assert 7 * max(latin.WIDTH[c] for c in latin.CODES.values()) < 52


def test_stat_comparison_values_start_in_one_column():
    """The charm shop's HP / Attack / Defense rows pad their labels to one x in the proportional font."""
    entries = json.loads((ROOT / "script/82_messages.json").read_text(encoding="utf8"))["entries"]
    en = {e["id"]: e["en"] for e in entries}
    for key in ("82:01485A", "82:0148A1"):
        labels = [row.split("{str_")[0] for row in en[key].split("{wait}")[0].split("{nl}")[:3]]
        assert {latin.width(s) for s in labels} == {44}, f"{key}: {labels}"


def test_dash_glyph_0xbd_and_win0b_shift(built):
    assert 0xBD in latin.BITMAP and latin.BITMAP[0xBD] == latin.BITMAP[latin.CODES["-"]]
    assert latin.WIDTH[0xBD] == latin.WIDTH[latin.CODES["-"]]
    img = built["image"]
    assert struct.unpack_from("<H", img, 0x11760)[0] == 17  # win 0B shifted x=16->17
    assert img[0x009B22:0x009B30:2] == bytes([138] * 7)     # menu 05 cursor x=130->138
