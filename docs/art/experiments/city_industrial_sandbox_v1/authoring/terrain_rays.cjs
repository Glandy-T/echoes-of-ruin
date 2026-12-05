// Offline geometric audit. Stream every visible-direction housing instance, not
// just the interactive atlas LOD. Rays pass through the centres of output pixels.
const fs=require("node:fs"),path=require("node:path"),vm=require("node:vm");
const root=path.resolve(__dirname,"..");
const data=require("../sandbox_layout.json"),settings=require("../terrain_variants.json");
const src=n=>fs.readFileSync(path.join(__dirname,n+".js"),"utf8");
const api=vm.runInNewContext([src("render"),src("foreground"),src("rim"),src("relief"),src("terrain").split("const terrainMode=")[0],
 'const terrainMode={gate:()=>({...D.gate_blockout,variant:terrainMode.world.cfg.id,anchor_world_m:[0,-88004,terrainMode.world.cfg.D],platform:{...D.gate_blockout.platform,elevation_m:terrainMode.world.cfg.D}})};({terrainMode,terrainWorld,buildScene,area,D,byId})'
].join("\n"),{document:{getElementById:()=>({textContent:JSON.stringify(data)})},structuredClone,console,Math});
const {terrainMode,terrainWorld,buildScene,area,byId}=api;
const rad=Math.PI/180,W=1920,H=1080,bend=(1-settings.review.refraction)/12742000;
const shot=data.shot_blocks.bookmarks.at(-1),az=shot.yaw_deg*rad,tilt=shot.pitch_deg*rad;
const sy=Math.sin(az),cy=Math.cos(az),sp=Math.sin(tilt),cp=Math.cos(tilt);
const env=data.shot_blocks,a=env.azimuth_deg*rad,h=env.altitude_deg*rad;
const sun=[Math.sin(a)*Math.cos(h),Math.cos(a)*Math.cos(h),Math.sin(h)];
const warm=((1+Math.cos(a-az))*.5)**3*Math.exp(-Math.abs(h)*1.6),exposure=.78+.22*Math.min(1,Math.max(0,(env.altitude_deg+8)/20));
const air=[.59+.29*warm,.666+.115*warm,.72-.012*warm].map(x=>x*exposure);
const colors=new Map(),inks=[];
function shade(hex,nx,ny,nz){
  const key=hex+"/"+[nx,ny,nz].map(x=>Math.round(x*1000)).join("/");
  if(colors.has(key))return colors.get(key);
  const direct=Math.max(0,nx*sun[0]+ny*sun[1]+nz*sun[2]),sky=.48+.24*nz;
  const c=[0,1,2].map(i=>parseInt(hex.slice(1+2*i,3+2*i),16)/255*(sky*[.86,.94,1][i]+direct*[.56,.51,.46][i]));
  const index=inks.push(c)-1;colors.set(key,index);return index
}
const tags=["sky","garden","housing","left","right","high","ground","rim","industry","building","foreground","base"];
const round=x=>Math.round(x*1000)/1000;
function audit(cfg){
  const world=terrainMode.world=terrainWorld(cfg,byId.city);
  const city=world.city,eye=[shot.eye_m[0]-6000,shot.eye_m[1]-97000,cfg.D+shot.eye_m[2]];
  const planes=settings.review.fovs.map(fov=>{
    const f=540/Math.tan(fov*rad/2);
    return {fov,f,z:new Float64Array(W*H).fill(Infinity),tag:new Uint8Array(W*H),color:new Uint32Array(W*H),bare:new Uint8Array(W*H)}
  });
  let houses=0;
  const cuts=[],roofs=[];
  // Clip triangles against the near plane, bin by screen-space edge crossings,
  // then intersect each covered ray with the triangle plane (t = n·A / n·ray).
  function tri(A,B,C,tag,ink){
    if(A[2]<=.1||B[2]<=.1||C[2]<=.1){
      const list=[],pts=[A,B,C];
      for(let i=0;i<3;i++){
        const p=pts[i],q=pts[(i+1)%3];
        if(p[2]>.1)list.push(p);
        if((p[2]>.1)!==(q[2]>.1)){
          const t=(.101-p[2])/(q[2]-p[2]);
          list.push([p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1]),.101])
        }
      }
      for(let i=2;i<list.length;i++)tri(list[0],list[i-1],list[i],tag,ink);
      return
    }
    const ux=B[0]-A[0],uy=B[1]-A[1],uz=B[2]-A[2],vx=C[0]-A[0],vy=C[1]-A[1],vz=C[2]-A[2];
    const nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx,d=nx*A[0]+ny*A[1]+nz*A[2];
    const x0=A[0]/A[2],x1=B[0]/B[2],x2=C[0]/C[2],y0=-A[1]/A[2],y1=-B[1]/B[2],y2=-C[1]/C[2];
    const yMin=Math.min(y0,y1,y2),yMax=Math.max(y0,y1,y2),xMin=Math.min(x0,x1,x2),xMax=Math.max(x0,x1,x2);
    for(const p of planes){
      const f=p.f;
      if(xMin*f>=960||xMax*f< -960||yMin*f>=540||yMax*f< -540)continue;
      const stop=Math.min(H,Math.ceil(539.5+f*yMax));
      for(let j=Math.max(0,Math.ceil(539.5+f*yMin));j<stop;j++){
        const y=(j-539.5)/f;
        let l=Infinity,r=-Infinity;
        if((y0>y)!==(y1>y)){l=r=x0+(y-y0)*(x1-x0)/(y1-y0)}
        if((y1>y)!==(y2>y)){const u=x1+(y-y1)*(x2-x1)/(y2-y1);l=Math.min(l,u);r=Math.max(r,u)}
        if((y2>y)!==(y0>y)){const u=x2+(y-y2)*(x0-x2)/(y0-y2);l=Math.min(l,u);r=Math.max(r,u)}
        const end=Math.min(W,Math.ceil(959.5+f*r));
        for(let i=Math.max(0,Math.ceil(959.5+f*l));i<end;i++){
          const k=j*W+i,t=d/(nx*(i-959.5)/f-ny*y+nz);
          if(tag===1)p.bare[k]=1;
          if(t>.1&&t<p.z[k]){p.z[k]=t;p.tag[k]=tag;p.color[k]=ink}
        }
      }
    }
  }
  function camera(x,y,z){
    x-=eye[0];y-=eye[1];z-=eye[2]+bend*(x*x+y*y);
    const t=x*sy+y*cy;
    return [x*cy-y*sy,z*cp-t*sp,t*cp+z*sp]
  }
  function face(a,b,c,hex,key){
    if(["ground","rim","base","garden","high","left","right"].includes(key)){
      const q=[];
      for(const [p,r] of [[a,b],[b,c],[c,a]]){
        const x=(p[0]-eye[0])*cy-(p[1]-eye[1])*sy,y=(r[0]-eye[0])*cy-(r[1]-eye[1])*sy;
        if((x>0)!==(y>0)){const t=x/(x-y);q.push([(p[1]+t*(r[1]-p[1])-eye[1])/cy,p[2]+t*(r[2]-p[2])])}
      }
      if(q.length===2&&Math.max(q[0][0],q[1][0])>0&&Math.min(q[0][0],q[1][0])<110000)cuts.push([key,...q.sort((a,b)=>a[0]-b[0])])
    }
    const u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]);
    const nx=u[1]*v[2]-u[2]*v[1],ny=u[2]*v[0]-u[0]*v[2],nz=u[0]*v[1]-u[1]*v[0],n=Math.hypot(nx,ny,nz)||1;
    tri(camera(...a),camera(...b),camera(...c),tags.indexOf(key),shade(hex,nx/n,ny/n,nz/n))
  }
  function field(x,y,w,d){
    const far=y+d-eye[1];return far>0&&x-eye[0]<far*.63+500&&x+w-eye[0]>-far*.57-500
  }
  function box(pt,size,hex,key){
    const [x,y,z]=pt,w=size[0]/2,d=size[1]/2,top=z+size[2];
    if(!field(x-w,y-d,w*2,d*2))return;
    if(key==="housing"){
      houses++;
      const a=Math.max((x-w-eye[0])/sy,(y-d-eye[1])/cy,0),b=Math.min((x+w-eye[0])/sy,(y+d-eye[1])/cy);
      if(a<b&&a<100000)roofs.push([a,b,top,z])
    }
    const k=tags.indexOf(key);
    const A=camera(x-w,y-d,z),B=camera(x+w,y-d,z),C=camera(x+w,y+d,z),E=camera(x-w,y+d,z);
    const F=camera(x-w,y-d,top),G=camera(x+w,y-d,top),I=camera(x+w,y+d,top),J=camera(x-w,y+d,top);
    function quad(a,b,c,d,nx,ny,nz){const ink=shade(hex,nx,ny,nz);tri(a,b,c,k,ink);tri(a,c,d,k,ink)}
    if(y-d>eye[1])quad(A,B,G,F,0,-1,0);
    if(y+d<eye[1])quad(C,E,J,I,0,1,0);
    if(x-w>eye[0])quad(E,A,F,J,-1,0,0);
    if(x+w<eye[0])quad(B,C,I,G,1,0,0);
    if(top<=eye[2]+bend*((x-eye[0])**2+(y-eye[1])**2))quad(F,G,I,J,0,0,1)
  }
  buildScene({level:"district",layers:{terrain:true,buildings:true,zones:true},vista:true,gateOpen:true,preset:{role:"gate"},audit:{box,face,field}});
  const high=city.terrain.filter(m=>m.tag==="high"||m.id==="upper_relief").flatMap(m=>m.vertices);
  const angles=high.map(p=>Math.atan2(p[0]-eye[0],p[1]-eye[1])-az);
  const lo=Math.min(...angles),hi=Math.max(...angles);
  const green=cuts.filter(c=>c[0]==="garden").flatMap(c=>c.slice(1)).sort((p,q)=>p[0]-q[0]);
  const bottom=green[0],top=green.at(-1);
  const ang=(t,z)=>Math.atan2(z-eye[2]-bend*t*t,t);
  let roof=-Math.PI/2,range=null;
  for(const [a,b,z] of roofs)for(const d of [a,b]){
    const theta=ang(d,z);if(d<bottom[0]&&theta>roof){roof=theta;range=d}
  }
  const minVisible=Math.max(roof,...cuts.filter(c=>c[0]!=="garden").flatMap(c=>c.slice(1)).filter(p=>p[0]>0&&p[0]<bottom[0]-.01).map(p=>ang(...p)));
  const metrics={variant:cfg.id,D:cfg.D,crest:cfg.high,eye,lower_km2:round(area(world.rim?.lower||city.zones[0].polygon)/1e6),
    change_km2:round((area(world.rim?.lower||city.zones[0].polygon)-area(byId.city.zones[0].polygon))/1e6),
    housing_boxes_tested:houses,industries:world.rim?.buildings.length||0,max_wall_m:world.rim?.maxWall||0,
    high_angle_deg:round((hi-lo)/rad),roof_horizon_deg:round(roof/rad),roof_range_m:round(range),
    green_base_axis_m:bottom.map(round),green_top_axis_m:top.map(round),
    green_base_hidden_m:round(Math.max(0,eye[2]+Math.tan(minVisible)*bottom[0]+bend*bottom[0]**2-bottom[1])),views:{},failures:[]};
  for(const p of planes){
    const counts=[0,0,0,0,0],max=[0,0,0,0,0],columns=[0,0,0,0,0];
    let axis=0,uncovered=0;const pairs=[];
    for(let x=0;x<W;x++){
      const n=[0,0,0,0,0];let g=-1;
      for(let y=0;y<H;y++){
        const i=y*W+x,k=p.tag[i];uncovered+=p.bare[i];
        if(k>0&&k<=4){n[k]++;counts[k]++}
        if(k===1)g=i;
        if(k===2&&g>=0){pairs.push([g,i]);g=-1}
      }
      if(x===960)axis=n[1];
      for(const k of [1,3,4]){max[k]=Math.max(max[k],n[k]);if(n[k])columns[k]++}
    }
    const delta={};
    for(const km of settings.visibility_km){
      const means=[[0,0,0],[0,0,0]];
      for(const pair of pairs)pair.forEach((k,j)=>{
        const r=p.z[k]*Math.hypot(1,(k%W-959.5)/p.f,(Math.floor(k/W)-539.5)/p.f);
        const transmit=Math.exp(-3.912*r/(km*1000));
        const color=inks[p.color[k]];
        for(let c=0;c<3;c++)means[j][c]+=Math.round(255*Math.min(1,air[c]+(color[c]-air[c])*transmit))/pairs.length
      });
      delta[km]=pairs.length?{deltaE00:round(de00(...means.map(lab))),rgb:means.map(m=>m.map(round))}:null
    }
    const side=i=>({visible:!!counts[i],height_px:max[i],area_px:counts[i],columns:columns[i]});
    metrics.views[p.fov]={green_px:max[1],green_axis_px:axis,green_area_px:counts[1],unoccluded_area_px:uncovered,
      roof_y_px:round(540-Math.tan(roof-tilt)*p.f),high_width_pct:round(100*(Math.min(960,p.f*Math.tan(hi))-Math.max(-960,p.f*Math.tan(lo)))/W),
      left:side(3),right:side(4),paired_columns:pairs.length,visibility_km:delta}
  }
  if(metrics.views[15].green_px<4)metrics.failures.push("15° 绿带不足 4 px");
  if(metrics.high_angle_deg>25)metrics.failures.push("高地张角超过 25°");
  if(["R1","R2"].includes(cfg.id)&&!metrics.views[35].left.visible&&!metrics.views[35].right.visible)metrics.failures.push("35° 两侧均未入镜");
  if(metrics.max_wall_m>80)metrics.failures.push("连续垂直墙高超过 80 m");
  fs.writeFileSync(path.join(process.argv[2],cfg.id+".json"),JSON.stringify({cuts,roofs,section:world.rim?.section,metrics}));
  console.log(cfg.id,metrics.lower_km2,metrics.high_angle_deg,metrics.views[15].green_px,metrics.views[35].left,metrics.views[35].right,metrics.failures);
  return metrics
}
// D65 sRGB -> CIELAB and CIEDE2000, unit weights.
function lab(rgb){
 const [r,g,b]=rgb.map(c=>c/255).map(c=>c<=.04045?c/12.92:((c+.055)/1.055)**2.4);
 const [x,y,z]=[(.4124564*r+.3575761*g+.1804375*b)/.95047,.2126729*r+.7151522*g+.072175*b,(.0193339*r+.119192*g+.9503041*b)/1.08883].map(t=>t>(6/29)**3?Math.cbrt(t):t*841/108+4/29);
 return [116*y-16,500*(x-y),200*(y-z)]
}
function de00([l,a,b],[m,c,d]){
 const ratio=x=>Math.sqrt(x**7/(x**7+25**7));
 const g=1+.5*(1-ratio((Math.hypot(a,b)+Math.hypot(c,d))/2));
 const u=Math.hypot(g*a,b),v=Math.hypot(g*c,d),h=(Math.atan2(b,g*a)/rad+360)%360,j=(Math.atan2(d,g*c)/rad+360)%360;
 const dh=u*v?((j-h+540)%360-180):0;
 const H=!u||!v?h+j:(h+j+(Math.abs(h-j)<=180?0:h+j<360?360:-360))/2;
 const L=(l+m)/2,C=(u+v)/2,cos=n=>Math.cos(n*rad);
 const T=1-.17*cos(H-30)+.24*cos(2*H)+.32*cos(3*H+6)-.2*cos(4*H-63);
 const x=(m-l)/(1+.015*(L-50)**2/Math.sqrt(20+(L-50)**2)),y=(v-u)/(1+.045*C),z=2*Math.sqrt(u*v)*Math.sin(dh*rad/2)/(1+.015*C*T);
 return Math.sqrt(x*x+y*y+z*z-2*ratio(C)*Math.sin(60*rad*Math.exp(-(((H-275)/25)**2)))*y*z)
}
if(Math.abs(de00([50,2.6772,-79.7751],[50,0,-82.7485])-2.0425)>.0001)throw Error("DE00");
fs.mkdirSync(process.argv[2],{recursive:true});
const rows=settings.variants.filter(v=>!process.argv[3]||v.id===process.argv[3]).map(v=>audit({...settings.defaults,...v}));
if(rows.length===4)fs.writeFileSync(path.join(root,"terrain_readings.json"),JSON.stringify({resolution:[W,H],curvature:true,refraction:.13,z_exaggeration:1,rows},null,2)+"\n");
