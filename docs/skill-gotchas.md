# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- SKILL.md Step 0 / doctor.py: doctor fails "instructions" on any `$SKILL` mention in AGENTS.md, even prose (`` `$SKILL` = the directory... ``); the template's own line 3 trips it. Write `$(python tools/skill.py)` everywhere.
- references/platform-nds.md / ndsrom.py: on NitroSDK 2.01 ROMs (e.g. Tsubasa Chronicle ATBJ), `ndsrom.save()` leaves `0xFF` in the 5 inter-section alignment gaps (after ARM9, ARM7, FNT, FAT, ICON) where the retail dump has `0x00`; zeroing those 5 gaps yields a byte-exact identity rebuild.
- references/emulator-qa.md / DeSmuME Lua: `memory.readword(a)` and `memory.readdword(a)` silently align `a` down to 2/4 bytes; read unaligned u16/u32 values byte-by-byte with `memory.readbyte`. Also, a runaway Lua loop in `desmume-headless` trips the Lua watchdog which calls unimplemented `frameadvance` and prints "Lua frame advance functions are not yet implemented for this platform".
