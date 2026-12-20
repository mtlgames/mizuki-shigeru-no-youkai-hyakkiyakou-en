"""One-command check: every test plus the translation lint. The pre-commit hook runs this.

    python -X utf8 tools/check.py

Exit 0 only when every step passes.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd):
    print("$", " ".join(cmd), flush=True)
    return subprocess.call(cmd, cwd=ROOT)


def main():
    rc = 0
    tests = os.path.join(ROOT, "tests")
    if os.path.isdir(tests) and any(f.startswith("test_") for f in os.listdir(tests)):
        rc |= run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests"])
    if os.path.isfile(os.path.join(ROOT, "tools", "batches.py")):
        rc |= run([sys.executable, "-X", "utf8", "tools/batches.py", "lint"])
    if os.path.isfile(os.path.join(ROOT, "tools", "nameplates.py")):
        rc |= run([sys.executable, "-X", "utf8", "tools/nameplates.py", "--check"])
    if os.path.isfile(os.path.join(ROOT, "tools", "check_boxes.py")):
        rc |= run([sys.executable, "-X", "utf8", "tools/check_boxes.py"])
    print("check:", "OK" if rc == 0 else "FAILED")
    return 1 if rc else 0


if __name__ == "__main__":
    sys.exit(main())
