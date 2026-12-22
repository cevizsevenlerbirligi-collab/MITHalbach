import assert from "node:assert/strict";
import { chromium } from "playwright";
import { mkdir } from "node:fs/promises";
const browser=await chromium.launch({headless:true,args:["--enable-webgl","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
const errors=[];
try{
 const page=await browser.newPage({viewport:{width:1440,height:900}});
 page.on("pageerror",e=>errors.push(e.message));
 page.on("response",r=>{
  const path=new URL(r.url()).pathname;
  if(r.status()>=400&&!["/api/health","/favicon.ico"].includes(path))errors.push(r.status()+" "+path);
 });
 await page.goto(process.env.BASE_URL||"http://127.0.0.1:4173",{waitUntil:"networkidle",timeout:60000});
 await page.waitForFunction(()=>window.__MITHALBACH_THREE_READY__===true,{timeout:45000});
 const capability=await page.evaluate(()=>({webgl2:window.__MITHALBACH_SCENE__.renderer.capabilities.isWebGL2,visible:!document.querySelector("#wind-scene-webgl").hidden,fallbackHidden:document.querySelector("#wind-scene").hidden}));
 assert.equal(capability.webgl2,true);assert.equal(capability.visible,true);assert.equal(capability.fallbackHidden,true);
 const dims=await page.evaluate(()=>window.__MITHALBACH_SCENE__.geometryDimensions);
 assert.equal(dims.nacelle.xMin,-4.2);assert.equal(dims.nacelle.xMax,2.6);
 assert.ok(dims.generator.axialMax<dims.nacelle.xMax,"generator must fit inside nacelle axial envelope");
 assert.ok(dims.generator.outerRadius<dims.nacelle.height/2,"generator must fit inside nacelle vertical envelope");
 const actualBounds=await page.evaluate(()=>{
  const api=window.__MITHALBACH_SCENE__;
  return {nacelle:api.getBounds("NacelleEnvelope"),cmgInner:api.getBounds("CMGInnerRotor"),cmgOuter:api.getBounds("CMGOuterRotor"),modulator:api.getBounds("CMGModulator"),generator:api.getBounds("Generator")};
 });
 const envelope=actualBounds.nacelle;
 for(const name of ["cmgInner","cmgOuter","modulator","generator"]){
  const b=actualBounds[name];assert.ok(b, name+" bounds must exist");
  for(let axis=0;axis<3;axis++){
   assert.ok(b.min[axis]>=envelope.min[axis]-1e-6,name+" minimum must remain inside nacelle on axis "+axis);
   assert.ok(b.max[axis]<=envelope.max[axis]+1e-6,name+" maximum must remain inside nacelle on axis "+axis);
  }
 }
 assert.equal(dims.mainShaft.axis,"X");assert.equal(dims.mainShaft.centerZ,0.05);
 assert.equal(dims.rotor.bladeCount,3);assert.equal(dims.cmg.modulatorSegments,7);
 assert.ok(dims.rotor.bladeRootChord>dims.rotor.bladeTipChord,"blade chord must taper toward the tip");
 assert.ok(dims.rotor.bladeRootThicknessRatio>=dims.rotor.bladeTipThicknessRatio,"blade thickness ratio must not increase toward the tip");
 const bladeBounds=await page.evaluate(()=>window.__MITHALBACH_SCENE__.getBounds("HAWTBlade1"));
 assert.ok(bladeBounds&&bladeBounds.max[1]-bladeBounds.min[1]>2,"blade geometry must span the declared rotor radius");
 const ratios=await page.evaluate(()=>window.__MITHALBACH_SCENE__.getDesignRatios());
 assert.ok(ratios.nacelleLengthToRotorDiameter>1&&ratios.nacelleHeightToRotorDiameter>0,"normalized concept ratios must be exposed");

 assert.equal(await page.evaluate(()=>window.__MITHALBACH_CANVAS_FALLBACK__.active),false,"hidden Canvas fallback must stop its render loop");
 for(const mode of ["assembly","xray","magnetic","exploded"]){
  await page.locator('[data-scene-mode="'+mode+'"]').click();await page.waitForTimeout(120);
  assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.mode),mode);
  assert.equal(await page.locator('[data-scene-mode="'+mode+'"]').getAttribute("aria-pressed"),"true");
  if(mode==="xray"){
   assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("NacelleEnvelope").material.clippingPlanes.length),1);
  }
  if(mode==="magnetic"){
   const opacity=await page.evaluate(()=>({shell:window.__MITHALBACH_SCENE__.scene.getObjectByName("NacelleEnvelope").material.opacity,pm:window.__MITHALBACH_SCENE__.scene.getObjectByName("InnerPermanentMagnet1").material.opacity}));
   assert.ok(opacity.shell<opacity.pm,"magnetic mode must visually isolate CMG magnets");
  }
  if(mode==="exploded"){
   assert.ok(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("CMGModulator").position.x>0));
  }
 }
 await page.locator('[data-scene-mode="assembly"]').click();
 const before=await page.evaluate(()=>window.__MITHALBACH_SCENE__.camera.position.toArray());
 const bounds=await page.locator("#wind-scene-webgl").boundingBox();assert.ok(bounds&&bounds.width>300&&bounds.height>250);
 await page.mouse.move(bounds.x+bounds.width*.5,bounds.y+bounds.height*.5);await page.mouse.down();
 await page.mouse.move(bounds.x+bounds.width*.64,bounds.y+bounds.height*.6,{steps:5});await page.mouse.up();await page.mouse.wheel(0,-150);
 const after=await page.evaluate(()=>window.__MITHALBACH_SCENE__.camera.position.toArray());assert.notDeepEqual(after,before);
 const targetBefore=await page.evaluate(()=>window.__MITHALBACH_SCENE__.target);
 await page.keyboard.down("Shift");
 await page.mouse.move(bounds.x+bounds.width*.5,bounds.y+bounds.height*.5);
 await page.mouse.down();
 await page.mouse.move(bounds.x+bounds.width*.57,bounds.y+bounds.height*.56,{steps:4});
 await page.mouse.up();
 await page.keyboard.up("Shift");
 const targetAfter=await page.evaluate(()=>window.__MITHALBACH_SCENE__.target);
 assert.notDeepEqual(targetAfter,targetBefore,"shift-drag must pan the camera target");
 await page.locator("#scene-reset").click();
 await mkdir("artifacts/screenshots",{recursive:true});
 for(const size of [{width:1440,height:900},{width:1280,height:800},{width:1024,height:768}]){
  await page.setViewportSize(size);await page.waitForTimeout(250);
  await page.screenshot({path:"artifacts/screenshots/home-"+size.width+"x"+size.height+".png"});
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,"horizontal overflow "+size.width);
 }
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify({status:"PASS",capability,modes:["assembly","xray","magnetic","exploded"],camera:"orbit+zoom",screenshots:["1440x900","1280x800","1024x768"]}));
}finally{await browser.close();}
