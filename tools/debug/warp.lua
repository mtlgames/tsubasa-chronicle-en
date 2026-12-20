-- Debug warp (tools/debug/warp.lua): from a cold boot, wait for the Title Screen (or boot screen),
-- write one scene's RAM / MapScr / EveScr stub and trigger the load.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='ch0_clow'" --frames 1200 --sheet
--   options, each --var NAME=1:
--     GOD   (pin player battle HP to 999 during active battles)
--     NOENC (set map RNG / suppress optional random map events)
--     FAST  (instant dialogue text speed)
--   scene_states.py regen passes SCENE_FLAG/SCENE_VAL (the RAM byte proving the scene is reached):
--   this logs "SCENE_OK <scene>" / "SCENE_FAIL <scene>" each time that check flips, and the last line must be SCENE_OK.
-- Addresses are NDS ARM9 bus addresses (0x02000000 main RAM). Lua 5.1 safe (DeSmuME).

local function peek(a) return memory.readbyte(a) end
local function peek16(a) return memory.readword(a) end
local function peek16u(a) return peek(a) + peek(a + 1) * 256 end
local function peek32(a) return memory.readdword(a) end
local function peek32u(a)
  -- DeSmuME memory.readword/readdword align down; read byte-by-byte for unaligned u16/u32.
  return peek(a) + peek(a + 1) * 256 + peek(a + 2) * 65536 + peek(a + 3) * 16777216
end
local function poke(a, v) memory.writebyte(a, v) end
local function poke16(a, v) memory.writeword(a, v) end
local function poke32(a, v) memory.writedword(a, v) end

-- Key RAM addresses (ATBJ, verified from ARM9 disassembly):
local SAVE_BASE    = 0x021BC6E0 -- 0x1B90 bytes save struct ("TBS\0")
local SAVE_CH      = 0x021BC6EB -- u8: story chapter byte
local SAVE_GOLD    = 0x021BC6EC -- u16: gold/money (0..9999)
local SAVE_WORLD   = 0x021BC6F0 -- u16: current MapScr chapter index (0..18)
local SAVE_DECK    = 0x021BC6F6 -- 16 * 30 B current deck
local SAVE_BAG     = 0x021BC8D6 -- 200 * 30 B card bag
local SAVE_LEVEL   = 0x021BE047 -- u8: player level
local SAVE_HP_CUR  = 0x021BE048 -- u16: player current HP
local SAVE_HP_MAX  = 0x021BE04A -- u16: player base max HP
local SAVE_ITEMS_A = 0x021BE072 -- 18 bytes item IDs (0..17)
local SAVE_ITEMS_B = 0x021BE084 -- 18 bytes item quantities (0..99)
local SAVE_CARDS   = 0x021BE096 -- 239 bytes obtained/shop card flags
local SAVE_FLAGS   = 0x021BE185 -- 100 bytes story flags
local SAVE_VALID   = 0x021B6AD0 -- s8: 0xFF enables "Continue" on Title screen
local TITLE_SCROLL = 0x021B6F14 -- s16: >0 only on Title screen
local FADE_CNT     = 0x021B6D3C -- u16: 0 when fade-in complete
local DLG_STATE    = 0x021B6E1C -- u16: dialogue state (0=idle,1=type,2=end,3=page,4=choice)
local DLG_SPEED    = 0x021B6E60 -- u16: text wait
local DLG_DELAY    = 0x021B6E64 -- u16: text delay
local BTL_MODE     = 0x021B6DA0 -- s16: 0=pre-battle, 1=deck, 2=active battle
local BTL_SUBSTATE = 0x021B6DA4 -- s16: battle sub-state (21=select, 0x0B=win/lvlup, 0x0C=lose)
local BTL_RES_SUB  = 0x021B6C04 -- s16: battle result/level-up sub-state (0x0203F8D0)
local BTL_HP_PLYR  = 0x021B6EAC -- s16: player HP in battle
local BTL_HP_ENEMY = 0x021B6EA8 -- s16: enemy HP in battle
local WL_STATE     = 0x0235F7E8 -- u32: wireless state machine
local EVESCR_BASE  = 0x020ECA7C -- EveScr0509041100 in writable main RAM
local MAPSCR_CH14  = 0x0214A124 + 0x2208 -- 36-byte MapScr[14] in writable main RAM

