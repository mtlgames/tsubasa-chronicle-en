"""story_review.py: story pass on every chapter without a current verdict, 4 at a time, through tools/review_agy.py.

    python -X utf8 tools/story_review.py TAG [CHAPTER ...]   -> work/qa/story/reports/<chapter>.<TAG>.md

Default chapters: all. Verdicts are still written by the controller from each report.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"


def one(name, tag):
    out = STORY / "reports" / f"{name}.{tag}.md"
    for _ in range(3):  # agy sometimes returns an empty report under load
        if subprocess.run([sys.executable, "-X", "utf8", "tools/review_agy.py", str(STORY / "prompts" / f"{name}.md"),
                           "--out", str(out)], cwd=ROOT).returncode == 0:
            return print(f"{name}: {out.stat().st_size} bytes", flush=True)
    print(f"{name}: FAILED", flush=True)


if __name__ == "__main__":
    tag = sys.argv[1]
    names = sys.argv[2:] or sorted(p.stem for p in (STORY / "chapters").glob("*.txt"))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda n: one(n, tag), names))
