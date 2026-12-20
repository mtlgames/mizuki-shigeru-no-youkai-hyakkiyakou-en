"""Battery save layout (8 KiB SRAM at $70:0000), read from the game's save/load/check code.

$70:0000  "YOKAI J2" header ($80:833A: a mismatch wipes the whole SRAM and rewrites it)
$70:0008  file 1 slot, $70:0FC8 file 2 slot (table $84:BD5D indexed by $00:0202)
$70:1F88  high-score table, 0x50 bytes; checksum word at $70:1FD8 ($84:C9FB)

A slot (written by $84:BB31, read back by $84:BC61, checked at boot by $84:C9AC):
  +0x000  used flag (1)
  +0x002  copy of $7F:70EA..$7F:7B83 (0xA9A bytes): game settings and progress, see RAM below
  +0xA9C  copy of $7F:9F48..$7F:9F77 (0x30 bytes): player names (text buffer)
  +0xACC  4 players x 15 words (one record each, fields in PLAYER_FIELDS order)
  +0xB44  copy of $7F:9E44..$7F:9E7B (0x38 bytes)
  +0xFBE  checksum: 16-bit sum of the bytes at +0x000..+0xFBD
A slot whose checksum fails is zeroed at boot and shows "----" on the file list.
"""

HEADER = b"YOKAI J2"
SLOTS = (0x0008, 0x0FC8)
SLOT_SUM = 0xFBE  # bytes summed: +0x000..+0xFBD
HISCORE, HISCORE_LEN, HISCORE_SUM = 0x1F88, 0x50, 0x1FD8

BLOCK_RAM = 0x7F70EA  # +0x002 mirrors this RAM, word for word
BLOCK_LEN = 0xA9A
NAMES_OFF, NAMES_RAM, NAMES_LEN = 0xA9C, 0x7F9F48, 0x30
PLAYERS_OFF = 0xACC
# per-player RAM fields ($7F:xxxx + 2 * player), in save order (docs/re/debug.md: RAM)
PLAYER_FIELDS = ("8000", "8080", "8100", "8180", "area", "8380", "8480", "8580", "8600", "8680", "8700",
                 "x", "y", "8900", "cpu")
PLAYER_RAM = (0x8000, 0x8080, 0x8100, 0x8180, 0x8300, 0x8380, 0x8480, 0x8580, 0x8600, 0x8680, 0x8700,
              0x8B80, 0x8C00, 0x8900, 0x8C80)
EXTRA_OFF, EXTRA_RAM, EXTRA_LEN = 0xB44, 0x7F9E44, 0x38

# named fields of the +0x002 block (RAM address -> meaning); poke by name with save.py --set
RAM = {
    "hour": 0x7F70F4,      # 0-11, the twelve two-hour periods of a day (11 = last; the round after ends the day)
}


def ram_offset(addr):
    """Slot offset of a RAM word inside the +0x002 block."""
    if not BLOCK_RAM <= addr < BLOCK_RAM + BLOCK_LEN:
        raise ValueError(f"${addr:06X} is not in the saved block ${BLOCK_RAM:06X}-${BLOCK_RAM + BLOCK_LEN - 1:06X}")
    return 2 + addr - BLOCK_RAM


def player_offset(player, field):
    return PLAYERS_OFF + player * 2 * len(PLAYER_FIELDS) + PLAYER_FIELDS.index(field) * 2
