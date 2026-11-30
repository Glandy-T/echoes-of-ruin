-- Create editable Aseprite masters for the selected action poses.
-- The source art remains its own layer.  The only painted layer is this local
-- correction, so all action pose pixels outside the listed coordinates survive.
local root = app.params.root
assert(root and #root > 0)

local dark = Color{r=74,g=85,b=80}
local soft = Color{r=111,g=99,b=93}
local corner = Color{r=127,g=107,b=104}

local skin=Color{r=190,g=153,b=127}
local mid=Color{r=153,g=128,b=123}
local edits = {
  ["look1_02"] = {{55,16,soft},{56,16,dark},{57,16,soft},{56,17,corner},{57,17,skin}},
  ["look1_04"] = {{53,16,soft},{54,16,dark},{55,16,corner},{54,17,skin}},
  ["look1_06"] = {{54,16,soft},{55,16,dark},{56,16,soft},{55,17,corner}},
  ["look1_10"] = {
    {61,17,soft}, {62,17,dark}, {63,17,soft},
    {62,18,dark}, {63,18,soft}, {68,17,soft}, {68,18,corner},
  },
  ["look1_14"] = {
    {61,17,soft}, {62,17,dark}, {63,17,soft},
    {62,18,dark}, {63,18,soft}, {68,17,soft}, {68,18,corner},
  },
  ["touch1_15"] = {{61,17,soft},{62,17,dark},{63,17,dark},{64,17,soft},{62,18,corner},{63,18,skin}},
  ["touch1_13"] = {{59,21,soft},{60,21,dark},{61,21,soft},{62,21,corner},{61,22,mid},{62,22,skin}},
  ["touch1_08"] = {
    {60,20,soft}, {61,20,dark}, {62,20,dark}, {63,20,soft},
    {61,21,dark}, {62,21,corner},
  },
}

for name, pixels in pairs(edits) do
  local sprite = app.open(root .. "/source/" .. name .. "_before.png")
  sprite.layers[1].name = "PixelLab selected action pose"
  if name == "look1_10" or name == "look1_14" then
    local original=sprite.cels[1].image
    local source_pos=sprite.cels[1].position
    local tones=Image(128,128,ColorMode.RGB)
    tones:clear()
    for y=3,24 do
      for x=49,76 do
        local lx,ly=x-source_pos.x,y-source_pos.y
        if lx>=0 and ly>=0 and lx<original.width and ly<original.height then
          local c=Color(original:getPixel(lx,ly))
          if c.alpha==255 then
            if y<=15 and c.red==124 and c.green==139 then
              tones:drawPixel(x,y,Color{r=99,g=116,b=105})
            elseif y<=15 and c.red==99 and c.green==116 and (x>=60 or y>=11) then
              tones:drawPixel(x,y,Color{r=74,g=85,b=80})
            elseif y>=18 and y<=23 and x>=65 and x<=69 and c.red==229 and c.green==188 then
              tones:drawPixel(x,y,Color{r=197,g=168,b=145})
            end
          end
        end
      end
    end
    local tone_layer=sprite:newLayer()
    tone_layer.name="Return turn - fringe and cheek light"
    sprite:newCel(tone_layer,1,tones,Point(0,0))
  end
  local layer = sprite:newLayer()
  layer.name = #pixels > 0 and "Aseprite local calm eyelid and tone correction" or "Aseprite local eye review - already aligned"
  local image = Image(128,128,ColorMode.RGB)
  image:clear()
  for _, pixel in ipairs(pixels) do
    image:drawPixel(pixel[1],pixel[2],pixel[3])
  end
  sprite:newCel(layer,1,image,Point(0,0))
  sprite:saveAs(root .. "/editable/" .. name .. ".aseprite")
  sprite:saveCopyAs(root .. "/refined/" .. name .. ".png")
  sprite:close()
end
