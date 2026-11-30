# A / look / touch selection QA

- **A:** uses three distinct raw cloth-rest states (A1-01, A1-03, A2-02) after the approved base. The loop returns directly to its first base frame rather than holding a duplicate base at the end. Head, hanging arms, hem, legs and feet are restored from the accepted still so the retained movement is quiet upper-garment settling; the A1-03 raw slit cannot open.
- **Look:** preserves raw head-turn poses only above the original neckline; shoulder tops, body, arms and feet remain the accepted still. The longest hold is at `look1_06` so the glance reads at 1x rather than becoming a blink.
- **Touch:** reverses the clean native late-return poses (`touch1_15` then `touch1_13`) to raise the hand, holds `touch1_08`, and returns along the same native poses. The unstable early kick frame is not used; fixed feet are copied from the accepted still.
- **Safety checks:** the A loop starts and closes on `polished_AT/base.png`; look/touch both explicitly begin and end on it. The script only copies exact source rectangles; no resampling is used except 3x nearest-neighbour QA sheets. Locked-region seams were inspected in the 3x sheets: head-to-neck is a stable handoff at y=29, arms remain continuous with their original sleeves, and the A hem/leg line stays identical to base. `selected.json` is not read or written.

See `qa_AT/A_selected_3x.png`, `look_selected_3x.png`, and `touch_selected_3x.png`.
