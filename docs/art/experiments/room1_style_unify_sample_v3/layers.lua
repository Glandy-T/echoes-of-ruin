local dir = app.params.dir
local base = Image{fromFile=dir .. "/0.png"}
local canvas = Sprite(base.width, base.height, ColorMode.RGB)
canvas:newCel(canvas.layers[1], 1, base, Point(0, 0))
local i = 0
for name in string.gmatch(app.params.layers, "[^|]+") do
  if i == 0 then
    canvas.layers[1].name = name
  else
    local layer = canvas:newLayer()
    layer.name = name
    canvas:newCel(layer, 1, Image{fromFile=dir .. "/" .. i .. ".png"}, Point(0, 0))
  end
  i = i + 1
end
canvas:saveAs(app.params.out)
canvas:close()

