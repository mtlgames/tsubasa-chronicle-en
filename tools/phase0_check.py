"""doctor.py: phase-0 check without shell substitution (harnesses run checks with no "$(...)" expansion)."""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMU = os.path.join(SCRIPTS, "emu.py").replace("\\", "/")
SMOKE = (f'python -X utf8 build.py && python -X utf8 "{EMU}" build/tsubasa_en.nds '
         "--out work/qa/smoke --route tools/routes/boot.txt --smoke")

sys.exit(subprocess.call([sys.executable, "-X", "utf8", os.path.join(SCRIPTS, "doctor.py"), ".",
                          "--guard", "--smoke", SMOKE], cwd=ROOT))
