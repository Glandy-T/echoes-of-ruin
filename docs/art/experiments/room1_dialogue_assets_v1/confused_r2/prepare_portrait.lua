-- Run in Aseprite batch mode from the repository root.
local dir = "docs/art/experiments/room1_dialogue_assets_v1/confused_r2/"
local rgba = app.pixelColor

local function key_background(image)
  local corner = image:getPixel(0, 0)
  local function is_background(color)
    return math.abs(rgba.rgbaR(color) - rgba.rgbaR(corner)) <= 4
       and math.abs(rgba.rgbaG(color) - rgba.rgbaG(corner)) <= 4
       and math.abs(rgba.rgbaB(color) - rgba.rgbaB(corner)) <= 4
  end

  local queue, seen, cursor = {}, {}, 1
  local function visit(x, y)
    if x < 0 or x >= image.width or y < 0 or y >= image.height then return end
    local index = y * image.width + x
    if seen[index] then return end
    seen[index] = true
    if is_background(image:getPixel(x, y)) then
      image:drawPixel(x, y, 0)
      queue[#queue + 1] = {x, y}
    end
  end

  for x = 0, image.width - 1 do
    visit(x, 0)
    visit(x, image.height - 1)
  end
  for y = 0, image.height - 1 do
    visit(0, y)
    visit(image.width - 1, y)
  end
  while cursor <= #queue do
    local x, y = table.unpack(queue[cursor])
    visit(x - 1, y)
    visit(x + 1, y)
    visit(x, y - 1)
    visit(x, y + 1)
    cursor = cursor + 1
  end
end

local sprite = app.open(dir .. "raw/pro_flash.png")
assert(sprite.width == 72 and sprite.height == 72, "Expected the original 72x72 canvas")
local original = sprite.layers[1]
original.name = "PixelLab Pro Flash original"
local trimmed = Image(original:cel(1).image)
key_background(trimmed)
local keyed_layer = sprite:newLayer()
keyed_layer.name = "Transparent portrait"
sprite:newCel(keyed_layer, 1, trimmed, Point(0, 0))
original.isVisible = false

-- Replace six pale matte remnants with adjacent hair colors.
local edge_layer = sprite:newLayer()
edge_layer.name = "Hair edge cleanup"
local edge = Image(sprite.width, sprite.height, ColorMode.RGB)
for _, y in ipairs({18, 19}) do
  local hair = trimmed:getPixel(19, y)
  edge:drawPixel(17, y, hair)
  edge:drawPixel(18, y, hair)
end
edge:drawPixel(41, 6, trimmed:getPixel(40, 6))
edge:drawPixel(42, 6, trimmed:getPixel(40, 6))
sprite:newCel(edge_layer, 1, edge, Point(0, 0))
app.command.SaveFileAs{ filename = dir .. "master/confused_r2.aseprite" }
app.command.SaveFileCopyAs{ filename = dir .. "confused_r2.png" }
sprite:close()
