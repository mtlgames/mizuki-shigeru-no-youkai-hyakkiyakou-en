# Mizuki Shigeru no Youkai Hyakkiyakou - English patch v{VERSION}

Unofficial English fan translation of the Super Famicom game (KSS, 1995). All text and the text drawn as graphics
(intro story, shop plates, hour banners, staff roll, results signs) are in English. The title logo stays Japanese.

## How to patch

You need your own dump of the Japanese game, unheadered (.sfc), with exactly this size and checksums:

{BASE}

1. Open the `.bps` file in this zip with a BPS patcher (Floating IPS, Rom Patcher JS or similar).
2. Choose your Japanese dump as the original and save the output as a new file.
3. The patched ROM should match:

{PATCHED}

Play it in an emulator or on hardware that runs 2 MiB LoROM games. Start from power-on, not from a savestate made with
the Japanese game or an older patch.

## Notes

- Tested in the Mesen emulator. Not tested on a real console.
- Player names you type can have up to 7 characters (4 in the original game).
- Known issue: if every player ends the game with 0 Spirit Power, the final results screen freezes. The Japanese game
  has the same bug; reset to go on.
- Report bugs at https://github.com/mtlgames/mizuki-shigeru-no-youkai-hyakkiyakou-en/issues
- Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are welcome.
