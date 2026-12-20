"""gfx_names.py: name plates (groups names, names2) and world plates (group worlds, obj_509..516) in a 3-px wide
pixel font (cap 5, x-height 4). Reads work/gfx/src/UNIT.png (for size and transparency), writes gfx/en/UNIT.png.

    python -X utf8 tools/gfx_names.py            all units in PLATES
    python -X utf8 tools/gfx_names.py obj_443 .. only these
"""
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MAGENTA = (255, 0, 255)

# glyph rows: 5 rows (row 0 = cap/ascender top, row 4 = baseline), optional 6th row = descender
G = {}


def g(ch, *rows):
    G[ch] = rows


for ch, rows in {
    "A": (".#.", "#.#", "###", "#.#", "#.#"), "B": ("##.", "#.#", "##.", "#.#", "##."),
    "C": (".##", "#..", "#..", "#..", ".##"), "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"), "F": ("###", "#..", "##.", "#..", "#.."),
    "G": (".##", "#..", "#.#", "#.#", ".##"), "H": ("#.#", "#.#", "###", "#.#", "#.#"),
    "I": ("###", ".#.", ".#.", ".#.", "###"), "J": ("..#", "..#", "..#", "#.#", ".#."),
    "K": ("#.#", "#.#", "##.", "#.#", "#.#"), "L": ("#..", "#..", "#..", "#..", "###"),
    "M": ("#...#", "##.##", "#.#.#", "#...#", "#...#"), "N": ("#..#", "##.#", "#.##", "#..#", "#..#"),
    "O": (".#.", "#.#", "#.#", "#.#", ".#."), "P": ("##.", "#.#", "##.", "#..", "#.."),
    "R": ("##.", "#.#", "##.", "#.#", "#.#"), "S": (".##", "#..", ".#.", "..#", "##."),
    "T": ("###", ".#.", ".#.", ".#.", ".#."), "U": ("#.#", "#.#", "#.#", "#.#", "###"),
    "V": ("#.#", "#.#", "#.#", "#.#", ".#."), "W": ("#...#", "#...#", "#.#.#", "##.##", "#...#"),
    "X": ("#.#", "#.#", ".#.", "#.#", "#.#"), "Y": ("#.#", "#.#", ".#.", ".#.", ".#."),
    "Z": ("###", "..#", ".#.", "#..", "###"),
    "a": ("...", "##.", "..#", "#.#", ".##"), "b": ("#..", "#..", "##.", "#.#", "##."),
    "c": ("...", ".##", "#..", "#..", ".##"), "d": ("..#", "..#", ".##", "#.#", ".##"),
    "e": ("...", ".#.", "#.#", "##.", ".##"), "f": (".##", "#..", "##.", "#..", "#.."),
    "g": ("...", ".##", "#.#", ".##", "..#", "##."), "h": ("#..", "#..", "##.", "#.#", "#.#"),
    "i": ("#", ".", "#", "#", "#"), "j": (".#", "..", ".#", ".#", ".#", "#."),
    "k": ("#..", "#..", "#.#", "##.", "#.#"), "l": ("#", "#", "#", "#", "#"),
    "m": (".....", "##.#.", "#.#.#", "#.#.#", "#.#.#"), "n": ("...", "##.", "#.#", "#.#", "#.#"),
    "o": ("...", ".#.", "#.#", "#.#", ".#."), "p": ("...", "##.", "#.#", "##.", "#..", "#.."),
    "q": ("...", ".##", "#.#", ".##", "..#", "..#"), "r": ("..", "##", "#.", "#.", "#."),
    "s": ("...", ".##", "#..", "..#", "##."), "t": (".#.", "###", ".#.", ".#.", ".##"),
    "u": ("...", "#.#", "#.#", "#.#", ".##"), "v": ("...", "#.#", "#.#", "#.#", ".#."),
    "w": (".....", "#...#", "#.#.#", "#.#.#", ".#.#."), "x": ("...", "#.#", ".#.", ".#.", "#.#"),
    "y": ("...", "#.#", "#.#", ".##", "..#", "##."), "z": ("...", "###", "..#", "#..", "###"),
    "'": ("#", "#"), "-": ("...", "...", "...", "##"), ".": ("...", "...", "...", "...", "#"),
    "?": ("##.", "..#", ".#.", "...", ".#."),
}.items():
    G[ch] = rows
