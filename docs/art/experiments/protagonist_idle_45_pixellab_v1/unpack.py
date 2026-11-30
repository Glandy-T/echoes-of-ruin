"""Extract whole native frames; coordinates and RGBA values are unchanged."""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
SOURCE=ROOT.parent/"protagonist_idle_45_breath_r3/45/01.png"
def rgba(path):
    return np.array(Image.open(path).convert("RGBA"))
def bounds(mask):
    y,x=np.where(mask)
    return [int(x.min()),int(y.min()),int(x.max()),int(y.max())] if x.size else []
def unpack(path):
    sheet=rgba(path)
    h,w=sheet.shape[:2]
    assert h%128==0 and w%128==0
    base=rgba(SOURCE)
    out=ROOT/"frames"/path.stem
    out.mkdir(parents=True,exist_ok=True)
    metrics={}
    for y in range(0,h,128):
        for x in range(0,w,128):
            full=sheet[y:y+128,x:x+128]
            solid=full[:,:,3]>127
            if not solid.any():continue
            tag=f"{len(metrics):02}"
            Image.fromarray(full).save(out/(tag+".png"))
            diff=((full!=base).any(2)) & (solid|(base[:,:,3]>127))
            metrics[tag]={"body":bounds(solid),"feet":bounds(solid[115:]),"arms_y68_73":bounds(solid[68:74]),"foot_pixels_changed":int(diff[115:].sum()),"head_pixels_changed":int(diff[:26].sum())}
    (out/"metrics.json").write_text(json.dumps(metrics,indent=2))
    print(path.stem,len(metrics),[(k,v["body"],v["foot_pixels_changed"],v["head_pixels_changed"]) for k,v in metrics.items()])
if __name__=="__main__":
    for arg in sys.argv[1:]:unpack(ROOT/"raw"/(arg+".png"))
