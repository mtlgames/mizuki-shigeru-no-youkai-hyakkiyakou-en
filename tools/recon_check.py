"""Phase 1 (research and recon) check: the docs/re notes exist and cover what the done-when names, and the decoders
they describe still hold on the ROM.

    python -X utf8 tools/recon_check.py
Exit 0 only when every item passes.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))

NEEDS = {
    "docs/re/text.md": ["## Encoding", "## Control codes", "## Main message table", "pointer tables",
                        "Pre-built vertical text pages"],
    "docs/re/compression.md": ["## Asset directory", "## Compression"],
    "docs/re/freespace.md": ["Free space", "bank"],
    "docs/re/graphics.md": ["| G1 |", "| G6 |", "Not yet reached"],
}


def main():
    bad = []
    for path, keys in NEEDS.items():
        p = os.path.join(ROOT, path)
        if not os.path.isfile(p):
            bad.append(f"missing {path}")
            continue
        text = open(p, encoding="utf-8").read()
        bad += [f"{path}: no '{k}'" for k in keys if k not in text]
    rom_path = os.path.join(ROOT, "rom", "hyakkiyakou.sfc")
    rom = open(rom_path, "rb").read()
    from kss import decompress, compress  # noqa: E402
    from assets import entries, lorom  # noqa: E402
    n, seen = 0, set()
    for i, addr, w2, w4, bank in entries(rom):
        if w4 or addr < 0x800000 or addr in seen:
            continue
        seen.add(addr)
        data, _ = decompress(rom, lorom(addr))
        if data and len(data) % 2 == 0 and decompress(compress(data), 0)[0] != data:
            bad.append(f"asset {i:03X}: recompress roundtrip failed")
        n += 1
    if n != 619:
        bad.append(f"expected 619 compressed assets, got {n}")
    font, used = decompress(rom, 0x88000)
    if len(font) != 0x8000:
        bad.append(f"font asset 058 decodes to {len(font):#x} bytes, want 0x8000")
    import subprocess
    rc = subprocess.call([sys.executable, "-X", "utf8", os.path.join(ROOT, "tools", "msgdump.py"),
                          "--out", os.path.join(ROOT, "work", "msgdump.tsv")], cwd=ROOT,
                         stdout=subprocess.DEVNULL)
    if rc:
        bad.append("msgdump.py roundtrip failed")
    for b in bad:
        print("FAIL", b)
    print("recon check:", "OK" if not bad else f"{len(bad)} failures", f"({n} assets)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
