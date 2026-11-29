"""Direction D v2, low-frequency structural aging on native grids.

This is intentionally geometric. It does not synthesize stains, noise, or
PixelLab output. Existing UV extents and numbered end plates are retained.
"""
from pathlib import Path
import json
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
FINAL = ROOT / "final"
SOURCE = Path("assets/art")

WALL = [(187,196,190),(198,207,200),(159,176,174),(116,139,141),(69,91,94),(216,225,217)]
FLOOR = [(49,68,77),(51,70,79),(54,73,82),(36,52,60),(57,76,85)]
POD = [(35,51,59),(67,87,92),(113,132,132),(164,181,174),(201,211,199),(15,25,30)]
DOOR = [(31,48,53),(49,70,74),(76,98,98),(111,130,124),(26,38,43),(151,173,164)]

BAKE_ROOT = ROOT.parent / "bake"
sys.path.insert(0, str(BAKE_ROOT))
from build_lamp_profile import LONG, SHORT, PERIMETER, residual_scale

def perimeter_s(side, x, width):
    t=x/max(1,width-1)
    if side=="rear": return t*LONG
    if side=="right": return LONG+(1.0-t)*SHORT
    if side=="front": return LONG+SHORT+(1.0-t)*LONG
    return 2.0*LONG+SHORT+t*SHORT

def lamp_power(side,x,width):
    return residual_scale(perimeter_s(side,x,width))

def mix(a,b,t):
    return tuple(round(a[i]+(b[i]-a[i])*t) for i in range(3))

def seam_cluster(draw, x, y, direction, widths, ink):
    """Short vertical, seam-fed age mark; x wanders no more than one texel."""
    offsets=(0, 1, 0, -1, 0, 1, 0, -1)
    # A wider attached head, then a narrowing, mostly vertical damp tail.
    draw.rectangle((x-1,y,x+widths[0]-1,y+2),fill=ink)
    for index,width in enumerate(widths[1:], start=1):
        xx=x+offsets[index]
        yy=y+direction*(index*3)
        draw.rectangle((xx,yy,xx+width-1,yy+1),fill=ink)
    tail_y=y+direction*(len(widths)*3)
    tail_x=x+offsets[len(widths)%len(offsets)]
    draw.point((tail_x,tail_y),fill=ink)

