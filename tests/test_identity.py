"""Identity build tests (phase 3): unpack/repack with no edits reproduces the original dump.

The ROM is built into a temporary path inside each test; build/*.sfc is never read.
"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build as buildmod  # noqa: E402
import kss  # noqa: E402
import romimg  # noqa: E402

SRC = os.path.join(ROOT, "rom", "hyakkiyakou.sfc")

WANT_STATS = {
    "entries": 693,
    "wram_entries": 53,
    "packed_entries": 639,
    "raw_entries": 1,
    "packed_blocks": 619,
    "raw_blocks": 1,
    "verified_blocks": 620,
}


def test_identity_build_is_byte_identical(tmp_path):
    out = tmp_path / "identity.sfc"
    image, stats = buildmod.build(str(out))
    orig = open(SRC, "rb").read()
    assert stats == WANT_STATS
    assert image == orig
    assert out.read_bytes() == orig
    assert hashlib.sha1(out.read_bytes()).hexdigest() == hashlib.sha1(orig).hexdigest()


def test_directory_serializes_back_to_original_bytes():
    orig = open(SRC, "rb").read()
    entries, blocks = romimg.unpack(orig)
    assert len(entries) == 693
    assert len(blocks) == 620
    start = romimg.DIR_OFF
    end = start + len(entries) * romimg.ENTRY_SIZE
    assert romimg.serialize_directory(entries) == orig[start:end]


def test_every_packed_block_recompresses_and_original_stream_decodes():
    orig = open(SRC, "rb").read()
    entries, blocks = romimg.unpack(orig)
    packed = [b for b in blocks.values() if not b.raw]
    assert len(packed) == 619
    for b in packed:
        assert len(b.data) % 2 == 0
        stream = kss.compress(b.data)
        data, used = kss.decompress(stream, 0)
        assert data == b.data
        assert used == len(stream)
        data, used = kss.decompress(b.stream, 0)
        assert data == b.data
        assert used == len(b.stream)
    raw = [b for b in blocks.values() if b.raw]
    assert len(raw) == 1
    assert raw[0].data == orig[raw[0].off:raw[0].off + len(raw[0].data)]
