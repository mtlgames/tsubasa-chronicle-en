"""Phase 8 cold-boot QA tour runner for Tsubasa Chronicle (NDS), built on $SKILL/scripts/pool.py.

Runs all scenes from tools/debug/scenes.tsv, stress-save menu tours (stress_max, stress_min, stress_clear),
and representative 2x-zoomed dialogue/choice sheets (strview.lua) on either build/tsubasa_en.nds or the
original Japanese ROM (for EN|JP paired visual QA via vqa.py).

Examples:
  python -X utf8 tools/tour.py --rom build/tsubasa_en.nds --out work/qa/tour --cover work/qa/cover
  python -X utf8 tools/tour.py --rom "rom/Tsubasa Chronicle (Japan).nds" --out work/qa/tour_jp
  python -X utf8 tools/tour.py --rom build/tsubasa_en.nds --out work/qa/tour --only battle_levelup stress_max
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import pool  # noqa: E402

EMU = str(Path(SCRIPTS) / "emu.py")
SHEET = str(Path(SCRIPTS) / "sheet.py")
WARP_LUA = str(ROOT / "tools" / "debug" / "warp.lua")
STRESS_LUA = str(ROOT / "tools" / "stress_tour.lua")
STRVIEW_LUA = str(ROOT / "tools" / "debug" / "strview.lua")
SCENES_TSV = ROOT / "tools" / "debug" / "scenes.tsv"

# Representative dialogue/choice ranges across all story chapters (tbl_6273 indices)
# Covers Clow, Nihon, Celes, Yuko, Hanshin, Nayutaya, Jade, Ending + widest choices/lines
DLG_SAMPLES: dict[str, tuple[int, int]] = {
    "dlg_ch0_clow": (239, 244),
    "dlg_ch1_nihon": (620, 625),
    "dlg_ch2_celes": (980, 985),
    "dlg_ch5_hanshin": (1853, 1858),
    "dlg_ch8_nayutaya": (3200, 3205),
    "dlg_ch15_jade": (4700, 4705),
}

STRESS_SAVES = ["stress_max", "stress_min", "stress_clear"]

MULTI_BG_SCENES = {
    "eyecatch_all": (1500, 70),
    "tut_hensyu_all": (1600, 70),
    "tut_tokusyu_all": (1350, 70),
    "tut_double_all": (1450, 70),
}


def load_scenes() -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for raw in SCENES_TSV.read_text(encoding="utf-8").splitlines():
        s = raw.strip()
        if not s or s.startswith("#"):
            continue
        parts = s.split("\t")
        name = parts[0]
        frames = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1400
        out.append((name, frames))
    return out


def sha1_file(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_dark(png: Path, box: tuple[int, int, int, int]) -> bool:
    im = Image.open(png).convert("RGB").crop(box)
    # Mean luminance < 14 means black fade screen
    px = im.getdata()
    return (sum(r + g + b for r, g, b in px) / (3 * len(px))) < 14.0


def dedup_frames(pngs: list[Path], box: tuple[int, int, int, int], skip_dark: bool = True) -> list[Path]:
    kept: list[Path] = []
    prev_h = None
    for p in pngs:
        if skip_dark and is_dark(p, box):
            continue
        im = Image.open(p).convert("RGB").crop(box)
        h = hashlib.sha1(im.tobytes()).hexdigest()
        if h != prev_h:
            kept.append(p)
            prev_h = h
    return kept


def run_sheet(inputs: list[Path], out_png: Path, *extra: str) -> int:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", SHEET, *[str(p) for p in inputs], "--out", str(out_png), *extra]
    return subprocess.call(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_one(name: str, rom: Path, out_dir: Path, raw_root: Path, cover_dir: Path | None, frames_map: dict[str, int]) -> int:
    raw = raw_root / name
    if raw.exists():
        shutil.rmtree(raw, ignore_errors=True)
    raw.mkdir(parents=True, exist_ok=True)
    out_png = out_dir / f"{name}.png"
    log_path = raw / "runner.log"

    if name in STRESS_SAVES:
        sav = ROOT / "work" / "saves" / f"{name}.dsv"
        cmd = [
            sys.executable, "-X", "utf8", EMU, str(rom),
            "--sav", str(sav),
            "--out", str(raw),
            "--script", STRESS_LUA,
            "--frames", "2600",
            "--stall", "300",
        ]
        rc = pool.run_cmd(cmd, log_path, timeout=180)
        if rc != 0:
            return rc
        shots = sorted(raw.glob("s*.png"))
        if len(shots) < 6:
            return 2
        # Split into 2 crisp 2x-zoomed 3-tile sheets so every menu/card label is readable at sheet scale
        if out_png.exists():
            out_png.unlink()
        rc = run_sheet(shots[:3], out_dir / f"{name}_a.png", "--cols", "3", "--zoom", "2")
        if rc != 0:
            return rc
        rc = run_sheet(shots[3:6], out_dir / f"{name}_b.png", "--cols", "3", "--zoom", "2")
        return rc

    if name in DLG_SAMPLES:
        s_id, e_id = DLG_SAMPLES[name]
        cmd = [
            sys.executable, "-X", "utf8", EMU, str(rom),
            "--out", str(raw),
            "--script", STRVIEW_LUA,
            "--var", f"START_ID={s_id}",
            "--var", f"END_ID={e_id}",
            "--frames", "4500",
            "--stall", "300",
        ]
        rc = pool.run_cmd(cmd, log_path, timeout=180)
        if rc != 0:
            return rc
        shots = sorted(raw.glob("s*_p*.png"))
        if not shots:
            return 2
        rc = run_sheet(shots[:12], out_png, "--crop", "0,136,256,136", "--zoom", "2", "--cols", "2")
        if cover_dir and (raw / "log.txt").is_file():
            dst = cover_dir / name
            dst.mkdir(parents=True, exist_ok=True)
            shutil.copy2(raw / "log.txt", dst / "log.txt")
        return rc

    # Standard warp.lua scene from tools/debug/scenes.tsv
    frames = frames_map[name]
    extra_emu: list[str] = []
    if name in MULTI_BG_SCENES:
        frames, every = MULTI_BG_SCENES[name]
        extra_emu += ["--shot-every", str(every)]
    elif name == "credits":
        frames = 2900
        extra_emu += ["--shot-every", "220"]

    cmd = [
        sys.executable, "-X", "utf8", EMU, str(rom),
        "--out", str(raw),
        "--script", WARP_LUA,
        "--var", f"SCENE={name!r}",
        "--var", "FAST=1",
        "--frames", str(frames),
        "--stall", "300",
        *extra_emu,
    ]
    rc = pool.run_cmd(cmd, log_path, timeout=180)
    if rc != 0:
        return rc

    if cover_dir and (raw / "log.txt").is_file():
        dst = cover_dir / name
        dst.mkdir(parents=True, exist_ok=True)
        shutil.copy2(raw / "log.txt", dst / "log.txt")

    if name in MULTI_BG_SCENES:
        all_f = [p for p in sorted(raw.glob("f*.png")) if p.stem[1:].isdigit() and int(p.stem[1:]) >= 720]
        uniq = dedup_frames(all_f, (0, 0, 256, 192))
        if not uniq:
            uniq = [raw / "final.png"]
        return run_sheet(uniq[:9], out_png, "--crop", "0,0,256,192", "--zoom", "2", "--cols", "3")

    if name == "credits":
        all_f = [p for p in sorted(raw.glob("f*.png")) if p.stem[1:].isdigit() and int(p.stem[1:]) >= 1320]
        uniq = dedup_frames(all_f, (0, 192, 256, 384), skip_dark=False)
        if not uniq:
            uniq = [raw / "final.png"]
        return run_sheet(uniq[:6], out_png, "--crop", "0,192,256,192", "--zoom", "2", "--cols", "3")

    if name == "battle_levelup":
        shots = [p for p in (raw / "player_lvlup.png", raw / "final.png") if p.is_file()]
        return run_sheet(shots, out_png, "--zoom", "2", "--cols", str(len(shots)))

    if name in ("dialogue_story", "dialogue_choice"):
        return run_sheet([raw / "final.png"], out_png, "--crop", "0,136,256,136", "--zoom", "2")

    return run_sheet([raw / "final.png"], out_png, "--zoom", "2")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(ROOT / "build" / "tsubasa_en.nds"))
    ap.add_argument("--out", required=True, help="Output directory for contact sheets (<id>.png)")
    ap.add_argument("--cover", help="Optional textcover log dir to copy logs + build/strings.tsv into")
    ap.add_argument("--jobs", type=int, default=6, help="Parallel emulator workers (default 6)")
    ap.add_argument("--only", nargs="*", help="Only run named scenes")
    ap.add_argument("--force", action="store_true", help="Re-run even if sheet marker matches current ROM")
    args = ap.parse_args(argv)

    rom = Path(args.rom)
    if not rom.is_absolute():
        rom = ROOT / rom
    if not rom.is_file():
        sys.exit(f"ROM not found: {rom}")

    out_dir = Path(args.out)
    if not out_dir.is_absolute():
        out_dir = ROOT / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_root = out_dir.parent / f"_{out_dir.name}_raw"
    raw_root.mkdir(parents=True, exist_ok=True)

    cover_dir = Path(args.cover) if args.cover else None
    if cover_dir:
        if not cover_dir.is_absolute():
            cover_dir = ROOT / cover_dir
        cover_dir.mkdir(parents=True, exist_ok=True)
        src_str = rom.with_name("strings.tsv")
        if src_str.is_file():
            shutil.copy2(src_str, cover_dir / "strings.tsv")

    scenes = load_scenes()
    frames_map = dict(scenes)
    all_names = [n for n, _ in scenes] + STRESS_SAVES + list(DLG_SAMPLES.keys())
    if args.only:
        unknown = [n for n in args.only if n not in all_names]
        if unknown:
            sys.exit(f"Unknown scene(s): {unknown}")
        names = args.only
    else:
        names = all_names

    rom_key = sha1_file(rom)[:16]
    print(f"tour: rom={rom.name} ({rom_key}) scenes={len(names)} jobs={args.jobs} -> {out_dir}")

    results = pool.run_pool(
        names,
        lambda n: run_one(n, rom, out_dir, raw_root, cover_dir, frames_map),
        workers=args.jobs,
        key=None if args.force else (lambda n: rom_key),
        marker=None if args.force else (lambda n: raw_root / n / "done"),
        retries=1,
        cost=lambda n: frames_map.get(n, 2600),
    )
    ok = sum(1 for v in results.values() if v in ("ok", "skipped"))
    failed = {k: v for k, v in results.items() if v not in ("ok", "skipped")}
    print(f"tour done: {ok}/{len(names)} ok ({sum(1 for v in results.values() if v == 'skipped')} skipped)")
    if failed:
        for k, v in sorted(failed.items()):
            print(f"  FAIL {k}: {v}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
