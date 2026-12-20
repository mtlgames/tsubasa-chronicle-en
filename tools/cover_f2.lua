-- cover_f2.lua: Hook Font 2 drawer 0x02066B00 under --debugger during wireless_host, cycling r1 through
-- every Font 2 / tagged-SJIS wireless string address listed in F2_ADDR_FILE so the game's real Font 2
-- 12x12 digraph renderer decodes and renders every string, logging `TEXT <hex>` for textcover.py.
-- Each line in F2_ADDR_FILE is `<log_hex> <draw_hex>` (for f2_wireless they match; for 0x7F-tagged sjis
-- draw_hex = log_hex + 2, matching engine_hooks.py's f2_sjis dispatcher).

local F2_DRAW_FN = 0x02066B00
local items = {}
local idx = 1
local total_calls = 0

do
  local f = io.open(F2_ADDR_FILE, "r")
  if not f then error("cover_f2.lua: cannot open " .. tostring(F2_ADDR_FILE)) end
  for line in f:lines() do
    local a, b = string.match(line, "^%s*([0-9A-Fa-f]+)%s+([0-9A-Fa-f]+)")
    if a and b then
      items[#items + 1] = { log = tonumber(a, 16), draw = tonumber(b, 16) }
    end
  end
  f:close()
end

L.on_exec(F2_DRAW_FN, function()
  total_calls = total_calls + 1
  if idx <= #items then
    local it = items[idx]
    memory.setregister("arm9.r1", it.draw)
    L.log(string.format("TEXT %08X", it.log))
    idx = idx + 1
    if idx > #items then
      L.log(string.format("F2_COVER_DONE %d strings (calls=%d)", #items, total_calls))
    end
  end
end)
