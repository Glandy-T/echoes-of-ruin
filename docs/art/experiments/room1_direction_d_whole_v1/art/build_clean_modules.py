"""Native-grid clean Room 1 material authoring for direction D.

This is intentionally geometric. It does not synthesize stains, noise, or
PixelLab output. Existing UV extents and numbered end plates are retained.
"""
from pathlib import Path
import json
import subprocess
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
FINAL = ROOT / "final"
SOURCE = Path("assets/art")

WALL = [(187,196,190),(198,207,200),(159,176,174),(116,139,141),(69,91,94),(216,225,217)]
FLOOR = [(49,68,77),(51,70,79),(54,73,82),(36,52,60),(57,76,85)]
POD = [(35,51,59),(67,87,92),(113,132,132),(164,181,174),(201,211,199),(15,25,30)]
DOOR = [(31,48,53),(49,70,74),(76,98,98),(111,130,124),(26,38,43),(151,173,164)]

# Shared production contract. Coordinates are measured along the physical lamp
# run, beginning after the 20.5cm end return. Front/rear use x, side walls use
# -z. The deliberately centred short runs prevent a lens split across door or
# P12's associated bay.
LAMP_RUNS = {
    "front": [(0.205,1.805,"off"),(1.805,3.05,"dim"),(3.05,4.00,"bright"),(4.00,5.605,"off"),(5.605,7.205,"dim"),(7.205,8.805,"off"),(8.805,10.405,"off"),(10.405,12.005,"dim"),(12.005,13.605,"off"),(13.605,15.205,"bright"),(15.205,16.805,"off"),(16.805,18.405,"dim"),(18.405,20.795,"off")],
    "rear": [(0.205,1.805,"off"),(1.805,3.05,"dim"),(3.05,4.00,"bright"),(4.00,5.605,"off"),(5.605,7.205,"dim"),(7.205,9.70,"off"),(9.70,11.30,"bright"),(11.30,12.905,"off"),(12.905,14.505,"dim"),(14.505,16.105,"off"),(16.105,17.705,"bright"),(17.705,19.305,"dim"),(19.305,20.795,"off")],
    "left": [(0.205,1.805,"off"),(1.805,3.405,"dim"),(3.405,5.005,"bright"),(5.005,6.605,"off"),(6.605,8.205,"dim"),(8.205,9.295,"off")],
    "right": [(0.205,1.805,"off"),(1.805,3.405,"dim"),(3.405,5.005,"bright"),(5.005,6.605,"off"),(6.605,8.205,"dim"),(8.205,9.295,"off")],
}

def lamp_pixels(start, end, width):
    """Inclusive texture bounds derived from the physical 55px/m run."""
    return max(0,round((start-.205)*55)),min(width-1,round((end-.205)*55)-1)

def save(image, name):
    image.save(FINAL / name)

