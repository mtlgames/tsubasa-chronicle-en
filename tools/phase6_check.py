"""phase6_check.py: phase 6 (translate) done-when, one command.

1. batches.py lint: every JP line has English (or a keep_jp.txt reason) and passes every batch check.
2. qa_gate.py check on the story pass: every chapter (rewritten from script/ first) has a current ok/fixed verdict.
3. work/review/summary.tsv (re-tallied from the reports first): every reviewed batch has 0 open Critical/Important.
4. gfx.py check: every graphics-text unit from the phase-1 survey has an English image that re-imports cleanly.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402


def run(args):
    print("$", " ".join(map(str, args)), flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT).returncode


def review():
    path = ROOT / "work/review/summary.tsv"
    if not path.exists():
        print("no work/review/summary.tsv")
        return 1
    rows = [r.split("\t") for r in path.read_text(encoding="utf-8").splitlines()[1:] if r.strip()]
    batches = {p.stem for p in (ROOT / "work/tl").glob("b[0-9][0-9][0-9].tsv")}
    open_ = [r for r in rows if int(r[1]) or int(r[2])]
    missing = sorted(batches - {r[0] for r in rows})
    print(f"review: {len(rows)} batches, {len(open_)} with open Critical/Important, missing {missing}")
    return 1 if open_ or missing else 0


def main():
    rc = run(["tools/batches.py", "lint"])
    # rewrite the chapter files from the current script and re-tally the reports: stale verdicts / summaries fail
    rc |= run(["tools/batches.py", "chapters"])
    rc |= run(["tools/review_tally.py"])
    rc |= run([Path(SKILL) / "scripts/qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts"])
    rc |= review()
    rc |= run(["tools/gfx.py", "check"])
    print("phase 6:", "PASS" if rc == 0 else "FAIL")
    return rc


if __name__ == "__main__":
    sys.exit(main())
