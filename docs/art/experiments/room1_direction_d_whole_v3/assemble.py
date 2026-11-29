"""Make side-by-side plates and a global-palette, frame-timed gameplay GIF."""
from pathlib import Path
import json
from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "evidence"
LUMA = (0.2126, 0.7152, 0.0722)
def rgb(path):
    return Image.open(path).convert("RGB")

def yprime(im):
    return round(sum(a*b for a,b in zip(LUMA,ImageStat.Stat(im).mean)),3)

metrics = {}
for tag in ("center","p12","p17","pass"):
    pair = [rgb(OUT/f"{tag}_{source}.png") for source in ("frozen","v3")]
    assert all(i.size == (1280,720) for i in pair)
    previous = rgb(ROOT.parent/"room1_direction_d_whole_v2"/"evidence"/f"{tag}_d.png")
    pair.insert(1,previous)
    result = Image.new("RGB",(3840,720))
    for index,im in enumerate(pair):
        result.paste(im,(index*1280,0))
    result.save(OUT/f"{tag}_pair.png")
    metrics[tag] = dict(zip(("frozen","v2","v3"),(yprime(im) for im in pair)))

frames = [rgb(p) for p in sorted((OUT/"walk").glob("*.png"))]
assert len(frames)==24
# One shared 256-entry palette avoids independent palette flashes during motion.
palette_sheet=Image.new("RGB",(320*4,180*6))
for i,im in enumerate(frames):
    palette_sheet.paste(im.resize((320,180),Image.Resampling.NEAREST),(320*(i%4),180*(i//4)))
palette=palette_sheet.quantize(colors=256,dither=Image.Dither.NONE)
gif=[frame.quantize(palette=palette,dither=Image.Dither.NONE) for frame in frames]
gif[0].save(OUT/"walk.gif",save_all=True,append_images=gif[1:],duration=100,loop=0,optimize=False,disposal=1)
(OUT/"frame_luma.json").write_text(json.dumps(metrics,indent=2),encoding="utf8")
print(metrics)

soft_pair = Image.new("RGB",(2560,720))
for i,name in enumerate(("center_v3","center_soft")):
    soft_pair.paste(rgb(OUT/f"{name}.png"),(i*1280,0))
soft_pair.save(OUT/"seven_soft.png")


