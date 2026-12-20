# Translation reviewer brief - Tsubasa Chronicle (NDS)

You review one batch of a JP->English fan translation of Tsubasa Chronicle (CLAMP's Tsubasa: RESERVoir CHRoNiCLE).
Read-only: no edits, no git, no subagents, create no files. The check tool already enforced ids, control codes
(`{...}`), encoding, width, glossary spellings and stub lines: judge translation quality. Your final message is the
report; the controller saves it.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | speaker | JP` / `EN` with +-2 context lines. Read ALL of it,
  in parts if long, until its last line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md`, `docs/synopsis.md`.
- `{nl}` is a line break, `{nl}{page}` a new text box page; other `{...}` codes are timing/colour effects.
- Known: the extracted JP has a few mis-read kanji (惜子 for 侑子 Yuko and similar); the translator's reading of the
  intended word is correct when it fits the scene. Speakers are not marked: infer them from context.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say
  what it means.
- Consistency: glossary names exactly; honorifics kept and hyphenated (Syaoran-kun, Sakura-hime); stable in a scene.
- Jokes and wordplay that lost their punch; stock phrases that read awkwardly in English.
- Voice, against each speaker's style-reference row (Kurogane gruff, Fai breezy with nicknames, Mokona hyper in
  third person, Yuko wry, Sorata's Kansai banter, old men's じゃ/のう): not normalised into neutral prose.
- Naturalness: idiomatic modern English.

## Report
### Issues
#### Critical (meaning reversed, broken grammar, wrong speaker)
#### Important (clear mistranslation, glossary inconsistency, abbreviation, voice flattened, joke dead)
#### Minor (style - deferred to one polish pass)
Each: `id - JP gist - problem - suggested EN` (suggested EN keeps every `{...}` code of the line).
### Assessment
Approved | Needs fixes - one sentence why.
