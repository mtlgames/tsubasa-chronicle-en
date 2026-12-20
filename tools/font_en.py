"""font_en.py: English 16x16 4bpp OBJ pixel font and digraph encoder for Tsubasa Chronicle (NDS).

Font 1 glyphs are 16x16 4bpp NDS OBJ sprites (four 8x8 tiles: TL, TR, BL, BR = 128 bytes).
Original Font 1 uses palette index 0 (transparent), index 1 (1px black outline), and
indices 9..15..12 as a vertical gradient across body rows y=1..11 (11px tall body, 13px with outline).

Glyph ID allocation (all within 15-bit < 0x8000, using extended VRAM cache up to 0x14E1 = 5,346 slots):
  0x0000          original fullwidth blank space (preserved for code & data tables)
  0x0001..0x000A  original digits 0..9 (preserved for hardcoded `digit + 1` code callers)
  0x000B          original slash '/' (preserved for date separator & digit lookup table)
  0x000C..0x007F  fixed single-char English glyphs (advance +7px in hooked string/dialogue renderers):
                    0x000C..0x006A = ASCII 0x20..0x7E (95 chars)
                    0x006B..0x0070 = extras: '…', '—', '♪', '♥', '★', '×'
  0x0080..0x14E1  dynamically allocated 2-char digraph glyphs (5,218 slots, advance +14px)

All glyph bitmaps below were drawn from scratch for this project (MIT licence, see docs/fonts.md).
"""
from __future__ import annotations

import re
import struct
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

# Palette gradient matching original Font 1 glyphs (rows y=1..11, 0-indexed inside 16x16 cell)
GRADIENT = [9, 10, 11, 12, 13, 14, 15, 15, 14, 13, 12]
OUTLINE_IDX = 1

SINGLE_BASE = 0x000C
DIGRAPH_BASE = 0x0080
MAX_GLYPH_ID = 0x14E1  # 0x04E1 original + 4096 extended cache slots
MAX_DIGRAPHS = MAX_GLYPH_ID - DIGRAPH_BASE + 1

EXTRAS = "…—♪♥★×"
SINGLE_CHARS = [chr(c) for c in range(0x20, 0x7F)] + list(EXTRAS)
SINGLE_ID: Dict[str, int] = {ch: SINGLE_BASE + i for i, ch in enumerate(SINGLE_CHARS)}
assert max(SINGLE_ID.values()) <= 0x007F

