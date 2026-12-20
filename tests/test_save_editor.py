"""Unit tests for tools/debug/save.py save-file layout and checksum."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save as save_mod  # noqa: E402

WORK_BASE = ROOT / "work" / "saves" / "base_ch0.dsv"


def _make_base(tmp_path: Path) -> Path:
    if WORK_BASE.is_file():
        return WORK_BASE
    buf = bytearray(0x2000)
    buf[save_mod.OFF_DECK:save_mod.OFF_DECK + 16 * 30] = b"\x01" * (16 * 30)
    buf[save_mod.OFF_BAG:save_mod.OFF_BAG + 200 * 30] = b"\xFF" * (200 * 30)
    save_mod.fix_checksum(buf)
    p = tmp_path / "base.dsv"
    p.write_bytes(bytes(buf))
    return p


def test_base_save_checksum_valid(tmp_path):
    base = _make_base(tmp_path)
    buf = base.read_bytes()
    assert len(buf) >= 0x2000
    assert buf[:4] == b"TBS\x00"
    assert buf[5] == 0
    assert buf[save_mod.OFF_TAIL] == 0x88
    assert buf[save_mod.OFF_CHECKSUM] == save_mod.calc_checksum(buf)


def test_save_editor_edits_and_rechecksums(tmp_path):
    base = _make_base(tmp_path)
    out = tmp_path / "edited.dsv"
    rc = save_mod.main([
        str(base), "-o", str(out),
        "--chapter", "8", "--gold", "9999", "--level", "50", "--hp", "500",
        "--all-items", "12", "--all-cards", "--fill-bag", "25", "--flag", "48=1",
    ])
    assert rc == 0
    buf = out.read_bytes()
    assert len(buf) == len(base.read_bytes())
    assert buf[:4] == b"TBS\x00"
    assert buf[save_mod.OFF_CHECKSUM] == save_mod.calc_checksum(buf)
    assert buf[save_mod.OFF_CHAPTER_B] == 8
    assert struct.unpack_from("<H", buf, save_mod.OFF_WORLD)[0] == 8
    assert struct.unpack_from("<H", buf, save_mod.OFF_GOLD)[0] == 9999
    assert buf[save_mod.OFF_LEVEL] == 50
    assert struct.unpack_from("<HH", buf, save_mod.OFF_HP_CUR) == (500, 500)
    assert buf[save_mod.OFF_FLAGS + 48] == 1
    assert buf[save_mod.OFF_ITEMS_ID + 17] == 17
    assert buf[save_mod.OFF_ITEMS_QTY + 17] == 12
    assert buf[save_mod.OFF_BAG + 24 * 30] != 0xFF
