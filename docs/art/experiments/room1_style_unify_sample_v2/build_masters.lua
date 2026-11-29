local base = app.params["root"]
for _, role in ipairs({"wall", "floor"}) do
  local sprite = app.open(base .. "/raw/" .. role .. ".png")
  sprite.layers[1].name = "PixelLab Pro - original"
  local layer = sprite:newLayer()
  layer.name = "Display palette and local structure"
  sprite:newCel(layer, 1, Image{fromFile=app.params["delta"] .. "/" .. role .. ".png"}, Point(0, 0))
  sprite:saveAs(base .. "/editable/" .. role .. ".aseprite")
  sprite:close()
end
