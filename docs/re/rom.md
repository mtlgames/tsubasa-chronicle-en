# ROM layout, filesystem, compression, and free space

All findings below are **verified** against `rom/Tsubasa Chronicle (Japan).nds` (`rom.sha1`).

## Prior work

Web searches (2026-12-20) across ROMhacking.net, GBAtemp, Reddit, and Japanese/English fan sites confirm **no prior fan translation, partial patch, or documented RE tooling** exists for *Tsubasa Chronicle* (`ATBJ`) or *Tsubasa Chronicle Vol. 2* (`ATUJ`).

## ROM header and hashes (**verified**)

- **File:** `Tsubasa Chronicle (Japan).nds` (67,108,864 bytes / `0x4000000` / 64.00 MiB)
- **SHA-1:** `3b31ac1d2af4b0438fe1de7803e1bbc8d7cb3254`
- **MD5:** `1b67941e7948d48b139e0865d6876754`
- **Title / Game Code / Maker:** `TSUBASA-DS!!` / `ATBJ` / `AR` (Arika; published by Cavia)
- **Version / Unit code:** `0` / `0` (NDS)
- **NitroSDK version:** `0x02017532` (SDK 2.01, from `moduleParams` at ARM9 `+0xB00`)
- **Banner (`iconBanner`, 2,112 bytes at ROM `0x1E4400`):** All 6 language slots hold UTF-16LE `'ツバサクロニクル\nARIKA'`. (Translate to `'Tsubasa Chronicle\nARIKA'` in the English build.)
- **Overlays:** **0** ARM9 overlays, **0** ARM7 overlays.

## Binary layout (**verified**)

| Section | ROM offset | Size | RAM address | Notes |
|---|---:|---:|---:|---|
| Header | `0x000000` | `0x004000` | — | Standard NDS header + secure area |
| `arm9.bin` | `0x004000` | `0x1B68B8` (+12 B footer) | `0x02000000` (entry `0x02000800`) | **Uncompressed** (`compStaticEnd == 0`) |
| `arm7.bin` | `0x1BAA00` | `0x026F24` | `0x02380000` (entry `0x02380000`) | Standard NitroSDK ARM7 |
| FNT | `0x1E1A00` | `0x0018E1` | — | File Name Table (506 files) |
| FAT | `0x1E3400` | `0x000FD0` | — | File Allocation Table (506 files) |
| Icon/Banner | `0x1E4400` | `0x000840` | — | Icon + 6 title strings |
| NitroFS data + 0xFF pad | `0x1E4E00` | `0x3E1B200` | — | 506 files (~58.3 MiB) + ~3.8 MiB trailing `0xFF` cart padding |

### Identity rebuild note (`ndsrom.py`) (**verified**)
Running `tools/ndsrom.py` on the clean dump matches **100% of all 62+ MiB of NitroFS files and cart padding** and differs only in **5 zero-filled inter-section alignment pads** (where `ndspy` writes `0xFF` instead of `0x00`):
- `0x1BA8C4..0x1BAA00` (316 B, ARM9 → ARM7)
- `0x1E1924..0x1E1A00` (220 B, ARM7 → FNT)
- `0x1E32E1..0x1E3400` (287 B, FNT → FAT)
- `0x1E43D0..0x1E4400` (48 B, FAT → ICON)
- `0x1E4C40..0x1E4E00` (448 B, ICON → NitroFS)

Zeroing those 5 alignment pads produces a **100% byte-identical** 64 MiB ROM, implemented in `tools/ndsrom.py` and verified by `tests/test_identity.py`.

## `arm9.bin` internal memory map (**verified**)

`moduleParams` (at `arm9+0xB00`, pointed to by `arm9PostData` `2106c0de 000b0000 00000000`):
- `autoloadListStart = 0x021B68A0`, `autoloadListEnd = 0x021B68B8` (2 autoload entries: ITCM `0x01FF8000` len `0x320`, DTCM `0x027C0000` len `0x60`)
- `autoloadStart = 0x021B6520`, `staticBssStart = 0x021B6520`, `staticBssEnd = 0x02375880`
- `compStaticEnd = 0x00000000` (not BLZ-compressed)

