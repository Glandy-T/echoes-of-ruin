/* Playwright is optional: only the authoring test needs it. Preview is standalone. */
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path");
const fs=require("node:fs");
const {pathToFileURL}=require("node:url");
const root=path.resolve(__dirname,"..");
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.EDGE_PATH||undefined,
    args:["--enable-unsafe-swiftshader","--use-angle=swiftshader","--disable-dev-shm-usage"]});
  try{
    const page=await browser.newPage({viewport:{width:1440,height:900},deviceScaleFactor:1});
    const errors=[],external=[];
    page.on("pageerror",e=>errors.push(String(e)));
    page.on("console",m=>{if(m.type()==="error")errors.push(m.text())});
    page.on("request",r=>{if(/^https?:/.test(r.url()))external.push(r.url())});
    await page.context().setOffline(true);
    await page.goto(pathToFileURL(path.join(root,"preview.html")).href);
    const input=JSON.parse(fs.readFileSync(path.join(root,"sandbox_layout.json"),"utf8"));
    assert.deepEqual(JSON.parse(await page.locator("#contract").textContent()),input);
    assert.equal(await page.title(),"終末の残響 · 城市与工业区空间沙盘");
    const out=process.env.SANDBOX_SHOTS;
    if(out)fs.mkdirSync(out,{recursive:true});
    async function settle(){await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));assert.equal(await page.locator("#error").isVisible(),false,await page.locator("#error").textContent())}
    async function shot(name,selector){await settle();if(out)await (selector?page.locator(selector):page).screenshot({path:path.join(out,name+".png")})}
    await shot("basin_plan");
    for(const l of ["district","campus","city"]){
      await page.locator('[data-level="'+l+'"]').click();await settle();
      for(const inp of await page.locator("[data-layer]").all()){await inp.uncheck();await inp.check()}
    }
    await page.locator(".detail summary").click();assert.equal(await page.locator("#areas tr").count(),11);await page.locator(".detail summary").click();
    await page.click("#signTab");assert.equal(await page.locator("#sign").isVisible(),true);assert.equal(await page.locator("#stations li").count(),11);
    assert.equal(await page.locator("#atlas").isVisible(),false);assert.match(await page.locator("#stations .current").textContent(),/休眠施設/);
    await page.click("#atlasTab");await settle();
    for(const p of input.cameras){
      await page.locator('[data-preset="'+p.id+'"]').click();await settle();assert.equal(await page.locator("#space").isVisible(),true);
      if(out&&["industrial","entrance","track","garden"].includes(p.id))await shot(p.id,"#surface");
      if(p.role==="gate"){
        await shot("gate_outside","#space");
        await page.click("#gate");await shot("gate_closed","#space");
        const closed=await page.locator("#space").screenshot();
        await page.click("#gate");await shot("gate_open","#space");
        const opened=await page.locator("#space").screenshot();assert.ok(!closed.equals(opened));
        await page.click("#gate");await settle();
      }
    }
    // Real middle-button events, with independent projection of the selected pivot.
    const orbitState=()=>page.evaluate(()=>{
      const hero=navBoxes.find(b=>b.name==="主角"),eye=cameraEye(cam),basis=cameraBasis(cam);
      let pixel=null;
      if(hero){
        const d=sub(hero.center,eye),dot=k=>basis[k].reduce((s,n,i)=>s+d[i]*n,0);
        const r=space.getBoundingClientRect(),scale=r.height/2/Math.tan(cam.fov*Math.PI/360)/dot("forward");
        pixel=[r.x+r.width/2+scale*dot("right"),r.y+r.height/2-scale*dot("up")];
      }
      return {eye,pixel,yaw:cam.yaw,pitch:cam.pitch,fov:cam.fov,selection:navSelection?.name}
    });
    async function orbitTest(hero=false){
      const r=await page.locator("#space").boundingBox(),a=await orbitState();
      if(hero){await page.mouse.click(...a.pixel);assert.equal((await orbitState()).selection,"主角")}
      const x=r.x+r.width*.45,y=r.y+r.height*.45;
      await page.mouse.move(x,y);await page.mouse.down({button:"middle"});
      await page.mouse.move(x+100,y+50,{steps:5});await page.mouse.up({button:"middle"});await settle();
      const b=await orbitState(),ratio=Math.min(1,Math.tan(a.fov*Math.PI/360)/Math.tan(35*Math.PI/360));
      assert.ok(Math.abs(b.yaw-a.yaw-.3*ratio)<.001&&Math.abs(b.pitch-a.pitch+.15*ratio)<.001);
      if(hero)assert.ok(Math.hypot(...b.pixel.map((n,i)=>n-a.pixel[i]))<.01);
      console.log("orbit",a.fov,((b.yaw-a.yaw)*180/Math.PI).toFixed(2),b.selection||"overview");
    }
    await page.locator("[data-preset]").first().click();await settle();await orbitTest();
    await page.click("#vistaToggle");await settle();await orbitTest(true);
    await page.evaluate(()=>{$("vFov").value=18;$("vFov").dispatchEvent(new Event("input"))});await settle();await orbitTest(true);
    await page.click("#vistaToggle");await settle();
    await page.locator('[data-preset="industrial"]').click();await settle();
    const canvas=page.locator("#space"),before=await canvas.screenshot(),rect=await canvas.boundingBox();
    await page.mouse.move(rect.x+rect.width*.4,rect.y+rect.height*.5);await page.mouse.down({button:"middle"});await page.mouse.move(rect.x+rect.width*.5,rect.y+rect.height*.5,{steps:4});await page.mouse.up({button:"middle"});
    await page.mouse.wheel(0,-60);await settle();assert.ok(!before.equals(await canvas.screenshot()));
    const snapshot=()=>page.evaluate(()=>({target:cam.target.slice(),yaw:cam.yaw,pitch:cam.pitch,dist:cam.dist,ortho:cam.ortho,fly,speed:flySpeed}));
    const p0=await snapshot();
    await page.keyboard.down("Shift");await page.mouse.down({button:"middle"});
    await page.mouse.move(rect.x+rect.width*.57,rect.y+rect.height*.55,{steps:5});
    await page.mouse.up({button:"middle"});await page.keyboard.up("Shift");await settle();
    const p1=await snapshot();assert.notDeepEqual(p0.target,p1.target);assert.equal(p0.yaw,p1.yaw);
    await canvas.focus();await page.keyboard.press("Numpad7");await settle();
    assert.equal((await snapshot()).ortho,true);assert.ok(Math.abs((await snapshot()).pitch+Math.PI/2)<1e-8);
    await page.keyboard.press("Digit5");await settle();assert.equal((await snapshot()).ortho,false);
    await page.keyboard.press("Home");await settle();
    await page.click("#flyView");assert.equal((await snapshot()).fly,true);
    const startFly=await orbitState();
    await page.mouse.move(rect.x+200,rect.y+200);await page.mouse.down({button:"middle"});
    await page.mouse.move(rect.x+240,rect.y+220);await page.mouse.up({button:"middle"});
    const endFly=await orbitState();
    assert.ok(endFly.pitch<startFly.pitch&&endFly.yaw>startFly.yaw&&Math.hypot(...endFly.eye.map((n,i)=>n-startFly.eye[i]))<1e-6);
    const f0=await snapshot();await page.keyboard.down("w");await page.waitForTimeout(350);await page.keyboard.up("w");await settle();
    const f1=await snapshot();assert.notDeepEqual(f0.target,f1.target);
    await page.mouse.move(rect.x+rect.width*.5,rect.y+rect.height*.5);await page.mouse.wheel(0,-120);await settle();
    assert.ok((await snapshot()).speed>f1.speed);
    await page.keyboard.press("Escape");assert.equal((await snapshot()).fly,false);
    await page.click("#plan");await page.locator('[data-level="district"]').click();await shot("district_plan");
    await page.locator('[data-level="campus"]').click();await shot("campus_plan");
    await page.setViewportSize({width:390,height:844});await settle();assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth+1));
    assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
    console.log(JSON.stringify({offline:true,embedded_contract_equal:true,levels:3,cameras:input.cameras.length,stations:11,gate_states:3,drag_zoom:true,mobile:true,errors,external}));
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
