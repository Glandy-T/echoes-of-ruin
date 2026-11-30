local root, scratch, pose = app.params.root, app.params.scratch, app.params.pose
assert(root and scratch and pose)
local master = root .. "/editable/" .. pose .. ".aseprite"
local sprite
if app.fs.isFile(master) then
  sprite = app.open(master)
else
  sprite = app.open(root .. "/face_before/" .. pose .. ".png")
  sprite.layers[1].name = "Native pose with locked body"
end
for _, pass in ipairs({
  { name="Facial cleanup - eye color", source="eyes" },
  { name="Facial cleanup - mouth marks", source="mouth" },
  { name="Rightward glance - cheek and eye transition", source="turn" }
}) do
  for _, layer in ipairs(sprite.layers) do
    if layer.name == pass.name then
      sprite:deleteLayer(layer)
      break
    end
  end
  local pixels = Image{fromFile=scratch .. "/" .. pose .. "_" .. pass.source .. ".png"}
  if not pixels:isEmpty() then
    local layer = sprite:newLayer()
    layer.name = pass.name
    sprite:newCel(layer, 1, pixels, Point(0,0))
  end
end
sprite:saveAs(master)
sprite:saveCopyAs(root .. "/refined/" .. pose .. ".png")
sprite:close()
