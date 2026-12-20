"""review_tally.py: work/review/bNNN.report.md -> work/review/summary.tsv (batch, critical open, important open).

    python -X utf8 tools/review_tally.py [--list]   --list prints every open Critical/Important finding

A finding is a list line ("- " or "* " or "1. ") under a "#### Critical" or "#### Important" heading, "None" excepted.
work/review/bNNN.fixed (one finding id per line, or "all") marks findings as fixed.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "work/review"


def findings(text):
    out, sec = [], None
    for line in text.splitlines():
        h = re.match(r"#+\s*(Critical|Important|Minor)", line.strip(), re.I)
        if h:
            sec = h[1].capitalize()
            continue
        if line.strip().startswith("#"):
            sec = None
            continue
        if sec in ("Critical", "Important") and re.match(r"\s*([-*]|\d+\.)\s+\S", line) and "none" not in line.lower()[:12]:
            out.append((sec, line.strip()))
    return out


def minors(text):
    out, sec = [], None
    for line in text.splitlines():
        h = re.match(r"#+\s*(Critical|Important|Minor)", line.strip(), re.I)
        if h:
            sec = h[1].capitalize()
            continue
        if line.strip().startswith("#"):
            sec = None
        elif sec == "Minor" and re.match(r"\s*([-*]|\d+\.)\s+\S", line) and "none" not in line.lower()[:12]:
            out.append(line.strip())
    return out


def main(argv):
    rows = ["batch\tcritical\timportant"]
    for rep in sorted(REVIEW.glob("b[0-9][0-9][0-9].report.md")):
        b = rep.name[:4]
        fixed_path = REVIEW / f"{b}.fixed"
        fixed = fixed_path.read_text(encoding="utf-8").split() if fixed_path.exists() else []
        open_ = [(s, f) for s, f in findings(rep.read_text(encoding="utf-8"))
                 if "all" not in fixed and not any(i in f for i in fixed)]
        rows.append(f"{b}\t{sum(s == 'Critical' for s, _ in open_)}\t{sum(s == 'Important' for s, _ in open_)}")
        if "--list" in argv:
            for s, f in open_:
                print(f"{b}\t{s}\t{f}")
    (REVIEW / "summary.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    if "--list" not in argv:
        print("\n".join(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
