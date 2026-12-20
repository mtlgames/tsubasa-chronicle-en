# Phase 5 English Text Engine & Memory Architecture (**verified**)

All findings below are **verified** via DeSmuME cold-boot 45/45 scene marker tour, zoomed torture-line & pixel-ruler screenshots (`work/qa/boxes/`), 1,634-glyph extended VRAM cache test, 2× stress ROM smoke boot, and `romdiff.py --writes` audit.

## 1. Resident NitroSDK Autoload Block (`0x023A8000 .. 0x023E0000`)

- **Critical hardware constraint (verified via savestate RAM inspection):** Although `staticBssEnd = 0x02375880` and `OS_GetInitArenaHi(MAIN) = 0x023E0000`, `arm7.bin` (`0x26F24` bytes) loads and executes in main RAM at **`0x02380000 .. 0x023A6F24`**. Any autoload block placed at `0x02375880` exceeding 42 KiB overwrites `arm7.bin` and stalls `REG_IPCSYNC` on boot.
- **Solution (`tools/engine_hooks.py`):** Place the 3rd NitroSDK autoload block at **`RESIDENT_BASE = 0x023A8000`** (above `arm7.bin`, leaving `0x02375880..0x023A8000` untouched) and lower `OS_GetInitArenaHi(MAIN)` at `0x020890C0` from `0x023E0000` to `0x023A8000`. That yields **224 KiB** (`0x023A8000..0x023E0000`) of 100% unused main RAM.
- **Hardware cache safety:** Because `crt0` enables DCache/ICache before `do_autoload` (`0x020009B8`), `0x02000A08` branches to a 48-byte DCache clean + ICache invalidate + drain-write-buffer stub installed in the dead BLZ decompression body (`0x02000920`, unreachable when `compStaticEnd == 0`) before returning to `crt0`.
- **Layout at `0x023A8000`:**
  1. ARM9 hook routines (`~512 B`)
  2. Font 2 12×12 digraph glyph bank (`18 B/glyph`)
  3. Overflow string pool (4-byte aligned; only strings that spill past the 228 KiB in-place Font 1 pool or Font 2 pool)
  4. Autoload BSS: `ext_main_cache[4096]` (8 KiB) + `ext_sub_cache[4096]` (8 KiB)

## 2. Font 1 English Engine (`tools/font_en.py`, `tools/engine_hooks.py`)

- **Why digraphs:** Every Font 1 character consumes 1 hardware OAM sprite (128 OAM/screen hardware limit, 64-entry dialogue buffer `0x021B9110`). Packing 2 English characters per 16×16 4bpp OBJ sprite doubles density (~30 chars/line, ~60 chars per 2-line page) with zero OAM/BG architecture rewrite.
- **Visual style:** 5×10 / 6×11 bitmap glyphs drawn from scratch (MIT licence, `docs/fonts.md`) with 1 px outline (index `1`) and the game's exact vertical gradient (`[9, 10, 11, 12, 13, 14, 15, 15, 14, 13, 12]`).
- **Glyph ID layout (`0x0000 .. 0x14E1`, 5,346 total slots):**
  - `0x0000`: original blank space (preserved)
  - `0x0001..0x000A`: original digits `0..9` (preserved for ~25 hardcoded `digit + 1` code callers)
  - `0x000B`: original `/` (preserved for boot date `f1_14DFB0` -> `2026/12/20` and digit lookup `f1_158B4C`)
  - `0x000C..0x007F`: fixed single-char English glyphs (all 95 printable ASCII `0x20..0x7E` + `…`, `—`, `♪`, `♥`, `★`, `×`)
  - `0x0080..0x14E1`: build-time allocated 2-char digraphs (5,218 slots; `0x0080..0x04E1` reuse original Japanese slots in `graph/objrom.pcg`, `0x04E2..0x14E1` append seamlessly to `graph/objrom.pcg`)
