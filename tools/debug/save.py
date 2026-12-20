"""Save editor for Tsubasa Chronicle (Japan) NDS (.dsv / raw 8 KiB EEPROM).

Always starts from a game-written base save (never zeros), applies requested edits,
and recomputes the 8-bit checksum at offset 0x04 (`sum(data[0x08:0x1B90]) & 0xFF`).

Examples:
  python -X utf8 tools/debug/save.py work/saves/base_ch0.dsv --inspect
  python -X utf8 tools/debug/save.py work/saves/base_ch0.dsv -o work/saves/ch5_hanshin.dsv --chapter 5 --gold 5000 --level 10 --hp 150 --flag 17=1 --flag 18=1
  python -X utf8 tools/debug/save.py work/saves/base_ch0.dsv -o work/saves/stress_max.dsv --chapter 8 --gold 9999 --level 99 --hp 999 --all-items 99 --all-cards --fill-bag 20
"""
import argparse
import struct
import sys
from pathlib import Path

SAVE_SIZE = 0x1B90
EEPROM_SIZE = 0x2000
MAGIC = b"TBS\x00"

OFF_MAGIC = 0x0000
OFF_CHECKSUM = 0x0004
OFF_VALID = 0x0005
OFF_CLEAR_CNT = 0x000A
OFF_CHAPTER_B = 0x000B
OFF_GOLD = 0x000C
OFF_WORLD = 0x0010
OFF_SUBAREA = 0x0012
OFF_DECK = 0x0016      # 16 * 30 B
OFF_BAG = 0x01F6       # 200 * 30 B
OFF_LEVEL = 0x1967
OFF_HP_CUR = 0x1968
OFF_HP_MAX = 0x196A
OFF_HP_BON = 0x196C
OFF_ITEMS_ID = 0x1992  # 18 B
OFF_ITEMS_QTY = 0x19A4 # 18 B
OFF_CARDS = 0x19B6     # 239 B
OFF_FLAGS = 0x1AA5     # 100 B
OFF_TAIL = 0x1B8F      # 0x88


def calc_checksum(buf: bytes) -> int:
    return sum(buf[8:SAVE_SIZE]) & 0xFF


def fix_checksum(buf: bytearray) -> None:
    buf[OFF_MAGIC:OFF_MAGIC + 4] = MAGIC
    buf[OFF_VALID] = 0x00
    buf[OFF_TAIL] = 0x88
    buf[OFF_CHECKSUM] = calc_checksum(buf)


