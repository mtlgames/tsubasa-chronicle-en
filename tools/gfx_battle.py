"""gfx_battle.py: group `battle` (obj_*) and the shared lettering helpers for swf_battle / swf_attacks.

    python -X utf8 tools/gfx_battle.py [UNIT ..]     redraw the units (all when none) into gfx/en/

Helpers (imported by tools/gfx_swf_battle.py, tools/gfx_swf_attacks.py): PIX (hand-made 4x6 pixel caps), pix_mask,
ttf_mask, put (draw a mask with outline/shadow), clear_rect.
"""
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/en"
MAG = (255, 0, 255)
WHITE, BLACK = (255, 255, 255), (0, 0, 0)

# Hand-made pixel caps, 6 rows high; width = len of a row (4 or 5, I is 3).
_G = {
    "A": ".##.|#..#|#..#|####|#..#|#..#",
    "B": "###.|#..#|###.|#..#|#..#|###.",
    "C": ".###|#...|#...|#...|#...|.###",
    "D": "###.|#..#|#..#|#..#|#..#|###.",
    "E": "####|#...|###.|#...|#...|####",
    "F": "####|#...|###.|#...|#...|#...",
    "G": ".###|#...|#.##|#..#|#..#|.###",
    "H": "#..#|#..#|####|#..#|#..#|#..#",
    "I": "###|.#.|.#.|.#.|.#.|###",
    "J": "...#|...#|...#|...#|#..#|.##.",
    "K": "#..#|#.#.|##..|#.#.|#..#|#..#",
    "L": "#...|#...|#...|#...|#...|####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#",
    "N": "#...#|##..#|#.#.#|#..##|#...#|#...#",
    "O": ".##.|#..#|#..#|#..#|#..#|.##.",
    "P": "###.|#..#|#..#|###.|#...|#...",
    "R": "###.|#..#|#..#|###.|#.#.|#..#",
    "S": ".###|#...|.##.|...#|...#|###.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..",
    "U": "#..#|#..#|#..#|#..#|#..#|.##.",
    "V": "#...#|#...#|#...#|.#.#.|.#.#.|..#..",
    "W": "#...#|#...#|#.#.#|#.#.#|##.##|#...#",
    "X": "#...#|.#.#.|..#..|..#..|.#.#.|#...#",
    "Y": "#...#|.#.#.|..#..|..#..|..#..|..#..",
    "Z": "####|...#|..#.|.#..|#...|####",
    "-": "....|....|####|....|....|....",
    "!": "#|#|#|#|.|#",
    ".": "....|.##.|####|####|.##.|....",  # the middle dot of the attack names (swf_294)
    " ": "...|...|...|...|...|...",
}
PIX = {k: [r for r in v.split("|")] for k, v in _G.items()}


def pix_mask(text, gap=1):
    """1-bit mask (PIL '1' image) of `text` in the pixel caps, tight bbox."""
    cols = []
    for ch in text.upper():
        g = PIX[ch]
        cols.append(g)
    w = sum(len(g[0]) for g in cols) + gap * (len(cols) - 1)
    m = Image.new("1", (w, 6), 0)
    x = 0
    for g in cols:
        for y, row in enumerate(g):
            for i, c in enumerate(row):
                if c == "#":
                    m.putpixel((x + i, y), 1)
        x += len(g[0]) + gap
    return m


