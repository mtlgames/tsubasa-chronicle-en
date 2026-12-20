"""insert.py: Insert English (or Phase 5 marker) text, Font 1 digraph sprites, and ARM9 hooks into Tsubasa Chronicle (NDS).

Used by build.py. Routes every ARM9 write through a logged put() function and verifies:
  - Every repointed pointer slot matches the exact original pointer in rom/ before rewriting;
  - False-positive slots (groups.BAD_SLOTS) and non-text entries (groups.DATA_IDS) are never touched;
  - Original bytes at every ARM9 hook site match EXPECTED_ORIG;
  - No write overlaps another write or lands outside allowed ARM9 ranges;
  - Font 1 pool (0x14D078..0x184C74) and Font 2 pool (0x1A257C..0x1A3090, excluding F2_NON_TEXT)
    are packed in-place first, spilling any overflow cleanly into the 3rd NitroSDK autoload block.
"""
from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import ndspy.rom

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import engine_hooks  # noqa: E402
import font_en  # noqa: E402
import gfx  # noqa: E402
import groups  # noqa: E402
from ndsrom import save as nds_save  # noqa: E402

BASE = 0x02000000
F1_POOL_LO, F1_POOL_HI = 0x14D078, 0x184C74
F2_POOL_LO, F2_POOL_HI = 0x1A257C, 0x1A3090
F2_NON_TEXT = (0x1A2DB4, 0x1A2F94)
OBJROM_FONT1_OFF = 0x443B80
OBJROM_FONT1_LEN = 1250 * 128  # 160,000 bytes

SCRIPT_FILES = [
    "f1_main",
    "f1_secondary",
    "f1_lucky",
    "f1_literals",
    "f1_structs",
    "f2_wireless",
    "sjis",
    "ascii",
]

# Default marker target character counts per box group (intentionally includes odd lengths to test +7px advance!)
MARKER_BUDGETS: Dict[str, int] = {
    "dialogue": 28,
    "dialogue_choice": 22,
    "gallery_char": 15,
    "gallery_bgm": 13,
    "gallery_cat": 13,
    "item_name": 15,
    "item_desc": 23,
    "map_name": 11,
    "boot_lucky_color": 9,
    "boot_lucky_char": 11,
    "boot_lucky_label": 21,
    "card_name": 11,
    "ability_trigger": 15,
    "ability_desc": 23,
    "battle_quote": 21,
    "menu_header": 10,
    "config_label": 16,
    "config_toggle": 5,
    "center_popup": 19,
    "menu_desc": 25,
    "popup_msg": 25,
    "battle_banner": 17,
    "concat_frag": 11,
    "ui_prompt": 25,
    "ending_line": 25,
    "credits": 23,
    "f2_card_name": 12,
    "f2_prompt_mokona": 20,
    "f2_prompt": 28,
    "f2_sjis_prompt": 28,
    "debug_flash": 15,
}

FOX = "The quick brown fox jumps over the lazy dog 0123456789 "


def _fill_text(prefix: str, target_len: int) -> str:
    if len(prefix) >= target_len:
        return prefix[:target_len].rstrip()
    s = prefix + " " + FOX
    while len(s) < target_len:
        s += FOX
    return s[:target_len].rstrip()


# A page's last inked-to-the-edge character (not . or ,), followed only by control codes up to the page break or end
PAGE_END_RE = re.compile(r"""([A-Za-z0-9?!~"')\-♪♥★])((?:\{(?!page\}|end)[^}]*\})*(?:\{page\}|\{end(?:_alt)?\}))""")


def pad_page_ends(text: str) -> str:
    """The page-wait icon is drawn 2 px into the last cell: give a letter there one blank half-cell."""
    return PAGE_END_RE.sub(r"\1 \2", text)


