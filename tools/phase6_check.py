"""Phase 6 (Translate) done-when, one command:

    python -X utf8 tools/phase6_check.py

1. `batches.py lint`: every shown JP line with printable content has English, 0 check problems.
2. Story pass, against the current script: the chapters are regenerated from docs/synopsis.md and script/ into a
   temporary folder, and their names and hashes must equal work/qa/story/manifest.tsv exactly (a script edit since
   the story review changes a chapter and fails here until `sh tools/story_pass.sh` reviews it afresh); then
   `qa_gate.py check` (every chapter has a current ok/fixed verdict).
3. Batch reviews: every id in a translation batch (work/tl/<batch>.tsv) is a `>>` entry of a reviewed pairs file
   (work/review/<name>.txt with a <name>.md report that has a "### Assessment"; one pairs file may cover several
   batches, b005.txt holds b005 and b006), and every Critical or Important finding has a disposition: its id's
   last row in work/review/fix*.tsv equals the current English (fixed), or a ticked `- [x]` line of docs/polish.md
   names the id (waived, with the reason there).
4. Graphics: every docs/re/graphics.md survey row has a gfx/rows.tsv status from STATUS (`redrawn` rows name a
   tools/gfx.py generator, the others `-`), and `tools/gfx.py preview` runs (each redrawn row renders and fits).
"""
import hashlib
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
STORY = ROOT / "work/qa/story"
REVIEW = ROOT / "work/review"
STATUS = {"redrawn", "kept", "script"}
ID = re.compile(r"\b[0-9A-F]{2}:[0-9A-F]{6}\b")


def run(name, cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    ok = r.returncode == 0
    tail = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {tail[0]}")
    return ok


def report(ok, name, msg, items=()):
    items = sorted(items)
    print(f"{'OK  ' if ok else 'FAIL'} {name}: {msg}" + (f" {items[:12]}" if items else ""))
    return ok


def story_current():
    """The saved story manifest must be exactly the chapters the current script makes."""
    manifest = {}
    for line in (STORY / "manifest.tsv").read_text(encoding="utf8").splitlines():
        if line.strip():
            cid, _, sha = line.split("\t")[:3]
            manifest[cid] = sha
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(PY + ["tools/batches.py", "chapters", "--out", tmp], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf8")
        if r.returncode:
            return report(False, "story chapters", "batches.py chapters failed: " + (r.stdout + r.stderr).strip())
        now = {p.stem: hashlib.sha1(p.read_bytes()).hexdigest() for p in Path(tmp).glob("*.txt")}
    diff = [f"CHANGED {c}" for c in now if c in manifest and now[c] != manifest[c]]
    diff += [f"NEW {c}" for c in now if c not in manifest] + [f"GONE {c}" for c in manifest if c not in now]
    return report(not diff and bool(now), "story chapters",
                  f"{len(now)} regenerated, {len(diff)} differ from the reviewed manifest"
                  + (" (run sh tools/story_pass.sh)" if diff else ""), diff)


def tsv_ids(path):
    return [line.split("\t", 1)[0] for line in path.read_text(encoding="utf8").splitlines() if line.strip()]


def findings(md):
    """Ids named in the Critical and Important findings of a review report."""
    ids, sec = [], None
    for line in md.read_text(encoding="utf8").splitlines():
        if line.startswith("#### "):
            sec = line[5:].strip()
        elif line.startswith("###"):
            sec = None
        elif sec in ("Critical", "Important") and line.lstrip().startswith("- "):
            ids += [(sec, i) for i in ID.findall(line.split(" - ")[0])]
    return ids


def batch_reviews():
    import batches
    expected = {i for p in (ROOT / "work/tl").glob("*.tsv") if not p.name.endswith(".out.tsv") for i in tsv_ids(p)}
    reviewed, bad = set(), []
    for pairs in sorted(REVIEW.glob("*.txt")):
        md = pairs.with_suffix(".md")
        if not md.exists() or not re.search(r"^### Assessment\s*\n\s*\S", md.read_text(encoding="utf8"), re.M):
            bad.append(f"{pairs.name}: no report with an assessment")
            continue
        reviewed |= {m.group(1) for m in re.finditer(r"^>> (\S+) \|", pairs.read_text(encoding="utf8"), re.M)}
    ok = report(not bad and bool(expected), "batch reports", f"{len(list(REVIEW.glob('*.txt')))} pairs files", bad)
    missing = expected - reviewed
    ok &= report(not missing and bool(expected), "batch review coverage",
                 f"{len(expected & reviewed)}/{len(expected)} batch ids in a reviewed pairs file", missing)
    fixed = {}
    for f in sorted(REVIEW.glob("fix*.tsv"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0)):
        for line in f.read_text(encoding="utf8").splitlines():
            if "\t" in line:
                i, en = line.split("\t", 1)
                fixed[i] = en
    waived = set()
    for line in (ROOT / "docs/polish.md").read_text(encoding="utf8").splitlines():
        if line.startswith("- [x]"):
            waived |= set(ID.findall(line.split(" - ")[0]))
    en = {k: e.get("en", "") for k, e in batches.index().items()}
    open_ = []
    for md in sorted(REVIEW.glob("*.md")):
        for sec, i in findings(md):
            if not (i in fixed and fixed[i] == en.get(i)) and i not in waived:
                open_.append(f"{md.stem} {sec} {i}")
    n = sum(len(findings(md)) for md in REVIEW.glob("*.md"))
    ok &= report(not open_, "review dispositions", f"{n - len(open_)}/{n} Critical/Important findings fixed or "
                 "waived (fix*.tsv matching the script, or a ticked docs/polish.md line)", open_)
    return ok


def graphics():
    survey = set(re.findall(r"^\| (G\d+) \|", (ROOT / "docs/re/graphics.md").read_text(encoding="utf8"), re.M))
    rows, bad = {}, []
    for line in (ROOT / "gfx/rows.tsv").read_text(encoding="utf8").splitlines()[1:]:
        row, status, gen = line.split("\t")[:3]
        rows[row] = status
        if status not in STATUS:
            bad.append(f"{row}: status {status!r}")
        elif (status == "redrawn") != (gen != "-"):
            bad.append(f"{row}: {status} with generator {gen!r}")
    missing = survey - rows.keys()
    return report(not bad and not missing, "graphics rows",
                  f"{len(survey & rows.keys())}/{len(survey)} survey rows with a valid status", bad + list(missing))


def main():
    ok = run("lint", PY + ["tools/batches.py", "lint"])
    ok &= story_current()
    ok &= run("story pass", PY + [str(Path(SKILL) / "scripts" / "qa_gate.py"), "check",
                                  "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    ok &= batch_reviews()
    ok &= graphics()
    ok &= run("gfx preview", PY + ["tools/gfx.py", "preview"])
    print("phase 6: " + ("OK" if ok else "NOT DONE"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