def ttf_mask(text, font, size, track=0):
    """1-bit mask of `text` set glyph by glyph (advance + track), tight bbox."""
    f = ImageFont.truetype(str(ROOT / font), size, layout_engine=ImageFont.Layout.BASIC)
    adv = [f.getlength(c) for c in text]
    w = int(sum(adv) + track * len(text)) + 8
    m = Image.new("1", (w, size * 2), 0)
    d = ImageDraw.Draw(m)
    d.fontmode = "1"
    x = 2.0
    for c, a in zip(text, adv):
        d.text((round(x), size // 2), c, 1, font=f)
        x += a + track
    return m.crop(m.getbbox())


def fit_ttf(text, font, w, h, pad, smax=40, smin=5, track=0, k=0):
    for s in range(smax, smin - 1, -1):
        m = ttf_mask(text, font, s, track)
        if k:
            m = skew(m, k)
        if m.width + 2 * pad <= w and m.height + 2 * pad <= h:
            return m, s
    raise SystemExit(f"no fit: {text!r} in {w}x{h}")


def clear_rect(img, box, mode):
    """mode: 'R,G,B' flat | 'side' (commonest of 3 px each side, per row) | 'row' (commonest in the row of the rect)."""
    px = img.load()
    x, y, bw, bh = box
    if mode.startswith("cf:"):  # flat: commonest of the given columns over all rows of the rect
        mode = ",".join(map(str, Counter(px[int(c), yy] for c in mode[3:].split(",") for yy in range(y, y + bh)).most_common(1)[0][0]))
    for yy in range(y, y + bh):
        if mode.startswith("col:"):  # commonest of the given columns in this row
            fill = Counter(px[int(c), yy] for c in mode[4:].split(",")).most_common(1)[0][0]
        elif mode == "side":
            s = [px[xx, yy] for xx in list(range(max(0, x - 3), x)) + list(range(x + bw, min(img.width, x + bw + 3)))]
            fill = Counter(s).most_common(1)[0][0]
        elif mode == "row":
            fill = Counter(px[xx, yy] for xx in range(x, x + bw)).most_common(1)[0][0]
        else:
            fill = tuple(int(v) for v in mode.split(","))
        for xx in range(x, x + bw):
            px[xx, yy] = fill


def skew(m, k):
    """Shear a 1-bit mask to the right going up (italic), slope k px per row."""
    w, h = m.size
    pad = int(h * k) + 1
    big = Image.new("L", (w + pad, h), 0)
    big.paste(m.convert("L"), (0, 0))
    return big.transform(big.size, Image.AFFINE, (1, k, -k * (h - 1), 0, 1, 0), Image.NEAREST).point(lambda v: 255 if v > 127 else 0).convert("1")


def put(img, m, cx, cy, ink, outline=None, shadow=None, r=1):
    """Draw mask m centred at (cx, cy) (floats ok): shadow, outline of radius r, ink (a colour or a list of
    colours, top to bottom bands)."""
    ox, oy = int(round(cx - m.width / 2)), int(round(cy - m.height / 2))
    px, mp = img.load(), m.load()
    on = [(x, y) for y in range(m.height) for x in range(m.width) if mp[x, y]]
    bands = ink if isinstance(ink, list) else [ink]
    ox, oy = int(round(cx - m.width / 2)), int(round(cy - m.height / 2))
    px, mp = img.load(), m.load()
    on = [(x, y) for y in range(m.height) for x in range(m.width) if mp[x, y]]

    def dot(x, y, c):
        if 0 <= x < img.width and 0 <= y < img.height:
            px[x, y] = c

    if shadow:
        for x, y in on:
            dot(ox + x + r * bool(outline) + 1, oy + y + r * bool(outline) + 1, shadow)
    if outline:
        for x, y in on:
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    dot(ox + x + dx, oy + y + dy, outline)
    for x, y in on:
        dot(ox + x, oy + y, bands[y * len(bands) // m.height])


def darkest(img):
    """Darkest palette colour with at least 15 pixels (the plaque's own outline colour)."""
    c = [k for k, n in Counter(img.getdata()).items() if n >= 15 and k != MAG]
    return min(c, key=sum)


# unit: (English, rect x,y,w,h, clear, kind) ; kind: 'pix' | 'bold' | 'reg' | 'serif'
# ink white + palette-darkest outline unless overridden in OVR
PLAQUE = {
    # big plaques: bold TTF
    "obj_295": ("Start Battle", (2, 2, 92, 20), "cf:2,3,92,93", "bold"),
    "obj_296": ("Start Battle", (2, 2, 92, 20), "cf:2,3,92,93", "bold"),
    "obj_297": ("Edit Deck", (2, 2, 92, 20), "cf:2,3,92,93", "bold"),
    "obj_298": ("Edit Deck", (2, 2, 92, 20), "cf:2,3,92,93", "bold"),
    "obj_303": ("Done", (3, 2, 90, 20), "col:91,92", "bold"),
    "obj_304": ("Done", (3, 2, 90, 20), "col:91,92", "bold"),
    "obj_305": ("OK", (3, 2, 33, 20), "pill:obj_303", "bold"),
    "obj_306": ("OK", (3, 2, 33, 20), "pill:obj_304", "bold"),
}
# tabs, 16 px high: pixel caps
_W, _N = (3, 2, 52, 12), (3, 2, 30, 12)  # 58-wide and 36-wide plaques
TABS = {
    "obj_315": ("Items", _W), "obj_318": ("Items", _W),
    "obj_316": ("Deck", _W), "obj_319": ("Deck", _W),
    "obj_317": ("Trash", _W), "obj_320": ("Trash", _W),
    "obj_321": ("ATK", _N), "obj_327": ("ATK", _N),
    "obj_322": ("DEF", _N), "obj_328": ("DEF", _N),
    "obj_323": ("LV", _N), "obj_329": ("LV", _N),
    "obj_324": ("World", _N), "obj_330": ("World", _N),
    "obj_325": ("Name", _N), "obj_331": ("Name", _N),
    "obj_326": ("Rarity", _N), "obj_332": ("Rarity", _N),
}
CREAM = {
    "obj_283": "Please choose a card", "obj_284": "Next", "obj_285": "No discards",
    "obj_286": "No deck", "obj_287": "WIN!!", "obj_288": "LOSE...", "obj_289": "Overtime!",
}


def load(u):
    return Image.open(SRC / f"{u}.png").convert("RGB")


def save(u, img):
    OUT.mkdir(parents=True, exist_ok=True)
    img.save(OUT / f"{u}.png")


def do_cream(u, text):
    img = load(u)
    ink, bg = BLACK, (255, 255, 205)
    clear_rect(img, (1, 1, img.width - 2, img.height - 2), "255,255,205")
    m, s = fit_ttf(text, "fonts/DejaVuSans.ttf", img.width - 8, 22, 0, smax=16)
    put(img, m, img.width / 2, img.height / 2, ink)
    return img


def do_plaque(u, text, rect, clr, kind):
    img = load(u)
    out = darkest(img)
    x, y, w, h = rect
    if clr.startswith("pill:"):
        # Rebuild the rounded pill face cleanly from the clean right margin (col 91) of its 96px sibling (obj_303/304),
        # snapped to the unit's own non-cyan/non-outline pill background palette.
        donor = load(clr.split(":", 1)[1])
        dp = donor.load()
        pal = [c for c in set(img.getdata()) if c != MAG]
        if u == "obj_305":
            # Keep only neutral silver/grey shades (exclude cyan glyph fills & dark glyph outlines)
            bg_pal = [c for c in pal if max(c) - min(c) <= 30 and sum(c) >= 360 and c != WHITE]
        else:
            # Keep only gold shades (exclude pure white glyph fill & very dark glyph outlines)
            bg_pal = [c for c in pal if c != WHITE and sum(c) >= 300]
        px = img.load()
        for yy in range(y, y + h):
            ref = dp[91, yy]
            fill = min(bg_pal, key=lambda p: sum((p[i] - ref[i]) ** 2 for i in range(3)))
            # Respect rounded corners of the 39x24 pill (outer white rim stays untouched)
            for xx in range(x, x + w):
                if px[xx, yy] != MAG and (yy not in (2, 21) or 4 <= xx <= 34):
                    px[xx, yy] = fill
        # Also clean columns 2 and 36 (left & right inner rims) on rows 4..19 where kanji strokes leaked
        for yy in range(4, 20):
            ref = dp[92, yy]
            c = min(bg_pal, key=lambda p: sum((p[i] - ref[i]) ** 2 for i in range(3)))
            px[2, yy] = c
            px[36, yy] = c
    else:
        clear_rect(img, rect, clr)
        if u in ("obj_295", "obj_296", "obj_297", "obj_298"):
            # Clear dark drop-shadow remnants along the bottom border (row 22)
            px = img.load()
            rim = Counter(px[xx, 22] for xx in range(2, 94) if sum(px[xx, 22]) > 200).most_common(1)[0][0]
            for xx in range(2, 94):
                if sum(px[xx, 22]) <= 200:
                    px[xx, 22] = rim
    m, s = fit_ttf(text, "fonts/DejaVuSans-Bold.ttf", w - 4, h - 2, 1, smax=15)
    put(img, m, x + w / 2, y + h / 2, WHITE, out)
    return img


def do_tab(u, text, rect):
    img = load(u)
    x, y, w, h = rect
    out = darkest(img)
    clear_rect(img, rect, "col:2,3,%d,%d" % (x + w - 1, x + w) if w == 52 else "col:2,3,%d" % (x + w))
    m = pix_mask(text)
    assert m.width <= w, (u, m.width, w)
    px = [img.getpixel((xx, yy)) for xx in range(x, x + w) for yy in range(y, y + h)]
    light = sum(sum(c) for c in px) / len(px) / 3 > 150  # dark ink on light plaques, white on dark
    put(img, m, x + w / 2, y + h / 2, out if light else WHITE)  # no outline: 1 px strokes
    return img


DARK, YEL = (49, 57, 57), (255, 230, 0)
TAGS = {"obj_337": "Attack", "obj_341": "Attack", "obj_338": "Defense", "obj_342": "Defense"}
LOGOS = {"obj_519": "Judge", "obj_520": "V-Card Match", "obj_532": "Turn"}
BOLDS = {"obj_549": "Attack", "obj_550": "Defense", "obj_554": "Heal", "obj_555": "Ability Nullified",
         "obj_556": "Shuffle Cards"}
LABELS = {"obj_563": "Trigger", "obj_564": "Ability"}


def do_tag(u, text):
    img = load(u)
    clear_rect(img, (1, 0, 38, 14), "col:40,41")
    put(img, pix_mask(text), 20, 7, DARK, WHITE)
    return img


def do_logo(u, text):
    img = load(u)
    clear_rect(img, (0, 0, img.width, img.height), "255,0,255")
    m, s = fit_ttf(text, "fonts/DejaVuSans-Bold.ttf", img.width - 6, 26, 2, smax=30, k=0.25)
    put(img, m, img.width / 2, img.height / 2 - 1, [(222, 222, 222), (180, 180, 180), (131, 131, 131), (90, 90, 90)],
        WHITE, (41, 41, 41))
    return img


def do_bold(u, text):
    img = load(u)
    clear_rect(img, (0, 0, img.width, img.height), "255,0,255")
    # obj_556's second OAM part (x=23..55) covers only y=8..23, so cap height at 16 (with 2px outline -> 12px ink)
    max_h = 16 if u == "obj_556" else 28
    m, s = fit_ttf(text, "fonts/DejaVuSans-Bold.ttf", img.width - 2, max_h, 2, smax=26)
    put(img, m, img.width / 2, img.height / 2, WHITE, BLACK, r=2)
    return img


def do_label(u, text):
    img = load(u)
    clear_rect(img, (5, 5, 62, 9), "255,230,0")
    clear_rect(img, (5, 14, 62, 1), "148,131,0")  # bottom border row, had kanji strokes in it
    m = pix_mask(text, gap=3)
    put(img, m, 36, 9.5, (74, 0, 0))
    return img


def main(argv):
    todo = set(argv)
    for table, fn in ((TAGS, do_tag), (LOGOS, do_logo), (BOLDS, do_bold), (LABELS, do_label)):
        for u, t in table.items():
            if not todo or u in todo:
                save(u, fn(u, t))
    for u, t in CREAM.items():
        if not todo or u in todo:
            save(u, do_cream(u, t))
    for u, (t, r, c, k) in PLAQUE.items():
        if not todo or u in todo:
            save(u, do_plaque(u, t, r, c, k))
    for u, (t, r) in TABS.items():
        if not todo or u in todo:
            save(u, do_tab(u, t, r))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
