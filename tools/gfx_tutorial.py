"""gfx_tutorial.py: English for the tutorial screenshots (bgd_t_*), same wording and lettering as buttons / battle.

    python -X utf8 tools/gfx_tutorial.py [UNIT ..]     (no UNIT: all 14)

Each screenshot is a whole 256x256 bgd; only the baked Japanese labels are replaced. Every colour is snapped to the
colours the unit already uses (selected / dimmed variants get their own ink from the unit's own pixels).
Helpers come from gfx_battle (put, pix_mask, ttf_mask, fit_ttf).
"""
import random
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gfx_draw import text_mask  # noqa: E402
from gfx_battle import fit_ttf, pix_mask, put, ttf_mask  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC, OUT = ROOT / "work/gfx/src", ROOT / "gfx/en"
BOLD, REG = "fonts/DejaVuSans-Bold.ttf", "fonts/DejaVuSans.ttf"


def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


class Shot:
    def __init__(self, unit):
        self.unit = unit
        self.img = Image.open(SRC / f"{unit}.png").convert("RGB")
        self.px = self.img.load()
        self.pal = set(self.img.getdata())

    def snap(self, c):
        return min(self.pal, key=lambda p: sum((p[i] - c[i]) ** 2 for i in range(3)))

    def region(self, x, y, w, h):
        return [self.px[xx, yy] for yy in range(y, y + h) for xx in range(x, x + w)]

    def bright(self, rect, n=8):
        c = Counter(self.region(*rect))
        return max((k for k, v in c.items() if v >= n), key=lum)

    def dark(self, rect, n=4):
        c = Counter(self.region(*rect))
        return min((k for k, v in c.items() if v >= n), key=lum)

    def common(self, pts):
        return Counter(self.px[p] for p in pts).most_common(1)[0][0]

    def rows(self, rect, cols):
        """Refill rect row by row with the commonest colour of the given clean columns of that row."""
        x, y, w, h = rect
        for yy in range(y, y + h):
            f = Counter(self.px[c, yy] for c in cols).most_common(1)[0][0]
            for xx in range(x, x + w):
                self.px[xx, yy] = f

    def rows_neutral(self, rect):
        """Refill rect per row with its commonest light grey (the glyph strokes are dark or cyan, so they drop out)."""
        x, y, w, h = rect
        top = max(map(lum, self.region(*rect)))
        last = None
        for yy in range(y, y + h):
            c = Counter(p for p in (self.px[xx, yy] for xx in range(x, x + w))
                        if max(p) - min(p) < 24 and 0.45 * top < lum(p) <= 0.92 * top)
            last = c.most_common(1)[0][0] if c else last
            for xx in range(x, x + w):
                self.px[xx, yy] = last

    def flat(self, rect, colour=None):
        x, y, w, h = rect
        colour = colour or Counter(self.region(*rect)).most_common(1)[0][0]
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.px[xx, yy] = colour
        return colour

    def texture(self, rect, c1, c2, seed):
        """Gold paper dither of the Start Battle / Edit Deck plaques: runs of 1-3 px alternating c1 / c2."""
        x, y, w, h = rect
        rng = random.Random(seed)
        for yy in range(y, y + h):
            xx, k = x, rng.randint(0, 1)
            while xx < x + w:
                for i in range(rng.choice((1, 2, 2, 3))):
                    if xx + i < x + w:
                        self.px[xx + i, yy] = (c1, c2)[k]
                xx += i + 1
                k ^= 1

    def save(self):
        OUT.mkdir(parents=True, exist_ok=True)
        assert self.pal >= set(self.img.getdata()), self.unit
        self.img.save(OUT / f"{self.unit}.png")


