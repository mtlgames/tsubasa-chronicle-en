"""Generate standard and stress save fixtures in work/saves/.

If work/saves/base_ch0.dsv does not exist, cold-boots the ROM into the Camp Save menu
via tools/debug/warp.lua (SCENE='camp_save') so the base save is always written by the game itself.
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

SAVE_PY = ROOT / "tools" / "debug" / "save.py"
OUT = ROOT / "work" / "saves"
BASE = OUT / "base_ch0.dsv"


def ensure_base_save():
    if BASE.is_file() and BASE.stat().st_size >= 0x1B90:
        return
    OUT.mkdir(parents=True, exist_ok=True)
    tmp_dir = ROOT / "work" / "saves" / "_gen_base"
    emu_py = Path(SCRIPTS) / "emu.py"
    rom = ROOT / "build" / "tsubasa_en.nds"
    if not rom.is_file():
        rom = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"
    rc = subprocess.call([
        sys.executable, "-X", "utf8", str(emu_py), str(rom),
        "--out", str(tmp_dir),
        "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
        "--var", "SCENE='camp_save'",
        "--frames", "1450",
        "--smoke",
    ], cwd=ROOT)
    if rc != 0:
        sys.exit(rc)
    dsvs = list(tmp_dir.glob("*.dsv"))
    if not dsvs:
        sys.exit(f"make_saves.py: no .dsv produced in {tmp_dir}")
    shutil.copy2(dsvs[0], BASE)
    print(f"Captured game-written base save -> {BASE} ({BASE.stat().st_size} B)")


def run_save(*args):
    rc = subprocess.call([sys.executable, "-X", "utf8", str(SAVE_PY), str(BASE), *args], cwd=ROOT)
    if rc != 0:
        sys.exit(rc)


def main():
    ensure_base_save()
    run_save("-o", str(OUT / "ch5_hanshin.dsv"),
             "--chapter", "5", "--gold", "5000", "--level", "10", "--hp", "150",
             "--all-items", "5", "--flag", "17=1", "--flag", "18=1")
    run_save("-o", str(OUT / "ch15_jade.dsv"),
             "--chapter", "15", "--gold", "7500", "--level", "22", "--hp", "280",
             "--all-items", "10", "--all-cards", "--flag", "72=1", "--flag", "73=1")
    run_save("-o", str(OUT / "stress_max.dsv"),
             "--chapter", "8", "--gold", "9999", "--level", "99", "--hp", "999",
             "--all-items", "99", "--all-cards", "--fill-bag", "200",
             "--flag", "0=1", "--flag", "48=1", "--flag", "49=1")
    run_save("-o", str(OUT / "stress_min.dsv"),
             "--chapter", "0", "--gold", "0", "--level", "1", "--hp", "30",
             "--all-items", "1", "--flag", "0=1")
    run_save("-o", str(OUT / "stress_clear.dsv"),
             "--chapter", "18", "--clear-count", "1", "--gold", "9999", "--level", "99", "--hp", "999",
             "--all-items", "99", "--all-cards", "--fill-bag", "100", "--all-flags-up-to", "99")
    print(f"Generated 6 save fixtures in {OUT}")


if __name__ == "__main__":
    main()
