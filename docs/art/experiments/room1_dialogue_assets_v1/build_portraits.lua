-- PixelLab base portrait -> Aseprite expression masters.
-- Deliberately tiny local edits: the silhouette, palette, hair and uniform stay
-- locked to the generated base; only eyes/eyelid clusters differ.
local root = "G:/卒業制作/echoes-of-ruin/docs/art/experiments/room1_dialogue_assets_v1/"
local raw = root .. "master/portrait_keyed.png"
local master = root .. "master/"
local runtime = "G:/卒業制作/echoes-of-ruin/assets/art/protagonist/portraits/"

local dark = app.pixelColor.rgba(58, 75, 68, 255)
local soft = app.pixelColor.rgba(93, 106, 96, 255)

local variants = {
  neutral = {{29,33,dark},{30,33,dark},{31,34,soft},{40,33,dark},{41,33,dark},{42,34,soft}},
  confused = {{28,31,soft},{29,30,soft},{30,30,soft},{29,33,dark},{30,34,dark},{40,34,dark},{41,33,dark},{42,32,soft},{35,42,soft},{36,42,soft}},
  uneasy = {{31,31,soft},{32,32,soft},{39,32,soft},{40,31,soft},{29,33,dark},{30,34,dark},{40,33,dark},{41,34,dark},{35,43,dark},{36,43,soft}},
  deadpan = {{28,33,dark},{29,33,dark},{30,33,dark},{31,33,soft},{29,34,dark},{30,34,soft},{40,33,soft},{41,33,dark},{42,33,dark},{43,33,dark},{41,34,soft},{42,34,dark}}
}

for name, pixels in pairs(variants) do
  app.open(raw)
  local sprite = app.activeSprite
  sprite.layers[1].name = "PixelLab base"
  local layer = sprite:newLayer()
  layer.name = "Aseprite expression polish"
  local image = Image(sprite.width, sprite.height, ColorMode.RGB)
  local cel = sprite:newCel(layer, 1, image, Point(0, 0))
  for _, px in ipairs(pixels) do
    cel.image:drawPixel(px[1], px[2], px[3])
  end
  app.command.SaveFileAs{ filename = master .. name .. ".aseprite" }
  app.activeSprite:close()
end
