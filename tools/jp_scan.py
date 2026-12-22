"""ROM-side leftover-Japanese, pointer-target, and text-reader scanner.

    python -X utf8 tools/jp_scan.py [--rom build/hyakkiyakou_en.sfc] [--slots-out build/jp_slots.txt]

1. Independently scans original ROM code banks ($80-$8B) for every direct 24-bit and computed 16-bit
   reference to any relocated text table or text range, and verifies every reader's bank immediate is
   rewritten to $B0/$B1 in the built ROM.
2. Reads actual pointer words and actual patched reader bank bytes directly from the built ROM across
   the authoritative table inventory in tools/extract.py (16 tables, 960 logical slots + 519 mirrored
   $B0:A7AC slots = 1,479 slot pairs), asserts full coverage and in-bounds targets, and writes a clean
   two-column `SLOT TARGET` file (`build/jp_slots.txt`) for `$SKILL/scripts/jp_left.py`.
3. Runs `$SKILL/scripts/jp_left.py --tbl tbl/jp.tbl --slots <file> --kanji-runs --min 2 --range 000000-17FFFF`
   over all original ROM banks (including every original Japanese text region), proving zero live pointers
   reach original Japanese data.
4. Accounts for the overlapping one-byte Latin/Japanese alphabets by walking every reached string in
   the built ROM and comparing its exact terminated byte sequence against expected translated, generated
   (keyboard grids + battle nameplates), verbatim (BUFFER / {end}, also verified kana/kanji-free via
   tbl/jp.tbl), fixed high-score, and inline default-name encodings.
"""
import argparse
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
import insert  # noqa: E402
import latin  # noqa: E402
import marker  # noqa: E402
from skill import SCRIPTS  # noqa: E402
from tbl import Table  # noqa: E402

if SCRIPTS not in sys.path:
    sys.path.append(SCRIPTS)
import jp_left  # noqa: E402

ORIG_ROM = ROOT / "rom" / "hyakkiyakou.sfc"
BUILT_ROM = ROOT / "build" / "hyakkiyakou_en.sfc"
SLOTS_OUT = ROOT / "build" / "jp_slots.txt"
JP_TBL = ROOT / "tbl" / "jp.tbl"

JP_CHAR = re.compile(r"[぀-ヿ㐀-鿿ｦ-ﾟ]")
EN_LEGAL_BYTES = set(latin.CODES.values()) | set(range(0x80, 0x90)) | {0xBE, 0xBF, *range(0xF3, 0x100)}
# Unreferenced/fragment strings documented in tools/extract.py (no pointer slots, unreachable dead bytes).
DOCUMENTED_UNREFERENCED = {
    "82:014878", "82:0148D7", "82:014951",
    "84:025254", "84:02525D", "84:025264",
}
# Expected relocated bank per table family.
TARGET_BANK = {
    "82:A7AC": 0xB0,
    "81:F9AF": 0xB1,
    "82:F311": 0xB1,
    "82:F53E": 0xB1,
    "84:8E80": 0xB1,
    "84:8EBC": 0xB1,
    "84:D09D": 0xB1,
    "84:D26C": 0xB1,
    "84:D73A": 0xB1,
    "A5:E35C": 0xB1,
}


def table_family(table_label):
    if table_label.startswith("81:"):
        return "81:F9AF"
    return table_label


