// Shared relief for R0′, R1 and R2. Metres, +Y north. Parcel locations do
// not follow the bay shape: only the south-edge clipping mask differs.
function makeRelief(c,city,rim){
  const meshes=[],buildings=[],zones=structuredClone(city.zones),fields=[];
  const zone=id=>zones.find(q=>q.id===id),hot=c.high===1820;
  zone("lower").polygon=rim.lower;
  const make=(id,tag)=>{const m={id,tag,vertices:[],triangles:[],face_colors:[]};meshes.push(m);return m};
  function quad(m,a,b,d,e,ink){
    const k=m.vertices.length;m.vertices.push(a,b,d,e);m.triangles.push([k,k+1,k+2],[k,k+2,k+3]);m.face_colors.push(ink,ink)
  }
  const high=c.high,H=make("terraces","high"),garden=make("garden","garden");
  const deck={politics:high,science:high-22,affluent:high-46,upper_plaza:high};
  let basePoly;
  if(hot){
    meshes.length=0;meshes.push(...city.terrain.filter(m=>m.id==="upper_relief"||m.id.startsWith("garden")));
    basePoly=city.terrain[0].vertices.slice(0,72).map(v=>v.slice(0,2))
  }else{
    // Shared ring edges make the green slope the terrain itself, never a decal.
    // The front of the top terrace is still 95.9 km from the gate.
    const crest=high-46;
    function ring(t,z){
      const w=(c.baseWidth+(c.topWidth-c.baseWidth)*t)/2,x=450,y=900+7000*t;
      return [[x-w+600,y+420],[-3900,y],[3000,y],[10100,y],[x+w-600,y+380],
        [x+w,y+1450],[x+w,23400+4200*(1-t)],[x+w-2300,25800+5000*(1-t)],
        [x-7400,25200+5200*(1-t)],[x-w,23200+4200*(1-t)],[x-w,y+1450]].map(p=>[...p,z])
    }
    let previous=ring(0,0);basePoly=previous.map(v=>v.slice(0,2));zone("high").polygon=basePoly;
    const drop=c.greenDrop-46;
    for(const [t,z] of [[.18,(crest-drop)*.55],[.24,(crest-drop)*.55],[.42,crest-drop],[.5,crest-drop],[.68,crest-drop*.5],[.75,crest-drop*.5],[1,crest]]){
      const next=ring(t,z);
      for(let i=0;i<next.length;i++){
        const j=(i+1)%next.length,green=t>.42&&[1,2].includes(i);
        quad(green?garden:H,previous[i],previous[j],next[j],next[i],green?"#809972":z===previous[i][2]?"#737f76":"#596862")
      }
      previous=next
    }
    const center=[450,16000,crest];
    for(let i=0;i<previous.length;i++){
      const k=H.vertices.length;H.vertices.push(previous[i],previous[(i+1)%previous.length],center);
      H.triangles.push([k,k+1,k+2]);H.face_colors.push("#788377")
    }
    for(const id of ["politics","affluent","science","upper_plaza"]){
      const poly=id==="upper_plaza"?[[2500,8200],[4500,8200],[4500,10500],[2500,10500]]:zone(id).polygon;
      if(id!=="upper_plaza")zone(id).z=deck[id];
      if(deck[id]===crest)continue;
      for(let i=0;i<4;i++){
        const a=poly[i],b=poly[(i+1)%4];
        quad(H,[...a,crest],[...b,crest],[...b,deck[id]],[...a,deck[id]],"#616e6c")
      }
      quad(H,...poly.map(p=>[...p,deck[id]]),"#77846f")
    }
  }
  const tau=2*Math.PI;
  const wave=(x,y)=>c.amplitude*(.52*Math.sin(tau*(x+1900)/14200)+.33*Math.cos(tau*(y-3800)/10800)+.15*Math.sin(tau*(x+y)/19000));
  const groundAt=(x,y)=>wave(x,y)*Math.max(0,Math.min(1,(y-rim.footY(x)-c.buffer)/2700));
  const maxY=rim.footY(0)+c.buffer;
  const terrain=make("lower_relief","ground"),pads=make("street_pads","ground");
  const cell=1500,startX=-132000,startY=-91500,nx=178,ny=151;
  const grid=(i,j)=>j*nx+i;
  for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){
    const x=startX+i*cell,y=startY+j*cell;
    terrain.vertices.push([x,y,groundAt(x,y)]);
    if(i&&j&&[[x,y],[x-cell,y],[x,y-cell],[x-cell,y-cell]].every(p=>pointIn(p,city.boundary))){
      const k=grid(i,j);terrain.triangles.push([k-nx-1,k,k-nx],[k-nx-1,k-1,k]);terrain.face_colors.push("#405357","#405357")
    }
  }
  // Cut the coarse surface under each pad. The pad and building bases share
  // exactly one Z. Skirts meet the cut surface, including along field borders.
  function pad(x,y,w,d,z){
    const corners=[[x,y],[x+w,y],[x+w,y+d],[x,y+d]];
    quad(pads,...corners.map(p=>[...p,z]),"#43565a");
    for(let j=Math.max(0,Math.floor((y-startY)/cell));j<=Math.min(ny-1,Math.ceil((y+d-startY)/cell));j++)
      for(let i=Math.max(0,Math.floor((x-startX)/cell));i<=Math.min(nx-1,Math.ceil((x+w-startX)/cell));i++){
        const p=terrain.vertices[grid(i,j)];p[2]=Math.min(z-.3,p[2])
      }
    for(let i=0;i<4;i++){
      const a=corners[i],b=corners[(i+1)%4];
      quad(pads,[...a,z],[...b,z],[...b,z-54],[...a,z-54],"#394d52")
    }
  }
  const valid=(x,y)=>y>=maxY&&pointIn([x,y],rim.lower)&&!pointIn([x,y],basePoly);
  for(const b of city.buildings){
    const q=structuredClone(b),[x,y]=q.center;
    if(q.kind==="lower_tower"){
      if(!valid(x,y-q.size[1]/2))continue;
      q.center[2]=Math.round(groundAt(x,y));pad(x-q.size[0]/2-2,y-q.size[1]/2-2,q.size[0]+4,q.size[1]+4,q.center[2])
    }else if(!hot&&q.kind in deck)q.center[2]=deck[q.kind]+.06;
    buildings.push(q)
  }
  for(const f of city.instance_fields){
    const [x0,y0]=f.origin_m;
    // Preserve arterial gaps while staggering local cross streets.
    const x=x0+Math.round(110*Math.sin(y0*.00073)),y=y0+Math.round(80*Math.sin(x0*.0013));
    const w=f.repeat[0]*420,d=f.repeat[1]*390;
    if(![[x,y],[x+w,y],[x,y+d],[x+w,y+d],[x+w/2,y+d/2]].every(p=>valid(...p)))continue;
    const z=Math.round(groundAt(x+w/2,y+d/2));
    pad(x,y,w,d,z);
    const intensity=.86+.26*Math.max(0,1-Math.hypot(x,y-16000)/52000)+.12*Math.cos(x/3400)*Math.sin(y/4800);
    fields.push({...f,origin_m:[x,y,z],intensity})
  }
  function reliefMember(f,i,j,b){
    const [x,y,z]=f.origin_m;
    return {center:[x+i*420+b.center[0],y+j*390+b.center[1],z],size:[b.size[0],b.size[1],Math.round(b.size[2]*f.intensity)],color:b.color}
  }
  return {meshes,buildings,zones,fields,groundAt,reliefMember,basePoly}
}
