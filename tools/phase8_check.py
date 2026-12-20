"""phase8_check.py: Phase 8 (QA in the emulator) done-when, one command.

1. qa_gate.py check: all 64 tour/stress/dialogue/graphics sheets in work/qa/manifest.tsv have current
   read-only visual-QA `ok`/`fixed` verdicts on the current build/tsubasa_en.nds (0 stale, 0 changed).
2. Stress-save sheets (stress_max_a/b, stress_min_a/b, stress_clear_a/b) and graphics/flow sheets
   (credits, battle_levelup, eyecatch_all, tut_hensyu_all, tut_tokusyu_all, tut_double_all) are present.
3. textcover.py: all live strings in build/strings.tsv are shown (5,806/5,808 shown, 2 unused debug
   strings waived in docs/text_unshown.tsv, 0 failing).
4. inkbox.py: centered Card Detail trigger/2-line ability, bottom-left map names, and center popup
   pass exact pixel centering checks (<= 2 native px tolerance).
5. emu.py --smoke: cold-boot smoke passes on build/tsubasa_en.nds.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

REQUIRED_SHEETS = {
    "boot_lucky", "title", "title_story_menu", "title_newgame_warn",
    "camp_menu", "camp_items", "camp_gallery_char", "camp_gallery_bgm",
    "camp_deck", "camp_deck_detail", "camp_deck_detail_2line",
    "camp_deck_warn_16", "camp_deck_warn_trash", "camp_save", "camp_config",
    "shop_card", "shop_item",
    "dialogue_story", "dialogue_choice",
    "dlg_ch0_clow", "dlg_ch1_nihon", "dlg_ch2_celes", "dlg_ch5_hanshin", "dlg_ch8_nayutaya", "dlg_ch15_jade",
    "tut_hensyu_all", "tut_tokusyu_all", "tut_double_all", "tut_sitagamen05",
    "eyecatch_all", "battle_pre", "battle_active", "battle_win", "battle_levelup", "battle_lose",
    "wireless_menu", "wireless_host", "ending_event", "credits",
    "stress_max_a", "stress_max_b", "stress_min_a", "stress_min_b", "stress_clear_a", "stress_clear_b",
}


def run(args):
    print("$", " ".join(map(str, args)), flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT).returncode


def check_required_sheets() -> int:
    manifest = ROOT / "work/qa/manifest.tsv"
    if not manifest.is_file():
        print("missing work/qa/manifest.tsv", file=sys.stderr)
        return 1
    ids = {line.split("\t")[0] for line in manifest.read_text(encoding="utf-8").splitlines()
           if line.strip() and not line.startswith("#")}
    missing = sorted(REQUIRED_SHEETS - ids)
    if missing:
        print(f"manifest missing required Phase 8 sheets: {missing}", file=sys.stderr)
        return 1
    print(f"required sheets: {len(REQUIRED_SHEETS)}/{len(REQUIRED_SHEETS)} present in manifest ({len(ids)} total)")
    return 0


def main():
    if check_required_sheets() != 0:
        print("phase 8: FAIL")
        return 1

    steps = [
        [os.path.join(SCRIPTS, "qa_gate.py"), "check", "work/qa/manifest.tsv", "work/qa/verdicts"],
        [os.path.join(SCRIPTS, "textcover.py"), "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"],
        [os.path.join(SCRIPTS, "inkbox.py"), "work/qa/tour/camp_deck_detail_2line.png",
         "150,236,212,24", "70,304,372,24", "70,336,372,24", "--bg", "0,0,0", "--tol", "4"],
        [os.path.join(SCRIPTS, "inkbox.py"), "work/qa/tour/ch0_clow.png",
         "12,670,152,32", "--bg", "16,16,16", "--tol", "4"],
        [os.path.join(SCRIPTS, "inkbox.py"), "work/qa/tour/ch17_jade_castle.png",
         "12,670,152,32", "--bg", "16,16,16", "--tol", "4"],
        [os.path.join(SCRIPTS, "inkbox.py"), "work/qa/tour/ch9_nayutaya_inner.png",
         "12,670,152,32", "--bg", "16,16,16", "--tol", "4"],
        [os.path.join(SCRIPTS, "inkbox.py"), "work/qa/tour/ch17_jade_castle.png",
         "88,140,336,56", "--ink", "255,255,255", "--diff", "60", "--tol", "4"],
        [os.path.join(SCRIPTS, "emu.py"), "build/tsubasa_en.nds",
         "--out", "work/qa/phase8_smoke", "--route", "tools/routes/boot.txt", "--smoke"],
    ]
    for step in steps:
        rc = run(step)
        if rc != 0:
            print("phase 8: FAIL")
            return rc
    print("phase 8: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