def wall_age(side, size):
    """Sparse, different, geometry-anchored clusters. Most panel area stays plain."""
    w,h=size; layer=Image.new("RGBA",size); d=ImageDraw.Draw(layer)
    dark=(166,180,175,255); light=(207,215,205,255); edge=(151,169,166,255)
    data={
        "front":[(176,31,[6,5,4,2],1,dark),(528,31,[5,4,3],1,light),(880,h-10,[6,4,3],-1,edge),(1056,h-10,[5,3,2],-1,dark)],
        # Center rear-door panel: one readable but restrained seam-fed mark,
        # so the normal room camera shows an actual structural-age example.
        "rear":[(176,31,[5,4,2],1,dark),(352,h-10,[6,4,2],-1,edge),(528,31,[6,5,4,3,3,2],1,edge),(704,31,[5,4,3,2],1,light),(1056,h-10,[5,3,2],-1,dark)],
        "left":[(176,31,[5,3,2],1,light),(176,h-10,[6,4,2],-1,dark),(352,31,[5,4,2],1,edge)],
        "right":[(176,h-10,[5,3,2],-1,dark),(176,31,[6,4,2],1,light),(352,h-10,[5,4,2],-1,edge)],
    }
    for x,y,steps,direction,ink in data[side]:
        seam_cluster(d,x,y,direction,steps,ink)
    # Short matte abrasion blocks inside the actual metal skirting strip.
    for x,width in [(22,17),(w//2-11,24),(w-45,16)]:
        d.rectangle((x,h-6,x+width,h-4),fill=(87,108,112,255))
    return layer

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
    # Continuous physical emergency profile. It is sampled per 55px/m texel,
    # with no discrete black lens cells and the same curve as the bake.
    for x in range(w):
        power=lamp_power(side,x,w)
        d.line((x,14,x,23),fill=mix(WALL[2],WALL[5],power))
        edge=mix(WALL[3],WALL[2],power)
        d.point((x,lamp_top),fill=edge); d.point((x,lamp_bottom),fill=edge)
    d.line((0,26,w-1,26),fill=WALL[4]); d.line((0,28,w-1,28),fill=WALL[2])
    # walls: large sterile sections with edges/regular vertical joints only
    for x in range(0,w,panel_w):
        fill=WALL[0] if (x//panel_w)%2==0 else WALL[1]
        d.rectangle((x+1,panel_top+1,min(x+panel_w-2,w-1),h-sill-1),fill=fill)
        d.line((x,panel_top,x,h-sill),fill=WALL[4]); d.line((x+1,panel_top+1,x+1,h-sill-1),fill=WALL[5])
    d.line((0,h-sill,w-1,h-sill),fill=WALL[4]); d.rectangle((0,h-sill+1,w-1,h-1),fill=WALL[3])
    # Preserve the clean surface separately so age stays editable and auditable.
    base=im.copy()
    age=wall_age(side,size)
    im.paste(age,(0,0),age)
    layer_dir=ROOT/"layers"/f"wall_{side}"; layer_dir.mkdir(parents=True,exist_ok=True)
    base.save(layer_dir/"structure_base.png"); age.save(layer_dir/"age.png")
    save(im,name)
    # The red channel is a direct linear intensity mask consumed by runtime.
    # It samples the same continuous curve used by Blender's physical sources.
    em=Image.new("RGB",size,(0,0,0)); e=ImageDraw.Draw(em)
    for x in range(w):
        value=round(lamp_power(side,x,w)*255)
        e.line((x,14,x,23),fill=(value,0,0))
        e.point((x,13),fill=(round(value*.72),0,0))
        e.point((x,24),fill=(round(value*.72),0,0))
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
    # Quiet longitudinal maintenance rail, part of the clean structural base
    # (not the optional aging layer).
    y=round(h*.54)
    d.rectangle((0,y,w-1,y+3),fill=FLOOR[3])
    d.line((0,y+4,w-1,y+4),fill=FLOOR[4])
    base=im.copy()
    age=Image.new("RGBA",(w,h)); a=ImageDraw.Draw(age)
    # Long-term settlement at fixed room edges and P12–P17 passage anchors.
    a.rectangle((0,0,w-1,2),fill=(39,57,66,255)); a.line((0,3,w-1,3),fill=(70,91,99,255))
    a.rectangle((0,h-5,w-1,h-1),fill=(39,57,66,255)); a.line((0,h-6,w-1,h-6),fill=(70,91,99,255))
    # Shallow, aligned scratches and chipped seam corners, deliberately sparse.
    for x,y,length in [(323,219,17),(452,231,11),(579,216,20),(706,236,13),(824,222,16),(614,111,12)]:
        a.line((x,y,x+length,y),fill=(42,60,68,255),width=2)
        a.point((x-1,y+1),fill=(37,53,61,255)); a.point((x+length+1,y-1),fill=(37,53,61,255))
    for x,y in [(338,218),(589,215),(830,221)]: a.line((x,y-1,x+5,y-1),fill=(61,80,88,255))
    for x,y in [(188,166),(376,166),(564,166),(752,166),(940,166),(564,333)]:
        a.rectangle((x,y,x+4,y+2),fill=(40,58,66,255)); a.point((x+5,y+2),fill=(78,97,103,255))
    im.paste(age,(0,0),age)
    folder=ROOT/"layers"/"floor"; folder.mkdir(parents=True,exist_ok=True)
    base.save(folder/"structure_base.png"); age.save(folder/"age.png")
    save(im,"floor.png")

def p12_lid_interior():
    """P12-only open-lid surfaces. Mattress and basin remain their v1 maps."""
    # Native maps are intentionally authored near 55 px/m: the old 128×256
    # source over-resolved the lid and made its clean field read noisy.
    interior=Image.new("RGB",(80,160),(55,75,84)); d=ImageDraw.Draw(interior)
    d.rectangle((9,10,70,150),fill=(99,120,126))
    d.rectangle((12,13,67,147),fill=(112,132,136))
    d.line((9,10,70,10),fill=(155,171,169)); d.line((9,10,9,150),fill=(155,171,169))
    d.line((70,11,70,150),fill=(53,72,80)); d.line((10,150,70,150),fill=(53,72,80))
    # A quiet lower closure reading at game scale, not a dirty ring.
    d.rectangle((13,140,66,144),fill=(92,113,120)); d.line((13,140,66,140),fill=(133,150,151))
    save(interior,"P12_lid_interior.png")
    backing=Image.new("RGB",(108,54),(55,75,84)); d=ImageDraw.Draw(backing)
    d.rectangle((0,10,107,35),fill=(83,103,110))
    d.line((0,10,107,10),fill=(133,150,151)); d.line((0,35,107,35),fill=(43,61,70))
    d.rectangle((0,36,107,40),fill=(64,84,92))
    save(backing,"P12_lid_backing.png")
    # The moving window surround has its own material slots. Give both maps a
    # stable, clean field so opening the lid never exposes the old speckled
    # shared section texture.
    frame=Image.new("RGB",(108,54),(57,77,83)); d=ImageDraw.Draw(frame)
    d.rectangle((0,6,107,42),fill=(70,91,96))
    d.line((0,6,107,6),fill=(123,141,142)); d.line((0,42,107,42),fill=(38,55,62))
    d.line((0,7,0,41),fill=(123,141,142)); d.line((107,7,107,41),fill=(38,55,62))
    save(frame,"P12_lid_window_frame.png")
    seal=Image.new("RGB",(108,54),(27,43,48)); d=ImageDraw.Draw(seal)
    d.rectangle((0,12,107,35),fill=(33,51,55))
    d.line((0,12,107,12),fill=(55,73,75)); d.line((0,35,107,35),fill=(18,31,36))
    save(seal,"P12_lid_window_seal.png")

def rebuild_wall_masters():
    """Make three-layer masters and prove their export matches final."""
    aseprite=Path("C:/文件类/Aseprite/Aseprite/aseprite.exe")
    if not aseprite.exists():
        raise RuntimeError("Aseprite CLI missing: cannot make required masters")
    layer_root=ROOT/"layers"; editable=ROOT/"editable"
    checks={}
    for side in ["front","rear","left","right"]:
        final=Image.open(FINAL/f"wall_{side}.png").convert("RGB")
        folder=layer_root/f"wall_{side}"; folder.mkdir(parents=True,exist_ok=True)
        structure=Image.open(folder/"structure_base.png").convert("RGB")
        lens=Image.new("RGBA",final.size)
        lens.paste(final.crop((0,13,final.width,25)),(0,13))
        structure.save(folder/"structure.png"); lens.save(folder/"lens.png")
        master=editable/f"wall_{side}.aseprite"
        subprocess.run([str(aseprite),"-b","--script-param",f"dir={folder.as_posix()}","--script-param",f"out={master.as_posix()}","--script",str(ROOT/"assemble_layers.lua")],check=True)
        test=folder/"master_export.png"
        subprocess.run([str(aseprite),"-b",str(master),"--save-as",str(test)],check=True)
        checks[side]=Image.open(test).convert("RGB").tobytes()==final.tobytes()
        assert checks[side], f"master differs: {side}"
    return checks

def rebuild_age_masters():
    """Floor and door retain structural age as an independent Aseprite layer."""
    aseprite=Path("C:/文件类/Aseprite/Aseprite/aseprite.exe")
    checks={}
    for name in ["floor","door_front"]:
        folder=ROOT/"layers"/name
        final=Image.open(FINAL/f"{name}.png").convert("RGB")
        master=ROOT/"editable"/f"{name}.aseprite"
        subprocess.run([str(aseprite),"-b","--script-param",f"dir={folder.as_posix()}","--script-param",f"out={master.as_posix()}","--script",str(ROOT/"assemble_age_layers.lua")],check=True)
        exported=folder/"master_export.png"
        subprocess.run([str(aseprite),"-b",str(master),"--save-as",str(exported)],check=True)
        checks[name]=Image.open(exported).convert("RGB").tobytes()==final.tobytes()
        assert checks[name], f"master differs: {name}"
    return checks

def rebuild_p12_lid_masters():
    """Every new active-lid map has an editable Aseprite source and readback."""
    aseprite=Path("C:/文件类/Aseprite/Aseprite/aseprite.exe")
    checks={}
    for name in ["P12_lid_interior","P12_lid_backing","P12_lid_window_frame","P12_lid_window_seal"]:
        png=FINAL/f"{name}.png"; master=ROOT/"editable"/f"{name}.aseprite"
        subprocess.run([str(aseprite),"-b",str(png),"--save-as",str(master)],check=True)
        exported=ROOT/"layers"/"p12_lid"/f"{name}_master_export.png"
        exported.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run([str(aseprite),"-b",str(master),"--save-as",str(exported)],check=True)
        checks[name]=Image.open(exported).convert("RGB").tobytes()==Image.open(png).convert("RGB").tobytes()
        assert checks[name], f"P12 master differs: {name}"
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
    base=im.copy()
    age=Image.new("RGBA",(w,h)); a=ImageDraw.Draw(age)
    # Three irregular bites attached to the lower leaf edge: individual
    # chipped powder loss, never four copies of the same diagonal stamp.
    chip=(131,143,138,255)
    a.rectangle((5,120,12,122),fill=chip); a.rectangle((13,121,16,122),fill=chip)
    a.rectangle((29,121,37,122),fill=chip); a.rectangle((32,120,34,120),fill=chip)
    a.rectangle((58,119,64,122),fill=chip); a.rectangle((65,121,69,122),fill=chip)
    im.paste(age,(0,0),age)
    folder=ROOT/"layers"/"door_front"; folder.mkdir(parents=True,exist_ok=True)
    base.save(folder/"structure_base.png"); age.save(folder/"age.png")
    save(im,"door_front.png")

def main():
    FINAL.mkdir(parents=True,exist_ok=True)
    # 20.6m × 3.4m and 9.1m × 3.4m at 55 native px/m.
    for name,size in {"wall_front.png":(1133,187),"wall_rear.png":(1133,187),"wall_left.png":(501,187),"wall_right.png":(501,187)}.items(): wall(name,size)
    floor(); p12_lid_interior(); clean_pod_images(); door()
    master_checks=rebuild_wall_masters()
    age_master_checks=rebuild_age_masters()
    p12_master_checks=rebuild_p12_lid_masters()
    profile={"version":"direction_d_v2","perimeter_m":PERIMETER,"loop":"rear +x, right +z, front -x, left -z","source":"../bake/build_lamp_profile.py","range":[.35,1.0],"formula":"residual_scale imported from bake/build_lamp_profile.py"}
    (ROOT/"lamp_profile.json").write_text(json.dumps(profile,indent=2),encoding="utf8")
    (ROOT/"ledger.json").write_text(json.dumps({"pixellab_generations":0,"method":"approved direct native-grid geometry with low-frequency structural aging","reference_uploaded":False,"p12_changed_slots":["PodLidInterior:POD_V8_interior","PodLidBacking:POD_V8_section","PodWindowFrame:POD_V8_section","PodWindowSeal:POD_V8_section"],"p12_unchanged_slots":["PodInterior","PodMattress","PodBasinSeal"]},indent=2),encoding="utf8")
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
        values=[]
        for x in range(width):
            value=round(lamp_power(side,x,width)*255)
            for y in range(14,24): assert mask.getpixel((x,y)) == (value,0,0)
            values.append(value)
        lamp_checks.append({"wall":side,"core_texels":width*10,"red_min":min(values),"red_max":max(values),"first":values[0],"last":values[-1]})
    # P15 is the canonical accepted source and must survive unmodified.
    pod_root=FINAL/"pods"; source_root=Path("docs/art/experiments/room1_style_unify_sample_v1/final")
    exact={}
    for role,filename in {"lid":"lid.png","shell_side":"shell_side.png","shell_end":"shell_end.png"}.items():
        exact[role]=Image.open(pod_root/f"P15_{role}.png").convert("RGB").tobytes()==Image.open(source_root/filename).convert("RGB").tobytes()
        assert exact[role]
    variant_hashes={role:len({Image.open(FINAL/f"variant_{v}_{role}.png").convert("RGB").tobytes() for v in "abc"}) for role in ["lid","shell_side","shell_end"]}
    assert all(value==3 for value in variant_hashes.values())
    age_counts={}
    for side in ["front","rear","left","right"]:
        alpha=Image.open(ROOT/"layers"/f"wall_{side}"/"age.png").getchannel("A")
        age_counts[f"wall_{side}"]=sum(1 for value in alpha.getdata() if value)
    for name in ["floor","door_front"]:
        alpha=Image.open(ROOT/"layers"/name/"age.png").getchannel("A")
        age_counts[name]=sum(1 for value in alpha.getdata() if value)
    assert all(value > 30 for value in age_counts.values())
    v1_final=ROOT.parent.parent/"room1_direction_d_whole_v1"/"art"/"final"
    v1_changed={}
    for name in ["wall_front.png","wall_rear.png","wall_left.png","wall_right.png","floor.png","door_front.png"]:
        current=Image.open(FINAL/name).convert("RGB")
        frozen=Image.open(v1_final/name).convert("RGB")
        assert current.size==frozen.size, f"v1 comparison extent mismatch: {name}"
        v1_changed[name]=sum(a!=b for a,b in zip(current.getdata(),frozen.getdata()))
        assert v1_changed[name] > 30, f"v2 unchanged from v1: {name}"
    (ROOT/"qa.json").write_text(json.dumps({"p15_pixels_exact":exact,"variant_unique_rgb_hashes":variant_hashes,"numbered_pods":20,"wall_master_exports_match":master_checks,"age_master_exports_match":age_master_checks,"p12_master_exports_match":p12_master_checks,"structural_age_pixels":age_counts,"v1_changed_rgb_pixels":v1_changed,"lamp_core_readback":lamp_checks},indent=2),encoding="utf8")

if __name__ == "__main__": main()
