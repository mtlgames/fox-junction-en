-- Log the movie player's hook state (tools/asm/movie.asm: movie, frame, stream, header frame, height) on change,
-- and the first word of the captured wall. --var STATE=0x80154xxx (armips -sym: "state")
local ffi = require("ffi")
local function word(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + a % 0x200000)[0] end
local last
L.on_frame(function(n)
  if word(0x80141418) ~= 0x4d49545c then return end -- "\TIM": the player is loaded
  local frame, stream = word(STATE + 4), word(STATE + 8)
  local key = stream * 100000 + frame
  if key ~= last and (stream == 3 and frame < 40 or frame % 500 == 0 or frame < 3) then
    L.log(string.format("n %d movie %d frame %d stream %d next %d height %d wall %08x", n, word(STATE), frame,
                        stream, word(STATE + 12), word(STATE + 16), word(0x801c8000 + 100000)))
  end
  last = key
end)
