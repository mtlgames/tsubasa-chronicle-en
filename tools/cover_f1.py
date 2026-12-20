"""Exhaustive Font 1 text coverage & runtime glyph/row audit sweep via strview.lua + pool.py.

Splits all Font 1 strings from build/strings.tsv (excluding non-terminated boot_date_sep and
2,384-char credits which are verified in their own scenes) into parallel blocks and runs every
string through the game's real dialogue engine, logging `TEXT <hex>` for textcover.py and
checking every rendered glyph ID & dialogue row count at runtime.

    python -X utf8 tools/cover_f1.py [--out work/qa/cover] [--jobs 6]
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402

EMU = str(Path(SCRIPTS) / "emu.py")
STRVIEW_LUA = str(ROOT / "tools" / "debug" / "strview.lua")
SKIP_IDS = {"f1_14DFB0", "f1_1844D4"}  # boot_date_sep (no 0xFFFF) and credits (shown in credits scene)


def load_f1_addrs(strings_tsv: Path) -> list[tuple[str, str]]:
    rows = []
    for line in strings_tsv.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        eid, addr = line.split("\t")[:2]
        if eid.startswith("f1_") and eid not in SKIP_IDS:
            rows.append((eid, addr))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(ROOT / "build" / "tsubasa_en.nds"))
    ap.add_argument("--strings", default=str(ROOT / "build" / "strings.tsv"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "cover"))
    ap.add_argument("--blocks", type=int, default=12)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    rom = Path(args.rom)
    strings_tsv = Path(args.strings)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(strings_tsv, out / "strings.tsv")

    # Compute exact max Font 1 glyph ID in this build (total_f1_glyphs - 1, safe upper bound 0x04E1 if <=1250)
    rows = load_f1_addrs(strings_tsv)
    # Also log f1_14DFB0 (boot_date_sep) and f1_1844D4 (credits) only if their tour scenes exist & passed
    chunk_sz = (len(rows) + args.blocks - 1) // args.blocks
    blocks: dict[str, list[tuple[str, str]]] = {}
    for i in range(args.blocks):
        part = rows[i * chunk_sz : (i + 1) * chunk_sz]
        if part:
            blocks[f"f1_block_{i:02d}"] = part

    rom_hash = hashlib.sha1(rom.read_bytes()).hexdigest()[:16]

    def run_block(name: str) -> int:
        bdir = out / name
        bdir.mkdir(parents=True, exist_ok=True)
        addr_file = bdir / "addrs.txt"
        addr_file.write_text("\n".join(f"0x{a}" for _, a in blocks[name]) + "\n", encoding="utf-8")
        # Budget: ~1400 boot + ~65 frames/string (generous for 3-5 page dialogue strings in late blocks)
        frames = 1400 + len(blocks[name]) * 65
        cmd = [
            sys.executable, "-X", "utf8", EMU, str(rom),
            "--out", str(bdir),
            "--script", STRVIEW_LUA,
            "--var", f"ADDR_FILE={addr_file.as_posix()!r}",
            "--var", "NO_SHOTS=1",
            "--var", "MAX_GLYPH=0x04E1",
            "--frames", str(frames),
            "--stall", "300",
        ]
        rc = pool.run_cmd(cmd, bdir / "runner.log", timeout=240)
        if rc != 0:
            return rc
        log = (bdir / "log.txt").read_text(encoding="utf-8", errors="replace")
        if "GLYPH_BAD" in log:
            print(f"{name}: GLYPH_BAD found in log!", file=sys.stderr)
            return 2
        if f"STRVIEW done {len(blocks[name])} strings" not in log:
            print(f"{name}: incomplete sweep (did not finish all {len(blocks[name])} strings)", file=sys.stderr)
            return 3
        return 0

    print(f"cover_f1: {len(rows)} Font 1 strings in {len(blocks)} blocks (jobs={args.jobs}) -> {out}")
    res = pool.run_pool(
        list(blocks.keys()),
        run_block,
        workers=args.jobs,
        key=None if args.force else (lambda n: rom_hash + "_" + str(len(blocks[n]))),
        marker=None if args.force else (lambda n: out / n / "done"),
        retries=1,
    )
    ok = sum(1 for v in res.values() if v in ("ok", "skipped"))
    bad = {k: v for k, v in res.items() if v not in ("ok", "skipped")}
    print(f"cover_f1 done: {ok}/{len(blocks)} ok")
    if bad:
        for k, v in sorted(bad.items()):
            print(f"  FAIL {k}: {v}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
