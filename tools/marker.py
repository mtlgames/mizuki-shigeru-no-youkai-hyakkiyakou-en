"""Phase 5 text insertion and measurement. All offsets here are headerless LoROM file offsets."""
import json
import re
import struct
import subprocess
from pathlib import Path

import latin
from latin import encode, width

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
KEYS = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.,-+'/:()&%#@",
        "abcdefghijklmnopqrstuvwxyz0123456789!?.,-+'/:()&%#",
        "0123456789!?.,-+'/:()&%#ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def boxes():
    rows = {}
    for line in (ROOT / "docs/boxes.tsv").read_text(encoding="utf8").splitlines()[1:]:
        group, wrap, pixels, shot, note = line.split("\t")
        rows[group] = (int(pixels), int(note.split()[0]), shot)
    return rows


def script():
    for file in sorted((ROOT / "script").glob("*.json")):
        yield from json.loads(file.read_text(encoding="utf8"))["entries"]


# Solely indirections to WRAM, a blank clear field, or zero-length strings. Keep their bytes.
BUFFER = {0x002, 0x010, 0x011, 0x013, 0x06F, *range(0x12D, 0x132), 0x14A, 0x1DA, 0x1DB}
MAIN = {
    0: "count", 9: "file", 10: "board", 11: "party", 12: "ofuda", 0x12: "level",
    0x0E: "item_list", 0x17: "options", 0x70: "mode", 0x71: "title", 0x72: "save", 0x77: "name_prompt",
    0x80: "speed", 0xCB: "detail_back", 0x147: "move", 0x155: "encounter",
    0x165: "party_size", 0x166: "levels", 0x167: "hp", 0x168: "uses", 0x169: "region",
    0x16A: "stats", 0x16B: "points",
    7: "attributes", 0x12B: "player_hp", 0x12C: "power", 0x1F3: "goal",
    0x1EA: "music", 0x1EB: "sounds", 0x16C: "catalog", 0x146: "yes_no",
    0xCD: "level_help", 0xCE: "return", 0xCC: "slot_title",
}
GROUPS = {
    "82:F311": "event", "82:F53E": "charm_stat", "84:8E80": "element", "84:8EBC": "detail",
    "84:D09D": "item", "84:D26C": "inventory", "84:D73A": "attack", "A5:E35C": "ability",
}


def group_for(table, i):
    if table.startswith("81:"):
        return "place"
    if table != "82:A7AC":
        return GROUPS[table]
    if 0x14 <= i <= 0x16:
        return "chosen_file"
    if 0x1C <= i <= 0x6C or 0x82 <= i <= 0xC9 or 0x16D <= i <= 0x1B4:
        return "ally"
    if 0x74 <= i <= 0x76:
        return "grid"
    if 0x78 <= i <= 0x7F:
        return "player"
    if 0xF1 <= i <= 0xFE or i in (0xCA, 0x1F0, 0x1F2):
        return "shop_text"
    if i in (0xEF, 0xE8):
        return "battle_text"
    return MAIN.get(i, "dialogue")


def fill(label, pixels):
    """End at the exact advance with visible ink. Use compact tags in very narrow cells."""
    text = "[" + label + "]"
    if width(text) > pixels or pixels-width(text) in (1, 2):
        text = label
    for c in " The quick brown fox jumps over the lazy dog":
        if pixels-width(text+c) < 6:
            break
        text += c
    text = text.rstrip()
    while width(text) < pixels:
        extra = pixels-width(text)
        text += {3: "!", 4: "i", 5: "s", 7: "i", 8: "i"}.get(extra, "x")
    assert width(text) == pixels, (label, pixels, text)
    return text


def keyboard(rom, page):
    # $84:BA7C holds cursor tile positions, $BA8C the key codes (55 per page).
    keys = iter(KEYS[page])
    raw, lines = bytearray([0xFB]), []
    for y in range(5):
        text, x = "", 0
        if y:
            raw.append(0xFC)
        for col in range(11):
            off = 0x23A8C + page*55 + 11*y + col
            if rom[off] == 0xFF:
                continue
            c = next(keys, " ")
            rom[off] = latin.CODES[c]
            gap = (rom[0x23A7C+col]-2)*8 + 5 - x
            assert gap >= 0
            while gap:
                n = min(16, gap)
                raw.append(0x7F+n)
                gap -= n
                x += n
            raw.append(rom[off])
            text += c
            x += width(c)
        if y == 4:
            hint = "Select>"
            raw.append(0x83)
            raw.extend(encode(hint))
            text += " "+hint
            x += 4+width(hint)
        assert x <= 232
        lines.append(text)
    return raw + b"\xff", lines


