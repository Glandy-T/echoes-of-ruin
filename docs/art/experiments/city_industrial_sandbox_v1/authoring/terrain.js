// Each comparison is a derived world. The embedded atlas and camera data stay unchanged.
function terrainWorld(cfg,city){
  if(cfg.id==="R0")return {city,cfg,rim:null,relief:null};
  const rim=makeRim(cfg,city),relief=makeRelief(cfg,city,rim);
  const other=city.terrain.filter(m=>m.id.startsWith("ridge"));
  const model={...city,terrain:[...other,...rim.meshes,...relief.meshes],
    zones:relief.zones,buildings:relief.buildings.concat(rim.buildings),instance_fields:relief.fields};
  return {cfg,city:model,rim,relief}
}
const terrainMode=(()=>{
  const settings=JSON.parse($("terrainContract").textContent);
  const t={settings,km:0,id:"R0",options:{...settings.defaults},revision:0};
  const lower=byId.city.zones.find(z=>z.id==="lower").polygon;
  const original=area(lower)/1e6;
  t.world=terrainWorld({...t.options,...settings.variants[0]},byId.city);
  function plan(poly){
    const ctx=$("tPlan").getContext("2d");
    ctx.fillStyle="#34484a";ctx.fillRect(0,0,560,308);
    const loc=([x,y])=>[280+x*.004,266-(y+88000)*.004];
    function outline(points,color,fill){
      ctx.beginPath();points.forEach((p,i)=>ctx[i?"lineTo":"moveTo"](...loc(p)));ctx.closePath();
      if(fill){ctx.fillStyle=fill;ctx.fill()}ctx.strokeStyle=color;ctx.lineWidth=2;ctx.stroke()
    }
    outline(poly,"#e4c394","#687e7d");
    ctx.setLineDash([6,6]);outline(lower,"#a9b4ad");ctx.setLineDash([]);
    ctx.fillStyle="#283c40";
    for(const b of t.world.rim?.buildings||[]){const [x,y]=loc(b.center);ctx.fillRect(x,y,Math.max(1,b.size[0]*.004),Math.max(1,b.size[1]*.004))}
    outline(byId.district.boundary.map(p=>add(p,byId.district.origin_m)),"#f9cd88","#977446");
    ctx.fillStyle="#fff1d4";ctx.beginPath();ctx.arc(280,266,5,0,Math.PI*2);ctx.fill();
    ctx.font="20px Microsoft YaHei";ctx.fillText("N ↑",504,32);ctx.fillText("大门",300,288);ctx.fillText("20 km",17,273);ctx.fillRect(16,280,80,3)
  }
  t.set=(id,force=false)=>{
    const g=vista.data.gate_blockout,p=g.platform;
    const cfg={...t.options,...settings.variants.find(a=>a.id===id),platform:p.depth_m,apron:p.cliff_offset_m};
    if(!force&&JSON.stringify(cfg)===JSON.stringify(t.world.cfg))return;
    const next=terrainWorld(cfg,byId.city),dz=cfg.D-t.world.cfg.D;
    if(state.vista)cam.target[2]+=dz;
    t.id=id;t.world=next;t.revision++;
    const poly=next.rim?.lower||lower,km=area(poly)/1e6;
    $("tArea").textContent="下层 "+fmt(km,1)+" km²　Δ "+fmt(km-original,1)+" km²";
    $("tOptions").disabled=id==="R0";
    for(const el of $("tModes").children)press(el,el.dataset.variant===id);
    for(const input of $("tOptions").querySelectorAll("[data-field]")){
      input.value=cfg[input.dataset.field];
      if(input.type==="range")input.nextSibling.textContent=input.value+input.dataset.unit
    }
    if(next.rim&&next.rim.bench<cfg.bench)$("tArea").textContent+=" · 实际台宽 "+fmt(next.rim.bench,1)+" m";
    plan(poly);schedule()
  };
  t.gate=()=>{const g=vista.data.gate_blockout,z=t.world.cfg.D;
    return {...g,variant:t.id,anchor_world_m:[...g.anchor_world_m.slice(0,2),z],platform:{...g.platform,elevation_m:z}}
  };
  for(const {id,name} of settings.variants){
    const el=document.createElement("button");el.dataset.variant=id;el.textContent=name;
    el.onclick=()=>t.set(id);$("tModes").append(el)
  }
  for(const [id,key,arr] of [["tD","D",settings.drops],["tHigh","high",settings.heights],["tVis",null,settings.visibility_km]]){
    const el=$(id);if(key)el.dataset.field=key;
    for(const n of arr)el.add(new Option(n+(key?" m":" km"),n));
    el.onchange=()=>{if(key){t.options[key]=+el.value;t.set(t.id)}else{t.km=+el.value;schedule()}}
  }
  for(const [key,caption,min,max,step] of [["wall","挡墙",30,60,5],["rise","级高",20,40,5],["bench","台宽",10,20,1],["slope","整体坡度",45,60,1],["buffer","坡脚缓冲",100,300,25]]){
    const lab=document.createElement("label"),el=document.createElement("input"),out=document.createElement("output");
    Object.assign(el,{type:"range",min,max,step});el.dataset.field=key;el.dataset.unit=key==="slope"?"°":" m";
    el.oninput=()=>out.textContent=el.value+el.dataset.unit;
    el.onchange=()=>{t.options[key]=+el.value;t.set(t.id)};
    lab.append(caption,el,out);$("tShape").append(lab)
  }
  $("tReset").onclick=()=>{t.options={...settings.defaults};t.set(t.id,true)};
  $("tLong").onclick=()=>{$("vEnd").click();$("vFov").value=15;$("vFov").dispatchEvent(new Event("input"))};
  return t
})();