| ARM9 file offset | RAM address | Size | Contents |
|---|---|---:|---|
| `0x000000 .. 0x091FFF` | `0x02000000 .. 0x02091FFF` | ~598 KB | ARM9 executable code + literal pools |
| `0x092000 .. 0x09DAD3` | `0x02092000 .. 0x0209DAD3` | ~47 KB | Lookup / gradient / math data |
| `0x09DAD4 .. 0x0C3313` | `0x0209DAD4 .. 0x020C3313` | ~154 KB | 986 OBJ sprite OAM descriptors (pointed to by `0x184C74`) |
| `0x0C3314 .. 0x0E7C5B` | `0x020C3314 .. 0x020E7C5B` | ~150 KB | Embedded 4bpp/8bpp BG tiles, palettes, tilemaps, 8×8 ASCII tileset (`0x0C3654`), math tables |
| `0x0E7C5C .. 0x0E7FB3` | `0x020E7C5C .. 0x020E7FB3` | 856 B | Font 2 halfwidth 6×12 1bpp ASCII font (95 glyphs) |
| `0x0E7FB4 .. 0x0E8233` | `0x020E7FB4 .. 0x020E8233` | 640 B | ASCII→SJIS (`0x0E7FF4`) and JIS→UTF-16 (`0x0E80B8`) conversion tables |
| `0x0ECA7C .. 0x14D077` | `0x020ECA7C .. 0x0214D077` | 394,748 B | Event script archive (`EveScr0509041100`) |
| `0x14D078 .. 0x184C73` | `0x0214D078 .. 0x02184C73` | 228,348 B | **Font 1 string pool** (6,764 unique strings, 0 uncovered bytes) |
| `0x184C74 .. 0x185BDB` | `0x02184C74 .. 0x02185BDB` | 3,944 B | 986 OBJ sprite descriptor pointers |
| `0x185BDC .. 0x18B327` | `0x02185BDC .. 0x0218B327` | ~22 KB | OBJ 16-color BGR555 palettes |
| `0x18B328 .. 0x18B41B` | `0x0218B328 .. 0x0218B41B` | 244 B | `tbl_23` (14 boot lucky color/char ptrs + 9 SJIS ID strings) |
| `0x18B66C .. 0x18B893` | `0x0218B66C .. 0x0218B893` | 552 B | OAM size table (`0x18B66C`) + `tbl_122` (122 Font 1 string ptrs at `0x18B6AC`) |
| `0x18BA68 .. 0x191C6B` | `0x0218BA68 .. 0x02191C6B` | 25,092 B | **`tbl_6273` main Font 1 string pointer table** (6,273 ptrs) |
| `0x191C6C .. 0x19F203` | `0x02191C6C .. 0x0219F203` | ~55 KB | `.bgd` path tables, card/shop/menu/map structs (containing 270+ Font 1 string ptrs) |
| `0x19F204 .. 0x1A1867` | `0x0219F204 .. 0x021A1867` | 9,828 B | **Font 2 fullwidth 12×12 1bpp font** (546 glyphs × 18 B) |
| `0x1A1868 .. 0x1AE48B` | `0x021A1868 .. 0x021AE48B` | ~52 KB | Wireless UI 4bpp buttons/sprites, **Font 2 string pool** (`0x1A257C..0x1A3090`, 155 strings), 3 SJIS wireless strings (`0x1AA114`, `0x1AA36C`, `0x1AA38C`), `SWF_DATA.R00` 901-entry index (`0x1AA3F8..0x1AC020`), `tbl_102` Font 2 ptrs (`0x1AC4EC..0x1AC684`) |
| `0x1AE48C .. 0x1AFBBB` | `0x021AE48C .. 0x021AFBBB` | ~6 KB | 175 `.SWF` filenames + pointer table (`0x1AF900`) |
| `0x1AFC00 .. 0x1B651F` | `0x021AFC00 .. 0x021B651F` | ~27 KB | Misc tables, debug Flash Player strings (`0x1B5CA0..0x1B5CE2`), fixed-point sin/cos tables |
| `0x1B6520 .. 0x1B68B7` | ITCM / DTCM | 920 B | Autoload payloads + 24 B autoload list (`0x1B68A0..0x1B68B8`) |

