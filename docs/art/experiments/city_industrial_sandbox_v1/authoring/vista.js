// Gate framing uses district-local metres for shots and world metres for rendering.
const vista=(()=>{
  const base={gate_blockout:D.gate_blockout,shot_blocks:D.shot_blocks};
  const copy=structuredClone, rad=Math.PI/180, O=()=>[...origin(byId.district).slice(0,2),terrainMode.world.cfg.D];
  const keyFor=d=>"echoes.gate.v1."+JSON.stringify(d).split("").reduce((h,c)=>Math.imul(31,h)+c.charCodeAt(0)|0,0);
  const storage=keyFor(base);
  const v={active:false,playing:false,data:copy(base)}, G=()=>v.data.gate_blockout,S=()=>v.data.shot_blocks;
  const msg=t=>$("vMsg").textContent=t;
  const frameBox=$("vFrame"), readout=document.createElement("div");
  readout.id="vRead";frameBox.append(readout);
  const vec=a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite);
  function validate(d){
    const s=d.shot_blocks,g=d.gate_blockout;
    const ok=x=>{if(!x)throw Error("文件字段、范围或引用不符")};
    ok(Object.keys(d).length===2&&s.level==="district"&&Array.isArray(s.bookmarks));
    const names=new Set();
    for(const b of [...s.bookmarks,s.current]){
      ok(vec(b.eye_m)&&[b.yaw_deg,b.pitch_deg,b.distance_m,b.fov_y_deg].every(Number.isFinite)&&b.distance_m>0&&b.fov_y_deg>=5&&b.fov_y_deg<=95&&typeof b.ortho==="boolean");
      if(b!==s.current){ok(typeof b.name==="string"&&b.name.trim()&&!names.has(b.name));names.add(b.name)}
    }
    const p=s.path;
    ok([p.start,p.end,p.control].every(k=>k===""||names.has(k))&&["smooth","linear"].includes(p.easing)&&Number.isFinite(p.seconds)&&p.seconds>=.5&&p.seconds<=120);
    ok(["west","east"].includes(g.stair.side)&&vec(g.protagonist.offset_m)&&typeof s.wide==="boolean"&&typeof s.curve==="boolean");
    for(const key of ["anchor_world_m","door.depth_m","platform.elevation_m","protagonist.height_m","stair.width_m","stair.run_m","stair.drop_m"]){
      const get=t=>key.split(".").reduce((a,k)=>a[k],t);
      ok(JSON.stringify(get(g))===JSON.stringify(get(base.gate_blockout)));
    }
    for(const [,,key,min,max] of specs){
      const n=field(key,d);ok(Number.isFinite(n)&&n>=min&&n<=max)
    }
    ok(g.door.open_height_m<=g.door.height_m&&g.platform.width_m>=g.door.width_m&&g.protagonist.offset_m[2]===0);
  }
  function persist(){
    try{localStorage.setItem(storage,JSON.stringify(v.data))}catch{msg("暂存不可用，请导出 JSON")}
  }
  function pose(name=""){
    return {name,eye_m:sub(cameraEye(cam),O()),yaw_deg:cam.yaw/rad,pitch_deg:cam.pitch/rad,fov_y_deg:cam.fov,distance_m:cam.dist,ortho:cam.ortho}
  }
  function apply(b){
    cam={yaw:b.yaw_deg*rad,pitch:b.pitch_deg*rad,dist:b.distance_m,fov:b.fov_y_deg,ortho:b.ortho,exag:1};
    cam.target=add(add(O(),b.eye_m),cameraBasis(cam).forward.map(x=>x*cam.dist));
    updateNavHelp();schedule()
  }
  const specs=[
    ["Lens","垂直视角","current.fov_y_deg",5,95,.5,"°","vFov"],
    ["Sky","太阳方位","azimuth_deg",0,360,1,"°"],
    ["Sky","太阳高度","altitude_deg",-8,60,1,"°"],
    ["Sky","雾 / 百万米","fog",0,30,.5,""],
    ["Sky","折射系数","refraction",0,.4,.01,""],
    ["Geo","门洞宽","door.width_m",4,48,.5],
    ["Geo","门洞高","door.height_m",3.5,30,.5],
    ["Geo","净开启","door.open_height_m",0,30,.1],
    ["Geo","平台宽","platform.width_m",12,80,1],
    ["Geo","平台深","platform.depth_m",6,80,.5],
    ["Geo","护栏高","platform.railing_height_m",.6,2,.05],
    ["Geo","栏杆退距","platform.railing_setback_m",.1,3,.1],
    ["Geo","坎前余宽","platform.cliff_offset_m",0,15,.5],
    ["Geo","梯口进深","stair.start_offset_m",0,80,.5],
    ["Hero","左右","protagonist.offset_m.0",-40,40,.1],
    ["Hero","进深","protagonist.offset_m.1",0,80,.1],
    ["Hero","朝向","protagonist.yaw_deg",-180,180,1,"°"]
  ];
  function field(key,d=v.data,value){
    const parts=key.split("."),k=parts.pop(),obj=parts.reduce((o,i)=>o[i],parts[0] in d.gate_blockout?d.gate_blockout:d.shot_blocks);
    if(value!==undefined)obj[k]=value;return obj[k]
  }
  function constrain(){
    const {door:a,platform:p,stair:t,protagonist:h}=G();
    a.open_height_m=Math.min(a.height_m,a.open_height_m);p.width_m=Math.max(p.width_m,a.width_m);
    t.start_offset_m=clamp(t.start_offset_m,1.5,p.depth_m-p.railing_setback_m-1.45);
    h.offset_m[0]=clamp(h.offset_m[0],.4-p.width_m/2,p.width_m/2-.4);
    h.offset_m[1]=clamp(h.offset_m[1],.3,p.depth_m-p.railing_setback_m-.3);
  }
  const sliders=specs.map(([group,title,key,min,max,step,unit=" m",id])=>{
    const lab=document.createElement("label"),input=document.createElement("input"),out=document.createElement("output");
    Object.assign(input,{type:"range",min,max,step,id:id||key});
    lab.append(title,input,out);$("v"+group).append(lab);
    input.oninput=()=>{
      stop();field(key,v.data,+input.value);
      if(group==="Lens")cam.fov=+input.value;
      if(key==="fog"){terrainMode.km=0;$("tVis").value="0"}
      if(["Geo","Hero"].includes(group)){constrain();v.dirty=true;if(["platform.depth_m","platform.cliff_offset_m"].includes(key))terrainMode.set(terrainMode.id)}
      sync();schedule();persist()
    };
    return ()=>{const n=field(key);input.value=n;out.textContent=fmt(n,2)+unit}
  });
  function sync(){
    sliders.forEach(f=>f());
    $("vSide").value=G().stair.side;
    $("vCurve").checked=S().curve;$("vWide").checked=S().wide;
    frameBox.classList.toggle("grid",$("vGrid").checked);
    const [x,y]=G().protagonist.offset_m,p=G().platform;
    Object.assign($("vPad").firstChild.style,{left:(50+100*x/p.width_m)+"%",top:(100-100*y/p.depth_m)+"%"});
  }
  function move(e){
    if(!(e.buttons&1))return;
    const r=$("vPad").getBoundingClientRect(),p=G().platform;
    G().protagonist.offset_m=[((e.clientX-r.left)/r.width-.5)*p.width_m,(1-(e.clientY-r.top)/r.height)*p.depth_m,0].map(n=>Math.round(n*10)/10);
    constrain();v.dirty=true;sync();schedule();persist()
  }
  $("vPad").onpointerdown=e=>{$("vPad").setPointerCapture(e.pointerId);move(e)};
  $("vPad").onpointermove=move;
  $("vSide").onchange=e=>{G().stair.side=e.target.value;v.dirty=true;persist();schedule()};
  for(const [id,k] of [["vWide","wide"],["vCurve","curve"],["vGrid",null]])$(id).onchange=e=>{if(k)S()[k]=e.target.checked;sync();persist();schedule()};
  v.fit=()=>{
    const r=$("surface").getBoundingClientRect(),ratio=(S().wide?2560:1920)/1080;
    const width=Math.min(r.width,r.height*ratio),height=width/ratio;
    for(const a of [space,frameBox])Object.assign(a.style,{width:width+"px",height:height+"px"});
    return {width,height}
  };
  v.light=c=>{
    const s=S(),a=s.azimuth_deg*rad,h=s.altitude_deg*rad;
    const sun=[Math.sin(a)*Math.cos(h),Math.cos(a)*Math.cos(h),Math.sin(h)];
    const warm=Math.pow((1+Math.cos(a-c.yaw))*.5,3)*Math.exp(-Math.abs(h)*1.6);
    const exposure=.78+.22*clamp((s.altitude_deg+8)/20,0,1);
    const air=[.59+.29*warm,.666+.115*warm,.72-.012*warm].map(x=>x*exposure);
    const colors=[air.map((x,i)=>x*[.52,.62,.74][i]),air,air.map(x=>x*.74)];
    const rgb=colors.map(c=>"rgb("+c.map(n=>Math.round(n*255)).join(",")+")");
    const horizon=clamp(.5+Math.tan(c.pitch)/(2*Math.tan(c.fov*rad/2)),.03,.97);
    return {bend:s.curve?(1-s.refraction)/12742000:0,air,sun,haze:terrainMode.km?3.912/(terrainMode.km*1000):s.fog/1e6,rgb,horizon,css:"linear-gradient("+rgb[0]+","+rgb[1]+" "+horizon*100+"%,"+rgb[2]+")"}
  };

  function lines(){
    const eye=cameraEye(cam),{forward,up,right}=cameraBasis(cam),l=v.light(cam);
    const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0);
    const focal=540/Math.tan(cam.fov*rad/2);
    const project=p=>{
      const d=sub(p,eye);d[2]-=l.bend*(d[0]**2+d[1]**2);
      const z=dot(d,forward),k=focal/(cam.ortho?cam.dist:z);
      return [dot(d,right)*k,540-dot(d,up)*k,z]
    };
    function span(points){
      const pts=points.map(project).filter(p=>p[2]>.1);
      if(!pts.length)return "画外";
      const ys=pts.map(p=>p[1]),xs=pts.map(p=>p[0]),w=S().wide?1280:960;
      const lo=Math.min(...ys),hi=Math.max(...ys);
      if(hi<0||lo>1080||Math.min(...xs)>w||Math.max(...xs)<-w)return "画外";
      return (hi-lo).toFixed(1)+" px"+(lo<0||hi>1080?" · 裁切":"")
    }
    const garden=terrainMode.world.city.terrain.find(m=>m.id===D.pv.green_mesh_id).vertices;
    const g=terrainMode.gate(),feet=add(g.anchor_world_m,add(g.protagonist.offset_m,[0,g.door.depth_m/2,.06]));
    const km=Math.hypot(...sub(terrainMode.world.cfg.high===1820?D.pv.visible_green_world:[3000,7900,terrainMode.world.cfg.high-46],eye))/1000;
    return [(cam.ortho?"正交":cam.fov.toFixed(1)+"°  ·  "+(focal*36/1920).toFixed(1)+" mm")+
      "   曲率"+(S().curve?"开":"关")+"   ☉ "+S().azimuth_deg+"°",
      "绿带投影 "+km.toFixed(1)+" km / "+span(garden)+"   主角 "+span([feet,add(feet,[0,0,1.6])]),
      terrainMode.id.replace("p","′")+"  D "+g.platform.elevation_m+" m · 顶 "+terrainMode.world.cfg.high+" m · "+(terrainMode.km?terrainMode.km+" km":"原雾值")]
  }
  v.read=()=>{
    readout.textContent=lines().join("\n");
    S().current=pose();sliders[0]();
    if(!v.playing)persist()
  };
  const byName=name=>S().bookmarks.find(b=>b.name===name);
  function menus(selected){
    const p=S().path;
    for(const [id,key] of [["vList",null],["vStart","start"],["vMid","control"],["vFinish","end"]]){
      const el=$(id);el.replaceChildren();
      if(key==="control")el.add(new Option("无 · 直线",""));
      for(const b of S().bookmarks)el.add(new Option(b.name,b.name));
      el.value=key?p[key]:selected||S().bookmarks[0]?.name||"";
      if(key)el.onchange=()=>{stop();p[key]=el.value;persist()}
    }
    $("vSec").value=p.seconds;$("vEase").value=p.easing;
    $("vSec").onchange=e=>{p.seconds=clamp(+e.target.value,.5,120);e.target.value=p.seconds;persist()};
    $("vEase").onchange=e=>{p.easing=e.target.value;persist()};
  }
  function stop(){
    cancelAnimationFrame(v.timer);v.playing=false;$("vPlay").textContent="播放"
  }
  $("vSave").onclick=()=>{
    stop();const name=$("vName").value.trim();
    if(!name||byName(name))return msg("请填写未使用的书签名");
    S().bookmarks.push(pose(name));menus(name);persist();$("vName").value="";msg("已保存 · "+name)
  };
  $("vLoad").onclick=()=>{stop();const b=byName($("vList").value);if(b)apply(b)};
  $("vDelete").onclick=()=>{
    stop();const s=S(),k=$("vList").value;s.bookmarks=s.bookmarks.filter(b=>b.name!==k);
    for(const n of ["start","control","end"])if(s.path[n]===k)s.path[n]=n==="control"?"":s.bookmarks[0]?.name||"";
    menus();persist();msg("已删除 · "+k)
  };
  function sample(t){
    const p=S().path,a=byName(p.start),b=byName(p.end),m=byName(p.control);
    if(!a||!b||a===b||[a,m,b].some(q=>q?.ortho)){msg("请选择两个不同的透视书签");return false}
    if(p.easing==="smooth")t=t*t*(3-2*t);
    const lerp=(x,y)=>x+(y-x)*t;
    const angle=(x,y)=>x+Math.atan2(Math.sin((y-x)*rad),Math.cos((y-x)*rad))/rad*t;
    const mix=(x,y,f=lerp)=>({eye_m:x.eye_m.map((n,i)=>lerp(n,y.eye_m[i])),yaw_deg:angle(x.yaw_deg,y.yaw_deg),pitch_deg:f(x.pitch_deg,y.pitch_deg),distance_m:f(x.distance_m,y.distance_m),fov_y_deg:f(x.fov_y_deg,y.fov_y_deg),ortho:false});
    apply(m?mix(mix(a,m),mix(m,b)):mix(a,b));return true
  }
  $("vTime").oninput=e=>{stop();sample(+e.target.value)};
  $("vPlay").onclick=()=>{
    if(v.playing){stop();persist();return}
    stopFly(false);if(!sample(0))return;
    v.playing=true;$("vPlay").textContent="停止";const start=performance.now();
    function tick(now){
      const t=clamp((now-start)/(1000*S().path.seconds),0,1);
      $("vTime").value=t;sample(t);
      if(t<1)v.timer=requestAnimationFrame(tick);else stop()
    }
    v.timer=requestAnimationFrame(tick)
  };
  function download(blob,name){
    const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
  }
  $("vExport").onclick=()=>{
    S().current=pose();persist();download(new Blob([JSON.stringify(v.data,null,2)],{type:"application/json"}),"gate_vista.json")
  };
  $("vOpen").onclick=()=>$("vImport").click();
  $("vImport").onchange=async e=>{
    try{
      const d=JSON.parse(await e.target.files[0].text());validate(d);
      stop();v.data=d;v.dirty=true;terrainMode.set(terrainMode.id);sync();menus();apply(S().current);persist();msg("已导入 · 仅本机暂存")
    }catch{msg("导入失败 · 请检查两字段、参数与书签引用")}
    e.target.value=""
  };
  v.capture=(notes=false)=>{
    const c=document.createElement("canvas"),w=c.width=S().wide?2560:1920,h=c.height=1080,x=c.getContext("2d");
    space.width=w;space.height=h;drawGL(space,state,cam);
    const l=v.light(cam),gradient=x.createLinearGradient(0,0,0,h);
    l.rgb.forEach((color,i)=>gradient.addColorStop([0,l.horizon,1][i],color));
    x.fillStyle=gradient;x.fillRect(0,0,w,h);x.drawImage(space,0,0);
    if(notes){
      x.strokeStyle="#e0e2d999";x.lineWidth=3;x.strokeRect(2,2,w-4,h-4);
      x.fillStyle="#112429dd";x.fillRect(24,24,720,122);x.fillStyle="#eeede4";x.font='21px "Microsoft YaHei"';
      lines().forEach((t,i)=>x.fillText(t,44,61+32*i))
    }
    schedule();return c
  };
  $("vPng").onclick=()=>{
    const s=S(),name=($("vList").value||"vista").replace(/[\\/:*?"<>|]/g,"_");
    v.capture().toBlob(blob=>download(blob,name+"_"+cam.fov.toFixed(1)+"deg_"+(s.curve?"curve":"flat")+"_az"+s.azimuth_deg+"_"+(s.wide?2560:1920)+".png"))
  };
  function quick(x,y,z,yaw,pitch,dist,fov=35){
    stop();apply({eye_m:[6000+x,8997.5+y,z],yaw_deg:yaw,pitch_deg:pitch,distance_m:dist,fov_y_deg:fov,ortho:false})
  }
  $("vWalk").onclick=()=>{const [x,y]=G().protagonist.offset_m;quick(x+4,y-1,1.33,-76,-6,4.1)};
  $("vTop").onclick=()=>quick(40,62,46,-148,-36,70,60);
  $("vEnd").onclick=()=>{const [x,y]=G().protagonist.offset_m;quick(x-.8,y-26,5.8,1.8,-3.9,26)};
  v.leave=()=>{
    stop();stopFly(false);v.active=state.vista=false;
    $("vPanel").hidden=frameBox.hidden=true;$("atlas").classList.remove("framing");
    space.style.width=space.style.height="";press($("vistaToggle"),false);
    Object.assign(state.layers,v.oldLayers)
  };
  $("vistaToggle").onclick=()=>{
    const gate=D.cameras.find(p=>p.id==="gate");
    if(v.active){choose(gate);return}
    choose(gate);v.oldLayers={...state.layers};Object.assign(state.layers,{terrain:true,buildings:true,zones:true});
    v.active=state.vista=v.dirty=true;
    $("atlas").classList.add("framing");$("vPanel").hidden=frameBox.hidden=false;
    press($("vistaToggle"),true);$("sheet").textContent="PV 03　/　内缘远望";press($("model"),false);
    terrainMode.set(terrainMode.id,true);sync();menus();apply(S().current);$("vPanel").parentElement.scrollTop=0;
    msg("暂定 · 本机暂存，换电脑前请导出")
  };
  try{
    let d=JSON.parse(localStorage.getItem(storage));
    if(!d){
      const old=copy(base);
      Object.assign(old.gate_blockout.door,{width_m:32,height_m:28,open_height_m:28});
      d=JSON.parse(localStorage.getItem(keyFor(old)));
      if(d&&JSON.stringify(d.gate_blockout.door)===JSON.stringify(old.gate_blockout.door))
        d.gate_blockout.door=copy(base.gate_blockout.door);
    }
    if(d){validate(d);v.data=d}
  }catch{msg("未载入暂存")}
  return v
})();
