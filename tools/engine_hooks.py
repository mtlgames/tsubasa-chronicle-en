"""engine_hooks.py: ARM9 engine hooks and resident NitroSDK autoload builder for Tsubasa Chronicle (NDS).

Installs a 3rd NitroSDK autoload block at RESIDENT_BASE (0x023A8000) containing:
  1. Extended Font 1 VRAM cache hooks (4,096 extra chunks 0x8D59..0x9D58 = 5,346 total Font 1 glyphs;
     8 KiB main + 8 KiB sub extension tables zeroed in autoload BSS and initialized to -1 on cache clear).
  2. Font 1 single-char +7 px advance hooks for sub/main/boot string drawers, dialogue/choices,
     direct-glyph battle/level-up banners, and the Card Detail trigger/ability drawer (0x0204A134
     with {nl} line breaks, per-line pixel centering, +7 px advance, and 0x02034220 2-line Y/box
     selection), safe >= 0xE0 dialogue wrap, and pre-control-code auto-wrap suppression in
     0x020148E0 / 0x02014A88 (preventing double-wrap before {nl}/{nl2}).
  3. Font 2 12x12 digraph hooks for 0x02066B00 (u16 codes 0x0222..0x0FFF), 0x02066B64 (0x7F-tagged
     Shift-JIS strings redirected to 0x02066B00), and 0x02067388 (18-byte 1bpp digraph bank in the
     resident autoload block).
  4. Real-hardware-safe DCache clean + ICache invalidate in dead BLZ code (0x02000920) called from
     do_autoload's return (0x02000A08) so resident code at 0x023A8000 is visible to ICache on real NDS.
  5. Optional overflow string pool placed right after the hook code and Font 2 bank inside the resident block.

Assembles with keystone (named labels only) and verifies every assembled block with capstone.
"""
from __future__ import annotations

import struct
from typing import Callable, Dict, List, Optional, Tuple

import capstone
import keystone

BASE = 0x02000000
# Placed cleanly above arm7.bin in main RAM (0x02380000..0x023A6F24); lower OS_GetInitArenaHi(MAIN) to RESIDENT_BASE.
RESIDENT_BASE = 0x023A8000
MAIN_ARENA_HI = 0x023E0000
MAX_RESIDENT_SIZE = MAIN_ARENA_HI - RESIDENT_BASE  # 224 KiB completely unused tail of main RAM

EXT_CHUNK_BASE = 0x8D59
EXT_CHUNK_COUNT = 4096  # chunks 0x8D59..0x9D58 -> Font 1 glyph IDs 0x04E2..0x14E1
EXT_TABLE_BYTES = EXT_CHUNK_COUNT * 2  # 8,192 bytes per screen (s16)

# Fixed ARM9 addresses verified from rom.sha1 disassembly
ADDR_AUTOLOAD_RET = 0x02000A08
ADDR_DEAD_BLZ_FLUSH = 0x02000920
ADDR_MODPARAMS = 0x02000B00
ADDR_ARENA_HI_LIT = 0x020890C0

ADDR_MAIN_CACHE_GET1 = 0x02016290
ADDR_MAIN_CACHE_GET2 = 0x020162B8
ADDR_MAIN_CACHE_SET = 0x020161D4
ADDR_MAIN_CACHE_EVICT = 0x02016208
ADDR_MAIN_CACHE_CLEAR = 0x02016614
ADDR_MAIN_CACHE_CLEAR_TAIL = 0x020166EC

ADDR_SUB_CACHE_GET1 = 0x02016514
ADDR_SUB_CACHE_GET2 = 0x0201653C
ADDR_SUB_CACHE_SET = 0x02016458
ADDR_SUB_CACHE_EVICT = 0x0201648C
ADDR_SUB_CACHE_CLEAR = 0x020166C4
ADDR_SUB_CACHE_CLEAR_TAIL = 0x0201675C

ADDR_STR_SUB_WRAP = 0x02014908
ADDR_STR_MAIN_WRAP = 0x02014AB0
ADDR_STR_SUB_ADV = 0x02014A40
ADDR_STR_MAIN_ADV = 0x02014BE8
ADDR_STR_BOOT_ADV = 0x02016C18
ADDR_DRAW_GLYPH_SUB = 0x02014C30
ADDR_DRAW_GLYPH_MAIN = 0x02014DE0

# Direct-glyph battle/level-up banner sites converted from +14 px full-cell to +7 px half-cell stepping
BANNER_PITCH_R0_SITES = (
    0x0203F20C, 0x0203F31C, 0x0203F3D8,
    0x0205F378, 0x0205F414, 0x0205F4C4,
    0x020602C0, 0x0206035C, 0x0206040C, 0x020604C4,
    0x020605E0, 0x0206069C, 0x0206076C, 0x02060844,
    0x02060AAC, 0x02060BAC, 0x02060C68, 0x02060D80,
)
BANNER_PITCH_R2_SITES = (0x0203F298, 0x02060B28, 0x02060CF0)
BANNER_NUM_ADV_SITES = (
    (0x0203F2D4, "r4", 0xE0840000),  # add r0, r4, r0 -> add r0, r4, r0, lsl #1
    (0x02060B64, "r5", 0xE0850000),  # add r0, r5, r0 -> add r0, r5, r0, lsl #1
    (0x02060D38, "r5", 0xE0850000),  # add r0, r5, r0 -> add r0, r5, r0, lsl #1
)
ADDR_BANNER_HP_MUL = 0x02060CF4  # smulbb r2, r4, r2 -> smulbb r2, r5, r2 (use col counter r5)
BANNER_DRAW_MAIN_R4_SITES = (0x0203F25C, 0x0203F36C, 0x0203F434)
BANNER_DRAW_SUB_R5_SITES = (
    0x0205F3B8, 0x0205F458, 0x0205F510,
    0x02060300, 0x020603A0, 0x02060458, 0x02060510,
)
BANNER_DRAW_MAIN_R5_SITES = (
    0x02060640, 0x02060700, 0x020607D8, 0x020608B0,
    0x02060AFC, 0x02060BFC, 0x02060CC4, 0x02060DDC,
)

ADDR_DLG_ADV = 0x0200E07C
ADDR_DLG_WRAP = 0x0200E0A8
ADDR_DLG_WRAP_ROW = 0x0200E0F0
ADDR_DLG_WRAP_DONE = 0x0200E2BC
ADDR_CHOICE_ADV = 0x0200E26C

