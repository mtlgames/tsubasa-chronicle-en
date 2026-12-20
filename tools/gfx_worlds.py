"""gfx_worlds.py: the six 128x64 world-name scroll banners (group worlds). Removes the Japanese (black and its grey
anti-alias ramp in the text rect) and refills the paper, then letters the English in DejaVu Sans Bold, 1-bit,
black, one size for all six (the largest that fits the narrowest text rect).

    python -X utf8 tools/gfx_worlds.py [size]
"""
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "fonts/DejaVuSans-Bold.ttf"
# unit: (English, text rect x0, x1) ; text rows 25..43 for all
BANNERS = {
    "obj_658": ("Clow Country", 16, 105),
    "obj_720": ("Nihon Country", 16, 105),
    "obj_730": ("Celes Country", 16, 105),
    "obj_752": ("Hanshin Republic", 16, 105),
    "obj_847": ("Nayutaya Country", 16, 105),
    "obj_894": ("Jade Country", 16, 105),
}
Y0, Y1 = 24, 44
T = (255, 0, 255)


def nearest(pal, c):
    return min(pal, key=lambda p: sum((a - b) ** 2 for a, b in zip(p, c)))


def blank_scroll():
    """Build one clean 128x64 blank scroll from obj_658 (whose kanji sit strictly inside x=25..100, y=23..45,
    never touching the scroll edges or the right-hand brown feather stripes)."""
    im = Image.open(ROOT / "work/gfx/src/obj_658.png").convert("RGB")
    px = im.load()
    src = im.copy().load()
    mask = set()
    for y in range(23, 46):
        for x in range(24, 101):
            r, g, b = px[x, y]
            if (r, g, b) == T:
                continue
            # Keep the scroll's outer dotted border (adjacent to magenta T)
            if any(src[x + dx, y + dy] == T for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                   if 0 <= x + dx < im.width and 0 <= y + dy < im.height):
                continue
            if r + g + b < 680 and r - b <= 45:
                mask.add((x, y))
    for x, y in list(mask):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                xx, yy = x + dx, y + dy
                if 24 <= xx <= 100 and 23 <= yy <= 45 and src[xx, yy] != T:
                    if not any(src[xx + a, yy + b] == T for a in (-1, 0, 1) for b in (-1, 0, 1)
                               if 0 <= xx + a < im.width and 0 <= yy + b < im.height):
                        if src[xx, yy][0] - src[xx, yy][2] <= 45:
                            mask.add((xx, yy))
    for x, y in mask:
        votes = Counter()
        for dy in range(-18, 19):
            for dx in range(-4, 5):
                q = (x + dx, y + dy)
                if q in mask or not (0 <= q[0] < im.width and 0 <= q[1] < im.height) or src[q] == T:
                    continue
                if sum(src[q]) < 600:
                    continue
                votes[src[q]] += 20 - abs(dy) - 2 * abs(dx)
        if not votes:
            votes = Counter(src[x, yy] for yy in range(im.height) if (x, yy) not in mask and src[x, yy] != T)
        px[x, y] = votes.most_common(1)[0][0]
    return im


def textsize(font, s):
    l, t, r, b = font.getbbox(s)
    return r - l, b - t


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    if not size:
        size = 99
        for text, x0, x1 in BANNERS.values():
            s = 16
            while s > 6 and textsize(ImageFont.truetype(str(FONT), s, layout_engine=ImageFont.Layout.BASIC), text)[0] > x1 - x0 + 1:
                s -= 1
            size = min(size, s)
    font = ImageFont.truetype(str(FONT), size, layout_engine=ImageFont.Layout.BASIC)
    print("size", size)
    tmpl = blank_scroll()
    tp = tmpl.load()
    for unit, (text, x0, x1) in BANNERS.items():
        orig = Image.open(ROOT / f"work/gfx/src/{unit}.png").convert("RGB")
        pal = sorted(set(orig.getdata()))
        im = Image.new("RGB", tmpl.size)
        px = im.load()
        cache = {}
        for y in range(tmpl.height):
            for x in range(tmpl.width):
                c = tp[x, y]
                if c not in cache:
                    cache[c] = T if c == T else nearest(pal, c)
                px[x, y] = cache[c]
        mask = Image.new("1", im.size, 0)
        d = ImageDraw.Draw(mask)
        d.fontmode = "1"
        l, t, r, b = font.getbbox(text)
        x = (x0 + x1 + 1 - (r - l)) // 2 - l
        y = (Y0 + Y1 + 1 - (b - t)) // 2 - t
        d.text((x, y), text, font=font, fill=1)
        im.paste((0, 0, 0), mask=mask)
        im.save(ROOT / f"gfx/en/{unit}.png")
        print(unit, text, textsize(font, text))


if __name__ == "__main__":
    main()
