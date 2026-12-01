-- Run in Aseprite batch mode from the repository root.
local dir = "docs/art/experiments/room1_dialogue_assets_v1/uneasy_r3/"
local rgba = app.pixelColor.rgba
local sprite = app.open(dir .. "raw/pro_flash.png")
assert(sprite.width == 72 and sprite.height == 72, "Expected a 72x72 portrait")
local source = sprite.layers[1]
source.name = "PixelLab Pro Flash original"

local keyed = Image(source:cel(1).image)
local background = keyed:getPixel(0, 0)
for pixel in keyed:pixels() do
  if pixel() == background then pixel(0) end
end
local matte = sprite:newLayer()
matte.name = "Transparent portrait"
sprite:newCel(matte, 1, keyed, Point(0, 0))
source.isVisible = false

local patches = Image(sprite.width, sprite.height, ColorMode.RGB)
local skin = rgba(229, 182, 146, 255)
local skin_shadow = rgba(189, 159, 133, 255)
local ink = rgba(58, 75, 68, 255)
for x = 30, 32 do
  patches:drawPixel(x, 33, skin_shadow)
  patches:drawPixel(x, 34, skin)
end
patches:drawPixel(43, 33, skin_shadow)
patches:drawPixel(43, 34, skin)

-- Reuse the project's eye color without changing the gaze or eyelid shapes.
local dark = rgba(40, 51, 46, 255)
for y = 31, 34 do
  for x = 29, 47 do
    if keyed:getPixel(x, y) == dark then patches:drawPixel(x, y, ink) end
  end
end
local polish = sprite:newLayer()
polish.name = "Muted eyes, no pale eye whites"
sprite:newCel(polish, 1, patches, Point(0, 0))
app.command.SaveFileAs{ filename = dir .. "master/uneasy_r3.aseprite" }
app.command.SaveFileCopyAs{ filename = dir .. "uneasy_r3.png" }
sprite:close()
