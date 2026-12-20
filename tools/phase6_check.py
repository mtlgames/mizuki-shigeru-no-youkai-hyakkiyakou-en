"""Phase 6 (Translate) done-when, one command:

    python -X utf8 tools/phase6_check.py

1. `batches.py lint`: every JP line has English, 0 check problems.
2. Story pass: `qa_gate.py check work/qa/story/manifest.tsv work/qa/story/verdicts` (every chapter ok/fixed, current).
3. Batch reviews: every work/review/*.md report exists for each pairs file (Critical/Important fixed by hand).
4. Graphics: every docs/re/graphics.md survey row has a gfx/rows.tsv status other than `todo`, and
   `tools/gfx.py preview` runs (each redrawn row renders and fits).
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def run(name, cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    ok = r.returncode == 0
    tail = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {tail[0]}")
    return ok


def main():
    ok = run("lint", PY + ["tools/batches.py", "lint"])
    ok &= run("story pass", PY + [str(Path(SKILL) / "scripts" / "qa_gate.py"), "check",
                                  "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    missing = [p.name for p in (ROOT / "work/review").glob("*.txt") if not p.with_suffix(".md").exists()]
    print(f"{'FAIL' if missing else 'OK  '} batch reviews: {len(missing)} pairs files without a report {missing}")
    ok &= not missing
    survey = set(re.findall(r"^\| (G\d+) \|", (ROOT / "docs/re/graphics.md").read_text(encoding="utf8"), re.M))
    rows = {}
    for line in (ROOT / "gfx/rows.tsv").read_text(encoding="utf8").splitlines()[1:]:
        row, status = line.split("\t")[:2]
        rows[row] = status
    todo = sorted(r for r in survey if rows.get(r, "todo") == "todo")
    print(f"{'FAIL' if todo else 'OK  '} graphics rows: {len(survey) - len(todo)}/{len(survey)} done; todo {todo}")
    ok &= not todo
    ok &= run("gfx preview", PY + ["tools/gfx.py", "preview"])
    print("phase 6: " + ("OK" if ok else "NOT DONE"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
