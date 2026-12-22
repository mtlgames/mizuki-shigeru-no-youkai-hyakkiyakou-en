"""Phase 8 (QA in the emulator) done-when, one command:

    python -X utf8 tools/phase8_check.py

Verifies on the current build/hyakkiyakou_en.sfc:
1. Phase 7 gate (`tools/phase7_check.py`: deterministic build, lint, nameplates, boxes, gfx rectcover bounds,
   jp_scan, romdiff writes + allowed ranges, pytest, and smoke boot).
2. Visual-QA gate (`qa_gate.py check work/qa/manifest.tsv work/qa/verdicts`): 0 missing, 0 issue, 0 changed,
   0 stale against the current build SHA-1.
3. Runtime text coverage (`textcover.py work/qa/cover build/strings.tsv --mask 0x7FFFFF`): 951/951 strings shown.
4. Centring check (`tools/inkbox_check.py`): all 42 centred graphics/plates/banners (G2-G4, G6, G9 p1-10,
   G10 h00-11, G11 buy/sell plates, G14 p02-15) pass `inkbox.py`.
5. Stress saves (`work/saves/stress_*.srm`): checksums valid (`tools/debug/save.py check`) and their menu +
   zoomed crop sheets are present in `work/qa/manifest.tsv`.
6. Cold-boot graphics proofs: every redrawn row in `gfx/rows.tsv` (G2, G3, G4, G6, G9 p01-10, G10 h00-11,
   G11 buy/sell/elements, G13, G14 p02-15) has its cold-boot shot on disk under `work/qa/cover/`.
7. `qa_gate.py scope work/qa/manifest.tsv` lists 0 scenes to re-tour.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
QA_GATE = Path(SCRIPTS) / "qa_gate.py"
TEXTCOVER = Path(SCRIPTS) / "textcover.py"
MANIFEST = ROOT / "work" / "qa" / "manifest.tsv"
VERDICTS = ROOT / "work" / "qa" / "verdicts"
COVER = ROOT / "work" / "qa" / "cover"


def run(name, cmd):
    print(f"$ [{name}]", " ".join(str(c) for c in cmd), flush=True)
    r = subprocess.run(cmd, cwd=ROOT)
    ok = r.returncode == 0
    print(f"{'OK  ' if ok else 'FAIL'} {name}", flush=True)
    return ok


def check_stress_saves():
    cases = ("widest", "min", "full")
    manifest_ids = {line.split("\t", 1)[0] for line in MANIFEST.read_text(encoding="utf8").splitlines() if line.strip()}
    ok = True
    for case in cases:
        srm = ROOT / "work" / "saves" / f"stress_{case}.srm"
        if not srm.is_file():
            print(f"FAIL stress save missing: {srm}")
            ok = False
            continue
        r = subprocess.run(PY + ["tools/debug/save.py", "check", str(srm)], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"FAIL save.py check {srm.name}: {r.stdout.strip()} {r.stderr.strip()}")
            ok = False
        for req in (f"stress_{case}/sheet", f"stress_{case}/crops"):
            if req not in manifest_ids:
                print(f"FAIL stress sheet missing from manifest: {req}")
                ok = False
    print(f"{'OK  ' if ok else 'FAIL'} stress saves ({len(cases)} cases)")
    return ok


def check_gfx_proofs():
    required = [
        "boot_credit_kss/final.png",       # G2
        "boot_credit_mizuki/final.png",    # G3
        "boot_prologue/final.png",         # G4
        *[f"gfx_intro/intro_p{p:02d}.png" for p in range(1, 16)],   # G4 + G14 p02-15
        "title/final.png",                 # G6 (and G5)
        "ev_shop_buy/final.png",           # G11 Wares / Price / Spirit Power
        "ev_shop_sell/final.png",          # G11 Items / Price / Spirit Power
        "ev_battle_elements/final.png",    # G11 4 element pictograms
        "ending_results/final.png",        # G13 ALLIES / SPIRIT POWER signs
        *[f"gfx_staff/staff_p{p:02d}.png" for p in range(1, 11)],   # G9 p1-10
        *[f"gfx_hour_{h:02d}/hour.png" for h in range(12)],         # G10 h00-11
    ]
    missing = [rel for rel in required if not (COVER / rel).is_file()]
    if missing:
        for m in missing:
            print(f"FAIL gfx cold-boot proof missing: work/qa/cover/{m}")
        return False
    print(f"OK   gfx cold-boot proofs ({len(required)}/{len(required)} present)")
    return True


def check_scope():
    r = subprocess.run(PY + [str(QA_GATE), "scope", str(MANIFEST)], cwd=ROOT, capture_output=True, text=True)
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    ok = (r.returncode == 0) and (len(lines) == 0)
    if not ok:
        print("FAIL scope:\n" + r.stdout + r.stderr)
    else:
        print("OK   scope (0 scenes to re-tour)")
    return ok


def main():
    ok = run("phase7", PY + ["tools/phase7_check.py"])
    ok &= run("qa_gate", PY + [QA_GATE, "check", MANIFEST, VERDICTS])
    ok &= run("textcover", PY + [TEXTCOVER, COVER, "build/strings.tsv", "--mask", "0x7FFFFF"])
    ok &= run("inkbox", PY + ["tools/inkbox_check.py"])
    ok &= check_stress_saves()
    ok &= check_gfx_proofs()
    ok &= check_scope()
    print("phase 8:", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
