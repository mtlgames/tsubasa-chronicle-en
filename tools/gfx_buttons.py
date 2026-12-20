"""gfx_buttons.py: English labels for the button / wireless button units (docs/graphics-brief.md).

    python -X utf8 tools/gfx_buttons.py [UNIT ..]      (no UNIT: every unit this script handles)

Round buttons (80x32, 64x32, 96x32; blue, yellow and pink/wireless variants): all share one face design, a vertical
gradient. The face is rebuilt from a blank donor (obj_136 blue/pink, obj_135 yellow), stretched to the width and
matched to the unit's own palette; then the label is drawn 1-bit with a 1 px outline. Ink (a vertical gradient of
1-4 colours) and outline come from the unit's palette, so each state variant keeps its own colours.
Wood tablets, story banners and the caution plate have their own functions below.
"""
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gfx_draw import text_mask  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/en"
BOLD = ROOT / "fonts/DejaVuSans-Bold.ttf"
REG = ROOT / "fonts/DejaVuSans.ttf"
KEY = (255, 0, 255)

# size -> (face right rim column, text centre x, text centre y, max text width)
ROUND = {
    (80, 32): (70, 37, 12, 56),
    (64, 32): (54, 29, 12, 40),
    (96, 32): (91, 47, 12, 80),
}

YELLOW_OUTLINE = (131, 106, 32)

# unit -> English, from the committed gfx/*.tsv (unit, en, note)
LABELS = {}
for _f in ("buttons", "wireless"):
    for _l in (ROOT / f"gfx/{_f}.tsv").read_text(encoding="utf-8").splitlines():
        _p = _l.split("\t")
        if len(_p) >= 2 and not _l.startswith("#"):
            LABELS[_p[0]] = _p[1]


def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def ink_of(im):
    """(ink colours top->bottom, outline colour, donor unit) for the colour scheme of a round button's palette."""
    pal = set(im.getdata()) - {KEY}
    cyan = [c for c in pal if c[2] >= 240 and c[1] >= 200 and c[0] <= 170]
    pink = [c for c in pal if c[0] >= 240 and c[1] <= 180 and 150 <= c[2] <= 230]
    if cyan:
        return sorted(cyan, key=lum, reverse=True), min(pal, key=lum), "obj_136"
    if pink:
        return sorted(pink, key=lum, reverse=True), nearest(pal, (65, 49, 8)), "obj_136"
    return [(255, 255, 255)], nearest(pal, YELLOW_OUTLINE), "obj_135"


def donor_face(im, ink, donor, edge, rows=(0, 23)):
    """Rebuild the face of im from the blank 80x32 donor, stretched to the width and palette-matched."""
    d = Image.open(SRC / f"{donor}.png").convert("RGB")
    dp = d.load()
    for y in range(2, 22):
        f = Counter(dp[x, y] for x in list(range(11, 15)) + list(range(58, 62))).most_common(1)[0][0]
        for x in range(11, 61):
            dp[x, y] = f
    pal = [c for c in set(im.getdata()) if c != KEY and lum(c) > 130 and c not in ink]
    px = im.load()
    shift = edge - 70  # the donor's right rim is column 70
    top, bottom = rows  # drawn rows of the button; the donor's are 0..23
    for y in range(top + 1, bottom):
        n = y - top
        dy = n if n < 3 else 23 - (bottom - y) if bottom - y < 3 else 3 + (n - 3) * 18 // (bottom - top - 5)
        for x in range(0, edge + 1):
            dx = x if x <= 14 else (30 if x < 58 + shift else x - shift)
            c = dp[dx, dy]
            if c != KEY:
                px[x, y] = min(pal, key=lambda p: sum((p[i] - c[i]) ** 2 for i in range(3)))


