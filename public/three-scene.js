import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js";

(() => {
  "use strict";
  const canvas = document.querySelector("#wind-scene-webgl");
  const fallback = document.querySelector("#wind-scene");
  const notice = document.querySelector("#scene-fallback");
  const caption = document.querySelector("#scene-mode-caption");
  const rendererStatus = document.querySelector("#scene-renderer-status");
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
  let radius=13.2, theta=-0.92, phi=1.12, mode="assembly";
  let playing=!matchMedia("(prefers-reduced-motion: reduce)").matches, speed=1, frame=0, last=0, pointer=null;

  scene.add(new THREE.HemisphereLight(0xc7e9f4,0x172536,2.0));
  const key=new THREE.DirectionalLight(0xe5f5ff,3.2); key.position.set(-5,-8,10); scene.add(key);
  const rim=new THREE.DirectionalLight(0x48cce0,1.7); rim.position.set(4,5,3); scene.add(rim);
  const root=new THREE.Group(); root.name="MITHalbachAssembly"; scene.add(root);
  const groups={};
  const provenance={
    sourceBased:{innerPolePairs:2,outerPolePairs:5,modulatorSegments:7},
    derived:{innerMagnetPositions:4,outerMagnetPositions:10},
    representative:"All lengths and solid geometry are scene units, not metres; no complete turbine-to-generator CAD is sourced"
  };
  const geometryDimensions={
    units:"scene units; non-metric, illustrative, not to scale",
    nacelle:{length:6.8,width:2.1,height:2.1,xMin:-4.2,xMax:2.6},
    tower:{mastLength:4.04,hubHeight:5.17,baseRadius:0.34,axisX:-0.8},
    rotor:{hubRadius:0.29,hubAxialLength:0.58,bladeSpan:2.25,bladeCount:3,bladeSpacingDeg:120,bladeRootChord:0.42,bladeTipChord:0.09,bladeRootThicknessRatio:0.20,bladeTipThicknessRatio:0.10,rootBlendRadius:0.22,spinnerLength:0.62,hubBoltCount:12},
    designRatios:{rotorDiameter:5.18,nacelleLengthToRotorDiameter:6.8/5.18,nacelleHeightToRotorDiameter:2.1/5.18,towerLengthToRotorDiameter:5.17/5.18,shaftDiameterToRotorDiameter:0.21/5.18,generatorActiveLengthToNacelleLength:1.22/6.8,basis:"normalized concept proportions; not a universal wind-turbine standard or validated CAD"},
    mainShaft:{length:4.05,radius:0.105,axis:"X",centerZ:0.05,bearingStations:[-3.2,-1.0],bearingHousingOuterRadius:0.26},
    cmg:{referenceOuterRadiusMm:100,sceneUnitsPerMm:0.0084,innerBackIronOuterRadius:0.6300,innerBackIronRadialThickness:0.0504,innerMagnetCenterRadius:0.6468,innerMagnetRadialThickness:0.0336,innerAirGap:0.0084,modulatorToothCenterRadius:0.7056,modulatorRadialThickness:0.0672,outerAirGap:0.0084,outerMagnetCenterRadius:0.7644,outerMagnetRadialThickness:0.0336,outerBackIronCenterRadius:0.8106,outerBackIronRadialThickness:0.0588,innerMagnetPositions:4,outerMagnetPositions:10,modulatorSegments:7,axialActiveLength:0.62,referenceInnerPolePairs:2,referenceOuterPolePairs:5,modulatorFixedSpeedRatio:-2.5,radialNesting:"inner back iron → 4 mm inner PM → 1 mm inner gap → 8 mm modulator → 1 mm outer gap → 4 mm outer PM → outer back iron",classification:{outerRadius:"A: 100 mm reference",magnetThickness:"A: 4 mm reference",airGaps:"A: 1 mm reference each",modulatorToothRadialThickness:"C: 8 mm illustrative design assumption",ringRadii:"C: preliminary geometric closure; not source-verified"}},
    generator:{axialMin:1.10,axialMax:2.48,statorActiveLength:1.22,rotorActiveLength:1.02,airGap:0.10,outerRadius:0.62,rotorCoreRadius:0.29}
  };
  const material=(color,metalness=.65,roughness=.32,extra={})=>new THREE.MeshStandardMaterial({color,metalness,roughness,...extra});
  const m={
    shell:material(0x526b7e,.72,.3), dark:material(0x263d50,.76,.32),
    steel:material(0x9aafbd,.82,.25), shaft:material(0xc18b55,.78,.25),
    cyan:material(0x43c9dc,.58,.26), blue:material(0x568ce2,.6,.28),
    gold:material(0xe0b76d,.68,.25), graphite:material(0x172b3b,.65,.36),
    blade:material(0xd5e3eb,.48,.3), green:material(0x65c7a2,.45,.32)
  };
  function makeGroup(name,source=provenance.representative){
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
  // True annular-sector solid extruded along the common X drivetrain axis.
  function annularSectorX(rInner,rOuter,halfAngle,axialLength,segments=16){
    const shape=new THREE.Shape();
    const point=(r,a)=>new THREE.Vector2(-r*Math.sin(a),r*Math.cos(a));
    for(let i=0;i<=segments;i++){const a=-halfAngle+2*halfAngle*i/segments,p=point(rOuter,a);if(i===0)shape.moveTo(p.x,p.y);else shape.lineTo(p.x,p.y);}
    for(let i=segments;i>=0;i--){const a=-halfAngle+2*halfAngle*i/segments,p=point(rInner,a);shape.lineTo(p.x,p.y);}
    shape.closePath();
    const g=new THREE.ExtrudeGeometry(shape,{depth:axialLength,bevelEnabled:false,curveSegments:segments,steps:1});
    g.rotateY(Math.PI/2);g.translate(-axialLength/2,0,0);g.computeVertexNormals();return g;
  }

  // Coordinate convention: X drivetrain, Y lateral, Z vertical.
  const ground=add(root,"GroundReference",new THREE.PlaneGeometry(24,12),material(0x0b1723,.05,.92));
  ground.position.z=-5.12; ground.userData.provenance="ILLUSTRATIVE_REFERENCE_PLANE";
  const grid=new THREE.GridHelper(22,44,0x36566b,0x1c3447);
  grid.rotation.x=Math.PI/2; grid.position.z=-5.105; grid.material.transparent=true; grid.material.opacity=.38; scene.add(grid);

  const tower=makeGroup("Tower");
  const base=add(tower,"TowerBase",new THREE.CylinderGeometry(.24,.34,.18,24),m.dark); base.rotation.x=Math.PI/2; base.position.set(-.8,0,-5.0);
  const mast=add(tower,"TowerMast",new THREE.CylinderGeometry(.11,.28,4.04,32,1,true),m.steel); mast.rotation.x=Math.PI/2; mast.position.set(-.8,0,-3.0);
  const baseFlange=add(tower,"TowerBaseFlange",new THREE.TorusGeometry(.30,.035,12,48),m.dark);baseFlange.position.set(-.8,0,-5.02);
  const topFlange=add(tower,"TowerTopFlange",new THREE.TorusGeometry(.135,.025,10,40),m.steel);topFlange.position.set(-.8,0,-1.01);

  const nacelle=makeGroup("Nacelle");
  const body=add(nacelle,"NacelleEnvelope",new THREE.BoxGeometry(6.8,2.1,2.1),m.shell); body.position.set(-.8,0,.05);
  const roof=add(nacelle,"NacelleTop",new THREE.BoxGeometry(6.6,2.06,.08),m.dark); roof.position.set(-.8,0,1.12);
  const nacelleOutline=new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.BoxGeometry(6.8,2.1,2.1)),
    new THREE.LineBasicMaterial({color:0x6e9bb1,transparent:true,opacity:.78})
  );
  nacelleOutline.name="NacelleEnvelopeOutline";nacelleOutline.position.copy(body.position);nacelle.add(nacelleOutline);

  const turbine=makeGroup("TurbineRotor");
  const hub=cylX(turbine,"HAWTHub",-4.12,.58,.29,m.steel,48); hub.position.z=.05;
  const hubFrontFlange=ringX(turbine,"HubFrontFlange",.29,.045,m.dark);hubFrontFlange.position.set(-4.39,0,.05);
  const hubRearFlange=ringX(turbine,"HubRearFlange",.29,.045,m.steel);hubRearFlange.position.set(-3.85,0,.05);
  for(let i=0;i<12;i++){
    const a=i*Math.PI*2/12;
    const bolt=add(turbine,"HubFlangeBolt"+(i+1),new THREE.CylinderGeometry(.018,.018,.045,10),m.gold);
    bolt.rotation.z=Math.PI/2;bolt.position.set(-4.39,.245*Math.cos(a),.05+.245*Math.sin(a));
  }
  const hubCap=add(turbine,"AerodynamicSpinner",new THREE.ConeGeometry(.235,.62,48),m.shell);
  hubCap.rotation.z=Math.PI/2;hubCap.position.set(-4.70,0,.05);
  // Smooth, tapered conceptual blade: airfoil-like sections preserve a coherent chord/thickness hierarchy.
  function makeBladeGeometry(){
    const stations=[
      {r:.24,chord:.42,thickness:.20,twist:20},
      {r:.48,chord:.40,thickness:.18,twist:15},
      {r:1.00,chord:.29,thickness:.115,twist:10},
      {r:1.62,chord:.19,thickness:.105,twist:6},
      {r:2.25,chord:.09,thickness:.10,twist:2}
    ];
    const around=18,positions=[],indices=[];
    for(const station of stations){
      const twist=THREE.MathUtils.degToRad(station.twist),ct=Math.cos(twist),st=Math.sin(twist);
      const profile=[];
      for(let j=0;j<=around/2;j++){
        const x=j/(around/2),x4=x*x*x*x;
        const yt=5*station.thickness*station.chord*(.2969*Math.sqrt(Math.max(x,1e-6))-.1260*x-.3516*x*x+.2843*x*x*x-.1015*x4);
        profile.push([yt,(x-.5)*station.chord]);
      }
      for(let j=around/2;j>=0;j--){
        const x=j/(around/2),x4=x*x*x*x;
        const yt=-5*station.thickness*station.chord*(.2969*Math.sqrt(Math.max(x,1e-6))-.1260*x-.3516*x*x+.2843*x*x*x-.1015*x4);
        profile.push([yt,(x-.5)*station.chord]);
      }
      for(const [thickness,chord] of profile){
        positions.push(thickness*ct-chord*st,station.r,thickness*st+chord*ct);
      }
    }
    const ring=around+2;
    for(let k=0;k<stations.length-1;k++)for(let j=0;j<ring;j++){
      const a=k*ring+j,b=k*ring+(j+1)%ring,c=(k+1)*ring+(j+1)%ring,d=(k+1)*ring+j;
      indices.push(a,b,d,b,c,d);
    }
    const geometry=new THREE.BufferGeometry();
    geometry.setAttribute("position",new THREE.Float32BufferAttribute(positions,3));
    geometry.setIndex(indices);geometry.computeVertexNormals();return geometry;
  }
  const bladeGeometry=makeBladeGeometry();
  const blades=new THREE.Group(); blades.name="ThreeBladeRotor"; blades.position.set(-4.12,0,.05); turbine.add(blades);
  for(let i=0;i<3;i++){
    const azimuth=i*Math.PI*2/3;
    const blade=add(blades,"HAWTBlade"+(i+1),bladeGeometry,m.blade);
    blade.rotation.x=azimuth;
    // Root boot overlaps both the spherical hub and the first airfoil station,
    // creating a continuous, inspectable blade-to-hub transition.
    const boot=add(blades,"BladeRootFairing"+(i+1),new THREE.SphereGeometry(1,24,16),m.steel);
    boot.scale.set(.225,.43,.17);
    boot.position.set(0,.39*Math.cos(azimuth),.39*Math.sin(azimuth));
    boot.rotation.x=azimuth;
  }

  const shaft=makeGroup("MainShaft"); shaft.position.z=.05;
  cylX(shaft,"MainDriveShaft",-2.05,4.05,.105,m.shaft,24);
  cylX(shaft,"GearInputCoupling",-.16,.48,.19,m.steel,24);
  cylX(shaft,"GearOutputCoupling",.58,.8,.12,m.shaft,20);
  cylX(shaft,"GeneratorInputShaft",1.12,.52,.10,m.shaft,20);
  // Two visible bearing stations support the long rotor shaft inside the nacelle.
  for(const [index,x] of [-3.2,-1.0].entries()){
    const pedestal=add(shaft,"MainBearingPedestal"+(index+1),new THREE.BoxGeometry(.46,.62,.72),m.dark);
    pedestal.position.set(x,0,-.48);
    const housing=ringX(shaft,"MainBearingHousing"+(index+1),.22,.065,m.steel);
    housing.position.x=x;housing.position.z=.05;
    const race=ringX(shaft,"MainBearingInnerRace"+(index+1),.145,.025,m.gold);
    race.position.x=x;race.position.z=.05;
  }

  // Coaxial magnetic gear: the seven-piece modulator is physically nested
  // between the inner and outer PM rotors. Counts are source-backed; all
  // radii, clearances and solid dimensions below remain representative scene units.
  const inner=makeGroup("CMGInnerRotor","SOURCE-BASED topology: 2 inner pole pairs; DERIVED 4 pole positions; REPRESENTATIVE dimensions"); inner.position.z=.05;
  const outer=makeGroup("CMGOuterRotor","SOURCE-BASED topology: 5 outer pole pairs; DERIVED 10 pole positions; REPRESENTATIVE dimensions"); outer.position.z=.05;
  const modulator=makeGroup("CMGModulator","SOURCE-BASED topology: 7 modulator segments; REPRESENTATIVE tooth geometry and dimensions"); modulator.position.z=.05;
  ringX(inner,"InnerRotorBackIron",.6048,.0252,m.blue,"CLASS_C_PRELIMINARY_RADIUS; REFERENCE OUTER RADIUS NORMALIZATION");
  cylX(inner,"InnerRotorHub",0,.62,.14,m.steel,28);
  for(let i=0;i<4;i++){
    const a=i*Math.PI/2;
    const pm=add(inner,"InnerPermanentMagnet"+(i+1),annularSectorX(.6300,.6636,Math.PI/4*.82,.62,18),m.cyan,"DERIVED 4 pole positions from 2 source pole pairs; REPRESENTATIVE magnet solid geometry");
    pm.rotation.x=a;
    pm.userData.magnetizationVector=null;pm.userData.magnetizationStatus="UNRESOLVED: source does not specify absolute vector or angular phase";pm.userData.polePositionIndex=i;
  }
  for(let i=0;i<7;i++){
    const a=i*Math.PI*2/7;
    const tooth=add(modulator,"ModulatorTooth"+(i+1),annularSectorX(.6720,.7392,Math.PI/7*.70,.62,14),m.steel,"SOURCE-BASED 7-segment count; REPRESENTATIVE tooth solid");
    tooth.rotation.x=a;
  }
  for(let i=0;i<10;i++){
    const a=i*Math.PI*2/10;
    const pm=add(outer,"OuterPermanentMagnet"+(i+1),annularSectorX(.7476,.7812,Math.PI/10*.82,.62,12),m.blue,"DERIVED 10 pole positions from 5 source pole pairs; REPRESENTATIVE magnet solid");
    pm.rotation.x=a;
    pm.userData.magnetizationVector=null;pm.userData.magnetizationStatus="UNRESOLVED: source does not specify absolute vector or angular phase";pm.userData.polePositionIndex=i;
  }
  ringX(outer,"OuterRotorBackIron",.8106,.0294,m.dark,"CLASS_C_PRELIMINARY_RADIUS; OUTER SURFACE NORMALIZED TO 100 MM REFERENCE");
  // Axial end cheeks visually tie each rotor into a rigid assembly.
  ringX(inner,"InnerRotorEndCheekFront",.6048,.018,m.steel).position.x=-.34;
  ringX(inner,"InnerRotorEndCheekRear",.6048,.018,m.steel).position.x=.34;
  ringX(outer,"OuterRotorEndCheekFront",.8106,.018,m.steel).position.x=-.39;
  ringX(outer,"OuterRotorEndCheekRear",.8106,.018,m.steel).position.x=.39;

  const generator=makeGroup("Generator"); generator.position.z=.05;
  ringX(generator,"GeneratorStatorFrontRim",.54,.08,m.dark).position.x=1.18;
  ringX(generator,"GeneratorStatorRearRim",.54,.08,m.dark).position.x=2.40;
  ringX(generator,"GeneratorStatorCoreRim",.51,.05,m.steel).position.x=1.79;
  const genRotor=new THREE.Group(); genRotor.name="GeneratorRotor"; generator.add(genRotor);
  cylX(genRotor,"GeneratorRotorCore",1.79,1.02,.29,m.shaft,32);
  ringX(genRotor,"GeneratorRotorRim",.30,.045,m.cyan).position.x=1.79;
  for(let i=0;i<12;i++){
    const a=i*Math.PI*2/12;
    const coil=add(generator,"WindingRepresentation"+(i+1),new THREE.BoxGeometry(.68,.08,.08),i%2?m.blue:m.cyan);
    coil.position.set(1.79,.45*Math.cos(a),.45*Math.sin(a)); coil.rotation.x=a+Math.PI/2;
  }

  const axes=new THREE.AxesHelper(1.15); axes.position.set(-5.05,-1.55,-4.8); scene.add(axes);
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
    nacelleOutline.visible=mode!=="magnetic";
    root.traverse(o=>{
      if(!o.isMesh||!o.material)return;
      const material=o.material;
      let parent=o.parent,cmgPart=false;
      while(parent){if(["CMGInnerRotor","CMGOuterRotor","CMGModulator"].includes(parent.name)){cmgPart=true;break;}parent=parent.parent;}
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
        const shell=o===body||o===roof;
        material.transparent=shell;material.opacity=shell?0.36:1;material.depthWrite=!shell;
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
    applyMode();
    const descriptions={
      assembly:"Assembly · translucent nacelle reveals the internal drivetrain",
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
    blades.rotation.x+=dt*.38*speed; inner.rotation.x+=dt*.46*speed; outer.rotation.x-=dt*.184*speed; genRotor.rotation.x+=dt*.62*speed;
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
    theta=-.92;phi=1.12;radius=13.2;target.set(0,0,-.25);invalidate();
  });
  if("ResizeObserver"in window)new ResizeObserver(resize).observe(canvas.parentElement);
  else addEventListener("resize",resize,{passive:true});
  document.addEventListener("visibilitychange",()=>{if(document.hidden&&playing)setPlaying(false);});

  setMode("assembly");resize();
  window.__MITHALBACH_CANVAS_FALLBACK__?.deactivate();
  fallback.hidden=true;canvas.hidden=false;
  if(rendererStatus)rendererStatus.textContent="THREE.JS · WEBGL2";
  if(notice)notice.hidden=true;setPlaying(playing);
  window.__MITHALBACH_SCENE__={renderer,scene,camera,setMode,get mode(){return mode;},get target(){return target.toArray();},provenance,geometryDimensions,
    getBounds(name){scene.updateMatrixWorld(true);const object=scene.getObjectByName(name);if(!object)return null;const box=new THREE.Box3().setFromObject(object);return {min:box.min.toArray(),max:box.max.toArray()};},
    getDesignRatios(){return {...geometryDimensions.designRatios};}
  };
  window.__MITHALBACH_THREE_READY__=true;
})();
