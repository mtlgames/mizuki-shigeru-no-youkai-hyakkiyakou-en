"""Phase 3 (identity build) check: unpack/repack with no edits is byte-identical to the dump.

    python -X utf8 tools/identity_check.py

Builds into a temporary file (never trusting build/*.sfc), compares it byte for byte and by
SHA-1 with rom/hyakkiyakou.sfc, and checks that every packed block recompresses to a stream
that decodes back to its unpacked data. Exit 0 only when every item passes.
"""
import hashlib
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import build as buildmod  # noqa: E402
import kss  # noqa: E402
import romimg  # noqa: E402

SRC = os.path.join(ROOT, "rom", "hyakkiyakou.sfc")
WANT = {  # counts fixed by the directory and the phase-1 recon
    "entries": 693,
    "wram_entries": 53,
    "packed_entries": 639,
    "raw_entries": 1,
    "packed_blocks": 619,
    "raw_blocks": 1,
    "verified_blocks": 620,
}


def sha1(data):
    return hashlib.sha1(data).hexdigest()


def main():
    bad = []
    orig = open(SRC, "rb").read()
    entries, blocks = romimg.unpack(orig)
    if romimg.serialize_directory(entries) != orig[romimg.DIR_OFF:romimg.DIR_OFF + len(entries) * romimg.ENTRY_SIZE]:
        bad.append("directory entries do not serialize back to the original directory bytes")
    packed = [b for b in blocks.values() if not b.raw]
    for b in packed:
        if len(b.data) % 2:
            bad.append(f"block {b.addr:06X}: odd decoded length {len(b.data)}")
            continue
        try:
            stream = kss.compress(b.data)
            data, used = kss.decompress(stream, 0)
        except (kss.BadStream, ValueError) as exc:
            bad.append(f"block {b.addr:06X}: recompress failed: {exc}")
            continue
        if data != b.data or used != len(stream):
            bad.append(f"block {b.addr:06X}: recompressed stream does not round-trip")
        data, used = kss.decompress(b.stream, 0)
        if data != b.data or used != len(b.stream):
            bad.append(f"block {b.addr:06X}: original stream does not decode to the unpacked data")
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "identity.sfc")
        image, stats = buildmod.build_identity(out)
        written = open(out, "rb").read()
    for k, v in WANT.items():
        if stats.get(k) != v:
            bad.append(f"stats[{k}] = {stats.get(k)!r}, want {v}")
    if written != image:
        bad.append(f"built file ({len(written)} bytes) differs from returned image ({len(image)} bytes)")
    if image != orig:
        n = min(len(image), len(orig))
        at = next((i for i in range(n) if image[i] != orig[i]), n)
        bad.append(f"rebuilt ROM differs from the dump at {at:#x} ({len(image)} vs {len(orig)} bytes)")
    if sha1(image) != sha1(orig):
        bad.append(f"SHA-1 {sha1(image)} != {sha1(orig)}")
    for b in bad:
        print("FAIL", b)
    print("identity check:", "OK" if not bad else f"{len(bad)} failures",
          f"({stats['packed_blocks']} packed + {stats['raw_blocks']} raw blocks, "
          f"sha1 {sha1(image)})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
