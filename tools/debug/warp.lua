-- Debug warp: from a cold boot, land on any scene by name. No save data and no playthrough.
--   python -X utf8 tools/skill.py emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='area_05'" --frames 900 --sheet
-- Scenes: SCENES below; tools/debug/scenes.tsv holds the RAM byte proving each and its frame budget.
-- String viewer: add --var "VIEW='1425.bin:0x74bb,1429.bin:0x5bbc0'" to a viewer_* scene (ids = file:offset as in
-- tools/sjis_dump.py); each string is held VIEW_PAGE frames in the game's own box.
-- scene_states.py also passes SCENE_FLAG/SCENE_VAL: SCENE_OK/SCENE_FAIL is logged whenever that check flips.
-- RE behind the patches: docs/re/flow.md.

local ffi = require("ffi")
local function word(a) return ffi.cast("uint32_t*", PCSX.getMemPtr() + a % 0x200000) end
local function byte(a) return PCSX.getMemPtr()[a % 0x200000] end
local function poke8(a, v) PCSX.getMemPtr()[a % 0x200000] = v end
local function poke16(a, v) poke8(a, v % 256); poke8(a + 1, math.floor(v / 256) % 256) end

-- instruction words of the original game
local JAL_INTRO, JAL_TITLE, JAL_MENU = 0x0c050510, 0x0c06ecee, 0x0c050586
local ADDIU_V0, ADDIU_V1, ADDIU_S3 = 0x24020000, 0x24030000, 0x24130000

-- choice: what the main menu "returns" (0 story, 1 trial, 2-4 movies, 5 karaoke); nil shows the real menu
local CH_STORY, CH_TRIAL, CH_KARAOKE = 0, 1, 5
local UNLOCK_ALL = 0x88          -- flag bits: 0x80 story ending seen (trial mode), 0x08 extras
local RESULT_KO, RESULT_CLEAR, RESULT_SAVE = 1, 2, 3

-- keys: "frame:button ..."; result: {frame, code, minutes=clock}; view: string-viewer box
local SKIP_MOVIE = "1500:start 1600:start "
local NAME_ENTRY = "1300:circle 1600:circle 1900:circle 2200:start 2350:circle 2500:circle 2700:circle 3000:start " ..
                   "3200:start 3400:start "
local CARD_SAVE = NAME_ENTRY .. "5600:circle 6600:circle 7600:down 7900:circle "
local CARD_SAVE_MENU = NAME_ENTRY .. "5600:circle 6600:circle 7600:circle "
local SCENES = {
  title = { boot = "none", keys = "1500:start" },
  intro_scroll = { boot = "scroll" },
  main_menu = {},
  story_card_check = { keys = "1300:circle" },
  name_entry = { keys = "1300:circle 1600:circle 1900:circle" },
  name_confirm = { keys = "1300:circle 1600:circle 1900:circle 2200:start 2350:circle" },
  story_start = { keys = NAME_ENTRY },
  story_continue = { keys = CARD_SAVE_MENU, result = { 4800, RESULT_KO }, oneshot = true },
  card_menu_empty = { keys = "1300:down 1400:circle" },
  -- the card screens need a save: these make one (name entry), lose the stage, and return to the real menu
  card_menu = { keys = CARD_SAVE, result = { 4800, RESULT_KO }, oneshot = true },
  card_rename = { keys = CARD_SAVE .. "8500:circle", result = { 4800, RESULT_KO }, oneshot = true },
  card_copy = { keys = CARD_SAVE .. "8500:down 8600:circle", result = { 4800, RESULT_KO }, oneshot = true },
  card_delete = { keys = CARD_SAVE .. "8500:down 8560:down 8660:circle", result = { 4800, RESULT_KO },
                  oneshot = true },
  options = { keys = "1300:down 1360:down 1500:circle" },
  sound = { keys = "1300:down 1360:down 1500:circle 1800:circle" },
  trial_menu = { unlock = UNLOCK_ALL, keys = "1300:down 1420:circle" },
  ranking_time = { unlock = UNLOCK_ALL, keys = "1300:down 1420:circle 1550:down 1700:circle" },
  ranking_level = { unlock = UNLOCK_ALL, keys = "1300:down 1420:circle 1550:down 1700:circle 2100:right" },
  extras = { unlock = UNLOCK_ALL, keys = "1300:down 1360:down 1420:down 1560:circle 1700:down 1760:down 1820:circle" },
  movie_opening = { choice = 2 },
  movie_2 = { choice = 3 },
  movie_3 = { choice = 4 },
  karaoke = { choice = CH_KARAOKE },
  trial_stage = { choice = CH_TRIAL },
  trial_clear = { choice = CH_TRIAL, result = { 1500, RESULT_CLEAR } },
  status_screen = { choice = CH_TRIAL, keys = "1500:start 1700:select" },
  status_bank = { choice = CH_TRIAL, keys = "1500:start 1700:select 2500:right 2600:circle" },
  story_stage = { choice = CH_STORY, keys = SKIP_MOVIE },
  knocked_out = { choice = CH_STORY, keys = SKIP_MOVIE, result = { 2400, RESULT_KO } },
  save_prompt = { choice = CH_STORY, keys = SKIP_MOVIE, result = { 2400, RESULT_SAVE } },
  rescue_movie = { choice = CH_STORY, keys = SKIP_MOVIE, result = { 2400, RESULT_CLEAR } },
  rescue_talk = { choice = CH_STORY, oneshot = true, keys = SKIP_MOVIE .. "4000:right 4100:circle 4500:circle",
                  result = { 2400, RESULT_CLEAR, minutes = 2 } },
  -- story part 2 cleared: movie 3, then the staff credits (the last movie frames)
  ending = { choice = CH_STORY, part2 = true, result = { 2000, RESULT_CLEAR } },
  credits = { choice = CH_STORY, part2 = true, result = { 2000, RESULT_CLEAR } },
  -- the three stage title cards (graphics), shot while the stage loads
  card_story = { choice = CH_STORY, keys = SKIP_MOVIE },
  card_part2 = { choice = CH_STORY, part2 = true },
  card_trial = { choice = CH_TRIAL },
  story_part2 = { choice = CH_STORY, part2 = true },
  viewer_talk = { keys = "1300:down 1360:down", view = "talk", sample = "1425.bin:0x6fb4" },
  viewer_status = { choice = CH_TRIAL, keys = "1500:start 1700:select 2500:right", view = "status",
                    sample = "1429.bin:0x5bbd1" },
}
for i = 1, 13 do SCENES[string.format("area_%02d", i)] = { choice = CH_TRIAL, area = i } end

