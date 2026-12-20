"""build.py: build/tsubasa_en.nds from rom/ (checks the dump against rom.sha1 first).

shortcut: phase 0 copies the dump; the identity repack (phase 3) and insertion (phase 7) replace this.
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))
from check_rom import check  # noqa: E402

ROM = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"
OUT = ROOT / "build" / "tsubasa_en.nds"


def main():
    check()
    OUT.parent.mkdir(exist_ok=True)
    shutil.copyfile(ROM, OUT)
    print(f"built {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
