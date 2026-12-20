-- String viewer (tools/debug/strview.lua): cold-boots into the game's real dialogue box and cycles
-- through any range of Font 1 string IDs (tbl_6273[START_ID..END_ID]) or explicit RAM pointers (ADDRS),
-- paging through every page, taking one shot per page (s<id>_p<page>.png), and logging `TEXT <hex>` for textcover.py.
--
-- Usage:
--   emu.py ROM --out work/qa/strview --script tools/debug/strview.lua --var "START_ID=239" --var "END_ID=250" --frames 4000
--   emu.py ROM --out work/qa/strview --script tools/debug/strview.lua --var "ADDRS='0x021575EC,0x02154298'" --frames 3000
-- Lua 5.1 safe (DeSmuME).

local function peek(a) return memory.readbyte(a) end
local function peek16(a) return memory.readword(a) end
local function peek32(a) return memory.readdword(a) end
local function peek32u(a)
  return peek(a) + peek(a + 1) * 256 + peek(a + 2) * 65536 + peek(a + 3) * 16777216
end
local function poke(a, v) memory.writebyte(a, v) end
local function poke16(a, v) memory.writeword(a, v) end
local function poke32(a, v) memory.writedword(a, v) end

local SAVE_BASE    = 0x021BC6E0
local SAVE_CH      = 0x021BC6EB
local SAVE_WORLD   = 0x021BC6F0
local SAVE_VALID   = 0x021B6AD0
local TITLE_SCROLL = 0x021B6F14
local FADE_CNT     = 0x021B6D3C
local EVESCR_BASE  = 0x020ECA7C
local MAPSCR_CH14  = 0x0214A124 + 0x2208
local TBL_6273     = 0x0218BA68

-- Dialogue engine RAM state (verified from 0x0200B094 & 0x0200CF40..0x0200E958)
local DLG_STATE    = 0x021B6E1C -- u16: 0=idle, 1=typing, 2=wait/end, 3=page wait, 4=choice wait, 5=opening
local DLG_COL      = 0x021B6C48 -- u16: column
local DLG_ROW      = 0x021B6E34 -- u16: row (0..3)
local DLG_IDX      = 0x021B6E2C -- u16: halfword cursor into string
local DLG_PTR      = 0x021B6F78 -- u32: active Font 1 string pointer
local DLG_SPEED    = 0x021B6E60 -- u16: char wait
local DLG_DELAY    = 0x021B6E64 -- u16: char delay
local DLG_WAIT     = 0x021B6DF4 -- u16: auto-wait timer (0x80C1)
local DLG_CHOICE   = 0x021B6DD8 -- u16: choice active flag (0x8080)
local DLG_EFF1     = 0x021B6B20 -- u8: 0x8090
local DLG_EFF2     = 0x021B6B38 -- u8: 0x80B0
local DLG_EFF3     = 0x021B6B40 -- u8: 0x8030
local DLG_EFF4     = 0x021B6B70 -- u8: 0x80A0
local DLG_COLOR    = 0x021B6AA8 -- u8: palette index (0x8000)
local DLG_BUF      = 0x021B9110 -- 64 * 18-byte active character OAM buffer

local function write_bytes(addr, bytes)
  for i = 1, #bytes do poke(addr + i - 1, bytes[i]) end
end

