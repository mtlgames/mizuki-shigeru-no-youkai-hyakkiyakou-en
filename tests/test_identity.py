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
    image, stats = buildmod.build_identity(str(out))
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


def test_skip_op_runs_to_the_next_asset():
    """T=7 skips n destination words and decoding goes on (both decoders: $80:D397, $80:D584); hour banner
    0x221 writes four 4-tile rows 0x100 bytes apart and its stream ends where asset 0x222 starts."""
    orig = open(SRC, "rb").read()
    entries, blocks = romimg.unpack(orig)
    b = blocks[entries[0x221].addr]
    assert len(b.data) > 0x300 and b.mask[:0x40] == b"\1" * 0x40 and not any(b.mask[0x40:0x100])
    assert b.off + len(b.stream) <= blocks[entries[0x222].addr].off
    assert kss.compress(bytes(4), b"\1\1\0\0") == bytes((0x61, 0x71, 0x00))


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
        # with the skip mask the recompressed stream leaves the same destination bytes untouched
        stream = kss.compress(b.data, b.mask)
        assert kss.decompress_mask(stream, 0) == (b.data, b.mask, len(stream))
    raw = [b for b in blocks.values() if b.raw]
    assert len(raw) == 1
    assert raw[0].data == orig[raw[0].off:raw[0].off + len(raw[0].data)]
