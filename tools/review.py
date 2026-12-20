"""Run one read-only review through the harness review agent (scripts/review_agent.py).

    python -X utf8 tools/review.py batch PAIRS.txt --out work/review/b001.md [--spec codex]
    python -X utf8 tools/review.py story CHAPTER.txt --out work/qa/story/reports/01.md [--spec codex]

The prompt carries the brief, the style reference, the glossary and the whole pairs/chapter file inline, so the
reviewer needs no file access. Exit code is review_agent.py's.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

BRIEF = {"batch": "docs/reviewer-brief.md", "story": "docs/story-reviewer-brief.md"}


def section(path):
    return f"\n\n===== FILE: {path} =====\n" + (ROOT / path).read_text(encoding="utf8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=sorted(BRIEF))
    ap.add_argument("file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--spec", default="codex")
    a = ap.parse_args()
    target = Path(a.file).resolve().relative_to(ROOT).as_posix()
    extra = ["docs/synopsis.md"] if a.kind == "story" else []
    prompt = ("You are the reviewer. Follow the brief below exactly. Every file you need is inlined in this prompt; "
              "do not run commands. Return only the report.")
    for path in [BRIEF[a.kind], "docs/style-reference.md", *extra, "glossary.md", target]:
        prompt += section(path)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / "review_agent.py"), a.spec, "--out", a.out]
    return subprocess.run(cmd, input=prompt.encode("utf8"), cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
