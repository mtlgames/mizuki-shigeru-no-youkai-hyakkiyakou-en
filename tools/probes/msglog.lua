-- Log each main-table message the game prints, with the caller's return addresses from the stack, so scenes can
-- be tied to message ids and code. Two readers index the table $82:A7AC with A = message id:
--   $82:A34D (one-shot boxes: menus, prompts) and $82:9DB2 (dialogue printed page by page).
--   emu.py ... --script tools/probes/msglog.lua
local mem = emu.memType.snesMemory
local function hook(addr, tag)
  L.on_exec(addr, addr, function()
    local s = emu.getState()
    local sp = s["cpu.sp"]
    local st = {}
    for i = 1, 12 do st[#st + 1] = string.format("%02X", emu.read(0x7E0000 + ((sp + i) & 0xFFFF), mem)) end
    L.log(string.format("f%d %s %03X stack %s", L.frame, tag, s["cpu.a"] & 0xFFFF, table.concat(st, " ")))
  end)
end
hook(0x82A34D, "msg")
hook(0x829DB2, "dlg")
