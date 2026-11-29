local dir = app.params.dir
local base = Image{fromFile=dir .. "/structure.png"}
local sprite = Sprite(base.width, base.height, ColorMode.RGB)
sprite:newCel(sprite.layers[1], 1, base, Point(0, 0))
sprite.layers[1].name = "Clean module structure"
local lens = sprite:newLayer()
lens.name = "Segmented emergency diffuser"
sprite:newCel(lens, 1, Image{fromFile=dir .. "/lens.png"}, Point(0, 0))
sprite:saveAs(app.params.out)
sprite:close()
