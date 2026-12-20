"""Phase 5 engine, font, hooks, marker build, and width-gate tests."""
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
import groups  # noqa: E402
import insert  # noqa: E402
from skill import SCRIPTS  # noqa: E402

ROM = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"
pytestmark = pytest.mark.skipif(not ROM.is_file(), reason="retail dump missing")


@pytest.fixture(scope="module")
def orig_bytes():
    return ROM.read_bytes()


def test_font1_glyphs_and_digraph_encoder():
    # Every single printable ASCII + extras renders to a 128-byte 4bpp sprite with outline+gradient
    for ch in font_en.SINGLE_CHARS:
        tile = font_en.render_single(ch)
        assert len(tile) == 128
        if ch != " ":
            nibbles = {b & 0xF for b in tile} | {(b >> 4) & 0xF for b in tile}
            assert font_en.OUTLINE_IDX in nibbles
            assert any(n >= 9 for n in nibbles)

    # Digraphs pack two chars into 1 glyph, odd tail uses single-char ID (0x000C..0x007F)
    alloc = font_en.DigraphAllocator()
    raw = alloc.encode_f1("Syaoran{nl}Sakura!{end}")
    vals = struct.unpack(f"<{len(raw)//2}H", raw)
    # "Syaoran" = "Sy","ao","ra" (3 digraphs >= 0x80) + "n" (single 0x0C..0x7F)
    assert all(v >= font_en.DIGRAPH_BASE for v in vals[:3])
    assert font_en.SINGLE_BASE <= vals[3] <= 0x007F
    assert vals[4] == 0x80E0  # {nl}
    assert vals[-1] == 0xFFFF


def test_marker_rom_build_romdiff_and_exclusions(orig_bytes, tmp_path):
    writes_path = tmp_path / "writes.txt"
    slots_path = tmp_path / "slots.tsv"
    built, stats = insert.build_rom(
        orig_bytes, marker=True, writes_log_path=writes_path, slots_log_path=slots_path
    )
    assert len(built) == len(orig_bytes)
    assert stats["f1_inserted"] >= 5600
    assert stats["f2_inserted"] == 155
    assert stats["sjis_inserted"] == 5
    assert stats["resident_end"] <= engine_hooks.MAIN_ARENA_HI

    orig_rom = ndspy.rom.NintendoDSRom(orig_bytes)
    built_rom = ndspy.rom.NintendoDSRom(built)
    orig_a9 = tmp_path / "orig_arm9.bin"
    built_a9 = tmp_path / "built_arm9.bin"
    orig_a9.write_bytes(bytes(orig_rom.arm9))
    built_a9.write_bytes(bytes(built_rom.arm9))

    # romdiff --writes proves every modified byte in arm9 is accounted for with expected original bytes
    rc = subprocess.call(
        [sys.executable, "-X", "utf8", str(ROOT / "tools/romdiff.py"),
         str(orig_a9), str(built_a9), "--writes", str(writes_path)],
        cwd=ROOT,
    )
    assert rc == 0

    # False-positive pointer slots must be completely untouched
    for bad_slot in groups.BAD_SLOTS:
        assert built_rom.arm9[bad_slot:bad_slot + 4] == orig_rom.arm9[bad_slot:bad_slot + 4]

    # Non-text wireless structs at 0x1A27F4..0x1A283C and F2_NON_TEXT 0x1A2DB4..0x1A2F94 untouched
    assert built_rom.arm9[0x1A27F4:0x1A283C] == orig_rom.arm9[0x1A27F4:0x1A283C]
    assert built_rom.arm9[0x1A2DB4:0x1A2F94] == orig_rom.arm9[0x1A2DB4:0x1A2F94]

    # Banner updated to English
    assert "Tsubasa Chronicle\nARIKA".encode("utf-16-le") in built_rom.iconBanner


def test_stress_build_fits_resident_arena(orig_bytes):
    built, stats = insert.build_rom(orig_bytes, marker=True, stress=True)
    assert len(built) == len(orig_bytes)
    assert stats["resident_end"] <= engine_hooks.MAIN_ARENA_HI


def test_boxes_width_gate(tmp_path):
    tsv = tmp_path / "boxes_text.tsv"
    rows = export_boxes.export_rows()
    assert len(rows) > 5800
    tsv.write_text("\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8", newline="\n")
    rc = subprocess.call(
        [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "boxes.py"),
         str(tsv), str(ROOT / "docs/boxes.tsv"), "--root", str(ROOT)],
        cwd=ROOT,
    )
    assert rc == 0