## NitroFS filesystem (**verified**)

Total **506 files**, **all uncompressed** (no LZ10/LZ11 compression anywhere in NitroFS or ARM9!):

| Path | Files | Total size | Format |
|---|---:|---:|---|
| `time.txt` | 1 | 15 B | Build timestamp (`05.09.04 12:46\0`) |
| `graph/*.bgd` | 502 | 18,633,328 B | Custom uncompressed 8bpp BG format (`<HHHH` header: `num_tiles, map_w, map_h, pal_colors` -> `num_tiles*64` 8bpp tiles -> `map_w*map_h*2` tilemap -> `pal_colors*2` BGR555 palette). **0/502 size mismatches.** |
| `graph/objrom.pcg` | 1 | 4,631,680 B | Raw uncompressed 4bpp OBJ tile ROM: 36,185 chunks of 128 B (`0x0000..0x8876` = 986 sprites `obj_000..985`; `0x8877..0x8D58` = 1,250 Font 1 glyphs). **0 unused chunks.** |
| `sound/sound_data.sdat` | 1 | 8,417,184 B | Standard Nitro SDAT (17 BGM SEQs, 12 SE SEQARCs, 33 short character voice STRMs; no voiced FMVs/songs). |
| `SWF_DATA/SWF_DATA.R00` | 1 | 26,605,286 B | Flat archive indexed by 901 `(offset, size)` pairs at ARM9 `0x1AA3F8..0x1AC020`: entries `0..725` are 726 linear 4bpp/8bpp 3D textures (20 B header + palette + pixel data); entries `726..900` are 175 custom Flash animation scripts (`000001.SWF .. TOKU_NOU08.SWF`). |

## Compression (**verified**)

**None.** Neither `arm9.bin`, nor any `.bgd`, nor `objrom.pcg`, nor `SWF_DATA.R00` uses Nitro LZ10/LZ11/BLZ/Huffman compression. Everything is stored uncompressed.

## Free space (**verified**)

1. **Main RAM arena for ARM9 hooks & relocated/expanded strings:**
   - `staticBssEnd` / `OS_InitArena` main-arena-lo = `0x02375880` (referenced at ARM9 `0x02000B10` and `0x02088F9C`).
   - Main arena hi = `0x023E0000` (referenced at ARM9 `0x020890C0`).
   - Total main arena size: **`0x02375880 .. 0x023E0000` = 436,096 bytes (~426 KiB)**.
   - Following `platform-nds.md`, we can add a resident autoload block at `0x02375880` (appending a 12-byte entry to `autoloadList`, updating `autoloadListEnd` at `0x02000B04`, and raising the arena-lo literal at `0x02088F9C`) to hold ASM hooks and any overflow text safely before heap allocation begins.
   - Note: must verify how much of the 426 KiB arena the game's runtime heap actually consumes (especially during SWF playback / battles) before claiming a large block.
2. **Cartridge / NitroFS space:**
   - The 64 MiB ROM has **~3.8 MiB of unused trailing `0xFF` padding** (and NDS ROMs can also expand to 128 MiB if ever needed, though 3.8 MiB is vastly more than needed for expanded `arm9.bin`, `objrom.pcg`, or `.bgd` files).
3. **In-place Font 1 pool (`0x14D078..0x184C74`):**
   - 228,348 bytes of existing Font 1 text space. With 2-letters-per-glyph digraphs (or relocating only overflow strings to a resident autoload block), almost all English strings will fit with minimal RAM footprint.
