# Mizuki Shigeru no Youkai Hyakkiyakou (SNES) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `"$(python tools/skill.py)"` works in bash and PowerShell; never paste a `plugins/cache/<hash>` path.

## Commands (run from repo root)
- Setup:    `git config core.hooksPath tools/hooks` (once per clone; the pre-commit hook runs the check)
- Build:    `python -X utf8 build.py`        -> build/hyakkiyakou_en.sfc (checks the dump against `rom.sha1` first; unpacks/repacks assets)
- Check:    `python -X utf8 tools/check.py`  (tests + lint; the pre-commit hook runs this)
- Marker:   `python -X utf8 build.py --marker` -> build/hyakkiyakou_marker.sfc. Width gate: `python -X utf8 tools/marker_check.py` (add --fresh to rerun all cold boots, details in docs/re/marker.md).
- Identity: `python -X utf8 tools/identity_check.py` (phase-3 check: rebuilt ROM is byte-identical to the dump; tests in `tests/test_identity.py`)
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hyakkiyakou_en.sfc --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/hyakkiyakou_en.sfc --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames <budget> --sheet` (scenes and frame budgets: `tools/debug/scenes.tsv`; the run stops itself once there; never ask the user to play to a scene)
- States:   `python -X utf8 tools/debug_check.py` (phase-2 check: `scene_states.py regen tools/debug/scenes.tsv --rom rom/hyakkiyakou.sfc --warp tools/debug/warp.lua --out work/states --jobs 4 --frames 4000 --sav-cases "work/saves/*.srm" --sav-flag 7E1FFC=01`, after making the game-written base save and the edited saves; states + proof shots in `work/states/`)
- Viewer:   `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" <rom> --out work/qa/view --script tools/debug/warp.lua --script tools/debug/viewer.lua --var "SCENE='opening'" --var NOSTOP=1 --var FAST=1 --var VIEW_FROM=0x0F0 --var VIEW_TO=0x0FF --frames 20000` (each main-table id in the advisor box: `view_<id>_p<n>.png` per page)
- Save:     `python -X utf8 tools/debug/save.py show|edit|check ...` (battery save editor; layout `tools/debug/save_layout.py`; start from `work/saves/base_file1.srm`)
- Release:  `python -X utf8 tools/release.py --version X.Y` (patch + verify; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original ROM: `rom/hyakkiyakou.sfc` (LoROM, 1.5 MiB, no header; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own copy in `tools/mesen/` (gitignored; version and URL in its `SOURCE.txt`; MesenCE qa-3). Also `tools/asar/`, `tools/flips/`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (format set in phase 4). Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Don't pipe `emu.py` through tail/head: redirect to a file and read the exit code.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