def letter(im, text, cx, cy, maxw, ink, outline, font=None, size=None):
    """1-bit text with a 1 px outline, centred on (cx, cy); Bold 14..10 then Regular 12..8 until it fits maxw."""
    tries = [(font, size)] if size else [(BOLD, n) for n in range(14, 9, -1)] + [(REG, n) for n in range(12, 7, -1)]
    for f, s in tries:
        m = text_mask(text, f, s)
        if m.width <= maxw - 2 and m.height <= 14:
            break
    w, h = m.size
    ox, oy = cx - w // 2, cy - h // 2
    mp, px = m.load(), im.load()
    on = {(ox + x, oy + y) for y in range(h) for x in range(w) if mp[x, y]}
    for x, y in {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on:
        px[x, y] = outline
    for x, y in on:
        px[x, y] = ink[min(len(ink) - 1, (y - oy) * len(ink) // h)]
    return f.stem[-4:], s


def round_button(unit, text):
    im = Image.open(SRC / f"{unit}.png").convert("RGB")
    edge, cx, cy, maxw = ROUND[im.size]
    ink, outline, donor = ink_of(im)
    tall = unit in ("obj_262", "obj_263")  # 80x32 sprites whose button is drawn on rows 1..30
    donor_face(im, ink, donor, edge, (1, 30) if tall else (0, 23))
    r = letter(im, text, cx, cy + 5 if tall else cy, maxw, ink, outline)
    im.save(OUT / f"{unit}.png")
    return r


def nearest(pal, c):
    return min(pal, key=lambda p: sum((p[i] - c[i]) ** 2 for i in range(3)))


WOOD_DONOR = "obj_166"  # clean bottom rim / top rows (the wireless copies have text shadow on them)
CREAM = dict(ink=[(255, 246, 222), (246, 238, 197)], outline=(238, 213, 164), shadow=(172, 156, 90))


def wood(unit, text, style=None):
    """96x32 wood tablet: texture rows 2/3 repeated (shifted per row) over the label area, then pink or cream text."""
    im = Image.open(SRC / f"{unit}.png").convert("RGB")
    px = im.load()
    pal = set(im.getdata()) - {KEY}
    if style is None:
        # Use rich pink ink shades (exclude very pale highlight pinks so bold text stays vibrant)
        pink = sorted((c for c in pal if c[0] >= 240 and c[1] <= 130 and 150 <= c[2] <= 230), key=lum, reverse=True)
        if not pink:
            pink = sorted((c for c in pal if c[0] >= 240 and c[1] <= 180 and 150 <= c[2] <= 230), key=lum, reverse=True)
        style = dict(ink=pink, outline=(255, 255, 255), shadow=min(pal, key=lum))
    ink = [nearest(pal, c) for c in style["ink"]]
    outline, shadow = nearest(pal, style["outline"]), nearest(pal, style["shadow"])
    keep = set(ink) | {outline, shadow}
    face = [c for c in pal if c not in keep]
    dn = Image.open(SRC / f"{WOOD_DONOR}.png").convert("RGB")
    if unit.startswith("w4"):
        for y in list(range(2, 4)) + list(range(20, 24)):  # rows the wireless copies have text on: take the donor's
            for x in range(im.width):
                px[x, y] = nearest(face, dn.getpixel((x, y)))
    tex = [[px[x, 2 + k] for x in range(2, im.width - 2)] for k in (0, 1)]
    for y in range(4, 21):
        for x in range(2, im.width - 2):
            px[x, y] = tex[y % 2][(x - 2 + 3 * (y // 2)) % (im.width - 4)]
    maxw = 88
    for f, s in [(BOLD, n) for n in range(14, 9, -1)] + [(REG, n) for n in range(12, 7, -1)]:
        m = text_mask(text, f, s)
        if m.width <= maxw - 4 and m.height <= 14:
            break
    w, h = m.size
    ox, oy = 48 - w // 2, 11 - h // 2
    mp = m.load()
    on = {(ox + x, oy + y) for y in range(h) for x in range(w) if mp[x, y]}
    ring = {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on
    for x, y in {(x + 1, y + 1) for x, y in ring | on} - ring - on:
        px[x, y] = shadow
    for x, y in ring:
        px[x, y] = outline
    for x, y in on:
        px[x, y] = ink[min(len(ink) - 1, (y - oy) * len(ink) // h)]
    im.save(OUT / f"{unit}.png")
    return f.stem[-4:], s


def grey(unit, text):
    """96x32 grey (disabled) round button: face rows taken from the unedge columns, teal text."""
    im = Image.open(SRC / f"{unit}.png").convert("RGB")
    px = im.load()
    pal = set(im.getdata()) - {KEY}
    ink = [nearest(pal, c) for c in [(82, 123, 123), (57, 106, 123), (32, 106, 123), (8, 98, 123)]]
    outline = nearest(pal, (24, 32, 41))
    for y in range(2, 21):  # row 2 too: stray dark pixels of the JP text sit there
        f = Counter(px[x, y] for x in list(range(7, 11)) + list(range(84, 88))).most_common(1)[0][0]
        for x in range(7, 88):
            px[x, y] = f
    r = letter(im, text, 47, 12, 76, ink, outline)
    im.save(OUT / f"{unit}.png")
    return r


C = lambda *t: set(t)  # noqa: E731
# 240x64 story banners: wood, wing (art under the text), border, text colours; ink / outline / shadow of the new label
BANNER = {
    "obj_185": dict(wood=C((205, 189, 106), (246, 197, 106)), wing=C((106, 205, 246), (148, 205, 197)),
                    ink=[(246, 106, 189), (246, 57, 164)], outline=(255, 255, 255)),
    "obj_186": dict(wood=C((205, 189, 106), (246, 197, 106)), wing=C((106, 205, 246)),
                    ink=[(246, 106, 189), (246, 57, 164)], outline=(255, 255, 255)),
    "obj_187": dict(wood=C((213, 131, 131), (205, 106, 98)),
                    wing=C((255, 255, 255)),
                    ink=[(255, 57, 148), (255, 0, 131)], outline=(255, 238, 172)),
}


def banner(unit, text):
    """Wood banner with a wing swoosh under the text: text pixels become wing where the wing runs through, else wood."""
    st = BANNER[unit]
    im = Image.open(SRC / f"{unit}.png").convert("RGB")
    px = im.load()
    pal = set(im.getdata()) - {KEY}
    dark = sorted(pal, key=lum)[:3]  # tablet rim colours (darkest non-black)
    rim = {c for c in dark if c != (0, 0, 0)}
    textc = pal - st["wood"] - st["wing"]  # the tablet rim lies outside X0..Y1
    X0, X1, Y0, Y1 = 5, 226, 19, 58

    def cls(x, y):
        c = px[x, y]
        return "t" if c in textc else "w" if c in st["wing"] else "k" if c in st["wood"] else "r"

    def scan(x, y, dx, dy):
        for n in range(1, 22):
            xx, yy = x + dx * n, y + dy * n
            if not (X0 <= xx <= X1 and Y0 <= yy <= Y1):
                return None
            k = cls(xx, yy)
            if k != "t":
                return px[xx, yy] if k == "w" else None
        return None

    def wood_at(x, y):
        for dx in (0, 5, -5, 11, -11, 17, -17, 23, -23):
            for yy in (20 + y % 3, 55 + y % 2):
                xx = x + dx
                if 0 <= xx < im.width and cls(xx, yy) == "k":
                    return px[xx, yy]
        return min(st["wood"], key=lum)

    todo = [(x, y) for y in range(Y0, Y1 + 1) for x in range(X0, X1 + 1) if cls(x, y) == "t"]
    new = {}
    for x, y in todo:
        l, r, u, d = scan(x, y, -1, 0), scan(x, y, 1, 0), scan(x, y, 0, -1), scan(x, y, 0, 1)
        if l and r:
            new[x, y] = l
        elif u and d:
            new[x, y] = u
        else:
            new[x, y] = wood_at(x, y)
    for (x, y), c in new.items():
        px[x, y] = c
    for sz in range(30, 13, -1):
        m = text_mask(text, BOLD, sz)
        if m.width <= 200 and m.height <= 26:
            break
    w, h = m.size
    ox, oy = 116 - w // 2, 40 - h // 2
    mp = m.load()
    on = {(ox + x, oy + y) for y in range(h) for x in range(w) if mp[x, y]}
    d1 = {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} | on
    ring = {(x + dx, y + dy) for x, y in d1 for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on
    shadow = {(x + 2, y + 2) for x, y in ring | on} - ring - on
    for x, y in shadow:
        if X0 <= x <= X1 and Y0 <= y <= Y1:
            px[x, y] = (0, 0, 0)
    for x, y in ring:
        px[x, y] = nearest(pal, st["outline"])
    ink = [nearest(pal, c) for c in st["ink"]]
    for x, y in on:
        px[x, y] = ink[min(1, (y - oy) * 2 // h)]
    im.save(OUT / f"{unit}.png")
    return sz


def caution(unit, text):
    """Free-standing red-gradient label with a white outline on transparent."""
    im = Image.open(SRC / f"{unit}.png").convert("RGB")
    ink = sorted(set(im.getdata()) - {KEY, (255, 255, 255)}, key=lum, reverse=True)
    im.paste(KEY, (0, 0) + im.size)
    r = letter(im, text, 32, 12, 62, ink, (255, 255, 255))
    im.save(OUT / f"{unit}.png")
    return r


SPECIAL = {
    "obj_192": lambda t: caution("obj_192", t),
    "obj_166": lambda t: wood("obj_166", t),
    "obj_167": lambda t: wood("obj_167", t, CREAM),
    "obj_182": lambda t: wood("obj_182", t),
    "obj_184": lambda t: wood("obj_184", t, CREAM),
    "obj_183": lambda t: grey("obj_183", t),
    **{u: (lambda t, u=u: banner(u, t)) for u in BANNER},
    **{f"w4_{k}": (lambda t, k=k: wood(f"w4_{k}", t)) for k in ("1A196C", "1A1F6C", "1A5750", "1A5D50", "1A6350")},
}


def draw(unit):
    return SPECIAL[unit](LABELS[unit]) if unit in SPECIAL else round_button(unit, LABELS[unit])


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for u in args:
        print(u, LABELS[u], draw(u))