-- Build queue of { id = label_num, ptr = u32_addr } once Title is loaded (so tbl_6273 is in RAM)
local items = nil
local function build_items()
  local out = {}
  if ADDR_FILE and ADDR_FILE ~= "" then
    local f = io.open(ADDR_FILE, "r")
    if not f then error("strview.lua: cannot open ADDR_FILE " .. tostring(ADDR_FILE)) end
    local idx = 0
    for line in f:lines() do
      local tok = string.match(line, "^%s*0?[xX]?([0-9A-Fa-f]+)")
      if tok then
        local a = tonumber(tok, 16)
        if a and a >= 0x02000000 then
          out[#out + 1] = { id = idx, ptr = a }
          idx = idx + 1
        end
      end
    end
    f:close()
  elseif ADDRS and ADDRS ~= "" then
    local idx = 0
    for tok in string.gmatch(ADDRS, "[^,%s]+") do
      local a = tonumber(tok)
      if a and a >= 0x02000000 then
        out[#out + 1] = { id = idx, ptr = a }
        idx = idx + 1
      end
    end
  else
    local s = tonumber(START_ID) or 239
    local e = tonumber(END_ID) or (s + 9)
    for id = s, e do
      if id >= 0 and id < 6273 then
        local ptr = peek32(TBL_6273 + id * 4)
        out[#out + 1] = { id = id, ptr = ptr }
      end
    end
  end
  return out
end

local function load_string(ptr)
  -- Clear 64-entry character buffer
  for i = 0, 63 do
    poke(DLG_BUF + i * 18, 0)
  end
  poke32(DLG_PTR, ptr)
  poke16(DLG_COL, 0)
  poke16(DLG_ROW, 0)
  poke16(DLG_IDX, 0)
  poke16(DLG_CHOICE, 0)
  poke16(DLG_WAIT, 0)
  poke16(DLG_SPEED, 0)
  poke16(DLG_DELAY, 0)
  poke(DLG_EFF1, 0)
  poke(DLG_EFF2, 0)
  poke(DLG_EFF3, 0)
  poke(DLG_EFF4, 0)
  poke(DLG_COLOR, 6) -- default white text palette
  poke16(DLG_STATE, 1) -- begin typing!
end

-- Boot into EveScr[11] step 1 (clean dialogue box open on screen)
local phase = "boot"
local last_boot_tap = 0
local cur_idx = 0
local cur_page = 0
local load_frame = 0
local settle_frames = 0
local page_advancing = false

L.on_frame(function(n)
  -- Always keep text speed instant & auto-wait timer minimal during viewing
  if phase == "view" then
    poke16(DLG_SPEED, 0)
    poke16(DLG_DELAY, 0)
    if peek16(DLG_WAIT) > 1 then poke16(DLG_WAIT, 1) end
  end

  if phase == "boot" then
    if peek16(TITLE_SCROLL) == 0 and n >= 300 and (n - last_boot_tap) >= 120 and L.route_done() then
      L.press("t128,96", 8)
      last_boot_tap = n
    end
    if peek16(TITLE_SCROLL) > 0 and peek16(FADE_CNT) == 0 and L.route_done() then
      items = build_items()
      if #items == 0 then
        L.log("STRVIEW empty item list")
        L.stop()
        return
      end
      -- Prepare save + redirect MapScr[14] -> EveScr[0] step 11 (verified dialogue box open!)
      poke(SAVE_BASE + 0, 0x54); poke(SAVE_BASE + 1, 0x42)
      poke(SAVE_BASE + 2, 0x53); poke(SAVE_BASE + 3, 0x00)
      poke(SAVE_BASE + 5, 0x00); poke(SAVE_VALID, 0xFF)
      poke(SAVE_CH, 14); poke16(SAVE_WORLD, 14)

      local e_off = peek32u(EVESCR_BASE + 16 + 0 * 4)
      local e_addr = EVESCR_BASE + e_off
      local n_steps = peek16(e_addr)
      local base_code = 2 + n_steps * 4
      local src_so = peek32u(e_addr + 2 + 11 * 4)
      local nxt_so = peek32u(e_addr + 2 + 12 * 4)
      local slen = nxt_so - src_so
      if slen < 4 or slen > 128 then slen = 64 end
      local buf = { 0x00, 0x00, 0xFB, 0x01 }
      for i = 2, slen - 1 do
        buf[#buf + 1] = peek(e_addr + base_code + src_so + i)
      end
      write_bytes(e_addr + base_code, buf)
      write_bytes(MAPSCR_CH14, { 0x00, 0x10, 0x0E, 0x11, 0x3D, 0x15, 0x0E, 0x40, 0, 0, 0xFF, 0xFF, 0x10, 0x27, 0xFF })

      L.press("t128,36", 8)
      L.press("-", 45)
      L.press("t128,84", 8)
      L.press("-", 30)
      phase = "wait_box"
      L.log("STRVIEW boot -> dialogue box, items=" .. #items)
    end
  elseif phase == "wait_box" then
    local ds = peek16(DLG_STATE)
    if peek32(DLG_PTR) ~= 0 and (ds == 2 or ds == 3 or ds == 4) then
      phase = "view"
      cur_idx = 1
      cur_page = 1
      load_frame = n
      settle_frames = 0
      page_advancing = false
      local it = items[cur_idx]
      load_string(it.ptr)
      L.log(string.format("TEXT %08X", it.ptr))
      L.log(string.format("STRVIEW start id=%d ptr=0x%08X frame=%d", it.id, it.ptr, n))
    end
  elseif phase == "view" then
    local ds = peek16(DLG_STATE)
    local elapsed = n - load_frame
    if page_advancing then
      -- Wait until dialogue resumes typing or reaches next page/end
      if ds == 1 or elapsed >= 25 then
        page_advancing = false
        settle_frames = 0
        load_frame = n
      end
      return
    end

    -- Done with current page when ds is 2 (end), 3 (page break), 4 (choice), or 0 (empty), or timeout
    if (elapsed >= 6 and (ds == 0 or ds == 2 or ds == 3 or ds == 4)) or elapsed >= 180 then
      settle_frames = settle_frames + 1
      if settle_frames < (NO_SHOTS and 2 or 4) then return end
      local it = items[cur_idx]
      -- Runtime glyph & row audit on the game's live 64-entry dialogue OAM buffer
      local max_g = tonumber(MAX_GLYPH) or 0x14E1
      local row = peek16(DLG_ROW)
      if CHECK_ROWS and row > 1 and ds ~= 4 then
        L.log(string.format("ROW_OVERFLOW id=%d ptr=0x%08X page=%d row=%d", it.id, it.ptr, cur_page, row))
      end
      for i = 0, 63 do
        if peek(DLG_BUF + i * 18) ~= 0 then
          local g = peek16(DLG_BUF + i * 18 + 0x0A)
          if g > max_g then
            L.log(string.format("GLYPH_BAD id=%d ptr=0x%08X page=%d glyph=0x%04X", it.id, it.ptr, cur_page, g))
          end
        end
      end
      if not NO_SHOTS then
        local shot_name = string.format("s%04d_p%d.png", it.id, cur_page)
        L.shot(shot_name)
        L.log(string.format("SHOT %s id=%d ptr=0x%08X ds=%d frame=%d", shot_name, it.id, it.ptr, ds, n))
      end

      if ds == 3 and cur_page < 12 then
        -- More pages in this string: advance page cleanly
        cur_page = cur_page + 1
        page_advancing = true
        load_frame = n
        L.press("t128,96", 6)
      else
        -- Next string in list!
        cur_idx = cur_idx + 1
        if cur_idx > #items then
          L.log("STRVIEW done " .. #items .. " strings at frame " .. n)
          L.stop()
          return
        end
        cur_page = 1
        settle_frames = 0
        load_frame = n
        local nxt = items[cur_idx]
        load_string(nxt.ptr)
        L.log(string.format("TEXT %08X", nxt.ptr))
      end
    end
  end
end)
