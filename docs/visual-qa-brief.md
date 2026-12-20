# Visual-QA reviewer brief - Tsubasa Chronicle (NDS)

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text.
- When something looks wrong, compare left (English build) with right (original Japanese). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Check every Yes/No prompt, selection box, menu row, card detail box, and speech bubble for centering,
  clipping, stray pixels, or leftover Japanese.

## Judge
An `issue` is any of:
- Japanese still visible (except diegetic background scenery: the Hanshin okonomiyaki storefront sign `星月 / お好み焼き`);
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (item, character gallery, card detail) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet;
- the boot screen (`boot_lucky`) shows the real emulator clock date and a random daily lucky color/friend, so EN and JP may show different colors/friends;
- the Hanshin Republic okonomiyaki shop background sign (`星月 / お好み焼き`) is kept Japanese as diegetic scenery;
- approved 10-cell map-name and 14-cell Wireless short forms listed in `glossary.md` (`Clow`, `Nihon`, `Celes`, `Nayutaya`, `Shirasagi`, `Lodgings`, `Hanshin`, `Ryanban's`, `F.Wang Soldier`, `Researcher`, `Witch`, `Sakura's Dad`);
- the Font 1 English digraph engine uses a clean 1-px-outlined pixel font (2 chars per 16x16 sprite, +7 px single-char tail).

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
