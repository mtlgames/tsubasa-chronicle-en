# Translator brief - Tsubasa Chronicle (Nintendo DS, 2007)

You translate part of the Japanese script of Tsubasa Chronicle (Arika's card-battle RPG of CLAMP's Tsubasa:
RESERVoir CHRoNiCLE) into English for a fan patch. Syaoran, Sakura, Kurogane, Fai and Mokona travel between worlds
collecting Sakura's memory feathers; tone: earnest adventure with light comedy.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all translation yourself; do not dispatch subagents.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices, code handling and example pairs. Match this voice.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch (full table in `glossary.md` if you need more).
3. `docs/synopsis.md` - plot and who is who. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. Speaker is always empty: infer it from the line and its neighbours.
`box` is the text group, `limit` the hard cells per line (1 English character = 1 cell). Lines are in story order:
use neighbours for context. Identical Japanese appears only once (the build copies it to the duplicates).
- `dialogue`: top-screen box, 30 per line, **2 lines per page**. Break lines with `{nl}`, start a new page with
  `{nl}{page}` (then up to 2 more lines). JP `{nl}`/`{page}` positions are free: re-break for English. More pages
  than the JP is fine; keep it tight.
- `dialogue_choice`: a question then one `{opt_begin:..}Option{opt_end:..}` per line. Keep exactly the JP's `{nl}`
  structure (same number of lines, same order). Question text <= 30, each option line <= 20.
- one-line boxes (names, menus, cards, map names, prompts): one line, no `{nl}` unless the JP has one, <= limit.
- `item_desc` (18/line, 4 lines), `ability_desc` (26/line, 2 lines), `menu_desc` (28, 2 lines), `popup_msg`
  (28, up to 7 lines): break with `{nl}` yourself; the game cuts words in half if a line runs over.
- `credits`: keep every line (`{nl}` count) of the JP, each <= 32.
- `f2_*`, `debug_flash` (Wireless menus): plain ASCII only (no … ♪ ♥ ★ × —).
- `concat_frag`, `popup_msg` pieces like "してください。" are fragments joined in game to a name or another
  fragment: translate so the joined result reads as English (look at neighbours, keep leading/trailing spaces).

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII, straight quotes; `...` or `…` for ellipses.
Every control code `{...}` of the JP must appear in the English (same count), except `{nl}` and `{page}` which you
place freely. Every line ends with the JP's last code (`{end}`).

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a long line with `python -X utf8 tools/batches.py fit "text{nl}more" --id <id>`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so the joke still lands (no translator notes).
- Keep the speaker audible. JP register markers carry voice and must turn into English devices, not vanish:
  old men's じゃ/のう/わし ("eh?", "my boy", "back in my day"), rough men's ぜ/ねぇ/っス ("ain't", "ya", "dammit",
  clipped grammar), feminine かしら/わよ/のね ("I wonder...", "you know", "dear"), whines and drawls (〜ぅ/なぁ:
  "but Mooom", stretched words). A line any speaker could have said is a mistake.
- Use names and terms exactly as in the glossary. Never abbreviate to fit: re-break lines or add a page. For a
  one-line box that can't fit without losing meaning, keep the meaning and report it as `LONG: id`.
- Honorifics kept and hyphenated after names (Fai-san, Syaoran-kun, Sakura-chan, Sakura-hime); Western name order.
  Bare 姫 addressing Sakura = "Princess". Punctuation: 「」 -> "...", 『』 -> '...', …… -> `...`, ！？ -> `!?`,
  ～ -> `~`.
- Battle hands: グー Rock, チョキ Scissors, パー Paper, アイコ Draw.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
