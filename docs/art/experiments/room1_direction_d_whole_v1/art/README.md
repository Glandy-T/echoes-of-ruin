# Direction D whole-room art source

`build_clean_modules.py` generates the complete native-grid art set from clean
industrial geometry. It uses no PixelLab generations and does not upload the
local Direction D concept image. The four wall maps and floor are authored at
55 pixels per metre. Pod maps are direct descendants of the accepted P15 v1
native maps, retaining 64 × 127 lid, 127 × 39 side, and 64 × 39 end UV maps.

`final/pods/` contains all sixty `P01`–`P20` role maps. The numbered lid and
end plates are rebuilt on the P15 v1 plate locations with a compact three by
five pixel numeral, while the side map cycles only three restrained highlight
grades. `lamp_segments.json` is the sole light-state source. Its `emergency`
segments must use the matching wall emission rectangles in the bake.

The editable folder contains Aseprite masters for the four walls, floor, door
and the three pod variants. Each wall master has a `Clean module structure`
layer and a `Segmented emergency diffuser` layer. The build script exports each
master and asserts RGB identity with its corresponding `final/wall_*.png`.

The diffuser is y 13–24 in each wall map. Segment cap pixels are dark. Its
core y 14–23 uses linear red-channel values `255 / 77 / 0` for bright, dim and
off. `qa.json` verifies every core texel against `lamp_segments.json`.

The door uses a direct M05-L field of RGB `(161,170,162)` before lighting.
The state-glass recess is the unframed 8 × 4 px dark area `(35..42,45..48)`
in the 77 × 127 native door map. Its Aseprite master export is byte-identical
in RGB to `final/door_front.png`.

`ledger.json` records zero generations. `metrics.json` is generated along with
the files and reports exact native dimensions and palette counts.
