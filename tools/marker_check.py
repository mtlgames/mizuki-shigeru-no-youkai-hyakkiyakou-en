"""Build, cold-boot and measure the phase 5 marker ROM. --fresh discards the emulator cache."""
import argparse
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import marker
from skill import SCRIPTS

ROOT = marker.ROOT
sys.path.append(str(ROOT))
import build  # noqa: E402

DEST = ROOT/"work"/"qa"/"marker"
WARP = ROOT/"tools"/"debug"/"warp.lua"
PROBE = ROOT/"tools"/"probes"/"boxes.lua"
EMU = Path(SCRIPTS)/"emu.py"
PY = [sys.executable, "-X", "utf8"]


def emulate(scene, key, fresh):
    out = DEST/scene
    out.mkdir(parents=True, exist_ok=True)
    log, shot, stamp = out/"log.txt", out/"final.png", out/"proof.sha256"
    def digest():
        return hashlib.sha256(key + scene.encode() + log.read_bytes() + shot.read_bytes()).hexdigest()

    if not fresh and stamp.exists() and shot.exists() and log.exists() and stamp.read_text() == digest():
        return
    stamp.unlink(missing_ok=True)
    shot.unlink(missing_ok=True)
    log.unlink(missing_ok=True)
    frames = "20000" if scene.startswith("ending_") else "9600"
    args = ["--script", WARP, "--script", PROBE, "--var", f"SCENE='{scene}'",
            "--var", "MARKER=1", "--frames", frames]
    with (out/"runner.log").open("wb") as runner:
        result = subprocess.run(PY+[EMU, build.MARKER, "--out", out, *args],
                                cwd=ROOT, stdout=runner, stderr=subprocess.STDOUT)
    if (result.returncode or not shot.exists() or not log.exists()
            or f"WARP {scene} frame " not in log.read_text(encoding="utf8")):
        raise RuntimeError(f"{scene} failed, see {out}")
    stamp.write_text(digest())
    print(f"reached {scene}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    image, _ = build.build_marker()
    key = hashlib.sha256(image + WARP.read_bytes() + PROBE.read_bytes() + EMU.read_bytes()).digest()
    subprocess.run(PY+[EMU, build.MARKER, "--out", DEST/"smoke", "--route",
                       "tools/routes/boot.txt", "--smoke"], cwd=ROOT, check=True)
    limits = marker.boxes()
    scenes = {Path(shot).parent.name for _, _, shot in limits.values()}
    scenes.update(("opening_page2", "name_entry_kata", "name_entry_daku", "play_days", "ev_ofuda_slot",
                   "turn_start", "ending_staff", "ending_results", "japan_area2"))
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda scene: emulate(scene, key, args.fresh), sorted(scenes)))
    text = build.MARKER.with_suffix(".tsv")
    subprocess.run(PY+[Path(SCRIPTS)/"boxes.py", text, ROOT/"docs"/"boxes.tsv"], cwd=ROOT, check=True)
    from measure import check
    check(text, limits)
    print(f"marker OK: {len(scenes)} cold boots, {len(limits)} groups, sha1 {hashlib.sha1(image).hexdigest()}")


if __name__ == "__main__":
    main()
