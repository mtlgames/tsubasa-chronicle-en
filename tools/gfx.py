"""gfx.py: graphics text (docs/re/graphics.md) as editable PNGs, and their re-import into the ROM files.

    python -X utf8 tools/gfx.py export [UNIT ..]   original art -> work/gfx/src/<unit>.png (+ work/gfx/src/palettes/)
    python -X utf8 tools/gfx.py check  [UNIT ..]   every gfx/en/<unit>.png: same size as the source, only colours of
                                                   its palette(s), and no edits to shared OBJ tiles that other units
                                                   draw differently; lists units with no English yet
    python -X utf8 tools/gfx.py shared             OBJ units whose tiles other sprites (edited or not) also use

Units are the rows of gfx/units.tsv (unit, kind, ref, group, jp). Kinds:
  bgd  graph/<name>.bgd: 8bpp tiles + tilemap + palette (one PNG, the whole screen)
  obj  composite OBJ sprite from graph/objrom.pcg via the descriptor table at ARM9 0x184C74 (4bpp, 1D tiles)
  w4   raw 4bpp OBJ block in arm9.bin: ref "OFF:SIZE:PALOFF" (first 64x32, then the rest as an Nx32 strip)
  swf  SWF_DATA/SWF_DATA.R00 texture N (index at ARM9 0x1AA3F8; fmt 3 = 4bpp linear)
PNG colours: exact palette RGB (BGR555 scaled by 255//31); KEY (magenta) is transparent / index 0 for obj and w4.
The English art is gfx/en/<unit>.png; tools/insert.py calls apply(rom) to write it.
"""
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
UNITS = ROOT / "gfx/units.tsv"
EN = ROOT / "gfx/en"
SRC = ROOT / "work/gfx/src"
BASE = 0x02000000
OBJ_TABLE, OBJ_PAL = 0x184C74, 0x185BDC
SWF_INDEX = 0x1AA3F8
KEY = (255, 0, 255)
OAM = {(0, 0): (8, 8), (0, 1): (16, 16), (0, 2): (32, 32), (0, 3): (64, 64), (1, 0): (16, 8), (1, 1): (32, 8),
       (1, 2): (32, 16), (1, 3): (64, 32), (2, 0): (8, 16), (2, 1): (8, 32), (2, 2): (16, 32), (2, 3): (32, 64)}