# ---- 決定 -> OK (double01-04, sitagamen05)
def ok_button(s):
    face = (25, 129, 48, 28)
    ink, edge = s.bright((26, 134, 44, 18)), s.dark((26, 132, 46, 22))
    ink = s.bright((16, 132, 10, 20)) if lum(ink) < 100 else ink
    s.rows((25, 132, 48, 24), (74, 75, 76))
    m, _ = fit_ttf("OK", BOLD, 44, 20, 1, smax=15)
    put(s.img, m, 49, 143.5, ink, edge)


# ---- hensyu01/02: バトル開始 / デッキ編集 plaques
def plaques(s):
    for text, top in (("Start Battle", 66), ("Edit Deck", 152)):
        rect = (82, top, 93, 20)
        cnt = Counter(s.region(82, top, 5, 20))
        (c1, _), (c2, _) = cnt.most_common(2)
        ink = s.common([(81, y) for y in range(top, top + 20)])
        edge = s.common([(x, top + 21) for x in range(82, 175)])
        s.texture(rect, c1, c2, top + sum(map(ord, s.unit)))  # str hash() is randomised per run
        for yy in (top + 20, top + 21):  # the old text shadow ran over the bottom rim
            s.flat((83, yy, 92, 1), Counter(s.region(83, yy, 92, 1)).most_common(1)[0][0])
        m, _ = fit_ttf(text, BOLD, 90, 19, 1, smax=15)
        put(s.img, m, 128.5, top + 10, ink, edge)


# ---- hensyu03-06: tabs, names, 編集終了
TABS = {  # name: (text, x of interior, w, dark ink?, source columns)
    "Items": ("Items", 7, 50, False, (7, 8)),
    "ATK1": ("ATK", 91, 30, True, (91, 92, 119, 120)),
    "Deck": ("Deck", 135, 50, False, (135, 136)),
    "ATK2": ("ATK", 219, 30, True, (219, 220, 247, 248)),
}
NAMES = {
    "bgd_t_hensyu03": (["Syaoran"] * 4, ["Sakura", "Touya", "Yukito", None]),
    "bgd_t_hensyu04": (["Syaoran"] * 4, ["Sakura", "Touya", "Yukito", None]),
    "bgd_t_hensyu05": (["Syaoran"] * 4, ["Sakura", "Touya", "Yukito", None]),
    "bgd_t_hensyu06": (["Syaoran"] * 3 + [None], ["Syaoran", "Sakura", "Touya", "Yukito"]),
}


def edit_screen(s):
    for text, x, w, darkink, cols in TABS.values():
        # ink first (the old glyphs still there): dark outline of the glyphs on grey tabs, the white rim on coloured ones
        ink = s.dark((x, 5, w, 12), 3) if darkink else s.common([(xx, 3) for xx in range(x + 3, x + w - 3)])
        if darkink:
            s.rows_neutral((x + 1, 4, w - 1, 14))
        else:
            s.rows((x + 2, 4, w - 2, 13), cols)
        put(s.img, pix_mask(text), x + 1 + w / 2, 11, ink)
    black = s.snap((0, 0, 0))
    for side, names, off in ((0, NAMES[s.unit][0], 0), (1, NAMES[s.unit][1], 144)):
        for i, n in enumerate(names):
            if not n:
                continue
            y = 40 + 32 * i
            s.rows((24 + off, y - 3, 78, 15), (27 + off, 28 + off))  # y-3..y-1: the old kanji spilled onto the bar rim
            m = ttf_mask(n, BOLD, 10)
            put(s.img, m, 55.5 + off, y + 2 + m.height / 2, black)  # cap top at y+2 whatever the descenders
    # 編集終了 -> Done
    ink, edge = s.bright((86, 168, 86, 20)), s.dark((86, 168, 86, 20))
    s.rows((85, 168, 87, 20), (172, 173))
    m, _ = fit_ttf("Done", BOLD, 84, 19, 1, smax=15)
    put(s.img, m, 128.5, 178, ink, edge)