def inspect_save(buf: bytes) -> str:
    magic = buf[OFF_MAGIC:OFF_MAGIC + 4]
    stored = buf[OFF_CHECKSUM]
    calc = calc_checksum(buf)
    valid = buf[OFF_VALID]
    clear_cnt = buf[OFF_CLEAR_CNT]
    ch_b = buf[OFF_CHAPTER_B]
    world = struct.unpack_from("<H", buf, OFF_WORLD)[0]
    gold = struct.unpack_from("<H", buf, OFF_GOLD)[0]
    level = buf[OFF_LEVEL]
    hp_cur, hp_max, hp_bon = struct.unpack_from("<HHH", buf, OFF_HP_CUR)
    deck_cnt = sum(1 for i in range(16) if buf[OFF_DECK + i * 30] != 0xFF)
    bag_cnt = sum(1 for i in range(200) if buf[OFF_BAG + i * 30] != 0xFF)
    items_cnt = sum(1 for i in range(18) if buf[OFF_ITEMS_QTY + i] > 0)
    cards_cnt = sum(1 for i in range(239) if buf[OFF_CARDS + i] > 0)
    flags_set = [i for i in range(100) if buf[OFF_FLAGS + i] != 0]
    ok = (magic == MAGIC and stored == calc and valid == 0)
    return (
        f"size={len(buf)} magic={magic!r} checksum=0x{stored:02X} (calc=0x{calc:02X}) valid_flag={valid} -> {'OK' if ok else 'INVALID'}\n"
        f"  world/MapScr={world} chapter_b={ch_b} clear_cnt={clear_cnt} gold={gold} level={level} HP={hp_cur}/{hp_max}(+{hp_bon})\n"
        f"  deck={deck_cnt}/16 bag={bag_cnt}/200 items={items_cnt}/18 card_flags={cards_cnt}/239 flags_set={flags_set[:20]}"
    )


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("base", help="Input game-written .dsv (or raw 8 KiB .sav)")
    ap.add_argument("-o", "--out", help="Output save path")
    ap.add_argument("--inspect", action="store_true", help="Print decoded save summary")
    ap.add_argument("--chapter", type=int, help="Set MapScr chapter/world (0..18)")
    ap.add_argument("--gold", type=int, help="Set gold (0..9999)")
    ap.add_argument("--level", type=int, help="Set player level (1..99)")
    ap.add_argument("--hp", type=int, help="Set current & max HP (1..999)")
    ap.add_argument("--clear-count", type=int, help="Set clear/NG+ counter")
    ap.add_argument("--all-items", type=int, metavar="QTY", help="Fill all 18 item slots with IDs 0..17 and QTY")
    ap.add_argument("--all-cards", action="store_true", help="Mark all 239 card catalog flags as obtained")
    ap.add_argument("--fill-bag", type=int, metavar="N", help="Copy N valid cards from deck into bag slots (stress test)")
    ap.add_argument("--flag", action="append", default=[], metavar="IDX=VAL", help="Set story flag IDX (0..99) to VAL")
    ap.add_argument("--all-flags-up-to", type=int, metavar="N", help="Set story flags 0..N to 1")
    args = ap.parse_args(argv)

    raw = Path(args.base).read_bytes()
    if len(raw) < SAVE_SIZE:
        sys.exit(f"save.py: {args.base} too small ({len(raw)} B < {SAVE_SIZE})")
    buf = bytearray(raw)

    if args.inspect and not args.out:
        print(inspect_save(buf))
        return 0

    if args.chapter is not None:
        if not (0 <= args.chapter <= 18):
            sys.exit(f"chapter must be 0..18, got {args.chapter}")
        buf[OFF_CHAPTER_B] = args.chapter
        struct.pack_into("<H", buf, OFF_WORLD, args.chapter)
    if args.gold is not None:
        struct.pack_into("<H", buf, OFF_GOLD, max(0, min(9999, args.gold)))
    if args.level is not None:
        buf[OFF_LEVEL] = max(1, min(99, args.level))
    if args.hp is not None:
        hp = max(1, min(999, args.hp))
        struct.pack_into("<HHH", buf, OFF_HP_CUR, hp, hp, 0)
    if args.clear_count is not None:
        buf[OFF_CLEAR_CNT] = max(0, min(255, args.clear_count))
    if args.all_items is not None:
        qty = max(0, min(99, args.all_items))
        for i in range(18):
            buf[OFF_ITEMS_ID + i] = i
            buf[OFF_ITEMS_QTY + i] = qty
    if args.all_cards:
        for i in range(239):
            buf[OFF_CARDS + i] = 1
    if args.fill_bag is not None:
        n = max(0, min(200, args.fill_bag))
        for i in range(n):
            src = OFF_DECK + (i % 16) * 30
            dst = OFF_BAG + i * 30
            buf[dst:dst + 30] = buf[src:src + 30]
    if args.all_flags_up_to is not None:
        for i in range(max(0, min(100, args.all_flags_up_to + 1))):
            buf[OFF_FLAGS + i] = 1
    for spec in args.flag:
        k, v = spec.split("=")
        idx, val = int(k, 0), int(v, 0)
        if not (0 <= idx < 100):
            sys.exit(f"flag index must be 0..99, got {idx}")
        buf[OFF_FLAGS + idx] = val & 0xFF

    fix_checksum(buf)
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_bytes(bytes(buf))
        print(f"Wrote {out_p} ({len(buf)} B)")
    print(inspect_save(buf))
    return 0


if __name__ == "__main__":
    sys.exit(main())
