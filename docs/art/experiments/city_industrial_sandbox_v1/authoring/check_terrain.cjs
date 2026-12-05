/* node authoring/check_terrain.cjs <scratch-directory> */
const {chromium}=require("playwright"),assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path");
const {pathToFileURL}=require("node:url");
const root=path.resolve(__dirname,".."),out=path.resolve(process.argv[2]);
const settings=require("../terrain_variants.json");
fs.mkdirSync(out,{recursive:true});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.EDGE_PATH||undefined,args:["--enable-unsafe-swiftshader","--use-angle=swiftshader"]});
 try{
 const page=await browser.newPage({viewport:{width:1580,height:990}});
 const errors=[];page.on("pageerror",e=>{errors.push(e.message);console.error(e)});
 page.on("request",r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
 await page.context().setOffline(true);
 await page.goto(pathToFileURL(path.join(root,"preview.html")).href);
 const settle=async()=>{await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));assert.equal(await page.isVisible("#error"),false,await page.innerText("#error"))};
 assert.deepEqual(await page.evaluate(()=>terrainMode.settings),settings);
 await page.click("#vistaToggle");await settle();
 await page.selectOption("#tVis","200");
 const baseline=await page.evaluate(()=>JSON.stringify(D)),results={};
 for(const {id} of settings.variants){
   await page.click('[data-variant="'+id+'"]');await settle();
   const stats=await page.evaluate(()=>{
     const w=terrainMode.world;
     if(!w.city.terrain.every(m=>m.vertices.every(p=>p.every(Number.isFinite))&&m.triangles.length===m.face_colors.length))throw Error("invalid mesh");
     return {area:$("tArea").textContent,triangles:vertexCount/3,boxes:navBoxes.length}
   });
   if(id==="R2"){
     await page.locator("#terrainPanel summary").click();await settle();
     await page.screenshot({path:path.join(root,"evidence/terrain_interface.png")});
   }
   const eyeList={};
   fs.writeFileSync(path.join(out,id+"_plan.png"),Buffer.from((await page.evaluate(()=>$("tPlan").toDataURL())).split(",")[1],"base64"));
   for(const [name,button] of [["near","vLoad"],["side","vWalk"],["end","vEnd"],["long","tLong"]]){
     await page.click("#"+button);await settle();
     const result=await page.evaluate(()=>{
       const eye=cameraEye(cam);eye[2]-=terrainMode.world.cfg.D;
       return {pose:[...eye,cam.yaw,cam.pitch,cam.fov],curve:vista.data.shot_blocks.curve,z:cam.exag,url:vista.capture().toDataURL()}
     });
     assert.ok(result.curve&&result.z===1);
     eyeList[name]=result.pose.map(n=>+n.toFixed(9));
     fs.writeFileSync(path.join(out,id+"_"+name+".png"),Buffer.from(result.url.split(",")[1],"base64"))
   }
   await page.click("#vEnd");await settle();
   for(const km of settings.visibility_km){
     await page.selectOption("#tVis",String(km));await settle();
     const t=await page.evaluate(()=>vista.light(cam).haze);
     assert.ok(Math.abs(t-3.912/(km*1000))<1e-10);
     const src=await page.evaluate(()=>vista.capture().toDataURL());
     fs.writeFileSync(path.join(out,id+"_fog"+km+".png"),Buffer.from(src.split(",")[1],"base64"))
   }
   await settle();
   const fps=await page.evaluate(()=>{
     const pix=new Uint8Array(4),n=16,start=performance.now();
     for(let i=0;i<n;i++){rotateCamera(i%2?1:-1,0,true);draw();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pix)}
     return {fps:+(1000*n/(performance.now()-start)).toFixed(1),size:[space.width,space.height],error:gl.getError()}
   });
   assert.equal(fps.error,0);
   results[id]={stats,fps,eyeList};console.log(id,stats,fps);
   if(id!=="R0")assert.deepEqual(eyeList,results.R0.eyeList)
 }
 for(const [select,values] of [["tD",settings.drops],["tHigh",settings.heights]]){
   for(const value of values){await page.selectOption("#"+select,String(value));await settle();
     const z=await page.evaluate(()=>[terrainMode.world.cfg.D,terrainMode.world.cfg.high,cameraEye(cam)[2]-terrainMode.world.cfg.D]);
     assert.equal(z[select==="tD"?0:1],value);assert.ok(Math.abs(z[2]-5.8)<1e-6)
   }
 }
 await page.click("#tReset");await settle();
 await page.click('[data-variant="R0"]');await settle();
 assert.equal(await page.evaluate(()=>JSON.stringify(D)),baseline);
 assert.deepEqual(errors,[]);
 fs.writeFileSync(path.join(out,"browser.json"),JSON.stringify(results,null,2));
 console.log("PASS offline, 4 poses, visibility, elevations, unchanged contract");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
