"""export_boxes.py: Export every translatable string to work/boxes_text.tsv for $SKILL/scripts/boxes.py.

Format: id<TAB>group<TAB>jp<TAB>en
  - Control codes stripped, except {nl}/{nl2}/{page} normalized to literal '\\n' so boxes.py checks each line.
  - Dialogue strings containing {opt_begin:...}...{opt_end:...} are split into:
      <id>        -> group `dialogue`   (the prompt line in the dialogue box)
      <id>#optN   -> group `choice_opt` (each option drawn inside a choice bar)
  - Non-text/data/empty/keep entries are excluded (matching tools/insert.py).

Usage:
  python -X utf8 tools/export_boxes.py [--out work/boxes_text.tsv]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import groups  # noqa: E402

SCRIPT_FILES = [
    "f1_main",
    "f1_secondary",
    "f1_lucky",
    "f1_literals",
    "f1_structs",
    "f2_wireless",
    "sjis",
    "ascii",
]

OPT_RE = re.compile(r"\{opt_begin:[0-9A-Fa-f]+\}(.*?)\{opt_end:[0-9A-Fa-f]+\}", re.DOTALL)
NL_RE = re.compile(r"\{(?:nl|nl2|page)\}")
CTRL_RE = re.compile(r"\{[a-zA-Z0-9_]+(?::[0-9A-Fa-f]+)?\}")


def _clean_lines(text: str) -> str:
    if not text:
        return ""
    s = NL_RE.sub("\n", text)
    s = CTRL_RE.sub("", s)
    # Strip trailing newlines created by {nl}{page} sequences for clean line measurement
    s = s.replace("\t", " ").replace("\r", "")
    return s.replace("\n", "\\n")


def export_rows() -> List[Tuple[str, str, str, str]]:
    rows: List[Tuple[str, str, str, str]] = []
    for bank in SCRIPT_FILES:
        doc = json.loads((ROOT / "script" / f"{bank}.json").read_text(encoding="utf-8"))
        for entry in doc["entries"]:
            grp = groups.classify_entry(bank, entry)
            if grp is None:
                continue
            eid = entry["id"]
            jp = entry["jp"]
            en = entry.get("en", "")
            if grp == "dialogue_choice":
                # Split prompt part (in dialogue box) and each choice option (in choice bar)
                jp_opts = OPT_RE.findall(jp)
                en_opts = OPT_RE.findall(en) if en else [""] * len(jp_opts)
                jp_prompt = _clean_lines(OPT_RE.sub("", jp))
                en_prompt = _clean_lines(OPT_RE.sub("", en)) if en else ""
                if jp_prompt.replace("\\n", "").strip(" \u3000"):
                    rows.append((eid, "dialogue", jp_prompt, en_prompt))
                for idx, jopt in enumerate(jp_opts, 1):
                    eopt = en_opts[idx - 1] if idx - 1 < len(en_opts) else ""
                    rows.append((f"{eid}#opt{idx}", "choice_opt", _clean_lines(jopt), _clean_lines(eopt)))
            else:
                rows.append((eid, grp, _clean_lines(jp), _clean_lines(en)))
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "work/boxes_text.tsv"))
    args = ap.parse_args(argv)
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = ROOT / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rows = export_rows()
    out_path.write_text("\n".join("\t".join(r) for r in rows) + "\n", encoding="utf-8", newline="\n")
    print(f"exported {len(rows)} rows -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
