# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (phase 5 engine spike and marker build passed). Last marker build: `work/qa/marker.nds` (2026-12-20, 64 MiB, `smoke ok`, 45/45 marker scenes ok); last identity build: `build/tsubasa_en.nds` (`3b31ac1d2af4b0438fe1de7803e1bbc8d7cb3254`).
- **Done:**
  - Phase 0: repo wired, DeSmuME QA fork qa-5 in `tools/desmume`, selfcheck + smoke + doctor pass.
  - Phase 1: full recon documented in `docs/re/` (`rom.md`, `text.md`, `fonts.md`, `graphics.md`).
  - Phase 2: debug tool verified via `python -X utf8 tools/phase2_check.py` (49/49 ok).
  - Phase 3: identity build verified via `python -X utf8 -m pytest -q tests/test_identity.py` (5 passed).
  - Phase 4: extraction verified via `python -X utf8 -m pytest -q tests/test_extract.py` (1 passed; fixed 3 OCR swaps in `tbl/jp.tbl`: `0x004A` 狼, `0x0193` 鷺, `0x0233` 兎 and re-extracted).
  - Phase 5: engine spike, marker build, and width gate verified via `python -X utf8 tools/phase5_check.py` (`boxes.py` 0 problems across 5,881 rows / 31 measured box groups; `tests/test_engine_marker.py` 4 passed; `work/qa/marker.nds` `emu.py --smoke` ok). Also verified 45/45 cold-boot marker scenes, full ASCII+extras glyph torture line (all 95 ASCII + `…—♪♥★×` + double spaces), 1,634-glyph extended VRAM cache (>1,250), 2× stress build smoke, and `romdiff.py --writes` (0 unexpected ARM9 diffs).
    - **Engine (`docs/re/engine.md`, `docs/fonts.md`):** Font 1 uses custom MIT 5×10/6×11 bitmap glyphs (`tools/font_en.py`) with native vertical gradient (`9..15..12`) + 1 px outline packed as single-char (`0x000C..0x007F`, `+7 px` advance) and 2-char digraphs (`0x0080..0x14E1`, `+14 px`, 5,218 slots via 4,096-slot extended VRAM cache); Font 2 packs pairs of the ROM's built-in 6×12 ASCII font (`0x0E7C5C`) into 12×12 digraphs (`0x0222..0x0FFF`, plus `0x7F` tagged SJIS hook). Resident 3rd NitroSDK autoload block sits at `0x023A8000` (above `arm7.bin` at `0x02380000..0x023A6F24`, lowering `OS_GetInitArenaHi` at `0x020890C0`, with pre-loaded DCache/ICache flush at `0x02000920`).
    - **Exclusions & box discoveries (`tools/groups.py`, `docs/boxes.tsv`):** Excluded 3 false-positive pointer slots (`0x091B4C`, `0x091B50`, `0x198C98`) and marked 16 non-text data entries `"status": "data"` in `script/*.json` (including two 36-byte wireless binary structs `f2_1A27F4`/`f2_1A2818`). Measured all 31 box groups from zoomed cold-boot ruler shots in `work/qa/boxes/`: dialogue holds **2 lines per `{page}`** (not 4) × **30 cells/line** (`self`); choices 20 cells; `popup_msg`/`menu_desc` self-wrap at 28; `item_desc` self-wraps at 18; `ability_desc` self-wraps at 26; bottom-left `map_name`/`menu_header` 12 cells; `f2_prompt_mokona` 20 cells, `f2_prompt` 32 cells.
- **Next:** Phase 6 Translate: adapt `tools/batches.py` ADAPTER to this game's `{ctrl}` syntax and `docs/boxes.tsv` limits (incl. 2 lines per `{page}` for dialogue), populate `glossary.md` per D1–D4, translate all 5,881 rows in parallel batches with reviewer + chapter story-pass (`qa_gate.py`), and redraw all in-scope Phase-1 graphics-text assets (`docs/re/graphics.md`) in parallel.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
