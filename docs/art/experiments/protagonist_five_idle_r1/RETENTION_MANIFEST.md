# Approved protagonist source-master retention

This is the minimum editable-source inventory retained after the production
cleanup. Files listed here are the approved PNGs or their corresponding
Aseprite masters; it is not a new art revision.

| Use | Approved PNG | Editable master | Status |
| --- | --- | --- | --- |
| 0 degree front | `../protagonist_front_eyes_r1/final_0.png` | `../protagonist_front_eyes_r1/final_0.aseprite` | Rebuilt losslessly from the final PNG; one editable layer, one-frame tag. |
| 45 degree idle | `../protagonist_five_idle_eyes_r3/final_45.png` | `../protagonist_five_idle_eyes_r3/final_45.aseprite` | Existing approved eye-revision master. |
| 90 degree idle | `../protagonist_five_idle_eyes_r3/final_90.png` | `../protagonist_five_idle_eyes_r3/final_90.aseprite` | Existing approved eye-revision master. |
| 135 degree idle | `final_135.png` | `final_135.aseprite` | Existing approved five-direction master. |
| 180 degree idle | `final_180.png` | `final_180.aseprite` | Existing approved five-direction master. |
| 90 degree walk | `../protagonist_walk_side_r3/cycle12/arm_fix/pass_fix/frames/01.png` through `12.png` | `../protagonist_walk_side_r3/walk_side_final.aseprite` | Rebuilt losslessly as one editable 12-frame tagged timeline, 1080 ms. |
| 90 degree run | `../protagonist_run_side_r1/run8_skeleton_rotated/arm_visibility/depth_only/frames/01.png` through `08.png` | `../protagonist_run_side_r1/run_side_final.aseprite` | Rebuilt losslessly as one editable 8-frame tagged timeline, 634 ms. |

The generated walk/run/front masters were made because no matching current
editable master existed locally. Their verifier reports prove every compressed
cel's RGBA bytes are identical to its approved PNG input:

- `../protagonist_walk_side_r3/walk_side_final_master_verification.json`
- `../protagonist_run_side_r1/run_side_final_master_verification.json`
- `../protagonist_front_eyes_r1/final_0_master_verification.json`

`../protagonist_walk_side_r3/package_final_timeline.py` is the small lossless
repackager. It changes no pixel values and preserves the source PNGs.
