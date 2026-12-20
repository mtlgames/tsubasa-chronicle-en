"""tools/gfx.py round trip: writing every unit's own original render back changes no byte of the ROM files."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402


@pytest.mark.skipif(not (ROOT / "rom").exists(), reason="no ROM")
def test_roundtrip(tmp_path, monkeypatch):
    rom = gfx.load_rom()
    s = gfx.sources(rom)
    for name, u in gfx.units().items():
        gfx.render(rom, s, u).save(tmp_path / f"{name}.png")
    before = (bytes(rom.arm9), [bytes(f) for f in rom.files])
    monkeypatch.setattr(gfx, "EN", tmp_path)
    done, bad = gfx.apply(rom)
    assert not bad and len(done) == len(gfx.units())
    assert bytes(rom.arm9) == before[0]
    changed = [i for i, f in enumerate(rom.files) if bytes(f) != before[1][i]]
    assert changed == [], [rom.filenames.filenameOf(i) for i in changed]
