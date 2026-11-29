# Direction D v3 native art

The v3 family uses 37 native pixels per metre. The long walls are 762×126,
the short walls 337×126 and the floor 762×337. Pod lid, side and end maps are
43×85, 85×26 and 43×26. All lighting EXRs remain v2's existing files.

`build_v3_art.py` is the editable source. It performs nearest-neighbour
reduction, replaces only near-black outline ink with RGB `(20,29,33)`, adds
seam-attached structural wear and redraws each two-digit pod ID on the
original reduced nameplate cells. It does not
call PixelLab or upload the local reference. `editable/` contains Aseprite
masters for the surface maps and `layers/` retains the structure/age layers.