# 11-row (y=1..11) pixel bitmaps for each English character.
# Width is 1..6 px (most letters 5px, wide M/W/m/w 6px, narrow i/l/I/./,/!/' 2..4px).
# Baseline is row 9 (0-indexed within 0..10), descenders use row 10, caps use rows 1..9 (9px tall),
# lowercase x-height uses rows 3..9 (7px tall), ascenders use rows 1..9.
GLYPHS: Dict[str, List[str]] = {
    " ": ["...", "...", "...", "...", "...", "...", "...", "...", "...", "...", "..."],
    "!": [".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "...", ".#.", ".#.", "...", "..."],
    '"': [".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", ".....", ".....", ".....", ".....", "....."],
    "#": [".....", ".#.#.", ".#.#.", "#####", ".#.#.", ".#.#.", "#####", ".#.#.", ".#.#.", ".....", "....."],
    "$": ["..#..", ".####", "#.#..", "#.#..", ".###.", "..#.#", "..#.#", "####.", "..#..", ".....", "....."],
    "%": [".....", "##..#", "##.#.", "..#..", ".#...", "#..##", "#..##", ".....", ".....", ".....", "....."],
    "&": [".....", ".##..", "#..#.", "#..#.", ".##..", "#.##.", "#..#.", "#..#.", ".##.#", ".....", "....."],
    "'": [".#.", ".#.", ".#.", "...", "...", "...", "...", "...", "...", "...", "..."],
    "(": ["..#", ".#.", ".#.", "#..", "#..", "#..", "#..", ".#.", ".#.", "..#", "..."],
    ")": ["#..", ".#.", ".#.", "..#", "..#", "..#", "..#", ".#.", ".#.", "#..", "..."],
    "*": [".....", ".....", "..#..", "#.#.#", ".###.", "#.#.#", "..#..", ".....", ".....", ".....", "....."],
    "+": [".....", ".....", "..#..", "..#..", "#####", "..#..", "..#..", ".....", ".....", ".....", "....."],
    ",": ["...", "...", "...", "...", "...", "...", "...", ".#.", ".#.", "#..", "..."],
    "-": ["....", "....", "....", "....", "####", "....", "....", "....", "....", "....", "...."],
    ".": ["...", "...", "...", "...", "...", "...", "...", "##.", "##.", "...", "..."],
    "/": ["....#", "...#.", "...#.", "..#..", "..#..", ".#...", ".#...", "#....", "#....", ".....", "....."],
    "0": [".....", ".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###.", ".....", "....."],
    "1": ["....", "..#.", ".##.", "..#.", "..#.", "..#.", "..#.", "..#.", ".###", "....", "...."],
    "2": [".....", ".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#....", "#####", ".....", "....."],
    "3": [".....", ".###.", "#...#", "....#", "..##.", "....#", "....#", "#...#", ".###.", ".....", "....."],
    "4": [".....", "...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#.", "...#.", ".....", "....."],
    "5": [".....", "#####", "#....", "####.", "....#", "....#", "....#", "#...#", ".###.", ".....", "....."],
    "6": [".....", ".###.", "#....", "#....", "####.", "#...#", "#...#", "#...#", ".###.", ".....", "....."],
    "7": [".....", "#####", "....#", "...#.", "..#..", "..#..", ".#...", ".#...", ".#...", ".....", "....."],
    "8": [".....", ".###.", "#...#", "#...#", ".###.", "#...#", "#...#", "#...#", ".###.", ".....", "....."],
    "9": [".....", ".###.", "#...#", "#...#", ".####", "....#", "....#", "...#.", ".##..", ".....", "....."],
    ":": ["...", "...", "...", ".#.", ".#.", "...", "...", ".#.", ".#.", "...", "..."],
    ";": ["...", "...", "...", ".#.", ".#.", "...", "...", ".#.", ".#.", "#..", "..."],
    "<": ["....", "...#", "..#.", ".#..", "#...", ".#..", "..#.", "...#", "....", "....", "...."],
    "=": [".....", ".....", ".....", "#####", ".....", ".....", "#####", ".....", ".....", ".....", "....."],
    ">": ["....", "#...", ".#..", "..#.", "...#", "..#.", ".#..", "#...", "....", "....", "...."],
    "?": [".....", ".###.", "#...#", "....#", "...#.", "..#..", "..#..", ".....", "..#..", ".....", "....."],
    "@": [".....", ".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", "#...#", ".###.", ".....", "....."],
    "A": [".....", "..#..", ".#.#.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", ".....", "....."],
    "B": [".....", "####.", "#...#", "#...#", "####.", "#...#", "#...#", "#...#", "####.", ".....", "....."],
    "C": [".....", ".###.", "#...#", "#....", "#....", "#....", "#....", "#...#", ".###.", ".....", "....."],
    "D": [".....", "####.", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "####.", ".....", "....."],
    "E": [".....", "#####", "#....", "#....", "####.", "#....", "#....", "#....", "#####", ".....", "....."],
    "F": [".....", "#####", "#....", "#....", "####.", "#....", "#....", "#....", "#....", ".....", "....."],
    "G": [".....", ".###.", "#...#", "#....", "#..##", "#...#", "#...#", "#...#", ".###.", ".....", "....."],
    "H": [".....", "#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#", "#...#", ".....", "....."],
    "I": ["...", "###", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."],
    "J": [".....", "..###", "...#.", "...#.", "...#.", "...#.", "#..#.", "#..#.", ".##..", ".....", "....."],
    "K": [".....", "#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#", "#...#", ".....", "....."],
    "L": [".....", "#....", "#....", "#....", "#....", "#....", "#....", "#....", "#####", ".....", "....."],
    "M": ["......", "#....#", "##..##", "#.##.#", "#.##.#", "#....#", "#....#", "#....#", "#....#", "......", "......"],
    "N": [".....", "#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#", "#...#", ".....", "....."],
    "O": [".....", ".###.", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.", ".....", "....."],
    "P": [".....", "####.", "#...#", "#...#", "####.", "#....", "#....", "#....", "#....", ".....", "....."],
    "Q": [".....", ".###.", "#...#", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#", ".....", "....."],
    "R": [".....", "####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#", "#...#", ".....", "....."],
    "S": [".....", ".###.", "#...#", "#....", ".###.", "....#", "....#", "#...#", ".###.", ".....", "....."],
    "T": [".....", "#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", "..#..", ".....", "....."],
    "U": [".....", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###.", ".....", "....."],
    "V": [".....", "#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#..", ".....", "....."],
    "W": ["......", "#....#", "#....#", "#....#", "#....#", "#.##.#", "#.##.#", "##..##", "#....#", "......", "......"],
    "X": [".....", "#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#", "#...#", ".....", "....."],
    "Y": [".....", "#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#..", "..#..", ".....", "....."],
    "Z": [".....", "#####", "....#", "...#.", "..#..", ".#...", "#....", "#....", "#####", ".....", "....."],
    "[": [".##", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".##", "..."],
    "\\": ["#....", "#....", ".#...", ".#...", "..#..", "..#..", "...#.", "...#.", "....#", ".....", "....."],
    "]": ["##.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "##.", "..."],
    "^": ["..#..", ".#.#.", "#...#", ".....", ".....", ".....", ".....", ".....", ".....", ".....", "....."],
    "_": [".....", ".....", ".....", ".....", ".....", ".....", ".....", ".....", ".....", "#####", "....."],
    "`": [".#.", "..#", "...", "...", "...", "...", "...", "...", "...", "...", "..."],
    "a": [".....", ".....", ".....", ".###.", "....#", ".####", "#...#", "#..##", ".##.#", ".....", "....."],
    "b": [".....", "#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#", "####.", ".....", "....."],
    "c": [".....", ".....", ".....", ".###.", "#...#", "#....", "#....", "#...#", ".###.", ".....", "....."],
    "d": [".....", "....#", "....#", ".####", "#...#", "#...#", "#...#", "#...#", ".####", ".....", "....."],
    "e": [".....", ".....", ".....", ".###.", "#...#", "#####", "#....", "#...#", ".###.", ".....", "....."],
    "f": ["....", "..##", ".#..", ".#..", "####", ".#..", ".#..", ".#..", ".#..", "....", "...."],
    "g": [".....", ".....", ".....", ".####", "#...#", "#...#", "#...#", ".####", "....#", ".###.", "....."],
    "h": [".....", "#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#", "#...#", ".....", "....."],
    "i": ["...", ".#.", "...", "##.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."],
    "j": ["....", "..#.", "....", ".##.", "..#.", "..#.", "..#.", "..#.", "#.#.", ".#..", "...."],
    "k": [".....", "#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#", ".....", "....."],
    "l": ["...", "##.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "###", "...", "..."],
    "m": ["......", "......", "......", "##.##.", "#.##.#", "#.##.#", "#.##.#", "#....#", "#....#", "......", "......"],
    "n": [".....", ".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#", "#...#", ".....", "....."],
    "o": [".....", ".....", ".....", ".###.", "#...#", "#...#", "#...#", "#...#", ".###.", ".....", "....."],
    "p": [".....", ".....", ".....", "####.", "#...#", "#...#", "#...#", "####.", "#....", "#....", "....."],
    "q": [".....", ".....", ".....", ".####", "#...#", "#...#", "#...#", ".####", "....#", "....#", "....."],
    "r": [".....", ".....", ".....", "#.##.", "##..#", "#....", "#....", "#....", "#....", ".....", "....."],
    "s": [".....", ".....", ".....", ".####", "#....", ".###.", "....#", "....#", "####.", ".....", "....."],
    "t": ["....", ".#..", ".#..", "####", ".#..", ".#..", ".#..", ".#.#", "..#.", "....", "...."],
    "u": [".....", ".....", ".....", "#...#", "#...#", "#...#", "#...#", "#..##", ".##.#", ".....", "....."],
    "v": [".....", ".....", ".....", "#...#", "#...#", "#...#", ".#.#.", ".#.#.", "..#..", ".....", "....."],
    "w": ["......", "......", "......", "#....#", "#....#", "#.##.#", "#.##.#", "##..##", "#....#", "......", "......"],
    "x": [".....", ".....", ".....", "#...#", ".#.#.", "..#..", "..#..", ".#.#.", "#...#", ".....", "....."],
    "y": [".....", ".....", ".....", "#...#", "#...#", "#...#", "#...#", ".####", "....#", ".###.", "....."],
    "z": [".....", ".....", ".....", "#####", "...#.", "..#..", ".#...", "#....", "#####", ".....", "....."],
    "{": ["..##", ".#..", ".#..", ".#..", "#...", ".#..", ".#..", ".#..", ".#..", "..##", "...."],
    "|": [".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", ".#.", "..."],
    "}": ["##..", "..#.", "..#.", "..#.", "...#", "..#.", "..#.", "..#.", "..#.", "##..", "...."],
    "~": [".....", ".....", ".....", ".##.#", "#..#.", ".....", ".....", ".....", ".....", ".....", "....."],
    # Extras
    "…": [".....", ".....", ".....", ".....", ".....", ".....", ".....", "#.#.#", "#.#.#", ".....", "....."],
    "—": [".....", ".....", ".....", ".....", "#####", ".....", ".....", ".....", ".....", ".....", "....."],
    "♪": [".....", "..###", "..#.#", "..#..", "..#..", "..#..", ".##..", "###..", ".##..", ".....", "....."],
    "♥": [".....", ".....", ".#.#.", "#####", "#####", ".###.", "..#..", ".....", ".....", ".....", "....."],
    "★": [".....", "..#..", "..#..", "#####", ".###.", ".#.#.", "#...#", ".....", ".....", ".....", "....."],
    "×": [".....", ".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", ".....", ".....", "....."],
}

# Verify every single glyph bitmap is 11 rows, rectangular, width <= 6
for _ch in SINGLE_CHARS:
    assert _ch in GLYPHS, f"missing bitmap for {_ch!r}"
    _rows = GLYPHS[_ch]
    assert len(_rows) == 11, f"bad row count for {_ch!r}: {len(_rows)}"
    _w = len(_rows[0])
    assert 1 <= _w <= 6 and all(len(r) == _w for r in _rows), f"bad width for {_ch!r}"


def _draw_body(mask: List[List[bool]], ch: str, x0: int) -> None:
    rows = GLYPHS[ch]
    for ry, row in enumerate(rows):
        y = 1 + ry  # body sits on y=1..11, outline can reach y=0..12
        for rx, px in enumerate(row):
            if px == "#":
                x = x0 + rx
                if 0 <= x < 16 and 0 <= y < 16:
                    mask[y][x] = True


def _render_mask_to_4bpp(mask: List[List[bool]]) -> bytes:
    """Apply 4-connected + crisp outline (index 1) and vertical gradient body (GRADIENT), pack to 128-byte 4bpp OBJ."""
    grid = [[0] * 16 for _ in range(16)]
    # 1. Outline around body pixels (4-connected + diagonal only where two orthogonal neighbors are body, or clean 8-connected?
    #    8-connected gives crisp readable shadow on dark & light backgrounds alike, matching original Japanese Font 1!)
    for y in range(16):
        for x in range(16):
            if mask[y][x]:
                continue
            hit = False
            for dy in (-1, 0, 1):
                ny = y + dy
                if ny < 0 or ny >= 16:
                    continue
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx = x + dx
                    if 0 <= nx < 16 and mask[ny][nx]:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                grid[y][x] = OUTLINE_IDX
    # 2. Fill body with native vertical gradient
    for y in range(16):
        g_idx = GRADIENT[max(0, min(len(GRADIENT) - 1, y - 1))]
        for x in range(16):
            if mask[y][x]:
                grid[y][x] = g_idx
    # 3. Pack four 8x8 4bpp tiles (TL, TR, BL, BR)
    out = bytearray(128)
    for t in range(4):
        tx = (t % 2) * 8
        ty = (t // 2) * 8
        base = t * 32
        for y in range(8):
            row = grid[ty + y]
            for x in range(4):
                lo = row[tx + x * 2] & 0xF
                hi = row[tx + x * 2 + 1] & 0xF
                out[base + y * 4 + x] = lo | (hi << 4)
    return bytes(out)


def render_single(ch: str) -> bytes:
    """Render a single English character on the left half (x=0..6) of a 16x16 4bpp sprite."""
    mask = [[False] * 16 for _ in range(16)]
    w = len(GLYPHS[ch][0])
    # Center narrow glyphs inside cols 1..5 (body x0 = 1 + (5 - w)//2, clamped >= 1)
    x0 = 1 if w >= 5 else 1 + (5 - w) // 2
    _draw_body(mask, ch, x0)
    return _render_mask_to_4bpp(mask)


def render_digraph(c1: str, c2: str) -> bytes:
    """Render a 2-character digraph inside cols 0..14 of a 16x16 4bpp sprite (pitch +14px)."""
    mask = [[False] * 16 for _ in range(16)]
    w1 = len(GLYPHS[c1][0])
    w2 = len(GLYPHS[c2][0])
    # Left slot occupies body x=1..6 (pitch 7), right slot occupies body x=8..13 (pitch 7).
    # For narrow c1 (<=4) + wide c2 (6), nudge c2 left by 1px for balanced kerning.
    x1 = 1 if w1 >= 5 else 1 + (5 - w1) // 2
    x2 = 8 if w2 >= 5 else 8 + (5 - w2) // 2
    if w1 <= 3 and w2 == 6:
        x2 = 7
    if x1 + w1 > 7:
        x1 = 1
    if x2 + w2 > 14:
        x2 = 14 - w2
    _draw_body(mask, c1, x1)
    _draw_body(mask, c2, x2)
    return _render_mask_to_4bpp(mask)


# Control token parsing for Font 1 strings (matches tbl/jp.tbl exactly!)
CTRL_CODES = {
    "color": (0x8000, 1),
    "wait": (0x8010, 1),
    "speed": (0x8020, 1),
    "eff_on": (0x8030, 0),
    "eff_off": (0x8031, 0),
    "scale": (0x8040, 1),
    "scale_reset": (0x8041, 0),
    "noop": (0x8050, 0),
    "give": (0x8060, 3),
    "event": (0x8061, 3),
    "cmd70": (0x8070, 2),
    "opt_begin": (0x8080, 1),
    "opt_end": (0x8081, 1),
    "fx_on": (0x8090, 1),
    "fx_off": (0x8091, 0),
    "modeA_on": (0x80A0, 0),
    "modeA_off": (0x80A1, 0),
    "modeB_on": (0x80B0, 0),
    "modeB_off": (0x80B1, 0),
    "sync": (0x80C0, 0),
    "pause": (0x80C1, 1),
    "nl": (0x80E0, 0),
    "page": (0x80E1, 0),
    "nl2": (0x80F0, 0),
    "end": (0xFFFF, 0),
}
TOKEN_RE = re.compile(r"\{([a-zA-Z0-9_]+)(?::([0-9A-Fa-f]+))?\}")


def tokenize_f1(text: str) -> List[Tuple[str, object]]:
    """Split Font 1 text into ('ctrl', (code, raw_arg_bytes)) and ('text', str) segments."""
    out: List[Tuple[str, object]] = []
    pos = 0
    for m in TOKEN_RE.finditer(text):
        if m.start() > pos:
            out.append(("text", text[pos:m.start()]))
        name, arg_hex = m.group(1), m.group(2)
        if name not in CTRL_CODES:
            raise ValueError(f"Unknown Font 1 control token: {m.group(0)!r}")
        code, n_u16 = CTRL_CODES[name]
        if n_u16 == 0:
            if arg_hex is not None:
                raise ValueError(f"Control {name!r} takes no args: {m.group(0)!r}")
            out.append(("ctrl", (code, b"")))
        else:
            if not arg_hex or len(arg_hex) != n_u16 * 4:
                raise ValueError(f"Control {name!r} needs {n_u16*4} hex digits: {m.group(0)!r}")
            out.append(("ctrl", (code, bytes.fromhex(arg_hex))))
        pos = m.end()
    if pos < len(text):
        out.append(("text", text[pos:]))
    return out


class DigraphAllocator:
    """Allocates deterministic Font 1 digraph glyph IDs (0x0080..0x14E1) for a full script build."""

    def __init__(self) -> None:
        self.pair_to_id: Dict[str, int] = {}
        self.id_to_pair: Dict[int, str] = {}

    def _pair_id(self, pair: str) -> int:
        gid = self.pair_to_id.get(pair)
        if gid is None:
            gid = DIGRAPH_BASE + len(self.pair_to_id)
            if gid > MAX_GLYPH_ID:
                raise RuntimeError(f"Font 1 digraph table overflow (> {MAX_DIGRAPHS} unique pairs)")
            self.pair_to_id[pair] = gid
            self.id_to_pair[gid] = pair
        return gid

    def encode_f1(self, text: str, force_single: bool = False) -> bytes:
        """Encode an English Font 1 string (with {ctrl} tokens and {end}) into u16 LE bytes.

        Runs of plain text are greedily packed into 2-char digraphs (+14px); an odd trailing
        character uses its fixed single-char glyph 0x000C..0x007F (+7px).
        """
        out = bytearray()
        has_end = False
        for kind, payload in tokenize_f1(text):
            if kind == "ctrl":
                code, arg_bytes = payload  # type: ignore[misc]
                out += struct.pack("<H", code) + arg_bytes
                if code == 0xFFFF:
                    has_end = True
            else:
                s: str = payload  # type: ignore[assignment]
                for ch in s:
                    if ch not in SINGLE_ID:
                        raise ValueError(f"Unencodable Font 1 char {ch!r} (U+{ord(ch):04X}) in {text!r}")
                if force_single:
                    for ch in s:
                        out += struct.pack("<H", SINGLE_ID[ch])
                else:
                    i = 0
                    n = len(s)
                    while i + 1 < n:
                        gid = self._pair_id(s[i:i + 2])
                        out += struct.pack("<H", gid)
                        i += 2
                    if i < n:
                        out += struct.pack("<H", SINGLE_ID[s[i]])
        if not has_end:
            out += struct.pack("<H", 0xFFFF)
        return bytes(out)

    def build_glyph_bank(self, orig_glyph_bank: bytes) -> Tuple[bytes, int]:
        """Return (new_glyph_bank_bytes, total_glyph_count).

        Keeps original slots 0x0000..0x000B untouched, writes single-char glyphs at 0x000C..0x007F,
        and writes all allocated digraph glyphs at 0x0080..max_id.
        """
        orig_count = len(orig_glyph_bank) // 128
        assert orig_count == 1250, f"expected 1250 original glyphs, got {orig_count}"
        max_used = max([0x04E1, *self.id_to_pair.keys()])
        total_glyphs = max_used + 1
        bank = bytearray(orig_glyph_bank)
        if total_glyphs > orig_count:
            bank += bytes((total_glyphs - orig_count) * 128)
        # Write fixed single-char glyphs 0x000C..0x007F
        for ch, gid in SINGLE_ID.items():
            off = gid * 128
            bank[off:off + 128] = render_single(ch)
        # Zero unused slots between last SINGLE_ID and DIGRAPH_BASE
        for gid in range(max(SINGLE_ID.values()) + 1, DIGRAPH_BASE):
            bank[gid * 128:(gid + 1) * 128] = bytes(128)
        # Write allocated digraph glyphs
        for gid, pair in self.id_to_pair.items():
            off = gid * 128
            bank[off:off + 128] = render_digraph(pair[0], pair[1])
        return bytes(bank), total_glyphs


F2_DIGRAPH_BASE = 0x0222  # right after the 546 original Font 2 glyphs (0x0000..0x0221)
F2_MAX_GLYPH = 0x0FFF

# 5px-wide MIT variants of the four 6px-wide glyphs so every Font 2 6x12 half-cell keeps col 5 blank (1px gap).
_F2_NARROW_5: Dict[str, List[str]] = {
    "M": [".....", "#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#", "#...#", ".....", "....."],
    "W": [".....", "#...#", "#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#", ".....", "....."],
    "m": [".....", ".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#", "#...#", ".....", "....."],
    "w": [".....", ".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#", ".....", "....."],
}


class Font2DigraphAllocator:
    """Packs pairs of MIT 6x12 1bpp ASCII glyphs (from GLYPHS) into 12x12 1bpp Font 2 glyphs (18 B each)."""

    def __init__(self, orig_arm9: Optional[bytes] = None) -> None:
        self._arm9 = orig_arm9  # kept optional for caller compatibility; zero retail pixels are copied
        self.pair_to_id: Dict[str, int] = {}
        self.id_to_pair: Dict[int, str] = {}

    def _render_6x12(self, ch: str) -> List[List[int]]:
        o = ord(ch)
        if not (0x20 <= o <= 0x7E):
            raise ValueError(f"Unencodable Font 2 ASCII char {ch!r}")
        rows = _F2_NARROW_5.get(ch, GLYPHS[ch])
        w = len(rows[0])
        assert w <= 5, f"Font 2 char {ch!r} wider than 5px"
        x0 = (5 - w) // 2
        grid = [[0] * 6 for _ in range(12)]
        for ry, row in enumerate(rows):
            for rx, px in enumerate(row):
                if px == "#":
                    grid[ry + 1][x0 + rx] = 1
        return grid

    def _pack_pair_12x12(self, pair: str) -> bytes:
        r1 = self._render_6x12(pair[0])
        r2 = self._render_6x12(pair[1])
        bits = [bit for a, b in zip(r1, r2) for bit in (a + b)]
        assert len(bits) == 144
        out = bytearray(18)
        for i in range(18):
            val = 0
            for k in range(8):
                val |= bits[i * 8 + k] << k
            out[i] = val
        return bytes(out)

    def _pair_id(self, pair: str) -> int:
        gid = self.pair_to_id.get(pair)
        if gid is None:
            gid = F2_DIGRAPH_BASE + len(self.pair_to_id)
            if gid > F2_MAX_GLYPH:
                raise RuntimeError("Font 2 digraph table overflow")
            self.pair_to_id[pair] = gid
            self.id_to_pair[gid] = pair
        return gid

    def encode_u16(self, text: str, term: int = 0xFFFF) -> bytes:
        """Encode English text as 2-char Font 2 u16 digraphs (odd length padded with trailing space)."""
        s = text
        if s.endswith("{end}"):
            s = s[:-5]
        elif s.endswith("{end_alt}"):
            s = s[:-9]
            term = 0xFF9D
        for ch in s:
            if not (0x20 <= ord(ch) <= 0x7E):
                raise ValueError(f"Unencodable Font 2 ASCII char {ch!r} in {text!r}")
        if len(s) & 1:
            s += " "
        out = bytearray()
        for i in range(0, len(s), 2):
            out += struct.pack("<H", self._pair_id(s[i : i + 2]))
        out += struct.pack("<H", term)
        return bytes(out)

    def encode_sjis_tagged(self, text: str) -> bytes:
        """Encode English for 0x02066B64 (Shift-JIS drawer) as 0x7F, 0x00 + Font 2 u16 digraphs."""
        return b"\x7f\x00" + self.encode_u16(text, term=0xFFFF)

    def build_glyph_bank(self) -> bytes:
        out = bytearray(len(self.id_to_pair) * 18)
        for gid, pair in self.id_to_pair.items():
            idx = gid - F2_DIGRAPH_BASE
            out[idx * 18 : (idx + 1) * 18] = self._pack_pair_12x12(pair)
        return bytes(out)


def f1_pixel_width(text: str) -> int:
    """Exact rendered pixel width of a single line of English Font 1 text (7px per char)."""
    clean = TOKEN_RE.sub("", text)
    return len(clean) * 7


def f2_pixel_width(text: str) -> int:
    """Exact rendered pixel width of an English Font 2 string (6px per char)."""
    clean = TOKEN_RE.sub("", text)
    return len(clean) * 6
