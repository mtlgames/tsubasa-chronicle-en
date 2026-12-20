# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/font_en.py` | Drawn from scratch for this project (5×10 / 6×11 bitmap glyphs with native Font 1 vertical gradient + 1 px outline, plus 5×11 1bpp Font 2 half-cells) | MIT (same as repo) | yes | Font 1 English single-char (`0x000C..0x007F`) and 2-char digraph (`0x0080..0x14E1`) 16×16 4bpp OBJ sprites; Font 2 wireless / card-trade 12×12 1bpp digraph bank (`0x0222..0x0FFF`, 18 B/glyph in resident autoload block, read via `0x02067388`) | — |
| `fonts/DejaVuSans.ttf` | DejaVu Fonts 2.35, https://dejavu-fonts.github.io/ | Bitstream Vera licence + public-domain DejaVu changes (`fonts/LICENSE_DEJAVU`) | yes (rendered pixels; licence permits redistribution) | Graphics redraws: `tools/gfx_battle.py`, `gfx_buttons.py`, `gfx_screens.py`, `gfx_tutorial.py` (battle plaques, menu buttons, screen titles, tutorial panels) | none |
| `fonts/DejaVuSans-Bold.ttf` | DejaVu Fonts 2.35, https://dejavu-fonts.github.io/ | Bitstream Vera licence + public-domain DejaVu changes (`fonts/LICENSE_DEJAVU`) | yes | Graphics redraws: `tools/gfx_draw.py` (name plates), `gfx_battle.py`, `gfx_buttons.py`, `gfx_screens.py`, `gfx_swf_battle.py`, `gfx_title.py`, `gfx_tutorial.py`, `gfx_worlds.py` | none |
| `fonts/DejaVuSerif-Bold.ttf` | DejaVu Fonts 2.35, https://dejavu-fonts.github.io/ | Bitstream Vera licence + public-domain DejaVu changes (`fonts/LICENSE_DEJAVU`) | yes | Graphics redraws: `tools/gfx_title.py` (title logo / eyecatch lettering) | none |
