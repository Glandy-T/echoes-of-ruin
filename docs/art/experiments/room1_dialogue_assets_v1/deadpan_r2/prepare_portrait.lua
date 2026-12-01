-- Run in Aseprite batch mode from the repository root.
local dir = "docs/art/experiments/room1_dialogue_assets_v1/deadpan_r2/"
local rgba = app.pixelColor.rgba
local sprite = app.open(dir .. "raw/pro_flash.png")
assert(sprite.width == 72 and sprite.height == 72, "Expected a 72x72 portrait")
local source = sprite.layers[1]
source.name = "PixelLab Pro Flash original"

local keyed = Image(source:cel(1).image)
local background = keyed:getPixel(0, 0)
local fringe = rgba(245, 246, 245, 255)
for pixel in keyed:pixels() do
  local color = pixel()
  if color == background or color == fringe then pixel(0) end
end
local matte = sprite:newLayer()
matte.name = "Transparent portrait"
sprite:newCel(matte, 1, keyed, Point(0, 0))
source.isVisible = false

local patches = Image(sprite.width, sprite.height, ColorMode.RGB)
local skin = rgba(228, 182, 145, 255)
local skin_shadow = rgba(218, 176, 142, 255)
local lips = rgba(183, 153, 134, 255)
patches:drawPixel(44, 33, skin_shadow)
patches:drawPixel(33, 41, skin)
for x = 34, 37 do patches:drawPixel(x, 41, lips) end
patches:drawPixel(38, 41, skin)
local polish = sprite:newLayer()
polish.name = "Muted eye corner and level lips"
sprite:newCel(polish, 1, patches, Point(0, 0))
app.command.SaveFileAs{ filename = dir .. "master/deadpan_r2.aseprite" }
app.command.SaveFileCopyAs{ filename = dir .. "deadpan_r2.png" }
sprite:close()