local function write_bytes(addr, bytes)
  for i = 1, #bytes do poke(addr + i - 1, bytes[i]) end
end

local function prep_save(ch, opts)
  opts = opts or {}
  poke(SAVE_BASE + 0, 0x54)
  poke(SAVE_BASE + 1, 0x42)
  poke(SAVE_BASE + 2, 0x53)
  poke(SAVE_BASE + 3, 0x00)
  poke(SAVE_BASE + 5, 0x00)
  poke(SAVE_VALID, 0xFF)
  poke(SAVE_CH, ch)
  poke16(SAVE_WORLD, ch)
  if opts.gold then poke16(SAVE_GOLD, opts.gold) end
  if opts.level then poke(SAVE_LEVEL, opts.level) end
  if opts.hp then poke16(SAVE_HP_CUR, opts.hp); poke16(SAVE_HP_MAX, opts.hp) end
  if opts.all_items then
    for i = 0, 17 do
      poke(SAVE_ITEMS_A + i, i)
      poke(SAVE_ITEMS_B + i, 5)
    end
  end
  if opts.all_cards then
    for i = 0, 238 do poke(SAVE_CARDS + i, 1) end
  end
  if opts.fill_bag then
    -- Copy cards from starter deck into bag so Deck Edit inventory/trash lists are populated
    for i = 0, opts.fill_bag - 1 do
      local src = SAVE_DECK + (i % 16) * 30
      local dst = SAVE_BAG + i * 30
      for b = 0, 29 do poke(dst + b, peek(src + b)) end
    end
  end
  if opts.flags then
    for fl, v in pairs(opts.flags) do poke(SAVE_FLAGS + fl, v) end
  end
end

