# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-20 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). Owner's standing answer (harness prompt). |
| D2 | 2026-12-20 | Romanization source for names | official art, earlier patch, Hepburn | Official English names (Tsubasa: RESERVoir CHRoNiCLE English manga/anime) where they exist, else an earlier fan patch, else Hepburn without macrons. Owner's standing answer. |
| D3 | 2026-12-20 | Credits | stay Japanese, translate | English. Owner's standing answer. |
| D4 | 2026-12-20 | Abbreviations | engine work first (default), abbreviate | Default: engine work first, abbreviate only as flagged last resort. |
| D5 | 2026-12-20 | Graphics text left in Japanese | none (default), list | Translate all (titles, menus, banners, cards); keep the Japanese logo only if it has no official English version. Owner's standing answer. |
| D6 | 2026-12-20 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through checkpoints, report at the end. |
| D7 | 2026-12-20 | Existing saves/savestates | user's saves, none | None provided; build the debug tool as usual. |
| D8 | 2026-12-20 | Review agent | this agent, other | antigravity:gemini-4-neon-high (harness setting; overrides any other choice), via `$SKILL/scripts/review_agent.py`. |
| D9 | 2026-12-20 | Git identity | ask, existing | Existing (set by new-game.ps1); do not change. |
| D10 | 2026-12-21 | Names wider than fixed one-line boxes (10-cell map names, 16-cell card names, 14-cell Wireless card names) | widen boxes (engine work), short forms in those boxes only, abbreviate everywhere | Short forms only in those boxes, listed per row in glossary.md (Clow, Nihon, Celes, Nayutaya, Shirasagi, Lodgings, Hanshin, Ryanban's, Fei Wang Soldier, F.Wang Soldier, Researcher, Witch, Sakura's Dad). Phase 8 visual QA measured the bottom-left map box interior as 76 px (10 cells max with 3 px padding each side) and replaced "Hanshin Cstl"/"Ryanban Cstl" with non-abbreviated short forms. Also エメロード姫 = Emeraude-hime, consistent with Sakura-hime (D1). |
| D11 | 2026-12-21 | Review agent mechanics | review_agent.py (claude/codex/opencode only), direct agy CLI | `tools/review_agy.py` runs `agy -p` with gemini-4-neon-high (D8's agent), read-only by instruction; the skill's review_agent.py rejects the antigravity spec. |