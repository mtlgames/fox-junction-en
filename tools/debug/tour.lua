-- QA tour (after warp.lua, in the same run): shows text through the game's own screens and shoots it.
--   --script tools/debug/warp.lua --script tools/debug/tour.lua --var "SCENE='main_menu'" --var "TOUR='talk'" ...
-- tools/tour.py lists the cases and starts them, on the English build and on the original disc (same addresses).
-- Each case is a coroutine: wait(n), tap(key), shot(name). It ends the run itself.
-- With --debugger every string the renderers read is logged as "TEXT <bank tag + file offset>" for textcover.py.
-- RE behind the addresses: docs/re/flow.md (§QA tour).

jit.off() -- compiled code plus breakpoint callbacks kills the coroutine ("cannot resume dead coroutine")
local mem = PCSX.getMemPtr
local function r8(a) return mem()[a % 0x200000] end
local function r16(a) local v = r8(a) + 256 * r8(a + 1); return v >= 0x8000 and v - 0x10000 or v end
local function r32(a) return r16(a) % 0x10000 + 65536 * (r16(a + 2) % 0x10000) end
local function w8(a, v) mem()[a % 0x200000] = v % 256 end
local function w16(a, v) w8(a, v); w8(a + 1, math.floor(v / 256)) end
local function w32(a, v) w16(a, v % 65536); w16(a + 2, math.floor(v / 65536)) end

local OVERLAY = 0x80141418
local EXE_BASE = 0x8000F800
local MENU, STAGE = 0x40, 0x50 -- first byte of the overlay in memory

-- text log -----------------------------------------------------------------------------------------------------
local seen = {}
local function text(a)
  a = a % 0x20000000 + 0x80000000
  local tag
  if a >= 0x8006d000 and a < 0x8006e000 then tag = 0xE0000000 + a - EXE_BASE
  elseif a >= OVERLAY and a < 0x801ba000 then
    local o = r8(OVERLAY)
    if o == MENU then tag = 0x25000000 + a - OVERLAY elseif o == STAGE then tag = 0x29000000 + a - OVERLAY end
  end
  if tag and not seen[tag] then
    seen[tag] = true
    L.log(string.format("TEXT %08X", tag))
  end
end
local MESSAGE = 0x8012b288 -- the message printers' read pointer, already past the letter being drawn
if DEBUGGER then
  local function regs() return PCSX.getRegisters().GPR.n end
  for _, fn in ipairs({ 0x80011bf0, 0x80020718, 0x80020864, 0x8001a788 }) do
    L.on_exec(fn, function() text(tonumber(regs().a0) % 2 ^ 32) end)
  end
  L.on_exec(0x80054670, function() -- sprintf: the format, its string arguments, and those on the stack
    local r = regs()
    for _, v in ipairs({ r.a1, r.a2, r.a3 }) do text(tonumber(v) % 2 ^ 32) end
    local sp = tonumber(r.sp) % 2 ^ 32
    for i = 4, 9 do text(r32(sp + 4 * i)) end
  end)
  L.on_exec(0x80019cdc, function() if r8(OVERLAY) == STAGE then text(r32(MESSAGE) - 2) end end)
end

-- calling a game routine from the stage's main loop ---------------------------------------------------------------
-- The loop's last call (yield one frame) goes through a stub that first runs MAIL's routine, once.
local STUB, MAIL = 0x801d3b00, 0x801d3b80 -- MAIL: routine, a0 to a3
local YIELD_SITE, YIELD = 0x80180538, 0x0c0057f0
local hooked
local function hook() -- again after each load of the stage overlay
  if r8(OVERLAY) ~= STAGE or r32(YIELD_SITE) ~= YIELD then return end
  for i, op in ipairs({
    0x27bdffe8,             -- addiu sp, sp, -0x18
    0xafbf0010,             -- sw    ra, 0x10(sp)
    0x3c02801d,             -- lui   v0, 0x801d
    0x8c433b80,             -- lw    v1, 0x3b80(v0)
    0x8c443b84,             -- lw    a0, 0x3b84(v0)
    0x8c453b88,             -- lw    a1, 0x3b88(v0)
    0x8c463b8c,             -- lw    a2, 0x3b8c(v0)
    0x10600004,             -- beqz  v1, done
    0x8c473b90,             -- lw    a3, 0x3b90(v0)
    0xac403b80,             -- sw    zero, 0x3b80(v0)
    0x0060f809,             -- jalr  v1
    0x00000000,             -- nop
    0x24040001,             -- done: addiu a0, zero, 1
    0x0c0057f0,             -- jal   0x80015fc0
    0x00000000,             -- nop
    0x8fbf0010,             -- lw    ra, 0x10(sp)
    0x03e00008,             -- jr    ra
    0x27bd0018,             -- addiu sp, sp, 0x18
  }) do w32(STUB + 4 * (i - 1), op) end
  w32(MAIL, 0)
  w32(YIELD_SITE, 0x0c074ec0) -- jal STUB
  PCSX.invalidateCache()
  hooked = true
  L.log("mail hook frame " .. L.frame)
