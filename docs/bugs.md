# Playtest and QA reports (phase 9)

Agent playtests on 2026-12-21 (sessions under `work/play/`). Every report line, fixed or ruled.

- [x] wireless messages cut mid-word ("Mokona's looking for p"): reveal and tile-upload counts were the Japanese lengths (`engine_hooks.f2_reveal_sites`)
- [x] Start Battle / Edit Deck plaques: Japanese drop-shadow pixels under the frame (`tools/gfx_battle.py`)
- [x] shop rows: long item names ran under the coin icon (marks and treasures now "X Mark" / "X Treasure", "X Reborn")
- [x] page-wait icon covered the right edge of a page's last letter ("Moro" read "Morc"): `insert.pad_page_ends`
- [x] tutorial said "Confirm button" for the button labelled OK
- [x] tutorial sentence split badly over two pages ("Bring their HP to 0 / first")
- [x] ruled: map label "Kyle's" stays (the `jp` 卿 is a misread of 邸, "residence")
- [x] ruled, game's own behaviour: Feather of Travel has no description (none in the Japanese game)
- [x] ruled, game's own behaviour: full-width digits in reward and level-up boxes and the boot-screen date (formatted by the game code)
- [x] ruled, game's own behaviour: "Developed by ARIKA & Cavia" drawn over the Story Mode banner
- [x] ruled: six-dot ellipses and "Sa- ku- ra" mirror the Japanese pacing
- [x] ruled: Japanese shop signs in background art stay (scenery)
- [x] ruled: map labels "Nanpa Span" (pun on a bridge name), "Chun Hyang", "Kyle's / Dining" (10-cell box)
- [x] ruled: "Young Man" speaker tag wraps onto two lines in the narrow tag box
