# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- SKILL.md Step 0 / doctor.py: doctor fails "instructions" on any `$SKILL` mention in AGENTS.md, even prose (`` `$SKILL` = the directory... ``); the template's own line 3 trips it. Write `$(python tools/skill.py)` everywhere.
- references/platform-nds.md / ndsrom.py: on NitroSDK 2.01 ROMs (e.g. Tsubasa Chronicle ATBJ), `ndsrom.save()` leaves `0xFF` in the 5 inter-section alignment gaps (after ARM9, ARM7, FNT, FAT, ICON) where the retail dump has `0x00`; zeroing those 5 gaps yields a byte-exact identity rebuild.
- references/emulator-qa.md / DeSmuME Lua: `memory.readword(a)` and `memory.readdword(a)` silently align `a` down to 2/4 bytes; read unaligned u16/u32 values byte-by-byte with `memory.readbyte`. Also, a runaway Lua loop in `desmume-headless` trips the Lua watchdog which calls unimplemented `frameadvance` and prints "Lua frame advance functions are not yet implemented for this platform".
- references/pipeline.md §Extract / tbl.py: when a font has two glyph IDs for the same character (Tsubasa Font 1 has 14 such groups), giving both the plain character makes `tbl.py` escape the non-canonical glyph as `[XX]`; for readable `jp` output map non-canonical glyphs to the same character plus U+FE00.. variation selectors (single-codepoint values only; multi-character table values can hijack digit pairs in `encode`).
- references/platform-nds.md / Font 2 drawers: Tsubasa's `draw_font2_idx` loop stops on any negative signed halfword, not only `FFFF`; check for alternate terminators (here `FF9D`) before trusting a `FFFF`-only scan.
