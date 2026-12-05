/* Metric scene renderer. Vertex positions are in metres in the shared ENU frame. */
const D = JSON.parse(document.getElementById("contract").textContent);
const byId = Object.fromEntries(D.levels.map(l=>[l.id,l]));
const origins = {};
function origin(level) {
  if(!origins[level.id]) {
    const p=level.parent?origin(byId[level.parent]):[0,0,0];
    origins[level.id]=level.origin_m.map((v,i)=>v+p[i]);
  }
  return origins[level.id];
}
const add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]);
function pointIn(p,poly) {
  let yes=false;
  for(let i=0,j=poly.length-1;i<poly.length;j=i++){
    const a=poly[i],b=poly[j];
    if((a[1]>p[1])!==(b[1]>p[1]) && p[0]<(b[0]-a[0])*(p[1]-a[1])/(b[1]-a[1])+a[0])yes=!yes;
  }return yes;
}
const overrides={route:"#efa872",rail:"#efca87",utility:"#77a8ae",road:"#a4a29a",pv:"#e8b781"};
function cat(kind){
  if(kind==="route"||kind==="pv"||kind==="protagonist")return "route";
  if(kind==="rail"||kind==="station"||kind==="platform")return "rail";
  if(kind==="contour")return "terrain";
  return "network";
}
function eachLevel(current){
  return current==="campus"?[byId.district,byId.campus]:current==="district"?[byId.district,byId.campus]:D.levels;
}
function area(poly){return Math.abs(poly.reduce((s,a,i)=>{let b=poly[(i+1)%poly.length];return s+a[0]*b[1]-a[1]*b[0]},0))/2}
function bounds(poly){const xs=poly.map(p=>p[0]),ys=poly.map(p=>p[1]);return [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)]}
const colorCache={};
function rgb(hex) {
  if(!colorCache[hex]){const v=parseInt(hex.slice(1),16);colorCache[hex]=[(v>>16)/255,((v>>8)&255)/255,(v&255)/255]}
  return colorCache[hex];
}
/* Ear clipping also handles the notched industrial parcels. */
function triangulate(points) {
  const cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  const idx=points.map((_,i)=>i),result=[];
  if(points.reduce((s,a,i)=>{const b=points[(i+1)%points.length];return s+a[0]*b[1]-b[0]*a[1]},0)<0)idx.reverse();
  while(idx.length>2){
    let done=false;
    for(let j=0;j<idx.length;j++){
      const a=idx[(j+idx.length-1)%idx.length],b=idx[j],c=idx[(j+1)%idx.length];
      if(cross(points[a],points[b],points[c])<.000001)continue;
      if(idx.some(k=>k!==a&&k!==b&&k!==c&&cross(points[a],points[b],points[k])>=0&&cross(points[b],points[c],points[k])>=0&&cross(points[c],points[a],points[k])>=0))continue;
      result.push([a,b,c]);idx.splice(j,1);done=true;break;
    }
    if(!done)break;
  }return result;
}
let gl,program,vertexBuffer,uniforms,vertexCount=0,geomKey="";
let navBoxes=[];
function cameraBasis(cam){
  const sy=Math.sin(cam.yaw),cy=Math.cos(cam.yaw),sp=Math.sin(cam.pitch),cp=Math.cos(cam.pitch);
  return {forward:[sy*cp,cy*cp,sp],right:[cy,-sy,0],up:[-sy*sp,-cy*sp,cp]};
}
function unexaggerate(v,cam){return [v[0],v[1],v[2]/cam.exag]}
function cameraEye(cam){return sub(cam.target,unexaggerate(cameraBasis(cam).forward.map(v=>v*cam.dist),cam))}
function halfViewHeight(cam){return cam.dist*Math.tan(cam.fov*Math.PI/360)}

