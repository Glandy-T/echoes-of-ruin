"""Create PixelLab structure guides from approved, local Room 1 v4 evidence.

These guides carry composition and hardware only.  They intentionally contain no
final UI typography; PixelLab redraw plus Aseprite finishing owns the final art.
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "input"
OUT.mkdir(parents=True, exist_ok=True)

RESAMPLE = Image.Resampling.NEAREST


def crop_resize(source: Path, box: tuple[int, int, int, int], dest: str) -> Image.Image:
    image = Image.open(source).convert("RGBA").crop(box)
    image = image.resize((320, 210), RESAMPLE)
    image.save(OUT / dest)
    return image


# Accepted v4 technical-camera evidence: same pod endpoint geometry, shown once
# under P12's normal blue display and once under P17's red-alert state.
P12 = ROOT.parent / "room1_direction_d_whole_v4" / "evidence" / "details" / "P12_v4.png"
P17 = ROOT.parent / "room1_direction_d_whole_v4" / "evidence" / "details" / "P17_v4.png"

# These boxes centre the pod's recessed status-display housing; resizing is only
# for generator input composition, never a runtime texture transform.
crop_resize(P12, (260, 250, 900, 670), "pod_p12_panel.png")
crop_resize(P17, (260, 250, 900, 670), "pod_p17_panel.png")

# Glass guides deliberately retain the approved pod silhouette but neutralise the
# current screen text; generation is asked to turn this opening into frosted glass.
for source, name, tint in ((P17, "pod_p17_glass.png", (72, 22, 25, 96)), (P12, "pod_dark_glass.png", (3, 7, 9, 144))):
    guide = crop_resize(source, (170, 150, 1110, 700), name)
    overlay = Image.new("RGBA", guide.size, tint)
    guide = Image.alpha_composite(guide, overlay)
    guide.save(OUT / name)

# A powered-down panel guide uses the exact accepted P12 casing and a blank,
# near-black recessed display.  No text is baked in, so PixelLab may preserve the
# form without hallucinating status copy.
dark = Image.open(OUT / "pod_p12_panel.png").convert("RGBA")
draw = ImageDraw.Draw(dark)
draw.rounded_rectangle((82, 77, 240, 138), radius=2, fill=(5, 11, 13, 255), outline=(20, 33, 37, 255), width=2)
dark.save(OUT / "pod_dark_panel.png")

# Current approved 0-degree sprite, head-and-shoulders crop.  It is enlarged only
# with nearest-neighbour sampling and remains an input guide, not the final portrait.
SPRITE = Path("assets/art/protagonist/static/0.png")
portrait = Image.open(SPRITE).convert("RGBA").crop((30, 0, 98, 68)).resize((72, 72), RESAMPLE)
portrait.save(OUT / "portrait.png")
