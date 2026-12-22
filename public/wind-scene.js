(() => {
  "use strict";

  const canvas = document.getElementById("wind-scene");
  const fallback = document.getElementById("scene-fallback");
  if (!canvas) return;
  const rendererStatus = document.getElementById("scene-renderer-status");
  if (rendererStatus) rendererStatus.textContent = "CANVAS 2D FALLBACK";
  const ctx = canvas.getContext("2d", { alpha: false, desynchronized: true });
  if (!ctx) {
    if (rendererStatus) rendererStatus.textContent = "RENDERER UNAVAILABLE";
    if (fallback) fallback.hidden = false;
    return;
  }

  const TAU = Math.PI * 2;
  const state = {
    mode: "assembly",
    yaw: 0.90,
    pitch: 0.20,
    zoom: 1,
    panX: 0,
    panY: 0,
    bladeAngle: 0,
    innerAngle: 0,
    outerAngle: 0,
    generatorAngle: 0,
    playing: !window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    active: true,
    speed: 1,
    width: 900,
    height: 500,
    dpr: 1,
    lastTime: 0,
    frame: 0,
    cameraFrame: 0,
    dragging: null,
    geometry: []
  };

  const palette = {
    shell: "#617b8d",
    shellDark: "#263e51",
    steel: "#8297a7",
    steelDark: "#435b6c",
    cyan: "#43c9dc",
    cyanLight: "#8ceaf0",
    blue: "#6397ee",
    blueDark: "#315c9d",
    copper: "#c18b55",
    gold: "#e0b76d",
    graphite: "#172b3b",
    white: "#d9e7ed",
    green: "#64c9a1"
  };

  const add = (points, color, stroke = null, alpha = 1) => {
    state.geometry.push({ type: "poly", points, color, stroke, alpha });
  };
  const edge = (a, b, color, width = 1, alpha = 1) => {
    state.geometry.push({ type: "line", points: [a, b], color, width, alpha });
  };

  function box(cx, cy, cz, sx, sy, sz, color, options = {}) {
    const x = sx / 2, y = sy / 2, z = sz / 2;
    const vertices = [
      [-x,-y,-z],[x,-y,-z],[x,y,-z],[-x,y,-z],
      [-x,-y,z],[x,-y,z],[x,y,z],[-x,y,z]
    ].map(([px,py,pz]) => {
      const a = options.rotateX || 0, c = Math.cos(a), s = Math.sin(a);
      return [cx + px, cy + py*c - pz*s, cz + py*s + pz*c];
    });
    const faces = [[0,1,2,3],[4,7,6,5],[0,4,5,1],[1,5,6,2],[2,6,7,3],[3,7,4,0]];
    const shades = options.shades || [0.68,1,0.82,0.92,0.72,0.78];
    faces.forEach((face, i) => add(face.map(index => vertices[index]), tint(color, shades[i]), options.stroke || "#07131d", options.alpha ?? 1));
  }

  function tint(hex, factor) {
    const value = hex.replace("#", "");
    const rgb = [0,2,4].map(index => parseInt(value.slice(index,index+2),16));
    return "#" + rgb.map(channel => Math.max(0,Math.min(255,Math.round(channel*factor))).toString(16).padStart(2,"0")).join("");
  }

  function cylinderX(x0, x1, radius, color, segments = 28, rotation = 0, alpha = 1, caps = true) {
    const near = [], far = [];
    for (let i=0;i<segments;i++) {
      const a = TAU*i/segments + rotation;
      near.push([x0, radius*Math.cos(a), radius*Math.sin(a)]);
      far.push([x1, radius*Math.cos(a), radius*Math.sin(a)]);
    }
    for (let i=0;i<segments;i++) {
      const j=(i+1)%segments;
      const shade=0.68+0.32*(0.5+0.5*Math.sin(TAU*i/segments+0.8));
      add([near[i],near[j],far[j],far[i]],tint(color,shade),"#0a1722",alpha);
    }
    if(caps){
      add(near.slice().reverse(),tint(color,0.72),"#0a1722",alpha);
      add(far,tint(color,1.12),"#0a1722",alpha);
    }
  }

  function cylinderZ(z0,z1,r0,r1,color,segments=24,cx=-1.25,cy=0) {
    const low=[],high=[];
    for(let i=0;i<segments;i++){
      const a=TAU*i/segments;
      low.push([cx+r0*Math.cos(a),cy+r0*Math.sin(a),z0]);
      high.push([cx+r1*Math.cos(a),cy+r1*Math.sin(a),z1]);
    }
    for(let i=0;i<segments;i++){
      const j=(i+1)%segments;
      add([low[i],low[j],high[j],high[i]],tint(color,0.68+0.32*(i%4)/3),"#0b1721");
    }
    add(high,tint(color,1.08),"#0b1721");
  }

  function beamBlade(angle, radius, widthRoot, widthTip, color) {
    const direction=[0,Math.cos(angle),Math.sin(angle)];
    const side=[0,-Math.sin(angle),Math.cos(angle)];
    const across=(r,w,sign)=>[direction[1]*r+side[1]*w*sign,direction[2]*r+side[2]*w*sign];
    const x0=-4.52,x1=-4.42; // Blade root is attached to the HAWT hub at x = -4.45.
    const r0=0.22,r1=radius;
    const vertices=[
      [x0,...across(r0,widthRoot/2,-1)],[x0,...across(r0,widthRoot/2,1)],
      [x1,...across(r0,widthRoot/2,1)],[x1,...across(r0,widthRoot/2,-1)],
      [x0,...across(r1,widthTip/2,-1)],[x0,...across(r1,widthTip/2,1)],
      [x1,...across(r1,widthTip/2,1)],[x1,...across(r1,widthTip/2,-1)]
    ];
    const faces=[[0,1,5,4],[3,7,6,2],[0,4,7,3],[1,2,6,5],[0,3,2,1],[4,5,6,7]];
    faces.forEach((face,i)=>add(face.map(k=>vertices[k]),tint(color,[0.7,0.88,0.64,0.95,0.72,1][i]),"#142b3a"));
  }

  function magneticGear(exploded) {
    const shift=exploded?0.55:0;
    const center=-0.05;
    // Outer rotor yoke and modulator ring.
    cylinderX(center-0.34+shift,center+0.34+shift,1.02,palette.steelDark,40,state.outerAngle, state.mode==="magnetic"?0.22:0.72,false);
    // Inner rotor core.
    cylinderX(center-0.47-shift,center+0.47-shift,0.48,palette.blueDark,36,state.innerAngle);
    cylinderX(center-0.52-shift,center+0.52-shift,0.24,palette.steel,28,state.innerAngle);
    // Outer permanent magnets, alternating visual pole colours.
    for(let i=0;i<10;i++){
      const a=TAU*i/10+state.outerAngle;
      const r=0.79;
      const y=r*Math.cos(a),z=r*Math.sin(a);
      box(center+shift,y,z,0.47,0.20,0.17,i%2?palette.blue:palette.cyan,{rotateX:a+Math.PI/2,stroke:"#102435"});
    }
    // Inner rotor permanent magnets.
    for(let i=0;i<4;i++){
      const a=TAU*i/4+state.innerAngle;
      const r=0.38;
      box(center-shift,r*Math.cos(a),r*Math.sin(a),0.72,0.17,0.14,i%2?palette.gold:palette.cyanLight,{rotateX:a+Math.PI/2});
    }
    // Ferromagnetic modulator teeth, separated from the PM arrays.
    for(let i=0;i<7;i++){
      const a=TAU*i/7;
      const r=1.12;
      box(center+shift,r*Math.cos(a),r*Math.sin(a),0.64,0.22,0.25,palette.steel,{rotateX:a+Math.PI/2});
    }
    cylinderX(center-0.45,center+0.45,0.13,palette.copper,24);
    // Magnetic direction indicators are illustrative, not solver field vectors.
    if(state.mode==="magnetic"){
      for(let i=0;i<4;i++){
        const a=TAU*i/4+state.innerAngle;
        const r0=0.54,r1=0.72;
        const p0=[center-shift,r0*Math.cos(a),r0*Math.sin(a)];
        const p1=[center-shift,r1*Math.cos(a),r1*Math.sin(a)];
        edge(p0,p1,palette.cyanLight,3,1);
      }
    }
  }

  function buildScene() {
    state.geometry.length=0;
    const exploded=state.mode==="exploded";
    const xray=state.mode==="xray";
    const magnetic=state.mode==="magnetic";
    const separation=exploded?0.7:0;

    // Foundation and tapered tower.
    cylinderZ(-3.2,-3.0,0.55,0.55,palette.steelDark,32,-1.25,0);
    cylinderZ(-3.0,-0.12,0.23,0.12,palette.steel,28,-1.25,0);
    cylinderZ(-0.15,0.03,0.2,0.2,palette.steelDark,24,-1.25,0);
    // Main nacelle: transparent in X-Ray and magnetic inspection modes.
    box(-1.25,0,0.28,5.9,0.72,0.68,palette.shell,{
      alpha:xray?0.10:magnetic?0.16:0.32,
      stroke:xray?"#8bb7c8":"#182f40"
    });
    box(-1.25,0,0.64,5.55,0.68,0.06,palette.steelDark,{alpha:xray?0.08:0.24});
    // Turbine hub and three blades.
    cylinderX(-4.45,-4.08,0.38,palette.steel,28);
    cylinderX(-4.58,-4.43,0.27,palette.steelDark,24);
    for(let i=0;i<3;i++) beamBlade(state.bladeAngle+TAU*i/3,2.15,0.35,0.11,i===1?palette.white:palette.steel);
    // Main shaft and coupling, aligned on drivetrain axis.
    cylinderX(-4.08,-0.65,0.105,palette.copper,24);
    const shaftMarkAngle=state.innerAngle;
    box(-2.0,0.14*Math.cos(shaftMarkAngle),0.14*Math.sin(shaftMarkAngle),0.62,0.065,0.065,palette.gold,{rotateX:shaftMarkAngle});
    cylinderX(-0.75,-0.45,0.19,palette.steel,24);
    cylinderX(-0.6,0.9,0.11,palette.copper,20);
    // Gear body and axial separators.
    magneticGear(exploded);
    // Generator rotor/stator assembly.
    cylinderX(1.25+separation,2.15+separation,0.74,palette.steelDark,36,state.generatorAngle,0.9);
    cylinderX(1.18+separation,2.22+separation,0.56,palette.copper,36,state.generatorAngle,0.9);
    cylinderX(1.1+separation,2.3+separation,0.24,palette.steel,28,state.generatorAngle);
    for(let i=0;i<12;i++){
      const a=TAU*i/12+state.generatorAngle;
      box(1.72+separation,0.62*Math.cos(a),0.62*Math.sin(a),0.78,0.12,0.12,i%2?palette.blue:palette.cyan,{rotateX:a+Math.PI/2});
    }
    // Power conversion cabinet and connection cable.
    box(3.05+separation,0,-0.05,0.86,0.82,1.05,palette.graphite,{stroke:"#527187"});
    box(3.05+separation,-0.42,0.18,0.45,0.025,0.5,palette.cyan,{stroke:"#1b3a4b"});
    for(let i=0;i<3;i++) box(2.55+separation,0.15-i*0.16,-0.05,0.28,0.045,0.045,palette.copper);
    // Dedicated MPPT controller cabinet, distinct from the power converter.
    box(4.08+separation,0,-0.05,0.58,0.68,0.82,palette.blueDark,{stroke:"#6b9fff"});
    box(4.08+separation,-0.35,0.16,0.27,0.025,0.38,palette.cyan,{stroke:"#1b3a4b"});
    edge([3.52+separation,0,-0.05],[3.78+separation,0,-0.05],palette.copper,3,0.95);
    // Nacelle cutaway window and support frame.
    if(xray||magnetic||exploded){
      edge([-3.55,-0.37,0.62],[0.92, -0.37,0.62],"#78aabd",1.2,0.75);
      edge([-3.55,0.37,0.62],[0.92,0.37,0.62],"#78aabd",1.2,0.75);
      edge([-3.55,-0.37,-0.06],[0.92,-0.37,-0.06],"#78aabd",1.2,0.75);
    }
    // Ground plane reference.
    for(let i=-5;i<=5;i++){
      edge([-5.5,i*0.55,-3.18],[4.2,i*0.55,-3.18],"#294457",0.7,0.42);
      edge([i*0.75,-3,-3.18],[i*0.75,3,-3.18],"#294457",0.7,0.32);
    }
    // Direction arrows in magnetic inspection mode.
    if(magnetic){
      for(let i=0;i<10;i++){
        const a=TAU*i/10+state.outerAngle;
        const r=1.31;
        const p0=[0.02,r*Math.cos(a),r*Math.sin(a)];
        const p1=[0.02,(r+0.28)*Math.cos(a),(r+0.28)*Math.sin(a)];
        edge(p0,p1,i%2?palette.blue:palette.cyan,2.4,0.95);
      }
    }
  }

  function project(point) {
    const [x,y,z]=point;
    const cy=Math.cos(state.yaw), sy=Math.sin(state.yaw);
    const cp=Math.cos(state.pitch), sp=Math.sin(state.pitch);
    const horizontal=cy*x-sy*y;
    const depth0=sy*x+cy*y;
    const vertical=cp*z-sp*depth0;
    const depth=sp*z+cp*depth0;
    const focal=Math.min(state.width,state.height)*1.25*state.zoom;
    const perspective=focal/(depth+10.8);
    return {
      x:state.width*0.5+state.panX+horizontal*perspective,
      y:state.height*0.52+state.panY-vertical*perspective,
      depth
    };
  }

  function render() {
    if (!state.active) return;
    const {width,height}=state;
    ctx.setTransform(state.dpr,0,0,state.dpr,0,0);
    const gradient=ctx.createRadialGradient(width*0.5,height*0.44,10,width*0.5,height*0.5,Math.max(width,height)*0.7);
    gradient.addColorStop(0,"#183246");
    gradient.addColorStop(0.55,"#0d1b29");
    gradient.addColorStop(1,"#08121d");
    ctx.fillStyle=gradient;
    ctx.fillRect(0,0,width,height);

    const drawables=[];
    for(const item of state.geometry){
      const projected=item.points.map(project);
      const depth=projected.reduce((sum,p)=>sum+p.depth,0)/projected.length;
      drawables.push({item,projected,depth});
    }
    drawables.sort((a,b)=>b.depth-a.depth);
    for(const entry of drawables){
      const {item,projected}=entry;
      ctx.save();
      ctx.globalAlpha=item.alpha??1;
      if(item.type==="poly"){
        ctx.beginPath();
        ctx.moveTo(projected[0].x,projected[0].y);
        for(let i=1;i<projected.length;i++)ctx.lineTo(projected[i].x,projected[i].y);
        ctx.closePath();
        ctx.fillStyle=item.color;
        ctx.fill();
        if(item.stroke){ctx.strokeStyle=item.stroke;ctx.lineWidth=0.7;ctx.stroke();}
      }else{
        ctx.beginPath();
        ctx.moveTo(projected[0].x,projected[0].y);
        ctx.lineTo(projected[1].x,projected[1].y);
        ctx.strokeStyle=item.color;
        ctx.lineWidth=item.width||1;
        ctx.stroke();
      }
      ctx.restore();
    }
    // Soft component annotations stay in screen space and do not obscure the mechanism.
    if(state.mode==="magnetic"){
      ctx.fillStyle="#8ceaf0";
      ctx.font="10px Segoe UI, sans-serif";
      ctx.fillText("PM POLARITY / SCHEMATIC DIRECTION",14,height-18);
    }
  }

  function resize() {
    if (!state.active) return;
    const rect=canvas.getBoundingClientRect();
    if(!rect.width||!rect.height)return;
    state.width=rect.width;
    state.height=rect.height;
    state.dpr=Math.min(window.devicePixelRatio||1,1.5);
    canvas.width=Math.round(rect.width*state.dpr);
    canvas.height=Math.round(rect.height*state.dpr);
    buildScene();
    render();
  }

  function invalidate() {
    if (!state.active) return;
    buildScene();
    render();
  }

  function animate(now) {
    if(!state.active||!state.playing){state.frame=0;return;}
    if(!state.lastTime)state.lastTime=now;
    const dt=Math.min((now-state.lastTime)/1000,0.05);
    state.lastTime=now;
    const factor=state.speed;
    state.bladeAngle+=dt*0.42*factor;
    state.innerAngle+=dt*0.58*factor;
    state.outerAngle-=dt*0.21*factor;
    state.generatorAngle+=dt*0.82*factor;
    buildScene();
    render();
    state.frame=requestAnimationFrame(animate);
  }

  function setPlaying(playing) {
    if (!state.active) return;
    state.playing=playing;
    state.lastTime=0;
    const button=document.getElementById("scene-play");
    if(button){
      button.textContent=playing?"Ⅱ":"▶";
      button.setAttribute("aria-label",playing?"Pause illustrative animation":"Play illustrative animation");
      button.title=playing?"Pause animation":"Play animation";
    }
    if(state.frame)cancelAnimationFrame(state.frame);
    state.frame=0;
    if(playing)state.frame=requestAnimationFrame(animate);
    else invalidate();
  }

  const cameraPresets = {
    assembly: { yaw: 0.90, pitch: 0.20, zoom: 1, panX: 0, panY: 0 },
    xray: { yaw: 0.94, pitch: 0.22, zoom: 1.12, panX: 0, panY: 0 },
    magnetic: { yaw: 1.05, pitch: 0.12, zoom: 1.34, panX: -18, panY: 4 },
    exploded: { yaw: 0.75, pitch: 0.23, zoom: 0.96, panX: 0, panY: 0 }
  };

  function transitionCamera(target, duration = 520) {
    if (!state.active) return;
    if (state.cameraFrame) cancelAnimationFrame(state.cameraFrame);
    const start = {
      yaw: state.yaw, pitch: state.pitch, zoom: state.zoom,
      panX: state.panX, panY: state.panY
    };
    const startedAt = performance.now();
    const tick = now => {
      if (!state.active) { state.cameraFrame=0; return; }
      const linear = Math.min(1, (now - startedAt) / duration);
      const eased = linear < 0.5 ? 4 * linear * linear * linear : 1 - Math.pow(-2 * linear + 2, 3) / 2;
      for (const key of ["yaw", "pitch", "zoom", "panX", "panY"]) {
        state[key] = start[key] + (target[key] - start[key]) * eased;
      }
      render();
      if (linear < 1) state.cameraFrame = requestAnimationFrame(tick);
      else state.cameraFrame = 0;
    };
    state.cameraFrame = requestAnimationFrame(tick);
  }

  function setMode(mode) {
    if(!state.active||!["assembly","xray","magnetic","exploded"].includes(mode))return;
    state.mode=mode;
    transitionCamera(cameraPresets[mode]);
    const descriptions={
      assembly:"Complete system · turbine, drivetrain, magnetic transmission and generator",
      xray:"X-Ray view · nacelle transparency reveals the internal shaft and transmission",
      magnetic:"Magnetic view · permanent-magnet arrays and schematic magnetization directions",
      exploded:"Exploded view · major assemblies separated along the drivetrain axis"
    };
    document.querySelectorAll("[data-scene-mode]").forEach(button=>{
      const active=button.dataset.sceneMode===mode;
      button.classList.toggle("is-active",active);
      button.setAttribute("aria-pressed",String(active));
    });
    const caption=document.getElementById("scene-mode-caption");
    if(caption)caption.textContent=descriptions[mode];
    invalidate();
  }

  canvas.addEventListener("pointerdown",event=>{
    if(state.cameraFrame){cancelAnimationFrame(state.cameraFrame);state.cameraFrame=0;}
    state.dragging={x:event.clientX,y:event.clientY,yaw:state.yaw,pitch:state.pitch,panX:state.panX,panY:state.panY,pan:event.shiftKey||event.button===1};
    canvas.setPointerCapture(event.pointerId);
    canvas.classList.add("is-dragging");
  });
  canvas.addEventListener("pointermove",event=>{
    if(!state.dragging)return;
    const dx=event.clientX-state.dragging.x,dy=event.clientY-state.dragging.y;
    if(state.dragging.pan){
      state.panX=state.dragging.panX+dx;
      state.panY=state.dragging.panY+dy;
    }else{
      state.yaw=state.dragging.yaw+dx*0.008;
      state.pitch=Math.max(-0.9,Math.min(0.95,state.dragging.pitch+dy*0.006));
    }
    invalidate();
  });
  const endDrag=()=>{state.dragging=null;canvas.classList.remove("is-dragging");};
  canvas.addEventListener("pointerup",endDrag);
  canvas.addEventListener("pointercancel",endDrag);
  canvas.addEventListener("wheel",event=>{
    event.preventDefault();
    state.zoom=Math.max(0.62,Math.min(1.9,state.zoom*Math.exp(-event.deltaY*0.001)));
    invalidate();
  },{passive:false});
  canvas.addEventListener("contextmenu",event=>event.preventDefault());

  document.querySelectorAll("[data-scene-mode]").forEach(button=>{
    button.addEventListener("click",()=>{if(state.active)setMode(button.dataset.sceneMode);});
  });
  const playButton=document.getElementById("scene-play");
  if(playButton)playButton.addEventListener("click",()=>{if(state.active)setPlaying(!state.playing);});
  const speed=document.getElementById("scene-speed");
  if(speed)speed.addEventListener("change",()=>{if(state.active)state.speed=Math.max(0.25,Math.min(2,Number(speed.value)||1));});
  const reset=document.getElementById("scene-reset");
  if(reset)reset.addEventListener("click",()=>{
    if(state.active)transitionCamera(cameraPresets.assembly);
  });

  if("ResizeObserver" in window)new ResizeObserver(resize).observe(canvas);
  else window.addEventListener("resize",resize,{passive:true});
  document.addEventListener("visibilitychange",()=>{
    if(document.hidden&&state.playing)setPlaying(false);
  });
  window.__MITHALBACH_CANVAS_FALLBACK__ = {
    get active() { return state.active; },
    deactivate() {
      state.active=false;
      if(state.frame)cancelAnimationFrame(state.frame);
      if(state.cameraFrame)cancelAnimationFrame(state.cameraFrame);
      state.frame=0;state.cameraFrame=0;
    },
    activate() {
      state.active=true;
      if(rendererStatus)rendererStatus.textContent="CANVAS 2D FALLBACK";
      resize();invalidate();
      if(state.playing&&!state.frame)state.frame=requestAnimationFrame(animate);
    }
  };
  resize();
  setPlaying(state.playing);
})();