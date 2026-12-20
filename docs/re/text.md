# Text encoding, pointers, and control codes

All addresses are for the Japanese dump in `rom.sha1` (`ATBJ`, `arm9.bin` loaded at RAM `0x02000000`, uncompressed).

## Overview

The game contains **no text files in NitroFS**. All game text lives inside `arm9.bin` across three encodings/subsystems:

| Subsystem | Encoding | Pool range (ARM9 file offset) | Pool size | Strings | Verified state |
|---|---|---|---|---|---|
| **Main game (Font 1)** | 16-bit LE glyph index (`0x0000..0x04E1`), `0xFFFF`-terminated, `0x80xx` control codes | `0x14D078 .. 0x184C74` | 228,348 B | 6,764 unique | **verified** (disassembly + live boot-screen decode + 0-byte coverage gap) |
| **Wireless / Card Trade (Font 2 u16)** | 16-bit LE glyph index (`0x0000..0x0230`), `0xFFFF`-terminated, no control codes | `0x1A257C .. 0x1A3090` (+ 1 at `0x1AA3AC`) | 2,836 B | 155 (+1) | **verified** (disassembly of `0x02066B00` + Font 2 render + 155/155 referenced) |
| **Wireless / Debug (Font 2 Shift-JIS)** | Null-terminated Shift-JIS (CP932), converted on the fly by `0x02066B64` | `0x1AA114`, `0x1AA36C`, `0x1AA38C`; debug `0x1B5CA0`, `0x1B5CD8`; `tbl_23[14..22]` at `0x18B328..0x18B39C` | ~200 B | 3 live wireless + 2 debug + 9 ID labels | **verified** (disassembly of all 9 callers of `0x02066B64`) |

Notes:
- `0x1A256C` (`"Level\0"`) and `0x1A2574` (`"HP   \0"`) are ASCII strings rendered with the 6×12 Font 2 ASCII helper (`0x020671C0`).
- `0x1B5CBC` (`"*VRAM OVER!  file size0x\0"`), `0x1B5CA0` (`"ＦＬＡＳＨ　ＰＬＡＹＥＲ\0"`), and `0x1B5CD8` (`"れんぞく：\0"`) belong to a debug Flash Player screen (`0x0207C4F4..0x0207C530`).
- `tbl_23[14..22]` (`0x18B328..0x18B39C`) are 9 Shift-JIS code/ID strings (`"１　Ｄ９０"` .. `"９　４０３"`).

---

## Font 1 (Main game text)

### Encoding (**verified**)
- **Unit:** 16-bit little-endian unsigned halfwords (`<H`).
- **Terminator:** `0xFFFF` (strings in the pool are 4-byte aligned, with `0x0000` 2-byte padding after `0xFFFF` when needed).
- **Glyph indices:** `0x0000 .. 0x04E1` (1,250 glyphs stored in `graph/objrom.pcg` at `0x443B80`, tile ID `0x8877 + glyph_id`).
  - `0x0000` is a blank space.
  - `0x0001..0x000A` are `0..9`, `0x000B` is `／`.
  - `0x000C..0x0035` are basic hiragana (`あ..わ`), followed by characters in order of first appearance (boot screen → UI → credits → story).
  - **Verified** by decoding `0x021575EC` (`今日のラッキーカラーは`), `0x02154298` (`ラッキーキャラは`), and `tbl_23[0..13]` (`<8000>1赤<8000>6`, ..., `<8000>3ファイ<8000>6`, ...) against the live DeSmuME boot screenshot (`work/re/tour_boot/sheet.png`).
  - Across all 6,273 main table entries parsed with the control-code table below: `max_glyph = 0x04D6` (1,238), 1,118 unique glyphs used, 0 unknown control codes.

### Control codes (**verified** from disassembly of `0x0200D1D0..0x0200DBDF`)

