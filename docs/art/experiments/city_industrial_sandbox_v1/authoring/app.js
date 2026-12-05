const $=id=>document.getElementById(id), map=$("map"), space=$("space"), ctx=map.getContext("2d");
const titles={city:"盆地总图",district:"序章工业区",campus:"一期休眠园区"};
const covers={city:"都市圏 · 盆地地形与都市网络",district:"工業区 · 职员输送与序章动线",campus:"休眠施設 · 一期总平面"};
const layerNames={zones:"功能分区",buildings:"建筑体块",rail:"轨道站点",route:"主角／PV 路线",terrain:"地形等高线",network:"干线／管网"};
const state={level:"city",mode:"2d",layers:Object.fromEntries(Object.keys(layerNames).map(k=>[k,true])),preset:null,gateOpen:true,gateStep:2};
const view={x:0,y:0,scale:1};let cam,hit=[],frame=0;
let navSelection=null,fly=false,flySpeed=1,flyFrame=0,flyLast=0;const flyKeys=new Set();
const stationList=byId.district.rail.station_ids.map(id=>byId.district.markers.find(p=>p.id===id));
const levels=Object.values(byId),metrics=D.metrics;
const fmt=(n,d=2)=>Number(n).toLocaleString("en-US",{maximumFractionDigits:d});
function selected(s){$("selection").textContent=s}
function world(l,p){return add(origin(l),[p[0],p[1],p[2]||0])}
function screen(p){return [map.clientWidth/2+(p[0]-view.x)*view.scale,map.clientHeight/2-(p[1]-view.y)*view.scale]}
function poly(path,o,fill,stroke,width=1,close=true){
  if(!path.length)return;ctx.beginPath();path.forEach((p,i)=>{const q=screen([p[0]+o[0],p[1]+o[1]]);i?ctx.lineTo(...q):ctx.moveTo(...q)});
  if(close)ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke()}
}
function circle(x,y,r,ink,outline){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=ink;ctx.fill();if(outline){ctx.lineWidth=1.5;ctx.strokeStyle=outline;ctx.stroke()}}
function label(x,y,text,ink="#e3e9e3",align="left",size=12){
  ctx.font="500 "+size+"px 'Yu Gothic UI','Microsoft YaHei',sans-serif";ctx.textAlign=align;ctx.lineJoin="round";ctx.lineWidth=3.8;ctx.strokeStyle="#27373af0";
  ctx.strokeText(text,x,y);ctx.fillStyle=ink;ctx.fillText(text,x,y);ctx.textAlign="left";
}
function fit(){
  const l=byId[state.level],b=bounds(l.boundary),o=origin(l);
  view.x=o[0]+(b[0]+b[2])/2;view.y=o[1]+(b[1]+b[3])/2;
  view.scale=Math.min((map.clientWidth||$("surface").clientWidth)*.88/(b[2]-b[0]),($("surface").clientHeight)*.85/(b[3]-b[1]));
}
function drawPlan(){
  const w=map.clientWidth,h=map.clientHeight;
  const dpr=map.width/w;ctx.setTransform(dpr,0,0,dpr,0,0);ctx.fillStyle="#1d2c31";ctx.fillRect(0,0,w,h);hit=[];
  const l=byId[state.level],o=origin(l),city=l.id==="city",camp=l.id==="campus",L=state.layers;
  const grid=nice(95/view.scale),top=screen([0,0]);ctx.strokeStyle="#344247";ctx.lineWidth=.65;ctx.beginPath();
  for(let x=(top[0]%(grid*view.scale)+grid*view.scale)%(grid*view.scale);x<w;x+=grid*view.scale){ctx.moveTo(x,0);ctx.lineTo(x,h)}
  for(let y=(top[1]%(grid*view.scale)+grid*view.scale)%(grid*view.scale);y<h;y+=grid*view.scale){ctx.moveTo(0,y);ctx.lineTo(w,y)}ctx.stroke();
  function drawBoxes(obj,off){
    if(!L.buildings)return;
    for(const b of obj.buildings){
      const q=screen([off[0]+b.center[0]-b.size[0]/2,off[1]+b.center[1]+b.size[1]/2]),bw=b.size[0]*view.scale,bh=b.size[1]*view.scale;
      if(q[0]>w||q[1]>h||q[0]+bw<0||q[1]+bh<0||bw<.2)continue;
      ctx.fillStyle=b.color;ctx.fillRect(q[0],q[1],Math.max(.5,bw),Math.max(.5,bh));
      if(bw>8&&bh>5){ctx.strokeStyle="#a9b5ab88";ctx.lineWidth=.65;ctx.strokeRect(q[0],q[1],bw,bh)}
      if(camp&&obj===l&&b.size[0]>190&&b.size[0]<197&&b.size[2]===60)label(q[0]+bw/2,q[1]+bh/2+4,b.id.slice(-1).toUpperCase(),"#f0eee3","center",13);
    }
  }
  for(const obj of eachLevel(l.id)){
    if(city&&obj.id!=="city"&&obj.id!=="district")continue;
    const off=origin(obj),isCity=obj.id==="city",isDetail=city&&obj.id==="district";
    poly(obj.boundary,off,isDetail?"#b38a63":isCity?"#394b4e":"#394b50",isDetail?"#ffd09a":"#96a7a0",1.35);
    if(isDetail)continue;
    if(L.zones){
      for(const z of obj.zones){poly(z.polygon,off,z.color,"#80918b77",.8)}
    }
    if(isCity){
      if(L.buildings)for(const f of obj.instance_fields){
        const m=obj.building_modules.find(m=>m.id===f.module),q=screen(f.origin_m);
        ctx.fillStyle=f.color;ctx.fillRect(q[0],q[1]-f.repeat[1]*m.period_m[1]*view.scale,
          Math.max(.8,f.repeat[0]*m.period_m[0]*view.scale-.7),Math.max(.8,f.repeat[1]*m.period_m[1]*view.scale-.7));
      }
      if(L.terrain)for(const m of obj.terrain){
        for(let i=0;i<m.triangles.length;i++){const tri=m.triangles[i].map(k=>m.vertices[k]);poly(tri,off,m.face_colors[i],null)}
        if(m.id==="upper_relief"){for(let j=0;j<3;j++)poly(m.vertices.slice(j*72,(j+1)*72),off,null,"#bac2a67f",.9)}
      }
      if(L.zones)for(const z of obj.zones.filter(z=>["affluent","science","politics"].includes(z.id)))poly(z.polygon,off,z.color,null);
    }
    drawBoxes(obj,off);
    for(const s of obj.lines){
      if(!L[cat(s.kind)])continue;
      ctx.setLineDash(["route","pv","protagonist"].includes(s.kind)?[5,4]:s.kind==="utility"?[2,4]:[]);
      poly(s.points,off,null,overrides[s.kind]||s.color,["route","pv"].includes(s.kind)?1.75:s.kind==="road"?.95:1.2,false);
    }ctx.setLineDash([]);
    if(obj.rail&&L.rail)poly(obj.rail.points,off,null,"#f3c180",2.8,false);
    if(obj.rail&&L.route){
      const route=obj.lines.find(s=>s.kind==="route");
      ctx.save();ctx.translate(3,0);ctx.setLineDash([4,4]);poly(route.points,off,null,"#eb987b",1.8,false);ctx.restore();
    }
    for(const m of obj.markers){
      if(m.kind==="station"&&!L.rail || m.kind==="pv"&&!L.route || m.kind==="metabolic"&&!L.network)continue;
      if(!["pv","station","metabolic"].includes(m.kind))continue;
      const [x,y]=screen(world(obj,m.at));
      if(x<-14||x>w+14||y<-14||y>h+14)continue;
      if(m.kind==="pv"){
        circle(x,y,7,"#273738","#ecb77b");label(x,y+3,String(m.sequence),"#ffcf8c","center",10);
      }else if(m.kind==="station"){
        circle(x,y,camp?4:3.2,"#23383c","#f7ca8f");
        if(camp)label(x+8,y-7,m.name,"#f1cf98");
      }else{ctx.strokeStyle="#9ec5cb";ctx.lineWidth=1;ctx.strokeRect(x-3,y-3,6,6)}
      hit.push({x,y,m,obj});
    }
  }
  if(city){
    const q=screen(D.pv.gate_outside_world);ctx.strokeStyle="#f1b778";ctx.strokeRect(q[0]-9,q[1]-1,18,11);
    label(q[0]+14,q[1]+14,"序章工业区 ↗","#ffce92");
    if(L.zones){
      for(const a of l.cartographic_labels)label(...screen(a.at),a.name,"#e0e8db","center",13);
    }
  }else if(!camp&&L.zones){
    for(const z of l.zones){const b=bounds(z.polygon),q=screen(world(l,[(b[0]+b[2])/2,(b[1]+b[3])/2]));
      if((b[2]-b[0])*view.scale>62)label(q[0],q[1],z.name.split("／")[0],"#f0ede2","center",11)}
    const q=screen(world(byId.campus,[0,0]));if(L.buildings)label(q[0]-5,q[1]+16,"一期园区 ↗","#ffe3aa","center",11);
  }
  const scale=nice(Math.min(108,w/5)/view.scale),sw=scale*view.scale,x=16,y=h-20;
  ctx.fillStyle="#1b2b2fec";ctx.fillRect(x-6,y-24,sw+18,38);
  ctx.strokeStyle="#e4eadd";ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(x,y-5);ctx.lineTo(x,y);ctx.lineTo(x+sw,y);ctx.lineTo(x+sw,y-5);ctx.stroke();
  label(x,y-8,scale>=1000?fmt(scale/1000)+" km":fmt(scale)+" m","#e4eadd","left",11);
  label(w-18,23,"↑ N","#d0dbd4","right",12);
}
function nice(n){const k=10**Math.floor(Math.log10(n)),q=n/k;return (q>=5?5:q>=2?2:1)*k}
function sizeCanvases(){
  const p=state.vista?vista.fit():$("surface").getBoundingClientRect(),r=Math.min(2,devicePixelRatio||1);
  for(const c of [map,space]){const w=Math.round(p.width*r),h=Math.round(p.height*r);if(w&&h&&(c.width!==w||c.height!==h)){c.width=w;c.height=h}}
}
function draw(){
  frame=0;if($("atlas").hidden)return;sizeCanvases();$("error").hidden=true;
  if(state.mode==="2d"){drawPlan();return}
  try{drawGL(space,state,cam);if(state.vista)vista.read()}catch(e){$("error").textContent=e.message;$("error").hidden=false;console.error(e)}
}
function schedule(){if(!frame)frame=requestAnimationFrame(draw)}
function press(el,on){el.setAttribute("aria-pressed",String(on))}
function setCamera(p){
  stopFly(false);navSelection=null;
  const o=origin(byId[p.level]),cfg=state.gateStep<2&&p.role==="gate"?p.inside_view:p;
  const target=add(o,cfg.target_m),e=cfg.eye_m,exag=p.z_exaggeration||1;
  const d=sub(cfg.target_m,e);d[2]*=exag;
  cam={target,dist:Math.hypot(...d),yaw:Math.atan2(d[0],d[1]),pitch:Math.atan2(d[2],Math.hypot(d[0],d[1])),fov:p.fov_y_deg,exag,ortho:false};
}
function choose(p){if(state.vista)vista.leave();state.level=p.level;state.mode="3d";state.preset=p;state.gateOpen=true;state.gateStep=2;setCamera(p);refresh();selected(p.note);space.focus({preventScroll:true})}
function overview(id){return byId[id].overview_camera||D.cameras.find(p=>p.level===id)}
function level(id){state.level=id;state.preset=null;state.gateOpen=true;state.gateStep=2;
  if(state.mode==="3d"){choose(overview(id));return}fit();refresh();selected("点击分区或标记查看。")}
