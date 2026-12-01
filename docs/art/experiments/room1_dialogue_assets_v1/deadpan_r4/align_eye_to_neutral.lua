-- Run in Aseprite batch mode from the repository root.
local dir = "docs/art/experiments/room1_dialogue_assets_v1/"
local target = dir .. "deadpan_r4/"
local neutral = app.open("assets/art/protagonist/portraits/neutral.png")
local eye_reference = Image(neutral.layers[1]:cel(1).image)
neutral:close()

local sprite = app.open(dir .. "deadpan_r3/master/deadpan_r3.aseprite")
assert(sprite.width == 72 and sprite.height == 72)
local layer = sprite:newLayer()
layer.name = "Screen-right eye from neutral portrait"
local patch = Image(72, 72, ColorMode.RGB)
for y = 32, 35 do
  local last_x = y <= 33 and 45 or 43
  for x = 40, last_x do
    -- The deadpan upper lid starts one row higher.
    patch:drawPixel(x, y - 1, eye_reference:getPixel(x, y))
  end
end
-- Clear the old extra pixel on the inner corner with nearby skin color.
patch:drawPixel(39, 32, app.pixelColor.rgba(228, 182, 145, 255))
sprite:newCel(layer, 1, patch, Point(0, 0))
app.command.SaveFileAs{ filename = target .. "master/deadpan_r4.aseprite" }
app.command.SaveFileCopyAs{ filename = target .. "deadpan_r4.png" }
sprite:close()
