-- Name entry driver (after warp.lua, scene name_entry): types TYPE keys from NAMESTART and logs the name buffer.
--   --var "SCENE='name_entry'" --var "TYPE='circle right circle cross'" --var NAMESTART=2200
-- Logs "NAME <10 bytes as hex> pos <n>" 20 frames after each key.
local ffi = require("ffi")
local function byte(a) return PCSX.getMemPtr()[a % 0x200000] end
local keys = {}
for k in (TYPE or ""):gmatch("%S+") do keys[#keys + 1] = k end
local start, step = NAMESTART or 2200, NAMESTEP or 40

L.on_frame(function(n)
  local i = (n - start) / step
  if i >= 0 and i % 1 == 0 and keys[i + 1] then L.press(keys[i + 1], 6) end
  local j = (n - start - 20) / step
  if j >= 0 and j % 1 == 0 and keys[j + 1] then
    local hex = {}
    for k = 0, 9 do hex[#hex + 1] = string.format("%02x", byte(0x800f5c2a + k)) end
    L.log("NAME " .. table.concat(hex) .. " pos " .. byte(0x80149e88) .. " after " .. keys[j + 1] .. " frame " .. n)
  end
end)