function mode(m){if(state.vista&&m==="3d")return choose(state.preset);if(state.vista)vista.leave();if(m==="3d"){if(state.mode!=="3d")choose(overview(state.level));return}stopFly(false);navSelection=null;state.mode=m;state.preset=null;fit();refresh()}
function refresh(){
  const k=state.level,p=state.preset;
  $("heading").textContent=titles[k];$("sheet").textContent=covers[k];
  $("infoTitle").textContent=({"city":"盆地与三圈层","district":"外周至内缘","campus":"站台与管理楼"})[k];
  $("info").textContent=D.review[k];$("legend").replaceChildren();
  for(const [s,c] of D.legends[k]){const div=document.createElement("div");div.className="key";const dot=document.createElement("i");dot.className="sw";dot.style.background=c;div.append(dot,document.createTextNode(s));$("legend").append(div)}
  if(k==="city"){
    for(const m of byId.city.markers.filter(m=>m.kind==="pv")){
      const b=document.createElement("button");b.className="areaBtn";b.textContent=["①","②","③","④"][m.sequence-1]+" "+m.name;
      b.onclick=()=>selected(m.name+"　眼位 "+m.at.join(", ")+" m；朝向 "+m.look_at_m.join(", ")+" m。");
      $("legend").append(b);
    }
  }
  document.querySelectorAll("[data-level]").forEach(b=>press(b,b.dataset.level===k));
  document.querySelectorAll("[data-preset]").forEach(b=>press(b,b.dataset.preset===p?.id));
  press($("plan"),state.mode==="2d");press($("model"),state.mode==="3d");
  map.hidden=state.mode!=="2d";space.hidden=!map.hidden;$("gate").hidden=p?.role!=="gate";
  $("gate").textContent=["开门 · 原位看盆地","跨出门槛","回到门内 · 关门"][state.gateStep];
  updateNavHelp();
  if(!map.hidden)$("metric").textContent=k==="city"?"≈ 300 km":k==="district"?fmt(metrics.district_km2)+" km²":fmt(metrics.campus_km2,4)+" km²";
  if(state.mode==="3d"&&!state.vista)$("metric").textContent+=" · 曲率关";
  schedule();
}
function zoom(f,x,y){
  if(state.mode==="3d"){cam.dist=Math.max(1,Math.min(420000,cam.dist/f))}
  else{const base=view.scale,ns=Math.max(.00015,Math.min(9,base*f));view.scale=ns;if(x!==undefined){
    view.x+=(x-map.clientWidth/2)*(1/base-1/ns);view.y-=(y-map.clientHeight/2)*(1/base-1/ns)}}
  schedule();
}
function pick(x,y){
  const l=byId[state.level],o=origin(l);
  const nearby=hit.filter(t=>Math.hypot(t.x-x,t.y-y)<11).sort((a,b)=>Math.hypot(a.x-x,a.y-y)-Math.hypot(b.x-x,b.y-y))[0];
  if(nearby){const m=nearby.m;selected(m.name+"　"+m.at.map(v=>fmt(v,1)).join(" / ")+" m（"+titles[nearby.obj.id]+" 坐标）");return}
  const pt=[view.x+(x-map.clientWidth/2)/view.scale,view.y-(y-map.clientHeight/2)/view.scale];
  const child=l.id==="city"?byId.district:l.id==="district"?byId.campus:null;
  if(child&&pointIn(sub(pt,origin(child)),child.boundary)){level(child.id);return}
  const lp=sub(pt,o),z=[...l.zones,...(l.support_parcels||[])].reverse().find(z=>pointIn(lp,z.polygon));
  const b=l.buildings.find(b=>Math.abs(lp[0]-b.center[0])<=b.size[0]/2&&Math.abs(lp[1]-b.center[1])<=b.size[1]/2);
  if(b){selected((b.name||b.id)+"　"+b.size.map(v=>fmt(v,1)).join(" × ")+" m");return}
  if(z)selected(z.name+"　"+fmt(area(z.polygon)/1e6,3)+" km²");
}

