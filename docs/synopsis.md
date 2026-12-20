# Synopsis - Tsubasa Chronicle (NDS, Arika, 2007)

A card-battle RPG retelling of the early Tsubasa: RESERVoir CHRoNiCLE arcs (CLAMP), plus original worlds. Battles are
rock-paper-scissors card duels (Rock / Scissors / Paper; a tie is a "Draw"). The party travels between worlds by
Mokona to recover Princess Sakura's scattered memory feathers. Built from the series and a read of the extracted
script; the script decides wording. All dialogue is in `script/f1_main.json`; `main: A-B` is its string index range
(`sources` "main:N"), roughly story order. Some scenes exist twice (alternate versions: e.g. main 446 and 551).

## Who is who
- **Syaoran** (male): young archaeologist from Clow Country; earnest, polite, quietly determined. Calls Sakura
  "Princess" (姫). Has given up his place in her memories as his price.
- **Sakura** (female): princess of Clow Country; gentle and kind. Lost her memories (feathers); does not remember
  Syaoran's importance to her.
- **Kurogane** (male): ninja from Nihon Country, exiled by Princess Tomoyo to learn true strength; gruff, blunt,
  short-tempered. Calls Mokona "white meat bun" (白まんじゅう), Fai "mage", Syaoran "kid".
- **Fai D. Flowright** (male): wizard from Celes Country, fleeing King Ashura; cheerful, teasing, hides his past.
  Nicknames Kurogane ("Kuro-pon", "Kuro-rin", "Kuro-sama", "Kuro-tan"), "Syaoran-kun", "Sakura-chan".
- **Mokona** (White Mokona): bouncy, cheeky creature that carries the party between worlds and senses feathers.
  Talks about itself as "Mokona". Black Mokona stays with Yuko.
- **Yuko, the Dimension Witch**: grants wishes for a price (対価). Feminine, wry, knowing. Maru and Moro are her
  twin helpers; Watanuki works in her shop. She also runs the continue/game-over scene ("go back to that world?").
- **Fei Wang (Fei Wang Reed)**: the hidden mastermind behind the scattered feathers; Xing Huo serves him.
- **Clow Country**: King Touya (Sakura's brother, protective), High Priest Yukito, Fujitaka (Syaoran's adoptive
  father, archaeologist).
- **Nihon Country**: Princess Tomoyo (polite, playful, ですわ), Souma (her ninja captain).
- **Hanshin Republic**: Sorata (landlord, Kansai banter) and his wife Arashi (cool, curt); Masayoshi (timid boy);
  Shogo Asagi (gang leader, cool); Primera (pop idol, bratty, Shogo's girlfriend); Kanio Ebihara (crab-themed
  villain with lackeys). People there have Kudan (spirit partners).
- **Nayutaya Country** (Koryo-like): Chun Hyang (spirited girl whose town is oppressed), the Ryanban (綿主, the
  tyrant lord, and his son), Tambal, Bulgal, Kiishim; a castle protected by sorcery and a barrier.
- **Jade Country**: Kyle (a doctor who arrived in town; children are disappearing: suspect), Grosam, Princess
  Emeraude (legend of the princess and the feather), the town mayor, the author of the history book.

## Prologue and Clow Country
main: 239-899
Yuko's continue offer (pay half your coins as the price to go back). Clow Country: Syaoran at the ruins, Sakura's
visit, the ruins awaken, Sakura's memories scatter as feathers; the trip to the Witch.

## Nihon and Celes
main: 900-1149
Kurogane in Nihon with Tomoyo and Souma before his exile; Fai fleeing Celes; all arrive at the Witch's shop, pay
their prices and leave with Mokona.

## Hanshin Republic, part 1
main: 1150-2099
Arrival at Sorata and Arashi's lodging; Kudan; Masayoshi; Shogo's gang; Primera; the first feather leads.

## Hanshin Republic, part 2
main: 2100-2989
Kanio Ebihara and his lackeys; Hanshin Castle; the feather in Hanshin; farewell.

## Nayutaya Country, part 1
main: 2990-3849
The town ruled by the Ryanban; Chun Hyang; the castle's sorcery; Tambal, Bulgal, Kiishim.

## Nayutaya Country, part 2
main: 3850-4799
Defeating the Ryanban; the barrier; the feather; leaving for the next world.

## Jade Country, part 1
main: 4800-5499
Arrival in snow-bound Jade Country; disappearing children; Kyle and Grosam; the legend of Princess Emeraude.

## Jade Country, part 2 and finale
main: 5500-6300
The castle, the truth behind the disappearances, the feather, the ending.

## System and menus
main: 0-238
scripts: f1_literals.json f1_secondary.json f1_structs.json f1_lucky.json f2_wireless.json sjis.json ascii.json
Gallery names, BGM list, menus, items, cards, abilities, shops, save prompts, wireless play.
