-- Run in Aseprite batch mode from the repository root.
local dir = "docs/art/experiments/room1_dialogue_assets_v1/"
local target = dir .. "deadpan_r3/"
local rgba = app.pixelColor.rgba
local sprite = app.open(dir .. "deadpan_r2/master/deadpan_r2.aseprite")
assert(sprite.width == 72 and sprite.height == 72)

local layer = sprite:newLayer()
layer.name = "Screen-right eye contour"
local patch = Image(72, 72, ColorMode.RGB)
local skin = rgba(228, 182, 145, 255)
local soft_edge = rgba(218, 176, 142, 255)
patch:drawPixel(45, 31, soft_edge)
patch:drawPixel(45, 32, soft_edge)
patch:drawPixel(42, 34, skin)
sprite:newCel(layer, 1, patch, Point(0, 0))
app.command.SaveFileAs{ filename = target .. "master/deadpan_r3.aseprite" }
app.command.SaveFileCopyAs{ filename = target .. "deadpan_r3.png" }
sprite:close()
