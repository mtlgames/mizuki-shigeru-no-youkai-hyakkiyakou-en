"""Shared box-coverage and proof-shot validation for tools/check.py and tools/phase7_check.py.

    python -X utf8 tools/check_boxes.py [TEXT.tsv]

When TEXT.tsv is omitted, exports live rows from tracked script/*.json into a temporary file so
tools/check.py validates box coverage without depending on build/ or work/tl/. Reports missing
proof shots explicitly and delegates final checking to `$SKILL/scripts/boxes.py`.
"""
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.append(str(TOOLS))

import marker  # noqa: E402
from skill import SCRIPTS  # noqa: E402

BOXES_TSV = ROOT / "docs" / "boxes.tsv"


def live_export_rows():
    """Generate id/group/jp/en rows directly from tracked script/*.json (same groups as tools/insert.py)."""
    rows = ["#id\tgroup\tjp\ten"]
    for entry in marker.script():
        if entry.get("status") == "fixed":
            rows.append(f"{entry['id']}\tscores\t{entry['jp']}\t{entry.get('en', '')}")
        for slot in entry.get("slots", []):
            table, i = slot["table"], slot["index"]
            bank = int(table != "82:A7AC")
            group = marker.group_for(table, i)
            if (not bank and i in marker.BUFFER) or entry["jp"] == "{end}":
                continue
            ident = f"{entry['id']}#{i:03X}"
            if group == "grid":
                shown = marker.KEYS[i - 0x74][:11]
            else:
                en = entry.get("en", "")
                shown = re.sub(r"\{nl\}|\{wait\}|\{br3?\}", r"\\n", en.replace("{end}", ""))
            rows.append(f"{ident}\t{group}\t{entry['jp']}\t{shown}")
            if group in ("item", "inventory"):
                rows.append(f"{ident}#shop\tshop_item\t{entry['jp']}\t{shown}")
            if group == "ally" and 0x82 <= i <= 0xC9:
                rows.append(f"{ident}#battle\tbattle_name\t{entry['jp']}\t{shown}")
    return rows


def missing_shots():
    missing = []
    for line in BOXES_TSV.read_text(encoding="utf8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        cols = line.split("\t")
        group, shot = cols[0], cols[3] if len(cols) > 3 else ""
        if not shot or not (ROOT / shot).is_file():
            missing.append((group, shot))
    return missing


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    miss = missing_shots()
    if miss:
        unique = sorted({s for _, s in miss if s})
        print(f"boxes: {len(miss)} group(s) missing proof shots ({len(unique)} file(s)); "
              "run `python -X utf8 tools/marker_check.py` to generate them:")
        for group, shot in miss[:12]:
            print(f"  missing shot for {group}: {shot}")
        if len(miss) > 12:
            print(f"  ... {len(miss) - 12} more")

    with TemporaryDirectory() as td:
        if args:
            tsv_path = Path(args[0])
            if not tsv_path.is_absolute():
                tsv_path = ROOT / tsv_path
        else:
            tsv_path = Path(td) / "live_export.tsv"
            tsv_path.write_text("\n".join(live_export_rows()) + "\n", encoding="utf8", newline="\n")
        cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "boxes.py"), str(tsv_path), str(BOXES_TSV)]
        return subprocess.call(cmd, cwd=ROOT)


if __name__ == "__main__":
    sys.exit(main())
