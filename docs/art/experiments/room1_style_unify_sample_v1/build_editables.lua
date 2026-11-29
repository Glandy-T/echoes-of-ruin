local work, out = app.params["work"], app.params["out"]
for _, role in ipairs({"wall", "floor", "lid", "shell_side", "shell_end"}) do
  local raw = Image{fromFile=work .. "/" .. role .. "_raw.png"}
  local sprite = Sprite(raw.width, raw.height, ColorMode.RGB)
  local base = sprite.layers[1]
  base.name = "PixelLab native / game UV"
  sprite:newCel(base, 1, raw, Point(0, 0))
  local finish = sprite:newLayer()
  finish.name = "Palette and cluster finish"
  sprite:newCel(finish, 1, Image{fromFile=work .. "/" .. role .. "_finish.png"}, Point(0, 0))
  if role == "wall" or role == "lid" or role == "shell_end" then
    local detail = sprite:newLayer()
    detail.name = role == "wall" and "Lamp and channel finish" or "15 plate finish"
    sprite:newCel(detail, 1, Image{fromFile=work .. "/" .. role .. "_detail.png"}, Point(0, 0))
  end
  sprite:saveAs(out .. "/" .. role .. ".aseprite")
  sprite:close()
end
