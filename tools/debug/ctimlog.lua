-- Log every compressed image handed to the game's unpack-and-upload routine (EXE 0x800182e8: a0 = data in RAM):
-- source address, caller and the first 64 bytes. Run with emu.py --debugger.
local seen, frame = {}, 0
L.on_frame(function(f) frame = f end)

L.on_exec(0x800182e8, function()
  local r = PCSX.getRegisters().GPR.n
  local ram = PCSX.getMemPtr()
  local at = r.a0 % 0x200000
  local hex = {}
  for i = 0, 63 do hex[#hex + 1] = string.format("%02x", ram[at + i]) end
  local head = table.concat(hex)
  if seen[head] then return end
  seen[head] = true
  L.log(string.format("ctim frame %d src %08X ra %08X %s", frame, 0x80000000 + at, r.ra % 2 ^ 32, head))
end)
