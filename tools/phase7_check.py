"""Phase 7 (Insert, fit, check) done-when, one command:

    python -X utf8 tools/phase7_check.py

1. Builds build/hyakkiyakou_en.sfc (English script + VWF + widened D10 windows + redrawn graphics + write log).
2. `batches.py lint` (0 errors) and `nameplates.py --check` (0 stale).
3. `tools/check_boxes.py build/hyakkiyakou_en.tsv` (shared box coverage and proof-shot gate against `docs/boxes.tsv`).
4. `tools/gfx.py check` (rectcover boundary checks on redrawn graphics).
5. `tools/jp_scan.py` (independent reader scan, two-column `jp_left.py` scan, and exact reached-string check).
6. `tools/romdiff.py` on rom/hyakkiyakou.sfc vs build/hyakkiyakou_en.sfc with `--writes build/writes.txt` AND
   against `tools/allowed_ranges.txt`.
7. `pytest -q tests` (identity, extract, marker, English build: control codes, hook branch targets, asset leaf
   verification, pointer integrity, copy bounds, negative regressions).
8. Emulator smoke boot on `build/hyakkiyakou_en.sfc` via `tools/routes/boot.txt`.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def run(name, cmd):
    print(f"$ [{name}]", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    ok = r.returncode == 0
    print(f"{'OK  ' if ok else 'FAIL'} {name}", flush=True)
    return ok


def load_ranges():
    out = []
    for line in (ROOT / "tools/allowed_ranges.txt").read_text(encoding="utf8").splitlines():
        tok = line.split("#", 1)[0].strip()
        if tok:
            out.append(tok)
    return out


def main():
    ok = run("build", PY + ["build.py"])
    ok &= run("lint", PY + ["tools/batches.py", "lint"])
    ok &= run("nameplates", PY + ["tools/nameplates.py", "--check"])
    ok &= run("boxes", PY + ["tools/check_boxes.py", "build/hyakkiyakou_en.tsv"])
    ok &= run("gfx bounds", PY + ["tools/gfx.py", "check"])
    ok &= run("jp scan", PY + ["tools/jp_scan.py"])
    ok &= run("romdiff writes", PY + ["tools/romdiff.py", "rom/hyakkiyakou.sfc", "build/hyakkiyakou_en.sfc",
                                      "--writes", "build/writes.txt"])
    ok &= run("romdiff ranges", PY + ["tools/romdiff.py", "rom/hyakkiyakou.sfc", "build/hyakkiyakou_en.sfc",
                                      *load_ranges()])
    ok &= run("pytest", PY + ["-m", "pytest", "-q", "tests"])
    ok &= run("smoke", PY + [Path(SCRIPTS) / "emu.py", "build/hyakkiyakou_en.sfc", "--out", "work/qa/smoke",
                             "--route", "tools/routes/boot.txt", "--smoke"])
    print("phase 7:", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
