# Fonts and text rendering

All findings below are **verified** from ARM9 disassembly and direct pixel renders unless explicitly marked **guess**.

## Font 1 — Main game OBJ font (16×16 4bpp)

- **Location:** `graph/objrom.pcg` (NitroFS file ID 466), offset `0x443B80 .. 0x46AC80` (160,000 bytes, tile/chunk index `0x8877 .. 0x8D58`).
- **Format:** 1,250 uncompressed **16×16 4bpp** NDS OBJ sprites (128 bytes per glyph = four 8×8 4bpp tiles in row-major order: TL, TR, BL, BR).
- **Palette:** 16-color BGR555 palettes stored at ARM9 `0x185BDC` (32 bytes each), loaded dynamically into OBJ palette slots via `0x02014478`.
- **VRAM cache:** `0x02016278(num_chunks=1, chunk_id=0x8877 + glyph_id)` maps each active glyph into a 512-slot OBJ VRAM ring/LRU cache (`0x021BE270` lookup table, `0x021B7EF8` usage flags).
- **Glyph draw primitives:**
  - `0x02014C30` (51 callers, main screen OAM buffer `0x021BA678`, OAM count `0x021B6B08`, max 128 OAMs)
  - `0x02014DE0` (sub screen OAM buffer `0x021BAE78`, OAM count `0x021B6B28`, max 128 OAMs)
  - `0x02016C60` (12 callers, boot/lucky-color screen OAM draw with character-reveal counter `0x021B6D28`/`0x021B6D74`)
- **String draw functions:**
  - `0x02014A88` (87 callers, main screen) / `0x020148E0` (27 callers, sub screen) / `0x02016AB8` (4 callers, boot screen):
    - Fixed horizontal advance **`+14 px` (`0x0E`)** per glyph (`add r0, r5, #0xe`).
    - Line height **`+16 px` (`0x10`)** on `0x80E0`/`0x80F0` or auto-wrap (`x >= 0xE0` -> resets to `x = 0x20` without portrait or `x = 0x68` with portrait).
    - Returns final `x` position so callers can concatenate strings.
  - **Dialogue typewriter (`0x0200D140 .. 0x0200E958`):**
    - Uses a **64-entry character buffer** at `0x021B9110` (64 × 18-byte records; `cmp r0, #0x40` at `0x0200D180` and `0x0200E904`).
    - Displays up to **4 lines per page** (`and r0, r0, #3` on line counter `0x021B6E34` at `0x0200DB20`).
    - Draws each active character via `0x02014C30` (`x + 0x38`, `y + 2`) at `0x0200E850..0x0200E8E4`.

### Phase 5 engine design implications (**notes / guess to test in spike**)
- Because **every Font 1 character consumes 1 hardware OAM sprite** (max 128 OAMs total on screen, and dialogue already caps active characters at **64** in `0x021B9110`), single-letter 16×16 English sprites would hit both the 64-char buffer and 128-OAM limit AND only fit ~12–16 letters per line at 14 px pitch.
- **Two strong options to evaluate in Phase 5:**
  1. **Digraph glyphs (2 letters per 16×16 sprite, 7–8 px per letter) appended to `graph/objrom.pcg`** (after `0x8D58`, updating `objrom.pcg` size — or reusing unused/Japanese glyph slots `0x000C..0x04E1`, which gives **~1,200+ free glyph slots right inside the existing 1,250-glyph index space** without even resizing the VRAM cache table `0x021BE270`!).
     - Pros: 2× text density (~28–32 English characters per line!), fits inside the existing 64-entry dialogue buffer (= up to 128 English characters per page!) and 128-OAM hardware limit, needs **zero** OAM/BG architecture rewrite!
     - Caveat: Must check `0x021BE270` table size (it is indexed by `0x8877 + glyph_id`, so check how many entries `0x021BE270` holds before adding glyph IDs above `0x04E1` — reusing `0x000C..0x04E1` avoids expanding it entirely, or pairing single letters + common digraphs easily fits in 1,200 slots!). Also check odd-length strings/concatenations (`"Lucky color is "` + `"Red"`).
  2. **Half-width/VWF into a BG layer** — only needed if digraphs can't comfortably fit all lines (unlikely since 1,200 slots holds ~95 single chars + ~1,100 digraphs, covering >99% of English bigrams, and `x += 14` puts 2× 7px letters seamlessly at 7px pitch!).

---

## Font 2 — Wireless / Card Trade tile font (12×12 + 6×12 1bpp)

- **Fullwidth 12×12 1bpp font:**
  - **Location:** ARM9 `0x19F204 .. 0x1A1868` (9,828 bytes = 546 glyphs × 18 bytes; `0x02066B28` clamps `glyph_id <= 0x230` = 560).
  - **Format:** 12×12 1bpp LSB-first packed bitstream (144 bits = 18 bytes/glyph). Rendered into a 4bpp tile buffer at `0x0236B1F0` by `0x020672B0` (via 2-bit expander `0x02067470`).
  - **Already contains full A–Z (`0x009D..0x00B6`), a–z (`0x00B7..0x00D0`), and 0–9 (`0x0093..0x009C`)!**
- **Halfwidth 6×12 1bpp ASCII font:**
  - **Location:** ARM9 `0x0E7C5C .. 0x0E7FB4` (856 bytes = 95 ASCII glyphs `0x20..0x7E` × 9 bytes).
  - **Format:** 6×12 1bpp LSB-first packed bitstream (72 bits = 9 bytes/glyph). Rendered by `0x020671C0` (called via `0x02066AE4`, used for `"Level"`/`"HP"` and debug Flash Player).
  - **Advantage for Phase 5:** Wireless strings (`0x02066B00` / `0x02066B64`) can either use `0x02066B00` with Font 2's built-in Latin/digraph glyphs OR route through `0x020671C0` (6×12 halfwidth ASCII) for double the width!

---

## Font 3 — Embedded 8×8 4bpp ASCII tileset (unused/debug UI)

- **Location:** ARM9 `0x0C3654 .. 0x0C5654` (8,192 bytes = 256 8×8 4bpp tiles), palette at `0x0C3314` (32 bytes).
- **Content:** Printable ASCII `0x20..0x7E` plus UI box borders and arrow icons. No Japanese glyphs.