ADDR_CARD_DETAIL_Y_CMP = 0x02034220
ADDR_CARD_DETAIL_DRAW = 0x0204A134
ADDR_ABILITY_PTR_VAR = 0x021B7034

# Bottom-left box (center=44, 0x2C) and bottom-center (center=128, 0x80) label centering sites
CENTER_BL_CALLS = (
    (0x0201F6A8, 0xEBFFF571),
    (0x02022DD8, 0xEBFFE7A5),
    (0x02029188, 0xEBFFCEB9),
    (0x0202CADC, 0xEBFFC064),
    (0x0202F50C, 0xEBFFB5D8),
    (0x020306EC, 0xEBFFB160),
    (0x0201CA88, 0xEB000079),  # direct-glyph map-name drawer 0x0201CA28
    (0x0201CBC8, 0xEB000029),  # direct-glyph map-name drawer 0x0201CB68
)
CENTER_BC_CALLS = (
    (0x02021D90, 0xEBFFEBB7),
    (0x02022648, 0xEBFFE989),
    (0x0202E13C, 0xEBFFBACC),
)
CENTER_PITCH7_SITES = (
    0x0201F6C4, 0x02022DF4, 0x020291A4, 0x0202CAF8, 0x0202F528, 0x02030708,
    0x0201CAB4, 0x0201CBF4,
    0x02021DCC, 0x02022684, 0x0202E178,
)
CENTER_BL_RSB_SITES = (0x0201F6D4, 0x02022E04, 0x020291B4, 0x0202CB08, 0x0202F538, 0x02030718)
CENTER_BL_RSB_R0_SITES = (0x0201CAC4, 0x0201CC04)  # rsb r0, r0, #0x34 -> rsb r0, r0, #0x2C
ADDR_GALLERY_HDR_X = 0x0202E73C          # mov r1, #8 -> mov r1, #0x14 (center "Gallery" at x=20)
TOUCH_SCREEN_X_SITES = (0x02011AEC, 0x02013A48, 0x0201A8AC)  # mov r1, #0x40 -> mov r1, #0x45 (center "Touch the screen!")
ADDR_TITLE_PROMPT_X = 0x0201BAD4         # add r0, r0, #0x25 -> add r0, r0, #0x1E (center 14-digraph title prompt)
ADDR_TITLE_PROMPT_LEN = 0x0201BB24       # cmp r0, #0xd -> cmp r0, #0xe (draw all 14 digraphs of "Please choose from the menu.")

ADDR_F2_U16_CMP = 0x02066B28
ADDR_F2_U16_FN = 0x02066B00
ADDR_F2_SJIS_LD = 0x02066B80
ADDR_F2_SJIS_CONT = 0x02066B84
ADDR_F2_SJIS_END = 0x02066D44
ADDR_F2_GLYPH_LD = 0x02067388
F2_ORIG_GLYPH_BYTES = 546 * 18  # 0x2664 (glyphs 0x0000..0x0221)

# Expected original 32-bit ARM instruction words at every single hook site (revision guard)
EXPECTED_ORIG: Dict[int, int] = {
    ADDR_AUTOLOAD_RET: 0xEA000000,      # b #0x2000a10
    ADDR_MAIN_CACHE_GET1: 0xE19000F1,   # ldrsh r0, [r0, r1]
    ADDR_MAIN_CACHE_GET2: 0xE19000F1,   # ldrsh r0, [r0, r1]
    ADDR_MAIN_CACHE_SET: 0xE18200B1,    # strh r0, [r2, r1]
    ADDR_MAIN_CACHE_EVICT: 0xE18120B0,  # strh r2, [r1, r0]
    ADDR_MAIN_CACHE_CLEAR: 0xEB000034,  # bl #0x20166ec
    ADDR_SUB_CACHE_GET1: 0xE19000F1,    # ldrsh r0, [r0, r1]
    ADDR_SUB_CACHE_GET2: 0xE19000F1,    # ldrsh r0, [r0, r1]
    ADDR_SUB_CACHE_SET: 0xE18200B1,     # strh r0, [r2, r1]
    ADDR_SUB_CACHE_EVICT: 0xE18120B0,   # strh r2, [r1, r0]
    ADDR_SUB_CACHE_CLEAR: 0xEB000024,   # bl #0x201675c
    ADDR_STR_SUB_WRAP: 0xE59D0044,      # ldr r0, [sp, #0x44]
    ADDR_STR_MAIN_WRAP: 0xE59D0044,     # ldr r0, [sp, #0x44]
    ADDR_STR_SUB_ADV: 0xE285000E,       # add r0, r5, #0xe
    ADDR_STR_MAIN_ADV: 0xE285000E,      # add r0, r5, #0xe
    ADDR_STR_BOOT_ADV: 0xE285000E,      # add r0, r5, #0xe
    ADDR_DLG_ADV: 0xE3A0000E,           # mov r0, #0xe
    ADDR_DLG_WRAP: 0xE1D020B0,          # ldrh r2, [r0]
    ADDR_CHOICE_ADV: 0xE3A0000E,        # mov r0, #0xe
    ADDR_CARD_DETAIL_Y_CMP: 0xE356000D, # cmp r6, #0xd
    ADDR_CARD_DETAIL_DRAW: 0xE92D000F,  # push {r0, r1, r2, r3}
    **{a: w for a, w in CENTER_BL_CALLS},
    **{a: w for a, w in CENTER_BC_CALLS},
    **{a: 0xE3A0100E for a in CENTER_PITCH7_SITES},
    **{a: 0xE2611034 for a in CENTER_BL_RSB_SITES},
    **{a: 0xE2600034 for a in CENTER_BL_RSB_R0_SITES},
    ADDR_GALLERY_HDR_X: 0xE3A01008,     # mov r1, #8
    **{a: 0xE3A01040 for a in TOUCH_SCREEN_X_SITES},
    ADDR_TITLE_PROMPT_X: 0xE2800025,    # add r0, r0, #0x25
    ADDR_TITLE_PROMPT_LEN: 0xE350000D,  # cmp r0, #0xd
    ADDR_F2_U16_CMP: 0xE3540E23,        # cmp r4, #0x230
    ADDR_F2_SJIS_LD: 0xE1D000D0,        # ldrsb r0, [r0]
    ADDR_F2_GLYPH_LD: 0xE7D00001,       # ldrb r0, [r0, r1]
    # Direct-glyph battle/level-up banner sites
    **{a: 0xE3A0000E for a in BANNER_PITCH_R0_SITES},
    **{a: 0xE3A0200E for a in BANNER_PITCH_R2_SITES},
    **{a: w for a, _, w in BANNER_NUM_ADV_SITES},
    ADDR_BANNER_HP_MUL: 0xE1620284,     # smulbb r2, r4, r2
    0x0203F25C: 0xEBFF56DF,             # bl #0x2014de0
    0x0203F36C: 0xEBFF569B,             # bl #0x2014de0
    0x0203F434: 0xEBFF5669,             # bl #0x2014de0
    0x0205F3B8: 0xEBFED61C,             # bl #0x2014c30
    0x0205F458: 0xEBFED5F4,             # bl #0x2014c30
    0x0205F510: 0xEBFED5C6,             # bl #0x2014c30
    0x02060300: 0xEBFED24A,             # bl #0x2014c30
    0x020603A0: 0xEBFED222,             # bl #0x2014c30
    0x02060458: 0xEBFED1F4,             # bl #0x2014c30
    0x02060510: 0xEBFED1C6,             # bl #0x2014c30
    0x02060640: 0xEBFED1E6,             # bl #0x2014de0
    0x02060700: 0xEBFED1B6,             # bl #0x2014de0
    0x020607D8: 0xEBFED180,             # bl #0x2014de0
    0x020608B0: 0xEBFED14A,             # bl #0x2014de0
    0x02060AFC: 0xEBFED0B7,             # bl #0x2014de0
    0x02060BFC: 0xEBFED077,             # bl #0x2014de0
    0x02060CC4: 0xEBFED045,             # bl #0x2014de0
    0x02060DDC: 0xEBFECFFF,             # bl #0x2014de0
}