/* Blender-style navigation. All edits are camera-only; no layout data is mutated. */
const clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
function updateNavHelp(){
  const active=state.mode==="3d";
  for(const id of ["projection","focusView","flyView","homeView"])$(id).hidden=!active;
  $("focusView").disabled=!navSelection;
  if(!active){$("help").textContent="拖动平移 · 滚轮缩放 · 点击查看";return}
  $("projection").textContent=cam.ortho?"正交":"透视";
  press($("projection"),cam.ortho);press($("flyView"),fly);
  $("flyView").textContent=fly?"退出飞行":"自由飞行";
  const gate=state.vista?"取景 ｜ ":state.preset?.role==="gate"?["门内 · 关闭","门内 · 开启","门外 · 开启"][state.gateStep]+" ｜ ":"";
  $("help").textContent=gate+(fly?"拖动鼠标看向四周 · WASD 移动 · Q/E 升降 · 滚轮调速 · Esc 退出":"中键旋转 · Shift+中键平移 · Ctrl+中键/滚轮缩放 · 左键选中心 · 小键盘 . / F 聚焦 · 1/3/7/5 标准视图 · Shift+` 飞行");
  $("metric").textContent=fly?"速度 "+fmt(flySpeed,1)+" m/s":(cam.ortho?"ORTHO":"PERSP")+" / Z ×"+cam.exag+" / "+fmt(cam.fov,0)+"°";
}
function moveTarget(v){cam.target=add(cam.target,v);schedule()}
function panCamera(dx,dy){
  const {right,up}=cameraBasis(cam);
  const mpp=2*halfViewHeight(cam)/Math.max(1,space.clientHeight);
  moveTarget(unexaggerate(right.map((v,i)=>(-dx*v+dy*up[i])*mpp),cam));
}
// Freeze the pivot once per gesture. Store the pivot-to-target vector in
// view coordinates so an off-axis selection stays under the same screen pixel.
function orbitAnchor(x,y){
  const ray=rayAt(x,y),basis=cameraBasis(cam);
  let pivot=navSelection?.center;
  if(!pivot){
    let t=Infinity;
    for(const box of navBoxes)t=Math.min(t,hitBox(ray,box));
    // A distant skyline must never turn a local orbit into a kilometre dolly.
    if(t<.2||t>cam.dist*3)return null;
    pivot=ray.o.map((v,i)=>v+t*ray.d[i]);
  }
  const offset=sub(cam.target,pivot);offset[2]*=cam.exag;
  const axes=["right","up","forward"];
  const local=axes.map(k=>basis[k].reduce((sum,n,i)=>sum+n*offset[i],0));
  const depth=cam.dist-local[2];
  if(depth<=.1||depth>cam.dist*3)return null;
  const half=(cam.ortho?cam.dist:depth)*Math.tan(cam.fov*Math.PI/360);
  if(Math.abs(local[0])>half*space.clientWidth/space.clientHeight+.01||Math.abs(local[1])>half+.01)return null;
  return ()=>{const next=cameraBasis(cam);
    const delta=pivot.map((_,i)=>axes.reduce((sum,k,j)=>sum+next[k][i]*local[j],0));
    cam.target=add(pivot,unexaggerate(delta,cam));
  };
}
function rotateCamera(dx,dy,lookOnly=false,anchor=null){
  const eye=lookOnly?cameraEye(cam):null;
  // Turntable: pull the near side with the mouse. Fly rotates the gaze instead.
  const speed=lookOnly?.006:.003*Math.min(1,Math.tan(cam.fov*Math.PI/360)/Math.tan(35*Math.PI/360));
  cam.yaw+=dx*speed;
  cam.pitch=clamp(cam.pitch-dy*(lookOnly?.005:speed),-Math.PI/2,Math.PI/2);
  if(eye)cam.target=add(eye,unexaggerate(cameraBasis(cam).forward.map(v=>v*cam.dist),cam));
  else if(anchor)anchor();
  schedule();
}
function toggleProjection(){
  if(fly)stopFly(false);
  cam.ortho=!cam.ortho;updateNavHelp();schedule();
}
function axisView(axis,opposite=false){
  stopFly(false);
  if(axis===1){cam.yaw=opposite?Math.PI:0;cam.pitch=0}
  else if(axis===3){cam.yaw=opposite?Math.PI/2:-Math.PI/2;cam.pitch=0}
  else{cam.yaw=0;cam.pitch=opposite?Math.PI/2:-Math.PI/2}
  cam.ortho=true;updateNavHelp();schedule();
}
function overviewView(){if(state.mode==="3d")choose(overview(state.level));else{fit();schedule()}}
function rayAt(x,y){
  const {right,up,forward}=cameraBasis(cam),eye=cameraEye(cam);
  const nx=2*x/Math.max(1,space.clientWidth)-1,ny=1-2*y/Math.max(1,space.clientHeight),aspect=space.clientWidth/Math.max(1,space.clientHeight);
  const tan=Math.tan(cam.fov*Math.PI/360);
  const delta=right.map((v,i)=>(v*nx*aspect+up[i]*ny)*tan);
  return cam.ortho?{o:add(eye,unexaggerate(delta.map(v=>v*cam.dist),cam)),d:unexaggerate(forward,cam)}
    :{o:eye,d:unexaggerate(add(forward,delta),cam)};
}
function hitBox(ray,b){
  let lo=-Infinity,hi=Infinity;
  for(let i=0;i<3;i++){
    const a=b.center[i]-b.size[i]/2,z=b.center[i]+b.size[i]/2,o=ray.o[i],d=ray.d[i];
    if(Math.abs(d)<1e-12){if(o<a||o>z)return Infinity;continue}
    const t=(a-o)/d,u=(z-o)/d;lo=Math.max(lo,Math.min(t,u));hi=Math.min(hi,Math.max(t,u));
    if(hi<lo)return Infinity;
  }
  return hi<.1?Infinity:lo>=.1?lo:hi;
}
function pick3D(x,y){
  const ray=rayAt(x,y);let nearest=Infinity,best=null;
  for(const b of navBoxes){const t=hitBox(ray,b);if(t<nearest){nearest=t;best=b}}
  // Select a function parcel if no box was hit. It is a plan-level approximation;
  // real buildings take precedence, and no invisible detailed geometry is invented.
  if(!best&&Math.abs(ray.d[2])>1e-9&&state.layers.zones){
    const l=byId[state.level],o=origin(l);
    for(const z of [...l.zones,...(l.support_parcels||[])]){
      const height=o[2]+(z.z||0),t=(height-ray.o[2])/ray.d[2];
      if(t<.1||t>=nearest)continue;
      const pt=ray.o.map((v,i)=>v+t*ray.d[i]);
      if(!pointIn(sub(pt,o),z.polygon))continue;
      const b=bounds(z.polygon);
      nearest=t;best={name:z.name+" · 分区",center:[o[0]+(b[0]+b[2])/2,o[1]+(b[1]+b[3])/2,height],size:[b[2]-b[0],b[3]-b[1],1]};
    }
  }
  navSelection=best;selected(best?best.name+" ｜ "+best.size.map(v=>fmt(v,1)).join(" × ")+" m ｜ F 聚焦":"未选中体块；可继续平移或飞行。");updateNavHelp();
}
function focusSelection(){
  if(!navSelection)return;
  stopFly(false);cam.target=navSelection.center.slice();
  const s=navSelection.size,aspect=space.clientWidth/Math.max(1,space.clientHeight);
  const halfDiag=Math.hypot(s[0],s[1],s[2]*cam.exag)/2;
  cam.dist=clamp(1.3*halfDiag/(Math.tan(cam.fov*Math.PI/360)*Math.min(1,aspect)),1,420000);
  updateNavHelp();schedule();space.focus({preventScroll:true});
}
function stopFly(update=true){
  fly=false;flyKeys.clear();if(flyFrame)cancelAnimationFrame(flyFrame);
  flyFrame=0;flyLast=0;
  if(update&&cam)updateNavHelp();
}
function toggleFly(){
  if(state.mode!=="3d")return;
  if(fly){stopFly();return}
  fly=true;cam.ortho=false;flySpeed=clamp(cam.dist*.08,.5,25000);
  flyKeys.clear();flyLast=0;updateNavHelp();space.focus({preventScroll:true});schedule();
}
function flyTick(t){
  flyFrame=0;if(!fly||!flyKeys.size){flyLast=0;return}
  const dt=flyLast?clamp((t-flyLast)/1000,0,.05):1/60;flyLast=t;
  const {forward,right}=cameraBasis(cam),fw=unexaggerate(forward,cam),n=Math.hypot(...fw),f=fw.map(v=>v/n);
  const k=(a,b)=>(flyKeys.has(a)?1:0)-(flyKeys.has(b)?1:0);
  const a=k("KeyW","KeyS"),b=k("KeyD","KeyA"),z=k("KeyE","KeyQ");
  const v=add(f.map((v,i)=>a*v+b*right[i]),[0,0,z]),len=Math.hypot(...v);
  const mul=flyKeys.has("ShiftLeft")||flyKeys.has("ShiftRight")?4:flyKeys.has("ControlLeft")||flyKeys.has("ControlRight")?.25:1;
  if(len>0)moveTarget(v.map(v=>v/len*flySpeed*mul*dt));
  flyFrame=requestAnimationFrame(flyTick);
}
function key3D(e){
  if(e.code==="Backquote"&&e.shiftKey){e.preventDefault();if(!e.repeat)toggleFly();return}
  if(e.key==="Escape"&&fly){e.preventDefault();stopFly();return}
  if(fly&&["KeyW","KeyA","KeyS","KeyD","KeyQ","KeyE","ShiftLeft","ShiftRight","ControlLeft","ControlRight"].includes(e.code)){
    e.preventDefault();flyKeys.add(e.code);if(!flyFrame)flyFrame=requestAnimationFrame(flyTick);return
  }
  if(e.repeat&&["Numpad5","Digit5","KeyF","NumpadDecimal","Home"].includes(e.code))return;
  if(e.code==="Home"){e.preventDefault();overviewView();return}
  if(e.code==="NumpadDecimal"||e.code==="KeyF"){e.preventDefault();focusSelection();return}
  if(["Numpad5","Digit5"].includes(e.code)){e.preventDefault();toggleProjection();return}
  if(/^(Numpad|Digit)[137]$/.test(e.code)){e.preventDefault();axisView(+e.code.slice(-1),e.ctrlKey);return}
  if(e.key==="+"||e.key==="="||e.key==="-"){e.preventDefault();zoom(e.key==="-"?.8:1.25);return}
  if(e.key.startsWith("Arrow")){e.preventDefault();panCamera(60*((e.key==="ArrowLeft")-(e.key==="ArrowRight")),60*((e.key==="ArrowUp")-(e.key==="ArrowDown")))}
}
for(const c of [map,space]){
  let drag=null;
  c.addEventListener("pointerdown",e=>{
    if(drag||![0,1].includes(e.button))return;
    if(c===space||e.button===1)e.preventDefault();
    c.focus({preventScroll:true});
    let kind=c===map?"map":fly?"look":e.button===1||e.altKey||e.pointerType==="touch"?
      e.ctrlKey?"zoom":e.shiftKey?"pan":"orbit":"select";
    if(c===space&&e.button===0&&e.shiftKey&&!fly)kind="pan";
    const rect=c.getBoundingClientRect();
    const anchor=kind==="orbit"?orbitAnchor(e.clientX-rect.left,e.clientY-rect.top):null;
    drag={x:e.clientX,y:e.clientY,travel:0,kind,id:e.pointerId,anchor};c.setPointerCapture(e.pointerId);
  });
  c.addEventListener("pointermove",e=>{
    if(!drag||drag.id!==e.pointerId)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.travel+=Math.hypot(dx,dy);drag.x=e.clientX;drag.y=e.clientY;
    if(drag.kind==="map"){view.x-=dx/view.scale;view.y+=dy/view.scale;schedule()}
    else if(drag.kind==="pan")panCamera(dx,dy);
    else if(drag.kind==="zoom")zoom(Math.exp(-dy*.012));
    else if(drag.kind==="orbit"||drag.kind==="look")rotateCamera(dx,dy,drag.kind==="look",drag.anchor);
  });
  c.addEventListener("pointerup",e=>{
    if(!drag||drag.id!==e.pointerId)return;
    if(drag.travel<4){
      const r=c.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
      if(drag.kind==="map"&&e.button===0)pick(x,y);
      else if(drag.kind==="select")pick3D(x,y);
    }
    drag=null;
  });
  for(const ev of ["pointercancel","lostpointercapture"])c.addEventListener(ev,()=>{drag=null});
  c.addEventListener("auxclick",e=>{if(e.button===1)e.preventDefault()});
  c.addEventListener("wheel",e=>{
    e.preventDefault();const r=c.getBoundingClientRect();
    const dy=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?c.clientHeight:1);
    const f=Math.exp(clamp(-dy*.0016,-.65,.65));
    if(c===space&&fly){flySpeed=clamp(flySpeed*f,.25,100000);updateNavHelp()}
    else zoom(f,e.clientX-r.left,e.clientY-r.top);
  },{passive:false});
  c.addEventListener("keydown",e=>{
    if(c===space){key3D(e);return}
    if(["+","=","-"].includes(e.key)){e.preventDefault();zoom(e.key==="-"?.8:1.25)}
    else if(e.key.startsWith("Arrow")){e.preventDefault();const x=(e.key==="ArrowRight")-(e.key==="ArrowLeft"),y=(e.key==="ArrowUp")-(e.key==="ArrowDown");view.x+=x*60/view.scale;view.y+=y*60/view.scale;schedule()}
    else if(e.code==="Home"){e.preventDefault();overviewView()}
  });
}
space.addEventListener("dblclick",()=>{if(!fly)focusSelection()});
window.addEventListener("keyup",e=>{flyKeys.delete(e.code);if(!flyKeys.size&&flyFrame){cancelAnimationFrame(flyFrame);flyFrame=0;flyLast=0}});
window.addEventListener("blur",()=>stopFly());
space.addEventListener("blur",()=>{flyKeys.clear();if(flyFrame)cancelAnimationFrame(flyFrame);flyFrame=0;flyLast=0});
$("projection").onclick=()=>{toggleProjection();space.focus({preventScroll:true})};
$("focusView").onclick=focusSelection;
$("flyView").onclick=toggleFly;
$("homeView").onclick=overviewView;
$("plus").onclick=()=>zoom(1.3);$("minus").onclick=()=>zoom(1/1.3);$("reset").onclick=()=>state.preset?choose(state.preset):level(state.level);
$("plan").onclick=()=>mode("2d");$("model").onclick=()=>mode("3d");document.querySelectorAll("[data-level]").forEach(b=>b.onclick=()=>level(b.dataset.level));
$("gate").onclick=()=>{state.gateStep=(state.gateStep+1)%3;state.gateOpen=state.gateStep!==0;setCamera(state.preset);refresh();space.focus({preventScroll:true})};
for(const [k,v] of Object.entries(layerNames)){const lab=document.createElement("label"),b=document.createElement("input");b.type="checkbox";b.checked=true;b.dataset.layer=k;
  b.onchange=()=>{state.layers[k]=b.checked;if(state.mode==="3d"){navSelection=null;updateNavHelp()}schedule()};lab.append(b,document.createTextNode(v));$("layers").append(lab)}