Values `>= 0x8000` (other than `0xFFFF`) are control codes. The dialogue parser (`0x0200D1D0`) strips bit 15 (`code & 0x7FFF`) and switches on the low 15 bits. The non-dialogue line drawers (`0x02016AB8`, `0x020148E0`, `0x02014A88`) only handle `0x8000` (color, 1 arg), `0x80E0` (newline), and `0x80F0` (newline) and ignore other `>= 0x8000` codes.

| Code | Args (`u16`) | Count in `tbl_6273` | Behaviour (from ARM9 disassembly) |
|---|---:|---:|---|
| `0xFFFF` | 0 | (terminator) | End of string |
| `0x8000` | 1 | 2,856 | Set text color palette index (`0x021B6AA8 = arg & 0xFF`; in simple drawers `pal = arg + 1`) |
| `0x8010` | 1 | 2,647 | Set wait/timer parameter (`0x021B6E60 = arg`) |
| `0x8020` | 1 | 2,411 | Set text speed/delay parameter (`0x021B6E64 = arg`) |
| `0x8030` | 0 | 936 | Effect flag ON (`0x021B6B40 = 1`) |
| `0x8031` | 0 | 938 | Effect flag OFF (`0x021B6B40 = 0`) |
| `0x8040` | 1 | 1 | Set size/scale parameter (`0x021B6E58 = min(arg / 32, 15)`) |
| `0x8041` | 0 | 1 | Reset `0x021B6E58 = 8` |
| `0x8050` | 0 | 0 | No-op |
| `0x8060` | 3 | 19 | Give item (`arg0 = item_id`, `arg1 = qty`, `arg2 = probability / 10000`, updates inventory `0x021BE072`/`0x021BE084` capped at 99) |
| `0x8061` | 3 | 97 | Trigger SE/voice/event (`0x0200D7D4..0x0200D8A4`, advances cursor by 3) |
| `0x8070` | 2 | 0 | Advances cursor by 2 (`0x0200D8A8..0x0200D8C4`) |
| `0x8080` | 1 | 75 | Begin choice option `arg0` (`0x021B6DD8 = 1`, `0x021B6CF8 = arg0`, draws choice box) |
| `0x8081` | 1 | 75 | End choice option; stores target/result `arg0` in `0x021B70E8[choice_idx]` |
| `0x8090` | 1 | 105 | Special effect ON (`0x021B6B20 = 1`, `0x021B6E54 = arg0 ? arg0 : -1`) |
| `0x8091` | 0 | 105 | Special effect OFF (`0x021B6B20 = 0`) |
| `0x80A0` | 0 | 837 | Mode flag ON (`0x021B6B70 = 1`) |
| `0x80A1` | 0 | 822 | Mode flag OFF (`0x021B6B70 = 0`) |
| `0x80B0` | 0 | 118 | Mode flag ON (`0x021B6B38 = 1`) |
| `0x80B1` | 0 | 114 | Mode flag OFF (`0x021B6B38 = 0`) |
| `0x80C0` | 0 | 352 | Input/sync trigger (`0x021B6E90 = 0`, `[sp+0x18] = 1`) |
| `0x80C1` | 1 | 1,048 | Auto-wait / timed pause (`0x021B6E1C = 2`, `0x021B6DF4 = arg0`) |
| `0x80E0` | 0 | 2,790 | Newline (`col = 0`, `row = (row + 1) & 3`; if `row == 0`, sets page-wait `0x021B6E1C = 3`) |
| `0x80E1` | 0 | 688 | Explicit page break / wait for key (`0x021B6E1C = 3`, clears `0x021B6B20` and `0x021B6B70`) |
| `0x80F0` | 0 | 0 | Newline (identical to `0x80E0`) |

### Pointer format and pointer tables (**verified**)

All pointers are **32-bit absolute little-endian NDS main-RAM addresses** (`0x0214D078 .. 0x02184C74`, i.e. `0x02000000 + arm9_file_offset`).

Every single byte of `0x14D078 .. 0x184C74` (228,348 bytes, 6,764 unique strings) is covered with **0 bytes uncovered** by the following pointer sources:

