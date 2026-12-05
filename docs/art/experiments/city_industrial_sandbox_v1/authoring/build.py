"""Rebuild the standalone review from the canonical JSON; --seed reconstructs the initial proposal."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from city import build_city
from district import build_district

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
CONTRACT = OUT / "sandbox_layout.json"


def area(poly):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(poly, poly[1:]+poly[:1])))/2


def ray_box(eye, target, center, size):
    lo, hi = 0., 1.
    for i, (e, t, c, s) in enumerate(zip(eye, target, center, size)):
        a = c if i == 2 else c-s/2
        b = a+s
        d = t-e
        if abs(d)<1e-10:
            if not a<=e<=b: return False
        else:
            t0, t1 = sorted(((a-e)/d,(b-e)/d))
            lo, hi = max(lo,t0), min(hi,t1)
            if hi<lo: return False
    return hi>0.000001 and lo<1


def plus(a,b): return [round(x+y,5) for x,y in zip(a,b)]
def minus(a,b): return [round(x-y,5) for x,y in zip(a,b)]


def terrain_hits(start,end,meshes):
    """Segment–triangle visibility using actual terrain vertices, in metres."""
    def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    d=minus(end,start);hits=[]
    for mesh in meshes:
        for tri in mesh["triangles"]:
            a,b,c=[mesh["vertices"][i] for i in tri]
            ab,ac=minus(b,a),minus(c,a);h=cross(d,ac);det=dot(ab,h)
            if abs(det)<1.e-9:continue
            s=minus(start,a);u=dot(s,h)/det
            q=cross(s,ab);v=dot(d,q)/det;t=dot(ac,q)/det
            if 0<=u<=1 and 0<=v<=1-u and 1.e-7<t<1-1.e-7:
                hits.append((t,mesh["id"]))
    return [k for _,k in sorted(hits)]


def camera(key,name,level,eye,target,fov,note,role="orbit",exaggeration=1,**extra):
    return dict(id=key,name=name,level=level,eye_m=eye,target_m=target,fov_y_deg=fov,
                z_exaggeration=exaggeration,role=role,note=note,**extra)


def seed():
    district,campus=build_district()
    leaves=[b for b in district["buildings"] if b["kind"]=="gate_leaf"]
    gx=sum(b["center"][0] for b in leaves)/len(leaves)
    ymax=max(b["center"][1]+b["size"][1]/2 for b in leaves)
    ymin=min(b["center"][1]-b["size"][1]/2 for b in leaves)
    outside=[gx,ymax+2.2,1.65]
    interior=[gx,ymin-3.2,1.65]
    outside_world=plus(district["origin_m"],outside)
    city=build_city(outside_world[0])
    next(l for l in city["lines"] if l["id"]=="pv_axis")["points"][0]=outside_world
    campus_station=next(m for m in district["markers"] if m.get("zone_id")=="cryo" and m["kind"]=="station")
    admin=next(b for b in campus["buildings"] if b["kind"]=="management_facility")
    x,y,z=admin["center"]
    track={m["id"]:m for m in district["markers"]}
    ss=[track[s]["at"] for s in district["rail"]["station_ids"]]
    e=ss[5];n=ss[4];length=math.dist(e[:2],n[:2])
    v=[(n[0]-e[0])/length,(n[1]-e[1])/length]
    rail_eye=[e[0]-v[1]*8+v[0]*135,e[1]+v[0]*8+v[1]*135,e[2]+2.2]
    rail_target=[rail_eye[0]+v[0]*280+v[1]*38,rail_eye[1]+v[1]*280-v[0]*38,rail_eye[2]+6]
    toward=[3,90,-8]
    cams=[
        camera("basin","宏观盆地俯瞰","city",[89000,-190000,27500],[0,6500,0],49,"南缘的工业区朝向下层住宅与中央台地。宏观体块采用远景简模，地形高度放大六倍。",exaggeration=6),
        camera("industrial","工业区轴测","district",[12350,-7050,6250],[6000,4200,0],46,"南侧为外周防护带，北侧大门通向盆地。",exaggeration=1.8),
        camera("entrance","休眠园区门前","campus",[x-24,y-83,2.6],[x+2,y+29,12],53,"站台侧望向嵌墙的单层管理楼，后方为一期休眠楼。"),
        camera("track","沿停运轨道望向工厂","district",rail_eye,rail_target,57,"沿职员线望向生产群。轨道、建筑和站位沿用平面图的米制坐标。",role="track"),
        camera("gate","内缘开门 · 盆地全景","district",outside,plus(outside,toward),35,"初始站在门口外侧。左上角可回门内关门，再于同一站位开门并跨过门槛。",role="gate",
               inside_view=dict(eye_m=interior,target_m=plus(interior,toward))),
        camera("garden","中央高地 · 人工绿化台地","city",[3334,8970,1892.55],[3460,9090,1890],51,
               "站在 PV ④ 的广场步道上，面向植被台地与上层建筑。南立面就是大门远望的那抹绿。",role="terrace")]
    campus["overview_camera"]=camera("campus_orbit","园区轴测","campus",[830,-460,460],[350,270,12],47,"站台、单层管理楼及四排休眠楼按实尺显示。")
    city["cartographic_labels"]=[dict(at=pt,name=name) for pt,name in [
        ([24000,23000],"中央高地区"),([-66000,-14000],"下層居住区"),([-74000,80200],"外縁管理帯")]]
    return dict(version="1.0",title="終末の残響 / Echoes of Ruin",
        sources=["docs/MAP_DESIGN.md","docs/CRYO_FACILITY_LAYOUT.md","docs/PV_CONCEPT.md","docs/cad/admin_facility_v1/qa/sketch_campus_crop.png"],
        units=dict(length="metre",area="m² unless suffixed _km2",axes="right-handed X east, Y north, Z up (Blender Z-up)",
                   transforms="world = local + origin_m + all ancestor origins; no rotation or scale",
                   datum="Basin floor = 0 m, local design datum. Review heights and compass position are provisional."),
        geometry=dict(boundary="XY polygon, implicitly closed",building="center XY + bottom Z, size = width/depth/height, axes aligned",
                      terrain="indexed triangles; vertices in layer-local XYZ",rail="POLY spline through points in travel order; separate stations reference the same centreline",
                      instance_field="For ix,iy in repeat: translate module.buildings by origin_m + (ix*period_x,iy*period_y,0). Far preview uses aggregate roofs; full instances retain metric tower sizes.",
                      camera="eye_m/target_m in named level; physical vertical FOV; z_exaggeration applies only to review. Blender objects/camera in real metres."),
        levels=[city,district,campus],cameras=cams,
        pv=dict(gate_outside_world=outside_world,gate_inside_world=plus(district["origin_m"],interior),
                gate_leaf_ids=[b["id"] for b in leaves],campus_station=campus_station["id"],green_mesh_id="garden",
                anchors=[m["id"] for m in city["markers"] if m["kind"]=="pv"],
                visible_green_world=[3000,7900,1890],route_id="pv_axis",role="Proposed filming sites only"),
        review=dict(city="南缘工业区沿高台向北开门。暖色折线联系四处 PV 取景落点，地下节点另以方框标出。",
                    district="从南侧能源区出发，职员线串起生产、物流和居住区。主角先抵达能源闭门，再折返内缘。",
                    campus="A、B 在管理楼一侧，I、J 在最深处。楼群与站台按实尺嵌入工业区。"),
        legends=dict(city=[["中央人工绿化台地","#809978"],["下层住宅街区","#536369"],["序章工业区／PV 取景轴","#e8b781"],["地下代谢节点","#77a6af"]],
                     district=[["职员输送轨道与站点","#efca87"],["序章折返路线","#efa872"],["功能区／基础设施带","#738384"]],
                     campus=[["一期休眠楼","#68757a"],["管理设施／站台","#a3b2a5"],["园区围护","#485255"]]))


def check(doc):
    city,district,campus=doc["levels"]
    def assert_polygon(p): assert len(p)>=3 and area(p)>0
    for layer in doc["levels"]:
        assert_polygon(layer["boundary"])
        for z in layer["zones"]: assert_polygon(z["polygon"])
        assert len({b["id"] for b in layer["buildings"]})==len(layer["buildings"])
        assert all(min(b["size"])>0 for b in layer["buildings"])
    areas={z["id"]:area(z["polygon"])/1e6 for z in district["zones"] if "target_km2" in z}
    zone_sum=sum(areas.values())
    gross=area(district["boundary"])/1e6
    assert len(areas)==11 and abs(zone_sum-78)<.02 and 100<=gross<=110 and 25<=gross-zone_sum<=30
    for z in district["zones"]:
        if "target_km2" in z: assert abs(areas[z["id"]]-z["target_km2"])<.01
    rail=district["rail"]; points=rail["points"]
    chain=[0.]
    for a,b in zip(points,points[1:]): chain.append(chain[-1]+math.dist(a,b))
    stations=[next(m for m in district["markers"] if m["id"]==k) for k in rail["station_ids"]]
    positions=[chain[next(i for i,p in enumerate(points) if math.dist(p,m["at"])<.02)] for m in stations]
    gaps=[b-a for a,b in zip(positions,positions[1:])]
    assert len(gaps)==10 and 8000<=chain[-1]<=12000 and 199<=min(gaps)<max(gaps)<=2000.01
    assert abs(sum(p["area_m2"] for p in district["support_parcels"])/1e6-(gross-zone_sum))<1.e-7
    for level,offset in ((district,[0,0,0]),(campus,campus["origin_m"])):
        for b in level["buildings"]:
            middle=plus(b["center"],offset)
            for a,end in zip(points,points[1:]):
                assert not ray_box(plus(a,[0,0,1]),plus(end,[0,0,1]),middle,b["size"]),("rail clash",b["id"])
    c_area=area(campus["boundary"])/1e6
    towers=[b for b in campus["buildings"] if b["size"]==[196.2,77.8,60]]
    assert len(towers)==10 and c_area<=.5
    rows=sorted(set(b["center"][1] for b in towers))
    assert [sum(b["center"][1]==r for b in towers) for r in rows]==[2,3,3,2]
    assert all(abs(b-a-77.8-35)<.01 for a,b in zip(rows,rows[1:]))
    for y in rows:
        xs=sorted(b["center"][0] for b in towers if b["center"][1]==y)
        assert all(abs(b-a-196.2-30)<.01 for a,b in zip(xs,xs[1:]))
    pv=doc["pv"]; target=pv["visible_green_world"]
    low=[pv["gate_outside_world"][0],-85400,95]
    objects=[]
    for l,orig in [(city,[0,0,0]),(district,district["origin_m"]),(campus,plus(district["origin_m"],campus["origin_m"]))]:
        objects.extend((b,plus(b["center"],orig)) for b in l["buildings"])
    def blocks(eye,tar,closed):
        return [b["id"] for b,c in objects if (closed or b["kind"]!="gate_leaf") and ray_box(eye,tar,c,b["size"])]
    inside,outside=pv["gate_inside_world"],pv["gate_outside_world"]
    closed=blocks(inside,target,True);opened=blocks(inside,target,False);out=blocks(outside,target,False)
    for e,v in [(inside,opened),(outside,out)]:
        v.extend(k for k in terrain_hits(e,target,city["terrain"]) if k!=pv["green_mesh_id"])
    assert any(k in pv["gate_leaf_ids"] for k in closed) and not opened and not out,(closed,opened,out)
    survey=[]
    for m in stations:
        eye=plus(plus(m["at"],district["origin_m"]),[0,0,1.65])
        blockers=blocks(eye,low,False)
        blockers+=terrain_hits(eye,low,city["terrain"])
        high=blocks(eye,target,False)
        survey.append(dict(station=m["id"],near_blockers=blockers[:3],green_blockers=high[:3],
                           panorama_open=not blockers and not high))
    assert sum(not s["panorama_open"] for s in survey)>len(survey)/2
    return dict(district_km2=round(gross,6),zoned_km2=round(zone_sum,6),support_km2=round(gross-zone_sum,6),campus_km2=round(c_area,8),
                zones_km2=areas,rail_m=round(chain[-1],2),station_gaps_m=[round(n,2) for n in gaps],sightlines=survey,
                gate_check=dict(closed_hits=closed,open_hits=opened,outside_hits=out,green_distance_m=round(math.dist(target,outside),1)))


def publish(doc):
    doc["metrics"]=m=check(doc)
    doc["audit_text"]=[
        f'工业区 {m["district_km2"]:g} km²。11 区合计 {m["zoned_km2"]:g} km²，基础设施与预留 {m["support_km2"]:g} km²。',
        f'职员线 {m["rail_m"]/1000:.3f} km，11 站。站距 {min(m["station_gaps_m"]):.0f}–{max(m["station_gaps_m"]):.0f} m。',
        f'一期围合 {m["campus_km2"]:.4f} km²；楼间横向 30 m，排间 35 m。单栋 196.2 × 77.8 × 60 m。',
        f'开门对照使用同一门内眼位；出门视点至结尾绿地 {m["gate_check"]["green_distance_m"]/1000:.1f} km。11 个站点中 {sum(not s["panorama_open"] for s in m["sightlines"])} 个看不到完整近远两层景深。']
    data=json.dumps(doc,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    # Keep the physical JSON human-diffable with stable record-level line breaks.
    readable=data.replace('},{','},\n{')
    CONTRACT.write_text(readable+"\n",encoding="utf-8")
    html=(HERE/"atlas.html").read_text(encoding="utf-8")
    html=html.replace("__CONTRACT__",readable.replace("</","<\\/")).replace("__RENDER__",(HERE/"render.js").read_text(encoding="utf-8")).replace("__APP__",(HERE/"app.js").read_text(encoding="utf-8"))
    variants=json.loads((OUT/"terrain_variants.json").read_text(encoding="utf-8"))
    html=html.replace("__VARIANTS__",json.dumps(variants,ensure_ascii=False,allow_nan=False).replace("</","<\\/"))
    for name in ("foreground.js","vista.js","vista.css","vista.html","terrain.html","terrain.css","rim.js","relief.js","terrain.js"):
        html=html.replace("__"+name+"__", (HERE/name).read_text(encoding="utf-8"))
    (OUT/"preview.html").write_text(html,encoding="utf-8")
    print(json.dumps({k:v for k,v in m.items() if k!="sightlines"},ensure_ascii=True))
    print("contract SHA-256",hashlib.sha256(CONTRACT.read_bytes()).hexdigest())


if __name__=="__main__":
    args=argparse.ArgumentParser()
    args.add_argument("--seed",action="store_true",help="Recreate the initial proposal, replacing the JSON")
    doc=json.loads(CONTRACT.read_text(encoding="utf-8"))
    if args.parse_args().seed:
        doc={**seed(), **{k:doc[k] for k in ("gate_blockout","shot_blocks")}}
    publish(doc)