function initGL(canvas){
  gl=canvas.getContext("webgl",{alpha:true,antialias:true,preserveDrawingBuffer:true});
  if(!gl)throw Error("当前浏览器未启用 WebGL。可继续查看 2D 总图，或用支持 WebGL 的浏览器打开本文件。");
  const vs=`attribute vec3 pos,ink,normal;uniform vec3 sun;uniform float bend,twilight;uniform vec3 eye,right,up,forward;uniform vec2 lens,clip;uniform float exaggeration,orthographic;varying vec3 col;varying float depth;varying highp vec3 relative;
  void main(){vec3 d=pos-eye;d.z-=dot(d.xy,d.xy)*bend;d.z*=exaggeration;float z=dot(d,forward);gl_Position=vec4(dot(d,right)*lens.x,dot(d,up)*lens.y,clip.x*z+clip.y,orthographic>.5?1.:z);col=ink;
  if(twilight>0.5){
    float direct=max(0.,dot(normal,sun));
    float sky=0.48+0.24*normal.z;
    col=ink*(sky*vec3(.86,.94,1.)+direct*vec3(.56,.51,.46));
  }depth=z;relative=d;}`;
  const logDepth=gl.getExtension("EXT_frag_depth");
  const fs=(logDepth?"#extension GL_EXT_frag_depth : enable\n":"")+`precision highp float;varying vec3 col;varying highp float depth;varying highp vec3 relative;uniform highp float haze,meteo;uniform vec3 air;
  void main(){float fog=clamp(1.-exp(-(meteo>.5?length(relative):max(depth,0.))*haze),0.,meteo>.5?1.:0.78);gl_FragColor=vec4(mix(col,air,fog),1.);`+
  (logDepth?"gl_FragDepthEXT=log2(1.+max(0.,depth))/log2(650001.);":"")+"}";
  function shader(type,source){const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));return s}
  program=gl.createProgram();gl.attachShader(program,shader(gl.VERTEX_SHADER,vs));gl.attachShader(program,shader(gl.FRAGMENT_SHADER,fs));
  gl.linkProgram(program);if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));gl.useProgram(program);
  vertexBuffer=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,vertexBuffer);
  for(const [k,offset] of [["pos",0],["ink",12],["normal",24]]){const i=gl.getAttribLocation(program,k);gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,3,gl.FLOAT,false,36,offset)}
  uniforms=Object.fromEntries("eye right up forward lens clip exaggeration orthographic haze meteo air sun bend twilight".split(" ").map(k=>[k,gl.getUniformLocation(program,k)]));
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);
}
function buildScene(state){
  const out=[],{level,layers,gateOpen,preset}=state;navBoxes=[];
  const panorama=preset?.role==="gate"||preset?.role==="terrace";
  const world=state.vista?terrainMode.world:null,alt=world?.rim,audit=state.audit;
  let tag="base";
  function face(a,b,c,hex,shade=1){
    if(audit)return audit.face(a,b,c,hex,tag);
    const ink=rgb(hex);
    let nx=0,ny=0,nz=1;
    if(state.vista){
      const u=sub(b,a),v=sub(c,a);
      nx=u[1]*v[2]-u[2]*v[1];ny=u[2]*v[0]-u[0]*v[2];nz=u[0]*v[1]-u[1]*v[0];
      const n=Math.hypot(nx,ny,nz)||1; nx/=n;ny/=n;nz/=n;shade=1;
    }
    for(const pt of [a,b,c])out.push(pt[0],pt[1],pt[2],ink[0]*shade,ink[1]*shade,ink[2]*shade,nx,ny,nz);
  }
  // Split long ground edges before bending. A single basin-wide chord can
  // otherwise sag kilometres below its interior and expose sky between blocks.
  function ground(a,b,c,color){
    if(state.vista){
      const e2=(p,q)=>(p[0]-q[0])**2+(p[1]-q[1])**2;
      const ab=e2(a,b),bc=e2(b,c),ca=e2(c,a),longest=Math.max(ab,bc,ca);
      if(longest>6000**2){
        if(longest===bc)[a,b,c]=[b,c,a];
        else if(longest===ca)[a,b,c]=[c,a,b];
        const mid=a.map((x,i)=>(x+b[i])/2);
        ground(a,mid,c,color);ground(mid,b,c,color);return
      }
    }
    face(a,b,c,color)
  }
  function flat(poly,z,o,color){for(const idx of triangulate(poly))ground(...idx.map(i=>[poly[i][0]+o[0],poly[i][1]+o[1],z+o[2]]),color)}
  function box(pt,size,hex,name){
    if(audit)return audit.box(pt,size,hex,tag);
    const [x,y,z]=pt,[w,d,h]=size;
    if(name)navBoxes.push({name,center:[x,y,z+h/2],size});
    const a=[x-w/2,y-d/2,z],b=[x+w/2,y-d/2,z],c=[x+w/2,y+d/2,z],e=[x-w/2,y+d/2,z];
    const roof=[a,b,c,e].map(p=>[p[0],p[1],p[2]+h]);
    [a,b,c,e].forEach((p,i,base)=>{let j=(i+1)%4,light=[.72,.60,.83,.92][i];face(p,base[j],roof[j],hex,light);face(p,roof[j],roof[i],hex,light)});
    face(...roof.slice(0,3),hex,1.10);face(roof[0],roof[2],roof[3],hex,1.10);
  }
  function strip(path,width,col,o,lift=0,offset=0){
    for(let i=1;i<path.length;i++){
      let a=add(path[i-1],o),b=add(path[i],o);
      let len=Math.hypot(b[0]-a[0],b[1]-a[1]);if(!len)continue;
      let u=[-(b[1]-a[1])/len,(b[0]-a[0])/len,0],n=u.map(v=>v*width/2);
      a=add(a,u.map(v=>v*offset));b=add(b,u.map(v=>v*offset));a[2]+=lift;b[2]+=lift;
      face(add(a,n),sub(a,n),sub(b,n),col);face(add(a,n),sub(b,n),add(b,n),col);
    }
  }
  for(const original of D.levels){
    const city=original.id==="city",camp=original.id==="campus",l=city&&world?world.city:original;
    const o=origin(original).slice();if(!city&&alt)o[2]+=world.cfg.D-byId.district.origin_m[2];
    tag="base";
    if(city && level!=="city"&&!panorama)continue;
    if(level==="city" && !city)continue;
    flat(l.boundary,city?(alt?-200:-5):-.25,o,city?"#405257":camp?"#64716d":"#536361");
    if(layers.zones)for(const z of l.zones)if(!city||!alt||["science","politics","affluent"].includes(z.id))flat(z.polygon,(z.z||0)+.04,o,z.color);
    if(layers.terrain)for(const m of (l.terrain||[])){
      tag=m.tag||(m.id==="garden"?"garden":m.id==="upper_relief"?"high":"base");
      for(let j=0;j<m.triangles.length;j++)ground(...m.triangles[j].map(i=>add(m.vertices[i],o)),m.face_colors[j]);
    }
    if(layers.buildings)for(const b of l.buildings){
      tag=b.kind==="lower_tower"?"housing":b.kind==="industry"?"industry":"building";
      if(state.vista&&(b.kind==="gate_leaf"||["inner_wall_west","inner_wall_east"].includes(b.id)))continue;
      if(b.kind==="gate_leaf"&&gateOpen)continue;
      box(add(b.center,o),b.size,b.color,b.name||b.id);
      if(b.front_channels) {
        const [x,y,z]=add(b.center,o),f=b.front_channels,s=f.span_m/f.count;
        for(let i=0;i<f.count;i++)box([x-f.span_m/2+(i+.5)*s,y-b.size[1]/2-.16,z+.10],[s*.76,.3,f.clear_height_m],"#3f5456");
      }
      if(b.kind==="gate_leaf"){
        const [x,y,z]=add(b.center,o),[w,d,h]=b.size;
        box([x,y-d/2-.08,z+.35],[w-.21,.12,h-.62],"#536362");
        box([x,y-d/2-.16,z+1.2],[w-.24,.08,.06],"#707a74");
      }
    }
    if(city&&layers.buildings){
      tag="housing";
      const modules=Object.fromEntries(l.building_modules.map(m=>[m.id,m]));
      const gate=D.pv.gate_outside_world;
      for(const f of l.instance_fields){
        let [x,y,z]=f.origin_m,[nx,ny]=f.repeat,m=modules[f.module],[dx,dy]=m.period_m;
        function member(i,j,b){
          const a=alt?world.relief.reliefMember(f,i,j,b):{center:add([x+i*dx,y+j*dy,z],b.center),size:b.size,color:b.color};
          if(a)box(a.center,a.size,a.color,"下层住宅 · 体块")
        }
        if(audit&&!audit.field(x,y,nx*dx,ny*dy))continue;
        const close=audit||panorama&&Math.abs(x-gate[0])<7000&&Math.abs(y-gate[1])<4700;
        if(close){
          for(let j=0;j<ny;j++)for(let i=0;i<nx;i++)for(const b of m.buildings)member(i,j,b);
        }else if(panorama){
          // Select actual members on successively wider spacings in distant blocks.
          // Broad aggregate roofs work on an orbital survey but flatten an eye-level skyline.
          const dyGate=Math.abs(y-gate[1]),dxGate=Math.abs(x-gate[0]);
          if(dyGate>110000||dxGate>68000)continue;
          const stride=dyGate<26000&&dxGate<24000?1:dyGate<55000?2:3;
          const members=dyGate<15000&&dxGate<13000?[0,3,5,8,11,14]:[0,6,12];
          for(let j=0;j<ny;j+=stride)for(let i=0;i<nx;i+=stride)for(const k of members){
            const b=m.buildings[(k+i+j)%m.buildings.length];member(i,j,b);
          }
        }else{
          for(let k=0;k<3;k++)box([x+(k+.5)*nx*dx/3,y+ny*dy/2,z],[nx*dx*.28,ny*dy*.88,78+k*21],f.color,"下层街区 · 远景简模");
        }
      }
      if(layers.zones&&level==="city"){
        const ind=byId.district;flat(ind.boundary,15,origin(ind),"#ca9666");
      }
    }
    for(const s of l.lines){
      if(!layers[cat(s.kind)])continue;
      if(panorama||(["track","entrance"].includes(preset?.id)&&s.kind!=="road"))continue;
      const reviewLift=city?9:camp?.22:.52;
      strip(s.points,city?220:camp?1.4:s.kind==="route"?10:13,s.color||"#86938c",o,reviewLift);
    }
    if(l.rail&&layers.rail&&!panorama){
      strip(l.rail.points,5.2,"#485557",o,.26);
      for(const offset of [-.76,.76])strip(l.rail.points,.17,"#a4afa9",o,.34,offset);
    }
    if(city&&layers.route&&level==="city"&&!panorama)for(const m of l.markers.filter(a=>a.kind==="pv"))box(add(m.at,[0,0,50]),[840,840,150],"#d5a16c");
  }
  tag="foreground";
  if(audit){gateForeground(terrainMode.gate(),box,face);return}
  const v=new Float32Array(out);gl.bindBuffer(gl.ARRAY_BUFFER,vertexBuffer);vertexCount=v.length/9;
  gl.bufferData(gl.ARRAY_BUFFER,v.byteLength+(state.vista?2000000:0),gl.STATIC_DRAW);
  gl.bufferSubData(gl.ARRAY_BUFFER,0,v);
  if(state.vista){
    out.length=0;
    const staticBoxes=navBoxes.length;
    vista.rebuild=()=>{
      navBoxes.length=staticBoxes;
      out.length=0;
      const g=terrainMode.gate();
      gateForeground(g,box,face);
      const [x,y]=g.protagonist.offset_m;
      navBoxes.push({name:"主角",center:add(g.anchor_world_m,[x,y+g.door.depth_m/2,.86]),size:[.55,.48,1.6]});
      gl.bufferSubData(gl.ARRAY_BUFFER,v.byteLength,new Float32Array(out));
      vista.count=out.length/9;vista.dirty=false;
    };
    vista.dirty=true;
  }
}
function drawGL(canvas,state,cam){
  if(!gl)initGL(canvas);
  const key=[state.vista?terrainMode.revision:0,!!state.vista,state.level,state.preset?.id,state.gateOpen,...Object.values(state.layers)].join("|");
  if(geomKey!==key){buildScene(state);geomKey=key}
  const w=canvas.width,h=canvas.height,zx=cam.exag;
  const {forward,right,up}=cameraBasis(cam),eye=cameraEye(cam),ortho=!!cam.ortho;
  const f=1/Math.tan(cam.fov*Math.PI/360)/(ortho?cam.dist:1),near=Math.max(.1,Math.min(cam.dist*.0005,24)),far=650000;
  const pv=state.preset?.role==="gate"||state.preset?.role==="terrace",air=rgb(pv?"#9ba6a1":"#839393");
  canvas.style.background=pv?"linear-gradient(#808f97,#b5c1ba 49%,#a2afaa)":"linear-gradient(#70858b,#aabaab)";
  const light=state.vista?vista.light(cam):null;
  gl.uniform1f(uniforms.meteo,state.vista&&terrainMode.km?1:0);
  gl.uniform1f(uniforms.twilight,light?1:0);
  gl.uniform1f(uniforms.bend,light?light.bend:0);
  if(light){
    if(vista.dirty)vista.rebuild();
    gl.uniform3fv(uniforms.sun,light.sun);
    canvas.style.background=light.css;
  }
  gl.viewport(0,0,w,h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  for(const [k,v] of Object.entries({eye,right,forward,up,air:light?light.air:air}))gl.uniform3fv(uniforms[k],v);
  gl.uniform2f(uniforms.lens,f*h/w,f);gl.uniform2f(uniforms.clip,ortho?2/(far-near):(far+near)/(far-near),ortho?-(far+near)/(far-near):-2*far*near/(far-near));
  gl.uniform1f(uniforms.orthographic,ortho?1:0);
  gl.uniform1f(uniforms.exaggeration,zx);gl.uniform1f(uniforms.haze,light?light.haze:pv?.0000075:state.level==="city"?.0000006:.000008);
  gl.drawArrays(gl.TRIANGLES,0,vertexCount+(light?vista.count:0));
}
