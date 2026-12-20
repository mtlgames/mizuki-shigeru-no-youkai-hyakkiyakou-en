"""Regression tests for the engine spike. Build from the checked dump, never from build/."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))
import build  # noqa: E402
import latin  # noqa: E402
import marker  # noqa: E402


@pytest.fixture(scope="module")
def image(tmp_path_factory):
    out = tmp_path_factory.mktemp("marker")/"test.sfc"
    return build.build_marker(out)[0]


def test_font(image):
    letters = "".join(map(chr, range(32, 127)))
    assert len(set(latin.encode(letters))) == 95
    assert len(image) == 0x200000
    assert image[0x1E0000:0x1E0100] == latin.WIDTH
    for code in latin.encode(letters[1:]):
        glyph = latin.BITMAP[code]
        assert any(glyph) and len(glyph) <= 14
        for y, row in enumerate(glyph, 2):
            assert row & ((1 << (9-latin.WIDTH[code]))-1) == 0
            for shift in range(8):
                addr = 0x1A0000+shift*0x8000+code*64+32*(y//8)+2*(y%8)
                assert (image[addr] << 8 | image[addr+16]) == row << (8-shift)


def test_pointers_and_copy_bounds(image):
    source = Path(build.SRC).read_bytes()
    for row in marker.script():
        for slot in row["slots"]:
            table, i = slot["table"], slot["index"]
            main = table == "82:A7AC"
            cell = int(slot["cell"], 16)
            if table.startswith("81:") or table in ("84:8EBC", "84:8E80"):
                cell = 0x188000+(cell & 32767)
            ptr, = struct.unpack_from("<H", image, cell)
            assert 0x8000 <= ptr < (0x10000 if main else 0xF9AF)
            pos = (0x178000 if main else 0x180000)+ptr
            raw = image[pos:image.index(255, pos)+1]
            if main and i in marker.BUFFER:
                off = int(row["off"], 16)
                assert raw == source[off:off+row["len"]]
            elif row["jp"] != "{end}":
                assert len(raw) > 1
            group = marker.group_for(table, i)
            if group in ("place", "detail", "element", "ally"):
                assert len(raw) <= {"place": 10, "detail": 50, "element": 18, "ally": 16}[group]
            if group == "element":
                assert raw[3] == 0xC0


def test_keyboard(image):
    for i, page in enumerate(marker.KEYS):
        start = 0x23A8C+i*55
        keys = bytes(c for c in image[start:start+55] if c != 255)
        assert keys.startswith(latin.encode(page))
        assert set(latin.encode("0123456789")) <= set(keys)
