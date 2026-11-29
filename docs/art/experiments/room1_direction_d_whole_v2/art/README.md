# Direction D v2 whole-room art source

`build_clean_modules.py` generates the complete native-grid art set from clean
industrial geometry plus restrained low-frequency structural age. It uses no PixelLab generations and does not upload the
local Direction D concept image. The four wall maps and floor are authored at
55 pixels per metre. Pod maps are direct descendants of the accepted P15 v1
native maps, retaining 64 × 127 lid, 127 × 39 side, and 64 × 39 end UV maps.

`final/pods/` contains all sixty `P01`–`P20` role maps. The numbered lid and
end plates are rebuilt on the P15 v1 plate locations with a compact three by
five pixel numeral, while the side map cycles only three restrained highlight
grades. Existing 19-pod runtime bindings may fall back to this approved v1
family. P12 additionally receives dedicated 55px/m active-lid maps:
`P12_lid_interior.png` (80 × 160) and the 108 × 54 backing, window-frame,
and window-seal maps. Mattress and basin material slots are deliberately not
changed.

The whole P12 moving cover uses four dedicated slots. `P12_lid_interior.png`
binds `PodLidInterior` / `POD_V8_interior`; `P12_lid_backing.png`,
`P12_lid_window_frame.png`, and `P12_lid_window_seal.png` bind respectively
to `PodLidBacking`, `PodWindowFrame`, and `PodWindowSeal`, all with
`POD_V8_section`. This avoids the old shared section map on the entire moving
cover while leaving the fixed chamber materials alone.

The editable folder contains Aseprite masters for the four walls, floor, door,
the P12 active-lid maps, and the three pod variants. Wall masters have `Clean
module structure`, `Structural age clusters`, and `Segmented emergency diffuser`
layers. Floor and door masters keep their age as a separate layer. The build
script exports every authored master and asserts RGB identity with its final PNG.

The diffuser is y 13–24 in each wall map, with no black segment cells. Its
core y 14–23 samples the continuous clockwise perimeter curve recorded in
`lamp_profile.json`. The red-channel mask uses the same curve as the physical
Blender emitters. `qa.json` verifies every core texel across all four walls.

Age is structural and low frequency only: it is seam/top-edge-fed stair-step
condensation or coating loss, kickplate abrasion blocks, door-bottom powder
loss, and sparse dark passage scratches/chipped floor-seam corners. It is
recorded in `layers/*/age.png`; `qa.json` reports age-pixel counts and actual
RGB differences from v1 for every wall, floor, and door. No stochastic dots,
mould-like marks, or free-form stains are generated.

The door uses a direct M05-L field of RGB `(161,170,162)` before lighting.
The state-glass recess is the unframed 8 × 4 px dark area `(35..42,45..48)`
in the 77 × 127 native door map. Its Aseprite master export is byte-identical
in RGB to `final/door_front.png`.

`ledger.json` records zero generations. `metrics.json` is generated along with
the files and reports exact native dimensions and palette counts.
