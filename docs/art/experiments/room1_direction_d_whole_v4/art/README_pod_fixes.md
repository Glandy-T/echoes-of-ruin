# Direction D v4 pod corrections

`build_v4_pod_fixes.py` writes only the v4 override files. Missing paths must
continue to resolve to the v3 family.

- `P12/P16/P18_shell_end.png`: their v3 source plate cells were dark
  RGB `(13,25,41)` while the approved neighbouring P14/P15/P17 cells were
  light RGB `(164,182,189)`. The script redraws just the nameplate and its
  two-digit dark glyph.
- `P12_lid_interior.png`: retains the existing 54x108 layout, but reduces
  incidental micro-colours to a dither-free palette capped at 12 colours for the current 37px/m
  clean armour language.

The blue/cyan bevel stipple is not encoded in these colour maps. It was caused
by the v3 pod shader's UV0 cell-centre offset being projected across narrow
UV2 lightmap chart boundaries. The v4 pod shader samples the owning UV2 chart
without that cross-chart displacement.
