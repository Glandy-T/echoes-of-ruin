"""Check full-size comparisons, exact static receivers and working light range."""
from pathlib import Path
import json
from PIL import Image, ImageChops, ImageStat

root = Path(__file__).resolve().parent
out = root / "evidence"
previous = root.parent / "room1_direction_d_whole_v1" / "evidence"
def rgb(path):
    return Image.open(path).convert("RGB")

def same(a,b):
    return a.size == b.size and not ImageChops.difference(a,b).getbbox()

capture=json.loads((out/"capture.json").read_text())
checks=capture["checks"]
for tag in ("center","p12","p17","pass"):
    assert checks[tag+"_frozen_restored"]
    result=rgb(out/(tag+"_pair.png"))
    assert result.size==(3840,720)
    for i,path in enumerate((out/(tag+"_frozen.png"),previous/(tag+"_d.png"),out/(tag+"_d.png"))):
        assert same(result.crop((1280*i,0,1280*(i+1),720)),rgb(path))
for key in ("U_to_frozen","U_to_direction","V_to_soft","V_to_seven","static_receivers_exact_during_walk","whole_room_static_with_actor_at_opposite_ends"):
    assert checks[key],key
assert checks["center_p12_pose"]<.01 and checks["p12_p12_pose"]>.99
assert checks["moving_cover_maps"]==4 and checks["pod_count"]==20
assert not same(rgb(out/"center_soft.png"),rgb(out/"center_d.png"))
walk=capture["walk"]
values=[p["light"] for p in walk]
assert len(values)==24 and max(values)-min(values)>.005 and values[0]>values[-1]
assert abs(abs(walk[0]["x"]-walk[-1]["x"])-2.3*1.1)<.02
gif=Image.open(out/"walk.gif")
assert gif.n_frames==24 and gif.size==(1280,720)
assert sum((gif.seek(i) or gif.info["duration"]) for i in range(24))==2400
assert len(list((root/"bake/lighting").glob("*.exr")))==50
assert not json.loads((root/"bake/bake_check.json").read_text(encoding="utf-8-sig"))["failures"]
# Use the actual sprite silhouette and a common crop for both versions.
center=rgb(out/"center_d.png")
diff=ImageChops.difference(center,rgb(out/"qa/center_no_sprite.png"))
bounds=diff.getbbox()
assert bounds and bounds[2]-bounds[0]<130 and 80<=bounds[3]-bounds[1]<=300,bounds
x1,y1,x2,y2=bounds
head=(x1,y1,x2,y1+round((y2-y1)*.22))
mask=diff.crop(head).convert("L").point(lambda v:255 if v>1 else 0)
assert mask.getbbox()
means={}
head_detail=Image.new("RGB",((x2-x1+8)*8,(head[3]-y1+8)*4))
for i,(label,file) in enumerate((("v1",previous/"center_d.png"),("v2",out/"center_d.png"))):
    frame=rgb(file)
    means[label]=round(ImageStat.Stat(frame.crop(head).convert("L"),mask=mask).mean[0],2)
    area=frame.crop((x1-4,y1-4,x2+4,head[3]+4))
    head_detail.paste(area.resize((area.width*4,area.height*4),Image.Resampling.NEAREST),(i*area.width*4,0))
head_detail.save(out/"head_compare.png")
assert means["v2"]>means["v1"],means
report=dict(head_region=head,head_masked_luma=means,walk_light_first=values[0],walk_light_last=values[-1],walk_largest_step=max(abs(a-b) for a,b in zip(values,values[1:])),all_static_pixels_exact=True)
(out/"readback.json").write_text(json.dumps(report,indent=2))
print(report)

# Independent audit against v1 decoded albedos and physical wall orientation.
import importlib.util
import numpy as np
spec=importlib.util.spec_from_file_location("profile",root/"bake/build_lamp_profile.py")
profile=importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)
old_art=previous.parent/"art/final"
art=root/"art/final"
panels={}
emission={}
for wall in ("rear","right","front","left"):
    name="wall_"+wall
    new=np.asarray(rgb(art/(name+".png")))
    old=np.asarray(rgb(old_art/(name+".png")))
    diff=np.any(new!=old,axis=2)
    assert np.count_nonzero(diff[32:165])>0 and np.count_nonzero(diff[175:])>0,wall
    clean=[]
    for left in range(0,new.shape[1],176):
        span=min(176,new.shape[1]-left)
        # Measure the interior of every panel, including the final short panel.
        band=diff[39:163,left+int(.1*span):left+max(int(.9*span),1)]
        clean.append(float(1.-band.mean()))
    assert min(clean)>=.70
    panels[wall]=dict(min_clean_interior=min(clean),changed_wall_body_texels=int(diff[32:165].sum()))
    mask=np.asarray(rgb(art/(name+"_emission.png")))[19,:,0].astype(int)
    t=np.linspace(0.,1.,len(mask))
    L,S=profile.LONG,profile.SHORT
    coords={"rear":t*L,"front":L+S+(1-t)*L,"right":L+(1-t)*S,"left":2*L+S+t*S}[wall]
    expected=np.array([round(255*profile.residual_scale(x)) for x in coords])
    error=int(np.abs(mask-expected).max())
    assert error<=2,(wall,error)
    assert mask.min()>0 and abs(np.diff(mask)).max()<=2
    emission[wall]=dict(min=int(mask.min()),max=int(mask.max()),profile_error=error)
for key in ("floor","door_front"):
    a=np.asarray(rgb(art/(key+".png")))
    b=np.asarray(rgb(old_art/(key+".png")))
    assert np.any(a!=b) and np.any(a[-15:]!=b[-15:]),key
report["wall_body"]=panels
report["lens"]=emission
(out/"readback.json").write_text(json.dumps(report,indent=2))

# Reject stale EXRs generated before the last edits to wall, floor or door art.
import hashlib
manifest=json.loads((root/"bake/bake_manifest.json").read_text(encoding="utf-8-sig"))
repo=root.parents[3]
for name,hash_value in manifest["art_inputs"].items():
    assert hashlib.sha256((repo/name).read_bytes()).hexdigest()==hash_value,name
for endpoint in manifest["endpoints"].values():
    assert all(job["reused"] is False for job in endpoint["jobs"]), "Unexpected cached irradiance"
