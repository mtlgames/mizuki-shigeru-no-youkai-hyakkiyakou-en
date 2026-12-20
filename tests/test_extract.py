"""Phase 4 extraction tests: script/*.json matches the ROM, roundtrips byte-exact, and covers every
declared text range with no unexplained gaps. Run with `python -X utf8 -m pytest -q tests/test_extract.py`."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import extract  # noqa: E402
from tbl import Table  # noqa: E402

ROM = ROOT / "rom" / "hyakkiyakou.sfc"


def load_json(name):
    return json.loads((ROOT / "script" / name).read_text(encoding="utf-8"))


def test_extract_verify():
    assert extract.verify(verbose=False)


def test_every_entry_roundtrips_against_rom():
    rom = ROM.read_bytes()
    tbl = Table.load(ROOT / "tbl" / "jp.tbl")
    total = 0
    for blk in extract.BLOCKS:
        doc = load_json(blk["file"])
        assert doc["entries"], blk["file"]
        for e in doc["entries"]:
            a = int(e["off"], 16)
            raw = rom[a:a + e["len"]]
            assert tbl.encode(e["jp"]) == raw, f"{e['id']} does not encode back to ROM bytes"
            assert e["len"] == len(tbl.encode(e["jp"]))
            assert "en" in e and "status" in e and isinstance(e["slots"], list)
            total += 1
    assert total == 970


def test_pointer_slots_point_at_their_entry():
    rom = ROM.read_bytes()
    for blk in extract.BLOCKS:
        doc = load_json(blk["file"])
        bank = int(doc["_meta"]["bank"], 16)
        by_off = {int(e["off"], 16): e for e in doc["entries"]}
        for e in doc["entries"]:
            for slot in e["slots"]:
                cell = int(slot["cell"], 16)
                ptr = rom[cell] | (rom[cell + 1] << 8)
                target = extract.bank_file(bank, ptr)
                assert target == int(e["off"], 16), f"{e['id']} slot {slot}"
        for tab in blk.get("tables", []):
            for i in range(tab["count"]):
                cell = tab["off"] + 2 * i
                ptr = rom[cell] | (rom[cell + 1] << 8)
                target = extract.bank_file(bank, ptr)
                assert target in by_off, f"{tab.get('label')}[{i}] -> {target:06X} not in entries"


def test_declared_text_ranges_fully_covered():
    rom = ROM.read_bytes()
    for blk in extract.BLOCKS:
        doc = load_json(blk["file"])
        assert not extract.check_coverage(blk, doc, rom), blk["file"]
        # every block declares at least one range and no range is empty
        for lo, hi in blk["ranges"]:
            assert hi > lo


def test_guessed_kanji_context_evidence():
    """Every kanji that docs/re/text.md had marked guess appears in a translated-meaning context."""
    by_text = {}
    for blk in extract.BLOCKS:
        doc = load_json(blk["file"])
        by_text[blk["file"]] = "\n".join(e["jp"] for e in doc["entries"])
    alljp = "\n".join(by_text.values())
    # glyph -> the decoded context that confirms it (kana reading or compound)
    contexts = {
        "鵺": "鵺{nl}ぬえ",
        "蛟": "蛟{nl}みずち",
        "歯": "お歯黒べったり",
        "麟": "麟麒{nl}きりん",
        "麒": "麟麒{nl}きりん",
        "烏": "八咫烏{nl}やたがらす",
        "蛸": "大蛸{nl}おおだこ",
        "咫": "八咫烏{nl}やたがらす",
        "啼": "児啼爺{nl}こなきじじい",
        "雕": "雕車{nl}おぼろぐるま",
        "鼬": "鎌鼬{nl}かまいたち",
        "腐": "白溶腐{nl}しろうねり",
        "肉": "肉つぶて",
    }
    for ch, ctx in contexts.items():
        assert ch in alljp, f"glyph {ch} never appears in extracted text"
        assert ctx in alljp, f"expected context {ctx!r} for {ch}"
    # 0x1A3 (鐘) is an unused font glyph: its byte pair F1 A3 occurs nowhere in the ROM.
    assert "鐘" not in alljp
    rom = ROM.read_bytes()
    assert bytes([0xF1, 0xA3]) not in rom