def make_marker_text(bank: str, entry: dict, group: str, stress: bool = False) -> str:
    """Build a control-code-preserving marker string `[XXXX] ...` for Phase 5 verification."""
    eid = entry["id"]
    tag = "[" + eid.split("_")[-1][-4:] + "]"
    jp = entry["jp"]
    if group == "boot_date_sep":
        return "// {end}"

    scale = 2 if stress else 1
    lim = MARKER_BUDGETS.get(group, 20)

    if bank in ("f2_wireless", "sjis"):
        term = "{end_alt}" if jp.endswith("{end_alt}") else "{end}"
        n = min(lim * scale, 40)
        return _fill_text(tag, n) + term

    # Special handling for credits (keep line structure with first few lines marked + visible ID)
    if group == "credits":
        lines = jp.replace("{end}", "").split("{nl}")
        out_lines = []
        for idx, ln in enumerate(lines):
            if ln.strip():
                ltag = f"{tag} L{idx:02d} Credit"
                out_lines.append(_fill_text(ltag, min(lim, 24)))
            else:
                out_lines.append("")
        return "{nl}".join(out_lines) + "{end}"

    # Font 1: preserve ALL control codes in order, replacing plain text runs with marker text!
    tokens = font_en.tokenize_f1(jp)
    out_parts: List[str] = []
    in_opt = False
    opt_idx = 0
    text_run_idx = 0
    for kind, payload in tokens:
        if kind == "ctrl":
            code, arg_bytes = payload  # type: ignore[misc]
            # Re-serialize control token
            name = next(k for k, (c, _) in font_en.CTRL_CODES.items() if c == code)
            if arg_bytes:
                tok_str = f"{{{name}:{arg_bytes.hex().upper()}}}"
            else:
                tok_str = f"{{{name}}}"
            out_parts.append(tok_str)
            if name == "opt_begin":
                in_opt = True
                opt_idx += 1
            elif name == "opt_end":
                in_opt = False
        else:
            s: str = payload  # type: ignore[assignment]
            if not s.strip(" \u3000"):
                out_parts.append(" " * len(s))
                continue
            if in_opt:
                opt_len = min(19 * scale, 30)
                out_parts.append(_fill_text(f"{tag} Opt{opt_idx}", opt_len))
            else:
                if text_run_idx == 0:
                    # First visible run gets the [XXXX] id tag
                    # Keep short single-line fields reasonable; grow multi-line dialogue up to lim
                    if group == "dialogue":
                        n = min(max(len(s) * 2, 16), 28) * scale
                        n = min(n, 28)  # stay inside 1 dialogue line per JP line
                    elif group == "dialogue_choice":
                        n = min(22, max(len(s) * 2, 14))
                    elif group in ("boot_lucky_color", "boot_lucky_char"):
                        # Odd lengths to explicitly test +7px advance!
                        n = 9 if group == "boot_lucky_color" else 11
                    elif group == "boot_lucky_label":
                        n = 19 if eid == "f1_1575EC" else 15
                    elif group == "card_name":
                        n = 11  # odd length to test Deck Edit cell width + 7px advance
                    elif group == "map_name":
                        n = 11
                    elif group == "item_name":
                        n = 15
                    elif group == "concat_frag":
                        n = 9
                    elif group == "battle_banner":
                        n = 14
                    else:
                        n = lim
                    out_parts.append(_fill_text(tag, n))
                else:
                    if group == "dialogue":
                        n = min(max(len(s) * 2, 12), 28)
                    else:
                        n = min(max(len(s) * 2, 8), lim)
                    out_parts.append(_fill_text("fox", n))
                text_run_idx += 1
    return "".join(out_parts)


def load_all_scripts() -> Dict[str, List[dict]]:
    out: Dict[str, List[dict]] = {}
    for bank in SCRIPT_FILES:
        doc = json.loads((ROOT / "script" / f"{bank}.json").read_text(encoding="utf-8"))
        out[bank] = doc["entries"]
    return out


