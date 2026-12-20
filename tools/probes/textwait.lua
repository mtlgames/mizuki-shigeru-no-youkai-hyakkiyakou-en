-- Log each text {wait} the message printer reaches ($82:A3A5): "f<frame> textwait". Pair with msglog.lua to see
-- which message waits for a button when.
L.on_exec(0x82A3A5, 0x82A3A5, function() L.log("f" .. L.frame .. " textwait") end)
