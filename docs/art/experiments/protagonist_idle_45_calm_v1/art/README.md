# Calm idle art states

`build_frames.py` derives all 18 state combinations from the approved 45-degree
frame and its approved blink frame. `0_0_0.png` is pixel-identical to `01.png`.
The three breath phases only recolour three or six already-painted gown pixels.
The two fidget states only redraw interior eye pixels for a slow downcast glance.

Every generated frame retains the source alpha channel exactly. The generator
also rejects any colour absent from the approved source palette.
