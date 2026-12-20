"""Extract all Tsubasa Chronicle (NDS) text into script/*.json.

Sources (see docs/re/text.md):
  Font 1 (tbl/jp.tbl):       6,762 pointers in arm9 (main tbl_6273, tbl_122, tbl23[0..13],
                              110 code literal-pool slots, 270 structured-table slots).
  Font 2 (tbl/jp_f2.tbl):    156 string pointers (tbl_102, code literals, 3-slot table, 0x1AA3AC),
                              including two 0xFF9D-terminated strings.
  Shift-JIS (tbl/jp_sjis.tbl): 14 live CP932 strings (5 wireless/debug pointers + tbl23[14..22]).
  ASCII (tbl/ascii.tbl):     3 ASCII literals (Level, HP, debug message).

Usage:
  python -X utf8 tools/extract.py [--force] [--check]
`--force` rewrites script/*.json, keeping existing en/status fields per id.
`--check` verifies tables, extraction and roundtrip without writing.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from tbl import Table  # noqa: E402
import ndspy.rom  # noqa: E402

BASE = 0x02000000
ROM_PATH = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"

# Font 1 (u16 glyph indexes, LE; 0x8000.. control codes, all u16 args)
F1_CTRL_ARGS = {
    0x8000: 2, 0x8010: 2, 0x8020: 2, 0x8030: 0, 0x8031: 0,
    0x8040: 2, 0x8041: 0, 0x8050: 0, 0x8060: 6, 0x8061: 6,
    0x8070: 4, 0x8080: 2, 0x8081: 2, 0x8090: 2, 0x8091: 0,
    0x80A0: 0, 0x80A1: 0, 0x80B0: 0, 0x80B1: 0, 0x80C0: 0,
    0x80C1: 2, 0x80E0: 0, 0x80E1: 0, 0x80F0: 0,
}
F1_POOL_LO = 0x14D078
F1_POOL_HI = 0x184C74
F1_TBL6273 = (0x18BA68, 6273)
F1_TBL122 = (0x18B6AC, 122)
F1_TBL23 = (0x18B3C0, 14)
F1_STRUCT_LO = 0x194000
F1_STRUCT_HI = 0x19F203

F2_POOL_LO = 0x1A257C
F2_POOL_HI = 0x1A3090
F2_TBL102 = (0x1AC4EC, 102)
F2_EXTRA_TABLE = 0x1AA130  # 3 pointers: 0x1A25CC, 0x1A29B8, 0x1A2998
F2_EXTRA_STR = (0x74908, 0x1AA3AC)
F2_TERMINATORS = (0xFFFF, 0xFF9D)
F2_NON_TEXT = [(0x1A2DB4, 0x1A2F94)]  # data table inside the pool bounding range

SJIS_SLOTS = [
    (0x6E4D8, 0x1AA114),
    (0x7378C, 0x1AA36C),
    (0x73790, 0x1AA38C),
    (0x7C6F8, 0x1B5CA0),
    (0x7C700, 0x1B5CD8),
]
SJIS_TBL23 = (0x18B3C0 + 14 * 4, 9)  # slots 0x18B3F8..0x18B418 -> 0x18B32x..0x18B39x strings

ASCII_SLOTS = [
    (0x6A324, 0x1A256C),
    (0x6A328, 0x1A2574),
    (0x7C6FC, 0x1B5CBC),
]


def load_rom(rom_path=ROM_PATH):
    rom = ndspy.rom.NintendoDSRom.fromFile(str(rom_path))
    return bytes(rom.arm9)


def meas_f1(arm9, off):
    j = 0
    while off + j + 2 <= len(arm9):
        v = struct.unpack_from("<H", arm9, off + j)[0]
        j += 2
        if v == 0xFFFF:
            return j
        if v >= 0x8000:
            if v not in F1_CTRL_ARGS:
                return None
            j += F1_CTRL_ARGS[v]
        elif v > 0x04E1:
            return None
        if j > 4000:
            return None
    return None


def meas_f2(arm9, off):
    j = 0
    while off + j + 2 <= len(arm9):
        v = struct.unpack_from("<H", arm9, off + j)[0]
        j += 2
        if v >= 0x8000:
            return (j, v) if v in F2_TERMINATORS else None
        if v > 0x0230:
            return None
        if j > 1200:
            return None
    return None


def meas_cstr(arm9, off, maxlen=400):
    end = arm9.find(b"\x00", off, off + maxlen)
    if end < 0:
        return None
    return end - off + 1


def f1_slots(arm9):
    """dict target_off -> list of (slot_off, source_label)."""
    slots = []
    for off in range(0, 0x92000, 4):
        slots.append((off, "code:%06X" % off))
    base, n = F1_TBL6273
    for i in range(n):
        slots.append((base + i * 4, "main:%d" % i))
    base, n = F1_TBL122
    for i in range(n):
        slots.append((base + i * 4, "tbl122:%d" % i))
    base, n = F1_TBL23
    for i in range(n):
        slots.append((base + i * 4, "lucky:%d" % i))
    for off in range(F1_STRUCT_LO, F1_STRUCT_HI, 4):
        slots.append((off, "struct:%06X" % off))
    hits = {}
    for off, label in slots:
        w = struct.unpack_from("<I", arm9, off)[0]
        if (w & 1) or not (BASE + F1_POOL_LO <= w < BASE + F1_POOL_HI):
            continue
        t = w - BASE
        ln = meas_f1(arm9, t)
        if ln is None:
            raise ValueError("F1 pointer at 0x%X -> 0x%X is not a valid string" % (off, t))
        hits.setdefault(t, []).append((off, label))
    # every slot whose word looks like a pool pointer must have been valid (conservative check below)
    return hits


def f2_slots(arm9):
    hits = {}
    base, n = F2_TBL102
    slots = [(base + i * 4, "tbl102:%d" % i) for i in range(n)]
    for i in range(3):
        slots.append((F2_EXTRA_TABLE + i * 4, "wtable:%d" % i))
    slots.append((F2_EXTRA_STR[0], "code:%06X" % F2_EXTRA_STR[0]))
    for off in range(0, 0x92000, 4):
        w = struct.unpack_from("<I", arm9, off)[0]
        if (w & 1) == 0 and BASE + F2_POOL_LO <= w < BASE + F2_POOL_HI:
            t = w - BASE
            if meas_f2(arm9, t) is not None:
                slots.append((off, "code:%06X" % off))
    for off, label in slots:
        w = struct.unpack_from("<I", arm9, off)[0]
        if (w & 1) or not (BASE + F2_POOL_LO <= w < BASE + F2_POOL_HI) and not (off == F2_EXTRA_STR[0] and w == BASE + F2_EXTRA_STR[1]):
            continue
        t = w - BASE
        m = meas_f2(arm9, t)
        if m is None:
            continue
        hits.setdefault(t, []).append((off, label))
    return hits


def sjis_slots(arm9):
    slots = list(SJIS_SLOTS)
    base, n = SJIS_TBL23
    for i in range(n):
        off = base + i * 4
        slots.append((off, struct.unpack_from("<I", arm9, off)[0] - BASE))
    hits = {}
    for off, t in slots:
        w = struct.unpack_from("<I", arm9, off)[0]
        assert w == BASE + t, "SJIS pointer slot 0x%X does not point to 0x%X" % (off, t)
        ln = meas_cstr(arm9, t)
        if ln is None:
            raise ValueError("SJIS pointer at 0x%X -> 0x%X invalid" % (off, t))
        hits.setdefault(t, []).append((off, "sjis:%06X" % off))
    return hits


def ascii_slots(arm9):
    hits = {}
    for off, t in ASCII_SLOTS:
        w = struct.unpack_from("<I", arm9, off)[0]
        assert w == BASE + t
        hits.setdefault(t, []).append((off, "ascii:%06X" % off))
    return hits


def decode_f1(arm9, off, table, ln):
    data = arm9[off:off + ln]
    text, used = table.decode(data, 0, length=len(data))
    assert used == len(data) and table.encode(text) == data, "Font1 roundtrip failed at 0x%X" % off
    return text


def decode_f2(arm9, off, table, ln):
    data = arm9[off:off + ln]
    text, used = table.decode(data, 0, length=len(data))
    assert used == len(data) and table.encode(text) == data, "Font2 roundtrip failed at 0x%X" % off
    return text


def decode_sjis(arm9, off, table, ln):
    data = arm9[off:off + ln]
    text, used = table.decode(data, 0, length=len(data))
    assert used == len(data) and table.encode(text) == data, "SJIS roundtrip failed at 0x%X" % off
    return text


def entries_for(hits, arm9, kind, decode_fn, table, prefix):
    out = {}
    for t, pairs in sorted(hits.items()):
        ln = decode_fn[1](arm9, t)
        text = decode_fn[0](arm9, t, table, ln)
        slots = sorted(off for off, _ in pairs)
        sources = [lab for _, lab in pairs]
        groups = []
        for lab in sources:
            g = lab.split(":")[0]
            if g not in groups:
                groups.append(g)
        if "main" in groups: primary = "f1_main"
        elif "tbl122" in groups: primary = "f1_secondary"
        elif "lucky" in groups: primary = "f1_lucky"
        elif "struct" in groups: primary = "f1_structs"
        elif "code" in groups: primary = "f1_literals"
        elif "tbl102" in groups or "wtable" in groups: primary = "f2_wireless"
        elif "sjis" in groups: primary = "sjis"
        elif "ascii" in groups: primary = "ascii"
        else: primary = prefix
        eid = "%s_%06X" % (prefix, t)
        out[eid] = {
            "id": eid,
            "ptr": "0x%08X" % (BASE + t),
            "slots": ["0x%06X" % s for s in slots],
            "sources": sources,
            "jp": text,
            "en": "",
            "status": "untranslated",
        }
    return out


DESCRIPTIONS = {
    "f1_main": ("Font 1 main dialogue/event/story table tbl_6273", "tbl/jp.tbl"),
    "f1_secondary": ("Font 1 secondary table tbl_122 (items, cards, names, menus)", "tbl/jp.tbl"),
    "f1_lucky": ("Font 1 boot screen lucky colors/characters (tbl23[0..13])", "tbl/jp.tbl"),
    "f1_literals": ("Font 1 hardcoded UI literals in ARM9 code literal pools", "tbl/jp.tbl"),
    "f1_structs": ("Font 1 strings in structured data tables (shops/cards/maps/etc.)", "tbl/jp.tbl"),
    "f2_wireless": ("Font 2 wireless/card-trade strings (u16 glyph indices)", "tbl/jp_f2.tbl"),
    "sjis": ("Shift-JIS (CP932) live wireless/debug strings", "tbl/jp_sjis.tbl"),
    "ascii": ("ASCII literals (already English / debug)", "tbl/ascii.tbl"),
}


def build_all():
    arm9 = load_rom()
    t1 = Table.load(ROOT / "tbl" / "jp.tbl")
    t2 = Table.load(ROOT / "tbl" / "jp_f2.tbl")
    ts = Table.load(ROOT / "tbl" / "jp_sjis.tbl")
    ta = Table.load(ROOT / "tbl" / "ascii.tbl")
    h1 = f1_slots(arm9)
    h2 = f2_slots(arm9)
    hs = sjis_slots(arm9)
    ha = ascii_slots(arm9)
    groups = {k: {} for k in DESCRIPTIONS}
    e1 = entries_for(h1, arm9, "f1", (lambda a, o, tb, l: decode_f1(a, o, tb, l), lambda a, t: meas_f1(a, t)), t1, "f1")
    # primary group of entry is decided in entries_for; redistribute
    for e in e1.values():
        src = e["sources"]
        if any(s.startswith("main:") for s in src): g = "f1_main"
        elif any(s.startswith("tbl122:") for s in src): g = "f1_secondary"
        elif any(s.startswith("lucky:") for s in src): g = "f1_lucky"
        elif any(s.startswith("struct:") for s in src): g = "f1_structs"
        else: g = "f1_literals"
        groups[g][e["id"]] = e
    e2 = entries_for(h2, arm9, "f2", (lambda a, o, tb, l: decode_f2(a, o, tb, l), lambda a, t: meas_f2(a, t)[0]), t2, "f2")
    groups["f2_wireless"].update(e2)
    es = entries_for(hs, arm9, "sjis", (lambda a, o, tb, l: decode_sjis(a, o, tb, l), lambda a, t: meas_cstr(a, t)), ts, "sjis")
    groups["sjis"].update(es)
    ea = entries_for(ha, arm9, "ascii", (lambda a, o, tb, l: ta.decode(a[o:o + l], 0, length=l)[0], lambda a, t: meas_cstr(a, t)), ta, "ascii")
    for e in ea.values():
        e["en"] = e["jp"]
        e["status"] = "keep"
    groups["ascii"].update(ea)
    return groups


def write_groups(groups, force=False):
    script = ROOT / "script"
    script.mkdir(exist_ok=True)
    wrote = 0
    for gname, (desc, table) in DESCRIPTIONS.items():
        path = script / (gname + ".json")
        old = {}
        if path.exists():
            if not force:
                print("skip existing", path)
                continue
            try:
                doc = json.loads(path.read_text(encoding="utf-8"))
                for e in doc.get("entries", []):
                    old[e["id"]] = e
            except Exception:
                pass
        entries = []
        for eid in sorted(groups[gname]):
            e = dict(groups[gname][eid])
            if eid in old:
                for k in ("en", "status", "speaker", "box", "max", "notes"):
                    if k in old[eid]:
                        e[k] = old[eid][k]
                for k in old[eid]:
                    if k not in e:
                        e[k] = old[eid][k]
            entries.append(e)
        doc = {"group": gname, "description": desc, "table": table, "entries": entries}
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        wrote += 1
    print("wrote", wrote, "script files")


def get_groups(groups, gname):
    return groups[gname]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    groups = build_all()
    for gname in DESCRIPTIONS:
        print("%-14s %5d entries" % (gname, len(groups[gname])))
    if args.check:
        return 0
    write_groups(groups, force=args.force)
    return 0


if __name__ == "__main__":
    sys.exit(main())
