// Offline proof sheets, no modification to the JSON or the author's saved views.
const {chromium}=require("playwright"),fs=require("node:fs"),path=require("node:path");
const {pathToFileURL}=require("node:url");
const root=path.resolve(__dirname,"..");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.EDGE_PATH||undefined,args:["--enable-unsafe-swiftshader","--use-angle=swiftshader"]});
 try{
 const page=await browser.newPage({viewport:{width:1920,height:1080}});
 page.on("pageerror",console.error);
 await page.context().setOffline(true);
 await page.goto(pathToFileURL(path.join(root,"preview.html")).href);
 await page.click("#vistaToggle");
 const settle=()=>page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
 await settle();
 if(await page.isVisible("#error"))throw Error(await page.innerText("#error"));
 await page.screenshot({path:path.join(root,"evidence/blockout_ui.png")});
 for(const [name,curve,fov,az] of [["flat",false,35,302],["35",true,35,302],["long",true,18,302],["front",true,35,2],["left",true,35,318]]){
   const [src,text]=await page.evaluate(([curve,fov,az])=>{
     Object.assign(vista.data.shot_blocks,{curve,azimuth_deg:az});cam.fov=fov;
     if(fov===18){const eye=cameraEye(cam);cam.pitch=-5*Math.PI/180;cam.target=add(eye,cameraBasis(cam).forward.map(n=>n*cam.dist))}
     else $("vEnd").click();
     vista.read();
     return [vista.capture(true).toDataURL(),$("vRead").innerText]
   },[curve,fov,az]);
   console.log(name,text);fs.writeFileSync(path.join(root,"evidence/blockout_"+name+".png"),Buffer.from(src.split(",")[1],"base64"))
 }
 for(const [name,id] of [["walk","vWalk"],["platform","vTop"],["near","vLoad"]]){
   await page.click("#"+id);await settle();
   const src=await page.evaluate(()=>vista.capture(true).toDataURL());
   fs.writeFileSync(path.join(root,"evidence/blockout_"+name+".png"),Buffer.from(src.split(",")[1],"base64"))
 }
 const pair=await page.evaluate(async images=>{
   const c=document.createElement("canvas");c.width=1920;c.height=1080;const x=c.getContext("2d");
   x.fillStyle="#142025";x.fillRect(0,0,1920,1080);x.fillStyle="#edf0e6";x.font='28px "Microsoft YaHei"';
   for(const [i,id] of ["flat","35"].entries()){
     const im=new Image();im.src=images[i];await im.decode();
     x.drawImage(im,960*i,270,960,540);
     x.imageSmoothingEnabled=false;x.drawImage(im,725,370,470,86,960*i+10,838,940,172);
     x.imageSmoothingEnabled=true;x.fillText(i?"曲率开  /  k = 0.13":"曲率关  /  平地",960*i+22,235)
   }
   x.fillText("PV   /   03      内缘大门     ·     35°     /     下方为同区域 2× 裁切",24,96);
   return c.toDataURL()
 },["flat","35"].map(n=>"data:image/png;base64,"+fs.readFileSync(path.join(root,"evidence/blockout_"+n+".png"),"base64")));
 fs.writeFileSync(path.join(root,"evidence/blockout_pair.png"),Buffer.from(pair.split(",")[1],"base64"))
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