| Source (ARM9 file offset / RAM addr) | Count | Code readers | Purpose |
|---|---:|---|---|
| `0x18BA68 .. 0x191C6C` (`0x0218BA68`) | 6,273 | `0x0202293C`, `0x0202F078`, `0x020314A0` (and event engine) | Main dialogue, event, and story string table (indexed by `EveScr` opcode `0x30 <u16 id>`) |
| `0x18B6AC .. 0x18B894` (`0x0218B6AC`) | 122 | `0x0200CD50`, `0x02025A30`, `0x02027CA8`, `0x0202CF74`, `0x0203189C`, `0x020319C4`, `0x02031B00` | Secondary string table (items, cards, names, menus) |
| `0x18B3C0 .. 0x18B3F8` (`0x0218B3C0`, first 14 of 23) | 14 | `0x02017464` | Boot screen lucky colors `[0..6]` and lucky characters `[7..13]` |
| Code literal pools (`0x000000 .. 0x092000`) | 110 | Direct `ldr rX, [pc, #imm]` across ARM9 | Hardcoded UI prompts, save/load warnings, boot screen labels, staff credits (`0x1844D4..0x184C74`) |
| Structured data tables (`0x194000 .. 0x19F200`, `0x1A2000`, `0x1AF000`) | 274 | Menu/shop/card/map/sub-table readers (e.g. `0x1951AC` -> `0x19524C..`) | Structs embedding Font 1 string pointers (item descriptions, shop lists, card/ability texts, map location names) |

**Important for Phase 4 & Phase 7:** Because strings in `0x14D078..0x184C74` are shared across multiple pointer slots (deduplicated by the original compiler/linker), relocation must scan and rewrite **every** verified 32-bit pointer slot (tables + structs + ARM9 literal pools), asserting original bytes match before writing.

---

## Font 2 (Wireless Multiplayer & Card Trade)

### Encoding (**verified**)
- **Index strings (`0x02066B00`):** 16-bit LE glyph indices `0x0000 .. 0x0230`, terminated by any negative `s16` (`0xFFFF`). No control codes.
  - `0x0000..0x0092`: JIS X 0208 symbols/punctuation
  - `0x0093..0x009C`: `0..9`
  - `0x009D..0x00B6`: `A..Z`
  - `0x00B7..0x00D0`: `a..z`
  - `0x00D1..0x0123`: Hiragana (`ぁ..ん`)
  - `0x0124..0x0179`: Katakana (`ァ..ヶ`)
  - `0x017A..0x0221`: 168 custom-ordered kanji (starting with `画面通信相手探方選択開始決定...`)
- **Shift-JIS strings (`0x02066B64`):** Null-terminated CP932 (`0x8140..0x8396`), mapped inline to Font 2 indices `0x0000..0x0179` by range arithmetic in `0x02066BAC..0x02066D28`.
- **Pointer sources:**
  - `0x1AC4EC .. 0x1AC684` (`0x021AC4EC`): **102 pointers** into `0x1A257C..0x1A2968` (card/character names for wireless trade, read at `0x02079A6C`).
  - Code literal pools (`0x068850 .. 0x077FF0`): **53+ pointers** into `0x1A25F4..0x1A3090` (wireless prompts, status messages, error messages).
  - Code literal pools for `0x02066B64` (Shift-JIS): `0x1AA114` (`このデータをもらいますか？`), `0x1AA36C` and `0x1AA38C` (`このカードでトレードしますか？`).

---

## Event & Map Script Engines (`EveScr050904` & `MapScr050828`) (**verified**)

