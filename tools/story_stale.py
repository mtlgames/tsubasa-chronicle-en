"""story_stale.py: drop fix rows whose English changed after a story-pass chapter file was written.

    python -X utf8 tools/story_stale.py FIX.tsv REVIEWED_CHAPTER.txt CURRENT_CHAPTER.txt

Chapter files have no .hashes sidecar for `batches.py fix --since`: compare the EN line under each `>> id` in the
reviewed copy with a freshly generated copy (`batches.py chapters --out DIR`). Rewrites FIX.tsv without stale rows
and lists them.
"""
import re
import sys
from pathlib import Path


def en_by_id(path):
    out, cur = {}, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = re.match(r">> (\S+) \|", line)
        if m:
            cur = m[1]
        elif cur:
            out[cur] = line.strip()
            cur = None
    return out


def main(fix, old, new):
    a, b = en_by_id(old), en_by_id(new)
    keep, stale = [], []
    for line in Path(fix).read_text(encoding="utf-8").splitlines():
        i = line.split("\t", 1)[0]
        (stale if a.get(i) != b.get(i) else keep).append(line)
    Path(fix).write_text("".join(x + "\n" for x in keep), encoding="utf-8", newline="\n")
    for s in stale:
        print("stale (changed since review):", s.split("\t", 1)[0])
    print(f"{len(keep)} kept, {len(stale)} stale")


if __name__ == "__main__":
    main(*sys.argv[1:4])
