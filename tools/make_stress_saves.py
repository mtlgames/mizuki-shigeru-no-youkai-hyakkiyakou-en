"""Generate English base save and Phase 8 stress saves with valid SRAM checksums.

    python -X utf8 tools/make_stress_saves.py [--rom build/hyakkiyakou_en.sfc] [--fresh]

1. Boots the English ROM with SCENE='saved_game' once to produce the game-written base save
   `work/saves/base_en_file1.srm` (never starts from zeros).
2. Builds three stress saves under `work/saves/` from that base:
   - stress_widest.srm : widest default names (Hitotsume/Karakasa), 12 widest allies (all 4 elements, scrollable list),
                         widest equipped charm (Kuninomiyatsuko) + 6 widest items (full 7-slot bag),
                         max-digit Spirit Power (99999), 98 days left, widest goal (Kaga/Toku), Japan area 4.
   - stress_min.srm    : 1-letter names (A/I), 0 Spirit Power, 1 ally (Ryu), 1 day left (singular grammar).
   - stress_full.srm   : 4-element party, full bag, Japan area 0, hour 11 (last hour of day 1 of 2).
3. Verifies every save with tools/debug/save.py check.
"""
import argparse
import shutil
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
sys.path.append(str(TOOLS))
sys.path.append(str(TOOLS / "debug"))

import insert  # noqa: E402
import latin  # noqa: E402
import save as save_mod  # noqa: E402
import save_layout as L  # noqa: E402
from skill import SCRIPTS  # noqa: E402

SAVES = ROOT / "work" / "saves"
BASE = SAVES / "base_en_file1.srm"
PY = [sys.executable, "-X", "utf8"]


def put16(buf, off, val):
    struct.pack_into("<H", buf, off, val & 0xFFFF)


def put32(buf, off, val):
    struct.pack_into("<I", buf, off, val & 0xFFFFFFFF)


def set_ram16(buf, base, addr, val):
    put16(buf, base + L.ram_offset(addr), val)


def set_ram8(buf, base, addr, val):
    buf[base + L.ram_offset(addr)] = val & 0xFF


def set_extra16(buf, base, addr, val):
    assert L.EXTRA_RAM <= addr <= L.EXTRA_RAM + L.EXTRA_LEN - 2
    put16(buf, base + L.EXTRA_OFF + (addr - L.EXTRA_RAM), val)


def set_extra32(buf, base, addr, val):
    assert L.EXTRA_RAM <= addr <= L.EXTRA_RAM + L.EXTRA_LEN - 4
    put32(buf, base + L.EXTRA_OFF + (addr - L.EXTRA_RAM), val)


def set_extra8(buf, base, addr, val):
    assert L.EXTRA_RAM <= addr < L.EXTRA_RAM + L.EXTRA_LEN
    buf[base + L.EXTRA_OFF + (addr - L.EXTRA_RAM)] = val & 0xFF


def set_player_name(buf, base, player, name):
    """Write a default name (its one-byte code) or 1..7 typed letters into $7F:9F50 + 8*player, as name_commit does."""
    raw = insert.default_name_words(name)[:1] if name in insert.DEFAULT_NAMES else latin.encode(name)
    assert 1 <= len(raw) <= insert.TYPED_MAX, f"bad player name {name!r}"
    raw = raw.replace(b"\x00", b"\x83")
    if len(raw) > 4:
        raw = bytes((insert.TYPED_CODE + player,)) + raw
    off = base + L.NAMES_OFF + 8 + 8 * player  # $7F:9F50 + 8*player
    buf[off:off + 8] = raw.ljust(8, b"\xff")


def set_yokai(buf, base, yokai_id, owner, domain):
    """Set a yokai's domain (+0) and owner (+5) in the saved $7F:7886 table."""
    rec = 0x7F7886 + 8 * yokai_id
    set_ram8(buf, base, rec + 0, domain)
    set_ram8(buf, base, rec + 5, owner)


def set_bag(buf, base, player, charm_id, items):
    """Set player's equipped charm (0..46) and up to 6 items (0..44), plus total slot count."""
    assert len(items) <= 6
    slot_base = 0x7F9E54 + 8 * player
    set_extra8(buf, base, slot_base, 0x80 | charm_id)
    for k in range(1, 8):
        if k - 1 < len(items):
            set_extra8(buf, base, slot_base + k, items[k - 1])
        else:
            set_extra8(buf, base, slot_base + k, 0xFF if k - 1 == len(items) else 0x00)
    set_extra16(buf, base, 0x7F9E74 + 2 * player, 1 + len(items))


def ensure_base(rom, fresh):
    SAVES.mkdir(parents=True, exist_ok=True)
    if BASE.is_file() and not fresh:
        return
    out = ROOT / "work" / "qa" / "base_en_save"
    shutil.rmtree(out, ignore_errors=True)
    cmd = PY + [
        str(Path(SCRIPTS) / "emu.py"), str(rom),
        "--out", str(out),
        "--script", "tools/debug/warp.lua",
        "--var", "SCENE='saved_game'",
        "--frames", "6000",
    ]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    srm = out / (Path(rom).stem + ".srm")
    if r.returncode or not srm.is_file():
        raise RuntimeError(f"base_en_file1 failed (rc={r.returncode}): {r.stdout}\n{r.stderr}")
    shutil.copyfile(srm, BASE)
    print(f"created {BASE.relative_to(ROOT)}", flush=True)


