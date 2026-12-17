/* Anatomical mesh explorer. Local assets only; schematic fallback if WebGL fails. */
(() => {
  'use strict';
  const root=document.getElementById('muscleViewer');
  if(!root) return;
  const base=new URL('.',document.currentScript.src);
  const canvas=root.querySelector('canvas');
  const picker=root.querySelector('#muscleRegion');
  const names=root.querySelector('#muscleNames');
  const status=root.querySelector('#muscleStatus');
  const toggle=root.querySelector('#muscleToggle');
  const loading=root.querySelector('#muscleLoading');
  const groups={
    Neck:['neck','traps'], Shoulders:['shoulders'], Chest:['chest'],
    Abdomen:['abdominals'], 'Upper back':['middle back','lats','traps'],
    'Lower back':['lower back'], Hips:['glutes','abductors','adductors'],
    Arms:['biceps','triceps','forearms'], Elbows:['biceps','triceps','forearms'],
    Wrists:['forearms'], Thighs:['quadriceps','hamstrings','adductors'],
    Knees:['quadriceps','hamstrings','calves'], Calves:['calves'], Ankles:['calves']
  };
  let region='', selected=new Set(), api=null;
  const events=new AbortController(), on={signal:events.signal};
  function update(value){
    region=value||'';picker.value=region;
    toggle.disabled=!region||region==='full';
    toggle.textContent=selected.has(region)?'Remove region from assessment':'Add region to assessment';
    toggle.setAttribute('aria-pressed',String(selected.has(region)));
    status.textContent=region==='full'?'Full-body anatomical view.':region?'Showing nearby muscles for '+region+'.':'Upper-body anatomical view.';
    if(api) api.focus(region);
  }
  toggle.addEventListener('click',()=>{if(region)document.dispatchEvent(new CustomEvent('muscle-toggle-region',{detail:region}));},on);
  picker.addEventListener('change',()=>update(picker.value),on);
  document.addEventListener('muscle-region-selection',e=>{
    selected=new Set(e.detail.remaining);
    if(e.detail.selected)update(e.detail.region);
    else if(region===e.detail.region)update(e.detail.remaining[0]||'');
    else update(region);
  },on);
  document.addEventListener('muscle-view-change',e=>{if(api)api.face(e.detail);},on);
  function fallback(error){
    events.abort();
    console.warn('Anatomical model unavailable; using simplified viewer.',error);
    // A canvas with a WebGL context cannot be reused for a 2D context.
    const fullOption=picker.querySelector('option[value="full"]');
    if(fullOption)fullOption.remove();
    picker.options[0].textContent='Full body';picker.value='';
    const replacement=canvas.cloneNode(false);
    canvas.replaceWith(replacement);
    const script=document.createElement('script');
    script.src=new URL('muscle-viewer-fallback.js',base).href;
    script.onload=()=>{if(loading)loading.hidden=true;};
    document.head.appendChild(script);
  }
  async function start(){
    const {THREE,GLTFLoader,DRACOLoader,OrbitControls}=await import('../vendor/three/anatomy-renderer.js');
    const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true,powerPreference:'high-performance'});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));
    renderer.outputColorSpace=THREE.SRGBColorSpace;
    renderer.toneMapping=THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure=1.03;
    const scene=new THREE.Scene();
    const camera=new THREE.PerspectiveCamera(32,1,.01,30);
    const controls=new OrbitControls(camera,canvas);
    controls.enableDamping=true;controls.dampingFactor=.12;
    controls.enablePan=true;controls.minDistance=.18;controls.maxDistance=5;
    scene.add(new THREE.HemisphereLight(0xffeee5,0x9babb0,1.35));
    function light(color,intensity,x,y,z){
      const l=new THREE.DirectionalLight(color,intensity);l.position.set(x,y,z);scene.add(l);
    }
    light(0xffe0cd,3.2,2,3,4);
    light(0xd5e8ff,1.0,-3,1,2);
    light(0xffe0c7,1.6,0,2,-3);
    const draco=new DRACOLoader().setDecoderPath(new URL('../vendor/three/draco/',base).href).setWorkerLimit(2);
    const loader=new GLTFLoader().setDRACOLoader(draco);
    const gltf=await loader.loadAsync(new URL('../models/anatomy.glb',base).href);
    draco.dispose();
    const muscles=[];
    // A shared physical material uses per-vertex fibre coordinates aligned to each mesh.
    function material(highlight){
      const mat=new THREE.MeshPhysicalMaterial({
        color:highlight?0xe67c59:0xa9534f,roughness:.42,metalness:0,
        clearcoat:.17,clearcoatRoughness:.48,side:THREE.DoubleSide
      });
      mat.onBeforeCompile=shader=>{
        shader.vertexShader=shader.vertexShader.replace('#include <common>',
          '#include <common>\nattribute vec3 fiberCoord; varying vec3 vFiber;')
          .replace('#include <begin_vertex>','#include <begin_vertex>\nvFiber = fiberCoord;');
        shader.fragmentShader=shader.fragmentShader.replace('#include <common>',
          '#include <common>\nvarying vec3 vFiber;')
          .replace('#include <color_fragment>',`#include <color_fragment>
            float angle = atan(vFiber.y, vFiber.x + 0.00001);
            float flow = angle + 0.035 * sin(vFiber.z * 8.0 + angle * 3.0);
            float fine = sin(flow * 68.0 + vFiber.z * 2.0);
            float strand = sin(flow * 26.0 + 0.6 * sin(vFiber.z * 6.0));
            float aa = 1.0 - smoothstep(0.035, 0.14, fwidth(angle));
            diffuseColor.rgb *= 0.94 + 0.085 * strand + 0.105 * fine * aa;
            float tip = 1.0 - smoothstep(0.015, 0.115, min(vFiber.z, 1.0-vFiber.z));
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.67,0.52,0.43), tip * 0.68);
          `).replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
            float fiberHeight = strand + 0.30 * fine * aa;
            vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
            vec3 r1 = cross(sy, normal), r2 = cross(normal, sx);
            float det = dot(sx, r1);
            normal = normalize(abs(det)*normal - sign(det)*0.00010*
              (dFdx(fiberHeight)*r1 + dFdy(fiberHeight)*r2));
          `);
      };
      return mat;
    }
    const normalMat=material(false), selectedMat=material(true);
    function fibers(geometry){
      const pos=geometry.attributes.position;
      const mean=new THREE.Vector3(), p=new THREE.Vector3();
      for(let i=0;i<pos.count;i++)mean.add(p.fromBufferAttribute(pos,i));
      mean.multiplyScalar(1/pos.count);
      const c=[0,0,0,0,0,0];
      for(let i=0;i<pos.count;i++){
        p.fromBufferAttribute(pos,i).sub(mean);
        c[0]+=p.x*p.x;c[1]+=p.x*p.y;c[2]+=p.x*p.z;
        c[3]+=p.y*p.y;c[4]+=p.y*p.z;c[5]+=p.z*p.z;
      }
      let axis=new THREE.Vector3(0,1,0);
      if(c[0]>c[3]&&c[0]>c[5])axis.set(1,0,0);
      else if(c[5]>c[3])axis.set(0,0,1);
      for(let i=0;i<12;i++){
        const {x,y,z}=axis;
        axis.set(c[0]*x+c[1]*y+c[2]*z,c[1]*x+c[3]*y+c[4]*z,c[2]*x+c[4]*y+c[5]*z).normalize();
      }
      const u=new THREE.Vector3().crossVectors(axis,Math.abs(axis.z)<.85?new THREE.Vector3(0,0,1):new THREE.Vector3(0,1,0)).normalize();
      const v=new THREE.Vector3().crossVectors(axis,u).normalize();
      let lo=Infinity,hi=-Infinity,um=0,vm=0;
      const values=new Float32Array(pos.count*3);
      for(let i=0;i<pos.count;i++){
        p.fromBufferAttribute(pos,i).sub(mean);
        const a=p.dot(u),b=p.dot(v),t=p.dot(axis);
        values.set([a,b,t],i*3);lo=Math.min(lo,t);hi=Math.max(hi,t);
        um=Math.max(um,Math.abs(a));vm=Math.max(vm,Math.abs(b));
      }
      for(let i=0;i<values.length;i+=3){
        values[i]/=um||1;values[i+1]/=vm||1;values[i+2]=(values[i+2]-lo)/(hi-lo||1);
      }
      geometry.setAttribute('fiberCoord',new THREE.BufferAttribute(values,3));
    }
    gltf.scene.traverse(obj=>{
      if(!obj.isMesh)return;
      const data=obj.userData;
      if(data.kind!=='muscle'){obj.visible=false;return;}
      obj.material=normalMat;
      fibers(obj.geometry);
      muscles.push(obj);
    });
    if(!muscles.length)throw new Error('No muscle meshes found');
    scene.add(gltf.scene);scene.updateMatrixWorld(true);
    const bounds=new THREE.Box3();
    muscles.forEach(m=>bounds.expandByObject(m));
    const center=bounds.getCenter(new THREE.Vector3()), size=bounds.getSize(new THREE.Vector3());
    const height=size.y;
    const positions={Neck:.90,Shoulders:.82,Chest:.76,Abdomen:.64,'Upper back':.77,'Lower back':.64,Hips:.52,Arms:.68,Elbows:.62,Wrists:.46,Thighs:.40,Knees:.27,Calves:.17,Ankles:.065};
    function matches(m,r){
      if(!r||!(groups[r]||[]).includes(m.userData.group))return false;
      if(['Elbows','Wrists','Knees','Ankles'].includes(r)){
        const c=new THREE.Box3().setFromObject(m).getCenter(new THREE.Vector3());
        const y=(c.y-bounds.min.y)/height;
        return Math.abs(y-positions[r])<({Elbows:.16,Wrists:.13,Knees:.14,Ankles:.13}[r]);
      }
      return true;
    }
    const tmp=new THREE.Vector3();
    let current='', direction='front', distance=1;
    function frame(r,side=direction){
      current=r||'';direction=side;
      muscles.forEach(m=>{m.material=matches(m,current)?selectedMat:normalMat;});
      let target,span;
      if(current==='full'){
        target=center.clone();span=height*1.12;
      }else if(current){
        target=new THREE.Vector3(center.x,bounds.min.y+height*positions[current],center.z);
        span=height*({Neck:.27,Shoulders:.36,Chest:.44,Abdomen:.42,'Upper back':.52,'Lower back':.38,Hips:.46,Arms:.58,Elbows:.35,Wrists:.32,Thighs:.55,Knees:.34,Calves:.43,Ankles:.27}[current]||.5);
      }else{
        target=new THREE.Vector3(center.x,bounds.min.y+height*.69,center.z);
        span=height*.51;
      }
      controls.target.copy(target);
      const aspect=Math.max(camera.aspect,.65);
      distance=span/(2*Math.tan(THREE.MathUtils.degToRad(camera.fov/2)))*Math.max(1,.80/aspect);
      const angle=side==='back'?Math.PI:(current&&current!=='full'?0:.55);
      camera.position.copy(target).add(tmp.set(Math.sin(angle)*distance,0,Math.cos(angle)*distance));
      controls.update();
      const labels=[...new Set(muscles.filter(m=>matches(m,current)).map(m=>m.userData.label))];
      names.textContent=labels.length?labels.slice(0,6).join(' · ')+(labels.length>6?' · +'+(labels.length-6)+' more':''):'Select a region to highlight nearby muscles.';
    }
    api={focus:r=>frame(r,['Upper back','Lower back'].includes(r)?'back':'front'),face:s=>frame(current,s)};
    root.querySelectorAll('[data-camera]').forEach(btn=>btn.addEventListener('click',()=>{
      const a=btn.dataset.camera;
      if(a==='front'||a==='back')frame(current,a);
      else if(a==='reset')frame(current,direction);
      else {
        const offset=camera.position.clone().sub(controls.target).multiplyScalar(a==='in'?.8:1.25);
        offset.clampLength(controls.minDistance,controls.maxDistance);
        camera.position.copy(controls.target).add(offset);controls.update();
      }
    }));
    const ray=new THREE.Raycaster(), pointer=new THREE.Vector2();
    let down=null;
    canvas.addEventListener('pointerdown',e=>{down=[e.clientX,e.clientY];});
    canvas.addEventListener('pointerup',e=>{
      if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5){down=null;return;}
      down=null;
      const rect=canvas.getBoundingClientRect();
      pointer.set((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1);
      ray.setFromCamera(pointer,camera);
      const hit=ray.intersectObjects(muscles,false)[0];
      if(hit){
        const g=hit.object.userData.group;
        const r=Object.keys(groups).find(k=>groups[k].includes(g)&&!['Elbows','Wrists','Knees','Ankles'].includes(k));
        if(r){update(r);names.textContent=hit.object.userData.label;}
      }
    });
    canvas.addEventListener('keydown',e=>{
      const offset=camera.position.clone().sub(controls.target);
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
        e.preventDefault();offset.applyAxisAngle(new THREE.Vector3(0,1,0),e.key==='ArrowLeft'?.15:-.15);
      }else if(e.key==='+'||e.key==='-'){
        e.preventDefault();offset.multiplyScalar(e.key==='+'?.85:1.18).clampLength(controls.minDistance,controls.maxDistance);
      }else return;
      camera.position.copy(controls.target).add(offset);controls.update();
    });
    function resize(){
      const w=canvas.clientWidth,h=canvas.clientHeight;
      if(!w||!h)return;
      camera.aspect=w/h;camera.updateProjectionMatrix();renderer.setSize(w,h,false);
    }
    new ResizeObserver(resize).observe(canvas);resize();
    frame(region,['Upper back','Lower back'].includes(region)?'back':'front');
    if(loading)loading.hidden=true;
    root.classList.add('model-ready');
    let dirty=true;
    controls.addEventListener('change',()=>{dirty=true;});
    function render(){
      requestAnimationFrame(render);
      if(controls.update())dirty=true;
      if(dirty){renderer.render(scene,camera);dirty=false;}
    }
    render();
  }
  update('');
  start().catch(fallback);
})();