def discover_text_readers(orig):
    """Independently scan code banks $80-$8B of `orig` for all direct 24-bit and computed 16-bit
    references to relocated text tables or text ranges (excluding fixed in-place $80:82EA).

    Returns list of dicts: {kind, site, table, orig_bank, want_bank, bank_imm_off}.
    """
    code_end = 0x060000  # banks $80-$8B; asset directory begins at $8C:8000 (0x060000)
    # Build table and text spans for relocated blocks (bank != 0x80).
    table_spans = []
    text_spans = []
    for blk in extract.BLOCKS:
        b = blk["bank"]
        if b == 0x80:
            continue
        for it in blk.get("index_tables", []):
            c = 0x8000 | (it["off"] & 0x7FFF)
            lbl = extract.table_label(it["off"])
            table_spans.append((b, c, c + 2 * it["count"] - 1, lbl))
        for tab in blk.get("tables", []):
            c = 0x8000 | (tab["off"] & 0x7FFF)
            lbl = tab.get("label") or extract.table_label(tab["off"])
            table_spans.append((b, c, c + 2 * tab["count"] - 1, lbl))
        for lo, hi in blk["ranges"]:
            text_spans.append((b, 0x8000 | (lo & 0x7FFF), 0x8000 | ((hi - 1) & 0x7FFF), blk["file"]))

    def match_table(bank, addr):
        for tb, lo, hi, lbl in table_spans:
            if bank == tb and lo <= addr <= hi:
                return lbl
        return None

    def match_text(bank, addr):
        for tb, lo, hi, lbl in text_spans:
            if bank == tb and lo <= addr <= hi:
                return lbl
        return None

    readers = []
    seen_sites = set()

    # 1. Direct 24-bit loads (LDA al / LDA al,x: 0xAF / 0xBF) into any relocated table or text span.
    for i in range(code_end - 4):
        op = orig[i]
        if op not in (0xAF, 0xBF):
            continue
        addr = orig[i + 1] | (orig[i + 2] << 8)
        bank = orig[i + 3]
        lbl = match_table(bank, addr)
        if not lbl:
            t_lbl = match_text(bank, addr)
            if t_lbl:
                raise AssertionError(f"unexpected direct 24-bit load into text range {t_lbl} at {i:#x}")
            continue
        # Expect STA dp (85 xx) followed by LDA #$00{bank} (A9 bank 00) ; STA dp+2 (85 xx+2) within next 10 bytes.
        imm_off = None
        for d in range(4, 12):
            if i + d + 2 < len(orig) and orig[i + d] == 0xA9 and orig[i + d + 1] == bank and orig[i + d + 2] == 0x00:
                imm_off = i + d + 1
                break
        if imm_off is None:
            raise AssertionError(f"direct 24-bit reader at {i:#x} ({lbl}) has no following LDA #${bank:02X}")
        fam = table_family(lbl)
        readers.append({
            "kind": "direct24",
            "site": i,
            "table": fam,
            "orig_bank": bank,
            "want_bank": TARGET_BANK[fam],
            "bank_imm_off": imm_off,
        })
        seen_sites.add(i)

    # 2. Computed / direct 16-bit pointer loads: (ADC/LDA/LDX/LDY #addr ; STA dp ; LDA #$00bank ; STA dp+2).
    for i in range(code_end - 10):
        if orig[i] not in (0x69, 0xA9, 0xA2, 0xA0):
            continue
        if orig[i + 3] != 0x85 or orig[i + 4] not in (0x70, 0x74, 0x80):
            continue
        if orig[i + 5] != 0xA9 or orig[i + 7] != 0x00 or orig[i + 8] != 0x85 or orig[i + 9] != orig[i + 4] + 2:
            continue
        addr = orig[i + 1] | (orig[i + 2] << 8)
        bank = orig[i + 6]
        lbl = match_table(bank, addr)
        if not lbl:
            t_lbl = match_text(bank, addr)
            if t_lbl:
                raise AssertionError(f"unexpected computed 16-bit load into text range {t_lbl} at {i:#x}")
            continue
        fam = table_family(lbl)
        readers.append({
            "kind": "computed16",
            "site": i,
            "table": fam,
            "orig_bank": bank,
            "want_bank": TARGET_BANK[fam],
            "bank_imm_off": i + 6,
        })
        seen_sites.add(i)

    readers.sort(key=lambda r: r["site"])
    return readers


def check_readers(orig, built):
    """Verify every discovered text reader in `orig` is rewritten to its relocated bank in `built`."""
    readers = discover_text_readers(orig)
    errs = []
    # Confirm every relocated table family has at least one discovered reader.
    found_families = {r["table"] for r in readers}
    missing_fams = set(TARGET_BANK) - found_families
    if missing_fams:
        errs.append(f"reader scan missed table families: {sorted(missing_fams)}")
    for r in readers:
        got = built[r["bank_imm_off"]]
        if got != r["want_bank"]:
            errs.append(
                f"reader {r['kind']}@{r['site']:06X} ({r['table']}): bank imm @{r['bank_imm_off']:06X} "
                f"is ${got:02X}, want ${r['want_bank']:02X}"
            )
    # Also confirm BANK_PATCHES matches the exact discovered set.
    declared = {off for _, _, offs in insert.BANK_PATCHES for off in offs}
    discovered = {r["bank_imm_off"] for r in readers}
    if declared != discovered:
        errs.append(
            f"BANK_PATCHES mismatch vs independent scan: extra={sorted(hex(x) for x in declared - discovered)} "
            f"missing={sorted(hex(x) for x in discovered - declared)}"
        )
    return readers, errs


