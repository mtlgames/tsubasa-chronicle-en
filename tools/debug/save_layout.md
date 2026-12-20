# Save file layout (`Tsubasa Chronicle (Japan)`, `ATBJ`)

All offsets below are **verified** from ARM9 disassembly (`0x02017CE0..0x02017EC8` load/verify, `0x0201E7E0..0x0201EA48` init, `0x020309AC..0x02030F54` write/checksum) and confirmed against a live game-written `.dsv` (`work/saves/base_ch0.dsv`, 8,314 bytes).

## Container format
- **Cartridge backup type:** `0x0D01` (64 Kbit EEPROM = `0x2000` / 8,192 bytes).
- **DeSmuME `.dsv`:** `0x2000` raw EEPROM bytes followed by the 122-byte DeSmuME footer (`|<--Snip above here...`).
- **Active save block:** bytes `0x0000 .. 0x1B8F` (`0x1B90` = 7,056 bytes), loaded 1:1 into ARM9 main RAM at `0x021BC6E0 .. 0x021BE26F`.

## Verification & checksum (at boot `0x02017D9C..0x02017EA8`)
1. Bytes `0x0000..0x0003` must equal `54 42 53 00` (`"TBS\0"`).
2. Byte `0x0004` must equal `sum(save[0x0008 : 0x1B90]) & 0xFF`.
3. Byte `0x0005` must equal `0x00`.
4. When valid, boot sets RAM `0x021B6AD0 = 0xFF` (enabling **Continue / つづきから** on the Title Screen).

## Field map

| Save offset | RAM address | Size | Type | Description |
|---|---|---:|---|---|
| `0x0000` | `0x021BC6E0` | 4 | ASCII | Magic `"TBS\0"` |
| `0x0004` | `0x021BC6E4` | 1 | `u8` | Checksum: `sum(save[0x08:0x1B90]) & 0xFF` |
| `0x0005` | `0x021BC6E5` | 1 | `u8` | Valid flag (must be `0x00`) |
| `0x0006` | `0x021BC6E6` | 4 | `u8[4]` | Reserved (`0xFF` initialized) |
| `0x000A` | `0x021BC6EA` | 1 | `u8` | Clear / NG+ counter (incremented after credits at `0x02019814`) |
| `0x000B` | `0x021BC6EB` | 1 | `u8` | Story chapter index |
| `0x000C` | `0x021BC6EC` | 2 | `u16` | Gold / money (capped at 9999 in UI) |
| `0x000E` | `0x021BC6EE` | 2 | `u16` | Reserved / sub-counter |
| `0x0010` | `0x021BC6F0` | 2 | `u16` | Current `MapScr` world/chapter ID (`0..18`, read at `0x0201219C`) |
| `0x0012` | `0x021BC6F2` | 2 | `u16` | Sub-area ID (`0x0207B390`) |
| `0x0014` | `0x021BC6F4` | 2 | `u16` | Init `0xFFFF` |
| `0x0016` | `0x021BC6F6` | 480 | `30B × 16` | Current deck (16 cards × 30 bytes; `byte[0] = 0xFF` means empty) |
| `0x01F6` | `0x021BC8D6` | 6000 | `30B × 200` | Card bag / inventory (200 cards × 30 bytes; `byte[0] = 0xFF` means empty) |
| `0x1966` | `0x021BE046` | 1 | `u8` | Deck/character mode flag |
| `0x1967` | `0x021BE047` | 1 | `u8` | Player Level (displayed at `0x02031110`) |
| `0x1968` | `0x021BE048` | 2 | `u16` | Current HP (displayed at `0x020310B0`) |
| `0x196A` | `0x021BE04A` | 2 | `u16` | Base Max HP (displayed at `0x02031084`) |
| `0x196C` | `0x021BE04C` | 2 | `u16` | Bonus Max HP (added to Base Max HP at `0x02031090`) |
| `0x1976` | `0x021BE056` | 8 | `s16[4]` | Area / world name display indices (`+0x76, +0x78, +0x7A, +0x7C` from `0x021BDFE0`) |
| `0x197E` | `0x021BE05E` | 1 | `u8` | Current map node count |
| `0x1992` | `0x021BE072` | 18 | `u8[18]` | Item inventory slot IDs (`0..17` / `0` = empty when qty 0) |
| `0x19A4` | `0x021BE084` | 18 | `u8[18]` | Item inventory slot quantities (0..99) |
| `0x19B6` | `0x021BE096` | 239 | `u8[239]` | Card catalog / shop stock / obtained card flags |
| `0x1AA5` | `0x021BE185` | 100 | `u8[100]` | Story / event progression flags (`flag[0..99]`) |
| `0x1B09` | `0x021BE1E9` | 67 | `u8[67]` | Map node visited states (`0xFF` init) |
| `0x1B4C` | `0x021BE22C` | 67 | `u8[67]` | Secondary map node states (`0x00` init) |
| `0x1B8F` | `0x021BE26F` | 1 | `u8` | End marker (`0x88`) |
