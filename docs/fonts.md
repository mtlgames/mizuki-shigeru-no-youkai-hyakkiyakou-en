# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/latin.py` | Original bitmap drawn for this project | MIT, same as repo | yes | Both message printers, menus, name entry and two inventory symbols | 5-bit patterns expanded to 10px capitals, 7px x-height and up to two rows of descenders. Eight pre-shifted versions for the SNES. |
