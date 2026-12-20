"""Phase 7 Insert, fit, check tests: full English + 259 graphics ROM build, romdiff, NitroFS leaf diff,
hook branch-target check, and zero-reachable-Japanese verification."""
from __future__ import annotations

import struct
import subprocess
import sys
from pathlib import Path

import ndspy.rom
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import engine_hooks  # noqa: E402
import export_boxes  # noqa: E402
import font_en  # noqa: E402
import gfx  # noqa: E402
import groups  # noqa: E402
import insert  # noqa: E402
from skill import SCRIPTS  # noqa: E402

ROM = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"
pytestmark = pytest.mark.skipif(not ROM.is_file(), reason="retail dump missing")


@pytest.fixture(scope="module")
def orig_bytes():
    return ROM.read_bytes()


@pytest.fixture(scope="module")
def built_english(orig_bytes, tmp_path_factory):
    tmp = tmp_path_factory.mktemp("english_build")
    writes_path = tmp / "writes.txt"
    slots_path = tmp / "slots.tsv"
    built, stats = insert.build_rom(
        orig_bytes,
        marker=False,
        apply_gfx=True,
        writes_log_path=writes_path,
        slots_log_path=slots_path,
    )
    return built, stats, writes_path, slots_path, tmp


def _allowed_arm9_ranges(orig_arm9: bytes, new_arm9_len: int) -> list[str]:
    """Build explicit inclusive hex ARM9 allowed ranges (hooks, pointers, pools, w4 gfx, autoload)."""
    ranges: list[tuple[int, int]] = []
    # 1. Fixed hook sites + dead BLZ flush stub + modparams + arena_hi literal
    for addr in engine_hooks.EXPECTED_ORIG:
        off = addr - engine_hooks.BASE
        ranges.append((off, off + 3))
    for entry in insert.load_all_scripts()["f2_wireless"]:  # reveal-count immediates (`mov r1, #cells`)
        for slot in groups.valid_slots(entry):
            ranges += [(off, off + 3) for off in engine_hooks.f2_reveal_sites(orig_arm9, slot)]
    flush_off =engine_hooks.ADDR_DEAD_BLZ_FLUSH - engine_hooks.BASE
    ranges.append((flush_off, flush_off + 47))
    mp_off = engine_hooks.ADDR_MODPARAMS - engine_hooks.BASE
    ranges.append((mp_off, mp_off + 7))
    ah_off = engine_hooks.ADDR_ARENA_HI_LIT - engine_hooks.BASE
    ranges.append((ah_off, ah_off + 3))
    # 2. String pools (F1, F2 excluding F2_NON_TEXT & wireless binary structs, SJIS live strings)
    ranges.append((insert.F1_POOL_LO, insert.F1_POOL_HI - 1))
    ranges.append((insert.F2_POOL_LO, 0x1A27F4 - 1))
    ranges.append((0x1A283C, insert.F2_NON_TEXT[0] - 1))
    ranges.append((insert.F2_NON_TEXT[1], insert.F2_POOL_HI - 1))
    for off in (0x1AA114, 0x1AA36C, 0x1AA38C, 0x1B5CA0, 0x1B5CD8):
        orig_len = insert._measure_orig_len(orig_arm9, "sjis", off)
        ranges.append((off, off + orig_len - 1))
    # 3. Valid pointer slots (code literal pools, pointer tables, struct tables)
    scripts = insert.load_all_scripts()
    for bank, entries in scripts.items():
        for e in entries:
            if groups.classify_entry(bank, e) is None:
                continue
            for slot_off in groups.valid_slots(e):
                ranges.append((slot_off, slot_off + 3))
    # 4. w4 raw 4bpp graphics blocks in arm9
    for u in gfx.units().values():
        if u["kind"] == "w4":
            off, size, _ = gfx.w4_ref(u["ref"])
            ranges.append((off, off + size - 1))
    # 5. Appended 3rd NitroSDK autoload block + updated autoload list (starts at orig_list_start 0x1B68A0)
    ranges.append((0x1B68A0, new_arm9_len - 1))

    # Merge adjacent/overlapping ranges for a compact romdiff CLI
    merged: list[list[int]] = []
    for lo, hi in sorted(ranges):
        if merged and lo <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return [f"{lo:X}-{hi:X}" if lo != hi else f"{lo:X}" for lo, hi in merged]


