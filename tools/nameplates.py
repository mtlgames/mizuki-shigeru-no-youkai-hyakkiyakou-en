"""Battle nameplates (main 082-0C9) are the yokai names of 024-06B, right-aligned in the 88px plate with spaces,
as the JP pads them. The plate copies 16 bytes with the terminator, so the padding stops at 15 bytes.

    python -X utf8 tools/nameplates.py          write the English of 082-0C9 into script/82_messages.json
    python -X utf8 tools/nameplates.py --check  exit 1 if any plate differs from what this would write
"""
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import batches  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "script/82_messages.json"
PLATE_PX, PLATE_BYTES = 88, 15


def plates(entries):
    by_index = {s["index"]: e for e in entries for s in e["slots"] if s["table"] == batches.MAIN_TABLE}
    out = {}
    for i in range(0x82, 0xCA):
        name = by_index[i - 0x5E]["en"].replace("{end}", "")
        if not name:
            continue
        width = batches.px(name, by_index[i])
        pad = max(0, min((PLATE_PX - width) // 4, PLATE_BYTES - batches.nbytes(name)))
        out[by_index[i]["id"]] = " " * pad + name + "{end}"
    return out


def main(argv):
    doc = json.loads(PATH.read_text(encoding="utf-8"))
    want = plates(doc["entries"])
    stale = [e["id"] for e in doc["entries"] if e["id"] in want and e["en"] != want[e["id"]]]
    if "--check" in argv:
        print(f"{len(stale)} nameplates differ from 024-06B" + (f": {stale[:8]}" if stale else ""))
        return 1 if stale else 0
    for e in doc["entries"]:
        if e["id"] in want:
            e["en"], e["status"] = want[e["id"]], "done"
    batches.write_doc(PATH, doc)
    print(f"wrote {len(want)} nameplates ({len(stale)} changed)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
