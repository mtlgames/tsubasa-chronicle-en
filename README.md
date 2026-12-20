# Tsubasa Chronicle (Nintendo DS) English translation

Unofficial English fan translation of **Tsubasa Chronicle** (ツバサクロニクル, Nintendo DS, Arika): the source text and
tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow "How to patch" below. This
repository holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a save
helps most.

## How to patch

1. Get your own dump of the Japanese game. It must be exactly this file:
   - 67,108,864 bytes (64 MiB), game code `ATBJ`
   - CRC32 `2F2FBE35`
   - SHA-1 `3b31ac1d2af4b0438fe1de7803e1bbc8d7cb3254`
2. Apply the `.xdelta` file with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher/releases), or:

   ```sh
   xdelta3 -d -s "Tsubasa Chronicle (Japan).nds" Tsubasa_Chronicle_EN_v1.0.xdelta "Tsubasa Chronicle (English).nds"
   ```

3. Run the patched ROM in an emulator or on a flash cart. It was tested in DeSmuME only.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Translated |
| Menus, items, cards, abilities, system and wireless messages | Translated |
| Title screen, menus and banners drawn as graphics | Translated |
| Credits | Translated |
| Voiced lines | Left in Japanese |

Known issues: see [Issues](../../issues). Wireless play was checked on one console only (no two-player test).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ROM

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/tsubasa-chronicle-en
cd tsubasa-chronicle-en
# copy your dump to: rom/Tsubasa Chronicle (Japan).nds   (the build refuses any other dump, see rom.sha1)
python -X utf8 build.py                          # -> build/tsubasa_en.nds
python -X utf8 tools/check.py                    # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` belongs to the game's rights holders and is
included only so the translation can be checked against it. Tsubasa Chronicle is (c) CLAMP / Kodansha and the game's
publisher; this project is not affiliated with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