end

local wait = function(n) for _ = 1, n do coroutine.yield() end end
local function tap(key, after) L.press(key, 6); wait(after or 26) end
local shots = 0
local function shot(name) L.shot(name); shots = shots + 1; L.log("SHOT " .. name .. " frame " .. L.frame) end
local function need(what, limit, test)
  for _ = 1, limit do if test() then return end; coroutine.yield() end
  error("tour " .. TOUR .. ": never " .. what)
end
local function call(fn, a0, a1, a2, a3)
  need("ran the last call", 300, function() return r32(MAIL) == 0 end)
  for i, v in ipairs({ a0 or 0, a1 or 0, a2 or 0, a3 or 0 }) do w32(MAIL + 4 * i, v) end
  w32(MAIL, fn)
  need("ran the call", 300, function() return r32(MAIL) == 0 end)
end

-- a message window is done when its printer has read nothing for a while
local function printed()
  local still, last = 0, nil
  for _ = 1, 400 do
    local at = r32(MESSAGE)
    still = at == last and still + 1 or 0
    last = at
    if still >= 24 then return end
    coroutine.yield()
  end
end

local PLAYER = 0x80091840
local cases = {}

-- Tiz: every entry of the talk table, page by page. The box redraws each frame from the line id and its top row.
function cases.talk()
  need("reached the menu", 2000, function() return r8(OVERLAY) == MENU and L.frame > 1350 end)
  local table_ = OVERLAY + 0x6d84
  for id = FROM or 0, TO or 69 do
    local first, stop = r16(table_ + 8 * id + 4), r16(table_ + 8 * id + 6)
    for page = 0, math.max(0, math.ceil((stop - first) / 3) - 1) do
      for _ = 1, 6 do
        w32(0x80149e9c, id); w32(0x80149ecc, first + 3 * page)
        coroutine.yield()
      end
      shot(string.format("t%02d_%d", id, page))
    end
  end
end

-- the message window in a stage; LIST: "name:routine:a0:a1 ..." (hex)
function cases.messages()
  hook()
  need("ran the hook", 2500, function() hook(); return hooked and L.frame >= 1700 end)
  for name, fn, a0, a1 in LIST:gmatch("([^:%s]+):(%x+):(%x+):(%x+)") do
    call(tonumber(fn, 16), tonumber(a0, 16), tonumber(a1, 16))
    wait(6)
    printed()
    shot(name)
    tap(DISMISS or "cross", 40)
    if r32(MESSAGE) ~= 0 then tap(DISMISS or "cross", 20) end
  end
end

local LEVEL, PAGE, CATEGORY, ROW, ENTRY = 0x801b14e8, 0x801b149c, 0x801b14ec, 0x801b14f0, 0x801b14b0
local function state()
  return string.format("level %d page %d cat %d row %d", r32(LEVEL), r32(PAGE), r32(CATEGORY), r32(ROW))
end

local function open_status(tabs)
  need("opened the status screen", 3000, function() return L.frame >= 2150 and r8(0x80059b6e) == 1 end)
  for _ = 1, tabs do tap("right", 60) end
end

-- message drums: one drum at a time in the player's bitmaps, played through the drum page
local DRUMS = { [0] = { 0x800918aa, 59, "J" }, { 0x800918b6, 21, "L" }, { 0x800918c2, 19, "S" }, { 0x800918ce, 4, "H" },
                { 0x800918da, 4, "K" }, { 0x800918dc, 9, "P" } }
local function only_drum(kind, i)
  for a = 0x800918aa, 0x800918dd do w8(a, 0) end
  w8(DRUMS[kind][1] + math.floor(i / 8), 2 ^ (i % 8))
end
function cases.drums()
  only_drum(KIND, FROM or 0)
  open_status(3)
  for i = FROM or 0, math.min(TO or 99, DRUMS[KIND][2] - 1) do
    -- level 0: the page's tabs, 1: the list of one speaker's drums, 2: a drum playing, two rows of text a page
    only_drum(KIND, i)
    tap("circle", 30)
    for _ = 1, 8 do if r32(CATEGORY) == KIND then break end; tap("right", 24) end
    if r32(LEVEL) ~= 1 or r32(CATEGORY) ~= KIND then error("drum list: " .. state()) end
    local name = string.format("%s%02d", DRUMS[KIND][3], i + 1)
    if i == (FROM or 0) then shot(name .. "_list") end
    tap("circle", 40)
    if r32(LEVEL) ~= 2 then error(name .. " didn't play: " .. state()) end
    for page = 0, 30 do
      local row = r32(ROW)
      shot(string.format("%s_%02d", name, page))
      tap("down", 26)
      if r32(ROW) == row then break end
    end
    for _ = 1, 4 do if r32(LEVEL) == 0 then break end; tap("cross", 30) end
    if r32(LEVEL) ~= 0 then error(name .. " didn't close: " .. state()) end
  end