D.cameras.forEach((p,i)=>{const b=document.createElement("button");b.dataset.preset=p.id;const num=document.createElement("i");num.textContent=String(i+1).padStart(2,"0");b.append(num,document.createTextNode(p.name));b.onclick=()=>choose(p);$("presets").append(b)});
for(const z of byId.district.zones.filter(z=>z.target_km2!=null)){
 const tr=document.createElement("tr");for(const v of [z.name,fmt(area(z.polygon)/1e6,3),fmt(z.target_km2)]){const td=document.createElement("td");td.textContent=v;tr.append(td)}$("areas").append(tr)}
for(const t of D.audit_text){const p=document.createElement("p");p.textContent=t;$("audit").append(p)}
for(const m of stationList){const li=document.createElement("li"),i=document.createElement("i"),span=document.createElement("strong");span.textContent=m.name;li.append(i,span);
  const zone=byId.district.zones.find(z=>z.id===m.zone_id);
  if(zone.name.includes("／")){const facility=document.createElement("small");facility.textContent=zone.name.split("／").slice(1).join("／");li.append(facility)}
  if(m.id===D.pv.campus_station){li.className="current";const t=document.createElement("small");t.textContent="現在地";li.append(t)}$("stations").append(li)}
function sign(on){if(on&&state.vista){vista.leave();refresh()}if(on)stopFly(false);$("atlas").hidden=on;$("sign").hidden=!on;press($("atlasTab"),!on);press($("signTab"),on);if(!on)schedule()}
$("atlasTab").onclick=()=>sign(false);$("signTab").onclick=()=>sign(true);
let lastSize="";new ResizeObserver(()=>{const size=$("surface").clientWidth+"/"+$("surface").clientHeight;if(size!==lastSize&&!$("atlas").hidden){lastSize=size;if(state.mode==="2d")fit();schedule()}}).observe($("surface"));
sizeCanvases();fit();refresh();
