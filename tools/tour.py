"""Phase 8 QA tour runner (scenes, graphics, stress saves, string viewer, and table viewers).

    python -X utf8 tools/tour.py [--rom build/hyakkiyakou_en.sfc] [--out work/qa/tour] [--cover work/qa/cover]
                                 [--jobs 6] [--only NAME ..] [--skip-viewer] [--skip-stress] [--fresh]

Uses $SKILL/scripts/pool.py for capped parallelism, per-job timeouts (killing hung process trees), one retry,
and input-hash skip markers. Emits readable, zoomed contact sheets under `--out/<job>/sheet*.png` and keeps
raw frames + textcover.lua logs under `--cover/<job>/` (or `work/qa/tour_jp_raw/` when `--cover ""`).
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.append(str(TOOLS))
from skill import SCRIPTS  # noqa: E402

if SCRIPTS not in sys.path:
    sys.path.append(SCRIPTS)
import pool  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
EMU = Path(SCRIPTS) / "emu.py"
SHEET = Path(SCRIPTS) / "sheet.py"
TEXTCOVER_LUA = Path(SCRIPTS) / "lua" / "probes" / "textcover.lua"
WARP = TOOLS / "debug" / "warp.lua"
VIEWER = TOOLS / "debug" / "viewer.lua"
TABLE_VIEWER = TOOLS / "debug" / "table_viewer.lua"
STAFF_CAP = TOOLS / "debug" / "staff_capture.lua"
INTRO_CAP = TOOLS / "debug" / "intro_capture.lua"
NAME_CAP = TOOLS / "debug" / "name_capture.lua"
HOUR_CAP = TOOLS / "debug" / "hour_capture.lua"
STRESS_LUA = TOOLS / "debug" / "stress_tour.lua"
SCENES_TSV = TOOLS / "debug" / "scenes.tsv"
SAVES = ROOT / "work" / "saves"
TEXT_RANGES = "B08000-B0FFFF,B18000-B1FFFF,8082EE-808335"

# 10 parallel blocks covering all 519 main-table strings (0x000..0x206).
VIEWER_BLOCKS = [(i, i * 52, min(0x206, (i + 1) * 52 - 1)) for i in range(10)]
TABLE_MODES = ("event", "charm_stat", "ability", "item", "charm", "skill", "party_all")
STRESS_CASES = ("widest", "min", "full")


def load_scenes():
    out = []
    for line in SCENES_TSV.read_text(encoding="utf8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _flag, frames = line.split("\t")[:3]
        out.append((name, int(frames)))
    return out


def sha256_files(*paths):
    h = hashlib.sha256()
    for p in paths:
        p = Path(p)
        if p.is_file():
            h.update(p.name.encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:24]


def run_sheet(srcs, out_png, cols=2, max_tiles=16, zoom=2, crop=None):
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Remove stale sibling pages before regenerating
    for old in out_png.parent.glob(f"{out_png.stem}*.png"):
        old.unlink()
    cmd = PY + [str(SHEET), *[str(s) for s in srcs], "--out", str(out_png),
                "--cols", str(cols), "--max", str(max_tiles), "--zoom", str(zoom)]
    if crop:
        cmd += ["--crop", crop]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    if r.returncode:
        raise RuntimeError(f"sheet.py failed ({out_png}): {r.stdout}\n{r.stderr}")


def cover_args(use_cover):
    if not use_cover:
        return []
    return ["--script", str(TEXTCOVER_LUA), "--var", f"RANGES='{TEXT_RANGES}'"]


def make_jobs(rom, out_dir, raw_dir, use_cover, skip_viewer, skip_stress):
    rom = Path(rom)
    base_hash = sha256_files(rom, WARP, EMU, SHEET)
    jobs = {}

    # 1. All scenes from tools/debug/scenes.tsv
    for scene, frames in load_scenes():
        def run_scene(s=scene, fr=frames):
            rdir = raw_dir / s
            if rdir.exists():
                shutil.rmtree(rdir)
            rdir.mkdir(parents=True, exist_ok=True)
            cmd = PY + [str(EMU), str(rom), "--out", str(rdir),
                        "--script", str(WARP), "--var", f"SCENE='{s}'",
                        "--frames", str(fr)] + cover_args(use_cover)
            rc = pool.run_cmd(cmd, rdir / "runner.log", timeout=max(360, fr // 15))
            if rc:
                return rc
            final = rdir / "final.png"
            log = rdir / "log.txt"
            if not final.is_file() or not log.is_file() or f"WARP {s} frame " not in log.read_text(encoding="utf8"):
                return 2
            run_sheet([final], out_dir / s / "sheet.png", cols=1, max_tiles=1, zoom=2)
            return 0
        jobs[scene] = (run_scene, base_hash + ":" + scene, frames)

    # 2. G9 Staff credits: all 10 pages in one cold boot
    staff_hash = sha256_files(rom, WARP, STAFF_CAP, EMU, SHEET)
    def run_staff():
        rdir = raw_dir / "gfx_staff"
        if rdir.exists():
            shutil.rmtree(rdir)
        rdir.mkdir(parents=True, exist_ok=True)
        cmd = PY + [str(EMU), str(rom), "--out", str(rdir),
                    "--script", str(WARP), "--script", str(STAFF_CAP),
                    "--var", "SCENE='ending_staff'", "--var", "NOSTOP=1",
                    "--frames", "26000"] + cover_args(use_cover)
        rc = pool.run_cmd(cmd, rdir / "runner.log", timeout=600)
        if rc:
            return rc
        pages = sorted(rdir.glob("staff_p*.png"))
        if len(pages) != 10:
            return 2
        run_sheet(pages, out_dir / "gfx_staff" / "sheet.png", cols=2, max_tiles=6, zoom=2)
        return 0
    jobs["gfx_staff"] = (run_staff, staff_hash, 26000)

    # 2b. G4/G14 intro story: all 15 pages in one cold boot with no input (every other route presses Start past it)
    intro_hash = sha256_files(rom, INTRO_CAP, EMU, SHEET)
    def run_intro():
        rdir = raw_dir / "gfx_intro"
        if rdir.exists():
            shutil.rmtree(rdir)
        rdir.mkdir(parents=True, exist_ok=True)
        cmd = PY + [str(EMU), str(rom), "--out", str(rdir),
                    "--script", str(INTRO_CAP), "--frames", "6700"] + cover_args(use_cover)
        rc = pool.run_cmd(cmd, rdir / "runner.log", timeout=600)
        if rc:
            return rc
        pages = sorted(rdir.glob("intro_p*.png"))
        if len(pages) != 15:
            return 2
        run_sheet(pages, out_dir / "gfx_intro" / "sheet.png", cols=2, max_tiles=6, zoom=2)
        return 0
    if use_cover:    # the hook address exists only in the English build, not in the JP reference tour
        jobs["gfx_intro"] = (run_intro, intro_hash, 6700)

    # 2c. A 7-letter typed name (D14): entry screen, setup confirm, and the high-score table of the stress save
    names_sav = SAVES / "stress_full.srm"
    names_hash = sha256_files(rom, WARP, NAME_CAP, names_sav, EMU, SHEET)
    def run_names():
        rdir = raw_dir / "long_names"
        if rdir.exists():
            shutil.rmtree(rdir)
        (rdir / "scores").mkdir(parents=True, exist_ok=True)
        rc = pool.run_cmd(PY + [str(EMU), str(rom), "--out", str(rdir), "--script", str(WARP), "--script", str(NAME_CAP),
                                "--var", "SCENE='name_entry'", "--var", "NOSTOP=1", "--frames", "5000"]
                          + cover_args(use_cover), rdir / "runner.log", timeout=360)
        if rc:
            return rc
        if "NAME_DONE" not in (rdir / "log.txt").read_text(encoding="utf8"):
            return 2
        rc = pool.run_cmd(PY + [str(EMU), str(rom), "--out", str(rdir / "scores"), "--sav", str(names_sav),
                                "--script", str(WARP), "--var", "SCENE='highscore'", "--var", "NOSTOP=1",
                                "--frames", "1100"]     # reached at 708, the fifth row is printed by 920
                          + cover_args(use_cover), rdir / "runner2.log", timeout=360)
        if rc:
            return rc
        run_sheet([rdir / "name_1.png", rdir / "name_2.png", rdir / "scores" / "final.png"],
                  out_dir / "long_names" / "sheet.png", cols=2, max_tiles=4, zoom=2)
        return 0
    if not skip_stress:
        jobs["long_names"] = (run_names, names_hash, 7000)

    # 3. G10 Hour banners: all 12 hours (individual cold boots, combined into gfx_hours/sheet*.png after pool)
    hour_hash = sha256_files(rom, WARP, HOUR_CAP, EMU, SHEET)
    for h in range(12):
        hname = f"gfx_hour_{h:02d}"
        def run_hour(hr=h, nm=hname):
            rdir = raw_dir / nm
            if rdir.exists():
                shutil.rmtree(rdir)
            rdir.mkdir(parents=True, exist_ok=True)
            cmd = PY + [str(EMU), str(rom), "--out", str(rdir),
                        "--script", str(WARP), "--script", str(HOUR_CAP),
                        "--var", "SCENE='turn_start'", "--var", "NOSTOP=1",
                        "--var", f"HOUR_OVERRIDE={hr}", "--frames", "8000"] + cover_args(use_cover)
            rc = pool.run_cmd(cmd, rdir / "runner.log", timeout=360)
            if rc or not (rdir / "hour.png").is_file():
                return rc or 2
            return 0
        jobs[hname] = (run_hour, hour_hash + f":{h}", 6000)

    # 4. Stress saves (EN only)
    if not skip_stress:
        for case in STRESS_CASES:
            srm = SAVES / f"stress_{case}.srm"
            sname = f"stress_{case}"
            shash = sha256_files(rom, STRESS_LUA, srm, EMU, SHEET)
            def run_stress(c=case, sav=srm, nm=sname):
                rdir = raw_dir / nm
                if rdir.exists():
                    shutil.rmtree(rdir)
                rdir.mkdir(parents=True, exist_ok=True)
                cmd = PY + [str(EMU), str(rom), "--sav", str(sav), "--out", str(rdir),
                            "--script", str(STRESS_LUA), "--frames", "6000"] + cover_args(use_cover)
                rc = pool.run_cmd(cmd, rdir / "runner.log", timeout=480)
                if rc:
                    return rc
                log = rdir / "log.txt"
                if not log.is_file() or "STRESS_DONE" not in log.read_text(encoding="utf8"):
                    return 2
                frames = sorted(rdir.glob("[0-9][0-9]_*.png"))
                if len(frames) < 10:
                    return 2
                run_sheet(frames, out_dir / nm / "sheet.png", cols=2, max_tiles=6, zoom=2)
                # Zoomed 2x crops of name/number/inventory fields from key frames
                crop_dir = rdir / "crops"
                crop_dir.mkdir(exist_ok=True)
                crop_specs = [
                    ("01_load.png", "24,64,208,64", "c01_load.png"),
                    ("04_status.png", "0,0,256,160", "c02_status.png"),
                    ("06_party_use.png", "4,8,248,208", "c03_party.png"),
                    ("07_party_detail.png", "4,8,248,208", "c04_detail.png"),
                    ("09_ofuda_use.png", "4,8,248,208", "c05_bag.png"),
                ]
                crop_files = []
                for src_name, rect, dst_name in crop_specs:
                    sp = rdir / src_name
                    dp = crop_dir / dst_name
                    if sp.is_file():
                        run_sheet([sp], dp, cols=1, max_tiles=1, zoom=2, crop=rect)
                        crop_files.append(dp)
                if crop_files:
                    run_sheet(crop_files, out_dir / nm / "crops.png", cols=2, max_tiles=2, zoom=1)
                return 0
            jobs[sname] = (run_stress, shash, 12000)

    # 5. String viewer (all 519 main-table strings) & non-main table viewers (EN only)
    if not skip_viewer:
        vhash = sha256_files(rom, WARP, VIEWER, EMU, SHEET)
        for blk, lo, hi in VIEWER_BLOCKS:
            vname = f"view_{blk:02d}"
            def run_view(b=blk, f0=lo, f1=hi, nm=vname):
                rdir = raw_dir / nm
                if rdir.exists():
                    shutil.rmtree(rdir)
                rdir.mkdir(parents=True, exist_ok=True)
                cmd = PY + [str(EMU), str(rom), "--out", str(rdir),
                            "--script", str(WARP), "--script", str(VIEWER),
                            "--var", "SCENE='opening'", "--var", "NOSTOP=1", "--var", "FAST=1",
                            "--var", f"VIEW_FROM={f0}", "--var", f"VIEW_TO={f1}",
                            "--frames", "45000"] + cover_args(use_cover)
                rc = pool.run_cmd(cmd, rdir / "runner.log", timeout=900)
                if rc:
                    return rc
                shots = sorted(rdir.glob("view_*.png"))
                if not shots:
                    return 2
                run_sheet(shots, out_dir / nm / "sheet.png", cols=2, max_tiles=16, zoom=2, crop="16,144,224,72")
                return 0
            jobs[vname] = (run_view, vhash + f":{lo}-{hi}", 30000)

        thash = sha256_files(rom, WARP, TABLE_VIEWER, EMU, SHEET)
        for mode in TABLE_MODES:
            tname = f"tbl_{mode}"
            scene = "party_detail" if mode == "party_all" else "opening"
            crop = "8,12,240,200" if mode == "party_all" else "16,144,224,72"
            max_t = 8 if mode == "party_all" else 16
            frames_budget = 35000 if mode in ("skill", "ability", "party_all") else 25000
            def run_tbl(m=mode, sc=scene, cr=crop, mt=max_t, fb=frames_budget, nm=tname):
                rdir = raw_dir / nm
                if rdir.exists():
                    shutil.rmtree(rdir)
                rdir.mkdir(parents=True, exist_ok=True)
                cmd = PY + [str(EMU), str(rom), "--out", str(rdir),
                            "--script", str(WARP), "--script", str(TABLE_VIEWER),
                            "--var", f"SCENE='{sc}'", "--var", "NOSTOP=1", "--var", "FAST=1",
                            "--var", f"TMODE='{m}'",
                            "--frames", str(fb)] + cover_args(use_cover)
                rc = pool.run_cmd(cmd, rdir / "runner.log", timeout=900)
                if rc:
                    return rc
                prefix = "party_" if m == "party_all" else f"{m}_"
                shots = sorted(rdir.glob(f"{prefix}*.png"))
                if not shots:
                    return 2
                run_sheet(shots, out_dir / nm / "sheet.png", cols=2, max_tiles=mt, zoom=2, crop=cr)
                return 0
            jobs[tname] = (run_tbl, thash + ":" + mode, frames_budget)

    return jobs


def pack_hours(raw_dir, out_dir):
    imgs = [raw_dir / f"gfx_hour_{h:02d}" / "hour.png" for h in range(12)]
    if all(p.is_file() for p in imgs):
        run_sheet(imgs, out_dir / "gfx_hours" / "sheet.png", cols=2, max_tiles=6, zoom=2, crop="16,56,224,96")
        print(f"packed gfx_hours (12 banners -> {(out_dir / 'gfx_hours').relative_to(ROOT)})", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default="build/hyakkiyakou_en.sfc")
    ap.add_argument("--out", default="work/qa/tour")
    ap.add_argument("--cover", default="work/qa/cover", help="raw/log dir for textcover.lua")
    ap.add_argument("--no-cover", action="store_true", help="disable textcover.lua (e.g. JP reference tour)")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--only", nargs="*", help="run only these job names")
    ap.add_argument("--skip-viewer", action="store_true")
    ap.add_argument("--skip-stress", action="store_true")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()

    out_dir = ROOT / a.out
    use_cover = bool(a.cover) and not a.no_cover
    raw_dir = ROOT / (a.cover if use_cover else a.out + "_raw")
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    if use_cover and (ROOT / "build" / "strings.tsv").is_file():
        shutil.copyfile(ROOT / "build" / "strings.tsv", raw_dir / "strings.tsv")

    jobs = make_jobs(ROOT / a.rom, out_dir, raw_dir, use_cover, a.skip_viewer, a.skip_stress)
    names = a.only if a.only else list(jobs)
    unknown = [n for n in names if n not in jobs]
    if unknown:
        sys.exit(f"unknown job(s): {unknown}")

    if a.fresh:
        for n in names:
            (raw_dir / n / ".done").unlink(missing_ok=True)

    res = pool.run_pool(
        names,
        lambda n: jobs[n][0](),
        workers=min(a.jobs, pool.MAX_WORKERS),
        key=lambda n: jobs[n][1],
        marker=lambda n: raw_dir / n / ".done",
        retries=1,
        cost=lambda n: jobs[n][2],
    )
    ok = sum(1 for v in res.values() if v == "ok")
    skip = sum(1 for v in res.values() if v == "skipped")
    fail = {k: v for k, v in res.items() if v.startswith("FAIL")}
    print(f"tour: {ok} ok, {skip} skipped, {len(fail)} failed", flush=True)
    if fail:
        for k, v in sorted(fail.items()):
            print(f"  FAIL {k}: {v}", flush=True)
        return 1
    if not a.only or any(n.startswith("gfx_hour_") for n in names):
        pack_hours(raw_dir, out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
