"""Phase 4 Extract gate: table roundtrip for every string and full text-range coverage."""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import ndspy.rom  # noqa: E402
from tbl import Table  # noqa: E402

BASE = 0x02000000
ROM = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"

F1_CTRL = {
    0x8000: 2, 0x8010: 2, 0x8020: 2, 0x8030: 0, 0x8031: 0,
    0x8040: 2, 0x8041: 0, 0x8050: 0, 0x8060: 6, 0x8061: 6,
    0x8070: 4, 0x8080: 2, 0x8081: 2, 0x8090: 2, 0x8091: 0,
    0x80A0: 0, 0x80A1: 0, 0x80B0: 0, 0x80B1: 0, 0x80C0: 0,
    0x80C1: 2, 0x80E0: 0, 0x80E1: 0, 0x80F0: 0,
}
F1_LO, F1_HI = 0x14D078, 0x184C74
F2_LO, F2_HI = 0x1A257C, 0x1A3090
F2_NON_TEXT = (0x1A2DB4, 0x1A2F94)

def load_script():
    docs = {}
    for p in sorted((ROOT / "script").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        docs[p.stem] = d
    return docs

def meas_f1(arm9, off):
    j = 0
    while off + j + 2 <= len(arm9):
        v = struct.unpack_from("<H", arm9, off + j)[0]
        j += 2
        if v == 0xFFFF:
            return j
        if v >= 0x8000:
            assert v in F1_CTRL, "unknown F1 control 0x%X at 0x%X" % (v, off + j - 2)
            j += F1_CTRL[v]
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
            return j if v in (0xFFFF, 0xFF9D) else None
        if v > 0x0230:
            return None
        if j > 1200:
            return None
    return None

def meas_cstr(arm9, off, maxlen=400):
    end = arm9.find(b"\x00", off, off + maxlen)
    return None if end < 0 else end - off + 1

def main():
    rom = ndspy.rom.NintendoDSRom.fromFile(str(ROM))
    arm9 = bytes(rom.arm9)
    t1 = Table.load(ROOT / "tbl" / "jp.tbl")
    t2 = Table.load(ROOT / "tbl" / "jp_f2.tbl")
    ts = Table.load(ROOT / "tbl" / "jp_sjis.tbl")
    ta = Table.load(ROOT / "tbl" / "ascii.tbl")
    docs = load_script()
    expected_files = {"f1_main", "f1_secondary", "f1_lucky", "f1_literals", "f1_structs",
                      "f2_wireless", "sjis", "ascii"}
    assert set(docs) == expected_files, (set(docs), expected_files)
    # F1
    f1_entries = []
    for g in ["f1_main", "f1_secondary", "f1_lucky", "f1_literals", "f1_structs"]:
        f1_entries += docs[g]["entries"]
    assert len(f1_entries) == 6762, len(f1_entries)
    cov = bytearray(F1_HI - F1_LO)
    all_slots = {}
    seen_ids = set()
    for e in f1_entries:
        assert e["id"] not in seen_ids
        seen_ids.add(e["id"])
        t = int(e["ptr"], 16) - BASE
        assert F1_LO <= t < F1_HI, e["id"]
        ln = meas_f1(arm9, t)
        assert ln is not None, e["id"]
        data = arm9[t:t + ln]
        text, used = t1.decode(data, 0, length=len(data))
        assert used == len(data) and text == e["jp"], (e["id"], text, e["jp"])
        assert t1.encode(text) == data, e["id"]
        assert "[ " not in text
        assert "[" not in text and "]" not in text, (e["id"], text)
        for s in e["slots"]:
            o = int(s, 16)
            assert o not in all_slots, hex(o)
            assert struct.unpack_from("<I", arm9, o)[0] == BASE + t
            all_slots[o] = t
        end = t + ln
        cov_start, cov_end = t - F1_LO, end - F1_LO
        for k in range(cov_start, cov_end):
            cov[k] += 1
        if end % 4 == 2 and end + 2 <= F1_HI and arm9[end:end + 2] == b"\x00\x00":
            for k in range(cov_end, cov_end + 2):
                cov[k] += 1
        elif end + 2 <= F1_HI and end % 4 == 2 and arm9[end:end + 2] != b"\x00\x00":
            raise AssertionError("bad alignment pad after 0x%X: %r" % (t, arm9[end:end + 2]))
    # every byte covered (overlap is allowed: some pointers share a string suffix)
    bad = [i for i, c in enumerate(cov) if c == 0]
    assert not bad, "F1 pool coverage: %d bytes uncovered, first at 0x%X" % (len(bad), F1_LO + bad[0])
    # all slots in the verified ranges are represented
    ranges = [(0, 0x92000)]
    base = 0x18BA68; ranges.append((base, base + 6273 * 4))
    base = 0x18B6AC; ranges.append((base, base + 122 * 4))
    base = 0x18B3C0; ranges.append((base, base + 14 * 4))
    ranges.append((0x194000, 0x19F203))
    expected_slots = set()
    for lo, hi in ranges:
        for o in range(lo, hi, 4):
            w = struct.unpack_from("<I", arm9, o)[0]
            if (w & 1) == 0 and BASE + F1_LO <= w < BASE + F1_HI and meas_f1(arm9, w - BASE) is not None:
                expected_slots.add(o)
    assert set(all_slots) == expected_slots, (len(all_slots), len(expected_slots))
    # F2
    f2_entries = docs["f2_wireless"]["entries"]
    assert len(f2_entries) == 158, len(f2_entries)
    cov2 = bytearray(F2_HI - F2_LO)
    f2_targets = set()
    for e in f2_entries:
        t = int(e["ptr"], 16) - BASE
        ln = meas_f2(arm9, t)
        assert ln is not None, e["id"]
        data = arm9[t:t + ln]
        text, used = t2.decode(data, 0, length=len(data))
        assert used == len(data) and text == e["jp"], (e["id"], text, e["jp"])
        assert t2.encode(text) == data, e["id"]
        assert "[" not in text and "]" not in text, (e["id"], text)
        f2_targets.add(t)
        if F2_LO <= t < F2_HI:
            end = t + ln
            cov_start, cov_end = t - F2_LO, end - F2_LO
            for k in range(cov_start, cov_end):
                cov2[k] += 1
            if end % 4 == 2 and end + 2 <= F2_HI and arm9[end:end + 2] == b"\x00\x00":
                for k in range(cov_end, cov_end + 2):
                    cov2[k] += 1
    # coverage outside the documented data table and zero alignment padding
    bad2 = []
    for i, c in enumerate(cov2):
        off = F2_LO + i
        if c == 1:
            continue
        if F2_NON_TEXT[0] <= off < F2_NON_TEXT[1]:
            continue
        if c == 0 and arm9[off] == 0 and (off - F2_LO) % 2 == 0 and not (F2_NON_TEXT[0] <= off < F2_NON_TEXT[1]):
            # zero alignment pad between 2-byte aligned strings
            continue
        bad2.append((off, c, arm9[off]))
    assert not bad2, "F2 coverage gaps: %r" % bad2[:12]
    # F2 slot pointers all point to extracted strings
    base = 0x1AC4EC
    f2_slots = [base + i * 4 for i in range(102)] + [0x1AA130, 0x1AA134, 0x1AA138, 0x74908]
    for o in range(0, 0x92000, 4):
        w = struct.unpack_from("<I", arm9, o)[0]
        if (w & 1) == 0 and BASE + F2_LO <= w < BASE + F2_HI and meas_f2(arm9, w - BASE) is not None:
            f2_slots.append(o)
    for o in f2_slots:
        t = struct.unpack_from("<I", arm9, o)[0] - BASE
        assert t in f2_targets, "F2 slot 0x%X -> 0x%X not extracted" % (o, t)
    # SJIS
    sj = docs["sjis"]["entries"]
    assert len(sj) == 14, len(sj)
    sj_targets = set()
    for e in sj:
        t = int(e["ptr"], 16) - BASE
        ln = meas_cstr(arm9, t)
        assert ln is not None
        data = arm9[t:t + ln]
        text, used = ts.decode(data, 0, length=len(data))
        assert used == len(data) and text == e["jp"], (e["id"], text, e["jp"])
        assert ts.encode(text) == data, e["id"]
        sj_targets.add(t)
    expected_sj = {0x1AA114, 0x1AA36C, 0x1AA38C, 0x1B5CA0, 0x1B5CD8}
    for i in range(9):
        expected_sj.add(struct.unpack_from("<I", arm9, 0x18B3F8 + i * 4)[0] - BASE)
    assert sj_targets == expected_sj, (sj_targets ^ expected_sj)
    # ASCII
    asc = docs["ascii"]["entries"]
    assert len(asc) == 3
    for e in asc:
        t = int(e["ptr"], 16) - BASE
        ln = meas_cstr(arm9, t)
        data = arm9[t:t + ln]
        text, used = ta.decode(data, 0, length=len(data))
        assert used == len(data) and text == e["jp"], (e["id"], text, e["jp"])
        assert ta.encode(text) == data
    # tables map all F1 glyphs
    keys = set(t1.dec) | set(t1.ctrl)
    for g in range(0x4E2):
        key = struct.pack("<H", g)
        assert key in keys, "jp.tbl missing glyph 0x%04X" % g
    print("extract ok: 6762 F1, 158 F2, 14 SJIS, 3 ASCII; F1/F2 coverage complete; roundtrip exact")

def test_extract_roundtrip_and_coverage():
    main()


if __name__ == "__main__":
    main()
