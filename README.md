# Mizuki Shigeru no Youkai Hyakkiyakou English translation

Unofficial English fan translation of **Mizuki Shigeru no Youkai Hyakkiyakou** (Super Famicom, KSS, 1995): the source
text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Translated |
| Menus, items, skills, system messages | Translated |
| Graphics with text | Translated (intro story, hour banners, shop plates, staff roll, results signs redrawn); the title logo stays Japanese |
| Name entry | Translated (Latin keyboard; names you type can have up to 7 characters, 4 in the original) |
| Songs, voiced lines | None in the game |

Known issues: if every player ends the game with 0 Spirit Power, the final results screen freezes. The Japanese game has
the same bug; reset the console or emulator. Small cosmetic points are in `docs/bugs.md`; see also
[Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/mizuki-shigeru-no-youkai-hyakkiyakou-en
cd mizuki-shigeru-no-youkai-hyakkiyakou-en
# copy your dump to: rom/hyakkiyakou.sfc
#   (1,572,864 bytes, SHA-1 a8f5a561072f4f5913dc001877863656ecd09f11; the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                                # -> build/hyakkiyakou_en.sfc
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is KSS's and is included only so
the translation can be checked against it. Mizuki Shigeru no Youkai Hyakkiyakou is (c) KSS / Mizuki Productions; this
project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
