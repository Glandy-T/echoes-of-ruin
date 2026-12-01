-- Run in Aseprite batch mode from the repository root.
local dir = "docs/art/experiments/room1_dialogue_assets_v1/uneasy_r2/"
local rgba = app.pixelColor.rgba
local sprite = app.open(dir .. "raw/pro_approved_reference.png")
assert(sprite.width == 72 and sprite.height == 72, "Expected the original 72x72 canvas")
local source = sprite.layers[1]
source.name = "PixelLab Pro original"
local keyed = Image(source:cel(1).image)
local paper = rgba(255, 255, 255, 255)
local fringe = rgba(255, 252, 249, 255)
for pixel in keyed:pixels() do
  local color = pixel()
  -- These two swatches belong to the background and its fringe in this output.
  if color == paper or color == fringe then pixel(0) end
end
local matte = sprite:newLayer()
matte.name = "Transparent portrait"
sprite:newCel(matte, 1, keyed, Point(0, 0))
source.isVisible = false

local polish = sprite:newLayer()
polish.name = "Eye palette cleanup"
local patches = Image(sprite.width, sprite.height, ColorMode.RGB)
local skin = rgba(214, 180, 153, 255)
local skin_shadow = rgba(199, 161, 133, 255)
local eye_ink = rgba(58, 75, 68, 255)
local skin_clusters = {
  {29, 28, 28},
  {32, 28, 30}, {33, 29, 30},
  {32, 41, 42}, {33, 41, 42},
}
for _, cluster in ipairs(skin_clusters) do
  local y, start_x, end_x = table.unpack(cluster)
  for x = start_x, end_x do patches:drawPixel(x, y, skin) end
end
patches:drawPixel(40, 32, skin_shadow)
patches:drawPixel(46, 32, skin_shadow)
for _, cluster in ipairs({{30, 29, 32}, {30, 41, 44}, {31, 40, 40}, {31, 45, 45}}) do
  local y, start_x, end_x = table.unpack(cluster)
  for x = start_x, end_x do patches:drawPixel(x, y, eye_ink) end
end
sprite:newCel(polish, 1, patches, Point(0, 0))
app.command.SaveFileAs{ filename = dir .. "master/uneasy_r2.aseprite" }
app.command.SaveFileCopyAs{ filename = dir .. "uneasy_r2.png" }
sprite:close()
