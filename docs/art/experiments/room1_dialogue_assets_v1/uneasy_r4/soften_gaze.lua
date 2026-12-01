-- Run in Aseprite batch mode from the repository root.
local root = "docs/art/experiments/room1_dialogue_assets_v1/"
local output = root .. "uneasy_r4/"
local rgba = app.pixelColor.rgba
local sprite = app.open(root .. "uneasy_r3/master/uneasy_r3.aseprite")
assert(sprite.width == 72 and sprite.height == 72)

local ink = rgba(58, 75, 68, 255)
local soft_ink = rgba(93, 106, 96, 255)
local skin = rgba(229, 182, 146, 255)
local warm_shadow = rgba(189, 159, 133, 255)
local brow_shadow = rgba(160, 133, 121, 255)
local edits = {
  -- Preserve the slight rightward look and round the upper lid at each end.
  {30, 31, warm_shadow}, {31, 31, soft_ink}, {34, 31, soft_ink}, {36, 32, soft_ink},
  {32, 33, ink}, {36, 33, warm_shadow}, {35, 34, soft_ink},
  {44, 31, soft_ink}, {47, 31, warm_shadow}, {47, 32, soft_ink},
  {43, 33, soft_ink}, {46, 33, soft_ink}, {46, 34, warm_shadow},
  -- Relieve the dark connection between the near brow and its inner tip.
  {34, 30, soft_ink}, {35, 30, brow_shadow}, {42, 29, soft_ink},
}
local layer = sprite:newLayer()
layer.name = "Softer eyelids and gaze"
local patches = Image(72, 72, ColorMode.RGB)
for _, pixel in ipairs(edits) do
  patches:drawPixel(pixel[1], pixel[2], pixel[3])
end
sprite:newCel(layer, 1, patches, Point(0, 0))

local expression = sprite:newLayer()
expression.name = "Brow arc, level eyelids and muted lips"
local face = Image(72, 72, ColorMode.RGB)
local expression_edits = {
  -- Lift the inner end, then step down and taper toward the outer brow.
  {29, 30, warm_shadow}, {30, 30, brow_shadow}, {34, 30, brow_shadow},
  {42, 27, soft_ink}, {43, 28, soft_ink}, {44, 28, soft_ink},
  {45, 28, warm_shadow}, {46, 28, brow_shadow},
  {42, 29, warm_shadow}, {45, 29, soft_ink}, {46, 29, soft_ink},
  -- Downplay the arched lash shape while keeping the lateral gaze.
  {32, 31, soft_ink}, {33, 31, soft_ink},
  {45, 31, soft_ink}, {46, 31, soft_ink}, {47, 33, brow_shadow},
}
for _, point in ipairs(expression_edits) do
  face:drawPixel(point[1], point[2], point[3])
end
for x = 35, 41 do face:drawPixel(x, 42, skin) end
face:drawPixel(36, 43, skin)
for x = 37, 40 do face:drawPixel(x, 43, warm_shadow) end
face:drawPixel(41, 43, skin)
sprite:newCel(expression, 1, face, Point(0, 0))

app.command.SaveFileAs{ filename = output .. "master/uneasy_r4.aseprite" }
app.command.SaveFileCopyAs{ filename = output .. "uneasy_r4.png" }
sprite:close()