def has_any_english(scripts: Dict[str, List[dict]]) -> bool:
    for bank, entries in scripts.items():
        if bank == "ascii":
            continue
        for e in entries:
            if e.get("en") and e.get("status") not in ("data", "keep"):
                return True
    return False


def _measure_orig_len(arm9: bytes, bank: str, off: int) -> int:
    if bank.startswith("f1_"):
        j = 0
        while True:
            v = struct.unpack_from("<H", arm9, off + j)[0]
            j += 2
            if v == 0xFFFF:
                return j
            if v >= 0x8000:
                args = {
                    0x8000: 2, 0x8010: 2, 0x8020: 2, 0x8030: 0, 0x8031: 0,
                    0x8040: 2, 0x8041: 0, 0x8050: 0, 0x8060: 6, 0x8061: 6,
                    0x8070: 4, 0x8080: 2, 0x8081: 2, 0x8090: 2, 0x8091: 0,
                    0x80A0: 0, 0x80A1: 0, 0x80B0: 0, 0x80B1: 0, 0x80C0: 0,
                    0x80C1: 2, 0x80E0: 0, 0x80E1: 0, 0x80F0: 0,
                }[v]
                j += args
    if bank == "f2_wireless":
        j = 0
        while True:
            v = struct.unpack_from("<H", arm9, off + j)[0]
            j += 2
            if v >= 0x8000:
                return j
    end = arm9.index(b"\x00", off)
    return end - off + 1


def _compute_free_gaps(lo: int, hi: int, reserved: List[Tuple[int, int]]) -> List[List[int]]:
    """Return mutable [start, end] free intervals inside [lo, hi) excluding reserved spans."""
    # Align reserved intervals to 4-byte boundaries conservatively
    merged: List[List[int]] = []
    for a, b in sorted(reserved):
        a = max(lo, a & ~3)
        b = min(hi, (b + 3) & ~3)
        if a >= b:
            continue
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    gaps: List[List[int]] = []
    cur = lo
    for a, b in merged:
        if cur < a:
            gaps.append([cur, a])
        cur = max(cur, b)
    if cur < hi:
        gaps.append([cur, hi])
    return gaps


def _alloc_in_gaps(gaps: List[List[int]], size: int, align: int = 4) -> Optional[int]:
    need = (size + align - 1) & ~(align - 1)
    for g in gaps:
        start = (g[0] + align - 1) & ~(align - 1)
        if start + need <= g[1]:
            g[0] = start + need
            return start
    return None


def update_banner_title(banner: bytes, title: str = "Tsubasa Chronicle\nARIKA") -> bytes:
    """Update all 6 UTF-16LE NDS banner title slots and recompute banner CRC16."""
    buf = bytearray(banner)
    assert len(buf) == 2112
    enc = title.encode("utf-16-le")
    assert len(enc) <= 254
    slot = enc + bytes(256 - len(enc))
    for i in range(6):
        off = 0x240 + i * 256
        buf[off:off + 256] = slot
    # Recompute CRC16 over 0x020..0x840 into header +0x02
    from ndspy import _common
    struct.pack_into("<H", buf, 2, _common.crc16(bytes(buf[0x20:0x840])))
    return bytes(buf)


