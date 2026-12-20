"""gfx_title.py: English title-group art (docs/graphics-brief.md): the TSUBASA CHRONICLE wordmark, 'Chapter 1', copyright.

    python -X utf8 tools/gfx_title.py [UNIT ..]      (no UNIT: all nine)

Logo units (bgd_eyecatch01/03/04/05/06 over character art, obj_196 / swf_725 on transparent): the katakana pink fill and
its white outline are found by colour, removed (bgd: filled from the nearest remaining art pixel; obj/swf: transparent,
unless the blue swoosh runs through, then swoosh), and a sheared two-line 'TSUBASA / CHRONICLE' is drawn in the logo's own
pink gradient with a white outline over the swoosh. The swoosh itself stays.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gfx_draw import text_mask  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "work/gfx/src"
OUT = ROOT / "gfx/en"
BOLD = ROOT / "fonts/DejaVuSans-Bold.ttf"
SERIF = ROOT / "fonts/DejaVuSerif-Bold.ttf"
KEY = (255, 0, 255)


def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def near(c, targets, d=14):
    return any(sum((c[i] - t[i]) ** 2 for i in range(3)) <= d * d for t in targets)


HOT = [(238, 8, 139), (238, 32, 148), (238, 57, 164), (238, 57, 156), (246, 90, 172), (246, 123, 189)]
PALE = [(246, 164, 213), (246, 164, 205), (255, 197, 222), (246, 222, 238)]
WHITE = [(255, 255, 255)]
# Only the 3 pure blue swoosh shades belong to the swoosh; grey/blue-grey (148,148,148 / 180,205,213 / 205,222,230)
# are katakana drop shadow / anti-alias and must be erased along with the pink/white glyphs.
SWOOSH = [(106, 205, 246), (98, 189, 230), (98, 189, 222), (82, 164, 197)]

EYECATCH_XOFF = {
    "bgd_eyecatch01": 86,
    "bgd_eyecatch03": 0,
    "bgd_eyecatch04": 0,
    "bgd_eyecatch05": 86,
    "bgd_eyecatch06": 86,
}
_EYECATCH_STAMP = None


def eyecatch_kata_stamp():
    """Exact consensus mask (62x170, y=130..192 relative to x_off) of the katakana + white outline + grey shadow
    shared across all 5 eyecatches, excluding the pure blue swoosh."""
    global _EYECATCH_STAMP
    if _EYECATCH_STAMP is not None:
        return _EYECATCH_STAMP
    crops = []
    for u, xo in EYECATCH_XOFF.items():
        arr = np.array(Image.open(SRC / f"{u}.png").convert("RGB"), dtype=float)
        crops.append(arr[130:192, xo:xo + 170])
    stack = np.stack(crops, axis=0)
    med = np.median(stack, axis=0)
    dist = np.sqrt(((stack - med) ** 2).sum(axis=3))
    d_sort = np.sort(dist, axis=0)
    same = d_sort[3] < 32.0
    is_blue = (med[:, :, 2] - med[:, :, 0] > 35.0) & (med[:, :, 2] > 165.0)
    kata = same & ~is_blue
    # Include the semi-transparent down-right drop shadow (shifted +0..+4 px in x and y) and a 2 px AA fringe,
    # without eating the pure blue swoosh.
    shadow = kata.copy()
    for dy in range(0, 5):
        for dx in range(0, 5):
            if dx == 0 and dy == 0:
                continue
            shifted = np.zeros_like(kata)
            shifted[dy:, dx:] = kata[:kata.shape[0] - dy, :kata.shape[1] - dx]
            shadow |= shifted
    kata = ndimage.binary_dilation(shadow, iterations=2) & ~is_blue
    _EYECATCH_STAMP = kata
    return kata


def logo_mask(a, region, unit=None):
    """Boolean mask of the katakana pink fill + white outline + grey shadow inside region (x0, y0, x1, y1)."""
    h, w, _ = a.shape
    core = np.zeros((h, w), bool)
    x0, y0, x1, y1 = region
    for y in range(y0, y1):
        for x in range(x0, x1):
            c = tuple(int(v) for v in a[y, x])
            if near(c, HOT, 22):
                core[y, x] = True
    if unit in EYECATCH_XOFF:
        xo = EYECATCH_XOFF[unit]
        m = np.zeros((h, w), bool)
        m[130:192, xo:xo + 170] = eyecatch_kata_stamp()
        return m, core & m
    # Transparent logo units (obj_196, swf_725): EVERY non-background, non-SWOOSH pixel is katakana/outline/shadow.
    bg = tuple(int(v) for v in a[0, 0])
    sw = np.zeros((h, w), bool)
    for c in SWOOSH:
        sw |= (a == np.array(c)).all(axis=2)
    is_bg = (a == np.array(bg)).all(axis=2)
    return (~is_bg) & (~sw), core


def shear(mask, k):
    """Slant a PIL '1' mask: top moves right by k px per px of height (italic)."""
    w, h = mask.size
    out = Image.new("1", (w + int(h * k) + 1, h), 0)
    for y in range(h):
        row = mask.crop((0, y, w, y + 1))
        out.paste(row, (int((h - 1 - y) * k), y))
    return out


def wordmark(size_w, size_h, lines=("TSUBASA", "CHRONICLE"), font=BOLD):
    """1-bit sheared wordmark mask fitted into size_w x size_h."""
    best = None
    for sz in range(40, 8, -1):
        ms = [text_mask(t, font, sz) for t in lines]
        w = max(m.width for m in ms)
        gap = max(1, sz // 8)
        h = sum(m.height for m in ms) + gap * (len(ms) - 1)
        if w + int(h * 0.25) <= size_w and h <= size_h:
            best = (ms, w, h, gap)
            break
    ms, w, h, gap = best
    out = Image.new("1", (w, h), 0)
    y = 0
    for m in ms:
        out.paste(m, ((w - m.width) // 2, y))
        y += m.height + gap
    return shear(out, 0.25)


def render_logo(unit, region, transparent):
    im = Image.open(SRC / f"{unit}.png").convert("RGB")
    a = np.array(im)
    a0 = a.copy()
    m, core = logo_mask(a, region, unit=unit)
    ys, xs = np.nonzero(core)
    bx0, bx1 = (int(np.percentile(xs, p)) for p in (1, 99))  # robust to a few stray art pixels
    by0, by1 = (int(np.percentile(ys, p)) for p in (1, 99))
    # remove
    if transparent:
        bg = a[0, 0]
        sw = np.zeros(m.shape, bool)
        for c in SWOOSH:
            sw |= (a == np.array(c)).all(axis=2)
        # swoosh where it runs through the old letters: both sides (row or column) within 10 px are pure blue swoosh
        fill = a.copy()
        for y, x in zip(*np.nonzero(m)):
            l = next((sw[y, x - n] for n in range(1, 11) if x - n >= 0 and not m[y, x - n]), False)
            r = next((sw[y, x + n] for n in range(1, 11) if x + n < m.shape[1] and not m[y, x + n]), False)
            u = next((sw[y - n, x] for n in range(1, 11) if y - n >= 0 and not m[y - n, x]), False)
            d = next((sw[y + n, x] for n in range(1, 11) if y + n < m.shape[0] and not m[y + n, x]), False)
            if (l and r) or (u and d):
                nn = [(y + dy, x + dx) for dy in range(-10, 11) for dx in range(-10, 11)
                      if 0 <= y + dy < m.shape[0] and 0 <= x + dx < m.shape[1] and sw[y + dy, x + dx]]
                yy, xx = min(nn, key=lambda p: (p[0] - y) ** 2 + (p[1] - x) ** 2)
                fill[y, x] = a[yy, xx]
            else:
                fill[y, x] = bg
        a = fill
    else:
        # Inpaint only within the visible art rows (y < 192) so the black letterbox never bleeds upward
        art_m = m[:192, :]
        idx = ndimage.distance_transform_edt(art_m, return_distances=False, return_indices=True)
        a[:192, :] = a[:192, :][idx[0], idx[1]]
    out = Image.fromarray(a.astype("uint8"), "RGB")
    px = out.load()
    # ink gradient: the logo's hot pinks light -> dark, outline white
    cnt = {}
    for c in map(tuple, a0[core]):
        cnt[c] = cnt.get(c, 0) + 1
    ink = sorted((c for c, n in cnt.items() if n >= 12), key=lum, reverse=True)
    white = (255, 255, 255)
    if transparent:
        # obj_196 has OAM parts at y=0..31 only for x>=96, y=32..63 for x=0..255, y=64..95 for x=0..223.
        # Keep the wordmark + 1px white outline strictly inside y=33..80, x=20..222 so zero pixels clip.
        wm = wordmark(198, 44)
        w, h = wm.size
        ox, oy = 121 - w // 2, 33
    else:
        wm = wordmark(bx1 - bx0 + 1, by1 - by0 + 1)
        w, h = wm.size
        ox, oy = (bx0 + bx1) // 2 - w // 2, (by0 + by1) // 2 - h // 2
    wp = wm.load()
    on = {(ox + x, oy + y) for y in range(h) for x in range(w) if wp[x, y]}
    ring = {(x + dx, y + dy) for x, y in on for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - on
    for x, y in ring:
        if 0 <= x < out.width and 0 <= y < out.height:
            px[x, y] = white
    for x, y in on:
        px[x, y] = ink[min(len(ink) - 1, (y - oy) * len(ink) // h)]
    out.save(OUT / f"{unit}.png")
    return (bx0, by0, bx1, by1), len(ink)


def render_chapter(unit="obj_017", text="Chapter 1"):
    """Bubble lettering like the source: pink gradient fill, 2 px blue outline, grey shadow fading down-right."""
    W, H = 144, 32
    for sz in range(30, 8, -1):
        m = text_mask(text, BOLD, sz)
        if m.width + 8 <= W - 2 and m.height + 8 <= H - 2:
            break
    ink = Image.new("1", (W, H), 0)
    ox, oy = (W - m.width) // 2 - 2, (H - m.height) // 2 - 2
    ink.paste(m, (ox, oy))
    a = np.array(ink)
    o1 = ndimage.binary_dilation(a, iterations=1)
    o2 = ndimage.binary_dilation(a, iterations=2)
    body = np.roll(o2, (2, 2), (0, 1))
    out = np.zeros((H, W, 3), "uint8") + np.array(KEY, "uint8")
    for d, c in zip(range(4, 0, -1), [(246, 246, 246), (230, 230, 230), (205, 205, 205), (172, 172, 172)]):
        out[ndimage.binary_dilation(body, iterations=d)] = c
    out[o2] = (189, 189, 255)
    out[o1] = (65, 90, 238)
    ys = np.nonzero(a)[0]
    y0, y1 = ys.min(), ys.max()
    grad = [(255, 255, 255), (255, 230, 255), (255, 213, 255), (255, 189, 255)]
    for y, x in zip(*np.nonzero(a)):
        out[y, x] = grad[min(3, (y - y0) * 4 // (y1 - y0 + 1))]
    Image.fromarray(out, "RGB").save(OUT / f"{unit}.png")


# 5x7 pixel font for the copyright plate (rows 0-6 = cap height; short letters start at row 2)
G = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "a": [".###.", "....#", ".####", "#...#", ".####"],
    "b": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "####."],
    "c": [".###.", "#...#", "#....", "#...#", ".###."],
    "d": ["....#", "....#", ".####", "#...#", "#...#", "#...#", ".####"],
    "e": [".###.", "#...#", "#####", "#....", ".###."],
    "h": ["#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"],
    "i": ["..#..", ".....", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "l": [".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "n": ["####.", "#...#", "#...#", "#...#", "#...#"],
    "o": [".###.", "#...#", "#...#", "#...#", ".###."],
    "p": ["####.", "#...#", "#...#", "#...#", "####.", "#....", "#...."],
    "s": [".####", "#....", ".###.", "....#", "####."],
    "v": ["#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "y": ["#...#", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    "&": [".##..", "#..#.", ".##..", ".#.#.", "#..##", "#..#.", ".##.#"],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "(": ["..#", ".#.", "#..", "#..", "#..", ".#.", "..#"],
    ")": ["#..", ".#.", "..#", "..#", "..#", ".#.", "#.."],
    "@": [".#####.", "#.###.#", "#.#...#", "#.#...#", "#.#...#", "#.###.#", ".#####."],  # the (c) sign
}
DESC = {"p", "y"}  # drawn from row 2 down to row 8
LOW = set("acenosvx")


def render_copyright(unit="obj_195"):
    im = Image.open(SRC / f"{unit}.png").convert("RGB")
    W, H = im.size
    lines = [(22, 4, "@CLAMP/Kodansha/NHK/NEP"), (22, 20, "@ARIKA"), (26, 50, "Developed by ARIKA & Cavia")]
    ink = np.zeros((H, W), bool)
    for x0, y0, t in lines:
        x = x0
        for ch in t:
            if ch == " ":
                x += 3
                continue
            g = G[ch]
            top = 2 if len(g) == 5 or ch in DESC else 0
            for r, row in enumerate(g):
                for c, v in enumerate(row):
                    if v == "#":
                        ink[y0 + top + r, x + c] = True
            x += len(g[0]) + (3 if ch == "@" else 1)  # the outlined sign needs air before the next letter
    ring = ndimage.binary_dilation(ink, structure=np.ones((3, 3), bool)) & ~ink
    out = np.zeros((H, W, 3), "uint8") + np.array(KEY, "uint8")
    out[ring] = (0, 0, 0)
    out[ink] = (255, 255, 255)
    Image.fromarray(out, "RGB").save(OUT / f"{unit}.png")


EXTRA = {"obj_017": render_chapter, "obj_195": render_copyright}

REGIONS = {  # unit -> (search region, transparent)
    "bgd_eyecatch01": ((40, 125, 256, 200), False),
    "bgd_eyecatch03": ((0, 125, 256, 200), False),
    "bgd_eyecatch04": ((0, 125, 256, 200), False),
    "bgd_eyecatch05": ((40, 125, 256, 200), False),
    "bgd_eyecatch06": ((40, 125, 256, 200), False),
    "obj_196": ((0, 0, 256, 96), True),
    "swf_725": ((0, 0, 256, 96), True),
}

if __name__ == "__main__":
    for u in sys.argv[1:] or [*REGIONS, *EXTRA]:
        if u in EXTRA:
            EXTRA[u](u)
        elif u in REGIONS:
            print(u, render_logo(u, *REGIONS[u]))