def marker(rom, row, slot, limits, number):
    table, i = slot["table"], slot["index"]
    group = group_for(table, i)
    pixels, height, _ = limits[group]
    tag = f"{i:03X}" if table == "82:A7AC" else f"{table[3]}{i:02X}"
    prefix = b""
    if group == "grid":
        return group, *keyboard(rom, i-0x74)
    if group in ("item", "inventory", "item_list"):
        prefix = bytes([rom[int(row["off"], 16)]]) if row["jp"].startswith("<icon") else b"\0\0"
        if group != "item_list":
            tag = ("I" if table == "84:D09D" else "C") + tag[1:]
        pixels -= 8
    if group == "place":
        tag, pixels = f"P{number:02X}", 54
    if group in ("detail", "element", "event"):
        tag = {"detail": "Y", "element": "T", "event": "V"}[group] + tag[1:]
    if group == "attack":
        tag = f"S{i:02X}"
    if group == "element":
        # The game overwrites byte 3 with the current level at $81:A8A3.
        return group, encode("LV:0")+b"\xfe"+encode(fill(tag, pixels))+b"\xff", ["LV:0", fill(tag, pixels)]
    pages, lines = [], []
    for p, page in enumerate(row["jp"].split("{wait}")):
        if table == "82:A7AC" and i == 0x14B and p == 1:
            torture = "".join(map(chr, range(32, 127)))+"  End"
            samples = [torture[:32], torture[32:64], torture[64:]]
            pages.append(b"\xfe".join(map(encode, samples)))
            lines.extend(samples)
            continue
        parts = page.split("{nl}")
        # JP 14F actually sends a fourth row beyond the bottom of its box.
        if len(parts) > height and not (table == "82:A7AC" and i == 0x14F):
            raise ValueError(f"{row['id']} exceeds {height} lines in {group}")
        for start in range(0, len(parts), height):
            raw = []
            for j, part in enumerate(parts[start:start+height]):
                inset = 24 if part.startswith("  ") and group in ("dialogue", "shop_text") else 0
                line = fill(tag, pixels-inset)
                data = prefix + encode(" "*(inset//4) + line)
                if group == "place":
                    line = tag+"WWWWWW"
                    data = encode(line)
                if group == "ally":
                    # Two battle readers copy 16 bytes including the terminator.
                    line = tag+"W"*11+"i"
                    data = encode(line)
                if group == "level":
                    # Window 5F straddles two frames. Leave the divider blank.
                    line = fill(tag, 60)+"  "+fill(tag, 68)
                    data = encode(line)
                if group == "battle_text" and i == 0xEF and j == 1:
                    # Exercise the actual WRAM attack name, not a second synthetic line.
                    data = b"\xf7"
                    line = "W"*32  # widest runtime substitution, checked against attack
                raw.append(data)
                lines.append(" "*(inset//4)+line)
            pages.append(b"\xfe".join(raw))
    return group, b"\xfd".join(pages) + b"\xff", lines


def set_banks(rom):
    # Leave direct pointer arrays in place, switch only the bank of string data.
    # Computed ADC #$table readers (yokai type/name, prefectures, and the 6 ADC #$A7AC yokai readers)
    # read their tables from mirrored pointer arrays at the same low address in bank B0/B1.
    for old, new, offsets in (
        (0x82, 0xB0, (
            0x1AD1, 0x1B93, 0x1C0F, 0x8AB7,
            0xE6EF, 0xE715, 0xE73B, 0xE761, 0xE787,
            0x11DBC, 0x12357, 0x22E16,
        )),
        (0x82, 0xB1, (0x11C82, 0x12318)),
        (0x84, 0xB1, (0x1CB5, 0xA844, 0xA874, 0xF112, 0xF122, 0xF18E, 0xF19D, 0xF219, 0xF228)),
        (0x81, 0xB1, (0xA969, 0xE523, 0xE882, 0xE8C6, 0x22DE3)),
        (0xA5, 0xB1, (0x11D1D,)),
    ):
        for off in offsets:
            assert rom[off-1:off+2] == bytes([0xA9, old, 0]), hex(off)
            rom[off] = new


WINDOW_WIDENS = (
    # (file_off, expected_orig_bytes, new_bytes, label)
    (0x009B22, bytes((130, 16, 130, 32, 130, 48, 130, 64, 130, 80, 130, 96, 130, 112)),
     bytes((138, 16, 138, 32, 138, 48, 138, 64, 138, 80, 138, 96, 138, 112)), "menu 05 win 0B cursor x=130->138"),
    (0x1170C, b"\x06\x00", b"\x0A\x00", "win 01 count w=6->10"),
    (0x11760, b"\x10\x00", b"\x11\x00", "win 0B inventory x=16->17"),
    (0x11914, b"\x09\x00\x06\x00\x16\x00", b"\x0B\x00\x06\x00\x14\x00", "win 42 detail_back w=9->11 x=22->20"),
    (0x11ADC, b"\x11\x00", b"\x13\x00", "win 7B attributes w=17->19"),
)


def patch_windows(rom, put=None):
    for off, old, new, label in WINDOW_WIDENS:
        assert bytes(rom[off:off + len(old)]) == old, f"{label} mismatch at {off:#x}"
        if put:
            put(rom, off, new, label)
        else:
            rom[off:off + len(new)] = new


def insert(image, export):
    rom = bytearray(image)
    rom.extend(b"\xff" * (0x200000-len(rom)))
    assert rom[0x7FD7] == 11
    set_banks(rom)
    latin.install(rom)
    patch_windows(rom)
    # The original detail copy is only 38 bytes. Allow two full 20-character rows
    # plus breaks and terminator in the shared $A36A list buffer.
    assert rom[0xA84C:0xA84F] == b"\xa0\x24\x00"
    rom[0xA84D] = 0x30
    # The day counter pre-draws the full question in its four-tile scratch field.
    # Skip this redundant draw. The question itself remains in window 00.
    struct.pack_into("<H", rom, 0x11558+2*0x27, 0xFFFF)
    limits = boxes()
    # Preserve the numerical addresses of the child tables in bank B1.
    cursor = [0x180000, 0x189000]
    report = ["#id\tgroup\tjp\ten"]
    counts = {}
    for entry in script():
        off = int(entry["off"], 16)
        if entry["status"] == "fixed":
            line = f"[H{(off-0x2EE)//16}]"
            rom[off:off+4] = encode(line)
            report.append(f"{entry['id']}\tscores\t{entry['jp']}\t{line}")
        for slot in entry["slots"]:
            table, i = slot["table"], slot["index"]
            bank = int(table != "82:A7AC")
            cell = int(slot["cell"], 16)
            if table.startswith("81:") or table in ("84:8E80", "84:8EBC"):
                cell = 0x188000 + (cell & 0x7FFF)
            if (not bank and i in BUFFER) or entry["jp"] == "{end}":
                data = image[off:off+entry["len"]]
            else:
                n = counts.get(entry["bank"], 0)
                counts[entry["bank"]] = n+1
                group, data, lines = marker(rom, entry, slot, limits, n)
                ident = entry["id"] + f"#{i:03X}"
                shown = r"\n".join(lines)
                report.append(f"{ident}\t{group}\t{entry['jp']}\t{shown}")
                if group in ("item", "inventory"):
                    report.append(f"{ident}#shop\tshop_item\t{entry['jp']}\t{shown}")
                if group == "ally" and 0x82 <= i <= 0xC9:
                    report.append(f"{ident}#battle\tbattle_name\t{entry['jp']}\t{shown}")
            pos = cursor[bank]
            if bank == 0 and pos < 0x182BBA and pos + len(data) > 0x1827AC:
                pos = 0x182BBA
            cursor[bank] = pos + len(data)
            if cursor[bank] > (0x188000, 0x18F9AF)[bank]:
                raise ValueError(f"bank {bank} full at {entry['id']}")
            ptr = 0x8000 | (pos & 0x7FFF)
            struct.pack_into("<H", rom, cell, ptr)
            if table == "82:A7AC":
                struct.pack_into("<H", rom, 0x180000 + (cell & 0x7FFF), ptr)
            rom[pos:cursor[bank]] = data
    # The four empty-input defaults are copied from inline words, not the message directory.
    for i, name in enumerate(("Yuki", "Kapa", "Hito", "Kasa")):
        start = 0x237CD+8*i
        rom[start:start+8:2] = encode(name)
    export.parent.mkdir(parents=True, exist_ok=True)
    export.write_text("\n".join(report)+"\n", encoding="utf8")
    return rom


def assemble(path):
    subprocess.run([TOOLS/"asar"/"asar.exe", "--fix-checksum=off", TOOLS/"vwf.asm", path], check=True)