def build_rom(
    orig_rom_bytes: bytes,
    marker: bool = False,
    stress: bool = False,
    overrides: Optional[Dict[str, str]] = None,
    writes_log_path: Optional[Path] = None,
    slots_log_path: Optional[Path] = None,
    strings_log_path: Optional[Path] = None,
    text_log_path: Optional[Path] = None,
    apply_gfx: Optional[bool] = None,
) -> Tuple[bytes, Dict[str, object]]:
    """Build patched NDS ROM bytes and return (rom_bytes, stats)."""
    overrides = overrides or {}
    if apply_gfx is None:
        apply_gfx = not marker
    scripts = load_all_scripts()
    rom = ndspy.rom.NintendoDSRom(orig_rom_bytes)
    orig_arm9 = bytes(rom.arm9)
    arm9 = bytearray(orig_arm9)
    writes: List[str] = []
    written_bytes: Dict[int, str] = {}

    def put(buf: bytearray, off: int, data: bytes, by: str) -> None:
        # Guard against overlapping writes within arm9
        for i in range(off, off + len(data)):
            if i in written_bytes:
                raise AssertionError(
                    f"Overlapping write at arm9+0x{i:X}: previous={written_bytes[i]!r}, new={by!r}"
                )
            written_bytes[i] = by
        orig_slice = orig_arm9[off:off + len(data)] if off < len(orig_arm9) else b""
        if len(orig_slice) < len(data):
            orig_slice = orig_slice + b"\xff" * (len(data) - len(orig_slice))
        writes.append(f"{off:X} {orig_slice.hex()} {data.hex()} {by}")
        buf[off:off + len(data)] = data

    # 0. Re-import all redrawn graphics (obj -> objrom.pcg, swf -> SWF_DATA.R00, bgd -> graph/*.bgd, w4 -> arm9)
    gfx_applied = 0
    objrom_id = rom.filenames.idOf("graph/objrom.pcg")
    orig_objrom = bytes(rom.files[objrom_id])
    if apply_gfx:
        gfx_done, gfx_bad = gfx.apply(rom, write=True)
        assert not gfx_bad, f"gfx.apply reported {len(gfx_bad)} problems: {gfx_bad[:5]}"
        all_units = gfx.units()
        assert len(gfx_done) == len(all_units), f"gfx.apply drew {len(gfx_done)}/{len(all_units)} units"
        gfx_applied = len(gfx_done)
        # Verify objrom Font 1 glyph bank tail was untouched by OBJ sprite edits
        assert bytes(rom.files[objrom_id])[OBJROM_FONT1_OFF:] == orig_objrom[OBJROM_FONT1_OFF:], (
            "gfx.apply wrote into objrom.pcg Font 1 glyph bank!"
        )
        # Route every w4 ARM9 graphics write through put() so romdiff.py --writes verifies every ARM9 byte
        gfx_arm9 = bytes(rom.arm9)
        w4_covered = bytearray(len(orig_arm9))
        for name, u in all_units.items():
            if u["kind"] == "w4":
                off, size, _ = gfx.w4_ref(u["ref"])
                put(arm9, off, gfx_arm9[off:off + size], f"gfx:{name}")
                w4_covered[off:off + size] = b"\x01" * size
        for i in range(len(orig_arm9)):
            if gfx_arm9[i] != orig_arm9[i] and not w4_covered[i]:
                raise AssertionError(f"gfx.apply modified arm9+0x{i:X} outside declared w4 ranges")

    # 1. Decide which entries to encode & insert
    alloc = font_en.DigraphAllocator()
    f2_alloc = font_en.Font2DigraphAllocator(orig_arm9)
    encoded_f1: List[Tuple[dict, bytes, str]] = []
    encoded_f2: List[Tuple[dict, bytes, str]] = []
    encoded_sjis: List[Tuple[dict, bytes, str]] = []

    f1_reserved: List[Tuple[int, int]] = []
    # Reserve F2_NON_TEXT and the two 36-byte wireless binary structs at 0x1A27F4..0x1A283C
    f2_reserved: List[Tuple[int, int]] = [F2_NON_TEXT, (0x1A27F4, 0x1A283C)]
    written_slots_info: List[Tuple[int, int, str]] = []  # (slot_off, new_ram_addr, eid)

    for bank in SCRIPT_FILES:
        for entry in scripts[bank]:
            eid = entry["id"]
            ptr_off = int(entry["ptr"], 16) - BASE
            orig_len = _measure_orig_len(orig_arm9, bank, ptr_off)
            grp = groups.classify_entry(bank, entry)

            # Determine target text to insert (None = leave untouched in place)
            target_text: Optional[str] = None
            if eid in overrides:
                target_text = overrides[eid]
            elif grp is not None:
                if marker:
                    target_text = make_marker_text(bank, entry, grp, stress=stress)
                elif entry.get("en"):
                    target_text = pad_page_ends(entry["en"]) if grp == "dialogue" else entry["en"]
                elif bank.startswith("f1_"):
                    # Pure-ASCII Font 1 strings (e.g. BGM, BGM1..16, TO BE CONTINUED) and DATE_SEP_ID
                    # must still be re-encoded into our English Font 1 glyph bank (0x000C..0x14E1)!
                    target_text = entry["jp"]

            if target_text is None:
                # Only reserve entries that still have live pointer slots (skip 0-slot BAD_SLOTS suffix targets)
                if groups.valid_slots(entry):
                    if bank.startswith("f1_") and F1_POOL_LO <= ptr_off < F1_POOL_HI:
                        f1_reserved.append((ptr_off, ptr_off + orig_len))
                    elif bank == "f2_wireless" and F2_POOL_LO <= ptr_off < F2_POOL_HI:
                        f2_reserved.append((ptr_off, ptr_off + orig_len))
                continue

            if bank.startswith("f1_"):
                if eid == groups.DATE_SEP_ID:
                    # Always encode as 3 fixed single glyphs: '/', '/', ' ' -> '2026/12/20'
                    raw = struct.pack("<4H", 0x000B, 0x000B, 0x0000, 0xFFFF)
                else:
                    raw = alloc.encode_f1(target_text)
                    if eid == "f1_15B924" and not marker:
                        # 0x02062E9C loops 0..13 (cmp r0, #0x0E) without checking 0xFFFF!
                        glyphs = len(raw) // 2 - 1
                        assert glyphs == 14, (
                            f"f1_15B924 (ending_line) must encode to exactly 14 glyphs for 0x02062E9C, got {glyphs}"
                        )
                encoded_f1.append((entry, raw, bank))
            elif bank == "f2_wireless":
                term = 0xFF9D if entry["jp"].endswith("{end_alt}") else 0xFFFF
                raw = f2_alloc.encode_u16(target_text, term=term)
                encoded_f2.append((entry, raw, bank))
            elif bank == "sjis":
                raw = f2_alloc.encode_sjis_tagged(target_text)
                encoded_sjis.append((entry, raw, bank))

    # Verify every translated / classified live entry in every bank was encoded & placed
    expected_f1 = sum(1 for b in SCRIPT_FILES if b.startswith("f1_") for e in scripts[b]
                      if groups.classify_entry(b, e) is not None)
    expected_f2 = sum(1 for e in scripts["f2_wireless"] if groups.classify_entry("f2_wireless", e) is not None)
    expected_sjis = sum(1 for e in scripts["sjis"] if groups.classify_entry("sjis", e) is not None)
    assert len(encoded_f1) == expected_f1, f"F1 count mismatch: {len(encoded_f1)} != {expected_f1}"
    assert len(encoded_f2) == expected_f2, f"F2 count mismatch: {len(encoded_f2)} != {expected_f2}"
    assert len(encoded_sjis) == expected_sjis, f"SJIS count mismatch: {len(encoded_sjis)} != {expected_sjis}"

    # 2. Pack Font 1, Font 2, and SJIS into free in-place pool gaps; spill rest into overflow pool
    f1_gaps = _compute_free_gaps(F1_POOL_LO, F1_POOL_HI, f1_reserved)
    f2_gaps = _compute_free_gaps(F2_POOL_LO, F2_POOL_HI, f2_reserved)

    # Zero out all non-reserved bytes in F1 & F2 pools so no orphaned Japanese bytes remain reachable
    # (Track free regions cleanly via put() once packed; fill leftover gaps with 0x00)
    in_place_writes: List[Tuple[int, bytes, str]] = []
    overflow_entries: List[Tuple[dict, bytes, int]] = []  # (entry, padded_bytes, ovf_offset)
    overflow_buf = bytearray()

    def place_item(entry: dict, raw: bytes, gaps: List[List[int]], in_place_only_bounds: Optional[Tuple[int, int]] = None) -> None:
        eid = entry["id"]
        pad = (-len(raw)) & 3
        padded = raw + bytes(pad)
        pos = _alloc_in_gaps(gaps, len(padded), align=4)
        if pos is not None:
            in_place_writes.append((pos, padded, f"str:{eid}"))
            _repoint(entry, BASE + pos)
        else:
            ovf_off = len(overflow_buf)
            overflow_buf.extend(padded)
            overflow_entries.append((entry, padded, ovf_off))

    pending_repoints: List[Tuple[dict, int]] = []

    def _repoint(entry: dict, new_ram_addr: int) -> None:
        pending_repoints.append((entry, new_ram_addr))

    # Pack largest strings first for best gap utilization
    entry_groups: Dict[str, str] = {}
    for entry, raw, grp in sorted(encoded_f1, key=lambda x: -len(x[1])):
        entry_groups[entry["id"]] = grp
        place_item(entry, raw, f1_gaps)

    for entry, raw, grp in sorted(encoded_f2, key=lambda x: -len(x[1])):
        entry_groups[entry["id"]] = grp
        place_item(entry, raw, f2_gaps)

    # SJIS strings: try in-place at their exact original address if shorter/equal, else overflow pool
    for entry, raw, grp in encoded_sjis:
        entry_groups[entry["id"]] = grp
        eid = entry["id"]
        ptr_off = int(entry["ptr"], 16) - BASE
        orig_len = _measure_orig_len(orig_arm9, "sjis", ptr_off)
        if len(raw) <= orig_len:
            padded = raw + bytes(orig_len - len(raw))
            in_place_writes.append((ptr_off, padded, f"sjis:{eid}"))
            _repoint(entry, BASE + ptr_off)
        else:
            # Zero the vacated original SJIS bytes so no unreachable Japanese remains in ROM
            in_place_writes.append((ptr_off, bytes(orig_len), f"sjis_vacated:{eid}"))
            pad = (-len(raw)) & 3
            padded = raw + bytes(pad)
            ovf_off = len(overflow_buf)
            overflow_buf.extend(padded)
            overflow_entries.append((entry, padded, ovf_off))

    # 3. Install engine hooks + resident autoload block (containing f2_glyph_bank + overflow_buf)
    f2_glyph_bank = f2_alloc.build_glyph_bank()
    hook_info = engine_hooks.install_engine_hooks(arm9, orig_arm9, bytes(overflow_buf), f2_glyph_bank, put)
    overflow_base = hook_info["overflow_base"]

    # Lengthen the wireless reveal counts where English needs more 12px cells than the Japanese did
    reveal: Dict[int, int] = {}
    for entry, raw, _ in encoded_f2:
        cells = len(raw) // 2 - 1
        for slot in groups.valid_slots(entry):
            for mov, (imm, scale) in engine_hooks.f2_reveal_sites(orig_arm9, slot).items():
                if cells * scale > imm:
                    reveal[mov] = max(cells * scale, reveal.get(mov, 0))
    for mov, imm in sorted(reveal.items()):
        put(arm9, mov, struct.pack("<I", 0xE3A01000 | imm), "hook:f2_reveal")

    # Resolve overflow repoints now that overflow_base is known
    for entry, _, ovf_off in overflow_entries:
        _repoint(entry, overflow_base + ovf_off)

    # 4. Apply all in-place string writes + zero remaining vacated pool gaps (so jp_left.py sees 0 orphan JP!)
    for off, data, label in in_place_writes:
        put(arm9, off, data, label)
    for g_start, g_end in f1_gaps:
        if g_start < g_end:
            put(arm9, g_start, bytes(g_end - g_start), "pool:f1_zero_gap")
    for g_start, g_end in f2_gaps:
        if g_start < g_end:
            put(arm9, g_start, bytes(g_end - g_start), "pool:f2_zero_gap")

    # 5. Rewrite every valid pointer slot (asserting original bytes match before writing!)
    repointed_slots = 0
    for entry, new_addr in pending_repoints:
        orig_addr = int(entry["ptr"], 16)
        for slot_off in groups.valid_slots(entry):
            actual = struct.unpack_from("<I", orig_arm9, slot_off)[0]
            assert actual == orig_addr, (
                f"Pointer slot 0x{slot_off:06X} for {entry['id']}: expected 0x{orig_addr:08X}, got 0x{actual:08X}"
            )
            if new_addr != orig_addr:
                put(arm9, slot_off, struct.pack("<I", new_addr), f"ptr:{entry['id']}")
            written_slots_info.append((slot_off, new_addr, entry["id"]))
            repointed_slots += 1

    # 6. Update graph/objrom.pcg Font 1 glyph bank (preserving any OBJ graphics re-imported in step 0)
    cur_objrom = bytes(rom.files[objrom_id])
    assert len(cur_objrom) == OBJROM_FONT1_OFF + OBJROM_FONT1_LEN
    new_glyph_bank, total_glyphs = alloc.build_glyph_bank(cur_objrom[OBJROM_FONT1_OFF:])
    rom.files[objrom_id] = cur_objrom[:OBJROM_FONT1_OFF] + new_glyph_bank

    # 7. Update arm9 and NDS iconBanner
    rom.arm9 = bytes(arm9)
    rom.iconBanner = update_banner_title(bytes(rom.iconBanner))

    # 8. Save through tools/ndsrom.py
    out_bytes = nds_save(rom, orig_rom_bytes)

    if writes_log_path is not None:
        writes_log_path.parent.mkdir(parents=True, exist_ok=True)
        writes_log_path.write_text("\n".join(writes) + "\n", encoding="utf-8", newline="\n")
    if slots_log_path is not None:
        slots_log_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"{s:06X}\t{a:08X}\t{eid}" for s, a, eid in sorted(written_slots_info)]
        slots_log_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    if strings_log_path is not None:
        strings_log_path.parent.mkdir(parents=True, exist_ok=True)
        s_lines = ["# id\taddr"] + [f"{e['id']}\t{addr:08X}" for e, addr in sorted(pending_repoints, key=lambda x: x[0]["id"])]
        strings_log_path.write_text("\n".join(s_lines) + "\n", encoding="utf-8", newline="\n")
    if text_log_path is not None:
        text_log_path.parent.mkdir(parents=True, exist_ok=True)
        t_lines = ["id\tgroup\tjp\ten"]
        for e, _ in sorted(pending_repoints, key=lambda x: x[0]["id"]):
            jp = (e.get("jp") or "").replace("\t", " ").replace("\n", " ")
            en = (overrides.get(e["id"]) or e.get("en") or "").replace("\t", " ").replace("\n", " ")
            t_lines.append(f"{e['id']}\t{entry_groups.get(e['id'], '')}\t{jp}\t{en}")
        text_log_path.write_text("\n".join(t_lines) + "\n", encoding="utf-8", newline="\n")

    stats = {
        "f1_inserted": len(encoded_f1),
        "f2_inserted": len(encoded_f2),
        "sjis_inserted": len(encoded_sjis),
        "gfx_applied": gfx_applied,
        "digraphs_allocated": len(alloc.pair_to_id),
        "f2_digraphs_allocated": len(f2_alloc.pair_to_id),
        "total_f1_glyphs": total_glyphs,
        "overflow_bytes": len(overflow_buf),
        "overflow_entries": len(overflow_entries),
        "repointed_slots": repointed_slots,
        "resident_end": hook_info["resident_end"],
        "resident_size": hook_info["resident_end"] - engine_hooks.RESIDENT_BASE,
        "new_arm9_len": hook_info["new_arm9_len"],
        "new_objrom_len": len(rom.files[objrom_id]),
    }
    return out_bytes, stats
