"""Phase 7 English build checks: romdiff + write log, hook safety, pointer integrity, assets, gfx bounds.

Builds into a module-scoped temporary directory; never trusts build/*.sfc.
"""
import re
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import build as buildmod  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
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
# Exact original code spans overwritten by tools/vwf.asm hooks (file offset, exclusive end).
HOOK_SPANS = (
    (0x009A96, 0x009A9C),  # 81:9A96 menu cursor ptr
    (0x00E4C6, 0x00E4CC),  # 81:E4C6 status days left
    (0x00E8FB, 0x00E901),  # 81:E8FB moves left
    (0x01202F, 0x012036),  # 82:A02F buffered stamp
    (0x0120F5, 0x0120FC),  # 82:A0F5 buffered advance
    (0x0125C0, 0x0125C7),  # 82:A5C0 timed stamp
    (0x012755, 0x01275C),  # 82:A755 timed advance
    (0x02281F, 0x022825),  # 84:A81F confirm days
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
        "export": export,
        "slots": slots,
        "writes": writes,
    }


def test_romdiff_writes_and_allowed_ranges(built):
    writes = romdiff.load_writes(str(built["writes"]))
    # 1. Every byte change matches the write log (no overlaps, exact orig bytes, no overwritten writes, no unlogged diffs)
    errs, ok = romdiff.check(built["orig"], built["image"], [], writes)
    assert errs == [], "\n".join(errs[:20])
    assert ok > 0
    # 2. Every byte change also lies inside tools/allowed_ranges.txt
    allowed = load_allowed_ranges()
    errs2, _ = romdiff.check(built["orig"], built["image"], allowed, [])
    assert errs2 == [], "\n".join(errs2[:20])


def test_hooks_do_not_swallow_branch_targets(built):
    """Disassemble +-4 KB around each hook span on the original ROM; no branch/call may land strictly inside."""
    orig = built["orig"]
    branch_re = re.compile(
        r"\b(BRA|BRL|BCC|BCS|BEQ|BNE|BMI|BPL|BVC|BVS|JMP|JSR|JML|JSL)\s+\$([0-9A-Fa-f]{4,6})\b"
    )
    bad = []
    for lo, hi in HOOK_SPANS:
        bank = 0x80 + (lo // 0x8000)
        bank_base = (lo // 0x8000) * 0x8000
        start_off = max(bank_base, lo - 0x1000)
        end_off = min(bank_base + 0x8000, hi + 0x1000)
        start_cpu = (bank << 16) | (0x8000 + (start_off & 0x7FFF))
        # Walk up to 3000 instructions covering the +-4 KB window
        for line in dis65816.disasm(orig, start_cpu, 3000, "lorom", m8=False, x8=False):
            parts = line.split()
            if len(parts) < 2:
                continue
            cur_off = int(parts[1], 16)
            if cur_off >= end_off:
                break
            m = branch_re.search(line)
            if not m:
                continue
            op, tgt_s = m.group(1), m.group(2)
            tgt = int(tgt_s, 16)
            if len(tgt_s) == 4:
                if tgt < 0x8000:
                    continue
                tgt_off = bank_base + (tgt & 0x7FFF)
            else:
                tgt_bank = (tgt >> 16) & 0x7F
                tgt_off = tgt_bank * 0x8000 + (tgt & 0x7FFF)
            if lo < tgt_off < hi:
                bad.append(f"hook {lo:06X}-{hi:06X} swallowed target {tgt_off:06X} from {line.strip()}")
    assert bad == [], "\n".join(bad)


def test_every_pointer_slot_and_control_codes(built):
    """Every written pointer lands inside its bank, decodes cleanly, respects copy bounds, and preserves control codes."""
    image = built["image"]
    orig = built["orig"]
    en_codes = set(latin.CODES.values()) | set(range(0x80, 0x90)) | {0xBE, 0xBF, *range(0xF3, 0x100)}
    for entry in marker.script():
        off = int(entry["off"], 16)
        if entry.get("status") == "fixed":
            raw = image[off:off + 4]
            assert raw == latin.encode(entry["en"]).ljust(4, b"\x00")
        for slot in entry["slots"]:
            table, i = slot["table"], slot["index"]
            main = table == "82:A7AC"
            orig_cell = int(slot["cell"], 16)
            cell = 0x188000 + (orig_cell & 0x7FFF) if (table.startswith("81:") or table in ("84:8E80", "84:8EBC")) else orig_cell
            ptr, = struct.unpack_from("<H", image, cell)
            assert 0x8000 <= ptr < (0x10000 if main else 0xF9AF)
            pos = (0x178000 if main else 0x180000) + ptr
            # Walk bytes respecting 2-byte F8 nn (and F1 xx in verbatim BUFFER entries)
            k = pos
            while image[k] != 0xFF:
                k += 2 if image[k] in (0xF1, 0xF8) else 1
            raw = image[pos:k + 1]
            if (main and i in marker.BUFFER) or entry["jp"] == "{end}":
                assert raw == orig[off:off + entry["len"]]
                continue
            group = marker.group_for(table, i)
            if group == "grid":
                assert len(raw) > 20
                continue
            j = 0
            while j < len(raw):
                b = raw[j]
                assert b in en_codes, f"{entry['id']} has unexpected byte {b:#x} in {raw.hex()}"
                j += 2 if b == 0xF8 else 1
            if group in insert.COPY_LIMITS:
                assert len(raw) <= insert.COPY_LIMITS[group]
            if group == "element":
                assert raw[3] == 0xC0
            # Verify control codes F3-F9 (variable substitutions) match original byte stream counts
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
            orig_raw = orig[off:off + entry["len"]]
            assert var_codes(raw) == var_codes(orig_raw), f"{entry['id']} variable codes mismatch"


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


def test_relocated_table_bank_immediates_complete(built):
    """Every code reference to a relocated text table bank immediate in $80-$85 is rewritten."""
    patched = {off for _, _, offs in insert.BANK_PATCHES for off in offs}
    assert len(patched) == 23
    # Confirm none of the 22 bank immediates still holds the old bank in the built ROM
    for old, new, offs in insert.BANK_PATCHES:
        for off in offs:
            assert built["orig"][off] == old
            assert built["image"][off] == new


def test_gfx_rectcover_bounds():
    assert gfx.check_bounds() == []


def test_nameplates_in_sync():
    assert nameplates.main(["--check"]) == 0
