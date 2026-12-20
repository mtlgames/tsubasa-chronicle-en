-- stress_tour.lua: Cold-boot from an edited --sav (no RAM save pokes!), load via Title -> Continue,
-- and walk through Camp Menu, Items (opened entry), Gallery Char (opened entry), Deck Edit (card detail),
-- and Config, shooting each screen for Phase 8 stress-save visual QA.
-- Usage:
--   emu.py ROM --sav work/saves/stress_max.dsv --out DIR --script tools/stress_tour.lua --frames 2400

local TITLE_SCROLL = 0x021B6F14
local FADE_CNT     = 0x021B6D3C
local SAVE_VALID   = 0x021B6AD0
local STORY_ACTIVE = 0x021B6E08

local function peek(a) return memory.readbyte(a) end
local function peek16(a) return memory.readword(a) end

local phase = "boot"
local last_tap = 0
local step = 0
local wait_until = 0

local function q(cmd, frames)
  L.press(cmd, frames)
end

local STEPS = {
  { shot = "s1_map.png", actions = function()
      q("t224,10", 8); q("-", 60) -- Camp Menu
    end },
  { shot = "s2_camp.png", actions = function()
      q("t100,40", 8); q("-", 30); q("t224,40", 8); q("-", 65) -- Items
      q("t100,40", 8); q("-", 35) -- Open Item 1 detail
    end },
  { shot = "s3_items.png", actions = function()
      q("t128,176", 8); q("-", 60) -- Back to Camp Menu (Back button bottom-center)
      q("t100,59", 8); q("-", 30); q("t224,59", 8); q("-", 55) -- Gallery
      q("t100,40", 8); q("-", 25); q("t224,40", 8); q("-", 55) -- Char Gallery
      q("t100,40", 8); q("-", 35) -- Open Char 1 detail
    end },
  { shot = "s4_gallery.png", actions = function()
      q("t128,176", 8); q("-", 55) -- Back to Gallery
      q("t128,176", 8); q("-", 55) -- Back to Camp Menu
      q("t100,78", 8); q("-", 30); q("t224,78", 8); q("-", 80) -- Deck Edit
      q("t200,78", 8); q("-", 35) -- Open Card Detail
    end },
  { shot = "s5_deck.png", actions = function()
      q("t128,176", 8); q("-", 70) -- Finish Editing -> Camp Menu
      q("t100,116", 8); q("-", 30); q("t224,116", 8); q("-", 65) -- Config
    end },
  { shot = "s6_config.png", actions = nil },
}

L.on_frame(function(n)
  if phase == "boot" then
    if peek16(TITLE_SCROLL) == 0 and n >= 300 and (n - last_tap) >= 120 and L.route_done() then
      q("t128,96", 8)
      last_tap = n
    end
    if peek16(TITLE_SCROLL) > 0 and peek16(FADE_CNT) == 0 and L.route_done() then
      if peek(SAVE_VALID) ~= 0xFF then
        L.log("STRESS_FAIL save not valid on title (SAVE_VALID=" .. peek(SAVE_VALID) .. ")")
        L.stop()
        return
      end
      q("t128,36", 8); q("-", 50) -- Story Mode
      q("t128,84", 8); q("-", 200) -- Continue -> World Map
      phase = "wait_map"
      L.log("STRESS continue frame " .. n)
    end
  elseif phase == "wait_map" then
    if L.route_done() then
      if peek(STORY_ACTIVE) ~= 0x50 then
        L.log("STRESS_FAIL map not loaded (STORY_ACTIVE=" .. peek(STORY_ACTIVE) .. ")")
        L.stop()
        return
      end
      phase = "walk"
      step = 1
      wait_until = n + 10
      L.log("STRESS_OK loaded save at frame " .. n)
    end
  elseif phase == "walk" then
    if n >= wait_until and L.route_done() then
      local s = STEPS[step]
      L.shot(s.shot)
      L.log("SHOT " .. s.shot .. " frame " .. n)
      if s.actions then
        s.actions()
        step = step + 1
        wait_until = n + 10
      else
        L.log("STRESS_DONE frame " .. n)
        L.stop()
      end
    end
  end
end)
