"""Phase-2 done-when check without shell substitution (harnesses run checks with no $SKILL expansion).

1. Ensures edited save fixtures exist in work/saves/ (generated from tools/debug/base_ch0.dsv).
2. Runs scene_states.py regen over all scenes in tools/debug/scenes.tsv + all work/saves/*.dsv.
3. Runs tools/debug/strview.py on a 3-string smoke slice (240..242) and verifies TEXT logs + shots.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

SAV_ROUTE = "320 -;8 t128,96;160 -;8 t128,96;260 -;8 t128,36;60 -;8 t128,84;200 -"


def main():
    # 1. Regenerate edited save fixtures from game-written base save
    rc = subprocess.call([sys.executable, "-X", "utf8", str(ROOT / "tools" / "debug" / "make_saves.py")], cwd=ROOT)
    if rc != 0:
        return rc

    # 2. Run scene_states.py regen for all scenes + edited saves
    scene_states = os.path.join(SCRIPTS, "scene_states.py")
    cmd = [
        sys.executable, "-X", "utf8", scene_states, "regen",
        "tools/debug/scenes.tsv",
        "--rom", "build/tsubasa_en.nds",
        "--warp", "tools/debug/warp.lua",
        "--out", "work/states",
        "--jobs", "6",
        "--var", "FAST=1",
        "--sav-cases", "work/saves/*.dsv",
        "--sav-route", SAV_ROUTE,
        "--sav-flag", "0x021B6E08=0x50",
    ]
    rc = subprocess.call(cmd, cwd=ROOT)
    if rc != 0:
        return rc

    # 3. Verify string viewer shows strings in the game's real dialogue box and logs TEXT lines
    sv_out = ROOT / "work" / "qa" / "strview_smoke"
    rc = subprocess.call([
        sys.executable, "-X", "utf8", str(ROOT / "tools" / "debug" / "strview.py"),
        "--rom", "build/tsubasa_en.nds",
        "--out", str(sv_out),
        "--start", "240", "--end", "242",
    ], cwd=ROOT)
    if rc != 0:
        return rc

    log_txt = (sv_out / "log.txt").read_text(encoding="utf-8", errors="replace")
    text_lines = [ln for ln in log_txt.splitlines() if ln.startswith("TEXT ")]
    shots = [sv_out / f"s0{i}_p1.png" for i in (240, 241, 242)]
    if len(text_lines) < 3 or not all(p.is_file() for p in shots):
        print(f"strview smoke failed: TEXT lines={len(text_lines)}, shots={[p.is_file() for p in shots]}",
              file=sys.stderr)
        return 1
    print(f"strview smoke ok: {len(text_lines)} TEXT entries, 3/3 shots in {sv_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