def encode_arm_branch(src: int, dst: int, link: bool = False, cond: int = 0xE) -> bytes:
    """Encode an ARM B / BL / Bcc instruction from src to dst."""
    diff = dst - (src + 8)
    assert (diff & 3) == 0, f"unaligned branch 0x{src:08X} -> 0x{dst:08X}"
    imm = diff >> 2
    assert -0x800000 <= imm <= 0x7FFFFF, f"branch out of range: 0x{src:08X} -> 0x{dst:08X}"
    op = 0x0B000000 if link else 0x0A000000
    word = (cond << 28) | op | (imm & 0x00FFFFFF)
    return struct.pack("<I", word)


def _asm(src: str, addr: int) -> bytes:
    ks = keystone.Ks(keystone.KS_ARCH_ARM, keystone.KS_MODE_ARM)
    enc, _ = ks.asm(src, addr)
    assert enc is not None, f"keystone failed at 0x{addr:08X}"
    blob = bytes(enc)
    # Disassemble back with capstone as a sanity check (every word must decode cleanly)
    md = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    insns = list(md.disasm(blob, addr))
    assert len(insns) * 4 == len(blob), f"capstone decode mismatch at 0x{addr:08X}"
    return blob


def assemble_autoload_flush(resident_end: int) -> bytes:
    """Assemble the cache-flush stub placed in dead BLZ code at 0x02000920.

    Cleans DCache and invalidates ICache for RESIDENT_BASE..resident_end, drains write buffer, bx lr.
    """
    # 10 instructions (40 bytes) + 2 literal words (8 bytes) = 48 bytes (0x02000920..0x02000950):
    # ins 0 (+0x00): pc = +0x08 -> lit0 at +0x28 => #0x20
    # ins 1 (+0x04): pc = +0x0C -> lit1 at +0x2C => #0x20
    code = _asm(
        """
        ldr r0, [pc, #0x20]
        ldr r1, [pc, #0x20]
        flush_loop:
        mcr p15, #0, r0, c7, c14, #1
        mcr p15, #0, r0, c7, c5, #1
        add r0, r0, #0x20
        cmp r0, r1
        blo flush_loop
        mov r0, #0
        mcr p15, #0, r0, c7, c10, #4
        bx lr
        """,
        ADDR_DEAD_BLZ_FLUSH,
    )
    assert len(code) == 40
    return code + struct.pack("<2I", RESIDENT_BASE, resident_end)


