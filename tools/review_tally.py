"""review_tally.py: work/review/bNNN.report.md -> work/review/summary.tsv (batch, critical open, important open).

    python -X utf8 tools/review_tally.py [--list]   --list prints every open Critical/Important finding

A finding is a list line ("- " or "* " or "1. ") under a "#### Critical" or "#### Important" heading, "None" excepted.
work/review/bNNN.fixed (one finding id per line, or "all") marks findings as fixed, provided the finding's subject id in
script/ no longer equals its pre-review English in work/review/bNNN.txt (catching accidental reverts). A line
"waive:<id>" waives an overturned false-positive finding where the pre-review English was right; "#" starts a comment.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "work/review"
SCRIPT = ROOT / "script"
ID_RE = re.compile(r"\b(?:f1|f2|sjis|ascii)_[0-9A-F]{6}\b")


def load_current_en():
    out = {}
    for p in sorted(SCRIPT.glob("*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        for e in doc.get("entries", []):
            out[e["id"]] = e.get("en", "")
    return out


def load_prereview_en(pairs_path):
    out, cid = {}, None
    if not pairs_path.exists():
        return out
    for line in pairs_path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^>>\s+(\S+)\s+\|", line)
        if m:
            cid = m[1]
        elif cid is not None:
            out[cid] = line.strip()
            cid = None
    return out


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


def is_reverted(finding_line, pre_en, cur_en):
    ids = ID_RE.findall(finding_line)
    if not ids:
        return False
    sid = ids[0]
    return sid in pre_en and sid in cur_en and cur_en[sid] == pre_en[sid]


def main(argv):
    cur_en = load_current_en()
    rows = ["batch\tcritical\timportant"]
    for rep in sorted(REVIEW.glob("b[0-9][0-9][0-9].report.md")):
        b = rep.name[:4]
        fixed_path = REVIEW / f"{b}.fixed"
        tokens = []
        if fixed_path.exists():
            for ln in fixed_path.read_text(encoding="utf-8").splitlines():
                ln = ln.split("#", 1)[0].strip()
                tokens.extend(ln.split())
        waived = {t.split(":", 1)[1] for t in tokens if t.startswith("waive:")}
        fixed = [t for t in tokens if not t.startswith("waive:")]
        pre_en = load_prereview_en(REVIEW / f"{b}.txt")
        open_ = []
        for s, f in findings(rep.read_text(encoding="utf-8")):
            ids = ID_RE.findall(f)
            if ids and ids[0] in waived:
                continue
            marked = ("all" in fixed or any(i in f for i in fixed))
            if not marked or is_reverted(f, pre_en, cur_en):
                open_.append((s, f))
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
