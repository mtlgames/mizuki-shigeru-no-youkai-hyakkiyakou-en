"""Phase 2 (debug tool) check: every scene in tools/debug/scenes.tsv reached from a cold boot, and edited battery
saves that load to the board.

    python -X utf8 tools/debug_check.py [--jobs 4] [--rom rom/hyakkiyakou.sfc]

1. Base save: work/saves/base_file1.srm, written by the game itself (a cold-boot run of the warp scene saved_game,
   a new game on file 1). Made once when missing.
2. Edited saves (EDITS below) from that base with tools/debug/save.py, checksums fixed.
3. scene_states.py regen tools/debug/scenes.tsv ... --sav-cases "work/saves/*.srm" --sav-flag 7E1FFC=01: states and
   proof shots in work/states/, each save booted cold and continued to the board (warp.lua continue_file1).
Exit 0 only when all of it passes.
"""
import argparse, os, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAVES = os.path.join(ROOT, "work", "saves")
BASE = os.path.join(SAVES, "base_file1.srm")
EDITS = {  # name: save.py edit arguments
    "edit_japan": ["--player", "0:area=5", "--player", "0:x=3", "--player", "0:y=3",
                   "--player", "1:area=2", "--player", "1:x=14", "--player", "1:y=5"],
    "edit_lasthour": ["--set", "hour=11"],
    "edit_human": ["--player", "0:cpu=0"],
}


def skill():
    return subprocess.run([sys.executable, os.path.join(ROOT, "tools", "skill.py")], capture_output=True, text=True,
                          check=True).stdout.strip()


def run(args):
    print("+ " + " ".join(args), flush=True)
    return subprocess.run(args, cwd=ROOT).returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", default="4")
    ap.add_argument("--rom", default="rom/hyakkiyakou.sfc")
    a = ap.parse_args()
    scripts = os.path.join(skill(), "scripts")
    py = [sys.executable, "-X", "utf8"]
    os.makedirs(SAVES, exist_ok=True)
    if not os.path.isfile(BASE):
        out = os.path.join(ROOT, "work", "qa", "base_save")
        shutil.rmtree(out, ignore_errors=True)
        rc = run(py + [os.path.join(scripts, "emu.py"), a.rom, "--out", out, "--script", "tools/debug/warp.lua",
                       "--var", "SCENE='saved_game'", "--frames", "6000"])
        srm = os.path.join(out, os.path.splitext(os.path.basename(a.rom))[0] + ".srm")
        if rc or not os.path.isfile(srm):
            sys.exit(f"base save: emu.py exit {rc}, {srm} missing")
        shutil.copy(srm, BASE)
    for name, args in EDITS.items():
        if run(py + ["tools/debug/save.py", "edit", BASE, os.path.join(SAVES, name + ".srm")] + args):
            sys.exit(f"save.py edit {name} failed")
    rc = run(py + [os.path.join(scripts, "scene_states.py"), "regen", "tools/debug/scenes.tsv", "--rom", a.rom,
                   "--warp", "tools/debug/warp.lua", "--out", "work/states", "--jobs", a.jobs, "--frames", "4000",
                   "--sav-cases", "work/saves/*.srm", "--sav-flag", "7E1FFC=01"])
    sys.exit(rc)


if __name__ == "__main__":
    main()
