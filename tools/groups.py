"""groups.py: Canonical UI box-group classifier and non-text exclusion list for Tsubasa Chronicle (NDS).

Shared by tools/insert.py, tools/export_boxes.py, and tools/batches.py so every string in script/*.json
maps deterministically to the exact screen/box variant it renders in.
"""
from __future__ import annotations

import re
from typing import Dict, Optional

# False-positive 32-bit pointer slots found in ARM9 (16-bit integer pairs that by coincidence equalled
# a Font 1 RAM address). NEVER repoint these slots.
BAD_SLOTS = frozenset({
    0x091B4C,  # .rodata sequential u16 table (0x0214, 0x0215) -> 0x02150214
    0x091B50,  # .rodata sequential u16 table (0x0216, 0x0217) -> 0x02170216
    0x198C98,  # struct 16-bit coord/param pair (400, 536)     -> 0x02180190
})

# Non-text / data entries that must NEVER be replaced with markers or translated.
DATA_IDS = frozenset({
    "f1_158B4C",  # ' 0123456789／' digit-to-glyph lookup table indexed by 0x02060A18
    "f1_1814F8",  # 'あいうえお...わ' unused kana grid (0 callers of 0x02017820)
    "f1_170216",  # false-positive target of BAD_SLOT 0x091B50 (suffix inside real string)
    "f1_180190",  # false-positive target of BAD_SLOT 0x198C98 (suffix inside real string)
    # Wireless binary data structs mis-extracted as Font 2 strings in Phase 4 (not text!)
    "f2_1A27F4",  # 36-byte wireless config struct (0x40, 0, 0x20, 0x22, 0xFF9D, ...)
    "f2_1A2818",  # 36-byte wireless config struct (0x40, 0, 0x20, 0x02, 0xFF9D, ...)
    "f2_1AA3AC",  # binary struct (u32 7, u32 0, u32 0xFFFF, u32 0x1000)
    # tbl_23[14..22]: 9 Shift-JIS hex/ID labels ('１　Ｄ９０' .. '９　４０３'), unused/debug data
    "sjis_18B328",
    "sjis_18B334",
    "sjis_18B340",
    "sjis_18B34C",
    "sjis_18B358",
    "sjis_18B364",
    "sjis_18B370",
    "sjis_18B380",
    "sjis_18B390",
})

# Special 3-glyph boot date separator array ('年月日'), indexed individually at [0],[1],[2] by 0x02017158/26C/380.
DATE_SEP_ID = "f1_14DFB0"

# Direct-glyph battle/level-up banner strings drawn via fixed +14px loops (0x0203F25C..0x02060DDC).
BATTLE_BANNER_IDS = frozenset({
    "f1_14DF80",  # コイン
    "f1_14D598",  # 枚を
    "f1_152B0C",  # 手に入れた。
    "f1_155E90",  # 延長戦に入ります！
    "f1_15ACE0",  # カードを選択してください。
    "f1_14F098",  # カードは
    "f1_155828",  # 特殊能力を覚えた！
    "f1_151450",  # カードが
    "f1_15848C",  # レベルアップしました！
    "f1_15E2E4",  # ポイントを割り振ってください。
    "f1_14FCD4",  # レベルが
    "f1_154C34",  # に上がりました！
    "f1_14E980",  # HPが
    "f1_15394C",  # になりました。
})

# Bottom-left menu/header box labels (72px interior -> max 10 cells; also used in menu rows)
MENU_HEADER_IDS = frozenset({
    "f1_14D4F0",  # 設定
    "f1_14D838",  # カード
    "f1_14DC20",  # セーブ
    "f1_14FBD8",  # ショップ
    "f1_150BF8",  # アイテム
    "f1_15157C",  # メニュー
    "f1_151A44",  # ギャラリー
})

# Config row label & narrow right-side ON/OFF toggle
CONFIG_LABEL_IDS = frozenset({
    "f1_151D8C",  # バトル演出
    "f1_15299C",  # エンディング
})
CONFIG_TOGGLE_IDS = frozenset({
    "f1_14D1B0",  # オン
    "f1_14D330",  # オフ
})

# Narrow centered blue/gold popup on map/story top screen (measured: 20 cells = 140px)
CENTER_POPUP_IDS = frozenset({
    "f1_15623C",  # 画面をタッチしてね。
})

# Multi-line warning / confirmation / error popup messages in f1_literals (self-wrap at 28 cells)
POPUP_MSG_IDS = frozenset({
    "f1_184024",  # はじめから遊ぶ場合はセーブデータが上書きされます...
    "f1_15D6A4",  # デッキ枚数が16枚ありません。
    "f1_15BFA4",  # デッキ編集画面でデッキを編集
    "f1_153C4C",  # してください。
    "f1_15D124",  # セーブデータが破損しています。
    "f1_15B8E4",  # このままゲームを続けますか？
    "f1_1550D0",  # セーブしています。
    "f1_15A0F4",  # 電源を切らないでください。
    "f1_157334",  # セーブが終わりました。
    "f1_155238",  # ロードしています。
    "f1_1544C8",  # ロードしました。
    "f1_178444",  # データを読めませんでした。...
    "f1_1783F8",  # データを書けませんでした。...
    "f1_165E5C",  # データをセーブしてタイトル画面に戻ります。
    "f1_162AE4",  # セーブしてゲームの内容を保存しますか？
})

# Concatenated item/card obtain fragments around an item or card name
CONCAT_FRAG_IDS = frozenset({
    "f1_14D0DC",  # 」
    "f1_14D104",  # 」
    "f1_15297C",  # カード「
    "f1_153C0C",  # アイテム「
    "f1_15273C",  # を手に入れた
    "f1_15298C",  # を手に入れた
    "f1_153A7C",  # を手に入れた。
    "f1_153EEC",  # を手に入れた！
    "f1_151D68",  # を使った。
    "f1_15223C",  # を売った。
})

