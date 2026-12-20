#!/usr/bin/env python3
"""Phase 4 text extraction: decode every text block in the ROM to script/*.json.

    python -X utf8 tools/extract.py [--verify] [--rom PATH]

The manifest below is the single source of truth for the extracted text blocks, their pointer tables,
unpointed text fragments, and the non-text gaps allowed inside each declared text range.  `--verify`
does not write: it rebuilds the expected JSON in memory, checks the files in script/ match it (while
allowing translations in existing `en` fields), checks encode(decode(bytes)) == bytes for every
extracted string against the original ROM, and checks that every byte of every declared text range
is covered by an extracted string or a named non-text span.  Without `--verify` it writes script/*.json,
preserving any English already present there.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from tbl import Table  # noqa: E402

ROM_PATH = ROOT / "rom" / "hyakkiyakou.sfc"
TBL_PATH = ROOT / "tbl" / "jp.tbl"
SCRIPT_DIR = ROOT / "script"

# field names that belong to the translation/QA layers: preserved when re-extracting
KEEP_FIELDS = ("en", "speaker", "box", "max", "dup", "terms")


def bank_file(bank, ptr):
    """LoROM: bank $80-$FF, 16-bit pointer $8000-$FFFF -> file offset."""
    return ((bank & 0x7F) * 0x8000) | (ptr & 0x7FFF)


def hx(n):
    return f"{n:06X}"


def table_label(off):
    bank = 0x80 + off // 0x8000
    low = 0x8000 | (off & 0x7FFF)
    return f"{bank:02X}:{low:04X}"


# Each block: file name, bank, kind, declared text range [start, end), pointer tables, unpointed/fixed
# entries, and exact non-text spans inside the range.  Offsets are file offsets in the unheadered ROM.
BLOCKS = [
    {
        "file": "81_prefectures.json",
        "bank": 0x81,
        "title": "Prefecture / area names (bank $81)",
        "ranges": [(0x00F9CB, 0x00FB11)],
        "index_tables": [
            {
                "off": 0x00F9AF,
                "count": 7,
                "table_slots": [0, 1, 2, 3, 4, 5, 6],  # each slot points at a subtable below, in order
                "string_slots": [],
            }
        ],
        # The subtables are listed in index-slot order; slots 0-6 of 81:F9AF point at these cells.
        # Slot 6 is the 1-entry "hell" table at 0xFB0A -> 0xFB0C (地獄).
        "tables": [
            {"off": 0x00F9BD, "count": 7},   # Hokkaido / Tohoku
            {"off": 0x00F9F0, "count": 7},   # Kanto
            {"off": 0x00FA23, "count": 8},   # Chubu
            {"off": 0x00FA60, "count": 7},   # Kinki
            {"off": 0x00FA93, "count": 8},   # Chugoku / Shikoku
            {"off": 0x00FAD0, "count": 8},   # Kyushu / Okinawa
            {"off": 0x00FB0A, "count": 1},   # hell: 1 entry -> 0xFB0C 地獄
        ],
        "nontext": [
            (0x00F9F0, 0x00F9FE, "pointer table 81:F9F0 cells"),
            (0x00FA23, 0x00FA33, "pointer table 81:FA23 cells"),
            (0x00FA60, 0x00FA6E, "pointer table 81:FA60 cells"),
            (0x00FA93, 0x00FAA3, "pointer table 81:FA93 cells"),
            (0x00FAD0, 0x00FAE0, "pointer table 81:FAD0 cells"),
            (0x00FB0A, 0x00FB0C, "1-entry pointer table 81:FB0A (hell) -> 0xFB0C"),
        ],
        "notes": "Two-level table: index 81:F9AF (7 region slots) -> per-region pointer tables -> strings. "
                 "Byte 0xFB0A is a pointer word (0xFB0C), not text; the string starting at 0xFB0C is 地獄.",
    },
    {
        "file": "82_messages.json",
        "bank": 0x82,
        "title": "Main message table (bank $82: $82:A7AC, 0x207 slots)",
        "ranges": [(0x012BBA, 0x014B75)],
        "tables": [
            {"off": 0x0127AC, "count": 0x207},
        ],
        "extras": [
            {"off": 0x014878, "status": "unreferenced",
             "notes": "prompt お守りをとりかえますか？; no pointer slot in the ROM (sits between messages 1EE and 1EF)"},
            {"off": 0x0148D7, "status": "unreferenced",
             "notes": "menu option ちがい; no pointer slot in the ROM (sits between messages 1F2 and 1F3)"},
            {"off": 0x014951, "len": 3, "status": "fragment",
             "notes": "3-byte text fragment です。 with no terminator and no pointer slot (sits between messages 1F6 and 1F7)"},
        ],
        "nontext": [
            (0x013443, 0x013444, "extra 0xFF terminator/padding after message 0CD"),
        ],
    },
    {
        "file": "82_events.json",
        "bank": 0x82,
        "title": "Level-up / charm-stat messages and event lines (bank $82)",
        "ranges": [(0x017349, 0x017C3F)],
        "tables": [
            # 28 contiguous slots: 0..22 level-up/event lines, 0x17 empty string, 0x18..1B at $82:F341
            {"off": 0x017311, "count": 28, "label": "82:F311"},
            {"off": 0x01753E, "count": 47, "label": "82:F53E"},
        ],
        "nontext": [
            (0x01753E, 0x01759C, "pointer table 82:F53E cells"),
        ],
        "notes": "82:F341 is not a separate table: it is 82:F311 + 0x30 (entries 0x18..0x1B).",
    },
    {
        "file": "84_yokai.json",
        "bank": 0x84,
        "title": "Yokai names and kana readings (bank $84: $84:8EBC, 72 entries)",
        "ranges": [(0x020F4C, 0x021281)],
        "tables": [
            {"off": 0x020EBC, "count": 72},
        ],
        "nontext": [],
        "notes": "Read by the yokai detail routine at $81:A7C3 (LDA $84:8EBC,x at $81:A83E; each entry is kanji name + {nl} + kana reading). "
                 "Not reached by the phase-2 scene list because that screen needs a party yokai; reader is static-verified.",
    },
    {
        "file": "84_items.json",
        "bank": 0x84,
        "title": "Item / ofuda names (bank $84: $84:D09D, 45 slots + 3 unpointed names)",
        "ranges": [(0x0250F7, 0x02526C)],
        "tables": [
            {"off": 0x02509D, "count": 45},
        ],
        "extras": [
            {"off": 0x025254, "status": "unreferenced",
             "notes": "item name ようきばくだん after the 45-slot table; no pointer slot found"},
            {"off": 0x02525D, "status": "unreferenced",
             "notes": "item name かなしばり after the 45-slot table; no pointer slot found"},
            {"off": 0x025264, "status": "unreferenced",
             "notes": "item name しかけはなび after the 45-slot table; no pointer slot found"},
        ],
        "nontext": [],
    },
    {
        "file": "84_charms.json",
        "bank": 0x84,
        "title": "Charm (おまもり) / kami names (bank $84: $84:D26C, 47 entries)",
        "ranges": [(0x0252CA, 0x02541E)],
        "tables": [
            # $84:D294 is $84:D26C + 0x28 (entry 0x14): one continuous 47-entry table.
            {"off": 0x02526C, "count": 47},
        ],
        "nontext": [],
    },
    {
        "file": "84_skills.json",
        "bank": 0x84,
        "title": "Battle skill names (bank $84: $84:D73A, 80 entries)",
        "ranges": [(0x0257DA, 0x0259C1)],
        "tables": [
            {"off": 0x02573A, "count": 80},
        ],
        "nontext": [],
    },
    {
        "file": "A5_effects.json",
        "bank": 0xA5,
        "title": "Item/skill effect lines (bank $A5: $A5:E35C, 72 entries)",
        "ranges": [(0x012E3EC, 0x012EAED)],
        "tables": [
            {"off": 0x012E35C, "count": 72},
        ],
        "nontext": [],
        "notes": "Only reader: LDA $A5E35C,x at $82:9D16 inside $82:9C93, but that branch runs only when A < 0x48. "
                 "All four JSL $829C93 call sites pass A >= 0x48 (0xDB, 0xE8, 0xEF, or 0x1B4+item_id), which takes "
                 "the JMP $82:A104 image branch; runtime probe never hit $82:9D16. Dead/leftover in this ROM revision; "
                 "extracted and checked for completeness.",
    },
    {
        "file": "80_names.json",
        "bank": 0x80,
        "title": "Default high-score table names (bank $80: 0x50-byte table at 0x02EA, 5 x 16-byte records, copied to SRAM $70:1F88 by $80:833A)",
        "ranges": [(0x0002EA, 0x00033A)],
        "tables": [],
        "extras": [
            {"off": 0x02EE, "len": 4, "status": "fixed", "notes": "high-score record 0 name (record at 0x02EA+4, 4 glyph cells, NUL-padded)"},
            {"off": 0x02FE, "len": 4, "status": "fixed", "notes": "high-score record 1 name (record at 0x02FA+4, 4 glyph cells, NUL-padded)"},
            {"off": 0x030E, "len": 4, "status": "fixed", "notes": "high-score record 2 name (record at 0x030A+4, 4 glyph cells, NUL-padded)"},
            {"off": 0x031E, "len": 4, "status": "fixed", "notes": "high-score record 3 name (record at 0x031A+4, 4 glyph cells, NUL-padded)"},
            {"off": 0x032E, "len": 4, "status": "fixed", "notes": "high-score record 4 name (record at 0x032A+4, 4 glyph cells, NUL-padded)"},
        ],
        "nontext": [
            (0x02EA, 0x02EE, "high-score record 0 header: u16 index + u16 icon/character word (0x00BD)"),
            (0x02F2, 0x02FE, "record 0 tail padding + record 1 header (0x00C1)"),
            (0x0302, 0x030E, "record 1 tail padding + record 2 header (0x00C5)"),
            (0x0312, 0x031E, "record 2 tail padding + record 3 header (0x00C9)"),
            (0x0322, 0x032E, "record 3 tail padding + record 4 header (0x00BE)"),
            (0x0332, 0x033A, "record 4 tail padding"),
        ],
        "notes": "Not character default names: $80:833A copies this 0x50-byte block from $80:82EA to SRAM $70:1F88 "
                 "when initialising a blank save; the high-score screen shows these names (corrupt-and-boot: highscore). "
                 "Each 16-byte record: +0 u16 index, +2 u16 icon/id word, +4 4 glyph cells NUL-padded, +8..0x0F zero.",
    },
]


def load_existing():
    """id -> existing entry dict, per script file, for preserving translation fields."""
    out = {}
    if not SCRIPT_DIR.is_dir():
        return out
    for path in SCRIPT_DIR.glob("*.json"):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        entries = doc.get("entries") if isinstance(doc, dict) else None
        if not isinstance(entries, list):
            continue
        out[path.name] = {e.get("id"): e for e in entries if isinstance(e, dict) and e.get("id")}
    return out


def build_block(blk, rom, tbl, existing_entries=None):
    bank = blk["bank"]
    entries = {}   # off -> entry dict (merge slots on same address)
    order = []     # insertion order: off keys
    tables_meta = []
    existing_entries = existing_entries or {}

    def make_entry(off, length, jp, status="extracted", notes=""):
        if off in entries:
            return entries[off]
        eid = f"{bank:02X}:{off:06X}"
        old = existing_entries.get(eid, {})
        e = {
            "id": eid,
            "bank": f"{bank:02X}",
            "off": hx(off),
            "len": length,
            "jp": jp,
            "en": old.get("en", ""),
            "slots": [],
            "status": old.get("status", status),
            "notes": notes,
        }
        for k in KEEP_FIELDS:
            if k in old and k not in e:
                e[k] = old[k]
        entries[off] = e
        order.append(off)
        return e

    # String pointer tables: decode each pointer target through tbl.py and check byte-exact roundtrip.
    for tab in blk.get("tables", []):
        toff, count = tab["off"], tab["count"]
        label = tab.get("label") or table_label(toff)
        tmeta = {"name": label, "off": hx(toff), "count": count, "strings": []}
        for i in range(count):
            cell = toff + 2 * i
            ptr = rom[cell] | (rom[cell + 1] << 8)
            target = bank_file(bank, ptr)
            jp, n = tbl.decode(rom, target)
            if tbl.encode(jp) != rom[target:target + n]:
                raise AssertionError(f"roundtrip failed {label}[{i}] @ {target:06X}: {jp!r}")
            if not (0x8000 <= ptr <= 0xFFFF):
                raise AssertionError(f"{label}[{i}] pointer {ptr:04X} out of LoROM range")
            e = make_entry(target, n, jp)
            e["slots"].append({"table": label, "index": i, "cell": hx(cell)})
            tmeta["strings"].append(hx(target))
        tables_meta.append(tmeta)

    # Index tables (e.g. bank $81 region -> subtable pointers): validate table targets and attach
    # string slots for any entry that points directly at text.
    for it in blk.get("index_tables", []):
        toff, count = it["off"], it["count"]
        label = table_label(toff)
        tmeta = {"name": label, "off": hx(toff), "count": count, "targets": []}
        table_targets = [blk["tables"][i]["off"] for i in range(len(blk.get("tables", [])))]
        # table_slots in the manifest lists slot indices pointing to the subtables in manifest order
        expected_tables = {}
        for k, slot_i in enumerate(it.get("table_slots", [])):
            expected_tables[slot_i] = table_targets[k]
        for i in range(count):
            cell = toff + 2 * i
            ptr = rom[cell] | (rom[cell + 1] << 8)
            target = bank_file(bank, ptr)
            if i in expected_tables:
                if target != expected_tables[i]:
                    raise AssertionError(f"{label}[{i}] -> {target:06X}, expected subtable {expected_tables[i]:06X}")
                tmeta["targets"].append({"index": i, "kind": "table", "off": hx(target)})
            elif i in it.get("string_slots", []):
                jp, n = tbl.decode(rom, target)
                if tbl.encode(jp) != rom[target:target + n]:
                    raise AssertionError(f"roundtrip failed {label}[{i}] @ {target:06X}: {jp!r}")
                e = make_entry(target, n, jp)
                e["slots"].append({"table": label, "index": i, "cell": hx(cell)})
                tmeta["targets"].append({"index": i, "kind": "string", "off": hx(target)})
            else:
                raise AssertionError(f"{label}[{i}] is neither a declared subtable nor a string slot")
        tables_meta.append(tmeta)

    # Unpointed / fixed-width text entries.
    for ex in blk.get("extras", []):
        off = ex["off"]
        if "len" in ex:
            jp, n = tbl.decode(rom, off, length=ex["len"])
            if n != ex["len"]:
                raise AssertionError(f"fixed entry @ {off:06X}: decoded {n} bytes, wanted {ex['len']}")
        else:
            jp, n = tbl.decode(rom, off)
        if tbl.encode(jp) != rom[off:off + n]:
            raise AssertionError(f"roundtrip failed extra @ {off:06X}: {jp!r}")
        e = make_entry(off, n, jp, status=ex.get("status", "extracted"), notes=ex.get("notes", ""))
        if e["notes"] and ex.get("notes") and ex["notes"] not in e["notes"]:
            e["notes"] = ex["notes"] + "; " + e["notes"]

    # Annotate shared/overlapping text spans (useful for the insert phase).
    spans = [(entries[o]["off"], o, o + entries[o]["len"], entries[o]["id"]) for o in order]
    for o in order:
        e = entries[o]
        a, b = o, o + e["len"]
        hits = []
        for _, o2, b2, id2 in spans:
            if id2 == e["id"]:
                continue
            if o2 < b and a < b2:
                hits.append(id2)
        if hits:
            txt = "overlaps " + ", ".join(hits)
            e["notes"] = (e["notes"] + "; " + txt) if e["notes"] else txt

    entries_list = [entries[o] for o in order]
    for e in entries_list:
        if e["notes"].startswith("; "):
            e["notes"] = e["notes"][2:]
    tables_meta.sort(key=lambda t: int(t["off"], 16))
    doc = {
        "_meta": {
            "file": blk["file"],
            "bank": f"{bank:02X}",
            "title": blk["title"],
            "tables": tables_meta,
            "ranges": [[hx(a), hx(b)] for a, b in blk["ranges"]],
            "nontext": [[hx(a), hx(b), why] for a, b, why in blk.get("nontext", [])],
        },
        "entries": entries_list,
    }
    if blk.get("notes"):
        doc["_meta"]["notes"] = blk["notes"]
    return doc


def build_all(rom=None, tbl=None):
    rom = rom if rom is not None else ROM_PATH.read_bytes()
    tbl = tbl if tbl is not None else Table.load(TBL_PATH)
    existing = load_existing()
    return [build_block(blk, rom, tbl, existing.get(blk["file"])) for blk in BLOCKS]


def check_coverage(blk, doc, rom):
    """Every byte in every declared range is covered by an extracted entry or a named non-text span;
    entries/non-text spans stay inside the range; non-text spans never overlap extracted text."""
    problems = []
    entries = doc["entries"]
    covered = {}
    for e in entries:
        a = int(e["off"], 16)
        b = a + e["len"]
        for k in range(a, b):
            covered.setdefault(k, []).append(("text", e["id"]))
    for a, b, why in blk.get("nontext", []):
        for k in range(a, b):
            if k in covered:
                problems.append(f"{blk['file']}: non-text span {a:06X}-{b:06X} ({why}) overlaps entry {covered[k][0][1]}")
            covered.setdefault(k, []).append(("nontext", why))
    for lo, hi in blk["ranges"]:
        for k in range(lo, hi):
            if k not in covered:
                problems.append(f"{blk['file']}: uncovered byte {k:06X} in range {lo:06X}-{hi:06X}")
        for e in entries:
            a = int(e["off"], 16)
            b = a + e["len"]
            if a < hi and lo < b and not (lo <= a and b <= hi):
                problems.append(f"{blk['file']}: entry {e['id']} span {a:06X}-{b:06X} crosses range {lo:06X}-{hi:06X}")
    for a, b, why in blk.get("nontext", []):
        if not any(lo <= a and b <= hi for lo, hi in blk["ranges"]):
            problems.append(f"{blk['file']}: non-text span {a:06X}-{b:06X} is outside every declared range")
    return problems


def verify(rom=None, tbl=None, verbose=True):
    rom = rom if rom is not None else ROM_PATH.read_bytes()
    tbl = tbl if tbl is not None else Table.load(TBL_PATH)
    existing = load_existing()
    all_problems = []
    n_entries = 0
    for blk in BLOCKS:
        path = SCRIPT_DIR / blk["file"]
        doc = build_block(blk, rom, tbl, (existing.get(blk["file"]) or {}))
        n_entries += len(doc["entries"])
        if not path.is_file():
            all_problems.append(f"missing {path.relative_to(ROOT)}")
            continue
        try:
            on_disk = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            all_problems.append(f"{path.name}: unreadable JSON: {exc}")
            continue
        if on_disk.get("_meta") != doc["_meta"]:
            all_problems.append(f"{path.name}: _meta differs from the extractor manifest")
        disk_entries = on_disk.get("entries", [])
        if len(disk_entries) != len(doc["entries"]):
            all_problems.append(f"{path.name}: {len(disk_entries)} entries on disk, expected {len(doc['entries'])}")
        else:
            for de, fe in zip(disk_entries, doc["entries"]):
                for k in ("id", "bank", "off", "len", "jp", "slots", "status"):
                    if de.get(k) != fe.get(k):
                        all_problems.append(f"{path.name}: entry {fe['id']} field {k} differs on disk")
                        break
                # notes may be edited by later phases; en is free
        all_problems += check_coverage(blk, doc, rom)
        # roundtrip every entry against the ROM bytes one more time (independent of build_block)
        for e in doc["entries"]:
            a = int(e["off"], 16)
            raw = rom[a:a + e["len"]]
            if tbl.encode(e["jp"]) != raw:
                all_problems.append(f"{blk['file']}: {e['id']} encode(decode()) != ROM bytes")
        # verify pointer table cells point where the manifest/entries say
        for tab in blk.get("tables", []):
            for i in range(tab["count"]):
                cell = tab["off"] + 2 * i
                ptr = rom[cell] | (rom[cell + 1] << 8)
                target = bank_file(blk["bank"], ptr)
                if not any(int(e["off"], 16) == target for e in doc["entries"]):
                    all_problems.append(f"{blk['file']}: table cell {cell:06X}[{i}] -> {target:06X} has no extracted entry")
    if verbose:
        for p in all_problems[:50]:
            print("FAIL", p)
        if len(all_problems) > 50:
            print(f"... {len(all_problems) - 50} more")
        print("extract verify:", "OK" if not all_problems else f"{len(all_problems)} failures",
              f"({len(BLOCKS)} blocks, {n_entries} entries)")
    return not all_problems


def write_all(verbose=True):
    rom = ROM_PATH.read_bytes()
    tbl = Table.load(TBL_PATH)
    docs = build_all(rom, tbl)
    SCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    for blk, doc in zip(BLOCKS, docs):
        path = SCRIPT_DIR / blk["file"]
        text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        if verbose:
            print(f"wrote {path.relative_to(ROOT)}: {len(doc['entries'])} entries")
    return verify(rom, tbl, verbose)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verify", action="store_true", help="check script/*.json, roundtrip and coverage; write nothing")
    a = ap.parse_args()
    ok = verify(verbose=True) if a.verify else write_all(verbose=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