- **Single-char `+7 px` advance & safe dialogue wrap:**
  - Single-instruction `BL` hooks at `0x02014A40` (sub string), `0x02014BE8` (main string), `0x02016C18` (boot string), `0x0200E07C` (dialogue), and `0x0200E26C` (choices) advance `+7 px` for single-char IDs `0x000C..0x007F` and `+14 px` for digraphs/original glyphs -> zero half-cell gaps on odd-length strings and concatenations.
  - `0x0200E0A8` (`b dlg_wrap`) replaces `x % 0xE0 == 0` with `if (x >= 0xE0) { x = 0; row++; }` so odd-width dialogue lines still wrap cleanly.
  - `0x02034220` (`bl card_detail_y_check`) and `0x0204A134` (`b card_detail_draw`) add `{nl}` (`0x80E0`) line breaks, `+7 px` single-char advance, per-line pixel centering, and 2-line Y/blue-box selection to the Card Detail trigger/ability drawer.
  - `f1_halfcell_len` replaces `0x0201CC74` (which returned `u16_count + 1`, biasing odd English labels left) at all 8 bottom-left box centering callers (`0x0201F6A8`, `0x02022DD8`, `0x02029188`, `0x0202CADC`, `0x0202F50C`, `0x020306EC`, `0x0201CA88`, `0x0201CBC8` with `mov r1, #7` and `rsb #0x2C`) and 3 bottom-center callers (`0x02021D90`, `0x02022648`, `0x0202E13C`), plus exact centering for Gallery (`0x0202E73C -> 0x14`), `"Touch the screen!"` (`0x02011AEC/0x02013A48/0x0201A8AC -> 0x45`), and the 14-digraph Title prompt (`0x0201BAD4 -> 0x1E`, `0x0201BB24 -> 0x0E`).
- **Extended VRAM cache (4,096 extra chunks `0x8D59..0x9D58`):**
  - Single-instruction `BL` hooks at main (`0x02016290`, `0x020162B8`, `0x020161D4`, `0x02016208`, `0x02016614`) and sub (`0x02016514`, `0x0201653C`, `0x02016458`, `0x0201648C`, `0x020166C4`) route `chunk_id >= 0x8D59` to `ext_main_cache` / `ext_sub_cache`. Verified live in DeSmuME with 1,634 total Font 1 glyphs.

## 3. Font 2 English Engine (Wireless Mode)

- **Why 12×12 digraphs instead of `0x020671C0`:** The wireless message box BG uses 2×2 row-major tile blocks (`0x020672B0`, `r7 += 4`), whereas `0x020671C0` (6×12 ASCII) writes 1×2 column-major tiles (`r7 += 2`, causing staggered rows inside a 2×2 tilemap).
- **Solution:** Pack pairs of `tools/font_en.py`'s MIT 5×11 bitmap glyphs side-by-side into 18-byte 12×12 1bpp Font 2 digraphs (`0x0222..0x0FFF`, zero retail `0x0E7C5C` pixels copied) stored in the resident block.
  - `0x02066B28`: raise `cmp r4, #0x230` -> `cmp r4, #0x1000`.
  - `0x02067388`: `bl hook_f2_glyph_byte` routes byte offset `>= 546 * 18` (`0x2664`) to the resident Font 2 digraph bank.
  - `0x02066B80` (Shift-JIS drawer): `b hook_f2_sjis` checks for sentinel `0x7F` (format `0x7F, 0x00, u16 digraphs..., 0xFFFF`) and delegates to `0x02066B00`.

## 4. Non-Text Exclusions & Key Box Measurements (`docs/boxes.tsv`)

- **3 false-positive pointer slots excluded (`groups.BAD_SLOTS`):** `0x091B4C` and `0x091B50` (`.rodata` sequential u16 table `0x0214..0x0217`), `0x198C98` (16-bit parameter pair `400, 536`).
- **16 non-text data entries excluded (`groups.DATA_IDS`, marked `"status": "data"` in `script/*.json`):** `f1_158B4C` (digit-to-glyph lookup), `f1_1814F8` (unused kana grid), `f1_170216` & `f1_180190` (false-positive suffix targets), `f2_1A27F4` & `f2_1A2818` (two 36-byte wireless binary config structs at `0x1A27F4..0x1A283C`), `f2_1AA3AC` (binary struct), and `sjis_18B328..18B390` (`tbl23[14..22]` hex ID data).
- **Critical dialogue box finding (verified in `work/qa/boxes/dialogue.png`):** Although `0x0200DB20` wraps the line counter mod 4, the physical dialogue box holds **only 2 lines per `{page}`** (line 3 draws over the bottom gold border), at **30 cells/line** (32 cells triggers auto-wrap and double-wraps if followed by `{nl}`). All 31 box groups are measured and gated by `docs/boxes.tsv` + `boxes.py`.
