import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js";

(() => {
  "use strict";
  const canvas = document.querySelector("#wind-scene-webgl");
  const fallback = document.querySelector("#wind-scene");
  const notice = document.querySelector("#scene-fallback");
  const caption = document.querySelector("#scene-mode-caption");
  if (!canvas || !fallback) return;

  let renderer;
  try {
    const gl = canvas.getContext("webgl2", { alpha:true, antialias:true, powerPreference:"low-power" });
    if (!gl) throw new Error("WebGL2 unavailable");
    renderer = new THREE.WebGLRenderer({ canvas, context:gl, alpha:true, antialias:true });
  } catch (error) {
    console.warn("WebGL2 unavailable; retaining Canvas fallback.", error);
    if (notice && !fallback.getContext("2d")) notice.hidden = false;
    return;
  }

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0a1521);
  scene.fog = new THREE.Fog(0x0a1521, 18, 36);
  const camera = new THREE.PerspectiveCamera(38, 1, 0.1, 90);
  camera.up.set(0,0,1);
  const target = new THREE.Vector3(0,0,-0.25);
  let radius=14.5, theta=-0.92, phi=1.12, mode="assembly";
  let playing=!matchMedia("(prefers-reduced-motion: reduce)").matches, speed=1, frame=0, last=0, pointer=null;

  scene.add(new THREE.HemisphereLight(0xc7e9f4,0x172536,2.0));
  const key=new THREE.DirectionalLight(0xe5f5ff,3.2); key.position.set(-5,-8,10); scene.add(key);
  const rim=new THREE.DirectionalLight(0x48cce0,1.7); rim.position.set(4,5,3); scene.add(rim);
  const root=new THREE.Group(); root.name="MITHalbachAssembly"; scene.add(root);
  const groups={};
  const provenance={
    sourceTopology:"CMG kinematic case p_i=2, p_o=5, N_s=7",
    illustrative:"Unscaled presentation geometry; complete turbine-to-generator CAD is not sourced"
  };
  const material=(color,metalness=.65,roughness=.32,extra={})=>new THREE.MeshStandardMaterial({color,metalness,roughness,...extra});
  const m={
    shell:material(0x526b7e,.72,.3), dark:material(0x263d50,.76,.32),
    steel:material(0x9aafbd,.82,.25), shaft:material(0xc18b55,.78,.25),
    cyan:material(0x43c9dc,.58,.26), blue:material(0x568ce2,.6,.28),
    gold:material(0xe0b76d,.68,.25), graphite:material(0x172b3b,.65,.36),
    blade:material(0xd5e3eb,.48,.3), green:material(0x65c7a2,.45,.32)
  };
  function makeGroup(name,source=provenance.illustrative){
    const g=new THREE.Group(); g.name=name; g.userData.provenance=source; groups[name]=g; root.add(g); return g;
  }
  function add(parent,name,geometry,mat,source="ILLUSTRATIVE_GEOMETRY"){
    const o=new THREE.Mesh(geometry,mat.clone()); o.name=name; o.castShadow=true; o.receiveShadow=true; o.userData.provenance=source; parent.add(o); return o;
  }
  function cylX(parent,name,x,len,r,mat,seg=32){
    const g=new THREE.CylinderGeometry(r,r,len,seg); g.rotateZ(Math.PI/2);
    const o=add(parent,name,g,mat); o.position.x=x; return o;
  }
  function ringX(parent,name,r,t,mat,source="ILLUSTRATIVE_GEOMETRY"){
    const g=new THREE.TorusGeometry(r,t,14,64); g.rotateY(Math.PI/2); return add(parent,name,g,mat,source);
  }

  // Coordinate convention: X drivetrain, Y lateral, Z vertical.
  const ground=add(root,"GroundReference",new THREE.PlaneGeometry(24,12),material(0x0b1723,.05,.92));
  ground.position.z=-3.12; ground.userData.provenance="ILLUSTRATIVE_REFERENCE_PLANE";
  const grid=new THREE.GridHelper(22,44,0x36566b,0x1c3447);
  grid.rotation.x=Math.PI/2; grid.position.z=-3.105; grid.material.transparent=true; grid.material.opacity=.38; scene.add(grid);

  const tower=makeGroup("Tower");
  const base=add(tower,"TowerBase",new THREE.CylinderGeometry(.24,.34,.18,24),m.dark); base.rotation.x=Math.PI/2; base.position.set(-3.72,0,-3);
  const mast=add(tower,"TowerMast",new THREE.CylinderGeometry(.1,.23,2.9,24),m.steel); mast.rotation.x=Math.PI/2; mast.position.set(-3.72,0,-1.55);

  const nacelle=makeGroup("Nacelle");
  const body=add(nacelle,"NacelleEnvelope",new THREE.BoxGeometry(5.1,.72,.78),m.shell); body.position.set(-1.35,0,.05);
  const roof=add(nacelle,"NacelleTop",new THREE.BoxGeometry(4.85,.74,.08),m.dark); roof.position.set(-1.35,0,.47);

  const turbine=makeGroup("TurbineRotor");
  const hub=add(turbine,"HAWTHub",new THREE.SphereGeometry(.34,28,20),m.steel); hub.position.set(-4.12,0,.05);
  cylX(turbine,"HubCap",-4.38,.18,.22,m.dark,24);
  const blades=new THREE.Group(); blades.name="ThreeBladeRotor"; blades.position.set(-4.12,0,.05); turbine.add(blades);
  for(let i=0;i<3;i++){
    const b=add(blades,"HAWTBlade"+(i+1),new THREE.CylinderGeometry(.035,.15,2.25,9,1),m.blade);
    const a=i*Math.PI*2/3; b.position.set(0,1.12*Math.cos(a),1.12*Math.sin(a)); b.rotation.x=a;
  }

  const shaft=makeGroup("MainShaft");
  cylX(shaft,"MainDriveShaft",-2.05,4.05,.105,m.shaft,24);
  cylX(shaft,"GearInputCoupling",-.16,.48,.19,m.steel,24);
  cylX(shaft,"GearOutputCoupling",.58,.8,.12,m.shaft,20);
  cylX(shaft,"GeneratorInputShaft",1.12,.52,.10,m.shaft,20);

  // CMG topology counts are source-backed; solid dimensions and axial length are not.
  const inner=makeGroup("CMGInnerRotor",provenance.sourceTopology+"; dimensions illustrative");
  const outer=makeGroup("CMGOuterRotor",provenance.sourceTopology+"; dimensions illustrative");
  const modulator=makeGroup("CMGModulator",provenance.sourceTopology+"; tooth geometry illustrative");
  ringX(inner,"InnerRotorBackIron",.39,.075,m.blue,"ILLUSTRATIVE_GEOMETRY_FROM_SOURCE_TOPOLOGY");
  cylX(inner,"InnerRotorHub",0,.62,.20,m.steel,28);
  for(let i=0;i<4;i++){
    const a=i*Math.PI/2;
    const pm=add(inner,"InnerPermanentMagnet"+(i+1),new THREE.BoxGeometry(.38,.15,.19),i%2?m.cyan:m.gold,provenance.sourceTopology+"; illustrative solid");
    pm.position.set(0,.39*Math.cos(a),.39*Math.sin(a)); pm.rotation.x=a+Math.PI/2;
  }
  ringX(outer,"OuterRotorBackIron",.91,.12,m.dark,"ILLUSTRATIVE_GEOMETRY_FROM_SOURCE_TOPOLOGY");
  for(let i=0;i<10;i++){
    const a=i*Math.PI*2/10;
    const pm=add(outer,"OuterPermanentMagnet"+(i+1),new THREE.BoxGeometry(.42,.19,.22),i%2?m.blue:m.cyan,provenance.sourceTopology+"; illustrative solid");
    pm.position.set(0,.88*Math.cos(a),.88*Math.sin(a)); pm.rotation.x=a+Math.PI/2;
  }
  for(let i=0;i<7;i++){
    const a=i*Math.PI*2/7;
    const tooth=add(modulator,"ModulatorTooth"+(i+1),new THREE.BoxGeometry(.64,.19,.22),m.steel,provenance.sourceTopology+"; illustrative solid");
    tooth.position.set(0,1.12*Math.cos(a),1.12*Math.sin(a)); tooth.rotation.x=a+Math.PI/2;
  }

  const generator=makeGroup("Generator");
  cylX(generator,"GeneratorStator",1.75,.95,.62,m.dark,40);
  ringX(generator,"GeneratorStatorRim",.59,.07,m.steel).position.x=1.75;
  const genRotor=new THREE.Group(); genRotor.name="GeneratorRotor"; generator.add(genRotor);
  cylX(genRotor,"GeneratorRotorCore",1.75,.78,.34,m.shaft,32);
  ringX(genRotor,"GeneratorRotorRim",.35,.055,m.cyan);
  for(let i=0;i<12;i++){
    const a=i*Math.PI*2/12;
    const coil=add(generator,"WindingRepresentation"+(i+1),new THREE.BoxGeometry(.62,.09,.09),i%2?m.blue:m.cyan);
    coil.position.set(1.75,.54*Math.cos(a),.54*Math.sin(a)); coil.rotation.x=a+Math.PI/2;
  }

  const electrical=makeGroup("ElectricalConversion");
  const converter=add(electrical,"PowerConverterCabinet",new THREE.BoxGeometry(.86,.78,1.05),m.graphite); converter.position.set(3.12,0,-.08);
  const display=add(electrical,"ConverterDisplay",new THREE.BoxGeometry(.035,.48,.54),m.cyan); display.position.set(3.12,-.405,-.08);
  const mppt=add(electrical,"MPPTCabinet",new THREE.BoxGeometry(.62,.68,.86),m.blue); mppt.position.set(4.18,0,-.08);
  const mpptDisplay=add(electrical,"MPPTDisplay",new THREE.BoxGeometry(.035,.32,.4),m.green); mpptDisplay.position.set(4.18,-.355,-.08);

  const axes=new THREE.AxesHelper(1.15); axes.position.set(-5.05,-1.55,-2.8); scene.add(axes);
  const sectionPlane=new THREE.Plane(new THREE.Vector3(0,-1,0),0);
  renderer.localClippingEnabled=true;
  renderer.setPixelRatio(Math.min(devicePixelRatio||1,1.5));
  renderer.setClearColor(0x0a1521,1); renderer.shadowMap.enabled=false;
  renderer.outputColorSpace=THREE.SRGBColorSpace;
  renderer.toneMapping=THREE.ACESFilmicToneMapping; renderer.toneMappingExposure=1.15;

  function cameraUpdate(){
    const s=Math.sin(phi);
    camera.position.set(target.x+radius*s*Math.cos(theta),target.y+radius*s*Math.sin(theta),target.z+radius*Math.cos(phi));
    camera.lookAt(target);
  }
  function draw(){renderer.render(scene,camera);}
  function invalidate(){cameraUpdate();draw();}
  function resize(){
    const r=canvas.parentElement.getBoundingClientRect(); if(!r.width||!r.height)return;
    renderer.setSize(r.width,r.height,false); camera.aspect=r.width/r.height; camera.updateProjectionMatrix(); invalidate();
  }
  function applyMode(){
    root.traverse(o=>{
      if(!o.isMesh||!o.material)return;
      const material=o.material;
      const parentName=o.parent?.name||"";
      const cmgPart=["CMGInnerRotor","CMGOuterRotor","CMGModulator"].includes(parentName);
      material.clippingPlanes=mode==="xray"&&o!==ground?[sectionPlane]:[];
      material.clipShadows=mode==="xray";
      if(mode==="xray"){
        material.transparent=true;
        material.opacity=(o===body||o===roof)?0.18:0.48;
        material.depthWrite=false;
      }else if(mode==="magnetic"){
        material.transparent=!cmgPart;
        material.opacity=cmgPart?1:0.13;
        material.depthWrite=cmgPart;
      }else{
        material.transparent=false;material.opacity=1;material.depthWrite=true;
      }
      material.needsUpdate=true;
    });
  }
  function setMode(next){
    if(!["assembly","xray","magnetic","exploded"].includes(next))return;
    mode=next;
    turbine.position.x=mode==="exploded"?-.62:0;
    inner.position.x=mode==="exploded"?-.48:0;
    outer.position.x=mode==="exploded"?.48:0;
    modulator.position.x=mode==="exploded"?.92:0;
    generator.position.x=mode==="exploded"?.72:0;
    electrical.position.x=mode==="exploded"?1.05:0;
    applyMode();
    const descriptions={
      assembly:"Assembly · complete illustrative turbine and drivetrain",
      xray:"X-Ray · half-space section clipping exposes internal components",
      magnetic:"Magnetic · permanent-magnet topology; no computed field vectors",
      exploded:"Exploded · component groups separated along the drivetrain axis"
    };
    if(caption)caption.textContent=descriptions[mode];
    document.querySelectorAll("[data-scene-mode]").forEach(b=>{
      const active=b.dataset.sceneMode===mode; b.classList.toggle("is-active",active); b.setAttribute("aria-pressed",String(active));
    });
    invalidate();
  }
  function animate(now){
    if(!playing){frame=0;return;}
    if(!last)last=now; const dt=Math.min((now-last)/1000,.05); last=now;
    blades.rotation.x+=dt*.38*speed; inner.rotation.x+=dt*.46*speed; outer.rotation.x-=dt*.18*speed; genRotor.rotation.x+=dt*.62*speed;
    draw(); frame=requestAnimationFrame(animate);
  }
  function setPlaying(next){
    playing=next; last=0;
    const b=document.querySelector("#scene-play");
    if(b){b.textContent=playing?"Ⅱ":"▶";b.setAttribute("aria-label",playing?"Pause illustrative animation":"Play illustrative animation");b.title=playing?"Pause visual motion":"Play visual motion";}
    if(frame)cancelAnimationFrame(frame);frame=0;if(playing)frame=requestAnimationFrame(animate);else invalidate();
  }

  canvas.addEventListener("pointerdown",e=>{
    pointer={x:e.clientX,y:e.clientY,theta,phi,pan:e.shiftKey||e.button===1||e.button===2};
    canvas.setPointerCapture(e.pointerId);canvas.classList.add("is-dragging");
  });
  canvas.addEventListener("pointermove",e=>{
    if(!pointer)return;const dx=e.clientX-pointer.x,dy=e.clientY-pointer.y;
    if(pointer.pan){
      const forward=camera.getWorldDirection(new THREE.Vector3());
      const right=new THREE.Vector3().crossVectors(forward,camera.up).normalize();
      target.addScaledVector(right,-dx*radius*.0018);target.addScaledVector(camera.up,dy*radius*.0018);
    }else{theta=pointer.theta-dx*.008;phi=THREE.MathUtils.clamp(pointer.phi+dy*.006,.18,Math.PI-.18);}
    invalidate();
  });
  const end=()=>{pointer=null;canvas.classList.remove("is-dragging");};
  canvas.addEventListener("pointerup",end);canvas.addEventListener("pointercancel",end);
  canvas.addEventListener("wheel",e=>{e.preventDefault();radius=THREE.MathUtils.clamp(radius*Math.exp(e.deltaY*.001),6.5,26);invalidate();},{passive:false});
  canvas.addEventListener("contextmenu",e=>e.preventDefault());
  document.querySelectorAll("[data-scene-mode]").forEach(b=>b.addEventListener("click",()=>setMode(b.dataset.sceneMode)));
  document.querySelector("#scene-play")?.addEventListener("click",()=>setPlaying(!playing));
  document.querySelector("#scene-speed")?.addEventListener("change",e=>{speed=THREE.MathUtils.clamp(Number(e.target.value)||1,.25,2);});
  document.querySelector("#scene-reset")?.addEventListener("click",()=>{
    theta=-.92;phi=1.12;radius=14.5;target.set(0,0,-.25);invalidate();
  });
  if("ResizeObserver"in window)new ResizeObserver(resize).observe(canvas.parentElement);
  else addEventListener("resize",resize,{passive:true});
  document.addEventListener("visibilitychange",()=>{if(document.hidden&&playing)setPlaying(false);});

  setMode("assembly");resize();fallback.hidden=true;canvas.hidden=false;
  if(notice)notice.hidden=true;setPlaying(playing);
  window.__MITHALBACH_SCENE__={renderer,scene,camera,setMode,get mode(){return mode;},get target(){return target.toArray();},provenance};
  window.__MITHALBACH_THREE_READY__=true;
})();