# 'Q' unused; space handled in code


def line_w(s):
    return sum(2 if c == " " else len(G[c][0]) for c in s) + sum(0 if c == " " else 1 for c in s) - 1


def line_mask(s):
    """-> (set of (x, y)), width; y 0 = cap top, up to 5 (descender)."""
    pts, x = set(), 0
    for c in s:
        if c == " ":
            x += 2
            continue
        rows = G[c]
        for y, r in enumerate(rows):
            for i, v in enumerate(r):
                if v == "#":
                    pts.add((x + i, y))
        x += len(rows[0]) + 1
    return pts, max(x - 1, 0)


def draw(unit, text, ink, outline, pitch=6, top=None):
    src = Image.open(ROOT / f"work/gfx/src/{unit}.png").convert("RGB")
    W, H = src.size
    out = Image.new("RGB", (W, H), MAGENTA)
    lines = text.split("|")
    top = top if top is not None else (6 if len(lines) == 1 else 2)
    ink_pts, ws = set(), []
    for k, s in enumerate(lines):
        pts, w = line_mask(s)
        ws.append(w)
        if w + 2 > W:
            raise SystemExit(f"{unit}: '{s}' is {w}+2 px wide, plate is {W}")
        ox = (W - w) // 2
        ink_pts |= {(x + ox, y + top + k * pitch) for x, y in pts}
    ys = [y for _, y in ink_pts]
    assert min(ys) >= 1 and max(ys) <= H - 2, (unit, min(ys), max(ys))
    px = out.load()
    for x, y in ink_pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                px[x + dx, y + dy] = outline
    for x, y in ink_pts:
        px[x, y] = ink
    (ROOT / "gfx/en").mkdir(parents=True, exist_ok=True)
    out.save(ROOT / f"gfx/en/{unit}.png")
    return ws


NAMES = """obj_443 Syaoran
obj_444 Sakura
obj_445 Touya
obj_446 Yukito
obj_447 Fujitaka
obj_448 Sakura's Father
obj_449 Landlady
obj_450 Ruin Researcher
obj_451 Citizen
obj_452 Guard
obj_453 Fei Wang's Soldier
obj_454 Kurogane
obj_455 Tomoyo
obj_456 Souma
obj_457 Assassin
obj_458 Dimension Witch
obj_459 Watanuki
obj_460 Maru
obj_461 Moro
obj_462 White Mokona
obj_463 Black Mokona
obj_464 Fai
obj_465 Chii
obj_466 King Ashura
obj_467 Sorata
obj_468 Ara|shi
obj_469 Shogo
obj_470 Kanio
obj_471 Masa|yoshi
obj_472 Kanio's Lackey
obj_473 Kanio's Lackey
obj_474 Royal Guard
obj_475 Primera
obj_476 Fire Kudan
obj_477 Water Kudan
obj_478 Chinese Kudan
obj_479 Dragon Kudan
obj_480 Shell Kudan
obj_481 Wind Kudan
obj_482 Wyvern Kudan
obj_483 Voice Kudan
obj_484 Chun Hyang
obj_485 Tambal
obj_486 Bulgal
obj_487 Kiishim
obj_488 Chenyan
obj_489 Spies
obj_490 Spies
obj_491 Spies
obj_492 Pops
obj_493 Sorcery Soldier
obj_494 Town Hero
obj_495 Soldier
obj_496 Monster
obj_497 Kyle
obj_498 Grosam
obj_499 Princess|Emeraude
obj_500 Young|Man
obj_501 Mayor
obj_502 Shopkeeper
obj_503 Girl
obj_504 Mother
obj_505 Townsperson
obj_506 Boy
obj_507 Fei Wang
obj_508 Xing Huo"""
WORLDS = """obj_509 Clow Country
obj_510 Nihon Country
obj_511 Japan
obj_512 Celes Country
obj_513 Hanshin Republic
obj_514 Nayutaya Country
obj_515 Jade Country
obj_516 ???"""


def main():
    want = set(sys.argv[1:])
    for block, ink, outline in ((NAMES, (255, 255, 255), (16, 16, 16)), (WORLDS, (0, 0, 0), (255, 255, 255))):
        for row in block.splitlines():
            unit, text = row.split(" ", 1)
            if want and unit not in want:
                continue
            print(unit, text, draw(unit, text, ink, outline))


if __name__ == "__main__":
    main()
