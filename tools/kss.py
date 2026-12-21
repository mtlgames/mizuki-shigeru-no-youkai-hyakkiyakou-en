"""KSS asset compression (decoders $80:D359 -> VRAM and $80:D538 -> WRAM; format in docs/re/compression.md).

Stream of ops. Header: 1 byte 0TTTCCCC, or 2 bytes 1TTTCCCC CCCCCCCC (12-bit count). n = count words.
  T=0 literal: n words follow          T=1 n words, low byte = one fixed byte, high bytes literal (1+n bytes)
  T=2 one word repeated n times        T=3 n words, high byte fixed, low bytes literal (1+n bytes)
  T=4 one byte repeated 2n times       T=6 n zero words (no data)
  T=5 unused (table points at a BRK)   T=7 skip n words: the destination address advances, nothing is written
  A 1-byte header with count 0 ends the block (both decoders test the next header byte & $8F after every op).
The first byte of a block is also read as a "compressed" flag (nonzero), so a block never starts with 00.

    python -X utf8 tools/kss.py dump OFF OUT.bin        decompress the block at file offset OFF
    python -X utf8 tools/kss.py scan [--out work/blocks] decompress every compressed asset in the $8C:8000 directory
"""
import argparse
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))


class BadStream(Exception):
    pass


def decompress(rom, off, limit=0x20000):
    """Return (data, consumed bytes); skipped words (T=7) read as zeros. Raises BadStream on mode 5 or overrun."""
    data, _mask, used = decompress_mask(rom, off, limit)
    return data, used


def decompress_mask(rom, off, limit=0x20000):
    """Return (data, mask, consumed bytes). mask[i] is 1 where the stream writes byte i, 0 where a T=7 op skips
    it (the destination keeps whatever was there; data holds 0)."""
    out = bytearray()
    mask = bytearray()
    p = off
    while True:
        b0 = rom[p]
        if b0 & 0x80:
            t = (b0 >> 4) & 7
            n = ((b0 & 0x0F) << 8) | rom[p + 1]
            p += 2
        else:
            t = b0 >> 4
            n = b0 & 0x0F
            if n == 0:
                return bytes(out), bytes(mask), p + 1 - off
            p += 1
        start = len(out)
        if t == 7:
            out += bytes(2 * n)
        elif t == 0:
            out += rom[p:p + 2 * n]
            p += 2 * n
        elif t == 1:
            f = rom[p]
            for i in range(n):
                out += bytes((f, rom[p + 1 + i]))
            p += 1 + n
        elif t == 2:
            out += rom[p:p + 2] * n
            p += 2
        elif t == 3:
            f = rom[p]
            for i in range(n):
                out += bytes((rom[p + 1 + i], f))
            p += 1 + n
        elif t == 4:
            out += bytes((rom[p],)) * (2 * n)
            p += 1
        elif t == 6:
            out += bytes(2 * n)
        else:
            raise BadStream(f"mode {t} at {p:06X}")
        mask += (b"\0" if t == 7 else b"\1") * (len(out) - start)
        if len(out) > limit or p >= len(rom):
            raise BadStream("overrun")


MAX_OP = 0x800  # VRAM streaming decoder ($80:DA98) flushes $7F:4224 at >=0x1001 bytes; larger ops overflow WRAM ($5E34/$5E36).


def compress(data, mask=None, max_lit=MAX_OP):
    """Greedy encoder: zero runs, word runs, byte runs, else literal. Output decodes back to data.

    mask (from decompress_mask): words whose mask is 0 are emitted as T=7 skips, so the destination there is left
    alone as in the original stream; they must be zero in data (decompress reads skips as zeros).
    """
    assert len(data) % 2 == 0, "word stream"
    w = [data[i:i + 2] for i in range(0, len(data), 2)]
    skip = [False] * len(w)
    if mask is not None:
        assert len(mask) == len(data), "mask length"
        for k in range(len(w)):
            m = mask[2 * k:2 * k + 2]
            assert m[0] == m[1], f"word {k} half skipped"
            skip[k] = not m[0]
            if skip[k] and w[k] != b"\0\0":
                raise ValueError(f"byte {2 * k:#x} is skipped by the original stream but holds data")
    out = bytearray()

    def head(t, n):
        if n < 16 and not (t == 0 and n == 0):
            out.append(t << 4 | n)
        else:
            out.extend((0x80 | t << 4 | n >> 8, n & 0xFF))

    i = 0
    lit = []

    def flush():
        while lit:
            chunk = lit[:max_lit]
            del lit[:max_lit]
            head(0, len(chunk))
            out.extend(b"".join(chunk))

    while i < len(w):
        if skip[i]:
            flush()
            j = i
            while j < len(w) and skip[j] and j - i < MAX_OP:
                j += 1
            head(7, j - i)
            i = j
            continue
        j = i
        while j < len(w) and w[j] == w[i] and not skip[j] and j - i < MAX_OP:
            j += 1
        if max_lit < MAX_OP and not out and not lit and j - i >= 2:
            j = i + (j - i + 1) // 2  # relocated stream: split the first run so its head differs from the original's
        run = j - i
        if run >= 2 or (w[i] == b"\0\0"):
            flush()
            if w[i] == b"\0\0":
                head(6, run)
            elif w[i][0] == w[i][1]:
                head(4, run)
                out.append(w[i][0])
            else:
                head(2, run)
                out += w[i]
            i = j
        else:
            lit.append(w[i])
            i += 1
    flush()
    out.append(0x00)
    if out[0] == 0:
        raise ValueError("block would start with 00")
    return bytes(out)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dump")
    d.add_argument("off")
    d.add_argument("out")
    s = sub.add_parser("scan")
    s.add_argument("--out", default="work/blocks")
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    a = ap.parse_args()
    rom = open(a.rom, "rb").read()
    if a.cmd == "dump":
        data, used = decompress(rom, int(a.off, 16))
        open(a.out, "wb").write(data)
        print(f"{len(data):#x} bytes from {used:#x}")
        return
    from assets import entries, lorom
    os.makedirs(a.out, exist_ok=True)
    seen = set()
    ok = bad = 0
    for i, addr, w2, w4, bank in entries(rom):
        if w4 != 0 or addr < 0x800000 or addr in seen:
            continue
        seen.add(addr)
        off = lorom(addr)
        try:
            data, used = decompress(rom, off)
        except (BadStream, IndexError) as e:
            print(f"{i:03X} {off:06X} bad: {e}")
            bad += 1
            continue
        packed = compress(data) if data and len(data) % 2 == 0 else None
        if packed is not None and decompress(packed, 0)[0] != data:
            print(f"{i:03X} {off:06X} recompress roundtrip FAILED")
            bad += 1
        open(os.path.join(a.out, f"{i:03X}_{off:06X}.bin"), "wb").write(data)
        ok += 1
    print(f"{ok} blocks decompressed, {bad} bad -> {a.out}")


if __name__ == "__main__":
    main()