def test_english_rom_build_romdiff_and_allowed_ranges(orig_bytes, built_english):
    built, stats, writes_path, slots_path, tmp = built_english
    assert len(built) == len(orig_bytes)
    assert stats["f1_inserted"] == 5648
    assert stats["f2_inserted"] == 155
    assert stats["sjis_inserted"] == 5
    assert stats["gfx_applied"] == 259
    assert stats["total_f1_glyphs"] <= 1250 + engine_hooks.EXT_CHUNK_COUNT
    assert stats["f2_digraphs_allocated"] <= 0x1000 - 0x0222
    assert stats["resident_end"] <= engine_hooks.MAIN_ARENA_HI

    orig_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    built_rom = ndspy.rom.NintendoDSRom(built)
    orig_a9 = tmp / "orig_arm9.bin"
    built_a9 = tmp / "built_arm9.bin"
    orig_a9.write_bytes(bytes(orig_rom.arm9))
    built_a9.write_bytes(bytes(built_rom.arm9))

    # 1. romdiff --writes: every modified byte accounted for with exact expected original bytes, 0 overlaps
    rc = subprocess.call(
        [sys.executable, "-X", "utf8", str(ROOT / "tools/romdiff.py"),
         str(orig_a9), str(built_a9), "--writes", str(writes_path)],
        cwd=ROOT,
    )
    assert rc == 0

    # 2. romdiff with explicit allowed ARM9 ranges (without --writes): 0 writes outside allowed regions
    allowed = _allowed_arm9_ranges(bytes(orig_rom.arm9), len(built_rom.arm9))
    rc2 = subprocess.call(
        [sys.executable, "-X", "utf8", str(ROOT / "tools/romdiff.py"),
         str(orig_a9), str(built_a9), *allowed],
        cwd=ROOT,
    )
    assert rc2 == 0

    # 3. False-positive slots & non-text data untouched
    for bad_slot in groups.BAD_SLOTS:
        assert built_rom.arm9[bad_slot:bad_slot + 4] == orig_rom.arm9[bad_slot:bad_slot + 4]
    assert built_rom.arm9[0x1A27F4:0x1A283C] == orig_rom.arm9[0x1A27F4:0x1A283C]
    assert built_rom.arm9[0x1A2DB4:0x1A2F94] == orig_rom.arm9[0x1A2DB4:0x1A2F94]
    assert "Tsubasa Chronicle\nARIKA".encode("utf-16-le") in built_rom.iconBanner


def test_nitrofs_leaf_diff(orig_bytes, built_english):
    built, _, _, _, _ = built_english
    orig_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    built_rom = ndspy.rom.NintendoDSRom(built)

    assert len(orig_rom.files) == len(built_rom.files)
    expected_changed = {"graph/objrom.pcg", "SWF_DATA/SWF_DATA.R00"}
    for u in gfx.units().values():
        if u["kind"] == "bgd":
            expected_changed.add(u["ref"])

    actual_changed = set()
    for fid in range(len(orig_rom.files)):
        if bytes(built_rom.files[fid]) != bytes(orig_rom.files[fid]):
            name = orig_rom.filenames.filenameOf(fid)
            actual_changed.add(name)
            if name.endswith(".bgd"):
                tiles, mw, mh, tmap, pal, _ = gfx.bgd_decode(bytes(built_rom.files[fid]))
                assert len(tiles) <= 1024, f"{name}: {len(tiles)} tiles > 1024"
                assert len(tmap) == mw * mh
    assert actual_changed == expected_changed, (actual_changed - expected_changed, expected_changed - actual_changed)


def test_code_hooks_no_swallowed_branches(orig_bytes):
    orig_arm9 = bytes(ndspy.rom.NintendoDSRom(orig_bytes).arm9)
    for addr in engine_hooks.EXPECTED_ORIG:
        engine_hooks.verify_no_swallowed_branch(orig_arm9, addr, 4)
    # 0x0200091C..0x020009B4 is the entire dead MIi_UncompressBackward body (skipped by `cmp r0,#0; beq 0x20009B4`
    # at 0x02000914 when compStaticEnd == 0); verify no external branch jumps into it.
    engine_hooks.verify_no_swallowed_branch(orig_arm9, 0x0200091C, 0x98)