def make_all(rom, fresh=False):
    ensure_base(rom, fresh)
    orig = BASE.read_bytes()
    base = L.SLOTS[0]  # file 1

    # 1. stress_widest.srm
    d = bytearray(orig)
    put16(d, base + L.player_offset(0, "cpu"), 0)
    put16(d, base + L.player_offset(0, "area"), 4)
    put16(d, base + L.player_offset(0, "x"), 10)
    put16(d, base + L.player_offset(0, "y"), 2)
    set_player_name(d, base, 0, "Hitotsume")
    set_player_name(d, base, 1, "Karakasa")
    set_extra32(d, base, 0x7F9E44, 99999)
    set_bag(d, base, 0, 15, [17, 1, 7, 2, 31, 17])  # Kuninomiyatsuko + 6 widest items (7 total)
    # 12 widest yokai across all 4 elements with widest domain prefectures (Kaga/Toku 0xA4, Yamanashi 0xA2, etc.)
    widest_allies = [
        (28, 0xA4), (67, 0xA2), (60, 0xA5), (15, 0xC0),
        (21, 0x84), (49, 0x06), (24, 0xA4), (20, 0xA2),
        (8, 0xA5), (50, 0xC0), (37, 0x84), (51, 0x06),
    ]
    for yid, dom in widest_allies:
        set_yokai(d, base, yid, 0, dom)
    set_ram16(d, base, 0x7F70F0, 0)    # display speed: 0=Fast (1=Normal, 2=Slow)
    set_ram16(d, base, 0x7F70F2, 0)    # current day (98 days left)
    set_ram16(d, base, 0x7F70F6, 99)   # total days
    set_ram16(d, base, 0x7F70FA, 4)    # goal region 4
    set_ram16(d, base, 0x7F70FC, 0xA0) # goal sub 5 (Kaga/Toku)
    save_mod.fix(d)
    (SAVES / "stress_widest.srm").write_bytes(d)

    # 2. stress_min.srm
    d = bytearray(orig)
    put16(d, base + L.player_offset(0, "cpu"), 0)
    set_player_name(d, base, 0, "A")
    set_player_name(d, base, 1, "I")
    set_extra32(d, base, 0x7F9E44, 0)
    set_bag(d, base, 0, 0, [])         # Sarutahiko only, 0 items
    set_yokai(d, base, 0, 0, 0x06)     # Ryu in Hell
    set_ram16(d, base, 0x7F70F0, 0)    # display speed: Fast
    set_ram16(d, base, 0x7F70F2, 0)    # 2 - 0 - 1 = 1 day left (singular)
    set_ram16(d, base, 0x7F70F6, 2)
    save_mod.fix(d)
    (SAVES / "stress_min.srm").write_bytes(d)

    # 3. stress_full.srm
    d = bytearray(orig)
    put16(d, base + L.player_offset(0, "cpu"), 0)
    put16(d, base + L.player_offset(0, "area"), 0)
    put16(d, base + L.player_offset(0, "x"), 5)
    put16(d, base + L.player_offset(0, "y"), 3)
    set_player_name(d, base, 0, "MWMWMWM")   # widest typed name: 7 letters of 6 px
    set_player_name(d, base, 1, "Shigeru")
    set_extra32(d, base, 0x7F9E44, 12345)
    set_bag(d, base, 0, 28, [31, 6, 11, 20, 25, 39])  # Yomotsushikome + 6 items
    for yid, dom in [(15, 0x00), (60, 0x21), (28, 0x42), (24, 0x63)]:
        set_yokai(d, base, yid, 0, dom)
    set_ram16(d, base, 0x7F70F4, 11)   # last hour of day
    set_ram16(d, base, 0x7F70F0, 0)    # display speed: Fast
    set_ram16(d, base, 0x7F70F2, 0)
    set_ram16(d, base, 0x7F70F6, 2)
    # long typed names in file 2 (the list shows it from another name slot) and in the top high-score record
    size = L.SLOTS[1] - L.SLOTS[0]
    d[L.SLOTS[1]:L.SLOTS[1] + size] = d[base:base + size]
    set_player_name(d, L.SLOTS[1], 0, "Shigeru")
    d[L.HISCORE:L.HISCORE + L.HISCORE_LEN] = Path(rom).read_bytes()[0x2EA:0x2EA + L.HISCORE_LEN]  # this build's defaults
    d[L.HISCORE + 4:L.HISCORE + 8] = latin.encode("MWMW")
    d[L.HISCORE + 12:L.HISCORE + 16] = latin.encode("MWM") + b"\x00"
    save_mod.fix(d)
    (SAVES / "stress_full.srm").write_bytes(d)

    for name in ("base_en_file1.srm", "stress_widest.srm", "stress_min.srm", "stress_full.srm"):
        p = SAVES / name
        bad = save_mod.problems(bytearray(p.read_bytes()))
        assert not bad, f"{name}: {bad}"
        print(f"OK {p.relative_to(ROOT)}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default="build/hyakkiyakou_en.sfc")
    ap.add_argument("--fresh", action="store_true")
    a = ap.parse_args()
    make_all(ROOT / a.rom, a.fresh)


if __name__ == "__main__":
    main()
