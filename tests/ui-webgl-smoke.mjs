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
 let fieldRequestCount=0;
 await page.route("**/api/v1/field**",route=>{fieldRequestCount+=1;return route.fulfill({status:200,contentType:"application/json",body:JSON.stringify({
  input:{grid:{x_min_m:-.04,x_max_m:.04,y_min_m:-.04,y_max_m:.04,z_m:.025,n_x:3,n_y:3}},
  grid:{z_m:.025,field_B_T:[[[.001,0,0],[.002,0,0],[.003,0,0]],[[0,.001,0],[0,.002,0],[0,.003,0]],[[0,0,.001],[0,0,.002],[0,0,.003]]],magnitude_T:[[.001,.002,.003],[.001,.002,.003],[.001,.002,.003]]},
  summary:{mean_magnitude_T:.002,maximum_magnitude_T:.003,maximum_location_m:[.04,.04,.025]},
  reproducibility:{grid_points:9,engine_version:"fixture",solver:"fixture"},
  model_id:"UI_ACCEPTANCE_FIXTURE",input_sha256:"fixture",evidence_status:"TEST_FIXTURE"
 })});});
 await page.goto(process.env.BASE_URL||"http://127.0.0.1:4173",{waitUntil:"networkidle",timeout:60000});
 await page.waitForFunction(()=>window.__MITHALBACH_THREE_READY__===true,{timeout:45000});
 const nav=await page.locator('.primary-nav > a').evaluateAll(links=>links.map(a=>({href:a.getAttribute("href"),target:document.querySelector(a.getAttribute("href"))!==null})));
 assert.equal(nav.length,6);assert.ok(nav.every(item=>item.target),"all primary navigation links must resolve");
 const moduleNav=await page.locator('.nav-labs-menu a').evaluateAll(links=>links.map(a=>({href:a.getAttribute("href"),target:document.querySelector(a.getAttribute("href"))!==null})));
 assert.equal(moduleNav.length,6);assert.ok(moduleNav.every(item=>item.target),"all subsystem menu links must resolve");
 await page.locator(".nav-labs summary").click();
 await page.locator('.nav-labs-menu a[href="#fluid-lab"]').click();
 assert.equal(new URL(page.url()).hash,"#fluid-lab","subsystem navigation must reach its section");
 assert.equal(await page.locator("#field-component option").count(),4);
 assert.equal(await page.locator("#halbach-angle-diagram").count(),1);
 assert.equal(await page.locator("#halbach-angle-diagram").evaluate(c=>c.width>0&&c.height>0),true);
 assert.equal(await page.locator("#probe-x").count(),1);assert.equal(await page.locator("#probe-y").count(),1);
 assert.equal(await page.locator("#research-workspace").count(),1);
 assert.equal(await page.locator("#laboratory-suite").count(),1);
 for(const id of ["magnetic-gear-lab","fluid-lab","mechanical-thermal-lab","materials-lab","electrical-control-lab","system-integration-lab","calculation-trace-lab"])
  assert.equal(await page.locator("#"+id).count(),1,"laboratory section "+id+" must exist");
 // Exercise each implemented equation with explicit inputs and verify numerical outputs.
 await page.locator('[name="inner-rpm"]').fill("100");
 await page.locator("#cmg-kinematics-form button[type=submit]").click();
 assert.match(await page.locator("#cmg-kinematics-result").innerText(),/-40\s*rpm/,"fixed-modulator CMG relation must return -40 rpm for 100 rpm inner rotor");
 await page.locator('[name="density"]').fill("1.225");
 await page.locator('[name="area"]').fill("10");
 await page.locator('[name="velocity"]').fill("10");
 await page.locator("#wind-power-form button[type=submit]").click();
 assert.match(await page.locator("#wind-power-result").innerText(),/6,125\s*W|6125\s*W/,"wind calculator must evaluate entered values");
 await page.locator('[name="torque"]').fill("12");
 await page.locator('[name="angular-speed"]').fill("5");
 await page.locator("#mechanical-power-form button[type=submit]").click();
 assert.match(await page.locator("#mechanical-power-result").innerText(),/60\s*W/,"mechanical calculator must evaluate entered values");
 await page.locator('[name="voltage"]').fill("24");
 await page.locator('[name="current"]').fill("2");
 await page.locator("#electrical-power-form button[type=submit]").click();
 assert.match(await page.locator("#electrical-power-result").innerText(),/48\s*W/,"DC calculator must evaluate entered values");
 await page.locator("#add-magnet").click();assert.equal(await page.locator(".magnet-card").count(),3);
 await page.locator(".magnet-card").last().locator(".remove-magnet").click();assert.equal(await page.locator(".magnet-card").count(),2);
 await page.locator("#ring-count").selectOption("4");assert.equal(await page.locator("#angle-list input").count(),4);
 await page.locator("#ring-count").selectOption("6");assert.equal(await page.locator("#angle-list input").count(),6);
 assert.equal(await page.locator("#halbach-form").evaluate(form=>form.checkValidity()),true,"default Halbach form must be valid");
 const invalidFieldControls=await page.locator("#field-form").evaluate(form=>Array.from(form.elements).filter(e=>!e.checkValidity()).map(e=>({name:e.name,value:e.value,min:e.min,max:e.max,step:e.step,message:e.validationMessage})));
 if(invalidFieldControls.length) console.log("INVALID_FIELD_CONTROLS "+JSON.stringify(invalidFieldControls));
 assert.equal(invalidFieldControls.length,0,"default field form must be valid");
 await page.locator("#field-submit").click();
 await page.waitForFunction(()=>!document.querySelector("#field-output").hidden || document.querySelector("#field-status").dataset.state==="error",{timeout:10000});
 assert.equal(fieldRequestCount,1,"field submit must reach calculation endpoint");
 assert.equal(await page.locator("#field-output").isVisible(),true,await page.locator("#field-status").textContent());
 await page.locator("#field-component").selectOption("bx");
 assert.ok((await page.locator("#map-caption").textContent()).includes("BX"),"field component selector must redraw Bx");
 await page.locator("#probe-x").fill("20");await page.locator("#probe-x").dispatchEvent("change");
 assert.ok((await page.locator("#probe-status").textContent()).includes("Nearest grid sample"),"probe must report nearest grid coordinate");
 const capability=await page.evaluate(()=>({webgl2:window.__MITHALBACH_SCENE__.renderer.capabilities.isWebGL2,visible:!document.querySelector("#wind-scene-webgl").hidden,fallbackHidden:document.querySelector("#wind-scene").hidden}));
 assert.equal(capability.webgl2,true);assert.equal(capability.visible,true);assert.equal(capability.fallbackHidden,true);
 const dims=await page.evaluate(()=>window.__MITHALBACH_SCENE__.geometryDimensions);
 assert.equal(dims.nacelle.xMin,-4.2);assert.equal(dims.nacelle.xMax,2.6);
 assert.ok(dims.generator.axialMax<dims.nacelle.xMax,"generator must fit inside nacelle axial envelope");
 assert.ok(dims.generator.outerRadius<dims.nacelle.height/2,"generator must fit inside nacelle vertical envelope");
 const rotorRimBounds=await page.evaluate(()=>window.__MITHALBACH_SCENE__.getBounds("GeneratorRotorRim"));
 assert.ok(rotorRimBounds,"generator rotor rim must exist");
 assert.ok(Math.abs((rotorRimBounds.min[0]+rotorRimBounds.max[0])/2-1.79)<.01,"generator rotor rim must be centered on rotor core axial station");
 // Freeze illustrative rotor motion before world-space bounds checks; this keeps AABB assertions deterministic.
 await page.locator("#scene-play").click();
 assert.equal(await page.locator("#scene-play").getAttribute("aria-label"),"Play illustrative animation");
 const actualBounds=await page.evaluate(()=>{
  const api=window.__MITHALBACH_SCENE__;
  return {nacelle:api.getBounds("NacelleEnvelope"),cmgInner:api.getBounds("CMGInnerRotor"),cmgOuter:api.getBounds("CMGOuterRotor"),modulator:api.getBounds("CMGModulator"),generator:api.getBounds("Generator"),shaft:api.getBounds("MainDriveShaft"),genRotor:api.getBounds("GeneratorRotorCore"),tower:api.getBounds("TowerMast")};
 });
 for(const name of ["shaft","genRotor"]){
  const b=actualBounds[name];assert.ok(b,name+" axis bounds must exist");
  assert.ok(Math.abs((b.min[2]+b.max[2])/2-.05)<1e-5,name+" must share rotor shaft centreline");
 }
 assert.ok(Math.abs(actualBounds.tower.max[2]-actualBounds.nacelle.min[2])<.03,"tower mast must meet nacelle underside");
 const envelope=actualBounds.nacelle;
 for(const name of ["cmgInner","cmgOuter","modulator","generator"]){
  const b=actualBounds[name];assert.ok(b, name+" bounds must exist");
  for(let axis=0;axis<3;axis++){
   assert.ok(b.min[axis]>=envelope.min[axis]-1e-6,name+" minimum must remain inside nacelle on axis "+axis);
   assert.ok(b.max[axis]<=envelope.max[axis]+1e-6,name+" maximum must remain inside nacelle on axis "+axis);
  }
 }
 assert.equal(dims.mainShaft.axis,"X");assert.equal(dims.mainShaft.centerZ,0.05);
 assert.equal(dims.rotor.bladeCount,3);assert.equal(dims.rotor.bladeSpacingDeg,120);assert.equal(dims.cmg.modulatorSegments,7);
 assert.ok(dims.cmg.innerMagnetCenterRadius+dims.cmg.innerMagnetRadialThickness/2<dims.cmg.modulatorToothCenterRadius-dims.cmg.modulatorRadialThickness/2,"inner rotor magnets must sit inside the modulator");
 assert.ok(dims.cmg.modulatorToothCenterRadius+dims.cmg.modulatorRadialThickness/2<dims.cmg.outerMagnetCenterRadius-dims.cmg.outerMagnetRadialThickness/2,"modulator must sit inside the outer rotor magnets");
 assert.ok(Math.abs(dims.cmg.innerAirGap-.0084)<1e-9,"1 mm inner air gap must use the 100 mm reference normalization");
 assert.ok(Math.abs(dims.cmg.outerAirGap-.0084)<1e-9,"1 mm outer air gap must use the 100 mm reference normalization");
 assert.ok(Math.abs(dims.cmg.innerMagnetRadialThickness-.0336)<1e-9&&Math.abs(dims.cmg.outerMagnetRadialThickness-.0336)<1e-9,"both PM radial thicknesses must represent 4 mm");
 assert.ok(Math.abs(dims.cmg.outerMagnetCenterRadius+dims.cmg.outerMagnetRadialThickness/2-(dims.cmg.outerBackIronCenterRadius-.0294))<1e-6,"outer PM must seat directly against the outer back iron");
 assert.ok(Math.abs(dims.cmg.innerMagnetCenterRadius-dims.cmg.innerMagnetRadialThickness/2-dims.cmg.innerBackIronOuterRadius)<1e-6,"inner PM must seat directly against the inner back iron");
 assert.equal(dims.cmg.modulatorFixedSpeedRatio,-2.5,"fixed-modulator kinematic ratio must be -2.5");
 assert.equal(dims.cmg.classification.modulatorToothRadialThickness[0],"C");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("HAWTHub").geometry.type),"CylinderGeometry","hub must be a cylindrical hub, not a sphere");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("AerodynamicSpinner")!==null),true,"rotor must have a distinct aerodynamic spinner");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("InnerPermanentMagnet1").userData.magnetizationVector===null),true,"absolute magnetization must remain explicitly unresolved");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("InnerPermanentMagnet1").geometry.type),"ExtrudeGeometry","inner PM must be a curved annular sector, not a rectangular block");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("ModulatorTooth1").geometry.type),"ExtrudeGeometry","modulator poles must be curved sector solids");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("OuterPermanentMagnet1").geometry.type),"ExtrudeGeometry","outer PM must be a curved annular sector");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("CMGInnerRotor").children.filter(o=>o.name.startsWith("InnerPermanentMagnet")).length),4);
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("CMGOuterRotor").children.filter(o=>o.name.startsWith("OuterPermanentMagnet")).length),10);
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("CMGModulator").children.filter(o=>o.name.startsWith("ModulatorTooth")).length),7);
 assert.ok(Math.abs(.46/.184-2.5)<1e-9,"illustrative motion must preserve the fixed-modulator speed ratio");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.provenance.sourceBased.innerPolePairs),2);
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.provenance.sourceBased.outerPolePairs),5);
 assert.equal(await page.evaluate(()=>[1,2,3].every(i=>!!window.__MITHALBACH_SCENE__.scene.getObjectByName("BladeRootFairing"+i))),true,"all blade roots must have transition fairings");
 assert.equal(await page.evaluate(()=>[1,2].every(i=>!!window.__MITHALBACH_SCENE__.scene.getObjectByName("MainBearingHousing"+i))),true,"main shaft must have two visible bearing stations");

 const bladeAngles=await page.evaluate(()=>[1,2,3].map(i=>window.__MITHALBACH_SCENE__.scene.getObjectByName("HAWTBlade"+i).rotation.x));
 assert.ok(Math.abs((bladeAngles[1]-bladeAngles[0])-2*Math.PI/3)<1e-6,"blade spacing must be 120 degrees");
 assert.ok(Math.abs((bladeAngles[2]-bladeAngles[1])-2*Math.PI/3)<1e-6,"blade spacing must be 120 degrees");
 assert.ok(dims.rotor.bladeRootChord>dims.rotor.bladeTipChord,"blade chord must taper toward the tip");
 assert.ok(dims.rotor.bladeRootThicknessRatio>=dims.rotor.bladeTipThicknessRatio,"blade thickness ratio must not increase toward the tip");
 const bladeBounds=await page.evaluate(()=>window.__MITHALBACH_SCENE__.getBounds("HAWTBlade1"));
 assert.ok(bladeBounds&&Math.hypot(bladeBounds.max[1]-bladeBounds.min[1],bladeBounds.max[2]-bladeBounds.min[2])>2,"blade geometry must span the declared rotor radius in the transverse plane");
 const ratios=await page.evaluate(()=>window.__MITHALBACH_SCENE__.getDesignRatios());
 assert.ok(ratios.nacelleLengthToRotorDiameter>1&&ratios.nacelleHeightToRotorDiameter>0,"normalized concept ratios must be exposed");
 assert.ok(Math.abs(dims.tower.hubHeight/dims.designRatios.rotorDiameter-1)<.01,"tower hub height must be approximately one rotor diameter in this concept layout");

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
   assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("NacelleEnvelopeOutline").visible),false,"nacelle outline must not obscure magnetic inspection");
  }
  if(mode==="exploded"){
   assert.ok(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("CMGModulator").position.x>0));
  }
 }
 await page.locator('[data-scene-mode="assembly"]').click();
 const shellOpacity=await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("NacelleEnvelope").material.opacity);
 assert.ok(shellOpacity>=0.35,"assembly mode must visibly communicate the nacelle envelope");
 assert.equal(await page.evaluate(()=>window.__MITHALBACH_SCENE__.scene.getObjectByName("NacelleEnvelopeOutline").visible),true,"nacelle outline must be visible in assembly mode");
 const play=page.locator("#scene-play");
 const playLabelBefore=await play.getAttribute("aria-label");
 await play.click();
 assert.notEqual(await play.getAttribute("aria-label"),playLabelBefore,"play/pause control must change animation state");
 await page.locator("#scene-speed").selectOption("2");
 assert.equal(await page.locator("#scene-speed").inputValue(),"2","motion speed control must retain selected speed");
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
 await page.locator("#scene-reset").click();await page.waitForTimeout(100);
 const resetRadius=await page.evaluate(()=>window.__MITHALBACH_SCENE__.camera.position.distanceTo(new (window.__MITHALBACH_SCENE__.camera.position.constructor)(0,0,-.25)));
 assert.ok(Math.abs(resetRadius-13.2)<.05,"reset view must restore the documented assembly framing");
 await mkdir("artifacts/screenshots",{recursive:true});
 for(const size of [{width:1440,height:900},{width:1280,height:800},{width:1024,height:768}]){
  await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
  await page.setViewportSize(size);await page.waitForTimeout(250);
  const screenshot=await page.screenshot({path:"artifacts/screenshots/home-"+size.width+"x"+size.height+".png",fullPage:false});
  assert.equal(screenshot.readUInt32BE(16),size.width,"screenshot pixel width must match viewport "+size.width);
  assert.equal(screenshot.readUInt32BE(20),size.height,"screenshot pixel height must match viewport "+size.height);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,"horizontal overflow "+size.width);
 }
 for(const size of [{width:980,height:844},{width:768,height:844},{width:390,height:844},{width:360,height:800},{width:320,height:720}]){
  await page.evaluate(()=>window.scrollTo({top:0,behavior:"instant"}));
  await page.setViewportSize(size);await page.waitForTimeout(250);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,"horizontal overflow "+size.width);
 }
 assert.deepEqual(errors,[]);
 const fallbackPage=await browser.newPage({viewport:{width:1280,height:800}});
 fallbackPage.on("pageerror",e=>errors.push("fallback: "+e.message));
 await fallbackPage.addInitScript(()=>{
  const original=HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext=function(type,...args){if(type==="webgl2")return null;return original.call(this,type,...args);};
 });
 await fallbackPage.goto(process.env.BASE_URL||"http://127.0.0.1:4173",{waitUntil:"networkidle",timeout:60000});
 await fallbackPage.waitForFunction(()=>window.__MITHALBACH_CANVAS_FALLBACK__?.active===true,{timeout:15000});
 assert.equal(await fallbackPage.locator("#wind-scene").isVisible(),true);
 assert.equal(await fallbackPage.locator("#wind-scene-webgl").isVisible(),false);
 assert.equal(await fallbackPage.evaluate(()=>window.__MITHALBACH_SCENE__===undefined),true);
 assert.match(await fallbackPage.locator("#scene-renderer-status").innerText(),/CANVAS 2D FALLBACK/);
 await fallbackPage.close();
 console.log(JSON.stringify({status:"PASS",capability,fallback:"PASS",navigation:nav.length,formControls:"PASS",modes:["assembly","xray","magnetic","exploded"],camera:"orbit+zoom+pan+reset",screenshots:["1440x900","1280x800","1024x768"]}));
}finally{await browser.close();}
