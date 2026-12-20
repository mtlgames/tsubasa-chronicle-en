"""Exhaustive Font 2 (Wireless) text coverage sweep via cover_f2.lua under DeSmuME --debugger.

Boots into wireless_host with --debugger, hooks 0x02066B00 (Font 2 u16 drawer), and cycles all 155
f2_wireless + 3 live wireless sjis strings through the game's real Font 2 12x12 digraph renderer,
logging `TEXT <hex>` for textcover.py.

    python -X utf8 tools/cover_f2.py [--out work/qa/cover]
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

EMU = str(Path(SCRIPTS) / "emu.py")
WARP_LUA = str(ROOT / "tools" / "debug" / "warp.lua")
F2_LUA = str(ROOT / "tools" / "cover_f2.lua")
WAIVED_DEBUG_SJIS = {"sjis_1B5CA0", "sjis_1B5CD8"}  # unused debug Flash Player (0x0207C4F4)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(ROOT / "build" / "tsubasa_en.nds"))
    ap.add_argument("--strings", default=str(ROOT / "build" / "strings.tsv"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "cover"))
    args = ap.parse_args(argv)

    rom = Path(args.rom)
    strings_tsv = Path(args.strings)
    out = Path(args.out)
    bdir = out / "f2_wireless"
    bdir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(strings_tsv, out / "strings.tsv")

    pairs: list[str] = []
    for line in strings_tsv.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        eid, addr = line.split("\t")[:2]
        a = int(addr, 16)
        if eid.startswith("f2_"):
            pairs.append(f"{a:08X} {a:08X}")
        elif eid.startswith("sjis_") and eid not in WAIVED_DEBUG_SJIS:
            # 0x7F-tagged SJIS strings: header 7F 00, payload u16 digraphs at a + 2
            pairs.append(f"{a:08X} {a + 2:08X}")

    addr_file = out / "_f2_addrs.txt"
    addr_file.write_text("\n".join(pairs) + "\n", encoding="utf-8")
    print(f"cover_f2: {len(pairs)} Wireless Font 2/SJIS strings -> {bdir}")

    cmd = [
        sys.executable, "-X", "utf8", EMU, str(rom),
        "--debugger",
        "--out", str(bdir),
        "--script", WARP_LUA,
        "--script", F2_LUA,
        "--var", "SCENE='wireless_host'",
        "--var", f"F2_ADDR_FILE={addr_file.as_posix()!r}",
        "--frames", "1600",
        "--stall", "300",
    ]
    rc = subprocess.call(cmd, cwd=ROOT)
    if rc != 0:
        return rc
    log = (bdir / "log.txt").read_text(encoding="utf-8", errors="replace")
    if f"F2_COVER_DONE {len(pairs)} strings" not in log:
        print(f"cover_f2: did not finish all {len(pairs)} strings; check {bdir / 'log.txt'}", file=sys.stderr)
        return 1
    print(f"cover_f2: PASS ({len(pairs)}/{len(pairs)} strings drawn through 0x02066B00)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