def assemble_hook_blob(ext_main_addr: int, ext_sub_addr: int, f2_bank_addr: int) -> Tuple[bytes, Dict[str, int]]:
    """Assemble all resident engine hooks starting at RESIDENT_BASE.

    Returns (blob_bytes, symbol_addresses).
    """
    buf = bytearray()
    syms: Dict[str, int] = {}

    def emit_fn(name: str, insns: str, literals: List[int] = ()) -> int:
        addr = RESIDENT_BASE + len(buf)
        syms[name] = addr
        raw = _asm(insns, addr)
        buf.extend(raw)
        for lit in literals:
            buf.extend(struct.pack("<I", lit))
        return addr

    def emit_raw(name: str, data: bytes) -> int:
        addr = RESIDENT_BASE + len(buf)
        syms[name] = addr
        buf.extend(data)
        return addr

    # ---- 1. Main & Sub extended VRAM cache hooks ----
    # cache_get: inputs r6=chunk_id, r0=orig_tbl, r1=chunk_id<<1; returns r0=s16; clobbers r0, r1
    # 8 insns (32 bytes) + 2 literals (EXT_CHUNK_BASE at +32, ext_addr at +36):
    #   ins0 (+0x00): ldr r1, [pc, #0x18] -> +0x20 (EXT_CHUNK_BASE)
    #   ins3 (+0x0C): ldrhs r0, [pc, #0x10] -> +0x24 (ext_addr)
    for tag, ext_addr in (("main_cache_get", ext_main_addr), ("sub_cache_get", ext_sub_addr)):
        emit_fn(
            tag,
            """
            ldr r1, [pc, #0x18]
            cmp r6, r1
            subhs r1, r6, r1
            ldrhs r0, [pc, #0x10]
            movlo r1, r6
            lsl r1, r1, #1
            ldrsh r0, [r0, r1]
            bx lr
            """,
            [EXT_CHUNK_BASE, ext_addr],
        )

    # cache_set: inputs r0=slot, sb=chunk_id, r2=orig_tbl, r1=sb<<1; clobbers r1, r2
    for tag, ext_addr in (("main_cache_set", ext_main_addr), ("sub_cache_set", ext_sub_addr)):
        emit_fn(
            tag,
            """
            ldr r1, [pc, #0x18]
            cmp r9, r1
            subhs r1, r9, r1
            ldrhs r2, [pc, #0x10]
            movlo r1, r9
            lsl r1, r1, #1
            strh r0, [r2, r1]
            bx lr
            """,
            [EXT_CHUNK_BASE, ext_addr],
        )

    # cache_evict: inputs r2=-1, r1=orig_tbl, r0=old_chunk<<1; clobbers r0, r1, r3
    # 8 insns (32 bytes) + 2 literals:
    #   ins1 (+0x04): ldr r0, [pc, #0x14] -> +0x20 (EXT_CHUNK_BASE)
    #   ins4 (+0x10): ldrhs r1, [pc, #0x0C] -> +0x24 (ext_addr)
    for tag, ext_addr in (("main_cache_evict", ext_main_addr), ("sub_cache_evict", ext_sub_addr)):
        emit_fn(
            tag,
            """
            lsr r3, r0, #1
            ldr r0, [pc, #0x14]
            cmp r3, r0
            subhs r3, r3, r0
            ldrhs r1, [pc, #0x0C]
            lsl r0, r3, #1
            strh r2, [r1, r0]
            bx lr
            """,
            [EXT_CHUNK_BASE, ext_addr],
        )

    # cache_clear: fill ext_table[0..4095] with 0xFFFFFFFF (-1), then B tail_addr
    # 6 insns (24 bytes) + 1 B (4 bytes) + 2 literals (at +28, +32):
    #   ins0 (+0x00): ldr r0, [pc, #0x14] -> +0x1C (ext_addr)
    #   ins1 (+0x04): ldr r1, [pc, #0x14] -> +0x20 (ext_addr + EXT_TABLE_BYTES)
    for tag, ext_addr, tail_addr in (
        ("main_cache_clear", ext_main_addr, ADDR_MAIN_CACHE_CLEAR_TAIL),
        ("sub_cache_clear", ext_sub_addr, ADDR_SUB_CACHE_CLEAR_TAIL),
    ):
        fn_addr = RESIDENT_BASE + len(buf)
        syms[tag] = fn_addr
        part = _asm(
            """
            ldr r0, [pc, #0x14]
            ldr r1, [pc, #0x14]
            mvn r2, #0
            clr_loop:
            str r2, [r0], #4
            cmp r0, r1
            blo clr_loop
            """,
            fn_addr,
        )
        assert len(part) == 24
        buf.extend(part)
        buf.extend(encode_arm_branch(RESIDENT_BASE + len(buf), tail_addr, link=False))
        buf.extend(struct.pack("<2I", ext_addr, ext_addr + EXT_TABLE_BYTES))

    # ---- 2. Font 1 single-char +7px advance, safe wrap, and direct-glyph banner helpers ----
    # str_wrap_check: replaces `ldr r0, [sp, #0x44]` at 0x02014908 / 0x02014AB0.
    # Suppresses auto-wrap when the next halfword is a control code (>= 0x8000, e.g. {nl}, {color}, {end}),
    # so an exact-width line before {nl} never double-wraps. Clobbers r0, r1 (both dead at the call sites).
    emit_fn(
        "str_wrap_check",
        """
        ldr r0, [sp, #0x44]
        cmp r0, #0
        bxeq lr
        lsl r1, r4, #1
        ldrh r1, [r6, r1]
        cmp r1, #0x8000
        movhs r0, #0
        bx lr
        """,
    )

    # banner_draw_*: tail-call wrappers for direct-glyph battle/level-up loops converted to 7px half-cells.
    # Single-char glyphs 0x000C..0x007F let caller add +1 (+7px); digraphs/spaces/digits add +1 here (+14px total).
    for tag, reg, draw_fn in (
        ("banner_draw_main_r4", "r4", ADDR_DRAW_GLYPH_MAIN),
        ("banner_draw_sub_r5", "r5", ADDR_DRAW_GLYPH_SUB),
        ("banner_draw_main_r5", "r5", ADDR_DRAW_GLYPH_MAIN),
    ):
        fn_addr = RESIDENT_BASE + len(buf)
        syms[tag] = fn_addr
        part = _asm(
            f"""
            cmp r2, #0x0C
            blo add_extra
            cmp r2, #0x7F
            bls tail_call
            add_extra:
            add {reg}, {reg}, #1
            tail_call:
            """,
            fn_addr,
        )
        assert len(part) == 20
        buf.extend(part)
        buf.extend(encode_arm_branch(RESIDENT_BASE + len(buf), draw_fn, link=False))

    # f1_halfcell_len: exact half-cell length of a Font 1 string (1 per single-char 0x0C..0x7F,
    # 2 per digraph/other, 0 for control codes >= 0x8000 and 0xFFFF terminator). Replaces 0x0201CC74
    # at the 9 centered label call sites so odd-length English labels center cleanly without +1 bias.
    emit_fn(
        "f1_halfcell_len",
        """
        mov r1, #0
        hcl_loop:
        ldrh r2, [r0], #2
        add r3, r2, #1
        cmp r3, #0x10000
        beq hcl_done
        cmp r2, #0x8000
        bhs hcl_loop
        add r1, r1, #1
        cmp r2, #0x0C
        blo hcl_add2
        cmp r2, #0x7F
        bls hcl_loop
        hcl_add2:
        add r1, r1, #1
        b hcl_loop
        hcl_done:
        mov r0, r1
        bx lr
        """,
    )

    # f1_advance_str: inputs r6=str_ptr, r4=idx, r5=cur_x; returns r0=next_x; clobbers r0, r1
    emit_fn(
        "f1_advance_str",
        """
        lsl r1, r4, #1
        ldrh r1, [r6, r1]
        cmp r1, #0x0C
        blo adv14
        cmp r1, #0x7F
        bhi adv14
        add r0, r5, #7
        bx lr
        adv14:
        add r0, r5, #14
        bx lr
        """,
    )

    # f1_advance_dlg: replaces `mov r0, #0xe` at 0x0200E07C and 0x0200E26C; preserves r1, r2; clobbers r0, r3
    # Reads *(u16*)(0x021B9110 + (*(u32*)0x021B7030) * 0x12 + 0x0A)
    # 13 insns (52 bytes) + 2 literals (+0x34 = 0x021B7030, +0x38 = 0x021B9110):
    #   ins0 (+0x00): ldr r0, [pc, #0x2C] -> +0x34 (0x021B7030)
    #   ins4 (+0x10): ldr r3, [pc, #0x20] -> +0x38 (0x021B9110)
    emit_fn(
        "f1_advance_dlg",
        """
        ldr r0, [pc, #0x2C]
        ldr r3, [r0]
        mov r0, #0x12
        mul r0, r3, r0
        ldr r3, [pc, #0x20]
        add r0, r3, r0
        ldrh r3, [r0, #0x0A]
        mov r0, #14
        cmp r3, #0x0C
        blo dlg_ret
        cmp r3, #0x7F
        movls r0, #7
        dlg_ret:
        bx lr
        """,
        [0x021B7030, 0x021B9110],
    )

    # dlg_wrap: patched via B at 0x0200E0A8 (r0 = &dlg_x = 0x021B6C48)
    #   ldrh r2, [r0]
    #   cmp r2, #0xE0
    #   blt ADDR_DLG_WRAP_DONE
    #   mov r2, #0
    #   strh r2, [r0]
    #   b ADDR_DLG_WRAP_ROW
    w_addr = RESIDENT_BASE + len(buf)
    syms["dlg_wrap"] = w_addr
    buf.extend(_asm("ldrh r2, [r0]\ncmp r2, #0xE0", w_addr))
    buf.extend(encode_arm_branch(RESIDENT_BASE + len(buf), ADDR_DLG_WRAP_DONE, link=False, cond=0xB))  # blt
    buf.extend(_asm("mov r2, #0\nstrh r2, [r0]", RESIDENT_BASE + len(buf)))
    buf.extend(encode_arm_branch(RESIDENT_BASE + len(buf), ADDR_DLG_WRAP_ROW, link=False))

    # card_detail_y_check: called via BL at 0x02034220 (replaces `cmp r6, #0xd`).
    # If r6 <= 13, scans ability_ptr->desc for {nl} (0x80E0); if present, forces r6 = 14 so both
    # 0x02034224 (text Y = 0x88 vs 0x90) and 0x020343A8 (2-line vs 1-line blue box sprite) select 2-line layout.
    # 15 insns (60 bytes = 0x3C) + 3 literals at +0x3C (ADDR_ABILITY_PTR_VAR), +0x40 (0x80E0), +0x44 (0xFFFF):
    #   ins2 (+0x08): pc = +0x10 -> +0x3C => #0x2C
    #   ins5 (+0x14): pc = +0x1C -> +0x40 => #0x24
    #   ins6 (+0x18): pc = +0x20 -> +0x44 => #0x24
    cdy_addr = RESIDENT_BASE + len(buf)
    syms["card_detail_y_check"] = cdy_addr
    cdy_part = _asm(
        """
        cmp r6, #0x0D
        bgt cdy_ret
        ldr r0, [pc, #0x2C]
        ldr r0, [r0]
        ldr r0, [r0, #8]
        ldr r2, [pc, #0x24]
        ldr r3, [pc, #0x24]
        cdy_loop:
        ldrh r1, [r0], #2
        cmp r1, r3
        beq cdy_done
        cmp r1, r2
        bne cdy_loop
        mov r6, #0x0E
        cdy_done:
        cmp r6, #0x0D
        cdy_ret:
        bx lr
        """,
        cdy_addr,
    )
    assert len(cdy_part) == 15 * 4
    buf.extend(cdy_part)
    buf.extend(struct.pack("<3I", ADDR_ABILITY_PTR_VAR, 0x000080E0, 0x0000FFFF))

    # card_detail_draw: replaces 0x0204A134 via B (r0=str_ptr, r1=center_x, r2=base_y, r3=pal, [sp+4]=max_cols).
    # Splits lines on {nl} (0x80E0) or max_cols*14 px, advances +7 px for single-char glyphs 0x000C..0x007F
    # and +14 px for digraphs/others, and centers each line independently around center_x.
    cd_addr = RESIDENT_BASE + len(buf)
    syms["card_detail_draw"] = cd_addr
    cd_part = _asm(
        """
        push {r4, r5, r6, r7, r8, r9, r10, r11, lr}
        sub sp, sp, #0x14
        mov r4, r0
        mov r7, r1
        add r8, r2, #0x12
        mov r9, r3
        ldrsh r0, [sp, #0x3C]
        mov r1, #14
        mul r10, r0, r1
        mov r11, #0x8000
        orr r11, r11, #0xE0
        cd_next_line:
        mov r5, r4
        mov r6, #0
        cd_scan_loop:
        ldrh r1, [r5]
        add r0, r1, #1
        cmp r0, #0x10000
        beq cd_scan_done
        cmp r1, r11
        beq cd_scan_done
        mov r2, #14
        cmp r1, #0x0C
        blo cd_scan_w
        cmp r1, #0x7F
        movls r2, #7
        cd_scan_w:
        add r0, r6, r2
        cmp r0, r10
        ble cd_scan_accept
        cmp r5, r4
        bhi cd_scan_done
        cd_scan_accept:
        mov r6, r0
        add r5, r5, #2
        b cd_scan_loop
        cd_scan_done:
        sub r6, r7, r6, lsr #1
        cd_draw_loop:
        cmp r4, r5
        bhs cd_line_done
        mov r0, #0
        str r0, [sp]
        str r0, [sp, #4]
        str r0, [sp, #8]
        mov r0, #0x11
        str r0, [sp, #0x0C]
        ldrh r2, [r4], #2
        mov r0, r6
        mov r1, r8
        cmp r2, #0x0C
        blo cd_adv14
        cmp r2, #0x7F
        bhi cd_adv14
        add r6, r6, #7
        b cd_do_draw
        cd_adv14:
        add r6, r6, #14
        cd_do_draw:
        lsl r2, r2, #16
        asr r2, r2, #16
        mov r3, r9
        nop
        b cd_draw_loop
        cd_line_done:
        ldrh r1, [r4]
        add r0, r1, #1
        cmp r0, #0x10000
        beq cd_ret
        cmp r1, r11
        addeq r4, r4, #2
        add r8, r8, #0x10
        b cd_next_line
        cd_ret:
        add sp, sp, #0x14
        pop {r4, r5, r6, r7, r8, r9, r10, r11, lr}
        bx lr
        """,
        cd_addr,
    )
    cd_mut = bytearray(cd_part)
    # Locate the single `nop` placeholder and patch to `bl ADDR_DRAW_GLYPH_MAIN`
    nop_offs = [o for o in range(0, len(cd_mut), 4) if struct.unpack_from("<I", cd_mut, o)[0] in (0xE1A00000, 0xE320F000)]
    assert len(nop_offs) == 1, f"expected 1 nop in card_detail_draw, found {nop_offs}"
    bl_off = nop_offs[0]
    cd_mut[bl_off : bl_off + 4] = encode_arm_branch(cd_addr + bl_off, ADDR_DRAW_GLYPH_MAIN, link=True)
    buf.extend(cd_mut)

    # ---- 3. Font 2 12x12 digraph hooks (2x 6x12 native ASCII per 2x2 tile block) ----
    # f2_glyph_byte: called via BL at 0x02067388 (inputs r0=0x0219F204, r1=byte_offset; clobbers r0, r1, r2)
    # 6 insns (24 bytes) + 2 literals (+0x18 = F2_ORIG_GLYPH_BYTES, +0x1C = f2_bank_addr):
    #   ins0 (+0x00): ldr r2, [pc, #0x10] -> +0x18
    #   ins3 (+0x0C): ldrhs r0, [pc, #0x08] -> +0x1C
    emit_fn(
        "f2_glyph_byte",
        """
        ldr r2, [pc, #0x10]
        cmp r1, r2
        subhs r1, r1, r2
        ldrhs r0, [pc, #0x08]
        ldrb r0, [r0, r1]
        bx lr
        """,
        [F2_ORIG_GLYPH_BYTES, f2_bank_addr],
    )

    # f2_sjis: patched via B at 0x02066B80 (r0=ptr_to_byte0, r7=x, [sp,#0x20]=color)
    # If *(u8*)r0 == 0x7F (our tagged English string: 0x7F, 0x00, u16 digraphs..., 0xFFFF):
    #   call 0x02066B00(r7, r0 + 2, [sp, #0x20]) and jump to 0x02066D44 (end).
    # Else execute original `ldrsb r0, [r0]` and jump to 0x02066B84.
    s_addr = RESIDENT_BASE + len(buf)
    syms["f2_sjis"] = s_addr
    s_part = _asm(
        """
        ldrb r4, [r0]
        cmp r4, #0x7F
        bne f2_sjis_orig
        add r1, r0, #2
        mov r0, r7
        ldr r2, [sp, #0x20]
        nop
        nop
        f2_sjis_orig:
        ldrsb r0, [r0]
        nop
        """,
        s_addr,
    )
    assert len(s_part) == 40
    s_mut = bytearray(s_part)
    s_mut[24:28] = encode_arm_branch(s_addr + 24, ADDR_F2_U16_FN, link=True)
    s_mut[28:32] = encode_arm_branch(s_addr + 28, ADDR_F2_SJIS_END, link=False)
    s_mut[36:40] = encode_arm_branch(s_addr + 36, ADDR_F2_SJIS_CONT, link=False)
    buf.extend(s_mut)

    # Align end of hook code to 16 bytes
    while len(buf) & 0xF:
        buf.extend(b"\x00")

    return bytes(buf), syms


