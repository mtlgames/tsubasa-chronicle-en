"""build.py: build/tsubasa_en.nds from rom/ (checks the dump against rom.sha1 first).

Unpacks the retail ROM with ndspy and repacks it through tools/ndsrom.py (identity in Phase 3; insertion later).
"""
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
from check_rom import check  # noqa: E402
from ndsrom import save  # noqa: E402

ROM = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"
OUT = ROOT / "build" / "tsubasa_en.nds"


def main():
    check()
    orig = ROM.read_bytes()
    rom = ndspy.rom.NintendoDSRom(orig)
    out = save(rom, orig)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(out)
    print(f"built {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
