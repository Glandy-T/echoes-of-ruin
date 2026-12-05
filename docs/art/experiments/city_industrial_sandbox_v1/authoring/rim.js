// Sweep the same civil section along a plan polyline. XY metres, +Y basinward.
function makeRim(c,city){
  const y0=-88002.5,lip=c.platform+c.apron,D=c.D;
  const section=[[0,D],[lip,D],[lip,D-c.wall]];
  const count=Math.ceil((D-c.wall)/c.rise),dz=(D-c.wall)/count;
  // Overall grade includes the benches. Compress them only if the inputs
  // would otherwise require an overhanging face; report the effective value.
  const run=D/Math.tan(c.slope*Math.PI/180)/count,bench=Math.min(c.bench,run*.9);
  for(let i=0;i<count;i++){
    section.push([lip+i*run+bench,D-c.wall-i*dz],[lip+(i+1)*run,D-c.wall-(i+1)*dz])
  }
  const foot=lip+run*count;
  section.push([foot+c.buffer,0]);
  const offset=foot+c.buffer-lip;
  const base=y0+lip;
  // Half bay, traced from the projects's eastern boundary toward the basin.
  // The wide arc doubles back in X, so it cannot be represented by y=f(x).
  const half=[[6000,base]];
  if(c.id==="R1"){
    const a0=Math.asin(6000/c.radius);
    for(let i=1;i<=64;i++){
      const t=a0+(2.18-a0)*i/64;
      half.push([c.radius*Math.sin(t),base+c.radius*(Math.cos(a0)-Math.cos(t))])
    }
    const [x,y]=half.at(-1);
    half.push([x+900,y+1200],[x+3500,y+1400],[x+6500,y],[39100,base+31900],[43100,base+12500]);
  }else if(c.id==="R2"){
    for(let i=1;i<=28;i++){
      const t=i/28;
      half.push([6000+(c.width/2-6000)*(1-(1-t)**3)+750*t**8,base+c.depth*t*t*(3-2*t)])
    }
    half.push([10200,base+c.depth],[13100,base+c.depth-900],[18300,base+4300],[23000,base+1000]);
  }
  // Each end rejoins a different existing vertex of the irregular south rim.
  const old=city.zones.find(z=>z.id==="lower").polygon;
  const curve=[...half.slice().reverse().map(([x,y])=>[-x,y]),...half];
  curve.unshift([-55000,base]);curve.push([50000,base+6200]);
  const tangent=(a,b)=>{const x=b[0]-a[0],y=b[1]-a[1],n=Math.hypot(x,y);return [x/n,y/n]};
  const normals=curve.map((p,i)=>{
    const a=i?tangent(curve[i-1],p):tangent(p,curve[1]),b=i+1<curve.length?tangent(p,curve[i+1]):a;
    if(!i)return [-b[1],b[0]];
    const k=1+a[0]*b[0]+a[1]*b[1];return [-(a[1]+b[1])/k,(a[0]+b[0])/k]
  });
  const point=(i,d)=>curve[i].map((x,k)=>x+normals[i][k]*d);
  const lower=[...old.slice(0,49),...curve.map((_,i)=>point(i,offset)),...old.slice(60)];
  const meshes=[],buildings=[];
  function addMesh(id,tag,vertices,triangles,colors){
    meshes.push({id,tag,vertices,triangles,face_colors:typeof colors==="string"?triangles.map(()=>colors):colors})
  }
  const shelf=[...curve,[50000,-99500],[-55000,-99500]].reverse();
  addMesh("rim_deck","rim",shelf.map(p=>[...p,D-.12]),triangulate(shelf),"#51605f");
  for(let i=1;i<curve.length;i++){
    const side=curve[i][0]<=-6000?"left":curve[i-1][0]>=6000?"right":"rim";
    const v=[],f=[],inks=[];
    for(const [d,z] of section.slice(1))for(const j of [i-1,i])v.push([...point(j,d-lip),z]);
    for(let j=2;j<v.length;j+=2){
      f.push([j-2,j-1,j],[j,j-1,j+1]);
      const ink=j===2?"#465359":j%4?"#526467":"#707d78";inks.push(ink,ink)
    }
    addMesh("revetment_"+i,side,v,f,inks);
  }
  const box=(id,x,y,z,w,d,h,color)=>buildings.push({id,center:[x,y,z],size:[w,d,h],color,kind:"industry"});
  // Fill the entire wing footprint rather than drawing a camera-facing strip.
  for(let j=0;j<65;j++)for(let i=-62;i<=62;i++){
    const x=i*800+180*Math.sin(j),y=base-7200+j*910;
    if(Math.abs(x)<6500||!pointIn([x,y],shelf)||!pointIn([x,y],city.boundary))continue;
    if(![-290,290].every(dx=>[-260,260].every(dy=>pointIn([x+dx,y+dy],shelf))))continue;
    const n=Math.abs(i*71+j*19),key=i+"_"+j;
    box("works_"+key,x,y,D,340+n%160,240+n%110,35+n%52,"#586567");
    box("warehouse_"+key,x,y+284,D,265,126,25+n%12,"#687572");
    if(n%4===0)box("stack_"+key,x+265,y,D,30,30,108+n%52,"#445157")
  }
  // Landing, enclosed return flights and lift stops at the profile's ledges.
  for(let i=2;i<section.length-1;i+=2){
    const [u,z]=section[i],prev=section[i-2],y=y0+u;
    box("lift_"+i,-27,y+2,z,7,6,prev[1]-z,"#505f63");
    const x=(i%4?1:-1)*22;
    if(i>2)box('landing_'+i,x-52,y0+(u+prev[0])/2+5,prev[1]-.3,5,u-prev[0]+4,3.3,'#536063');
    const v=[],f=[];
    for(const [X,Z] of [[x,prev[1]],[-x,z]])for(const Y of [-2,2])for(const dz of [0,3])v.push([X-52,y+Y+5,Z+dz]);
    for(const [a,b] of [[0,1],[1,3],[3,2],[2,0]])f.push([a,b,b+4],[a,b+4,a+4]);
    addMesh("flight_"+i,"rim",v,f,"#65716e");
  }
  return {lower,meshes,buildings,section,bench,maxWall:c.wall,footY:()=>y0+foot,edgeY:()=>base}
}