def verify_no_swallowed_branch(orig_arm9: bytes, addr: int, span_len: int) -> None:
    """Assert no ARM B/BL within +-4 KiB targets strictly inside (addr, addr + span_len)."""
    if span_len <= 4:
        return
    lo = max(0, (addr - BASE) - 0x1000)
    hi = min(len(orig_arm9) - 3, (addr - BASE) + span_len + 0x1000)
    for off in range(lo, hi, 4):
        src = BASE + off
        if addr <= src < addr + span_len:
            continue  # internal branch inside the replaced span itself cannot execute after replacement
        w = struct.unpack_from("<I", orig_arm9, off)[0]
        if (w & 0x0E000000) == 0x0A000000:
            imm = w & 0x00FFFFFF
            if imm & 0x800000:
                imm -= 0x1000000
            tgt = BASE + off + 8 + (imm << 2)
            if addr < tgt < addr + span_len:
                raise AssertionError(
                    f"Hook span 0x{addr:08X}..0x{addr+span_len:08X} swallows branch from 0x{BASE+off:08X} -> 0x{tgt:08X}"
                )


def f2_reveal_sites(orig_arm9: bytes, slot: int) -> Dict[int, int]:
    """Wireless strings are revealed cell by cell: `mov r1, #N` before `bl 0x02067614`, N = the JP cell count.
    Returns {arm9 offset of that mov: N} for every call that follows a load of the string pointer at `slot`."""
    sites = {}
    for off in range(max(0, slot - 0x1000), min(len(orig_arm9) - 4, slot + 0x1000), 4):  # pools sit either side
        w = struct.unpack_from("<I", orig_arm9, off)[0]
        if (w & 0x0F7F0000) != 0x051F0000 or off + 8 + (w & 0xFFF if w & 0x800000 else -(w & 0xFFF)) != slot:
            continue
        for call in range(off + 4, off + 120, 4):
            c = struct.unpack_from("<I", orig_arm9, call)[0]
            if c >> 24 == 0xEB and call + 8 + (((c & 0xFFFFFF) ^ 0x800000) - 0x800000) * 4 == 0x67614:
                mov, cells = _mov_r1(orig_arm9, call)
                if mov is None:
                    break
                sites[mov] = (cells, 1)
                # The tile upload next to it (`bl 0x020675C0`, r1 = 4 tiles per cell) must grow with it
                for copy in range(call - 0x30, call + 0x20, 4):
                    k = struct.unpack_from("<I", orig_arm9, copy)[0]
                    if k >> 24 == 0xEB and copy + 8 + (((k & 0xFFFFFF) ^ 0x800000) - 0x800000) * 4 == 0x675C0:
                        tmov, tiles = _mov_r1(orig_arm9, copy)
                        if tiles == cells * 4:
                            sites[tmov] = (tiles, 4)
                break
    return sites


