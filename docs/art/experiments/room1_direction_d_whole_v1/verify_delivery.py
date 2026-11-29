"""Check the complete review package, decoded pixels and source alignment."""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
def read(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8-sig"))
def pixels(path):
    return Image.open(path).convert("RGB").tobytes()
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

capture=read("evidence/capture.json")
assert all(capture["checks"][k] for k in ["U_to_frozen","U_to_direction","V_to_soft","V_to_seven","center_frozen_restored","p12_frozen_restored","p17_frozen_restored","pass_frozen_restored","static_receivers_exact_during_walk","whole_room_static_with_actor_at_opposite_ends"])
assert capture["checks"]["pod_count"] == 20
assert capture["checks"]["p12_p12_pose"] > .99 and capture["checks"]["center_p12_pose"] < .01
assert capture["checks"]["p12_shell_pose"] > .99
for tag in ["center","p12","p17","pass"]:
    pair=Image.open(ROOT/f"evidence/{tag}_pair.png").convert("RGB")
    for i,mode in enumerate(["frozen","d"]):
        assert pair.crop((i*1280,0,(i+1)*1280,720)).tobytes()==pixels(ROOT/f"evidence/{tag}_{mode}.png")
walk=capture["walk"]
assert len(walk)==24 and walk[-1]["light"]<walk[0]["light"]-.015
assert abs(abs(walk[-1]["x"]-walk[0]["x"])-1.1*2.3)<.02
gif=Image.open(ROOT/"evidence/walk.gif")
assert gif.n_frames==24 and gif.size==(1280,720)
assert sum((gif.seek(i) or gif.info["duration"]) for i in range(gif.n_frames))==2400
art=ROOT/"art/final"
for role in ("shell_side","shell_end","lid"):
    assert pixels(art/f"pods/P15_{role}.png")==pixels(ROOT.parent/f"room1_style_unify_sample_v1/final/{role}.png")
for role in ["lid","shell_end"]:
    assert len({pixels(p) for p in (art/"pods").glob(f"*_{role}.png")})==20
manifest=read("bake/lamp_segments.json")
states={(s["wall"],s["segment"]):s for s in read("art/lamp_segments.json")["segments"]}
for lamp in manifest["segments"]:
    s=states[lamp["wall"],lamp["index"]]
    assert s["physical_bounds_m"]==[lamp["from"],lamp["to"]]
    assert abs(s["radiance_scale"]-lamp["power"]/manifest["base_emission_strength"])<.00001
assert len(states)==len(manifest["segments"])
bake=read("bake/bake_check.json")
assert not bake["failures"]
assert len(list((ROOT/"bake/lighting").glob("*.exr")))==50
print("Passed: room views, U/V, light receivers, two poses, walk, unique IDs, emitter alignment, bake QA.")

