"""Phase-5 done-when check without shell substitution (harnesses run checks with no $SKILL expansion).

1. Exports work/boxes_text.tsv and runs $SKILL/scripts/boxes.py against docs/boxes.tsv (width gate).
2. Runs unit tests in tests/test_engine_marker.py (font, hooks, romdiff --writes, stress build, width gate).
3. Builds work/qa/marker.nds and runs emu.py --smoke to verify the marker ROM boots cleanly.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402


def main():
    # 1. Export text groups and verify width gate (boxes.py)
    rc = subprocess.call([sys.executable, "-X", "utf8", str(ROOT / "tools/export_boxes.py")], cwd=ROOT)
    if rc != 0:
        return rc
    rc = subprocess.call(
        [sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "boxes.py"),
         "work/boxes_text.tsv", "docs/boxes.tsv", "--root", str(ROOT)],
        cwd=ROOT,
    )
    if rc != 0:
        return rc

    # 2. Run engine, hooks, marker build, romdiff, and stress tests
    rc = subprocess.call([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "tests/test_engine_marker.py"], cwd=ROOT)
    if rc != 0:
        return rc

    # 3. Build marker ROM and smoke-boot it in DeSmuME
    marker_rom = ROOT / "work/qa/marker.nds"
    rc = subprocess.call(
        [sys.executable, "-X", "utf8", str(ROOT / "build.py"), "--marker", "--out", str(marker_rom)],
        cwd=ROOT,
    )
    if rc != 0:
        return rc
    rc = subprocess.call(
        [sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "emu.py"),
         str(marker_rom), "--out", str(ROOT / "work/qa/phase5_smoke"),
         "--route", "tools/routes/boot.txt", "--smoke"],
        cwd=ROOT,
    )
    return rc


if __name__ == "__main__":
    sys.exit(main())
