/* Offline acceptance for the PV 3 gate-vista framing mode.
 * Run after `python -B authoring/build.py`:
 *   $env:EDGE_PATH='C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
 *   node authoring/check_vista.cjs
 * This deliberately checks only the public framing-mode contract, so it can
 * survive visual iteration without pinning one author's chosen composition.
 */
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path");
const fs=require("node:fs");
const os=require("node:os");
const {pathToFileURL}=require("node:url");
const root=path.resolve(__dirname,"..");

function pngSize(buf){
  assert.equal(buf.subarray(0,8).toString("hex"),"89504e470d0a1a0a");
  return [buf.readUInt32BE(16),buf.readUInt32BE(20)];
}
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_PATH||undefined,
    args:["--enable-unsafe-swiftshader","--use-angle=swiftshader","--disable-dev-shm-usage"]});
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),"gate-vista-check-"));
  try{
    const page=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
    const errors=[],external=[];
    page.on("pageerror",e=>errors.push(String(e)));
    page.on("console",m=>{if(m.type()==="error")errors.push(m.text())});
    page.on("request",r=>{if(/^https?:/.test(r.url()))external.push(r.url())});
    await page.context().setOffline(true);
    await page.goto(pathToFileURL(path.join(root,"preview.html")).href);
    async function settle(){
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
      assert.equal(await page.locator("#error").isVisible(),false,await page.locator("#error").textContent());
    }
    for(const id of ["#vistaToggle","#vSave","#vName","#vList","#vLoad","#vDelete","#vPlay","#vExport","#vImport","#vPng","#vWide","#vCurve","#vFov","#vRead"])
      assert.equal(await page.locator(id).count(),1,"missing framing-mode control: "+id);

    // The mode starts from the gate exterior and exposes the documented shape.
    await page.locator("#vistaToggle").click(); await settle();
    const initial=await page.evaluate(()=>({active:vista.active,data:vista.data,curve:document.querySelector("#vCurve").checked}));
    assert.equal(initial.active,true);
    assert.ok(initial.data.gate_blockout&&initial.data.shot_blocks,"export shape must retain the two contract fields");
    assert.ok(Array.isArray(initial.data.shot_blocks.bookmarks));
    assert.equal(initial.curve,true,"real-scale gate framing defaults to curvature on");
    assert.match(await page.locator("#vRead").innerText(),/绿带|像素|主角/);

    // Sample the complete default reveal. Compare a rendered shot to the same
    // eye without the stand-in, so a projected body hidden by geometry fails.
    const reveal=await page.evaluate(()=>{
      const result=[];
      for(let i=0;i<=10;i++){
        $("vTime").value=i/10;$("vTime").dispatchEvent(new Event("input"));draw();
        const g=vista.data.gate_blockout,x=g.protagonist.offset_m[0];
        function pixels(){
          const w=space.width,h=space.height,buf=new Uint8Array(w*h*4);
          gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,buf);return buf
        }
        const a=pixels();
        g.protagonist.offset_m[0]=1000;vista.dirty=true;drawGL(space,state,cam);
        const b=pixels();g.protagonist.offset_m[0]=x;vista.dirty=true;
        let count=0,low=space.height,high=0;
        for(let j=0;j<a.length;j+=4)if(Math.abs(a[j]-b[j])>5){
          const y=Math.floor(j/4/space.width);low=Math.min(low,y);high=Math.max(high,y);count++;
        }
        result.push([count,Math.round((high-low+1)*1080/space.height)]);
      }
      draw();return result
    });
    console.log("Visible changed pixels and 1080-equivalent height",JSON.stringify(reveal));
    assert.ok(reveal.every(([n,h])=>n>50&&h>=95&&h<1080));
    // Named bookmark lifecycle, including persistence over a reload.
    await page.locator("#vName").fill("check-shot"); await page.locator("#vSave").click(); await settle();
    assert.equal(await page.locator("#vList option",{hasText:"check-shot"}).count(),1);
    await page.reload(); await settle();
    await page.locator("#vistaToggle").click(); await settle();
    await page.locator("#vList").selectOption({label:"check-shot"}); await page.locator("#vLoad").click(); await settle();
    assert.equal(await page.evaluate(()=>vista.data.shot_blocks.bookmarks.some(x=>x.name==="check-shot")),true);

    // Import accepts the exact same top-level fields and restores them.
    const imported=structuredClone(initial.data); imported.gate_blockout.platform.depth_m=35; imported.shot_blocks.bookmarks.push({...imported.shot_blocks.current,name:"imported-shot"});
    const importFile=path.join(dir,"gate-vista.json"); fs.writeFileSync(importFile,JSON.stringify(imported));
    await page.locator("#vImport").setInputFiles(importFile); await settle();
    assert.deepEqual(await page.evaluate(()=>vista.data),imported);
    assert.equal(await page.locator("#vList option",{hasText:"imported-shot"}).count(),1);
    await page.locator("#vList").selectOption({label:"imported-shot"}); await page.locator("#vDelete").click(); await settle();
    assert.equal(await page.evaluate(()=>vista.data.shot_blocks.bookmarks.some(x=>x.name==="imported-shot")),false);

    // Export preserves the agreed two-field document and never includes browser-local state.
    const jsonDownload=page.waitForEvent("download"); await page.locator("#vExport").click();
    const jsonPath=await (await jsonDownload).path(); const exported=JSON.parse(fs.readFileSync(jsonPath,"utf8"));
    assert.deepEqual(Object.keys(exported).sort(),["gate_blockout","shot_blocks"]);
    assert.ok(exported.gate_blockout&&Array.isArray(exported.shot_blocks.bookmarks));

    // The frame export obeys the selected 16:9 / 2.39:1 deliverable sizes.
    async function exportPng(wide){
      if((await page.locator("#vWide").isChecked())!==wide)await page.locator("#vWide").click();
      const d=page.waitForEvent("download"); await page.locator("#vPng").click();
      return pngSize(fs.readFileSync(await (await d).path()));
    }
    assert.deepEqual(await exportPng(false),[1920,1080]);
    assert.deepEqual(await exportPng(true),[2560,1080]);

    // The eased preview must start and finish; this also catches malformed paths.
    await page.locator("#vPlay").click(); assert.equal(await page.evaluate(()=>vista.playing),true);
    await page.waitForTimeout(350); assert.equal(await page.locator("#vRead").innerText().then(s=>s.length>0),true);
    await page.locator("#vPlay").click(); assert.equal(await page.evaluate(()=>vista.playing),false);

    await page.click("#vWide");
    await page.click("#vEnd");await settle();
    await page.evaluate(()=>{
      const set=(id,n)=>{const el=$(id);el.value=n;el.dispatchEvent(new Event("input"))};
      set("door.open_height_m",0);set("platform.depth_m",38);set("stair.start_offset_m",16);
      $("vSide").value="east";$("vSide").dispatchEvent(new Event("change"));
      set("protagonist.yaw_deg",90);
    });await settle();
    const geo=await page.evaluate(()=>vista.data.gate_blockout);
    assert.equal(geo.door.open_height_m,0);assert.equal(geo.stair.side,"east");assert.equal(geo.protagonist.yaw_deg,90);
    await page.fill("#vName","via");await page.click("#vSave");await page.selectOption("#vMid","via");
    await page.fill("#vSec","0.5");await page.locator("#vSec").blur();await page.click("#vPlay");
    await page.waitForFunction(()=>!vista.playing&&$("vTime").value==="1");await settle();
    assert.equal(await page.evaluate(()=>vista.data.shot_blocks.path.control),"via");
    await page.click("#model");await settle();assert.equal(await page.evaluate(()=>vista.active),false);
    await page.click("#vistaToggle");await settle();
    // Gate exterior, sunset settings, and a forced synchronous readback approximate
    // the slowest authoring interaction. SwiftShader values are reported as a range.
    const perf=await page.evaluate(async()=>{
      document.querySelector("#vFov").value="35";document.querySelector("#vFov").dispatchEvent(new Event("input",{bubbles:true}));
      const c=document.querySelector("#space"),pix=new Uint8Array(4),n=60,t0=performance.now();
      for(let i=0;i<n;i++){rotateCamera(1.1,0,true);draw();gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pix)}
      await new Promise(r=>requestAnimationFrame(r));
      return {fps:n*1000/(performance.now()-t0),pixel:[...pix],renderer:gl.getParameter(gl.RENDERER)};
    });
    assert.ok(Number.isFinite(perf.fps)&&perf.fps>0);
    assert.deepEqual(errors,[]); assert.deepEqual(external,[]);
    console.log(JSON.stringify({offline:true,bookmarks:true,import_export:true,png_16_9:[1920,1080],png_239:[2560,1080],curvature_default:true,gate_sunset_rotate_fps:+perf.fps.toFixed(1),renderer:perf.renderer,errors,external}));
  }finally{await browser.close();fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