def wall(name, size):
    side=name.removeprefix("wall_").removesuffix(".png")
    w,h=size; im=Image.new("RGB", size, WALL[0]); d=ImageDraw.Draw(im)
    # proportion values map to 55px/m, while file keeps old UV extent.
    lamp_top=13; lamp_bottom=24; panel_top=31; sill=round(h*.055)
    # Direction D is authored at 55px/m. A 3.2m panel is 176 native pixels.
    panel_w=176
    d.rectangle((0,0,w-1,panel_top-1), fill=WALL[3])
    d.line((0,11,w-1,11),fill=WALL[4]); d.line((0,13,w-1,13),fill=WALL[4])
    for start,end,status in LAMP_RUNS[side]:
        x0,x1=lamp_pixels(start,end,w)
        # One-pixel cap starts every actual diffuser segment. The core is a
        # two-pixel-softened 12px lens, with values matching its emission.
        d.line((x0,lamp_top,x0,lamp_bottom),fill=WALL[4])
        ink={"bright":WALL[5],"dim":WALL[1],"off":WALL[3]}[status]
        d.rectangle((x0+1,14,x1,23),fill=ink)
        edge={"bright":WALL[2],"dim":WALL[3],"off":WALL[4]}[status]
        d.line((x0+1,lamp_top,x1,lamp_top),fill=edge)
        d.line((x0+1,lamp_bottom,x1,lamp_bottom),fill=edge)
    d.line((0,26,w-1,26),fill=WALL[4]); d.line((0,28,w-1,28),fill=WALL[2])
    # walls: large sterile sections with edges/regular vertical joints only
    for x in range(0,w,panel_w):
        fill=WALL[0] if (x//panel_w)%2==0 else WALL[1]
        d.rectangle((x+1,panel_top+1,min(x+panel_w-2,w-1),h-sill-1),fill=fill)
        d.line((x,panel_top,x,h-sill),fill=WALL[4]); d.line((x+1,panel_top+1,x+1,h-sill-1),fill=WALL[5])
    d.line((0,h-sill,w-1,h-sill),fill=WALL[4]); d.rectangle((0,h-sill+1,w-1,h-1),fill=WALL[3])
    save(im,name)
    # The red channel is a direct linear intensity mask consumed by runtime.
    # Segment bounds deliberately come from the same physical run source.
    em=Image.new("RGB",size,(0,0,0)); e=ImageDraw.Draw(em)
    for start,end,status in LAMP_RUNS[side]:
        x0,x1=lamp_pixels(start,end,w)
        value={"bright":255,"dim":77,"off":0}[status]
        # 12px outer lens y13..24. Two edge rows are restrained but retain the
        # same state, leaving a crisp central 8px sampling interior.
        e.rectangle((x0+1,14,x1,23),fill=(value,0,0))
        e.line((x0+1,13,x1,13),fill=(round(value*.72),0,0))
        e.line((x0+1,24,x1,24),fill=(round(value*.72),0,0))
    save(em,name.replace(".png","_emission.png"))

def floor():
    # 20.6m × 9.1m at the locked direction-D 55px/m source density.
    w,h=1133,501; im=Image.new("RGB",(w,h),FLOOR[0]);d=ImageDraw.Draw(im)
    sx=round(w/6); sy=round(h/3)
    for yy in range(0,h,sy):
        for xx in range(0,w,sx):
            shade=FLOOR[(xx//sx+yy//sy)%2]
            d.rectangle((xx+1,yy+1,min(xx+sx-2,w-1),min(yy+sy-2,h-1)),fill=shade)
            d.line((xx,yy,min(xx+sx,w-1),yy),fill=FLOOR[3])
            d.line((xx,yy,xx,min(yy+sy,h-1)),fill=FLOOR[3])
            d.line((xx+1,yy+1,min(xx+sx-1,w-1),yy+1),fill=FLOOR[4])
    # quiet longitudinal maintenance rail, no warning colours
    y=round(h*.54); d.rectangle((0,y,w-1,y+3),fill=FLOOR[3]);d.line((0,y+4,w-1,y+4),fill=FLOOR[4])
    save(im,"floor.png")

def rebuild_wall_masters():
    """Make two-layer Aseprite masters and prove their export matches final."""
    aseprite=Path("C:/文件类/Aseprite/Aseprite/aseprite.exe")
    if not aseprite.exists():
        raise RuntimeError("Aseprite CLI missing: cannot make required masters")
    layer_root=ROOT/"layers"; editable=ROOT/"editable"
    checks={}
    for side in ["front","rear","left","right"]:
        final=Image.open(FINAL/f"wall_{side}.png").convert("RGB")
        structure=final.copy(); sd=ImageDraw.Draw(structure)
        sd.rectangle((0,13,final.width-1,24),fill=WALL[3])
        lens=Image.new("RGBA",final.size)
        lens.paste(final.crop((0,13,final.width,25)),(0,13))
        folder=layer_root/f"wall_{side}"; folder.mkdir(parents=True,exist_ok=True)
        structure.save(folder/"structure.png"); lens.save(folder/"lens.png")
        master=editable/f"wall_{side}.aseprite"
        subprocess.run([str(aseprite),"-b","--script-param",f"dir={folder.as_posix()}","--script-param",f"out={master.as_posix()}","--script",str(ROOT/"assemble_layers.lua")],check=True)
        test=folder/"master_export.png"
        subprocess.run([str(aseprite),"-b",str(master),"--save-as",str(test)],check=True)
        checks[side]=Image.open(test).convert("RGB").tobytes()==final.tobytes()
        assert checks[side], f"master differs: {side}"
    return checks

def nearest(im,palette):
    im=im.convert("RGB")
    px=im.load(); w,h=im.size
    for y in range(h):
        for x in range(w):
            r,g,b=px[x,y]; px[x,y]=min(palette,key=lambda c:(c[0]-r)**2+(c[1]-g)**2+(c[2]-b)**2)
    return im

def glyph(draw, x, y, text, ink):
    shapes={
        "0":["111","101","101","101","111"],"1":["010","110","010","010","111"],
        "2":["111","001","111","100","111"],"3":["111","001","111","001","111"],
        "4":["101","101","111","001","001"],"5":["111","100","111","001","111"],
        "6":["111","100","111","101","111"],"7":["111","001","010","010","010"],
        "8":["111","101","111","101","111"],"9":["111","101","111","001","111"]}
    for i,char in enumerate(text):
        for yy,row in enumerate(shapes[char]):
            for xx,bit in enumerate(row):
                if bit=="1": draw.point((x+i*4+xx,y+yy),fill=ink)

def clean_pod_images():
    # This starts from the accepted P15 v1 source, not r28. It retains v1's
    # native density and only varies one approved cool highlight grade.
    source_root=Path("docs/art/experiments/room1_style_unify_sample_v1/final")
    names={"lid":"lid.png","shell_side":"shell_side.png","shell_end":"shell_end.png"}
    variants={"a":0,"b":1,"c":2}
    masters={}
    for v,shift in variants.items():
        masters[v]={}
        for role,filename in names.items():
            im=Image.open(source_root/filename).convert("RGB")
            if shift:
                pix=im.load()
                for y in range(im.height):
                    for x in range(im.width):
                        r,g,b=pix[x,y]
                        if r > 180 and g > 180 and b > 170:
                            pix[x,y]=(r-shift*3,g-shift*3,b-shift*2)
            masters[v][role]=im
            save(im,f"variant_{v}_{role}.png")
    for number in range(1,21):
        pid=f"P{number:02d}"; v="a" if number==15 else "bc"[(number-1)%2]
        pod_out=FINAL/"pods"; pod_out.mkdir(exist_ok=True)
        masters[v]["shell_side"].save(pod_out/f"{pid}_shell_side.png")
        for role in ["lid","shell_end"]:
            im=masters[v][role].copy(); d=ImageDraw.Draw(im)
            if number != 15:
                # Exact original P15 glyph cells only. The surrounding plate
                # and all bevel pixels remain source-identical.
                if role=="lid": box=(28,98,35,102); text_xy=(28,98); fill=(173,184,180); ink=(70,89,100)
                else: box=(29,18,36,22); text_xy=(29,18); fill=(164,182,189); ink=(13,25,41)
                d.rectangle(box,fill=fill); glyph(d,*text_xy,f"{number:02d}",ink)
            im.save(pod_out/f"{pid}_{role}.png")

def door():
    # New M05-L surface. No filtered r32 grain and no centre split: it is a
    # single clean automatic leaf integrated with the same wall language.
    w,h=77,127
    steel=(161,170,162) # frozen r32 median calibration, before room lighting
    bevel_light=(170,178,169); bevel_dark=(141,151,145); surround=(105,121,119)
    recess=(20,31,34); threshold=(102,117,115)
    im=Image.new("RGB",(w,h),surround);d=ImageDraw.Draw(im)
    d.rectangle((2,2,w-3,h-5),fill=steel)
    d.line((2,2,w-3,2),fill=bevel_light); d.line((2,2,2,h-5),fill=bevel_light)
    d.line((w-3,3,w-3,h-5),fill=bevel_dark); d.line((3,h-5,w-4,h-5),fill=bevel_dark)
    # B glass, local +0.0061,+0.300 on 1.37×2.30 leaf: centre about 39,47;
    # 0.1346×0.075m becomes an 8×4px dark recess with no bright rim.
    d.rectangle((35,45,42,48),fill=recess)
    # Narrow threshold only. It reads as closure, rather than a bottom light.
    d.line((0,h-3,w-1,h-3),fill=threshold); d.rectangle((0,h-2,w-1,h-1),fill=surround)
    save(im,"door_front.png")

def main():
    FINAL.mkdir(parents=True,exist_ok=True)
    # 20.6m × 3.4m and 9.1m × 3.4m at 55 native px/m.
    for name,size in {"wall_front.png":(1133,187),"wall_rear.png":(1133,187),"wall_left.png":(501,187),"wall_right.png":(501,187)}.items(): wall(name,size)
    floor(); clean_pod_images(); door()
    master_checks=rebuild_wall_masters()
    lights=[]
    for side,runs in LAMP_RUNS.items():
        for i,(start,end,state) in enumerate(runs):
            lights.append({"wall":side,"segment":i,"axis":"x" if side in ["front","rear"] else "-z","physical_bounds_m":[start,end],"pixel_bounds":list(lamp_pixels(start,end,{"front":1133,"rear":1133,"left":501,"right":501}[side])),"cap_pixel":"first pixel of pixel_bounds","lens_outer_rows":[13,24],"emissive_core_rows":[14,23],"emission":state,"emission_red":{"bright":255,"dim":77,"off":0}[state],"radiance_scale":{"bright":1.0,"dim":0.30,"off":0.0}[state]})
    (ROOT/"lamp_segments.json").write_text(json.dumps({"version":"direction_d_v1","coordinate_origin":"20.5cm return before each lamp run","segments":lights},indent=2),encoding="utf8")
    (ROOT/"ledger.json").write_text(json.dumps({"pixellab_generations":0,"method":"approved direct native-grid geometry and Aseprite-ready source PNGs","reference_uploaded":False},indent=2),encoding="utf8")
    metrics={}
    for path in sorted(FINAL.glob("*.png")):
        image=Image.open(path).convert("RGB")
        metrics[path.name]={"size":image.size,"colours":len(image.getcolors(maxcolors=1_000_000))}
    metrics["pods"]={"count":len(list((FINAL/"pods").glob("*.png"))),"source":"room1_style_unify_sample_v1 P15 accepted native maps"}
    (ROOT/"metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf8")
    lamp_checks=[]
    widths={"front":1133,"rear":1133,"left":501,"right":501}
    for side,width in widths.items():
        mask=Image.open(FINAL/f"wall_{side}_emission.png").convert("RGB")
        for index,(start,end,state) in enumerate(LAMP_RUNS[side]):
            x0,x1=lamp_pixels(start,end,width); value={"bright":255,"dim":77,"off":0}[state]
            # Cap remains zero. Every core texel must map to exactly the state
            # used by the physical emitter, including short-side walls.
            assert mask.getpixel((x0,18))[0] == 0
            for y in range(14,24):
                for x in range(x0+1,x1+1):
                    assert mask.getpixel((x,y)) == (value,0,0)
            lamp_checks.append({"wall":side,"segment":index,"core_texels":(x1-x0)*10,"red":value})
    # P15 is the canonical accepted source and must survive unmodified.
    pod_root=FINAL/"pods"; source_root=Path("docs/art/experiments/room1_style_unify_sample_v1/final")
    exact={}
    for role,filename in {"lid":"lid.png","shell_side":"shell_side.png","shell_end":"shell_end.png"}.items():
        exact[role]=Image.open(pod_root/f"P15_{role}.png").convert("RGB").tobytes()==Image.open(source_root/filename).convert("RGB").tobytes()
        assert exact[role]
    variant_hashes={role:len({Image.open(FINAL/f"variant_{v}_{role}.png").convert("RGB").tobytes() for v in "abc"}) for role in ["lid","shell_side","shell_end"]}
    assert all(value==3 for value in variant_hashes.values())
    (ROOT/"qa.json").write_text(json.dumps({"p15_pixels_exact":exact,"variant_unique_rgb_hashes":variant_hashes,"numbered_pods":20,"wall_master_exports_match":master_checks,"lamp_core_readback":lamp_checks},indent=2),encoding="utf8")

if __name__ == "__main__": main()