local function patch_mapscr14(opbytes)
  -- ch14 layout: byte 0 = 0x00 (0 nodes), then 10 0e 11 3d 15 0e <opbytes...> ff
  local buf = { 0x00, 0x10, 0x0E, 0x11, 0x3D, 0x15, 0x0E }
  for i = 1, #opbytes do buf[#buf + 1] = opbytes[i] end
  buf[#buf + 1] = 0xFF
  write_bytes(MAPSCR_CH14, buf)
end

-- Copy EveScr[eve_id] step `step_idx` directly to step 0 (preceded by `00 00 fb 01` init),
-- and launch EveScr[eve_id] via MapScr[14].
local function patch_evescr_jump(eve_id, step_idx)
  if step_idx and step_idx > 0 then
    local e_off = peek32u(EVESCR_BASE + 16 + eve_id * 4)
    local e_addr = EVESCR_BASE + e_off
    local n_steps = peek16u(e_addr)
    local base_code = 2 + n_steps * 4
    local src_so = peek32u(e_addr + 2 + step_idx * 4)
    local nxt_so = (step_idx + 1 < n_steps) and peek32u(e_addr + 2 + (step_idx + 1) * 4) or (src_so + 64)
    local slen = nxt_so - src_so
    if slen < 4 or slen > 128 then slen = 64 end
    local dst = e_addr + base_code
    local src = e_addr + base_code + src_so
    local buf = { 0x00, 0x00, 0xFB, 0x01 }
    for i = 2, slen - 1 do
      buf[#buf + 1] = peek(src + i)
    end
    write_bytes(dst, buf)
  end
  patch_mapscr14({ 0x40, eve_id % 256, math.floor(eve_id / 256), 0xFF, 0xFF, 0x10, 0x27 })
end

local function enter_continue()
  L.press("t128,36", 8)  -- Story Mode
  L.press("-", 45)
  L.press("t128,84", 8)  -- Continue
  L.press("-", 30)
end

local function camp_open(row_y)
  L.press("-", 180)
  L.press("t224,10", 8)       -- World Map Menu button
  L.press("-", 50)
  if row_y then
    L.press("t100," .. row_y, 8) -- Select row
    L.press("-", 30)
    L.press("t224," .. row_y, 8) -- Confirm button on right
    L.press("-", 70)
  end
end

-- PROJECT 1: Title screen safe check (sky BG scrolling and fade-in finished)
local function is_title_safe()
  return peek16(TITLE_SCROLL) > 0 and peek16(FADE_CNT) == 0
end

local function make_bg_scene(bg_id)
  return {
    kind = "mapscr14",
    ops = { 0x40, 15, 0, 0xFF, 0xFF, 0x10, 0x27 },
    pre = function()
      local e_off = peek32u(EVESCR_BASE + 16 + 15 * 4)
      local e_addr = EVESCR_BASE + e_off
      local n_steps = peek16u(e_addr)
      local base_code = 2 + n_steps * 4
      write_bytes(e_addr + base_code, {
        0x00, 0x00, 0xFB, 0x01,
        0x10, bg_id % 256, math.floor(bg_id / 256), 0x00, 0x0F, 0x00, 0x00,
        0x31, 0x00, 0x32, 0x00, 0x00, 0xFF,
        0xFF, 0x7F, 0x31, 0x00, 0x32, 0x00, 0x00, 0xFF,
      })
    end,
  }
end

local function make_bg_seq(bg_ids)
  return {
    kind = "mapscr14",
    ops = { 0x40, 15, 0, 0xFF, 0xFF, 0x10, 0x27 },
    pre = function()
      local e_off = peek32u(EVESCR_BASE + 16 + 15 * 4)
      local e_addr = EVESCR_BASE + e_off
      local n_steps = peek16u(e_addr)
      local base_code = 2 + n_steps * 4
      local buf = { 0x00, 0x00, 0xFB, 0x01 }
      for idx, bg_id in ipairs(bg_ids) do
        local delay = (idx == 1) and 0x0000 or 0x0046 -- 70 frames between BGs
        if idx > 1 then
          buf[#buf + 1] = delay % 256
          buf[#buf + 1] = math.floor(delay / 256)
        end
        buf[#buf + 1] = 0x10
        buf[#buf + 1] = bg_id % 256
        buf[#buf + 1] = math.floor(bg_id / 256)
        buf[#buf + 1] = 0x00
        buf[#buf + 1] = 0x0F
        buf[#buf + 1] = 0x00
        buf[#buf + 1] = 0x00
        buf[#buf + 1] = 0x31; buf[#buf + 1] = 0x00
        buf[#buf + 1] = 0x32; buf[#buf + 1] = 0x00; buf[#buf + 1] = 0x00
        buf[#buf + 1] = 0xFF
      end
      buf[#buf + 1] = 0xFF; buf[#buf + 1] = 0x7F
      buf[#buf + 1] = 0x31; buf[#buf + 1] = 0x00
      buf[#buf + 1] = 0x32; buf[#buf + 1] = 0x00; buf[#buf + 1] = 0x00
      buf[#buf + 1] = 0xFF
      write_bytes(e_addr + base_code, buf)
    end,
  }
end

local RICH = { gold = 5000, level = 10, hp = 150, all_items = true, all_cards = true, fill_bag = 16, flags = { [0] = 1 } }

-- PROJECT 2: SCENES table
local SCENES = {
  -- === Boot & Title ===
  boot_lucky = {
    kind = "boot",
    run = function()
      L.log(string.format("TEXT %08X", peek32(0x02017490)))
    end,
  },
  title = { kind = "title", run = function() poke(SAVE_VALID, 0xFF) end },
  title_story_menu = {
    kind = "title",
    run = function()
      poke(SAVE_VALID, 0xFF)
      L.press("t128,36", 8) -- Story Mode -> New Game / Continue / Back
      L.press("-", 60)
    end,
  },
  title_newgame_warn = {
    kind = "title",
    run = function()
      poke(SAVE_VALID, 0xFF)
      L.press("t128,36", 8) -- Story Mode
      L.press("-", 50)
      L.press("t128,44", 8) -- New Game -> Overwrite Warning!
      L.press("-", 60)
    end,
  },

  -- === All Worlds & Chapters (MapScr 0..18) ===
  ch0_clow = { kind = "chapter", ch = 0, opts = RICH },
  ch1_nihon = { kind = "chapter", ch = 1, opts = { gold = 1000, level = 2, hp = 50 } },
  ch2_ceres = { kind = "chapter", ch = 2, opts = { gold = 1000, level = 3, hp = 60 } },
  ch3_yuuko = { kind = "chapter", ch = 3, opts = { gold = 1000, level = 4, hp = 70 } },
  ch5_hanshin = {
    kind = "chapter", ch = 5,
    opts = { gold = 5000, level = 10, hp = 150, all_items = true, flags = { [17] = 1, [18] = 1 } },
  },
  ch6_hanshin_castle = {
    kind = "chapter", ch = 6,
    opts = { gold = 5000, level = 12, hp = 180, flags = { [38] = 1 } },
  },
  ch7_hanshin_boss = {
    kind = "chapter", ch = 7,
    opts = { gold = 5000, level = 14, hp = 200, flags = { [27] = 1, [28] = 1 } },
  },
  ch8_nayutaya = {
    kind = "chapter", ch = 8,
    opts = { gold = 5000, level = 16, hp = 220, all_items = true, flags = { [48] = 1, [49] = 1 } },
  },
  ch9_nayutaya_inner = {
    kind = "chapter", ch = 9,
    opts = { gold = 5000, level = 18, hp = 240, flags = { [68] = 1 } },
  },
  ch13_nayutaya_boss = {
    kind = "chapter", ch = 13,
    opts = { gold = 5000, level = 20, hp = 260, flags = { [69] = 1, [70] = 1 } },
  },
  ch15_jade = {
    kind = "chapter", ch = 15,
    opts = { gold = 5000, level = 22, hp = 280, all_items = true, flags = { [72] = 1, [73] = 1 } },
  },
  ch16_jade_forest = {
    kind = "chapter", ch = 16,
    opts = { gold = 5000, level = 24, hp = 300, flags = { [89] = 1, [75] = 1 } },
  },
  ch17_jade_castle = {
    kind = "chapter", ch = 17,
    opts = { gold = 5000, level = 26, hp = 320, flags = { [73] = 1, [80] = 1 } },
  },
  ch18_final = {
    kind = "chapter", ch = 18,
    opts = { gold = 5000, level = 30, hp = 360, flags = { [78] = 1, [97] = 1 } },
  },

  -- === Camp Menus, Opened List Entries, Deck Edit & Popups, Save, Config ===
  camp_menu = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function() camp_open(nil) end,
  },
  camp_items = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      camp_open(40)           -- Row 1: Items
      L.press("t100,40", 8)   -- Open first item entry description
      L.press("-", 30)
    end,
  },
  camp_gallery_char = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      camp_open(59)           -- Row 2: Gallery
      L.press("t100,40", 8)   -- Character Gallery
      L.press("-", 25)
      L.press("t224,40", 8)   -- Confirm
      L.press("-", 50)
      L.press("t100,40", 8)   -- Open first character bio entry
      L.press("-", 30)
    end,
  },
  camp_gallery_bgm = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      camp_open(59)           -- Row 2: Gallery
      L.press("t100,59", 8)   -- BGM Sound Test
      L.press("-", 25)
      L.press("t224,59", 8)   -- Confirm
      L.press("-", 50)
    end,
  },
  camp_deck = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      camp_open(78)           -- Row 3: Card / Deck Edit
      L.press("-", 30)
      L.press("t200,52", 8)   -- Select first deck card so detail view is shown on top screen
      L.press("-", 30)
    end,
  },
  camp_deck_detail = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      if FORCE_ABILITY then
        for i = 0, 15 do poke16(SAVE_DECK + i * 30 + 0x10, tonumber(FORCE_ABILITY)) end
      end
      camp_open(78)
      L.press("-", 30)
      L.press("t200,78", 8)   -- Open Syaoran card detail on top screen
      L.press("-", 30)
    end,
  },
  camp_deck_detail_2line = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      for i = 0, 15 do poke16(SAVE_DECK + i * 30 + 0x10, 0x1101) end
      camp_open(78)
      L.press("-", 30)
      L.press("t200,78", 8)   -- Open card detail with 2-line {nl} ability (f1_16459C)
      L.press("-", 30)
    end,
  },
  camp_deck_warn_16 = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      camp_open(78)
      L.press("-", 30)
      L.press("t200,78", 8)   -- Select deck card row 2
      L.press("-", 20)
      L.press("t128,84", 8)   -- Move out of deck (15 cards left!)
      L.press("-", 25)
      L.press("t128,176", 8)  -- Finish Editing -> mes_deck.bgd warning!
      L.press("-", 40)
    end,
  },
  camp_deck_warn_trash = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      camp_open(78)
      L.press("-", 30)
      -- Switch left tab 持ち物 -> ごみ箱 (t32,12), move 1 deck card to trash, switch left tab back to 持ち物 (t32,12),
      -- move 1 bag card back into deck so deck == 16 and trash == 1 -> Finish Editing shows mes_gomi.bgd!
      L.press("t32,12", 8)    -- 持ち物 -> ごみ箱
      L.press("-", 25)
      L.press("t200,78", 8)   -- Select deck card row 2
      L.press("-", 20)
      L.press("t128,84", 8)   -- Move to trash (deck=15, trash=1)
      L.press("-", 25)
      L.press("t32,12", 8)    -- ごみ箱 -> 持ち物
      L.press("-", 25)
      L.press("t60,52", 8)    -- Select bag card row 1
      L.press("-", 20)
      L.press("t128,52", 8)   -- Move bag card into deck (deck=16, trash=1!)
      L.press("-", 25)
      L.press("t128,176", 8)  -- Finish Editing -> mes_gomi.bgd warning!
      L.press("-", 40)
    end,
  },
  camp_save = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function()
      camp_open(97)           -- Row 4: Save
      L.press("t128,96", 8)   -- Confirm Save -> "Save complete" screen
      L.press("-", 80)
    end,
  },
  camp_config = {
    kind = "chapter", ch = 0, opts = RICH,
    post = function() camp_open(116) end, -- Row 5: Config (Settings)
  },

  -- === Shops ===
  shop_card = {
    kind = "mapscr14",
    opts = { gold = 9999, level = 10, hp = 150, all_items = true },
    ops = { 0x65, 0x00 },
    post = function()
      L.press("-", 180)
      L.press("t128,98", 8)   -- Tap Buy -> Gallery Shop category list
      L.press("-", 50)
      L.press("t100,40", 8)   -- Select Characters
      L.press("-", 25)
      L.press("t224,40", 8)   -- Confirm -> Characters buy list
      L.press("-", 50)
      L.press("t100,40", 8)   -- Open first entry preview/detail
      L.press("-", 30)
    end,
  },
  shop_item = {
    kind = "mapscr14",
    opts = { gold = 9999, level = 10, hp = 150, all_items = true },
    ops = { 0x63, 0x00 },
    post = function()
      L.press("-", 180)
      L.press("t128,128", 8)  -- Tap Buy -> Item Shop buy list
      L.press("-", 50)
      L.press("t100,40", 8)   -- Open first item description on top screen
      L.press("-", 30)
    end,
  },

  -- === Dialogue, Choices, Tutorials, Eyecatch ===
  dialogue_story = {
    kind = "evescr", eve = 11, step = 5,
    opts = { gold = 5000, level = 10, hp = 150 },
  },
  dialogue_choice = {
    kind = "evescr", eve = 0, step = 11,
    opts = { gold = 5000, level = 10, hp = 150 },
    on_frame = function(n, st)
      local ds = peek16(DLG_STATE)
      if (ds == 2 or ds == 3) and (n - (st.tap or 0)) >= 25 and L.route_done() then
        L.press("t128,96", 8)
        st.tap = n
      end
    end,
  },
  tut_bottom = { kind = "evescr", eve = 4, step = 83 },
  tut_deck = { kind = "evescr", eve = 11, step = 48 },
  tut_ability = { kind = "evescr", eve = 11, step = 80 },
  tut_double = { kind = "evescr", eve = 26, step = 30 },
  tut_hensyu_all = make_bg_seq({ 0x24, 0x25, 0x26, 0x27, 0x28, 0x29 }),
  tut_tokusyu_all = make_bg_seq({ 0x2A, 0x2B, 0x2C }),
  tut_double_all = make_bg_seq({ 0x47, 0x48, 0x49, 0x4A }),
  tut_sitagamen05 = make_bg_scene(0x16),
  eyecatch_syaoran = make_bg_scene(0x35),
  eyecatch_all = make_bg_seq({ 0x35, 0x46, 0x23, 0x4F, 0x65 }),

  -- === Battle & Flow Events ===
  battle_pre = {
    kind = "evescr", eve = 11, step = 100,
    opts = { gold = 5000, level = 10, hp = 150 },
  },
  battle_active = {
    kind = "evescr", eve = 4, step = 124,
    opts = { gold = 5000, level = 10, hp = 150 },
    on_frame = function(n, st)
      local sub = peek16(BTL_SUBSTATE)
      if peek16(BTL_MODE) == 0 and sub == 3 then st.saw_fade = true end
      if st.saw_fade and not st.started and peek16(BTL_MODE) == 0 and sub == 0 then
        poke16(BTL_SUBSTATE, 4)
        st.started = true
      end
    end,
  },
  battle_win = {
    kind = "evescr", eve = 4, step = 124,
    opts = { gold = 5000, level = 1, hp = 30 },
    on_frame = function(n, st)
      local sub = peek16(BTL_SUBSTATE)
      if peek16(BTL_MODE) == 0 and sub == 3 then st.saw_fade = true end
      if st.saw_fade and not st.started and peek16(BTL_MODE) == 0 and sub == 0 then
        poke16(BTL_SUBSTATE, 4)
        st.started = true
      elseif st.started and not st.won and peek16(BTL_MODE) == 2 and sub == 21 then
        poke16(BTL_HP_ENEMY, 0)
        poke16(BTL_RES_SUB, 0)
        poke16(BTL_SUBSTATE, 0x0B)
        st.won = true
      end
    end,
  },
  battle_levelup = {
    kind = "evescr", eve = 11, step = 100,
    opts = { gold = 5000, level = 1, hp = 30 },
    on_frame = function(n, st)
      local sub = peek16(BTL_SUBSTATE)
      if peek16(BTL_MODE) == 0 and sub == 3 then st.saw_fade = true end
      if st.saw_fade and not st.started and peek16(BTL_MODE) == 0 and sub == 0 then
        poke16(0x021BE04E, 15)              -- 1 player level-up (Level 1 -> 2)
        poke16(BTL_SUBSTATE, 4)
        st.started = true
      elseif st.started and not st.won and peek16(BTL_MODE) == 2 and sub == 21 then
        poke16(0x021B7510, 100)             -- card 0 battle EXP gain -> card level-up (btl_point_bg0.bgd)
        poke16(BTL_HP_ENEMY, 0)
        poke16(BTL_RES_SUB, 0)
        poke16(BTL_SUBSTATE, 0x0B)
        st.won = true
      elseif st.won and peek16(BTL_MODE) == 2 and sub == 0x0B then
        local r = peek16(BTL_RES_SUB)
        if r < 0x17 then
          local dp = peek32(0x021B7054)
          if dp >= 0x02000000 then poke(dp + 30, 1) end
          poke16(0x021B7510 + 2, 500)       -- card 1 battle EXP gain -> card level-up (btl_point_bg0.bgd)
        end
        if (r == 0x0B or r == 0x0C) and not st.shot_plvl then
          st.plvl_wait = (st.plvl_wait or 0) + 1
          if st.plvl_wait == 25 then
            L.shot("player_lvlup.png")
            st.shot_plvl = true
          end
        end
        if r == 0x18 and not st.shot_clvl then
          st.clvl_wait = (st.clvl_wait or 0) + 1
          if st.clvl_wait == 25 then
            L.shot("card_lvlup.png")
            st.shot_clvl = true
          end
        end
        if r < 0x17 and (n - (st.tap or 0)) >= 45 and L.route_done() then
          L.press("t128,96", 8)
          st.tap = n
        end
      end
    end,
  },
  battle_lose = {
    kind = "evescr", eve = 4, step = 124,
    opts = { gold = 5000, level = 1, hp = 30 },
    on_frame = function(n, st)
      local sub = peek16(BTL_SUBSTATE)
      if peek16(BTL_MODE) == 0 and sub == 3 then st.saw_fade = true end
      if st.saw_fade and not st.started and peek16(BTL_MODE) == 0 and sub == 0 then
        poke16(BTL_SUBSTATE, 4)
        st.started = true
      elseif st.started and not st.lost and peek16(BTL_MODE) == 2 and sub == 21 then
        poke16(BTL_HP_PLYR, 0)
        poke16(BTL_RES_SUB, 0)
        poke16(BTL_SUBSTATE, 0x0C)
        st.lost = true
      end
    end,
  },

  -- === Wireless Mode (Font 2 + ARM9 4bpp buttons) ===
  wireless_menu = {
    kind = "title",
    run = function()
      poke(SAVE_VALID, 0xFF)
      L.press("t128,84", 8) -- Wireless Mode
      L.press("-", 70)
    end,
  },
  wireless_host = {
    kind = "title",
    run = function()
      poke(SAVE_VALID, 0xFF)
      L.press("t128,84", 8) -- Wireless Mode
      L.press("-", 70)
      L.press("t128,74", 8) -- Create Room -> Font 2 live status!
      L.press("-", 80)
    end,
  },
  wireless_find = {
    kind = "title",
    run = function()
      poke(SAVE_VALID, 0xFF)
      L.press("t128,84", 8) -- Wireless Mode
      L.press("-", 70)
      L.press("t128,106", 8) -- Find Room -> Font 2 searching status!
      L.press("-", 80)
    end,
  },

  -- === Ending & Credits ===
  ending_event = {
    kind = "evescr", eve = 0xEF, step = 0,
    opts = { gold = 5000, level = 30, hp = 360 },
  },
  credits = {
    kind = "mapscr14",
    opts = { gold = 5000, level = 30, hp = 360 },
    ops = { 0xF0 }, -- Game Clear -> 0x02062448 Staff Roll!
    post = function()
      L.log(string.format("TEXT %08X", peek32(0x020630B8)))
    end,
  },
}

-- PROJECT 4: opt-in cheats, applied every frame
local function cheats()
  if GOD then
    if peek16(BTL_MODE) == 2 and peek16(BTL_HP_PLYR) > 0 and peek16(BTL_HP_PLYR) < 900 then
      poke16(BTL_HP_PLYR, 999)
    end
  end
  if FAST then
    poke16(DLG_SPEED, 0)
    poke16(DLG_DELAY, 0)
  end
  if NOENC then
    -- Suppress optional random map RNG checks when desired
    poke16(0x021B6D74, 0)
  end
end

local warped = SCENE == nil or SCENE == "" -- no SCENE: only cheats and SCENE_FLAG check (--sav-cases)
local sc = not warped and SCENES[SCENE] or nil
if not warped and not sc then error("warp.lua: no scene " .. tostring(SCENE)) end

local last_boot_tap = 0
local last = nil
local state = { wframe = 0 }

L.on_frame(function(n)
  cheats()
  if not warped then
    if sc.kind == "boot" then
      sc.run()
      warped = true
      state.wframe = n
      L.log("WARP " .. SCENE .. " frame " .. n)
    else
      if peek16(TITLE_SCROLL) == 0 and n >= 300 and (n - last_boot_tap) >= 120 and L.route_done() then
        L.press("t128,96", 8)
        last_boot_tap = n
      end
      if is_title_safe() and L.route_done() then
        if sc.kind == "title" then
          sc.run()
        elseif sc.kind == "chapter" then
          prep_save(sc.ch, sc.opts)
          enter_continue()
          if sc.post then sc.post() end
        elseif sc.kind == "mapscr14" then
          prep_save(14, sc.opts)
          if sc.pre then sc.pre() end
          patch_mapscr14(sc.ops)
          enter_continue()
          if sc.post then sc.post() end
        elseif sc.kind == "evescr" then
          prep_save(14, sc.opts)
          patch_evescr_jump(sc.eve, sc.step)
          enter_continue()
          if sc.post then sc.post() end
        end
        warped = true
        state.wframe = n
        L.log("WARP " .. SCENE .. " frame " .. n)
      end
    end
  elseif sc and sc.on_frame then
    sc.on_frame(n, state)
  end

  if SCENE_FLAG then
    local ok = warped and peek(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
end)
