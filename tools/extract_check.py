"""Phase 4 (Extract) check: script/*.json matches the ROM text blocks, every string roundtrips
encode(decode(bytes)) == bytes, and every declared text range is fully covered with no unexplained gaps.

    python -X utf8 tools/extract_check.py
Exit 0 only when every check passes.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))


def main():
    import extract
    if not extract.verify(verbose=True):
        print("extract check: FAILED")
        return 1
    rc = subprocess.call([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests/test_extract.py"], cwd=ROOT)
    if rc:
        print("extract check: FAILED (pytest)")
        return 1
    print("extract check: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
