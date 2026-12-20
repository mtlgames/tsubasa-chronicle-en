# Graphics brief - Tsubasa Chronicle (Nintendo DS)

You redraw Japanese text drawn as graphics (buttons, banners, name plates, tutorial screens, battle cut-ins) in
English for a fan patch. Work only on the groups named in your dispatch, one at a time in the order given, each
one finished before the next. Do all the drawing yourself; do not dispatch subagents.
Repo: H:/translation/tsubasa-chronicle-en (run everything from there). Files over ~4 KB come back cut on a whole
Read: read them in parts with offset/limit. `$SKILL` = output of `python tools/skill.py`.

## Read first
1. `work/gfx/<group>.txt` - your units: source PNG, size, Japanese, suggested English, notes.
2. `tools/gfx_draw.py` docstring (`python -X utf8 tools/gfx_draw.py --help`) - the lettering tool, and
   `tools/gfx.py` docstring - formats and the check. Pilot: `obj_135` (もどる -> "Back"):
   `python -X utf8 tools/gfx_draw.py obj_135 "Back" --rect 12,2,50,20 --outline 156,131,32 --size 13`.
3. `glossary.md` - names exactly as in the glossary. Fonts: only `fonts/` (DejaVu Sans / Sans Bold / Serif Bold).
4. `$SKILL/references/graphics.md` §Edit and re-import and §Lettering.

## How
- Source (original) art: `work/gfx/src/<unit>.png`. Your output: `gfx/en/<unit>.png`, same size, only colours the
  source already uses (each OBJ part/texture has a 16-colour palette; magenta 255,0,255 = transparent, keep it
  where the art is transparent). `python -X utf8 tools/gfx_draw.py UNIT --colours` lists them.
- Use `tools/gfx_draw.py` for plain lettering. When it can't do the job (a gradient bar it can't refill, artwork
  under the text, a logo), write `tools/gfx_<group>.py` that reads the source PNG and writes `gfx/en/<unit>.png`
  with PIL, picking colours from the source palette. 1-bit text, no antialiasing; draw tiny text (<= 9 px) with a
  hand-made pixel font in your script rather than a TrueType font.
- State variants (selected / unselected) of one label: same wording, font and position, each in its own palette.
- `python -X utf8 tools/gfx.py check UNIT ..` must print 0 problems for your units (palette, size, shared tiles).

## You may write only
- `gfx/<group>.tsv` (`unit<TAB>English<TAB>note`, one row per unit), `gfx/en/<unit>.png` for your units,
  `tools/gfx_<group>.py`, and scratch files under `work/gfx/scratch/<group>/`. Don't edit `tools/gfx.py`,
  `tools/gfx_draw.py`, the build, `glossary.md` or another group's files; don't run the build or an emulator, and
  don't commit. If you need a change to shared code, describe it in your report.

## Style
- One font, size and colour scheme per label class (all buttons alike, all name plates alike).
- Full words: try a smaller size or the regular (not bold) font before abbreviating; if it still won't fit, use
  the shortest faithful wording and list it in the report.
- Match the original's colour, outline or glow and position; refill the background the way it was (gradient rows,
  paper texture), never a flat box over artwork.

## Check every image, offline
- `python -X utf8 $SKILL/scripts/sheet.py gfx/en/UNIT.png --compare work/gfx/src/UNIT.png --zoom 3 --out work/gfx/scratch/<group>/UNIT.png`
  and read it: every letter readable, nothing left of the Japanese.
- `python -X utf8 $SKILL/scripts/rectcover.py work/gfx/src/UNIT.png x,y,w,h.. --new gfx/en/UNIT.png` exits 0.
- Read one contact sheet of the whole group at the end (`sheet.py gfx/en/<units>.png --zoom 2`).

## Report (your final message)
Per group: units done, units not done and why, wordings shortened, new terms (`JP<TAB>EN`), shared-code changes you need.