def test_zero_reachable_japanese_in_built_rom(orig_bytes, built_english):
    built, stats, _, slots_path, _ = built_english
    built_rom = ndspy.rom.NintendoDSRom(built)
    arm9 = bytes(built_rom.arm9)

    # Locate the resident autoload block payload inside arm9.bin (starts at 0x1B68A0 -> mapped to RESIDENT_BASE)
    payload_off = 0x1B68A0
    max_f1_glyph = font_en.DIGRAPH_BASE + stats["digraphs_allocated"] - 1
    max_f2_glyph = 0x0222 + stats["f2_digraphs_allocated"] - 1

    def read_ram(addr: int, length: int) -> bytes:
        if engine_hooks.BASE <= addr < engine_hooks.BASE + len(arm9):
            off = addr - engine_hooks.BASE
            return arm9[off:off + length]
        if engine_hooks.RESIDENT_BASE <= addr < stats["resident_end"]:
            off = payload_off + (addr - engine_hooks.RESIDENT_BASE)
            return arm9[off:off + length]
        raise AssertionError(f"Address 0x{addr:08X} outside ARM9 and resident autoload block")

    f1_ctrl_args = {c: n for _, (c, n) in font_en.CTRL_CODES.items()}
    checked = 0
    for line in slots_path.read_text(encoding="utf-8").splitlines():
        slot_hex, addr_hex, eid = line.split("\t")
        slot_off = int(slot_hex, 16)
        ram_addr = int(addr_hex, 16)
        actual_ptr = struct.unpack_from("<I", arm9, slot_off)[0]
        assert actual_ptr == ram_addr, f"Slot 0x{slot_off:06X} mismatch"
        checked += 1

        if eid.startswith("f1_"):
            raw = read_ram(ram_addr, 2048)
            j = 0
            while True:
                v = struct.unpack_from("<H", raw, j)[0]
                j += 2
                if v == 0xFFFF:
                    break
                if v >= 0x8000:
                    assert v in f1_ctrl_args, f"{eid}: unknown control code 0x{v:04X}"
                    j += f1_ctrl_args[v] * 2
                else:
                    # Must be 0..0x0B (space/digits/slash), 0x0C..0x7F (EN single), or 0x80..max_f1_glyph (EN digraph)
                    assert v <= max_f1_glyph, f"{eid}: leftover JP glyph 0x{v:04X} > 0x{max_f1_glyph:04X}"
        elif eid.startswith("f2_"):
            raw = read_ram(ram_addr, 256)
            j = 0
            while True:
                v = struct.unpack_from("<H", raw, j)[0]
                j += 2
                if v in (0xFFFF, 0xFF9D):
                    break
                assert 0x0222 <= v <= max_f2_glyph, f"{eid}: non-EN Font 2 glyph 0x{v:04X}"
        elif eid.startswith("sjis_"):
            raw = read_ram(ram_addr, 256)
            assert raw[0:2] == b"\x7F\x00", f"{eid}: SJIS string missing 0x7F 0x00 English tag"
            j = 2
            while True:
                v = struct.unpack_from("<H", raw, j)[0]
                j += 2
                if v == 0xFFFF:
                    break
                assert 0x0222 <= v <= max_f2_glyph, f"{eid}: non-EN tagged SJIS glyph 0x{v:04X}"

    assert checked == stats["repointed_slots"] == 5850


def test_ending_line_exact_14_glyphs():
    """0x02062E9C draws f1_15B924 for 0..13 (cmp r0, #0x0E) without checking 0xFFFF."""
    scripts = insert.load_all_scripts()
    entry = next(e for e in scripts["f1_literals"] if e["id"] == "f1_15B924")
    raw = font_en.DigraphAllocator().encode_f1(entry["en"])
    assert len(raw) // 2 - 1 == 14, f"f1_15B924 encodes to {len(raw)//2 - 1} glyphs, expected 14"


def test_relocated_strings_leave_no_reader_behind(orig_bytes, built_english):
    """Every 4-aligned word in orig_arm9 code and data tables pointing into the relocated text pools
    must be repointed in slots.tsv, in groups.BAD_SLOTS (or known u16 data pair), or an excluded entry."""
    _, _, _, slots_path, _ = built_english
    orig_arm9 = bytes(ndspy.rom.NintendoDSRom(orig_bytes).arm9)
    BASE = engine_hooks.BASE

    repointed_slots = {int(line.split("\t")[0], 16) for line in slots_path.read_text(encoding="utf-8").splitlines()}
    scripts = insert.load_all_scripts()
    excluded_ptrs = {
        int(e["ptr"], 16)
        for b, es in scripts.items()
        for e in es
        if groups.classify_entry(b, e) is None and groups.valid_slots(e)
    }
    # Non-pointer u16 table pair (400, 536) == 0x02180190 in battle/effect struct data (same pair as BAD_SLOT 0x198C98)
    non_ptr_data = set(groups.BAD_SLOTS) | {0x1AFEDC}
    sjis_live = {BASE + o for o in (0x1AA114, 0x1AA36C, 0x1AA38C, 0x1B5CA0, 0x1B5CD8)}

    def in_relocated_pool(w: int) -> bool:
        if w & 1:
            return False  # F1/F2 strings are 2-byte aligned u16 arrays
        if BASE + insert.F1_POOL_LO <= w < BASE + insert.F1_POOL_HI:
            return True
        if BASE + insert.F2_POOL_LO <= w < BASE + insert.F2_POOL_HI:
            if BASE + 0x1A27F4 <= w < BASE + 0x1A283C:
                return False
            if BASE + insert.F2_NON_TEXT[0] <= w < BASE + insert.F2_NON_TEXT[1]:
                return False
            return True
        return w in sjis_live

    missed = []
    for lo, hi in ((0, 0x9DAD4), (0x184C74, len(orig_arm9))):
        for off in range(lo, hi - 3, 4):
            if insert.F2_POOL_LO <= off < insert.F2_POOL_HI:
                continue
            w = struct.unpack_from("<I", orig_arm9, off)[0]
            if in_relocated_pool(w) and off not in repointed_slots and off not in non_ptr_data and w not in excluded_ptrs:
                missed.append((f"0x{off:06X}", f"0x{w:08X}"))
    assert not missed, f"Un-repointed ARM9 readers into relocated text pools: {missed[:10]}"


def test_boxes_width_gate_on_english(tmp_path):
    tsv = tmp_path / "boxes_text.tsv"
    rows = export_boxes.export_rows()
    tsv.write_text("\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8", newline="\n")
    rc = subprocess.call(
        [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "boxes.py"),
         str(tsv), str(ROOT / "docs/boxes.tsv"), "--root", str(ROOT)],
        cwd=ROOT,
    )
    assert rc == 0
