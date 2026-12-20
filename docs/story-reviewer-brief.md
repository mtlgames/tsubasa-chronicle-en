# Story reviewer brief - Tsubasa Chronicle (NDS)

You read one chapter of a JP->English fan translation of Tsubasa Chronicle (CLAMP's Tsubasa: RESERVoir CHRoNiCLE)
straight through, in story order, the way a player meets it, judging what per-batch review (single lines, +-2
context) can't see.
Read-only: no edits, no git, no subagents, create no files. Return the report as your final message.

## Inputs (paths in your dispatch)
- Chapter file: every line of the chapter in story order, `>> id | speaker | JP` / `EN`. Read ALL of it before
  judging, in parts (it is long: 100-150 KB), until you reach its last line, `## END - N entries`; state N.
- `docs/synopsis.md` (plot, who is who, late reveals), `docs/style-reference.md` (voice per character),
  `glossary.md` (rulings at the top).
- `{nl}` is a line break, `{nl}{page}` a new text box page; other `{...}` codes are timing/colour effects. Rows with
  empty EN are pauses or non-text and need no English.
- Known: the extracted JP has a few mis-read kanji (惜子 for 侑子 Yuko and similar); the translator's reading of the
  intended word is correct when it fits the scene. Speakers are not marked: infer them from context.
- Some entries appear out of strict story order (shared lines, generic NPC lines): judge flow only where lines
  clearly run on from each other.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what
  stays coherent; nothing gives a later reveal away early.
- Voice: each character sounds like the same person all chapter and matches their style-reference row: speech quirks,
  register, how they address others (Fai's nicknames for Kurogane, Mokona's cheer, Kurogane's gruffness). Name the
  line where a voice drifts or goes neutral.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.

## Report
### Issues
#### Critical (continuity break, reveal given away, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN` (keep every `{...}` code of the line in the suggestion).
Write "None" under a heading with no findings.
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
