# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (phase 2 debug tool passed). Last build: phase-0 copy build (2026-12-20).
- **Done:**
  - Phase 0: repo wired, DeSmuME QA fork qa-5 in `tools/desmume`, selfcheck + smoke + doctor pass.
  - Phase 1: full recon documented in `docs/re/` (`rom.md`, `text.md`, `fonts.md`, `graphics.md`). No prior patch exists. Entire 64 MiB ROM (`ATBJ`) is uncompressed (no overlays, no LZ). All text lives in `arm9.bin`: Font 1 (`0x14D078..0x184C74`, 228 KB, 6,764 unique 16-bit glyph-index strings, 0 uncovered bytes, 24 verified control codes, 6,273 main table + 122 + 14 + 110 code literals + 274 struct ptrs); Font 2 wireless (`0x1A257C..0x1A3090`, 155 u16 strings + 3 live SJIS strings); Font 1 glyphs are 1,250 16×16 4bpp OBJ sprites at `graph/objrom.pcg+0x443B80`; Font 2 is 12×12 + 6×12 1bpp in ARM9 (`0x19F204`, `0x0E7C5C`). Free main RAM arena: `0x02375880..0x023E0000` (~426 KiB). Complete graphics-text survey done across all 502 `.bgd`, all 986 `objrom.pcg` sprites, embedded ARM9 wireless buttons, and all 713 `SWF_DATA.R00` textures.
  - Phase 2: debug tool verified via `python -X utf8 tools/phase2_check.py` (49/49 ok: 45 cold-boot scenes in `tools/debug/warp.lua` + `tools/debug/scenes.tsv` covering boot/title, all worlds/chapters `MapScr` 0..18, camp menus & opened list entries, deck edit + card detail + `<16` & trash warning popups, save, config, gallery & item shops, dialogue & choices, all 4 tutorials, eyecatch, pre-battle/active/win/lose, wireless Font 2 screens, ending & credits; opt-in `GOD`/`NOENC`/`FAST`; save editor `tools/debug/save.py` + `tools/debug/save_layout.md` + `tools/debug/make_saves.py` + 4 cold-boot verified `.dsv` fixtures in `work/saves/`; Font 1 string viewer `tools/debug/strview.lua` + `tools/debug/strview.py` logging `TEXT <hex>` and shooting every page in the real dialogue box; unit tests in `tests/test_save_editor.py`).
- **Next:** Phase 3 identity build: unpack and repack `arm9.bin`, all 506 NitroFS files (including `.bgd`, `objrom.pcg`, `SWF_DATA.R00`), and the 5 zero-filled inter-section alignment pads via `tools/ndsrom.py` so `build.py` produces a 100% byte-identical 64 MiB ROM, proven by a pytest identity test.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
