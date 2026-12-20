"""Phase 0 check: the skill's doctor with --guard and the build+boot smoke.

A plain `python` command so it runs the same from cmd.exe, PowerShell or sh: harnesses on
Windows may run checks through cmd.exe, which leaves "$(python tools/skill.py)" unexpanded.
Usage: python -X utf8 tools/doctor_check.py
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SMOKE = ('python -X utf8 build.py && python -X utf8 "$(python tools/skill.py)/scripts/emu.py" '
         'build/hyakkiyakou_en.sfc --out work/qa/smoke --route tools/routes/boot.txt --smoke')

if __name__ == "__main__":
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), ".",
                        "--guard", "--smoke", SMOKE], cwd=REPO)
    sys.exit(r.returncode)