# Camp / config / gallery description lines (self-wrap at 28 cells)
MENU_DESC_IDS = frozenset({
    "f1_15434C",  # 設定を行います。
    "f1_15761C",  # アイテムを使用します。
    "f1_15A0D8",  # カードデッキを編集します。
    "f1_15B8C4",  # ゲームの内容をセーブします。
    "f1_15E824",  # ギャラリーを見ることができます。
    "f1_16BF78",  # バトル演出のオン、オフを切り替えることができます。
    "f1_16D49C",  # バックライトのオン、オフを切り替えることができます。
})

# Wireless Mokona-box prompts (10 Font 2 cells = 20 ASCII chars; measured in wireless_host)
F2_MOKONA_IDS = frozenset({
    "f2_1A2A4C",  # ルームを見つけたの！
    "f2_1A2A64",  # ルームを探してるよ。
    "f2_1A2AAC",  # 参加者を見つけたの。
    "f2_1A2AC4",  # 通信相手を選んでね。
})

BOOT_LABEL_IDS = frozenset({
    "f1_1575EC",  # 今日のラッキーカラーは
    "f1_154298",  # ラッキーキャラは
})

CTRL_RE = re.compile(r"\{[a-zA-Z0-9_]+(?::[0-9A-Fa-f]+)?\}")


def strip_controls(text: str) -> str:
    return CTRL_RE.sub("", text)


def is_empty_or_control_only(jp: str) -> bool:
    """True if JP contains no visible non-space characters (empty, space-only, or control codes only)."""
    return strip_controls(jp).strip(" \u3000") == ""


def is_data_entry(entry: dict) -> bool:
    return entry["id"] in DATA_IDS or entry.get("status") == "data"


def valid_slots(entry: dict) -> list[int]:
    return [int(s, 16) for s in entry["slots"] if int(s, 16) not in BAD_SLOTS]


def classify_entry(bank: str, entry: dict) -> Optional[str]:
    """Return the box group name for an entry, or None if it is non-text/data/empty/keep."""
    eid = entry["id"]
    jp = entry["jp"]
    if is_data_entry(entry) or entry.get("status") == "keep":
        return None
    if is_empty_or_control_only(jp):
        return None

    srcs = entry.get("sources", [])

    if bank == "ascii":
        return None

    if bank == "sjis":
        if eid in ("sjis_1AA114", "sjis_1AA36C", "sjis_1AA38C"):
            return "f2_sjis_prompt"
        if eid in ("sjis_1B5CA0", "sjis_1B5CD8"):
            return "debug_flash"
        return None

    if bank == "f2_wireless":
        if any(s.startswith("tbl102:") for s in srcs):
            return "f2_card_name"
        if eid in F2_MOKONA_IDS:
            return "f2_prompt_mokona"
        return "f2_prompt"

    if bank == "f1_lucky":
        idxs = [int(s.split(":")[1]) for s in srcs if s.startswith("lucky:")]
        if idxs and min(idxs) < 7:
            return "boot_lucky_color"
        return "boot_lucky_char"

    if bank == "f1_secondary":
        idxs = [int(s.split(":")[1]) for s in srcs if s.startswith("tbl122:")]
        idx = min(idxs) if idxs else 0
        if idx < 18:
            return "item_name"
        if idx < 36:
            return "item_desc"
        return "map_name"

    if bank == "f1_structs":
        addrs = [int(s.split(":")[1], 16) for s in srcs if s.startswith("struct:") and int(s.split(":")[1], 16) not in BAD_SLOTS]
        if not addrs:
            return None
        a = min(addrs)
        if 0x1946C4 <= a <= 0x1946D4:
            return "gallery_cat"
        if 0x1946E0 <= a <= 0x1946F4:
            return "menu_desc"
        if 0x19524C <= a <= 0x1952A8:
            return "battle_quote"
        if 0x19AA20 <= a < 0x19BB00:
            return "card_name"
        if 0x19EEA0 <= a < 0x19F200:
            return "ability_trigger" if ((a - 0x19EEA0) % 0x14) == 0 else "ability_desc"
        return "ui_prompt"

    if bank == "f1_literals":
        if eid == DATE_SEP_ID:
            return "boot_date_sep"
        if eid == "f1_1844D4":
            return "credits"
        if eid == "f1_15B924":
            return "ending_line"
        if eid in BOOT_LABEL_IDS:
            return "boot_lucky_label"
        if eid in MENU_HEADER_IDS:
            return "menu_header"
        if eid in CONFIG_LABEL_IDS:
            return "config_label"
        if eid in CONFIG_TOGGLE_IDS:
            return "config_toggle"
        if eid in CENTER_POPUP_IDS:
            return "center_popup"
        if eid in MENU_DESC_IDS:
            return "menu_desc"
        if eid in POPUP_MSG_IDS:
            return "popup_msg"
        if eid in BATTLE_BANNER_IDS:
            return "battle_banner"
        if eid in CONCAT_FRAG_IDS:
            return "concat_frag"
        return "ui_prompt"

    if bank == "f1_main":
        idxs = [int(s.split(":")[1]) for s in srcs if s.startswith("main:")]
        idx = min(idxs) if idxs else 239
        if idx < 223:
            return "gallery_char"
        if idx < 239:
            return "gallery_bgm"
        if "{opt_begin:" in jp:
            return "dialogue_choice"
        return "dialogue"

    return None
