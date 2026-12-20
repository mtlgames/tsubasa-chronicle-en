"""gfx_draw.py: letter English into one graphics unit (docs/graphics-brief.md).

    python -X utf8 tools/gfx_draw.py UNIT "Text" --rect x,y,w,h [--rect ..] [--font fonts/DejaVuSans-Bold.ttf]
        [--size 11] [--ink R,G,B] [--outline R,G,B] [--shadow R,G,B] [--clear row|R,G,B] [--align c|l|r]
        [--base work/gfx/src/UNIT.png] [--out gfx/en/UNIT.png] [--zoom 4]
    python -X utf8 tools/gfx_draw.py UNIT --colours      the source's colours by count (pick ink/outline/clear)

Clears each rect (--clear row: every row of the rect takes the commonest colour of that row's pixels just left and
right of the rect, which keeps gradient bars; or one colour), then draws the text (several lines with "|") centred
in the union of the rects, 1-bit (no antialiasing), with an optional 1 px outline and 1 px shadow. Colours must
be ones the source already uses (its palette); `tools/gfx.py check UNIT` confirms. --size 0 picks the largest size
that fits. Writes --out and a zoomed preview beside it in work/gfx/preview/.
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]


def colour(s):
    return tuple(int(x) for x in s.split(","))


def rects(img, boxes, clear):
    px = img.load()
    w, h = img.size
    for x, y, bw, bh in boxes:
        for yy in range(y, min(y + bh, h)):
            if clear == "row":
                side = [px[xx, yy] for xx in list(range(max(0, x - 3), x)) + list(range(x + bw, min(w, x + bw + 3)))]
                fill = Counter(side).most_common(1)[0][0] if side else px[x, yy]
            else:
                fill = colour(clear)
            for xx in range(x, min(x + bw, w)):
                px[xx, yy] = fill


def text_mask(text, font, size):
    f = ImageFont.truetype(str(font), size, layout_engine=ImageFont.Layout.BASIC)
    lines = text.split("|")
    boxes = [f.getbbox(line, mode="1") for line in lines]
    lh = max(b[3] - b[1] for b in boxes) if boxes else 0
    gap = max(1, size // 6)
    w = max(b[2] - b[0] for b in boxes)
    h = lh * len(lines) + gap * (len(lines) - 1)
    m = Image.new("1", (w + 4, h + 4), 0)
    d = ImageDraw.Draw(m)
    d.fontmode = "1"
    for i, (line, b) in enumerate(zip(lines, boxes)):
        d.text((2 + (w - (b[2] - b[0])) // 2 - b[0], 2 + i * (lh + gap) - min(bb[1] for bb in boxes)), line, 1, font=f)
    return m.crop(m.getbbox()) if m.getbbox() else m


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("unit")
    ap.add_argument("text", nargs="?")
    ap.add_argument("--rect", action="append", default=[])
    ap.add_argument("--font", default="fonts/DejaVuSans-Bold.ttf")
    ap.add_argument("--size", type=int, default=0)
    ap.add_argument("--ink", default="255,255,255")
    ap.add_argument("--outline")
    ap.add_argument("--shadow")
    ap.add_argument("--clear", default="row")
    ap.add_argument("--align", default="c")
    ap.add_argument("--base")
    ap.add_argument("--out")
    ap.add_argument("--zoom", type=int, default=4)
    ap.add_argument("--colours", action="store_true")
    a = ap.parse_args(argv)
    base = Path(a.base or ROOT / f"work/gfx/src/{a.unit}.png")
    img = Image.open(base).convert("RGB")
    if a.colours:
        for c, n in Counter(img.getdata()).most_common():
            print(f"{c[0]},{c[1]},{c[2]}\t{n}")
        return 0
    boxes = [tuple(int(v) for v in r.split(",")) for r in a.rect]
    rects(img, boxes, a.clear)
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[0] + b[2] for b in boxes), max(b[1] + b[3] for b in boxes)
    pad = (1 if a.outline else 0) + (1 if a.shadow else 0)
    sizes = [a.size] if a.size else range(40, 4, -1)
    for size in sizes:
        m = text_mask(a.text, ROOT / a.font if not Path(a.font).is_absolute() else a.font, size)
        if m.width + 2 * pad <= x1 - x0 and m.height + 2 * pad <= y1 - y0:
            break
    else:
        print(f"does not fit at size {sizes[-1]}: {m.size} in {x1 - x0}x{y1 - y0}", file=sys.stderr)
        if not a.size:
            return 1
    ox = {"l": x0 + pad, "r": x1 - pad - m.width}.get(a.align, x0 + (x1 - x0 - m.width) // 2)
    oy = y0 + (y1 - y0 - m.height) // 2
    px, mp = img.load(), m.load()
    on = [(x, y) for y in range(m.height) for x in range(m.width) if mp[x, y]]
    if a.shadow:
        for x, y in on:
            if 0 <= ox + x + 1 + (1 if a.outline else 0) < img.width:
                px[ox + x + 1 + (1 if a.outline else 0), oy + y + 1 + (1 if a.outline else 0)] = colour(a.shadow)
    if a.outline:
        for x, y in on:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if 0 <= ox + x + dx < img.width and 0 <= oy + y + dy < img.height:
                        px[ox + x + dx, oy + y + dy] = colour(a.outline)
    for x, y in on:
        px[ox + x, oy + y] = colour(a.ink)
    out = Path(a.out or ROOT / f"gfx/en/{a.unit}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    prev = ROOT / "work/gfx/preview" / f"{a.unit}.png"
    prev.parent.mkdir(parents=True, exist_ok=True)
    orig = Image.open(base).convert("RGB")
    both = Image.new("RGB", (img.width, img.height * 2 + 2), (0, 0, 0))
    both.paste(orig, (0, 0))
    both.paste(img, (0, img.height + 2))
    both.resize((both.width * a.zoom, both.height * a.zoom), Image.NEAREST).save(prev)
    print(f"{out} (size {size}, text {m.width}x{m.height}); preview {prev}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