def read_terminated_string(rom, pos):
    """Read an $FF-terminated string starting at `pos`, respecting 2-byte $F1/$F8 codes."""
    k = pos
    n = len(rom)
    while k < n and rom[k] != 0xFF:
        k += 2 if rom[k] in (0xF1, 0xF8) else 1
    if k >= n:
        raise ValueError(f"unterminated string at {pos:#x}")
    return bytes(rom[pos:k + 1])


def extract_built_slots(orig, built, readers=None):
    """Read actual pointer words and actual built reader banks for all 16 tables + $B0:A7AC mirror.

    Returns (slots, errs), where each slot is:
      (cell_off, target_off, table, index, bank, entry_id, group, kind)
    """
    if readers is None:
        readers = discover_text_readers(orig)
    # Map each table family -> actual reader bank byte(s) in `built`.
    fam_banks = {}
    for r in readers:
        fam_banks.setdefault(r["table"], set()).add(built[r["bank_imm_off"]])

    # Index script entries by (table, index) for metadata lookup.
    by_slot = {}
    for entry in marker.script():
        for slot in entry["slots"]:
            by_slot[(slot["table"], slot["index"])] = entry

    slots = []
    errs = []
    expected_counts = insert.independent_table_counts()

    for blk in extract.BLOCKS:
        for tab in blk.get("tables", []):
            table = tab.get("label") or extract.table_label(tab["off"])
            fam = table_family(table)
            banks = fam_banks.get(fam, set())
            if len(banks) != 1:
                errs.append(f"{table}: inconsistent reader banks in built ROM: {sorted(hex(b) for b in banks)}")
                bank = next(iter(banks)) if banks else blk["bank"]
            else:
                bank = next(iter(banks))

            for i in range(tab["count"]):
                orig_cell = tab["off"] + 2 * i
                entry = by_slot.get((table, i))
                if entry is None:
                    errs.append(f"{table}[{i:03X}]: missing from script/*.json")
                    continue
                group = marker.group_for(table, i)
                # Active pointer cell: mirrored in $B1 for 81:*, 84:8E80, 84:8EBC; in place otherwise.
                if table.startswith("81:") or table in ("84:8E80", "84:8EBC"):
                    cell = ((bank & 0x7F) * 0x8000) | (orig_cell & 0x7FFF)
                else:
                    cell = orig_cell
                if cell + 2 > len(built):
                    errs.append(f"{table}[{i:03X}]: pointer cell {cell:#x} out of ROM bounds")
                    continue
                ptr, = struct.unpack_from("<H", built, cell)
                if not (0x8000 <= ptr <= 0xFFFF):
                    errs.append(f"{table}[{i:03X}] @{cell:06X}: invalid LoROM ptr {ptr:#06x}")
                    continue
                target = extract.bank_file(bank, ptr)
                if not (0 <= target < len(built)):
                    errs.append(f"{table}[{i:03X}] @{cell:06X}: target {target:#x} out of ROM bounds")
                    continue
                slots.append((cell, target, table, i, bank, entry["id"], group, "primary"))

                # Also extract the mirrored $B0:A7AC pointer table used by the 6 computed ADC #$A7AC readers.
                if table == "82:A7AC":
                    mcell = ((bank & 0x7F) * 0x8000) | (orig_cell & 0x7FFF)
                    if mcell + 2 > len(built):
                        errs.append(f"B0:A7AC[{i:03X}]: mirror cell {mcell:#x} out of ROM bounds")
                        continue
                    mptr, = struct.unpack_from("<H", built, mcell)
                    if not (0x8000 <= mptr <= 0xFFFF):
                        errs.append(f"B0:A7AC[{i:03X}] @{mcell:06X}: invalid mirror ptr {mptr:#06x}")
                        continue
                    mtarget = extract.bank_file(bank, mptr)
                    if not (0 <= mtarget < len(built)):
                        errs.append(f"B0:A7AC[{i:03X}] @{mcell:06X}: target {mtarget:#x} out of ROM bounds")
                        continue
                    slots.append((mcell, mtarget, "B0:A7AC", i, bank, entry["id"], group, "mirror"))

    want_primary = sum(expected_counts.values())
    want_mirror = expected_counts["82:A7AC"]
    got_primary = sum(1 for s in slots if s[7] == "primary")
    got_mirror = sum(1 for s in slots if s[7] == "mirror")
    if got_primary != want_primary or got_mirror != want_mirror:
        errs.append(
            f"slot coverage mismatch: primary {got_primary}/{want_primary}, mirror {got_mirror}/{want_mirror}"
        )
    return slots, errs


