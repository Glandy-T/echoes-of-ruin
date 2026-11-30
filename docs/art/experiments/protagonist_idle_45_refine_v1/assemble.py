"""Assemble the native Godot captures with a fixed palette and nearest integer scaling."""
from pathlib import Path

import json
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent
RAW = ROOT.parents[3] / ".delivery_uploads" / ROOT.name

def rgb(name):
    with Image.open(RAW / (name + ".png")) as im:
        assert im.size == (640,360)
        return np.asarray(im.convert("RGB"))

def feet():
    out = Image.new("RGB",(2*336,184), "#152024")
    draw = ImageDraw.Draw(out)
    reference = rgb("foot_no_shadow")
    report = {}
    for i,name in enumerate(("before","after")):
        a = rgb("foot_" + name)
        changed = np.any(a != reference, axis=2)
        y,x = np.where(changed)
        assert len(y) and x.min()>=290 and x.max()<350 and y.min()>225 and y.max()<260
        report[name]={}
        for side,mask in (("left",x<315),("right",x>=315)):
            report[name][side]={"visible_shadow_pixels":int(mask.sum()),"rows":[int(y[mask].min()),int(y[mask].max())]}
        # Native 640 view → normal game presentation 2x → requested detail 2x.
        crop = Image.fromarray(a).crop((272,220,356,260)).resize((336,160),Image.Resampling.NEAREST)
        out.paste(crop,(i*336,24))
        draw.text((i*336+12,5),name.upper(),fill="white")
    out.save(ROOT/"feet_2x.png")
    return report

def gait_review():
    labels = ["standing"] + [f"walk_check_{i:02}" for i in range(12)] + [f"run_check_{i:02}" for i in range(8)]
    counts = {}
    for label in labels:
        mask = (rgb(label+"_mask_on") != rgb(label+"_mask_off")).any(axis=2)
        pixels = set(zip(*np.where(mask)))
        assert pixels, label
        size = len(pixels)
        todo = [pixels.pop()]
        while todo:
            y,x = todo.pop()
            for point in ((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
                if point in pixels:
                    pixels.remove(point)
                    todo.append(point)
        assert not pixels, f"Split shadow: {label}"
        counts[label] = size
    sheet = Image.new("RGB",(3*336,2*184),"#152024")
    draw = ImageDraw.Draw(sheet)
    for i,index in enumerate((0,3,6)):
        for j,version in enumerate(("before","after")):
            capture = Image.fromarray(rgb(f"walk_{index:02}_{version}"))
            crop = capture.crop((272,220,356,260)).resize((336,160),Image.Resampling.NEAREST)
            sheet.paste(crop,(i*336,j*184+24))
            draw.text((i*336+12,j*184+5),f"WALK {index+1:02}   {version.upper()}",fill="white")
    sheet.save(ROOT/"walking_2x.png")
    return counts

def swatches(pixels, slots):
    colors, counts = np.unique(pixels.reshape(-1,3),axis=0,return_counts=True)
    samples = np.repeat(colors, np.maximum(1,np.sqrt(counts).astype(int)),axis=0)
    swatch = Image.fromarray(samples.reshape(1,-1,3)).quantize(colors=slots)
    return list(map(tuple,np.array(swatch.getpalette(),dtype=np.uint8).reshape(-1,3)))

def main():
    take=json.loads((ROOT/"capture.json").read_text())
    poses=take["poses"]
    states={}
    timeline=[]
    durations=[]
    for i,pose in enumerate(poses):
        frame=rgb(f"idle_{i:03}")
        if pose not in states:
            states[pose]=frame
        else:
            assert np.array_equal(states[pose],frame), pose
        if timeline and timeline[-1]==pose:
            durations[-1]+=50
        else:
            timeline.append(pose)
            durations.append(50)
    base=next(iter(states.values()))
    face=np.concatenate([a[134:152,304:335].reshape(-1,3) for a in states.values()])
    actor=np.concatenate([a[120:251,290:344].reshape(-1,3) for a in states.values()])
    palette=list(dict.fromkeys(swatches(face,100)+swatches(base,105)+swatches(actor,48)))
    pal=np.asarray(palette,dtype=np.int32)
    def pack(a):
        a=a.astype(np.uint32)
        return a[:,:,0]*65536+a[:,:,1]*256+a[:,:,2]
    keys=np.unique(np.concatenate([pack(a[120:251,290:344]).ravel() for a in states.values()]+[pack(base).ravel()]))
    colors=np.column_stack((keys>>16,(keys>>8)&255,keys&255)).astype(np.int32)
    lut=np.zeros(1<<24,dtype=np.uint8)
    lut[keys]=((colors[:,None,:]-pal)**2).sum(2).argmin(1)
    cache={}
    for pose,a in states.items():
        index=Image.frombytes("P", (a.shape[1],a.shape[0]), lut[pack(a)].tobytes())
        # Install the same RGB palette on every frame, including the blink.
        index.putpalette(pal.astype(np.uint8).ravel().tolist())
        cache[pose]=index.resize((1280,720),Image.Resampling.NEAREST)
    images=[cache[p] for p in timeline]
    dest=ROOT/"idle_1x.gif"
    images[0].save(dest,save_all=True,append_images=images[1:],duration=durations,loop=0,optimize=False,disposal=1)
    im=Image.open(dest)
    tick=0
    max_err=0
    for i in range(im.n_frames):
        im.seek(i)
        decoded=np.asarray(im.convert("RGB"))[::2,::2].astype(int)
        orig=states[poses[tick]]
        max_err=max(max_err,int(np.abs(decoded[134:152,304:335]-orig[134:152,304:335]).max()))
        tick+=im.info["duration"]//50
    assert tick==len(poses)==400 and im.size==(1280,720)
    assert any("#blink" in p for p in poses) and all(any(s in p for p in poses) for s in ("look1_","touch1_"))
    assert all(3.4*.88 <= s <= 3.4*1.12 for s in take["cycles_s"])
    (ROOT/"verification.json").write_text(json.dumps(dict(foot=feet(),one_component_pixels=gait_review(),duration_s=tick/20,distinct_states=len(states),max_face_channel_error=max_err),indent=2))

if __name__=="__main__":
    main()
