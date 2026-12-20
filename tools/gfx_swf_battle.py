"""gfx_swf_battle.py: group `swf_battle` (32x32 cut-in tiles, one per kanji, shown side by side).

    python -X utf8 tools/gfx_swf_battle.py [UNIT ..]

Each English phrase is split over the tiles of the Japanese phrase; every tile keeps its own ink colour (the commonest
bright non-background colour of the source tile) with a 1 px black outline, 1-bit DejaVu Sans Bold caps. One size per
phrase group (the largest that fits every tile). 力 (swf_291) ends both 攻撃力 and 防御力, so it stays blank and
ATTACK = ATT|ACK, DEFENSE = DEF|ENSE.
"""
import sys
from collections import Counter

from gfx_battle import BLACK, WHITE, MAG, clear_rect, fit_ttf, load, put, save, skew, ttf_mask

BOLD = "fonts/DejaVuSans-Bold.ttf"
# group -> {tile: text}
GROUPS = [
    {289: "ATT", 290: "ACK", 291: "", 292: "DEF", 293: "ENSE"},
    {325: "HE", 326: "AL"},
    {327: "AB", 328: "IL", 329: "IT", 330: "Y", 331: "NUL", 332: "LIF", 333: "IED"},
    {334: "CA", 335: "RD", 336: "", 337: "SH", 338: "UF", 339: "FL", 340: "E"},
    {341: "SE", 342: "AL", 343: "ED", 344: ""},
]


def bg_ink(img):
    c = Counter(img.getdata())
    bg = c.most_common(1)[0][0]
    ink = next(k for k, _ in c.most_common() if k != bg and sum(k) > 200)
    return bg, ink


TRACK = -1  # letter spacing; ENSE needs it to share a size with ATT/ACK/DEF


def tile(u, text, size):
    img = load(f"swf_{u}")
    bg, ink = bg_ink(img)
    clear_rect(img, (0, 0, 32, 32), ",".join(map(str, bg)))
    if text:
        put(img, ttf_mask(text, BOLD, size, TRACK), 16, 16, ink, BLACK)
    return img


def turn():
    img = load("swf_375")
    clear_rect(img, (0, 0, 128, 32), ",".join(map(str, img.getpixel((0, 0)))))
    m, _ = fit_ttf("TURN", BOLD, 126, 29, 2, smax=30, k=0.25)
    put(img, m, 64, 16, [(222, 246, 8), (189, 230, 16), (123, 205, 32)], WHITE, (8, 41, 16))
    return img


def main(argv):
    todo = set(argv)
    for g in GROUPS:
        size = min(
            next(s for s in range(30, 5, -1)
                 if (lambda m: m.width + 2 <= 30 and m.height + 2 <= 28)(ttf_mask(t, BOLD, s, TRACK)))
            for t in g.values() if t
        )
        for u, t in g.items():
            if not todo or f"swf_{u}" in todo:
                save(f"swf_{u}", tile(u, t, size))
    if not todo or "swf_375" in todo:
        save("swf_375", turn())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