def _mov_r1(arm9: bytes, call: int) -> Tuple[Optional[int], int]:
    """The `mov r1, #imm` that sets up the call at arm9 offset `call`: (its offset, imm) or (None, 0)."""
    for off in range(call - 4, call - 20, -4):
        w = struct.unpack_from("<I", arm9, off)[0]
        if w & 0xFFFFF000 == 0xE3A01000:
            return off, w & 0xFFF
    return None, 0


def install_engine_hooks(
    arm9: bytearray,
    orig_arm9: bytes,
    overflow_pool: bytes,
    f2_glyph_bank: bytes,
    put: Callable[[bytearray, int, bytes, str], None],
) -> Dict[str, int]:
    """Patch ARM9 hook sites and append the 3rd NitroSDK autoload block.

    Layout of resident block at RESIDENT_BASE (0x023A8000):
      [0 .. hook_len)                               hook code + literals
      [hook_len .. +f2_len)                         Font 2 12x12 digraph glyph bank (18B/glyph)
      [overflow_off .. +overflow_len)               overflow string pool (aligned to 4)
      [bss_start .. bss_start + 2*EXT_TABLE_BYTES)  ext_main_cache (8 KiB) + ext_sub_cache (8 KiB)
    """
    dummy_blob, _ = assemble_hook_blob(RESIDENT_BASE, RESIDENT_BASE, RESIDENT_BASE)
    hook_len = len(dummy_blob)
    f2_padded = f2_glyph_bank + bytes((-len(f2_glyph_bank)) & 3)
    f2_bank_addr = RESIDENT_BASE + hook_len
    overflow_base = f2_bank_addr + len(f2_padded)
    ovf = overflow_pool + bytes((-len(overflow_pool)) & 3)
    copy_len = hook_len + len(f2_padded) + len(ovf)
    pad_to_bss = (-copy_len) & 0xF
    copy_len += pad_to_bss
    ext_main_addr = RESIDENT_BASE + copy_len
    ext_sub_addr = ext_main_addr + EXT_TABLE_BYTES
    bss_len = EXT_TABLE_BYTES * 2
    resident_end = (RESIDENT_BASE + copy_len + bss_len + 0x1F) & ~0x1F
    total_size = resident_end - RESIDENT_BASE
    assert total_size <= MAX_RESIDENT_SIZE, f"resident block {total_size} > cap {MAX_RESIDENT_SIZE}"
    assert resident_end <= MAIN_ARENA_HI

    hook_blob, syms = assemble_hook_blob(ext_main_addr, ext_sub_addr, f2_bank_addr)
    assert len(hook_blob) == hook_len
    resident_copy = hook_blob + f2_padded + ovf + bytes(pad_to_bss)
    assert len(resident_copy) == copy_len

    # Verify original bytes at every hook site
    for addr, exp_word in EXPECTED_ORIG.items():
        off = addr - BASE
        actual = struct.unpack_from("<I", orig_arm9, off)[0]
        assert actual == exp_word, (
            f"Hook site 0x{addr:08X} mismatch: expected 0x{exp_word:08X}, got 0x{actual:08X}"
        )

    # 1. Install dead-BLZ cache flush at 0x02000920 & branch from 0x02000A08
    flush_stub = assemble_autoload_flush(resident_end)
    assert len(flush_stub) == 48
    # Note: 0x02000920..0x02000950 is inside dead BLZ code skipped when compStaticEnd == 0
    assert struct.unpack_from("<I", orig_arm9, ADDR_MODPARAMS - BASE + 0x14)[0] == 0, "compStaticEnd != 0"
    put(arm9, ADDR_DEAD_BLZ_FLUSH - BASE, flush_stub, "hook:autoload_flush")
    put(arm9, ADDR_AUTOLOAD_RET - BASE, encode_arm_branch(ADDR_AUTOLOAD_RET, ADDR_DEAD_BLZ_FLUSH, link=False), "hook:autoload_ret")

    # 2. Patch all 1-instruction hook sites
    patches = [
        (ADDR_MAIN_CACHE_GET1, syms["main_cache_get"], True, "hook:main_cache_get1"),
        (ADDR_MAIN_CACHE_GET2, syms["main_cache_get"], True, "hook:main_cache_get2"),
        (ADDR_MAIN_CACHE_SET, syms["main_cache_set"], True, "hook:main_cache_set"),
        (ADDR_MAIN_CACHE_EVICT, syms["main_cache_evict"], True, "hook:main_cache_evict"),
        (ADDR_MAIN_CACHE_CLEAR, syms["main_cache_clear"], True, "hook:main_cache_clear"),
        (ADDR_SUB_CACHE_GET1, syms["sub_cache_get"], True, "hook:sub_cache_get1"),
        (ADDR_SUB_CACHE_GET2, syms["sub_cache_get"], True, "hook:sub_cache_get2"),
        (ADDR_SUB_CACHE_SET, syms["sub_cache_set"], True, "hook:sub_cache_set"),
        (ADDR_SUB_CACHE_EVICT, syms["sub_cache_evict"], True, "hook:sub_cache_evict"),
        (ADDR_SUB_CACHE_CLEAR, syms["sub_cache_clear"], True, "hook:sub_cache_clear"),
        (ADDR_STR_SUB_WRAP, syms["str_wrap_check"], True, "hook:str_sub_wrap"),
        (ADDR_STR_MAIN_WRAP, syms["str_wrap_check"], True, "hook:str_main_wrap"),
        (ADDR_STR_SUB_ADV, syms["f1_advance_str"], True, "hook:str_sub_adv"),
        (ADDR_STR_MAIN_ADV, syms["f1_advance_str"], True, "hook:str_main_adv"),
        (ADDR_STR_BOOT_ADV, syms["f1_advance_str"], True, "hook:str_boot_adv"),
        (ADDR_DLG_ADV, syms["f1_advance_dlg"], True, "hook:dlg_adv"),
        (ADDR_DLG_WRAP, syms["dlg_wrap"], False, "hook:dlg_wrap"),
        (ADDR_CHOICE_ADV, syms["f1_advance_dlg"], True, "hook:choice_adv"),
        (ADDR_CARD_DETAIL_Y_CMP, syms["card_detail_y_check"], True, "hook:card_detail_y_check"),
        (ADDR_CARD_DETAIL_DRAW, syms["card_detail_draw"], False, "hook:card_detail_draw"),
        *[(a, syms["f1_halfcell_len"], True, f"hook:center_bl_{a:X}") for a, _ in CENTER_BL_CALLS],
        *[(a, syms["f1_halfcell_len"], True, f"hook:center_bc_{a:X}") for a, _ in CENTER_BC_CALLS],
        (ADDR_F2_SJIS_LD, syms["f2_sjis"], False, "hook:f2_sjis"),
        (ADDR_F2_GLYPH_LD, syms["f2_glyph_byte"], True, "hook:f2_glyph_byte"),
        *[(a, syms["banner_draw_main_r4"], True, f"hook:banner_main_r4_{a:X}") for a in BANNER_DRAW_MAIN_R4_SITES],
        *[(a, syms["banner_draw_sub_r5"], True, f"hook:banner_sub_r5_{a:X}") for a in BANNER_DRAW_SUB_R5_SITES],
        *[(a, syms["banner_draw_main_r5"], True, f"hook:banner_main_r5_{a:X}") for a in BANNER_DRAW_MAIN_R5_SITES],
    ]
    for src, dst, is_bl, label in patches:
        verify_no_swallowed_branch(orig_arm9, src, 4)
        put(arm9, src - BASE, encode_arm_branch(src, dst, link=is_bl), label)
    # Direct-glyph battle/level-up banner pitch (14px -> 7px half-cells) and digit-count advance (*2)
    for addr in BANNER_PITCH_R0_SITES:
        put(arm9, addr - BASE, _asm("mov r0, #7", addr), f"hook:banner_pitch7_r0_{addr:X}")
    for addr in BANNER_PITCH_R2_SITES:
        put(arm9, addr - BASE, _asm("mov r2, #7", addr), f"hook:banner_pitch7_r2_{addr:X}")
    for addr, reg, _ in BANNER_NUM_ADV_SITES:
        put(arm9, addr - BASE, _asm(f"add r0, {reg}, r0, lsl #1", addr), f"hook:banner_num2x_{addr:X}")
    put(arm9, ADDR_BANNER_HP_MUL - BASE, _asm("smulbb r2, r5, r2", ADDR_BANNER_HP_MUL), "hook:banner_hp_col_r5")
    # Centered label pitch (14px -> 7px half-cells), bottom-left center (0x34 -> 0x2C = 44), Gallery/Touch/Title centering
    for addr in CENTER_PITCH7_SITES:
        put(arm9, addr - BASE, _asm("mov r1, #7", addr), f"hook:center_pitch7_{addr:X}")
    for addr in CENTER_BL_RSB_SITES:
        put(arm9, addr - BASE, _asm("rsb r1, r1, #0x2C", addr), f"hook:center_bl_44_{addr:X}")
    for addr in CENTER_BL_RSB_R0_SITES:
        put(arm9, addr - BASE, _asm("rsb r0, r0, #0x2C", addr), f"hook:center_bl_r0_44_{addr:X}")
    put(arm9, ADDR_GALLERY_HDR_X - BASE, _asm("mov r1, #0x14", ADDR_GALLERY_HDR_X), "hook:gallery_hdr_x")
    for addr in TOUCH_SCREEN_X_SITES:
        put(arm9, addr - BASE, _asm("mov r1, #0x45", addr), f"hook:touch_screen_x_{addr:X}")
    put(arm9, ADDR_TITLE_PROMPT_X - BASE, _asm("add r0, r0, #0x1E", ADDR_TITLE_PROMPT_X), "hook:title_prompt_x")
    put(arm9, ADDR_TITLE_PROMPT_LEN - BASE, _asm("cmp r0, #0x0E", ADDR_TITLE_PROMPT_LEN), "hook:title_prompt_len")
    # Raise Font 2 max glyph_id clamp from 0x230 to 0x1000 (`cmp r4, #0x1000`)
    put(arm9, ADDR_F2_U16_CMP - BASE, _asm("cmp r4, #0x1000", ADDR_F2_U16_CMP), "hook:f2_max_glyph")

    # 3. Lower OS_GetInitArenaHi(MAIN) literal at 0x020890C0 from 0x023E0000 to RESIDENT_BASE
    assert struct.unpack_from("<I", orig_arm9, ADDR_ARENA_HI_LIT - BASE)[0] == MAIN_ARENA_HI
    put(arm9, ADDR_ARENA_HI_LIT - BASE, struct.pack("<I", RESIDENT_BASE), "hook:arena_hi")

    # 4. Append 3rd autoload payload + updated 3-entry autoloadList to arm9.bin
    orig_list_start, orig_list_end, autoload_start = struct.unpack_from("<3I", orig_arm9, ADDR_MODPARAMS - BASE)
    assert orig_list_start == 0x021B68A0 and orig_list_end == 0x021B68B8 and autoload_start == 0x021B6520
    orig_entries = orig_arm9[orig_list_start - BASE : orig_list_end - BASE]
    new_entry = struct.pack("<3I", RESIDENT_BASE, copy_len, bss_len)
    new_list_off = orig_list_start - BASE + copy_len
    new_list_start = BASE + new_list_off
    new_list_end = new_list_start + len(orig_entries) + len(new_entry)

    # Resize arm9 to hold payload + 36-byte autoload list
    new_arm9_len = new_list_off + len(orig_entries) + len(new_entry)
    assert BASE + new_arm9_len < RESIDENT_BASE - 0x10000, "arm9 grew too close to RESIDENT_BASE"
    arm9.extend(bytes(new_arm9_len - len(arm9)))

    put(arm9, orig_list_start - BASE, resident_copy, "autoload:resident_payload")
    put(arm9, new_list_off, orig_entries + new_entry, "autoload:list3")
    put(arm9, ADDR_MODPARAMS - BASE, struct.pack("<2I", new_list_start, new_list_end), "autoload:modparams")

    return {
        "hook_base": RESIDENT_BASE,
        "hook_len": hook_len,
        "f2_bank_addr": f2_bank_addr,
        "f2_bank_len": len(f2_padded),
        "overflow_base": overflow_base,
        "overflow_len": len(ovf),
        "ext_main_cache": ext_main_addr,
        "ext_sub_cache": ext_sub_addr,
        "resident_end": resident_end,
        "new_arm9_len": new_arm9_len,
    }
