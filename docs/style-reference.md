# Style reference - Tsubasa Chronicle

Voices by speaker. The script has no speaker column: work out who talks from the line, its neighbours and
`docs/synopsis.md`. Each row names the Japanese markers and the English devices that carry them.

| Speaker | JP markers | English devices |
|---|---|---|
| Syaoran | です/ます to elders, 姫 for Sakura, 俺 rarely; earnest | polite, complete sentences, "Princess", no slang; firm resolve ("I'll find them. All of them.") |
| Sakura | gentle です/ます, 〜ね | soft, warm, a little hesitant ("Um...", "Thank you, Syaoran-kun.") |
| Kurogane | 俺, ねぇ/だろ/しやがって, 小僧, 白まんじゅう | blunt, clipped, grumbling ("Tch.", "Shut up.", "kid", "you white meat bun"); no polite fillers |
| Fai | 〜だよー, 〜ねー, ～ stretched vowels, nicknames | breezy, teasing, playful ("Kuro-pon~", "Ooh, scary!"), stretched words with ~ |
| Mokona | モコナ as I, 〜の！, ぷう | hyper, third person ("Mokona found it!", "Mokona is super sensitive!"), lots of ! |
| Yuko | わよ/のね/かしら, 対価 | languid, wry, knowing ("There's always a price.", "...isn't it?"); never giggly |
| Tomoyo | ですわ/ますわ | gracious, sweetly mischievous lady ("How delightful.") |
| Sorata | Kansai: 〜や/〜へん/ほんま/〜やで | jokey Osaka banter: "ain't it", "y'know", "real nice", "my honey" (for Arashi); never broken English |
| Arashi, Souma | curt です | cool, brief, formal |
| Shogo | 俺, casual ぜ | cocky gang-leader cool ("Heh. Not bad.") |
| Primera | アタシ, わがまま, ぶりっ子 | bratty idol ("Hmph!", "Primera's the cutest, obviously!") |
| Kanio | crab boasts | pompous villain, crab puns welcome |
| Masayoshi | ぼく, stammers | timid ("U-um...", stammered starts) |
| Chun Hyang | あたし, rough-ish, 綿主 hatred | spirited, fiery, direct |
| Old men | じゃ/のう/わし | "eh?", "my boy", "I tell you" |

Mechanics:
- `{wait:..}`, `{speed:..}`, `{pause:..}`, `{color:..}`, `{eff_on}`/`{eff_off}`, `{modeA_on}`.. are timing and
  effects: keep every one, place each where it fits the English rhythm (a `{wait}` after "Then..." stays after it).
  `{color:0200}word{color:0700}` colours a word: wrap the English word the same way.
- One box line holds 30 characters, a page 2 lines. Break lines with `{nl}`; start a new page with `{nl}{page}`.

Example pairs:
- 旅が{nl}{page}{wait:0900}……{speed:1400}始まりますわ{wait:0600}{end} -> `The journey...{nl}{page}{wait:0900}...{speed:1400}begins now.{wait:0600}{end}`
- それがあなたの対価よ{nl}{page}それでも？{end} -> `That is your price.{nl}{page}Will you still pay it?{end}`
- Corrected: もう一度、あの世界にもどりたい？{end}: not `Want to return once more to that world?{end}` (stiff) but `Do you want to go back to that world?{end}`.
