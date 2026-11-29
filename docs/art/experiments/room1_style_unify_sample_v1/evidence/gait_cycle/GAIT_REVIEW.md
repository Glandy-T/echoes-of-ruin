# 90° walk contact review

`walk_contact_sheet_3x.png` is a genuine normal-renderer Godot capture of all
12 distinct source frames in `room1_style_unify_sample_v1.tscn`, with the
style sample enabled and the player walking left at 1.1 m/s across its sampled
floor region. It is a nearest-neighbour 3× crop only; it does not alter or
reposition the character art.

The primary full-weight contact anchors in frames 01–05 change by 3, 8, 8,
and 3 source pixels. With the actually rendered Sprite3D pixel size of
0.011310484 m, the body advances 8.75294 source pixels per animation frame.
The middle two transitions therefore have only -0.75294 px of residual motion;
the -5.75294 px at each end is a visible toe-roll / contact-transition, not a
stable flat-foot interval.

No distance-phase remap was applied. It could not remove the endpoint roll
without changing the approved source poses, and changing cadence only to hide
the middle sub-pixel residual would break the fixed 12-frame, 1.188 m / 1.080 s
walk specification. The runtime test measured one phase cycle as 1.191661 m
(+0.003661 m, within one physics tick). This is evidence of no accumulated
phase drift, not a claim of zero visible shoe motion. Normal-playback aesthetic
acceptance remains a user review item.