- **`EveScr0509041100`** (`0x0ECA7C .. 0x14A124`, 382,632 bytes): 16-byte magic header + 362 `u32` event script offsets (`0..361`). Each event starts with `u16 num_steps`, `num_steps` `u32` step offsets, then step bytecodes (`u16 delay_frames`, opcodes, `0xFF` end). Opcode `0x30 <u16 msg_id>` displays `*(u32*)(0x0218BE24 + msg_id*4)` (i.e. `tbl_6273[239 + msg_id]`), loading the pointer into `0x021B6F78` (`0x0200B094`); opcode `0x10 <u16 bgd_id>` loads `graph/*.bgd` from `0x02191C6C[bgd_id]`; opcode `0xF0` starts a battle (`0x02031B04`).
- **`MapScr0508281348`** (`0x14A124 .. 0x14D078`, 12,116 bytes): 16-byte magic header + 19 `u16` chapter/world script offsets (`0..18`, indexed by `save+0x10` at `0x021BC6F0`). Opcodes include `0x10 <world>`, `0x11 <name_idx>` (stored to `0x021BE05A`), `0x40 <u16 eve_id> <u16 flag> <u16 prob>` (run event), `0x63 <id>` (Item Shop `0x02022970`), `0x65 <id>` (Gallery Shop `0x0201F260`), and `0xF0` (Game Clear -> Staff Credits `0x02062448`).
- Save struct (`0x021BC6E0..0x021BE270`, `0x1B90` bytes, magic `"TBS\0"`, 8-bit sum checksum at `+0x04`): fully mapped in `tools/debug/save_layout.md`.

## Phase 4 extraction (**verified** by `tests/test_extract.py`)

Tables and script banks produced by `tools/extract.py` (`python -X utf8 tools/extract.py --force`; refuses to overwrite existing files without `--force`, and keeps existing `en`/`status` per id):

- `tbl/jp.tbl` — Font 1: 1,250 glyph entries (`0000`..`04E1`, LE 2-byte keys) + all 24 control codes (`0080`..`F080`, argument byte counts listed above) + `FFFF={end}`. `0000` is ASCII space (`\s`). 14 glyph groups are same-character duplicate pixel variants (e.g. `娘` 0x004A/0x03D6, `魔` 0x0193/0x029A, `鏡` 0x024F/0x03E3, `被` 0x0286/0x04A1, `害` 0x0287/0x04A2, `ゅ` 0x030D/0x0339/0x0347, `張` 0x03D0/0x04B1); non-canonical variants encode as the same character + U+FE00.. variation selector so decode stays readable and byte-exact. (Only two glyph pairs are pixel-identical: `一` 0x0152 / `02BE` (long-vowel use), and `ゅ` 0x0339/0x0347.)
- `tbl/jp_f2.tbl` — Font 2: the 233 glyphs used by live strings + `FFFF={end}` + `9DFF={end_alt}`. **Correction to the earlier count:** the 0x02066B00 loop stops on any negative s16, and two live Font 2 strings (`0x1A27F4`, `0x1A2818`) terminate with `0xFF9D`, not `0xFFFF`; total Font 2 text targets is **158** (155 `0xFFFF`-terminated in `0x1A257C..0x1A308E`, those 2, and `0x1AA3AC`). The 482-byte range `0x1A2DB4..0x1A2F94` inside the pool bounding range is non-text data; zero words pointed to at `0x1A3090`/`0x1A30D0` are not strings.
- `tbl/jp_sjis.tbl` — the 14 live CP932 strings (wireless 3, debug 2, `tbl_23[14..22]` 9), `00={end}`.
- `tbl/ascii.tbl` — the 3 ASCII literals (`Level`, `HP   `, debug `*VRAM OVER!...`), `00={end}`.
- `script/` — JSON per bank/source, entries `{id, ptr, slots, sources, jp, en, status}`; shared targets keep one entry with every slot listed (slots total 6,789 for 6,762 Font 1 targets; some targets are suffix-overlapping strings, e.g. `0x170208`/`0x170216`, so byte coverage is a union, no gaps): `f1_main.json` 6,273; `f1_secondary.json` 122; `f1_lucky.json` 14; `f1_literals.json` 87; `f1_structs.json` 266; `f2_wireless.json` 158; `sjis.json` 14; `ascii.json` 3. Run `python -X utf8 -m pytest -q tests/test_extract.py` for the byte-exact roundtrip and full-coverage gate.

Font 1 glyph-to-character mapping was recovered with `manga-ocr` over rendered short glyph sequences (two passes) plus visual review of contact sheets and context; the mapping lives only in `tbl/jp.tbl` (no Unicode table exists in ROM).
