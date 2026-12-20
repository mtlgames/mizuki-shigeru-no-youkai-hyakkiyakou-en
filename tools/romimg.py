"""ROM image model: unpack and repack the asset directory at $8C:8000 (docs/re/compression.md).

    python -X utf8 tools/romimg.py [--rom rom/hyakkiyakou.sfc]

The identity build (phase 3) unpacks every ROM asset, repacks with no edits and gets the
original dump back byte for byte (tools/identity_check.py).  The original KSS encoder is not
reproduced by kss.compress(): an unchanged packed block is re-emitted from its original stream
bytes after verifying the stream still decodes to the unpacked data, and only an edited block
is recompressed and repointed (later phases).
"""
import argparse
import os
import struct
import sys
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import kss  # noqa: E402
from assets import COUNT, DIR_OFF, lorom  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY_SIZE = 8


class RomError(ValueError):
    pass


@dataclass(frozen=True)
class Entry:
    """One 8-byte asset directory entry: ptr, w2 (VRAM dest), w4 (raw length, 0 = packed), bank."""
    index: int
    ptr: int
    w2: int
    w4: int
    bank: int

    @property
    def addr(self):
        return (self.bank & 0xFF) << 16 | self.ptr

    @property
    def in_rom(self):
        return self.addr >= 0x800000

    @property
    def packed(self):
        return self.in_rom and self.w4 == 0

    @property
    def entry_off(self):
        return DIR_OFF + self.index * ENTRY_SIZE


@dataclass(frozen=True)
class Block:
    """One unique ROM block referenced by the directory, with its unpacked bytes."""
    addr: int
    off: int
    raw: bool
    stream: bytes | None
    data: bytes
    mask: bytes | None = None  # packed: 1 per byte the stream writes, 0 where a T=7 op skips (kss.decompress_mask)


def directory(rom):
    if len(rom) < DIR_OFF + COUNT * ENTRY_SIZE:
        raise RomError("ROM too short for the 0x2B5-entry asset directory")
    entries = []
    for i in range(COUNT):
        ptr, w2, w4, bank = struct.unpack_from("<HHHH", rom, DIR_OFF + i * ENTRY_SIZE)
        entries.append(Entry(i, ptr, w2, w4, bank))
    return entries


def serialize_directory(entries):
    return b"".join(struct.pack("<HHHH", e.ptr, e.w2, e.w4, e.bank) for e in entries)


def unpack(rom):
    """Return (entries, blocks); blocks is {addr: Block} for every unique ROM block."""
    entries = directory(rom)
    blocks = {}
    spans = []
    for e in entries:
        if not e.in_rom:
            continue
        raw = bool(e.w4)
        if e.addr in blocks:
            if blocks[e.addr].raw != raw:
                raise RomError(f"asset {e.index:03X}: address {e.addr:06X} used as raw and packed")
            continue
        off = lorom(e.addr)
        bank_end = (off & ~0x7FFF) + 0x8000
        if raw:
            if e.w4 > bank_end - off or off + e.w4 > len(rom):
                raise RomError(f"asset {e.index:03X}: raw block {e.addr:06X} runs past its bank")
            data = bytes(rom[off:off + e.w4])
            block = Block(e.addr, off, True, None, data)
            end = off + e.w4
        else:
            try:
                data, mask, used = kss.decompress_mask(rom, off)
            except (kss.BadStream, IndexError) as exc:
                raise RomError(f"asset {e.index:03X}: {e.addr:06X} at {off:06X}: {exc}") from exc
            if used > bank_end - off:
                raise RomError(f"asset {e.index:03X}: stream at {off:06X} crosses its bank boundary")
            if not data:
                raise RomError(f"asset {e.index:03X}: packed block at {off:06X} decodes to 0 bytes")
            stream = bytes(rom[off:off + used])
            block = Block(e.addr, off, False, stream, data, mask)
            end = off + used
        blocks[e.addr] = block
        spans.append((off, end, e.index))
    spans.sort()
    for (o1, e1, i1), (o2, e2, i2) in zip(spans, spans[1:]):
        if e1 > o2:
            raise RomError(f"assets {i1:03X} and {i2:03X} overlap ({o1:06X}-{e1:06X}, {o2:06X})")
    return entries, blocks


def repack(rom, entries, blocks):
    """Repack the unpacked model onto the base ROM; return (image bytes, stats).

    Every packed block's decoded bytes are re-verified from the output image, raw blocks are
    checked in place, and the whole directory is serialized from the parsed entries.
    """
    out = bytearray(rom)
    passed = 0
    for block in sorted(blocks.values(), key=lambda b: b.off):
        if block.raw:
            if out[block.off:block.off + len(block.data)] != block.data:
                raise RomError(f"raw block {block.addr:06X} changed before repack")
            passed += 1
            continue
        if block.stream is None:
            raise RomError(f"packed block {block.addr:06X} has no stream")
        out[block.off:block.off + len(block.stream)] = block.stream
        try:
            data, used = kss.decompress(out, block.off)
        except (kss.BadStream, IndexError) as exc:
            raise RomError(f"packed block {block.addr:06X} at {block.off:06X}: {exc}") from exc
        if used != len(block.stream) or data != block.data:
            raise RomError(f"packed block {block.addr:06X} at {block.off:06X} does not decode back")
        passed += 1
    directory_bytes = serialize_directory(entries)
    out[DIR_OFF:DIR_OFF + len(directory_bytes)] = directory_bytes
    stats = {
        "entries": len(entries),
        "wram_entries": sum(1 for e in entries if not e.in_rom),
        "packed_entries": sum(1 for e in entries if e.packed),
        "raw_entries": sum(1 for e in entries if e.in_rom and e.w4),
        "packed_blocks": sum(1 for b in blocks.values() if not b.raw),
        "raw_blocks": sum(1 for b in blocks.values() if b.raw),
        "verified_blocks": passed,
    }
    return bytes(out), stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", default=os.path.join(ROOT, "rom", "hyakkiyakou.sfc"))
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    entries, blocks = unpack(rom)
    _, stats = repack(rom, entries, blocks)
    print(" ".join(f"{k}={v}" for k, v in stats.items()))


if __name__ == "__main__":
    main()
