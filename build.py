"""Build the English ROM: build/hyakkiyakou_en.sfc from rom/hyakkiyakou.sfc.

    python -X utf8 build.py

Checks the dump against rom.sha1 first, then unpacks and repacks the asset directory. With no
edits yet the output is byte-identical to the dump (the identity build); insertion steps are
added as the project reaches them.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(ROOT, "tools"))

import check_rom  # noqa: E402
import romimg  # noqa: E402

SRC = os.path.join(ROOT, "rom", "hyakkiyakou.sfc")
OUT = os.path.join(ROOT, "build", "hyakkiyakou_en.sfc")


def build(out=OUT, src=SRC):
    check_rom.check()
    rom = open(src, "rb").read()
    entries, blocks = romimg.unpack(rom)
    image, stats = romimg.repack(rom, entries, blocks)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(image)
    return image, stats


if __name__ == "__main__":
    image, stats = build()
    print(f"built {os.path.relpath(OUT, ROOT)} ({len(image)} bytes; "
          f"{stats['packed_blocks']} packed blocks, {stats['raw_blocks']} raw, "
          f"{stats['entries']} directory entries)")
