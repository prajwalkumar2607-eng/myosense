/* Rotatable, schematic regional anatomy. All coordinates are in model space. */
(() => {
  'use strict';
  const add = (a,b) => a.map((v,i)=>v+b[i]);
  const sub = (a,b) => a.map((v,i)=>v-b[i]);
  const mul = (a,k) => a.map(v=>v*k);
  const dot = (a,b) => a.reduce((s,v,i)=>s+v*b[i],0);
  const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const unit = a => mul(a,1/(Math.hypot(...a)||1));
  const mix = (a,b,t) => add(a,mul(sub(b,a),t));
  const meshes = [];
  // Tapered, elliptical muscle bellies with longitudinal fibre shading.
  function spindle(name,region,a,b,width,depth,kind='muscle',bend=[0,0,0]) {
    const axis=unit(sub(b,a));
    const u=unit(cross(axis,Math.abs(axis[2])>.9?[0,1,0]:[0,0,1]));
    const v=unit(cross(axis,u));
    const verts=[], faces=[], rings=14, sides=16;
    for(let i=0;i<=rings;i++){
      const t=i/rings, profile=Math.pow(Math.max(.008,Math.sin(Math.PI*t)),kind==='bone'?.32:.72);
      const center=add(mix(a,b,t),mul(bend,Math.sin(Math.PI*t)));
      for(let j=0;j<sides;j++){
        const ang=j*2*Math.PI/sides;
        verts.push(add(center,add(mul(u,width*profile*Math.cos(ang)),mul(v,depth*profile*Math.sin(ang)))));
      }
    }
    for(let i=0;i<rings;i++) for(let j=0;j<sides;j++){
      const a0=i*sides+j, b0=i*sides+(j+1)%sides, c0=(i+1)*sides+j, d0=(i+1)*sides+(j+1)%sides;
      const stripe=kind==='muscle' ? .91+.09*Math.cos(j*2.8) : 1;
      faces.push([a0,c0,b0,stripe],[b0,c0,d0,stripe]);
    }
    meshes.push({name,region,verts,faces,kind,center:mix(a,b,.5)});
  }
  const bone=(a,b,w,d)=>spindle('',null,a,b,w,d,'bone');
  // Structural landmarks beneath the muscle layers.
  bone([0,1.55,0],[0,1.78,0],.085,.084);
  bone([0,.91,0],[0,1.49,0],.135,.10);
  bone([0,.84,0],[0,1.01,0],.16,.09);
  for(const s of [-1,1]){
    bone([s*.025,1.48,.03],[s*.21,1.44,0],.019,.021);
    bone([s*.21,1.44,0],[s*.32,1.18,0],.036,.035);
    bone([s*.32,1.18,0],[s*.39,.92,0],.026,.026);
    bone([s*.10,.91,0],[s*.11,.49,0],.047,.046);
    bone([s*.11,.49,0],[s*.11,.11,0],.034,.035);
    bone([s*.11,.12,-.035],[s*.11,.045,.14],.048,.045);
    bone([s*.39,.94,0],[s*.40,.81,.01],.044,.025);
  }
  // Bilateral superficial muscles. Region names match the assessment form.
  for(const s of [-1,1]){
    const P=(x,y,z)=>[s*x,y,z];
    const M=(n,r,a,b,w,d,bend)=>spindle(n,r,P(...a),P(...b),w,d,'muscle',bend?P(...bend):[0,0,0]);
    M('Sternocleidomastoid','Neck',[.018,1.49,.065],[.065,1.64,.025],.021,.018);
    M('Upper trapezius','Neck',[.015,1.62,-.06],[.10,1.46,-.075],.034,.023);
    M('Deltoid','Shoulders',[.15,1.48,.005],[.275,1.30,.005],.069,.069);
    M('Pectoralis major','Chest',[.018,1.43,.105],[.205,1.36,.053],.083,.041,[0,.015,.012]);
    M('Biceps brachii','Arms',[.235,1.39,.035],[.315,1.19,.035],.044,.042);
    M('Triceps brachii','Arms',[.235,1.39,-.04],[.32,1.18,-.024],.045,.043);
    M('Brachialis','Elbows',[.285,1.26,.012],[.328,1.15,.014],.031,.031);
    M('Forearm flexors','Arms',[.32,1.18,.025],[.39,.95,.012],.043,.034);
    M('Forearm extensors','Arms',[.32,1.18,-.025],[.39,.95,-.015],.039,.032);
    M('Wrist flexor tendons','Wrists',[.375,1.00,.017],[.402,.89,.014],.018,.018);
    M('Rectus abdominis','Abdomen',[.044,1.31,.09],[.045,1.01,.075],.041,.03);
    M('External oblique','Abdomen',[.14,1.29,.052],[.10,1.00,.052],.04,.035);
    M('Trapezius','Upper back',[.016,1.59,-.06],[.135,1.32,-.095],.065,.034);
    M('Infraspinatus','Upper back',[.08,1.43,-.096],[.20,1.36,-.06],.049,.028);
    M('Latissimus dorsi','Upper back',[.18,1.36,-.064],[.085,1.10,-.077],.065,.032);
    M('Erector spinae','Lower back',[.044,1.26,-.094],[.05,.99,-.082],.035,.028);
    M('Gluteus medius','Hips',[.095,1.01,-.05],[.17,.88,-.025],.051,.049);
    M('Gluteus maximus','Hips',[.035,.98,-.07],[.14,.82,-.057],.072,.056);
    M('Hip flexors','Hips',[.085,1.01,.052],[.13,.84,.043],.043,.034);
    M('Quadriceps','Thighs',[.11,.89,.054],[.11,.52,.042],.077,.061);
    M('Hamstrings','Thighs',[.11,.87,-.05],[.11,.51,-.037],.07,.054);
    M('Quadriceps tendon','Knees',[.11,.57,.047],[.11,.48,.036],.033,.025);
    M('Distal hamstrings','Knees',[.11,.58,-.039],[.11,.46,-.028],.026,.022);
    M('Gastrocnemius','Calves',[.11,.47,-.031],[.11,.19,-.035],.055,.047);
    M('Tibialis anterior','Calves',[.105,.46,.029],[.10,.15,.018],.038,.035);
    M('Achilles tendon','Ankles',[.11,.23,-.037],[.11,.08,-.035],.019,.018);
    M('Ankle stabilizers','Ankles',[.14,.22,.005],[.145,.08,.026],.022,.022);
  }
  const root=document.getElementById('muscleViewer');
  if(!root) return;
  const canvas=root.querySelector('canvas'), ctx=canvas.getContext('2d');
  const picker=root.querySelector('#muscleRegion'), names=root.querySelector('#muscleNames');
  const status=root.querySelector('#muscleStatus');
  const toggle=root.querySelector('#muscleToggle');
  let selectedRegions=new Set();
  let region='', view='front', yaw=0, pitch=0, zoom=1, projected=[], activePointer=null, moved=false, frame=0;
  const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
  function schedule(){ if(!frame) frame=requestAnimationFrame(()=>{frame=0;draw();}); }
  function rotate(p){
    const cy=Math.cos(yaw), sy=Math.sin(yaw), cp=Math.cos(pitch), sp=Math.sin(pitch);
    const x=p[0]*cy+p[2]*sy, z=-p[0]*sy+p[2]*cy;
    return [x,p[1]*cp-z*sp,p[1]*sp+z*cp];
  }
  function draw(){
    if(!ctx) return;
    const rect=canvas.getBoundingClientRect(), w=rect.width, h=rect.height;
    if(!w||!h) return;
    const dpr=Math.min(window.devicePixelRatio||1,2);
    canvas.width=Math.round(w*dpr); canvas.height=Math.round(h*dpr);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    const bg=ctx.createLinearGradient(0,0,w,h);
    bg.addColorStop(0,'#f3f7f6'); bg.addColorStop(1,'#dce9e6');
    ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
    const selected=meshes.filter(m=>m.region===region && region);
    let target=[0,.91,0], span=1.92;
    if(selected.length){
      const points=selected.flatMap(m=>m.verts);
      const lo=[0,1,2].map(i=>Math.min(...points.map(p=>p[i])));
      const hi=[0,1,2].map(i=>Math.max(...points.map(p=>p[i])));
      target=mix(lo,hi,.5);
      span=Math.max(hi[1]-lo[1],(hi[0]-lo[0])*1.35,(hi[2]-lo[2])*1.35,.32)*1.65;
    }
    const scale=Math.min(h/span,w/(span*.68))*zoom*.91;
    const transform=p=>{
      const q=rotate(sub(p,target)), perspective=1/(1-q[2]*.10);
      return [w/2+q[0]*scale*perspective,h/2-q[1]*scale*perspective,q[2]];
    };
    const tris=[];
    for(const m of meshes){
      const pts=m.verts.map(transform), rp=m.verts.map(p=>rotate(sub(p,target)));
      for(const [a,b,c,stripe] of m.faces){
        const normal=unit(cross(sub(rp[b],rp[a]),sub(rp[c],rp[a])));
        // Double-sided shading keeps thin surfaces visible during rotation.
        const n=normal[2]<0?mul(normal,-1):normal;
        const light=clamp(.54+.44*dot(n,unit([-.45,.65,1])),.38,1.1)*stripe;
        const base=m.kind==='bone'?[206,199,180]:m.region===region?[232,110,52]:[163,66,58];
        const color=base.map(v=>Math.round(clamp(v*light+16,0,255)));
        tris.push({p:[pts[a],pts[b],pts[c]],z:(pts[a][2]+pts[b][2]+pts[c][2])/3,
          color:'rgb('+color.join(',')+')',region:m.region});
      }
    }
    tris.sort((a,b)=>a.z-b.z);
    for(const t of tris){
      ctx.beginPath();ctx.moveTo(t.p[0][0],t.p[0][1]);
      ctx.lineTo(t.p[1][0],t.p[1][1]);ctx.lineTo(t.p[2][0],t.p[2][1]);ctx.closePath();
      ctx.fillStyle=t.color;ctx.strokeStyle=t.color;ctx.lineWidth=.55;ctx.fill();ctx.stroke();
    }
    projected=tris;
  }
  function resetCamera(direction=view){
    view=direction; yaw=direction==='back'?Math.PI:0; pitch=0; zoom=1; schedule();
  }
  function setRegion(value){
    region=value||''; picker.value=region;
    const list=[...new Set(meshes.filter(m=>m.region===region&&region).map(m=>m.name))];
    names.textContent=list.length?list.join(' · '):'Select a body area to explore nearby muscles.';
    status.textContent=region?'Showing nearby muscles for '+region+'.':'Showing the full body.';
    toggle.disabled=!region;
    toggle.textContent=selectedRegions.has(region)?'Remove region from assessment':'Add region to assessment';
    toggle.setAttribute('aria-pressed',String(selectedRegions.has(region)));
    zoom=1; schedule();
  }
  function pick(x,y){
    function inside(p){
      const [a,b,c]=p;
      const sign=(u,v)=>(x-v[0])*(u[1]-v[1])-(u[0]-v[0])*(y-v[1]);
      const d=[sign(a,b),sign(b,c),sign(c,a)];
      return !(d.some(n=>n<0)&&d.some(n=>n>0));
    }
    for(let i=projected.length-1;i>=0;i--){
      if(projected[i].region && inside(projected[i].p)){
        setRegion(projected[i].region); return;
      }
    }
  }
  canvas.addEventListener('pointerdown',e=>{
    activePointer={id:e.pointerId,x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY};
    moved=false;canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove',e=>{
    if(!activePointer||activePointer.id!==e.pointerId)return;
    if(Math.hypot(e.clientX-activePointer.startX,e.clientY-activePointer.startY)>4) moved=true;
    if(moved){
      yaw+=(e.clientX-activePointer.x)*.012;
      pitch=clamp(pitch+(e.clientY-activePointer.y)*.009,-1.15,1.15);
      activePointer.x=e.clientX;activePointer.y=e.clientY;schedule();
    }
  });
  canvas.addEventListener('pointerup',e=>{
    if(!activePointer||activePointer.id!==e.pointerId)return;
    if(!moved){const r=canvas.getBoundingClientRect();pick(e.clientX-r.left,e.clientY-r.top);}
    activePointer=null;
  });
  canvas.addEventListener('pointercancel',()=>{activePointer=null;});
  canvas.addEventListener('wheel',e=>{e.preventDefault();zoom=clamp(zoom*Math.exp(-e.deltaY*.0015),.65,2.8);schedule();},{passive:false});
  canvas.addEventListener('keydown',e=>{
    const actions={ArrowLeft:()=>yaw-=.2,ArrowRight:()=>yaw+=.2,ArrowUp:()=>pitch=clamp(pitch-.15,-1.15,1.15),ArrowDown:()=>pitch=clamp(pitch+.15,-1.15,1.15),'+':()=>zoom=clamp(zoom*1.2,.65,2.8),'-':()=>zoom=clamp(zoom/1.2,.65,2.8)};
    if(actions[e.key]){e.preventDefault();actions[e.key]();schedule();}
  });
  root.querySelectorAll('[data-camera]').forEach(btn=>btn.addEventListener('click',()=>{
    const a=btn.dataset.camera;
    if(a==='front'||a==='back') resetCamera(a);
    else if(a==='reset') resetCamera();
    else {zoom=clamp(zoom*(a==='in'?1.25:.8),.65,2.8);schedule();}
  }));
  toggle.addEventListener('click',()=>{
    if(region) document.dispatchEvent(new CustomEvent('muscle-toggle-region',{detail:region}));
  });
  picker.addEventListener('change',()=>{
    if(picker.value==='Upper back'||picker.value==='Lower back') resetCamera('back');
    else if(picker.value==='Chest'||picker.value==='Abdomen') resetCamera('front');
    setRegion(picker.value);
  });
  document.addEventListener('muscle-region-selection',e=>{
    selectedRegions=new Set(e.detail.remaining);
    if(e.detail.region && e.detail.selected) setRegion(e.detail.region);
    else if(region===e.detail.region && !e.detail.selected) setRegion(e.detail.remaining[0]||'');
    else if(region) setRegion(region);
  });
  document.addEventListener('muscle-view-change',e=>resetCamera(e.detail));
  if(typeof ResizeObserver!=='undefined') new ResizeObserver(schedule).observe(canvas);
  else window.addEventListener('resize',schedule);
  setRegion(''); resetCamera('front');
})();
