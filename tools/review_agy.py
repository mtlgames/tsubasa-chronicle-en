"""review_agy.py: one read-only review by the harness's review agent (antigravity `agy`, docs/decisions.md D8).

    python -X utf8 tools/review_agy.py PROMPT.md --out REPORT.md [--model gemini-4-neon-high]

The skill's review_agent.py knows only claude/codex/opencode. agy reads the prompt file itself (Windows command
lines cut long arguments); its last message goes to --out. Exit 1 if the report is empty; warns if the working
tree changed meanwhile.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def tracked_state():
    return subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="gemini-4-neon-high")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.unlink(missing_ok=True)
    before = tracked_state()
    ask = (f"You are a read-only reviewer: never create, edit or delete files and run no commands that change "
           f"anything. Read the file {Path(a.prompt).as_posix()} and follow it. Reply with only the report.")
    # headless agy auto-denies shell use (it reads long files with commands): allow commands, inside its sandbox
    allow = '{"permissions":{"allow":["command(*)"]}}'
    r = subprocess.run(["agy", "-p", ask, "--model", a.model, "--sandbox", "--settings", allow], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(r.stdout, encoding="utf-8")
    if tracked_state() != before:  # other agents may write meanwhile: a warning to look at, not proof
        print(f"{a.prompt}: working tree changed during the review; check git diff", file=sys.stderr)
    if not r.stdout.strip():
        print(f"{a.prompt}: empty report; stderr: {r.stderr[-500:]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
