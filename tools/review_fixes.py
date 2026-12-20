r"""review_fixes.py: a review report's Critical/Important suggestions -> id<TAB>English rows for `batches.py fix`.

    python -X utf8 tools/review_fixes.py REPORT.md [...] --out FIX.tsv

Each finding line is `- \`id\` - ... - \`suggested EN\``: the first backticked id and the last backticked span are
taken. Lines whose last span is not a {end}-terminated string are listed on stderr for hand review.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_tally import findings  # noqa: E402


def rows(text):
    out, bad = [], []
    for _, line in findings(text):
        spans = re.findall(r"`([^`]+)`", line)
        if len(spans) >= 2 and re.fullmatch(r"f\d_[0-9A-Fa-f]+", spans[0]) and spans[-1].endswith("{end}"):
            out.append((spans[0], spans[-1]))
        else:
            bad.append(line)
    return out, bad


def main(argv):
    out = Path(argv[argv.index("--out") + 1])
    reports = [a for a in argv if a.endswith(".md")]
    allrows = []
    for rep in reports:
        r, bad = rows(Path(rep).read_text(encoding="utf-8"))
        allrows += r
        for b in bad:
            print(f"{rep}: hand-review: {b[:160]}", file=sys.stderr)
    out.write_text("".join(f"{i}\t{e}\n" for i, e in allrows), encoding="utf-8", newline="\n")
    print(f"{len(allrows)} rows -> {out}")
    return 0


if __name__ == "__main__":
    assert rows("#### Important\n- `f1_1A` - x - `Hi{end}`\n")[0] == [("f1_1A", "Hi{end}")]
    sys.exit(main(sys.argv[1:]))
