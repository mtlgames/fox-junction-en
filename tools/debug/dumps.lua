-- Dump main RAM every DUMPEVERY frames to DUMPDIR/ram_<frame>.bin (recon).
L.on_frame(function(n)
  if n % DUMPEVERY == 0 then
    local path = ROOT .. DUMPDIR .. "/ram_" .. n .. ".bin"
    L.dump_ram(path)
    L.log("dumped " .. path)
  end
end)
