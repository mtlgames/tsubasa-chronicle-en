"""gfx_screens.py: English for the screens group (bgd_mes_deck, bgd_mes_gomi, bgd_btl_point_bg0).

    python -X utf8 tools/gfx_screens.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SRC, OUT = ROOT / "work/gfx/src", ROOT / "gfx/en"
BLACK, WHITE, EDGE = (16, 16, 16), (255, 255, 255), (32, 24, 57)
GRAD = [(255, 164, 115)] * 3 + [(255, 139, 90)] * 4 + [(255, 98, 65)] * 4 + [(255, 57, 32)] * 3 + [(246, 16, 0)] * 6


def font(name, size):
    return ImageFont.truetype(str(ROOT / "fonts" / name), size, layout_engine=ImageFont.Layout.BASIC)


def mask(img_size, text, f, x, base, align="l"):
    """1-bit mask of one line, baseline at y=base; align l (x = left) or c (x = centre)."""
    m = Image.new("1", img_size, 0)
    d = ImageDraw.Draw(m)
    d.fontmode = "1"
    w = f.getlength(text)
    d.text((round(x - w / 2) if align == "c" else x, base), text, 1, font=f, anchor="ls")
    return m


def paint(img, m, ink, outline=None, shadow=None):
    px, mp = img.load(), m.load()
    on = [(x, y) for y in range(m.height) for x in range(m.width) if mp[x, y]]
    for col, offs in ((shadow, [(1, 1)]), (outline, [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1)])):
        if col:
            for x, y in on:
                for dx, dy in offs:
                    if 0 <= x + dx < img.width and 0 <= y + dy < img.height:
                        px[x + dx, y + dy] = col
    for x, y in on:
        px[x, y] = ink


def message(unit, lines, edge):
    img = Image.open(SRC / f"{unit}.png").convert("RGB")
    d = ImageDraw.Draw(img)
    d.rectangle((12, 21, 243, 46), fill=BLACK)
    d.rectangle((14, 47, 241, 104), fill=BLACK)
    # header: white 1 px outline, red gradient fill by row
    m = mask(img.size, "Caution!", font("DejaVuSans-Bold.ttf", 20), 128, 43, "c")
    bb = m.getbbox()
    paint(img, m, WHITE, WHITE)
    px, mp = img.load(), m.load()
    for y in range(bb[1], bb[3]):
        for x in range(bb[0], bb[2]):
            if mp[x, y]:
                px[x, y] = GRAD[min(y - bb[1], len(GRAD) - 1)]
    f = font("DejaVuSans.ttf", 11)
    for i, t in enumerate(lines):
        paint(img, mask(img.size, t, f, 18, 59 + 14 * i), WHITE, edge)
    img.save(OUT / f"{unit}.png")


def point():
    img = Image.open(SRC / "bgd_btl_point_bg0.png").convert("RGB")
    px = img.load()
    bars = {(131, 255, 123), (255, 238, 131), (131, 197, 255), (0, 0, 0)}
    f = font("DejaVuSans-Bold.ttf", 10)
    # (text, clear rows, baseline) — vertically centered in bars, right edge <= 65 so 2-3 digit stat sprites never overlap
    for text, (y0, y1), base in (("Attack", (93, 105), 100), ("Defense", (120, 133), 128), ("Points Left", (144, 158), 154)):
        for y in range(y0, y1 + 1):
            bar = px[18, y] in bars
            for x in range(19, 97):
                if not bar:
                    px[x, y] = px[x + 100, y]
                else:
                    px[x, y] = px[18, y]
        paint(img, mask(img.size, text, f, 19, base), (57, 65, 65), None, (230, 238, 222))
    img.save(OUT / "bgd_btl_point_bg0.png")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    message("bgd_mes_deck", ["Your deck does not have 16 cards.", "Please make your deck exactly", "16 cards."], (32, 24, 57))
    message("bgd_mes_gomi", ["There are cards in the trash.", "If you finish editing now, the cards", "in the trash will be lost.", "Finish editing?"], (24, 24, 49))
    point()
