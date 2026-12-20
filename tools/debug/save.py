"""Battery save editor: read a game-written .srm, change fields, fix the checksums, write a new .srm.

    python -X utf8 tools/debug/save.py show  BASE.srm [--file 1]
    python -X utf8 tools/debug/save.py edit  BASE.srm OUT.srm [--file 1] [--set hour=11] [--ram 7F70F4=11]
                                             [--player 0:area=5] [--player 0:x=3] [--player 0:y=3]
    python -X utf8 tools/debug/save.py check FILE.srm   (exit 1 when the header or a used slot's checksum is wrong)

Always start from a game-written save (work/saves/base_file1.srm), never zeros. Layout: tools/debug/save_layout.py.
Prove edits load: scene_states.py regen ... --sav-cases "work/saves/*.srm" --sav-flag 7E1FFC=01 (warp.lua continues
file 1 and sets the flag on the board's first message).
"""
import argparse, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import save_layout as L  # noqa: E402


def word(d, o):
    return d[o] | d[o + 1] << 8


def put(d, o, v):
    d[o], d[o + 1] = v & 0xFF, (v >> 8) & 0xFF


def slot_sum(d, base):
    return sum(d[base:base + L.SLOT_SUM]) & 0xFFFF


def fix(d):
    for base in L.SLOTS:
        put(d, base + L.SLOT_SUM, slot_sum(d, base) if word(d, base) else 0xFFFF)
    put(d, L.HISCORE_SUM, sum(d[L.HISCORE:L.HISCORE + L.HISCORE_LEN]) & 0xFFFF)


def problems(d):
    out = []
    if len(d) != 0x2000:
        out.append(f"size {len(d)}, expected 8192")
    if bytes(d[:8]) != L.HEADER:
        out.append(f"header {bytes(d[:8])!r}")
    for n, base in enumerate(L.SLOTS, 1):
        if word(d, base) and word(d, base + L.SLOT_SUM) != slot_sum(d, base):
            out.append(f"file {n}: checksum {word(d, base + L.SLOT_SUM):04X}, sum {slot_sum(d, base):04X}")
    if word(d, L.HISCORE_SUM) != sum(d[L.HISCORE:L.HISCORE + L.HISCORE_LEN]) & 0xFFFF:
        out.append("high-score checksum")
    return out


def show(d, base):
    print(f"used {word(d, base)}  checksum {word(d, base + L.SLOT_SUM):04X} (sum {slot_sum(d, base):04X})")
    for name, addr in L.RAM.items():
        print(f"{name:8} ${addr:06X} = {word(d, base + L.ram_offset(addr))}")
    for p in range(4):
        f = {k: word(d, base + L.player_offset(p, k)) for k in L.PLAYER_FIELDS}
        print(f"player {p}: area {f['area']} x {f['x']} y {f['y']} cpu {f['cpu']}  "
              + " ".join(f"{k}={v:X}" for k, v in f.items() if k not in ("area", "x", "y", "cpu")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["show", "edit", "check"])
    ap.add_argument("src")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--file", type=int, default=1, choices=[1, 2])
    ap.add_argument("--set", action="append", default=[], help="NAME=VALUE for a named field (save_layout.RAM)")
    ap.add_argument("--ram", action="append", default=[], help="7FXXXX=VALUE: a word of the saved RAM block")
    ap.add_argument("--player", action="append", default=[], help="P:FIELD=VALUE (P 0-3; fields: save_layout)")
    a = ap.parse_args()
    d = bytearray(open(a.src, "rb").read())
    base = L.SLOTS[a.file - 1]
    if a.cmd == "check":
        bad = problems(d)
        print("\n".join(bad) or "ok")
        sys.exit(1 if bad else 0)
    if a.cmd == "show":
        show(d, base)
        return
    if not a.out:
        sys.exit("edit needs OUT.srm")
    if not word(d, base):
        sys.exit(f"file {a.file} is empty in {a.src}: start from a game-written save of that file")
    if problems(d):
        sys.exit(f"{a.src}: " + "; ".join(problems(d)))
    for s in a.set:
        k, v = s.split("=")
        put(d, base + L.ram_offset(L.RAM[k]), int(v, 0))
    for s in a.ram:
        k, v = s.split("=")
        put(d, base + L.ram_offset(int(k, 16)), int(v, 0))
    for s in a.player:
        p, kv = s.split(":")
        k, v = kv.split("=")
        put(d, base + L.player_offset(int(p), k), int(v, 0))
    fix(d)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, "wb").write(d)
    print(f"{a.out}: file {a.file} edited, checksums fixed")


if __name__ == "__main__":
    main()
