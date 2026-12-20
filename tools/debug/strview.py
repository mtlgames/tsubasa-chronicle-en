"""String viewer driver for Tsubasa Chronicle (NDS).

Cold-boots into the game's real dialogue box via tools/debug/strview.lua, renders a range
of Font 1 strings (tbl_6273 IDs or explicit RAM addresses), logs `TEXT <hex>` for textcover.py,
and optionally builds a 2x zoomed dialogue-box contact sheet via $SKILL/scripts/sheet.py.

Examples:
  python -X utf8 tools/debug/strview.py --rom build/tsubasa_en.nds --out work/qa/strview --start 239 --end 250 --sheet
  python -X utf8 tools/debug/strview.py --rom build/tsubasa_en.nds --out work/qa/strview_boot --addrs 0x021575EC,0x02154298 --sheet
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(ROOT / "build" / "tsubasa_en.nds"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--start", type=int, default=239, help="First tbl_6273 index (0..6272)")
    ap.add_argument("--end", type=int, default=248, help="Last tbl_6273 index (inclusive)")
    ap.add_argument("--addrs", help="Comma-separated Font 1 RAM addresses instead of --start/--end")
    ap.add_argument("--frames", type=int, default=6000, help="Frame safety budget")
    ap.add_argument("--sheet", action="store_true", help="Build a 2x zoomed dialogue-box contact sheet")
    args = ap.parse_args(argv)

    emu_py = Path(SKILL) / "scripts" / "emu.py"
    sheet_py = Path(SKILL) / "scripts" / "sheet.py"
    lua = ROOT / "tools" / "debug" / "strview.lua"

    cmd = [
        sys.executable, "-X", "utf8", str(emu_py), args.rom,
        "--out", args.out,
        "--script", str(lua),
        "--frames", str(args.frames),
        "--smoke",
    ]
    if args.addrs:
        cmd += ["--var", f"ADDRS={args.addrs!r}"]
    else:
        cmd += ["--var", f"START_ID={args.start}", "--var", f"END_ID={args.end}"]

    rc = subprocess.call(cmd, cwd=ROOT)
    if rc != 0:
        return rc

    if args.sheet:
        # Dialogue box sits on top screen: x=0, y=136, w=256, h=56 (includes nameplate + full 4-line box)
        # Wait: choice boxes spill onto bottom screen y=192..270, so crop 0,132,256,144 or full top+upper bottom
        out_dir = Path(args.out)
        shots = sorted(out_dir.glob("s*_p*.png"))
        if shots:
            scmd = [
                sys.executable, "-X", "utf8", str(sheet_py),
                *[str(p) for p in shots],
                "--out", str(out_dir / "strview_sheet.png"),
                "--crop", "0,136,256,136", "--zoom", "2", "--cols", "2",
            ]
            rc = subprocess.call(scmd, cwd=ROOT)
    return rc


if __name__ == "__main__":
    sys.exit(main())