# ---- tokusyu01-03: card with name, world, stats, trigger and ability
def inpaint(s, rect):
    """Erase the neutral (grey / black / white) glyph pixels of a label drawn over art: each takes the nearest clean pixel of its row."""
    x, y, w, h = rect
    snap = [row[:] for row in ([[s.px[xx, yy] for xx in range(x, x + w)] for yy in range(y, y + h)])]
    neutral = lambda c: max(c) - min(c) < 40  # noqa: E731
    for r in range(h):
        row = snap[r]
        for i in range(w):
            if neutral(row[i]):
                for d in range(1, w):
                    cands = [row[j] for j in (i + d, i - d) if 0 <= j < w and not neutral(row[j])]
                    if cands:
                        s.px[x + i, y + r] = cands[0]
                        break


def box(s, cx, cy):
    """Bounds of the black text box around (cx, cy): grow until a saturated frame colour."""
    sat = lambda c: max(c) - min(c) > 70  # noqa: E731
    x0 = x1 = cx
    while not sat(s.px[x0 - 1, cy]):
        x0 -= 1
    while not sat(s.px[x1 + 1, cy]):
        x1 += 1
    y0 = y1 = cy
    while not sat(s.px[cx, y0 - 1]):
        y0 -= 1
    while not sat(s.px[cx, y1 + 1]):
        y1 += 1
    return x0, y0, x1 - x0 + 1, y1 - y0 + 1


def card(s):
    # inks come from the unit's own glyphs (read before erasing) so dimmed variants stay dimmed
    black, white = s.dark((70, 2, 30, 14), 6), s.bright((70, 2, 30, 14), 6)
    s.rows((68, 2, 34, 14), (104, 105))
    put(s.img, ttf_mask("Touya", BOLD, 10), 84, 9, black, white)
    s.rows((101, 16, 62, 15), (98, 99, 164, 165))
    put(s.img, ttf_mask("Clow Country", BOLD, 10), 130, 23, black, white)
    black, white = s.dark((45, 52, 42, 15), 6), s.bright((45, 52, 42, 15), 6)
    for text, y0 in (("Attack", 52), ("Defense", 70)):
        inpaint(s, (45, y0, 42, 15))
        m = ttf_mask(text, REG, 10)
        put(s.img, m, 47 + m.width / 2, y0 + 7, black, white)
    # yellow labels: Trigger / Ability
    for text, top in (("Trigger", 105), ("Ability", 149)):
        brown = s.dark((96, top, 63, 10), 3)
        s.flat((96, top, 63, 10), s.common([(97, y) for y in range(top, top + 10)] + [(158, top + 7)]))
        put(s.img, pix_mask(text, gap=3), 127.5, top + 4.5, brown)
    # black boxes: When drawn / Restore 20 HP
    for text, (cx, cy) in (("When drawn", (128, 125)), ("Restore 20 HP", (128, 168))):
        bx, by, bw, bh = box(s, cx, cy)
        ink = s.bright((bx, by, bw, bh), 6)
        s.flat((bx, by, bw, bh), Counter(s.region(bx, by, bw, bh)).most_common(1)[0][0])
        put(s.img, text_mask(text, ROOT / REG, 9), bx + bw / 2, by + bh / 2, ink)


def run(unit):
    s = Shot(unit)
    if unit.startswith("bgd_t_hensyu0") and unit[-1] in "12":
        plaques(s)
    elif unit.startswith("bgd_t_hensyu"):
        edit_screen(s)
    elif unit.startswith("bgd_t_tokusyu"):
        card(s)
    else:
        ok_button(s)
    s.save()


UNITS = [f"bgd_t_double0{i}" for i in range(1, 5)] + [f"bgd_t_hensyu0{i}" for i in range(1, 7)] + \
        ["bgd_t_sitagamen05"] + [f"bgd_t_tokusyu0{i}" for i in range(1, 4)]

if __name__ == "__main__":
    for u in sys.argv[1:] or UNITS:
        run(u)