-- string-viewer boxes: the jal that draws the box's text, and the frame from which pages start. Each page
-- presses circle (open the box: it redraws with the page's string), then cross (close it).
local BOXES = {
  talk = { site = 0x8014252c, from = 1500 },   -- Tiz's speech box (main menu overlay 1425)
  status = { site = 0x8015f0fc, from = 2600 }, -- message box of the status screen (stage overlay 1429)
}
local SCRATCH, TRAMPOLINE = 0x801d3800, 0x801d3a00 -- RAM the game never touched in 44 dumps
local BASES = { ["SLPS_013.55"] = "work/disc/tree/", ["1424.bin"] = "work/datafile/", ["1425.bin"] = "work/datafile/",
                ["1429.bin"] = "work/datafile/", ["1430.bin"] = "work/datafile/", ["1432.bin"] = "work/datafile/" }

local scene = SCENE and SCENE ~= "" and SCENES[SCENE]
if SCENE and SCENE ~= "" and not scene then error("warp.lua: no scene " .. tostring(SCENE)) end

local presses = {}
for f, b in ((scene and scene.keys) or ""):gmatch("(%d+):([%a%d+]+)") do presses[tonumber(f)] = b end
for f, b in (EXTRA_KEYS or ""):gmatch("(%d+):([%a%d+]+)") do presses[tonumber(f)] = b end

local views = {}
VIEW = VIEW or (VIEW_HEX and "") or (scene and scene.sample) or ""
for hex in (VIEW_HEX or ""):gmatch("%x+") do
  local s = hex:gsub("%x%x", function(pair) return string.char(tonumber(pair, 16)) end)
  views[#views + 1] = { id = "probe" .. (#views + 1), text = s }
end
for name, off in VIEW:gmatch("([^,:%s]+):(0x%x+)") do
  local file = assert(io.open(ROOT .. assert(BASES[name], "VIEW: unknown file " .. name) .. name, "rb"))
  file:seek("set", tonumber(off))
  local s = file:read(256):match("^(%Z*)")
  file:close()
  s = s:gsub("%%s", "\129\150") -- printf arguments aren't there to fill: show each as a fullwidth asterisk
  views[#views + 1] = { id = name .. ":" .. off, text = s }
end
VIEW_PAGE = VIEW_PAGE or 300

local done, shown = {}, 0
local function once(key, addr, orig, new)
  if not done[key] and word(addr)[0] == orig then
    word(addr)[0] = new
    done[key] = true
    L.log("patched " .. key)
  end
end

local function setText(s)
  assert(#s < TRAMPOLINE - SCRATCH)
  for i = 1, #s do poke8(SCRATCH + i - 1, s:byte(i)) end
  poke8(SCRATCH + #s, 0)
end

local function viewer(n)
  local box = BOXES[scene.view]
  local jal = word(box.site)[0]
  if not done.view and math.floor(jal / 0x4000000) == 3 and #views > 0 then
    local renderer = 0x80000000 + (jal % 0x4000000) * 4
    if renderer ~= 0x80011bf0 and renderer ~= 0x80020718 then return end -- overlay not loaded yet
    setText(views[1].text)
    word(TRAMPOLINE)[0] = 0x3c040000 + math.floor(SCRATCH / 0x10000)        -- lui a0, hi
    word(TRAMPOLINE + 4)[0] = 0x08000000 + math.floor(renderer % 0x10000000 / 4) -- j renderer
    word(TRAMPOLINE + 8)[0] = 0x34840000 + SCRATCH % 0x10000                -- ori a0, a0, lo (delay slot)
    word(box.site)[0] = 0x0c000000 + math.floor(TRAMPOLINE % 0x10000000 / 4)
    done.view = true
  end
  if done.view and n >= box.from then
    local i = math.floor((n - box.from) / VIEW_PAGE) + 1
    if i ~= shown and views[i] then
      shown = i
      setText(views[i].text)
      L.log("VIEW " .. views[i].id .. " frame " .. n)
    end
    local t = (n - box.from) % VIEW_PAGE
    if views[i] and t == 10 then L.press("circle", 6) end
    if views[i + 1] and t == math.floor(VIEW_PAGE * 2 / 3) then L.press("cross", 6) end
  end
end

-- Tiz's line after a lost stage takes one more page in English: on the English build (it redirects Krom2RawAdd
-- at 80055120) the card scenes turn that page at 7600 and press the rest 400 frames later.
local function english_pages()
  if not (scene and scene.keys and scene.keys:find("^" .. NAME_ENTRY .. "5600:circle 6600:circle 7600:")) then return end
  if word(0x80055120)[0] ~= 0x08000000 + (0x80052ce0 % 0x10000000) / 4 then return end
  local moved = {}
  for f, b in pairs(presses) do moved[f >= 7600 and f + 400 or f] = b end
  moved[7600] = "circle"
  presses = moved
end

local last
L.on_frame(function(n)
  if n == 1200 then english_pages() end
  if scene and scene.boot ~= "none" then
    if not done.boot and word(0x800151d4)[0] == JAL_TITLE then
      word(0x800151a0)[0] = 0 -- skip the intro
      if scene.boot ~= "scroll" then word(0x800151d4)[0] = 0 end -- and the intro scroll
      if scene.choice then word(0x80014f2c)[0] = ADDIU_V0 + scene.choice end
      -- story part 2 whatever the save says: the menu's "bgtz" on the saved state becomes "b"
      if scene.part2 then word(0x80015068)[0] = 0x10000005 end
      done.boot = true
      L.log("patched boot frame " .. n)
    end
    -- let the menu be itself again once the stage is loaded, so a cleared stage returns to it
    if scene.oneshot and not done.restore and word(0x801586d0)[0] == 0x904300d0 then
      word(0x80014f2c)[0] = JAL_MENU
      PCSX.invalidateCache()
      done.restore = true
    end
    if scene.unlock and done.boot then poke8(0x80091da0, bit.bor(byte(0x80091da0), scene.unlock)) end
    if scene.area and word(0x8015879c)[0] == 0x905300d0 then
      once("area", 0x801586d0, 0x904300d0, ADDIU_V1 + scene.area)
      once("area2", 0x8015879c, 0x905300d0, ADDIU_S3 + scene.area)
    end
    if scene.view then viewer(n) end
    -- The code arrives several sectors before the grid. Wait for the keys themselves.
    if GRID_TEST and word(0x80149c90)[0] == 0x20422041 then
      local i = 0
      for pair in GRID_TEST:gmatch("%x%x") do
        assert(i < 180)
        poke8(0x80149c90 + i, tonumber(pair, 16))
        i = i + 1
      end
      L.log("grid probe frame " .. n)
    end
    if ITEMS and n == 1600 then
      -- Status inventory: 40 byte-sized item indices and a halfword count.
      assert(ITEMS <= 40 and ITEMS >= 0)
      for i = 1, ITEMS do poke8(0x80091871 + i, i) end
      poke16(0x8009189a, ITEMS)
      poke8(0x801b1488, ITEMS)
    end
    -- Replace only the no-save question's pointer (EXE table index 5).
    if CARD_HEX and n == 2400 and word(0x8006dee0)[0] == 0x8006ddc4 then
      setText((CARD_HEX:gsub("%x%x", function(pair) return string.char(tonumber(pair, 16)) end)))
      word(0x8006dee0)[0] = SCRATCH
      L.log("card probe frame " .. n)
    end
    local r = scene.result
    if r and n == r[1] then
      poke16(0x80059b80, r[2])                              -- the stage's result code
      poke16(0x800b3b98, 0)                                 -- leave the stage loop
      if r.minutes then poke16(0x800f5c10, r.minutes) end   -- story clock: under 2 wins the race against J.B.
      L.log("result " .. r[2] .. " frame " .. n)
    end
  end
  if presses[n] then L.press(presses[n], 6) end
  if SCENE_FLAG then
    local ok = byte(SCENE_FLAG) == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = ok
    end
  end
  if DUMP and n == FRAMES then L.dump_ram(OUT .. "final.ram") end -- to find a scene's proof byte
end)
