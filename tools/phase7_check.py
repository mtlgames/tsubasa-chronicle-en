"""phase7_check.py: Phase 7 (Insert, fit, check) done-when, one command.

1. batches.py lint: 0 problems (control codes, glossary, widths, lines per page, encodability, JP in EN).
2. export_boxes.py + boxes.py: width gate green across all 31 measured box groups.
3. gfx.py check: all 259 redrawn graphics units re-import cleanly with 0 problems and within OAM bounds.
4. pytest tests: identity, extract, engine/marker, gfx roundtrip, and full English build checks (romdiff --writes,
   romdiff explicit allowed ARM9 ranges, NitroFS leaf diff, hook branch-target audit, zero reachable Japanese,
   relocated-reader xref audit, ending_line 14-glyph guard).
5. build.py: build build/tsubasa_en.nds with English text + 259 graphics.
6. emu.py --smoke: cold-boot smoke test passes on build/tsubasa_en.nds.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402


def run(args):
    print("$", " ".join(map(str, args)), flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT).returncode


def main():
    steps = [
        ["tools/batches.py", "lint"],
        ["tools/export_boxes.py"],
        [os.path.join(SCRIPTS, "boxes.py"), "work/boxes_text.tsv", "docs/boxes.tsv", "--root", str(ROOT)],
        ["tools/gfx.py", "check"],
        ["-m", "pytest", "-q", "tests"],
        ["build.py", "--writes", "work/phase7_writes.txt", "--slots", "work/phase7_slots.tsv"],
        [os.path.join(SCRIPTS, "emu.py"), "build/tsubasa_en.nds",
         "--out", "work/qa/phase7_smoke", "--route", "tools/routes/boot.txt", "--smoke"],
    ]
    for step in steps:
        rc = run(step)
        if rc != 0:
            print("phase 7: FAIL")
            return rc
    print("phase 7: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