end

-- the inventory: 40 item ids, then the count as a halfword (the item page keeps its own copy, read when it opens)
local function inventory(ids)
  for i = 0, 39 do w8(0x80091872 + i, ids[i + 1] or 0xff) end
  w16(0x8009189a, #ids)
end

-- every item's name in the list and its description: IDS "1-40" or "41-42 73-90", at most 40
function cases.items()
  local ids = {}
  for a, b in IDS:gmatch("(%d+)%-(%d+)") do for id = tonumber(a), tonumber(b) do ids[#ids + 1] = id end end
  assert(#ids <= 40)
  open_status(0)
  inventory(ids)
  tap("right", 60); tap("right", 60); tap("circle", 40); tap("circle", 40)
  for i = 1, #ids do
    shot(string.format("item%03d", ids[i]))
    tap("down", 30)
  end
end

-- what each item says when used from the item page: the inventory holds that item alone. SETUP: steps before it
local run_steps
function cases.uses()
  open_status(0)
  run_steps(SETUP or "")
  tap("right", 60); tap("right", 60)
  for a, b in IDS:gmatch("(%d+)%-(%d+)") do
    for id = tonumber(a), tonumber(b) do
      inventory({ id })
      w16(0x80091966, 0) -- the one support item in use
      for i = 0, 3 do w16(0x801b1598 + 2 * i, (AILMENTS or 0) + i) end -- so that the cures have something to cure
      tap("circle", 30); tap("circle", 30); tap("circle", 40); tap("circle", 40)
      shot(string.format("use%03d", id))
      for _ = 1, 6 do if r32(LEVEL) == 0 then break end; tap("cross", 26) end
      if r32(LEVEL) ~= 0 then error("item " .. id .. " didn't close: " .. state()) end
    end
  end
end

-- movie subtitles and credit cards: a shot at each of CUES "name:movie frame ...". STATE: movie.asm's state words
function cases.cues()
  for name, frame in CUES:gmatch("([^:%s]+):(%d+)") do
    frame = tonumber(frame)
    need("reached " .. name, 40000, function()
      return r32(OVERLAY) == 0x4d49545c and r32(STATE + 8) == STREAM and r32(STATE + 4) >= frame
    end)
    if r32(STATE + 4) > frame + 20 then error(name .. ": the movie is already at frame " .. r32(STATE + 4)) end
    wait(3) -- drawn on the next buffer
    shot(name)
  end
end

-- free exploration: STEPS "circle down wait:60 shot:name w8:800918aa:ff state ..."
function cases.steps()
  need("start frame", 30000, function() hook(); return L.frame >= (START or 2150) end)
  run_steps(STEPS)
end

function run_steps(text)
  for s in text:gmatch("%S+") do
    local op, a, b, c = s:match("^([^:]+):?([^:]*):?([^:]*):?([^:]*)")
    if op == "wait" then wait(tonumber(a))
    elseif op == "shot" then shot(a)
    elseif op == "state" then L.log(state())
    elseif op == "w8" then w8(tonumber(a, 16), tonumber(b, 16))
    elseif op == "w16" then w16(tonumber(a, 16), tonumber(b, 16))
    elseif op == "w32" then w32(tonumber(a, 16), tonumber(b, 16))
    elseif op == "call" then -- call:routine:a0:a1,a2,a3
      local more = {}
      for v in c:gmatch("%x+") do more[#more + 1] = tonumber(v, 16) end
      call(tonumber(a, 16), tonumber(b, 16), more[1], more[2], more[3])
    elseif op == "inv" then
      local ids = {}
      for id in a:gmatch("%x+") do ids[#ids + 1] = tonumber(id, 16) end
      inventory(ids)
    elseif op == "every" then -- every:N:M: a shot each N frames, M times
      for _ = 1, tonumber(b) do wait(tonumber(a)); shot(string.format("f%06d", L.frame)) end
    elseif op == "ram" then L.dump_ram(OUT .. a)
    else tap(op, tonumber(a) or 40) end
  end
end

local co = coroutine.create(function() assert(cases[TOUR], "no tour " .. tostring(TOUR))(); wait(4) end)
L.on_frame(function()
  hook()
  if coroutine.status(co) == "dead" then return end
  local ok, e = coroutine.resume(co)
  if not ok then error(e, 0) end
  if coroutine.status(co) == "dead" then L.log("TOUR done " .. shots .. " shots"); L.stop() end
end)
