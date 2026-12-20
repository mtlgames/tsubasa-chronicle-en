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
    "obj_658": ("Clow Country", 27, 99),
    "obj_720": ("Nihon Country", 28, 99),
    "obj_730": ("Celes Country", 26, 99),
    "obj_752": ("Hanshin Republic", 1, 124),
    "obj_847": ("Nayutaya Country", 17, 109),
    "obj_894": ("Jade Country", 17, 109),
}
Y0, Y1 = 24, 44
T = (255, 0, 255)


def nearest(pal, c):
    return min(pal, key=lambda p: sum((a - b) ** 2 for a, b in zip(p, c)))


def erase(im, x0, x1):
    """Paper shape (transparent and outline pixels) comes from the Clow scroll, whose Japanese never reaches the
    edge; the paper inside is refilled by a weighted vote of the nearest paper pixels in the same columns."""
    px = im.load()
    ref = Image.open(ROOT / "work/gfx/src/obj_658.png").convert("RGB")
    rp = ref.load()
    pal = sorted(set(im.getdata()))
    mask = set()
    for y in range(Y0, Y1 + 1):
        for x in range(x0, x1 + 1):
            r, g, b = px[x, y]
            if r + g + b < 650 and r - b <= 30:
                mask.add((x, y))
    for x, y in list(mask):  # one-pixel ring: the halo round the strokes
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                r, g, b = px[x + dx, y + dy]
                if (r, g, b) != T and r - b <= 30:
                    mask.add((x + dx, y + dy))
    src = im.copy().load()
    own = {}
    for x, y in mask:
        near = [rp[x + dx, y + dy] == T for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
        if rp[x, y] == T or (any(near) and sum(rp[x, y]) < 450):  # transparent, or the dotted outline
            own[x, y] = nearest(pal, rp[x, y])
    for x, y in mask:
        if (x, y) in own:
            px[x, y] = own[x, y]
            continue
        votes = Counter()
        for dy in range(-14, 15):
            for dx in range(-2, 3):
                q = (x + dx, y + dy)
                if q in mask or not (0 <= q[0] < im.width and 0 <= q[1] < im.height) or src[q] == T:
                    continue
                votes[src[q]] += 16 - abs(dy) - 2 * abs(dx)  # nearer pixels count more
        if not votes:  # whole window masked: take any paper pixel in the column
            votes = Counter(src[x, yy] for yy in range(im.height) if (x, yy) not in mask and src[x, yy] != T)
        px[x, y] = votes.most_common(1)[0][0]


def textsize(font, s):
    l, t, r, b = font.getbbox(s)
    return r - l, b - t


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    if not size:
        size = 99
        for text, x0, x1 in BANNERS.values():
            s = 16
            while s > 6 and textsize(ImageFont.truetype(str(FONT), s), text)[0] > x1 - x0 + 1:
                s -= 1
            size = min(size, s)
    font = ImageFont.truetype(str(FONT), size)
    print("size", size)
    for unit, (text, x0, x1) in BANNERS.items():
        im = Image.open(ROOT / f"work/gfx/src/{unit}.png").convert("RGB")
        if unit == "obj_752":  # its first and last glyphs overhang the paper: borrow both ends from the Clow scroll
            ref = Image.open(ROOT / "work/gfx/src/obj_658.png").convert("RGB")
            pal = sorted(set(im.getdata()))
            for y in range(22, 47):
                for x in list(range(0, 9)) + list(range(108, 128)):
                    im.putpixel((x, y), nearest(pal, ref.getpixel((x, y))))
        erase(im, x0, x1)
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
