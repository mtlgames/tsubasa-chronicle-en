# Reverse-engineering notes

One file per subsystem (ROM layout, text engine, fonts, graphics). Every finding is marked with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - proven via disassembly, decoded known in-game string, 100% coverage scan, or pixel-exact render.
- **guess** - tentative design note or hypothesis; promote to verified before code depends on it.

Addresses are for the dump in `rom.sha1` (`Tsubasa Chronicle (Japan).nds`, `ATBJ`, 64 MiB) unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [rom.md](rom.md) | ROM header, NitroFS (506 uncompressed files), `arm9.bin` memory map, free space (`0x02375880..0x023E0000`), `ndsrom.py` alignment pads | verified |
| [text.md](text.md) | Font 1 & Font 2 encodings, all 24 dialogue control codes with exact arg counts, all pointer tables (0 uncovered bytes), Shift-JIS wireless strings, `EveScr050904` & `MapScr050828` | verified |
| [fonts.md](fonts.md) | Font 1 (`objrom.pcg` 16×16 4bpp OBJ, 1,250 glyphs), Font 2 (ARM9 12×12 + 6×12 1bpp), OAM/VRAM cache, Phase 5 engine spike notes | verified |
| [graphics.md](graphics.md) | Complete Phase-1 graphics-text survey across all 502 `.bgd`, all 986 `objrom.pcg` sprites, embedded ARM9 wireless UI, and all 713 `SWF_DATA.R00` textures | verified |
| [engine.md](engine.md) | Phase-5 English text engine (Font 1/Font 2 digraphs, extended VRAM cache, `+7px` advance, resident autoload above `arm7.bin` at `0x023A8000`, non-text exclusions, box measurements) | verified |
