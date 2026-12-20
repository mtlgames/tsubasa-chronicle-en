# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/font_en.py` | Drawn from scratch for this project (5×10 / 6×11 bitmap glyphs with native Font 1 vertical gradient and 1 px outline) | MIT (same as repo) | yes | Font 1 English single-char (`0x000C..0x007F`) and 2-char digraph (`0x0080..0x14E1`) 16×16 4bpp OBJ sprites | — |
| `fonts/DejaVuSans.ttf` | DejaVu Fonts 2.35, https://dejavu-fonts.github.io/ | Bitstream Vera licence + public-domain DejaVu changes (`fonts/LICENSE_DEJAVU`) | yes (rendered pixels; licence permits redistribution) | Graphics redraws: `tools/gfx_battle.py`, `gfx_buttons.py`, `gfx_screens.py`, `gfx_tutorial.py` (battle plaques, menu buttons, screen titles, tutorial panels) | none |
| `fonts/DejaVuSans-Bold.ttf` | DejaVu Fonts 2.35, https://dejavu-fonts.github.io/ | Bitstream Vera licence + public-domain DejaVu changes (`fonts/LICENSE_DEJAVU`) | yes | Graphics redraws: `tools/gfx_draw.py` (name plates), `gfx_battle.py`, `gfx_buttons.py`, `gfx_screens.py`, `gfx_swf_battle.py`, `gfx_title.py`, `gfx_tutorial.py`, `gfx_worlds.py` | none |
| `fonts/DejaVuSerif-Bold.ttf` | DejaVu Fonts 2.35, https://dejavu-fonts.github.io/ | Bitstream Vera licence + public-domain DejaVu changes (`fonts/LICENSE_DEJAVU`) | yes | Graphics redraws: `tools/gfx_title.py` (title logo / eyecatch lettering) | none |
| Built-in ARM9 `0x0E7C5C` | Original game's own 6×12 1bpp ASCII font (already in retail ROM, unmodified) | Original ROM asset (not redistributed; patch contains only hook instructions referencing it) | yes (not copied into patch) | Font 2 wireless / card-trade English text via `0x020671C0` | — |
