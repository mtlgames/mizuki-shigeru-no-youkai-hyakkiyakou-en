"""Build the English ROM: build/hyakkiyakou_en.sfc from rom/hyakkiyakou.sfc.

    python -X utf8 build.py [--marker]

Checks the dump against rom.sha1 first, then unpacks and repacks the asset directory. With no
edits the output is byte-identical to the dump. --marker builds the VWF stress ROM separately.
"""
import argparse
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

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


MARKER = Path(ROOT) / "build" / "hyakkiyakou_marker.sfc"


def build_marker(out=MARKER):
    import marker
    out = Path(out)
    out.parent.mkdir(exist_ok=True, parents=True)
    out.unlink(missing_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        path = Path(tmp) / "marker.sfc"
        image, stats = build(path)
        path.write_bytes(marker.insert(image, out.with_suffix(".tsv")))
        marker.assemble(path)
        path.rename(out)
    return out.read_bytes(), stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--marker", action="store_true")
    args = parser.parse_args()
    image, stats = build_marker() if args.marker else build()
    print(f"built {os.path.relpath(MARKER if args.marker else OUT, ROOT)} ({len(image)} bytes; "
          f"{stats['packed_blocks']} packed blocks, {stats['raw_blocks']} raw, "
          f"{stats['entries']} directory entries)")
