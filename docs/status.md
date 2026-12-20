# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0 setup passed 2026-12-20). Last build: build.py stub copies the clean ROM (identity), smoke ok.
- **Done:** Phase 0: hooks (`core.hooksPath tools/hooks`), `rom.sha1` (ROM renamed to `rom/hyakkiyakou.sfc`: LoROM, 1.5 MiB, header title "MIZUKISHIGERU YOUKAI", no copier header), MesenCE qa-3 + asar 1.91 + flips 198 in `tools/`, `emu.py --selfcheck` ok, guard canary blocked in session, `tools/check.py`, boot route `tools/routes/boot.txt` (KSS logo -> vertical Japanese credit text -> title -> file menu), decisions D1-D8 recorded. Phase 0 check is `python -X utf8 tools/doctor_check.py` (shell-free wrapper: the harness runs checks through cmd.exe, which does not expand `$(python tools/skill.py)`).
- **Phase 1 progress (2026-12-20, session cut by usage limit):** no earlier patch exists; text encoding, font layout, control codes and the main 519-message table are decoded and roundtrip (`docs/re/text.md`, `tbl/jp.tbl`, `tools/msgdump.py`, `fontsheet.py`, `findstr.py`, `rangedump.py`, `strscan.py`). Other text blocks located but not traced.
- **Next:** finish the Phase 1 items listed under "Not yet done" in `docs/re/text.md`. Original plan: earlier patches, text encoding (vertical text intro + horizontal menu font), pointer tables, compression, free space; graphics-text survey (title logo 妖怪百鬼夜行, KSS credit lines, menus) in `docs/re/`.
- **Open bugs:** none.
- **Waiting on the user:** keyboard input in the Mesen GUI not confirmed (unattended run; headless input works via selfcheck). Not blocking.
