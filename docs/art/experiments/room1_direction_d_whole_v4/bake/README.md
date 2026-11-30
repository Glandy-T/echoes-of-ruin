# Room 1 Direction D v4 bake

The final Blender file opens without linked libraries or external images. The
25 denoised EXRs used by F5 are under `assets/art/room1_v4/bake/lighting/`.
To rerun the original bake instructions below, use the repository snapshot
`f6e6f27b`, which contains the earlier helpers and the original raw EXRs.

`lamp_segments.json` is the single continuous-light contract used by the
runtime (`runtime/review.gd`), four emission maps and Blender's four cove
emitters.  It is sampled every 0.25m, never reaches zero and only has two
wide shallow dim basins.  The door and P12 positions remain smooth normal
brightness; the curve has no periodic term or segment boundary step.

`bake_direction_d_v4.py` wraps the proven v2 receiver/UV2 pipeline, changing
only the v4 art root and lamp profile.  Its `lighting/` directory receives
the complete raw and denoised EXR pairs.  Those filenames retain v2's mapping
contract and are therefore compatible with the same UV2 layouts.

Run in order:

```powershell
& blender.exe --background --python build_lamp_profile_v4.py
& blender.exe --background --python build_emission_maps_v4.py
& blender.exe --background --python bake_direction_d_v4.py
& blender.exe --background --python check_direction_d_v4.py
```
