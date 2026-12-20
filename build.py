"""Build the English ROM: build/hyakkiyakou_en.sfc from rom/hyakkiyakou.sfc.

    python -X utf8 build.py

Checks the dump against rom.sha1 first. Insertion steps are added as the project reaches them.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(ROOT, "tools"))

import check_rom  # noqa: E402

SRC = os.path.join(ROOT, "rom", "hyakkiyakou.sfc")
OUT = os.path.join(ROOT, "build", "hyakkiyakou_en.sfc")


def build():
    check_rom.check()
    rom = bytearray(open(SRC, "rb").read())
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(rom)
    print(f"built {os.path.relpath(OUT, ROOT)} ({len(rom)} bytes)")


if __name__ == "__main__":
    build()
