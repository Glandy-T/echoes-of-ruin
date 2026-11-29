"""Read back Godot renders, projected pixels, tracking and occlusion probes."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageChops, ImageDraw

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"evidence"
V2=ROOT.parent/"room1_direction_d_whole_v2"
def load(path):
    return np.asarray(Image.open(path).convert("RGB"))

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def mask(a,b):
    return np.max(np.abs(a.astype(int)-b.astype(int)),axis=-1)>2

def extent(a):
    y,x=np.where(a)
    return [int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)]

def block_error(a):
    return float(np.any(a!=np.repeat(np.repeat(a[::2,::2],2,axis=0),2,axis=1),axis=2).mean())

def run():
    report={}
    capture=read(OUT/"capture.json")
    assert all(capture["checks"].values()),capture["checks"]
    output=load(OUT/"center_v3.png")
    assert output.shape==(720,1280,3)
    report["center_nonuniform_2x2_fraction"]=block_error(output)
    assert report["center_nonuniform_2x2_fraction"]<.002,report
    silhouette=mask(output,load(OUT/"qa/center_no_actor.png"))
    box=extent(silhouette)
    report["hero_body_bbox_px"]=box
    report["hero_height_at_360"]=(box[3]-box[1])/2
    assert 121<=report["hero_height_at_360"]<=127,report
    report["frozen_pixel_matches"]={}
    for tag in ("center","p12","p17","pass"):
        frozen=load(OUT/f"{tag}_frozen.png")
        previous=load(V2/"evidence"/f"{tag}_frozen.png")
        report["frozen_pixel_matches"][tag]=bool(np.array_equal(frozen,previous))
        triple=load(OUT/f"{tag}_pair.png")
        assert np.array_equal(triple[:,:1280],frozen)
        assert np.array_equal(triple[:,1280:2560],load(V2/"evidence"/f"{tag}_d.png"))
        assert np.array_equal(triple[:,2560:],load(OUT/f"{tag}_v3.png"))
    report["occlusion"]={}
    sheet=Image.new("RGB",(3*220,2*298),(20,29,33))
    for i in range(6):
        pod=f"P{i+5:02}"
        imgs={p:load(OUT/"occlusion"/f"{pod}_{p}.png") for p in ("both","pod","actor","empty")}
        full=mask(imgs["actor"],imgs["empty"])
        visible=mask(imgs["both"],imgs["pod"])
        missing=full & ~visible
        box=extent(full)
        report["occlusion"][pod]={"full":int(full.sum()),"visible":int(visible.sum()),"occluded":int(missing.sum())}
        assert visible.sum()>100 and missing.sum()>100,(pod,report["occlusion"])
        clip=Image.fromarray(imgs["both"]).crop((box[0]-55,box[1]-8,box[0]+165,box[1]+270))
        x=i%3*220;y=i//3*298
        sheet.paste(clip,(x,y))
        ImageDraw.Draw(sheet).text((x+5,y+277),pod,fill="white")
    sheet.save(OUT/"occlusion.png")
    walk=capture["walk"]
    assert len(walk)==24 and abs(abs(walk[-1]["x"]-walk[0]["x"])-2.53)<.03
    assert abs(walk[-1]["camera_x"]-walk[0]["camera_x"])>1.5
    gif=Image.open(OUT/"walk.gif")
    assert gif.n_frames==24 and sum((gif.seek(i) or gif.info["duration"]) for i in range(24))==2400
    # Track a flat patch of rear wall using its real projected world coordinate.
    # Integer translation compensates horizontal camera motion at the wall depth.
    patches=[]
    for index,step in enumerate(walk):
        raw=load(OUT/"walk"/f"{index:03}.png")
        x,y=(round(step[k]) for k in ("wall_x","wall_y"))
        patch=raw[::2,::2][y-6:y+7,x-30:x+31]
        assert patch.shape==(13,61,3),(x,y)
        patches.append(patch.astype(int))
    report["tracked_wall_luma_abs_mean_rgb_delta_per_10hz_frame"]=round(float(np.abs(np.diff(np.stack(patches),axis=0)).mean()),4)
    report["static_receivers_exact"]=capture["checks"]["static_receivers_exact"]
    report["v2_irradiance_checked"]=0
    for row in read(V2/"bake/bake_check.json")["images"]:
        for suffix,key in (("_raw","raw_sha256"),("","final_sha256")):
            p=V2/"bake/lighting"/(row["name"]+suffix+".exr")
            assert hashlib.sha256(p.read_bytes()).hexdigest()==row[key]
            report["v2_irradiance_checked"]+=1
    assert report["v2_irradiance_checked"]==50
    (OUT/"verification.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=1))

if __name__=="__main__":
    run()
