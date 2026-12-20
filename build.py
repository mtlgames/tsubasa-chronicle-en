"""build.py: build/tsubasa_en.nds from rom/ (checks the dump against rom.sha1 first).

Modes:
  python -X utf8 build.py                         identity repack when script/ has no English yet; else English build
  python -X utf8 build.py --identity              force byte-identical repack (Phase 3 check)
  python -X utf8 build.py --marker [--stress]     build Phase 5 marker ROM (all strings replaced with [id] markers)
  python -X utf8 build.py --override ID=TEXT ...  override individual string IDs (e.g. torture line / pixel rulers)
  python -X utf8 build.py --out PATH              custom output ROM path (default: build/tsubasa_en.nds)
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import ndspy.rom

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from check_rom import check  # noqa: E402
import insert  # noqa: E402
from ndsrom import save  # noqa: E402

ROM = ROOT / "rom" / "Tsubasa Chronicle (Japan).nds"
DEFAULT_OUT = ROOT / "build" / "tsubasa_en.nds"


def parse_overrides(items: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in items:
        if "=" not in raw:
            sys.exit(f"--override expects ID=TEXT, got {raw!r}")
        k, v = raw.split("=", 1)
        out[k.strip()] = v
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identity", action="store_true", help="force byte-identical repack")
    ap.add_argument("--marker", action="store_true", help="build Phase 5 marker ROM")
    ap.add_argument("--stress", action="store_true", help="with --marker: 2x stress length")
    ap.add_argument("--override", action="append", default=[], metavar="ID=TEXT", help="override a string by ID")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="output ROM path")
    ap.add_argument("--writes", help="write ARM9 write-log path (for romdiff.py)")
    ap.add_argument("--slots", help="write repointed pointer slots TSV path")
    ap.add_argument("--strings", help="write id->RAM addr TSV (default: <out dir>/strings.tsv for English builds)")
    ap.add_argument("--text", help="write id/group/jp/en TSV (default: <out dir>/text.tsv for English builds)")
    args = ap.parse_args(argv)

    check()
    orig = ROM.read_bytes()
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)

    overrides = parse_overrides(args.override)
    scripts = insert.load_all_scripts()
    do_insert = (not args.identity) and (args.marker or bool(overrides) or insert.has_any_english(scripts))

    if not do_insert:
        rom = ndspy.rom.NintendoDSRom(orig)
        out = save(rom, orig)
        out_path.write_bytes(out)
        print(f"built {out_path.relative_to(ROOT)} (identity)")
        return 0

    strings_path = Path(args.strings) if args.strings else (out_path.with_name("strings.tsv") if not args.marker else None)
    text_path = Path(args.text) if args.text else (out_path.with_name("text.tsv") if not args.marker else None)
    out, stats = insert.build_rom(
        orig,
        marker=args.marker,
        stress=args.stress,
        overrides=overrides,
        writes_log_path=Path(args.writes) if args.writes else None,
        slots_log_path=Path(args.slots) if args.slots else None,
        strings_log_path=strings_path,
        text_log_path=text_path,
    )
    out_path.write_bytes(out)
    rel = out_path.relative_to(ROOT) if out_path.is_relative_to(ROOT) else out_path
    print(
        f"built {rel}: F1={stats['f1_inserted']} F2={stats['f2_inserted']} SJIS={stats['sjis_inserted']} "
        f"gfx={stats['gfx_applied']} "
        f"digraphs={stats['digraphs_allocated']} (total_glyphs={stats['total_f1_glyphs']}) "
        f"f2_digraphs={stats['f2_digraphs_allocated']} "
        f"overflow={stats['overflow_bytes']}B ({stats['overflow_entries']} strs) "
        f"resident={stats['resident_size']}B (end=0x{stats['resident_end']:08X}) "
        f"repointed={stats['repointed_slots']} slots"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
