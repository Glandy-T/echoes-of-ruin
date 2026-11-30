-- Create editable Aseprite masters for the selected action poses.
-- The source art remains its own layer.  The only painted layer is this local
-- correction, so all action pose pixels outside the listed coordinates survive.
local root = app.params.root
assert(root and #root > 0)

local dark = Color{r=74,g=85,b=80}
local soft = Color{r=111,g=99,b=93}
local corner = Color{r=127,g=107,b=104}

local mid=Color{r=153,g=128,b=123}
-- Each strip spans every exposed eye pixel, including the far-eye area when it
-- peeks through the fringe.  It does not extend to the larger cheek or hair.
local transitions = {["look1_01"]=true, ["look1_03"]=true, ["look1_07"]=true, ["look1_08"]=true, ["look1_09"]=true, ["look1_12"]=true, ["look1_16"]=true}
local strips={
  ["look1_01"]={52,14,64,19},
  ["look1_03"]={50,14,60,19},
  ["look1_07"]={52,14,64,19},
  ["look1_08"]={52,14,65,19},
  ["look1_09"]={53,14,68,19},
  ["look1_12"]={53,14,70,19},
  ["look1_16"]={52,14,68,19},

  ["look1_02"]={52,14,60,19}, ["look1_04"]={50,14,58,19},
  ["look1_06"]={51,14,59,19}, ["look1_10"]={53,15,68,20},
  ["look1_14"]={52,15,68,20}, ["touch1_15"]={53,15,66,20},
  ["touch1_13"]={56,19,64,24}, ["touch1_08"]={56,18,65,23},
}
local function color_distance(a,b)
  return (a.red-b.red)^2+(a.green-b.green)^2+(a.blue-b.blue)^2
end
local reference={}
local reference_seen={}
for _,path in ipairs({root.."/../protagonist_idle_45_breath_r3/45/01.png",root.."/../protagonist_side_eye_v4/side.png"}) do
  local image=Image{fromFile=path}
  for y=0,image.height-1 do
    for x=0,image.width-1 do
      local c=Color(image:getPixel(x,y))
      if c.alpha==255 then
        local key=c.red..","..c.green..","..c.blue
        if not reference_seen[key] then
          reference_seen[key]=true
          reference[#reference+1]=c
        end
      end
    end
  end
end
local function nearest_reference(c)
  local best,best_distance=reference[1],math.huge
  for _,candidate in ipairs(reference) do
    local candidate_distance=color_distance(c,candidate)
    if candidate_distance<best_distance then best,best_distance=candidate,candidate_distance end
  end
  return best
end
local edits = {
  ["look1_01"]={{55,17,soft},{56,17,dark},{57,17,corner},{56,18,corner},{60,17,soft},{61,17,dark},{62,17,soft},{61,18,corner}},
  ["look1_03"]={{54,16,soft},{55,16,dark},{56,16,soft},{55,17,corner}},
  ["look1_07"]={{55,17,soft},{56,17,dark},{57,17,soft},{56,18,corner},{60,17,corner},{61,17,dark},{62,17,soft},{61,18,corner}},
  ["look1_08"]={{55,17,soft},{56,17,dark},{57,17,soft},{56,18,corner},{61,17,soft},{62,17,dark},{63,17,soft},{62,18,corner}},
  ["look1_09"]={{58,17,soft},{59,17,dark},{60,17,soft},{59,18,corner},{65,16,soft},{66,17,dark},{67,17,corner}},
  ["look1_12"]={{57,17,soft},{58,17,dark},{59,17,soft},{59,18,corner},{62,17,soft},{63,17,dark},{64,17,soft},{63,18,corner},{68,17,soft},{69,17,corner}},
  ["look1_16"]={{56,17,soft},{57,17,dark},{58,17,corner},{57,18,corner},{63,17,soft},{64,17,dark},{65,17,soft},{64,18,corner}},

  ["look1_02"] = {{55,16,soft},{56,16,dark},{57,16,soft},{58,15,soft},{58,16,corner},{56,17,corner},{57,17,corner}},
  ["look1_04"] = {{53,16,soft},{54,16,dark},{55,16,corner},{54,17,corner}},
  ["look1_06"] = {{54,16,soft},{55,16,dark},{56,15,soft},{56,16,soft},{55,17,corner}},
  ["look1_10"] = {
    {61,17,soft}, {62,17,dark}, {63,17,soft},
    {62,18,dark}, {63,18,soft}, {68,17,soft}, {68,18,corner},
  },
  ["look1_14"] = {
    {61,17,soft}, {62,17,dark}, {63,17,soft},
    {62,18,dark}, {63,18,soft}, {68,17,soft}, {68,18,corner},
  },
  ["touch1_15"] = {
    {55,16,soft},{56,16,corner},{57,16,soft},{58,16,corner},
    {56,17,dark},{57,17,soft},{58,17,corner},
    {61,17,soft},{62,17,dark},{63,17,dark},{64,17,soft},
    {61,18,corner},{62,18,corner},{63,18,corner},
  },
  ["touch1_13"] = {{59,21,soft},{60,21,dark},{61,21,soft},{62,21,corner},{61,22,mid},{62,22,mid}},
  ["touch1_08"] = {
    {60,20,soft}, {61,20,dark}, {62,20,dark}, {63,20,soft},
    {61,21,dark}, {62,21,corner},
  },
}

for name, pixels in pairs(edits) do
  if app.params.transitions_only ~= "true" or transitions[name] then
  local sprite = app.open(root .. "/source/" .. name .. "_before.png")
  sprite.layers[1].name = "PixelLab selected action pose"
  local source=sprite.cels[1].image
  local position=sprite.cels[1].position
  local strip=strips[name]
  local palette_layer=sprite:newLayer()
  palette_layer.name="Aseprite full eye-strip reference palette cleanup"
  local palette_pixels=Image(128,128,ColorMode.RGB)
  palette_pixels:clear()
  for y=strip[2],strip[4] do
    for x=strip[1],strip[3] do
      local lx,ly=x-position.x,y-position.y
      if lx>=0 and ly>=0 and lx<source.width and ly<source.height then
        local c=Color(source:getPixel(lx,ly))
        if c.alpha==255 then
          local mapped = nearest_reference(c)
          if transitions[name] and 0.2126*mapped.red + 0.7152*mapped.green + 0.0722*mapped.blue > 194.1174 then
            mapped = Color{r=229,g=188,b=152}
          end
          palette_pixels:drawPixel(x,y,mapped)
        end
      end
    end
  end
  sprite:newCel(palette_layer,1,palette_pixels,Point(0,0))
  if transitions[name] then
    local tones = Image(128,128,ColorMode.RGB)
    tones:clear()
    for y=0,28 do
      for x=32,90 do
        -- The eye-strip layer owns this area. Calibrate the remaining head
        -- against the same approved skin and hair families.
        if x<strip[1] or x>strip[3] or y<strip[2] or y>strip[4] then
          local lx,ly=x-position.x,y-position.y
          if lx>=0 and ly>=0 and lx<source.width and ly<source.height then
            local c=Color(source:getPixel(lx,ly))
            if c.alpha==255 then
              local mapped=nearest_reference(c)
              if 0.2126*mapped.red + 0.7152*mapped.green + 0.0722*mapped.blue > 194.1174 then
                mapped=Color{r=229,g=188,b=152}
              end
              tones:drawPixel(x,y,mapped)
            end
          end
        end
      end
    end
    local layer=sprite:newLayer()
    layer.name="Head tone calibration"
    sprite:newCel(layer,1,tones,Point(0,0))
  elseif name == "look1_10" or name == "look1_14" then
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
end
