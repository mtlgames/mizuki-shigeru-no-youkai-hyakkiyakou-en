"""Build the English ROM: build/hyakkiyakou_en.sfc from rom/hyakkiyakou.sfc.

    python -X utf8 build.py [--identity | --marker]

Checks the dump against rom.sha1 first, then unpacks and repacks the asset directory.
Default: builds the full English ROM (text, Latin VWF font, hooks, and redrawn graphics).
--identity: unpack/repack with no edits (byte-identical to the dump, phase 3 check).
--marker: builds the phase 5 VWF stress ROM separately.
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
MARKER = Path(ROOT) / "build" / "hyakkiyakou_marker.sfc"


def build_identity(out=OUT, src=SRC):
    check_rom.check()
    rom = open(src, "rb").read()
    entries, blocks = romimg.unpack(rom)
    image, stats = romimg.repack(rom, entries, blocks)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "wb") as f:
        f.write(image)
    return image, stats


def build_en(out=OUT, src=SRC, export=None, slots=None, writes=None, strings=None):
    import insert
    out = Path(out)
    out.parent.mkdir(exist_ok=True, parents=True)
    out.unlink(missing_ok=True)
    export = Path(export) if export else out.with_suffix(".tsv")
    slots = Path(slots) if slots else out.parent / "slots.tsv"
    strings = Path(strings) if strings else out.parent / "strings.tsv"
    writes = Path(writes) if writes else out.parent / "writes.txt"
    with TemporaryDirectory(dir=out.parent) as tmp:
        base_path = Path(tmp) / "base.sfc"
        base, stats = build_identity(str(base_path), src=src)
        image, write_entries = insert.insert(
            base, export_path=export, slots_path=slots, writes_path=writes, strings_path=strings
        )
        tmp_out = Path(tmp) / "en.sfc"
        tmp_out.write_bytes(image)
        tmp_out.rename(out)
    stats = dict(stats, writes=len(write_entries))
    return image, stats


# Backwards-compatible alias for the default English build
build = build_en


def build_marker(out=MARKER):
    import marker
    out = Path(out)
    out.parent.mkdir(exist_ok=True, parents=True)
    out.unlink(missing_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        path = Path(tmp) / "marker.sfc"
        image, stats = build_identity(str(path))
        path.write_bytes(marker.insert(image, out.with_suffix(".tsv")))
        marker.assemble(path)
        path.rename(out)
    return out.read_bytes(), stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--marker", action="store_true")
    mode.add_argument("--identity", action="store_true")
    args = parser.parse_args()
    if args.marker:
        image, stats = build_marker()
        target = MARKER
    elif args.identity:
        image, stats = build_identity()
        target = OUT
    else:
        image, stats = build_en()
        target = OUT
    print(f"built {os.path.relpath(target, ROOT)} ({len(image)} bytes; "
          f"{stats['packed_blocks']} packed blocks, {stats['raw_blocks']} raw, "
          f"{stats['entries']} directory entries)")