def rgb(c):
    return ((c & 31) * 255 // 31, (c >> 5 & 31) * 255 // 31, (c >> 10 & 31) * 255 // 31)


def units():
    rows = [line.split("\t") for line in UNITS.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")]
    return {r[0]: dict(unit=r[0], kind=r[1], ref=r[2], group=r[3], jp=r[4] if len(r) > 4 else "") for r in rows[1:]}


# ---- OBJ composite sprites ----
def obj_parts(arm9, sid):
    p = struct.unpack_from("<I", arm9, OBJ_TABLE + sid * 4)[0] - BASE
    n = struct.unpack_from("<H", arm9, p)[0]
    parts = []
    for k in range(n):
        shape, size, flip, _, tile, pal, x, y = struct.unpack_from("<HHHHHHhh", arm9, p + 6 + k * 16)
        w, h = OAM[shape, size]
        parts.append(dict(tile=tile, pal=pal, x=x, y=y, w=w, h=h, hflip=flip & 1, vflip=flip >> 1 & 1))
    x0, y0 = min(q["x"] for q in parts), min(q["y"] for q in parts)
    x1, y1 = max(q["x"] + q["w"] for q in parts), max(q["y"] + q["h"] for q in parts)
    return parts, x0, y0, x1 - x0, y1 - y0


def obj_pixels(part, x0, y0):
    """(canvas x, canvas y, byte offset in objrom, high nibble?) for every pixel of one OAM part."""
    tw = part["w"] // 8
    for ty in range(part["h"] // 8):
        for tx in range(tw):
            to = part["tile"] * 128 + (ty * tw + tx) * 32
            for y in range(8):
                for x in range(8):
                    dx, dy = tx * 8 + x, ty * 8 + y
                    if part["hflip"]:
                        dx = part["w"] - 1 - dx
                    if part["vflip"]:
                        dy = part["h"] - 1 - dy
                    yield part["x"] - x0 + dx, part["y"] - y0 + dy, to + y * 4 + x // 2, x & 1


def obj_pal(arm9, pal):
    return [rgb(struct.unpack_from("<H", arm9, OBJ_PAL + pal * 32 + i * 2)[0]) for i in range(16)]


def obj_render(arm9, objrom, sid):
    parts, x0, y0, w, h = obj_parts(arm9, sid)
    img = Image.new("RGB", (w, h), KEY)
    px = img.load()
    for part in reversed(parts):  # lower OAM index on top
        pal = obj_pal(arm9, part["pal"])
        for cx, cy, off, hi in obj_pixels(part, x0, y0):
            v = objrom[off] >> 4 if hi else objrom[off] & 15
            if v:
                px[cx, cy] = pal[v]
    return img


def obj_write(arm9, objrom, sid, img, owner, who):
    """Write img into objrom's tiles; owner[(off, hi)] = (unit, value) catches two units writing one pixel."""
    parts, x0, y0, w, h = obj_parts(arm9, sid)
    px = img.load()
    orig = obj_render(arm9, objrom, sid).load()  # unchanged pixels stay: overlapping parts hide some tile pixels
    bad = []
    covered = set()
    for part in parts:
        pal = obj_pal(arm9, part["pal"])
        index = {c: i for i, c in reversed(list(enumerate(pal))) if i}
        for cx, cy, off, hi in obj_pixels(part, x0, y0):
            covered.add((cx, cy))
            c = px[cx, cy]
            if c == orig[cx, cy]:
                continue
            v = 0 if c == KEY else index.get(c)
            if v is None:
                bad.append(f"{who}: colour {c} at {cx},{cy} not in palette {part['pal']}")
                continue
            if (off, hi) in owner and owner[off, hi][1] != v and owner[off, hi][0] != who:
                bad.append(f"{who}: tile byte 0x{off:X} also drawn by {owner[off, hi][0]} differently")
            owner[off, hi] = (who, v)
            objrom[off] = (objrom[off] & 0x0F) | (v << 4) if hi else (objrom[off] & 0xF0) | v
    outside = [(x, y) for y in range(h) for x in range(w) if px[x, y] != KEY and (x, y) not in covered]
    if outside:
        bad.append(f"{who}: {len(outside)} non-transparent pixels outside OAM parts (first at {outside[0]})")
    return bad


# ---- raw 4bpp blocks in arm9 ----
def w4_layout(size):
    """[(tile index, x, y)]: 64x32 (8x4 tiles) then the remainder as (n/4)x4 to its right."""
    n = size // 32
    out = [(t, (t % 8) * 8, (t // 8) * 8) for t in range(min(n, 32))]
    rest = n - 32
    if rest > 0:
        cols = rest // 4
        out += [(32 + t, 64 + (t % cols) * 8, (t // cols) * 8) for t in range(rest)]
    return out, 64 + max(0, rest // 4) * 8, 32


def w4_ref(ref):
    off, size, pal = (int(x, 16) if x.startswith("0x") else int(x) for x in ref.split(":"))
    return off, size, pal


def w4_render(arm9, ref):
    off, size, paloff = w4_ref(ref)
    pal = [rgb(struct.unpack_from("<H", arm9, paloff + i * 2)[0]) for i in range(16)]
    layout, w, h = w4_layout(size)
    img = Image.new("RGB", (w, h), KEY)
    px = img.load()
    for t, x, y in layout:
        for yy in range(8):
            for xx in range(8):
                b = arm9[off + t * 32 + yy * 4 + xx // 2]
                v = b >> 4 if xx & 1 else b & 15
                if v:
                    px[x + xx, y + yy] = pal[v]
    return img


def w4_write(arm9, ref, img, who):
    off, size, paloff = w4_ref(ref)
    pal = [rgb(struct.unpack_from("<H", arm9, paloff + i * 2)[0]) for i in range(16)]
    index = {c: i for i, c in reversed(list(enumerate(pal))) if i}
    layout, w, h = w4_layout(size)
    px = img.load()
    bad = []
    for t, x, y in layout:
        for yy in range(8):
            for xx in range(0, 8, 2):
                vs = []
                for c in (px[x + xx, y + yy], px[x + xx + 1, y + yy]):
                    v = 0 if c == KEY else index.get(c)
                    if v is None:
                        bad.append(f"{who}: colour {c} not in palette 0x{paloff:X}")
                        v = 0
                    vs.append(v)
                arm9[off + t * 32 + yy * 4 + xx // 2] = vs[0] | vs[1] << 4
    return bad


# ---- SWF textures ----
def swf_entry(arm9, swf, i):
    off, size = struct.unpack_from("<II", arm9, SWF_INDEX + i * 8)
    fmt, pal_sz, tex_sz, _, _, w, h = struct.unpack_from("<HHIHHHH", swf, off)
    assert fmt == 3 and 20 + pal_sz + tex_sz == size, f"swf {i}: fmt {fmt} not a 4bpp texture"
    pal = [rgb(struct.unpack_from("<H", swf, off + 20 + k * 2)[0]) for k in range(pal_sz // 2)]
    return off + 20 + pal_sz, w, h, pal


def swf_render(arm9, swf, i):
    data, w, h, pal = swf_entry(arm9, swf, i)
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            b = swf[data + (y * w + x) // 2]
            px[x, y] = pal[b >> 4 if x & 1 else b & 15]
    return img


def swf_write(arm9, swf, i, img, who):
    data, w, h, pal = swf_entry(arm9, swf, i)
    index = {c: k for k, c in reversed(list(enumerate(pal)))}
    px = img.load()
    bad = []
    for y in range(h):
        for x in range(0, w, 2):
            vs = [index.get(px[x + d, y]) for d in (0, 1)]
            if None in vs:
                bad.append(f"{who}: colour at {x},{y} not in its palette")
                vs = [v or 0 for v in vs]
            swf[data + (y * w + x) // 2] = vs[0] | vs[1] << 4
    return bad


# ---- BGD screens ----
def bgd_decode(data):
    n, mw, mh, npal = struct.unpack_from("<HHHH", data)
    tiles = [data[8 + i * 64: 8 + i * 64 + 64] for i in range(n)]
    moff = 8 + n * 64
    tmap = list(struct.unpack_from(f"<{mw * mh}H", data, moff))
    pal = [rgb(struct.unpack_from("<H", data, moff + mw * mh * 2 + i * 2)[0]) for i in range(npal)]
    return tiles, mw, mh, tmap, pal, data[moff + mw * mh * 2:]


def bgd_cell(mw, tx, ty):
    return (tx // 32) * 1024 + ty * 32 + tx % 32 if mw == 64 else ty * mw + tx


def flip(tile, h, v):
    rows = [tile[y * 8:y * 8 + 8] for y in range(8)]
    if v:
        rows.reverse()
    return b"".join(r[::-1] if h else r for r in rows)


def bgd_render(data):
    tiles, mw, mh, tmap, pal, _ = bgd_decode(data)
    pal = pal + [(0, 0, 0)] * (256 - len(pal))
    img = Image.new("RGB", (mw * 8, mh * 8))
    px = img.load()
    for ty in range(mh):
        for tx in range(mw):
            e = tmap[bgd_cell(mw, tx, ty)]
            if (e & 0x3FF) >= len(tiles):
                continue
            t = flip(tiles[e & 0x3FF], e >> 10 & 1, e >> 11 & 1)
            for i, v in enumerate(t):
                px[tx * 8 + i % 8, ty * 8 + i // 8] = pal[v]
    return img


def bgd_write(data, img, who):
    """Cells that changed get an existing identical tile (any flip) or a new one appended; others stay as they are."""
    tiles, mw, mh, tmap, pal, tail = bgd_decode(data)
    index = {c: i for i, c in reversed(list(enumerate(pal)))}
    orig = bgd_render(data).load()
    px = img.load()
    known = {}
    for i, t in enumerate(tiles):
        for h in (0, 1):
            for v in (0, 1):
                known.setdefault(flip(t, h, v), (i, h, v))
    bad = []
    for ty in range(mh):
        for tx in range(mw):
            cells = [(tx * 8 + i % 8, ty * 8 + i // 8) for i in range(64)]
            if all(px[c] == orig[c] for c in cells):
                continue
            raw = bytes(index.get(px[c], 0) for c in cells)
            if any(px[c] not in index for c in cells):
                bad.append(f"{who}: colour not in palette in cell {tx},{ty}")
            if raw not in known:
                known[raw] = (len(tiles), 0, 0)
                tiles.append(raw)
            i, h, v = known[raw]
            k = bgd_cell(mw, tx, ty)
            tmap[k] = (tmap[k] & 0xF000) | i | h << 10 | v << 11
    if len(tiles) > 1024:
        bad.append(f"{who}: {len(tiles)} tiles, over the 1024 a tilemap entry can address")
    out = struct.pack("<HHHH", len(tiles), mw, mh, len(pal)) + b"".join(tiles) + struct.pack(f"<{len(tmap)}H", *tmap)
    return out + tail, bad


# ---- driver ----
def sources(rom):
    return dict(arm9=bytearray(rom.arm9),
                objrom=bytearray(rom.files[rom.filenames.idOf("graph/objrom.pcg")]),
                swf=bytearray(rom.files[rom.filenames.idOf("SWF_DATA/SWF_DATA.R00")]))


def render(rom, s, u):
    if u["kind"] == "obj":
        return obj_render(s["arm9"], s["objrom"], int(u["ref"]))
    if u["kind"] == "w4":
        return w4_render(s["arm9"], u["ref"])
    if u["kind"] == "swf":
        return swf_render(s["arm9"], s["swf"], int(u["ref"]))
    return bgd_render(bytes(rom.files[rom.filenames.idOf(u["ref"])]))


def apply(rom, only=None, write=True):
    """Write every gfx/en/<unit>.png into rom (arm9, objrom.pcg, SWF_DATA.R00, .bgd files). -> (written, problems).
    arm9 and objrom.pcg are returned through rom.arm9 / rom.files: call before other edits to those."""
    s = sources(rom)
    owner, bad, done = {}, [], []
    for name, u in units().items():
        path = EN / f"{name}.png"
        if (only and name not in only) or not path.exists():
            continue
        img = Image.open(path).convert("RGB")
        want = render(rom, s, u).size
        if img.size != want:
            bad.append(f"{name}: {img.size} but the source is {want}")
            continue
        if u["kind"] == "obj":
            bad += obj_write(s["arm9"], s["objrom"], int(u["ref"]), img, owner, name)
        elif u["kind"] == "w4":
            bad += w4_write(s["arm9"], u["ref"], img, name)
        elif u["kind"] == "swf":
            bad += swf_write(s["arm9"], s["swf"], int(u["ref"]), img, name)
        else:
            fid = rom.filenames.idOf(u["ref"])
            data, b = bgd_write(bytes(rom.files[fid]), img, name)
            bad += b
            if write:
                rom.files[fid] = data
        done.append(name)
    if write:
        rom.arm9 = bytes(s["arm9"])
        rom.files[rom.filenames.idOf("graph/objrom.pcg")] = bytes(s["objrom"])
        rom.files[rom.filenames.idOf("SWF_DATA/SWF_DATA.R00")] = bytes(s["swf"])
    return done, bad


def load_rom():
    import ndspy.rom
    return ndspy.rom.NintendoDSRom.fromFile(str(ROOT / "rom/Tsubasa Chronicle (Japan).nds"))


def shared():
    """{obj unit: [other sprite ids sharing a tile byte]}."""
    rom = load_rom()
    arm9 = bytes(rom.arm9)
    users = {}
    for sid in range(986):
        try:
            parts = obj_parts(arm9, sid)[0]
        except (KeyError, struct.error):
            continue
        for p in parts:
            n = p["w"] * p["h"] // 64  # 8x8 tiles, 32 bytes each
            for b in range(p["tile"] * 128, p["tile"] * 128 + n * 32, 32):
                users.setdefault(b, set()).add(sid)
    out = {}
    for name, u in units().items():
        if u["kind"] == "obj":
            sid = int(u["ref"])
            others = set()
            for p in obj_parts(arm9, sid)[0]:
                for b in range(p["tile"] * 128, p["tile"] * 128 + p["w"] * p["h"] // 64 * 32, 32):
                    others |= users.get(b, set()) - {sid}
            if others:
                out[name] = sorted(others)
    return out


def main(argv):
    cmd, names = (argv[0] if argv else "check"), argv[1:]
    us = units()
    if cmd == "export":
        rom = load_rom()
        s = sources(rom)
        SRC.mkdir(parents=True, exist_ok=True)
        for name, u in us.items():
            if not names or name in names:
                render(rom, s, u).save(SRC / f"{name}.png")
        print(f"exported {len(names) or len(us)} units to {SRC}")
        return 0
    if cmd == "shared":
        for name, others in shared().items():
            print(f"{name}\tshares tiles with obj {', '.join(map(str, others))}")
        return 0
    if cmd == "check":
        done, bad = apply(load_rom(), only=set(names) or None, write=False)
        missing = [n for n in us if (not names or n in names) and n not in done]
        print(f"{len(done)} units drawn, {len(missing)} without English, {len(bad)} problems")
        print("\n".join(bad[:100]))
        if missing:
            print("no English yet:", " ".join(missing[:60]) + (" ..." if len(missing) > 60 else ""))
        return 1 if bad or missing else 0
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
