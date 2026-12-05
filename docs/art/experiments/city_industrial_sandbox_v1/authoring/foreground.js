/* PV 3 gate foreground greybox.  Shared ENU world metres.  `box` takes a
 * centre XY and a BOTTOM Z.  The gate exterior and basin are +Y. */
function gateForeground(g, box, face) {
  const [ax, ay, az] = g.anchor_world_m;
  const door = g.door, platform = g.platform, stair = g.stair, actor = g.protagonist;
  const exteriorY = ay + door.depth_m / 2;
  const floorTop = platform.elevation_m+.06, slabBottom = floorTop - .40;
  const x0 = ax - platform.width_m / 2, x1 = ax + platform.width_m / 2;
  const y0 = exteriorY, y1 = exteriorY + platform.depth_m;
  const terrain = y => g.variant&&g.variant!=="R0"?slabBottom:Math.min(slabBottom,platform.elevation_m - .454 * Math.max(0, y - exteriorY - 2.5));
  const c = {frame:"#354144",door:"#4d5c5e",rib:"#273235",slab:"#49595b",support:"#303d40",rail:"#71807b"};

  // These wall extensions replace inner_wall_west/east while their middle
  // opening is controlled by the user-editable shutter width.
  const leftEnd = -2550, rightEnd = 2300, halfDoor = door.width_m / 2;
  box([(leftEnd - halfDoor) / 2, ay, az], [-halfDoor - leftEnd, 3, 31], c.frame, "PV 大门西侧延伸墙");
  box([(halfDoor + rightEnd) / 2, ay, az], [rightEnd - halfDoor, 3, 31], c.frame, "PV 大门东侧延伸墙");
  box([ax-halfDoor-.75, ay, az], [1.5, 2.2, door.height_m+2], c.frame, "PV 大门左侧框");
  box([ax+halfDoor+.75, ay, az], [1.5, 2.2, door.height_m+2], c.frame, "PV 大门右侧框");
  box([ax, ay, az+door.height_m], [door.width_m, 3, 31-door.height_m], c.frame, "PV 大门上框");
  // Door recess and a sill make the opening legible even against a flat yard.
  for(const side of [-1,1])
    box([ax+side*(halfDoor+.12),exteriorY+.10,az],[.24,.20,door.height_m],c.rib);
  box([ax,exteriorY-.4,az+.045],[door.width_m,.75,.02],"#6a7675");
  const clear = Math.max(0, Math.min(door.height_m, door.open_height_m)), remain = door.height_m - clear;
  if (remain > .08) {
    box([ax, ay, az+clear], [door.width_m, door.depth_m, remain], c.door, "PV 卷帘门");
    for (let i=1,n=Math.max(1,Math.floor(remain/1.4)); i<n; i++)
      box([ax, ay+door.depth_m/2+.025, az+clear+i*remain/n], [door.width_m-.35,.055,.075], c.rib, "卷帘横肋");
  }

  // Slab top is the fixed measured reading.  Its support is a full wedge down
  // to the approved terrain slope, so the circulation landing cannot float.
  box([ax,(y0+y1)/2,slabBottom], [platform.width_m,platform.depth_m,.40], c.slab, "PV 门外平台");
  const a=[x0,y0,slabBottom],b=[x1,y0,slabBottom],cc=[x1,y1,slabBottom],d=[x0,y1,slabBottom];
  const e=[x0,y0,terrain(y0)],f=[x1,y0,terrain(y0)],h=[x1,y1,terrain(y1)],i=[x0,y1,terrain(y1)];
  const quad=(p,q,r,s,col)=>{face(p,q,r,col);face(p,r,s,col)};
  quad(a,b,f,e,c.support); quad(b,cc,h,f,c.support); quad(cc,d,i,h,c.support); quad(d,a,e,i,c.support); quad(e,f,h,i,c.support);

  // Narrow shoulder between the circulation slab and the break of slope.
  const apron=platform.cliff_offset_m;
  if(apron>0){
    const base=terrain(y1+apron);
    box([ax,y1+apron/2,base],[platform.width_m,apron,floorTop-.09-base],c.support);
  }
  const post=(x,y,z=floorTop)=>box([x,y,z],[.12,.12,platform.railing_height_m],c.rail,"平台护栏立柱");
  const rail=(cx,cy,w,dep,z=floorTop+platform.railing_height_m)=>box([cx,cy,z],[w,dep,.11],"#82908a","平台护栏扶手");
  const railY=y1-platform.railing_setback_m;
  for(let j=0,n=Math.max(3,Math.ceil(platform.width_m/3.5));j<=n;j++)post(x0+j*platform.width_m/n,railY);
  rail(ax,railY,platform.width_m,.13);

  // The stair exits through a gap in one side rail and descends outward in X.
  const sign=stair.side==="east"?1:-1, sx=ax+sign*platform.width_m/2, sy=exteriorY+stair.start_offset_m;
  const gap0=sy-stair.width_m/2-.32,gap1=sy+stair.width_m/2+.32;
  const sideRail=(x,from,to)=>{if(to<=from)return;post(x,from);post(x,to);rail(x,(from+to)/2,.13,to-from)};
  sideRail(x0+.7,y0+1.1,sign<0?gap0:railY); sideRail(x0+.7,sign<0?gap1:railY,railY);
  sideRail(x1-.7,y0+1.1,sign>0?gap0:railY); sideRail(x1-.7,sign>0?gap1:railY,railY);
  const count=Math.max(4,Math.round(stair.run_m/.55)), tread=stair.run_m/count, rise=stair.drop_m/count;
  for(let j=0;j<count;j++) {
    const base=floorTop-stair.drop_m, top=floorTop-(j+1)*rise, hStep=Math.max(.12,top-base);
    box([sx+sign*(j*tread+tread/2),sy,base], [tread+.035,stair.width_m,hStep], "#455457", "PV 下行楼梯");
  }
  for(let j=0;j<=count;j++){
    const x=sx+sign*j*tread,y=sy+stair.width_m/2+.10,z=floorTop-j*rise;
    if(j%4===0 || j===count)post(x,y,z);
    if(j<count)rail(x+sign*tread/2,y,tread,.10,z+platform.railing_height_m);
  }

  // Oriented boxes respect yaw where north is 0 degrees and east is 90.
  const yaw=actor.yaw_deg*Math.PI/180, right=[Math.cos(yaw),-Math.sin(yaw)], forward=[Math.sin(yaw),Math.cos(yaw)];
  const root=[ax+actor.offset_m[0],exteriorY+actor.offset_m[1]], move=(x,y)=>[root[0]+right[0]*x+forward[0]*y,root[1]+right[1]*x+forward[1]*y];
  function obox(localX,localY,z,w,dep,h,col,name,taper=1){
    const p=[[-w/2,-dep/2],[w/2,-dep/2],[w/2,dep/2],[-w/2,dep/2]].map(v=>[...move(localX+v[0],localY+v[1]),z]);
    const q=p.map(v=>[root[0]+(v[0]-root[0])*taper,root[1]+(v[1]-root[1])*taper,z+h]);
    quad(p[3],p[2],p[1],p[0],col);quad(q[0],q[1],q[2],q[3],col);
    for(let j=0;j<4;j++)quad(p[j],p[(j+1)%4],q[(j+1)%4],q[j],col);
  }
  const z=floorTop;
  // Feet 0.00–0.07, legs 0.07–0.45, robe 0.45–1.23, skin/neck 1.23–1.49,
  // hair 1.49–1.60.  Top is therefore exactly 1.60 m above the platform.
  obox(-.12,0,z,.15,.20,.07,"#c9b6a6","主角替身 · 赤脚"); obox(.12,0,z,.15,.20,.07,"#c9b6a6","主角替身 · 赤脚");
  obox(-.12,0,z+.07,.13,.16,.38,"#c5ad9c","主角替身 · 腿"); obox(.12,0,z+.07,.13,.16,.38,"#c5ad9c","主角替身 · 腿");
  obox(0,0,z+.45,.46,.28,.78,"#fff9e9","主角替身 · 暖白裙形休眠服",.76);
  obox(-.226,0,z+.92,.104,.19,.28,"#fff9e9","主角替身 · 左臂"); obox(.226,0,z+.92,.104,.19,.28,"#fff9e9","主角替身 · 右臂");
  obox(-.231,0,z+.58,.079,.11,.34,"#c9b6a6","主角替身 · 左手"); obox(.231,0,z+.58,.079,.11,.34,"#c9b6a6","主角替身 · 右手");
  obox(0,0,z+1.23,.13,.14,.05,"#c9b6a6","主角替身 · 颈"); obox(0,0,z+1.28,.30,.27,.21,"#c9b6a6","主角替身 · 肤色脸");
  obox(0,-.098,z+1.285,.276,.137,.22,"#303937","后发",1.13);
  obox(0,-.012,z+1.435,.325,.32,.12,"#283234","短发");
  obox(-.016,0,z+1.555,.26,.24,.045,"#283234","主角替身 · 深色短发");
}