def write_two_col_slots(slots, path):
    """Write a two-column `SLOT TARGET # note` file for `$SKILL/scripts/jp_left.py --slots`."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# Two-column pointer slots (built cell offset, resolved target file offset) for jp_left.py"]
    for cell, target, table, i, bank, eid, group, kind in slots:
        lines.append(f"{cell:06X} {target:06X} # {table}[{i:03X}] bank={bank:02X} {eid} {group}")
    path.write_text("\n".join(lines) + "\n", encoding="utf8", newline="\n")
    return path


def run_jp_left(built_path, slots_path, orig_end=0x17FFFF):
    """Invoke `$SKILL/scripts/jp_left.py` over all original ROM banks (`000000-17FFFF`) with the
    two-column `--slots` file. Asserts `jp_left.load_slots()` parses every entry in-bounds first."""
    built = Path(built_path).read_bytes()
    parsed = jp_left.load_slots(str(slots_path), built)
    expected_lines = sum(
        1 for ln in Path(slots_path).read_text(encoding="utf8").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    )
    if len(parsed) != expected_lines or expected_lines == 0:
        return False, f"jp_left.load_slots parsed {len(parsed)}/{expected_lines} slots"
    oob = [(t, s) for t, s in parsed if not (0 <= t < len(built))]
    if oob:
        return False, f"jp_left.load_slots has {len(oob)} out-of-bounds targets (first: {oob[0]})"

    cmd = [
        sys.executable, "-X", "utf8",
        str(Path(SCRIPTS) / "jp_left.py"),
        str(built_path),
        "--tbl", str(JP_TBL),
        "--slots", str(slots_path),
        "--kanji-runs", "--min", "1",
        "--range", f"000000-{orig_end:06X}",
    ]
    res = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    out = (res.stdout + res.stderr).strip()
    return res.returncode == 0, out


def check_reached_strings(orig, built, slots):
    """Walk every reached string in `built` and compare exact bytes against expected translated,
    generated, verbatim, fixed high-score, and inline default-name encodings."""
    errs = []
    jp_tbl = Table.load(JP_TBL)
    entries_by_id = {e["id"]: e for e in marker.script()}

    # Pre-compute expected keyboard bytes (using a clean copy of the original keycode grid).
    kb_expected = {}
    kb_buf = bytearray(orig)
    for page in range(3):
        kb_expected[page], _ = marker.keyboard(kb_buf, page)

    # Check every slot (primary + mirrored $B0:A7AC).
    counts = {"translated": 0, "generated": 0, "verbatim": 0}
    for cell, target, table, i, bank, eid, group, kind in slots:
        entry = entries_by_id[eid]
        off = int(entry["off"], 16)
        is_main = table in ("82:A7AC", "B0:A7AC")
        try:
            raw = read_terminated_string(built, target)
        except ValueError as exc:
            errs.append(f"{table}[{i:03X}] ({eid}): {exc}")
            continue

        if (is_main and i in marker.BUFFER) or entry["jp"] == "{end}":
            counts["verbatim"] += 1
            want = insert.verbatim(entry, i if is_main else None, orig)
            if raw != want:
                errs.append(f"{table}[{i:03X}] ({eid}) verbatim mismatch: got {raw.hex()}, want {want.hex()}")
            # the score-column code is ours; the original font had a glyph there
            decoded_jp, _ = jp_tbl.decode(raw.replace(bytes((insert.SCORE_COLUMN,)), b"\x00"), 0)
            if JP_CHAR.search(decoded_jp):
                errs.append(f"{table}[{i:03X}] ({eid}) verbatim entry contains Japanese: {decoded_jp!r}")
        elif group == "grid":
            counts["generated"] += 1
            want = kb_expected[i - 0x74]
            if raw != want:
                errs.append(f"{table}[{i:03X}] ({eid}) keyboard grid mismatch")
            if 0xF1 in raw:
                errs.append(f"{table}[{i:03X}] ({eid}) keyboard grid contains $F1 kanji escape")
        else:
            if is_main and 0x82 <= i <= 0xC9:
                counts["generated"] += 1
            else:
                counts["translated"] += 1
            want = insert.encode_en(entry["en"], group)
            if raw != want:
                errs.append(f"{table}[{i:03X}] ({eid}) bytes mismatch: got {raw.hex()}, want {want.hex()}")
            # Verify every byte is legal English + control (no $F1 kanji escape, no JP-only glyphs).
            j = 0
            while j < len(raw):
                b = raw[j]
                if b not in EN_LEGAL_BYTES:
                    errs.append(f"{table}[{i:03X}] ({eid}) illegal non-English byte {b:#04x} at +{j}")
                    break
                j += 2 if b == 0xF8 else 1
            if JP_CHAR.search(entry["en"]):
                errs.append(f"{table}[{i:03X}] ({eid}) English text contains Japanese: {entry['en']!r}")

    # Check fixed high-score names ($80:02EE+16n) and documented unreferenced entries.
    fixed_count = 0
    unreferenced_ids = set()
    for entry in marker.script():
        if entry.get("status") == "fixed":
            fixed_count += 1
            off = int(entry["off"], 16)
            want = insert.name_field(entry["en"])
            got = built[off:off + 4]
            if got != want:
                errs.append(f"fixed {entry['id']} @{off:06X}: got {got.hex()}, want {want.hex()}")
        elif not entry.get("slots"):
            unreferenced_ids.add(entry["id"])
    if fixed_count != 5:
        errs.append(f"expected 5 fixed high-score names, checked {fixed_count}")
    if unreferenced_ids != DOCUMENTED_UNREFERENCED:
        errs.append(f"unreferenced entries differ from documented exceptions: {sorted(unreferenced_ids)}")

    # Check inline empty-input default names ($84:B7CD).
    for idx, name in enumerate(insert.DEFAULT_NAMES):
        start = 0x237CD + 8 * idx
        want = insert.default_name_words(name)
        got = bytes(built[start + 2 * k] for k in range(4))
        if got != want:
            errs.append(f"inline default name {idx} @{start:06X}: got {got.hex()}, want {want.hex()}")

    # Confirm zero built slot targets fall inside any original Japanese text range.
    orig_jp_ranges = [
        (lo, hi, blk["file"])
        for blk in extract.BLOCKS if blk["bank"] != 0x80
        for lo, hi in blk["ranges"]
    ]
    for cell, target, table, i, bank, eid, group, kind in slots:
        for lo, hi, fname in orig_jp_ranges:
            if lo <= target < hi:
                errs.append(f"{table}[{i:03X}] @{cell:06X} targets original JP range {fname} ({target:06X})")
                break

    return counts, errs


def scan(orig, built, built_path=None, slots_out=None):
    """Run the full ROM-side Japanese & reader audit. Returns (ok, summary, errs)."""
    readers, errs = check_readers(orig, built)
    slots, slot_errs = extract_built_slots(orig, built, readers)
    errs.extend(slot_errs)

    with TemporaryDirectory() as td:
        bpath = Path(built_path) if built_path else Path(td) / "built.sfc"
        if not built_path:
            bpath.write_bytes(built)
        spath = Path(slots_out) if slots_out else Path(td) / "jp_slots.txt"
        write_two_col_slots(slots, spath)
        jpl_ok, jpl_out = run_jp_left(bpath, spath)
        if not jpl_ok:
            errs.append(f"jp_left.py failed:\n{jpl_out}")

    counts, reach_errs = check_reached_strings(orig, built, slots)
    errs.extend(reach_errs)
    summary = (
        f"jp_scan: {len(readers)} readers, {len(slots)} built slots "
        f"(translated={counts['translated']}, generated={counts['generated']}, verbatim={counts['verbatim']}), "
        f"5 fixed, 4 inline defaults, {len(DOCUMENTED_UNREFERENCED)} documented unreferenced; "
        f"{len(errs)} errors"
    )
    return not errs, summary, errs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--orig", default=str(ORIG_ROM))
    ap.add_argument("--rom", default=str(BUILT_ROM))
    ap.add_argument("--slots-out", default=str(SLOTS_OUT))
    a = ap.parse_args(argv)
    orig = Path(a.orig).read_bytes()
    built = Path(a.rom).read_bytes()
    ok, summary, errs = scan(orig, built, built_path=a.rom, slots_out=a.slots_out)
    for e in errs[:50]:
        print("FAIL:", e)
    if len(errs) > 50:
        print(f"... {len(errs) - 50} more")
    print(summary)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
