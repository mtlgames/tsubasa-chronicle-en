"""gfx_swf_attacks.py: group `swf_attacks` (32x32 tiles, one kanji each, animated in sequence).

    python -X utf8 tools/gfx_swf_attacks.py [UNIT ..]

One English word per tile in the hand-made 4x6 pixel caps of tools/gfx_battle.py (PIX), tile's own ink colour with a
1 px black outline. The Japanese tiles are shared between attack names, so each word reads in every name.
"""
import sys

from gfx_battle import BLACK, clear_rect, load, pix_mask, put, save
from gfx_swf_battle import bg_ink

WORDS = {
    294: ".", 295: "EARTH", 296: "DRAGON", 297: "ARRAY", 298: "CIRCLE", 299: "DANCE", 300: "HEAVEN", 301: "DEMON",
    302: "RISING", 303: "DRAGON", 304: "FLASH", 305: "BREAK", 306: "DEMON", 307: "DRAGON", 308: "KING",
    309: "BLADE", 310: "CRAB", 311: "POT", 312: "SPIN", 313: "TURN", 314: "MOVE", 315: "DROP", 316: "EAT",
    317: "GUN", 318: "TURRET",
}


def main(argv):
    for u, w in WORDS.items():
        if argv and f"swf_{u}" not in argv:
            continue
        img = load(f"swf_{u}")
        bg, ink = bg_ink(img)
        clear_rect(img, (0, 0, 32, 32), ",".join(map(str, bg)))
        put(img, pix_mask(w), 16, 16, ink, BLACK)
        save(f"swf_{u}", img)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
