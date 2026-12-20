#!/bin/sh
# Story pass: regenerate chapters, init the manifest, review every chapter without a current verdict (4 at a time),
# and turn each report into a verdict file. Run from the repo root:  sh tools/story_pass.sh
set -e
SKILL=$(python tools/skill.py)
python -X utf8 tools/batches.py chapters
python -X utf8 "$SKILL/scripts/qa_gate.py" init work/qa/story/manifest.tsv work/qa/story/chapters --glob "*.txt"
mkdir -p work/qa/story/reports work/qa/story/verdicts
todo=$(python -X utf8 "$SKILL/scripts/qa_gate.py" todo work/qa/story/manifest.tsv work/qa/story/verdicts --size 1 \
  | grep -o '[0-9][0-9]_[a-z_]*\.txt' | sort -u)
n=0
for f in $todo; do
  c=${f%.txt}
  python -X utf8 tools/review.py story "work/qa/story/chapters/$f" --out "work/qa/story/reports/$c.md" \
    > "work/qa/story/reports/$c.log" 2>&1 &
  n=$((n + 1))
  if [ $((n % 4)) -eq 0 ]; then wait; fi
done
wait
for f in $todo; do
  c=${f%.txt}
  python -X utf8 "$SKILL/scripts/qa_gate.py" verdict "work/qa/story/reports/$c.md" \
    "work/qa/story/verdicts/$c.tsv" --polish docs/polish.md || echo "verdict failed: $c"
done
python -X utf8 "$SKILL/scripts/qa_gate.py" check work/qa/story/manifest.tsv work/qa/story/verdicts
