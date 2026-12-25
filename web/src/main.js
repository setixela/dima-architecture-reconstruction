import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {HDRLoader} from 'three/addons/loaders/HDRLoader.js';
import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {EffectComposer} from 'three/addons/postprocessing/EffectComposer.js';
import {RenderPass} from 'three/addons/postprocessing/RenderPass.js';
import {ShaderPass} from 'three/addons/postprocessing/ShaderPass.js';
import {UnrealBloomPass} from 'three/addons/postprocessing/UnrealBloomPass.js';
import S from './scene.json';

const $=s=>document.querySelector(s), Q=new URLSearchParams(location.search), A='./assets/';
const coarse=Q.has('touch')||matchMedia('(pointer:coarse)').matches, small=Math.min(innerWidth,innerHeight)<620;
const quality={pr:Math.min(devicePixelRatio,1.5),lights:coarse?4:6,reflect:!Q.has('noreflect'),reflSize:coarse?.35:.5};
if(Q.has('pr')) quality.pr=+Q.get('pr');
if(Q.get('ui')==='0') document.body.classList.add('bare');

const canvas=$('#c');
let renderer; try{ renderer=new THREE.WebGLRenderer({canvas,antialias:false,powerPreference:'high-performance',stencil:false,preserveDrawingBuffer:Q.has('shot')}); }
catch(e){ $('#msg').textContent='Браузер не поддерживает WebGL 2. Откройте страницу в Chrome, Safari или Firefox последней версии.'; throw e; }
renderer.outputColorSpace=THREE.LinearSRGBColorSpace; renderer.toneMapping=THREE.NoToneMapping; renderer.info.autoReset=false;
const scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(50,1,.12,700); scene.matrixWorldAutoUpdate=true;
scene.fog=new THREE.FogExp2(0x100d0b,.0012);

// ── Шейдерные правки: карта света хранится как sqrt(L/Lmax); рельеф влияет на рассеянный свет; блики гаснут там, где темно
const C=THREE.ShaderChunk;
C.lights_fragment_maps=C.lights_fragment_maps.replace('lightMapTexel.rgb * lightMapIntensity','lightMapTexel.rgb*lightMapTexel.rgb*lightMapIntensity*mix(.62,1.,pow(clamp(dot(normal,nonPerturbedNormal),0.,1.),6.))').replace(/iblIrradiance \+= getIBLIrradiance\([^;]*;/,'');
C.lights_fragment_end+=`
 reflectedLight.directDiffuse*=0.;
 float lmLum=dot(irradiance,vec3(.2126,.7152,.0722));
 float specOcc=clamp(lmLum*uSpecK,.04,1.); reflectedLight.indirectSpecular*=specOcc; reflectedLight.directSpecular*=smoothstep(.0,.55,lmLum*uSpecK)*uSpecD;
`;
const refl={rt:null,matrix:new THREE.Matrix4(),tex:{value:null},on:{value:0}};
function patch(m,{irr=null,refl:rk=0,ds=1,lift=0}){ // irr — равномерная освещённость для дальнего плана
  m.onBeforeCompile=s=>{ s.uniforms.uSpecK={value:.42}; s.uniforms.uSpecD={value:ds}; let head='uniform float uSpecK,uSpecD;\n';
    if(irr){ s.uniforms.uIrr={value:new THREE.Vector3(...irr)}; head+='uniform vec3 uIrr;\n'; s.fragmentShader=s.fragmentShader.replace('#include <lights_fragment_maps>','#include <lights_fragment_maps>\n irradiance+=uIrr;'); }
    if(lift) s.fragmentShader=s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>\n diffuseColor.rgb=diffuseColor.rgb*.95+${lift.toFixed(3)};`);
    if(rk){ s.uniforms.tRefl=refl.tex; s.uniforms.uReflOn=refl.on; s.uniforms.uReflM={value:refl.matrix}; head+='uniform sampler2D tRefl; uniform float uReflOn; varying vec4 vRefl; varying vec3 vWP;\n';
      s.uniforms.uReflM.value=refl.matrix; s.vertexShader='uniform mat4 uReflM; varying vec4 vRefl; varying vec3 vWP;\n'+s.vertexShader.replace('#include <fog_vertex>','#include <fog_vertex>\n vec4 wpR=modelMatrix*vec4(transformed,1.); vWP=wpR.xyz; vRefl=uReflM*wpR;');
      s.fragmentShader=s.fragmentShader.replace('#include <lights_fragment_end>',`#include <lights_fragment_end>
 if(uReflOn>.5){ vec3 wn=inverseTransformDirection(normal,viewMatrix); vec2 ruv=vRefl.xy/vRefl.w+wn.xz*vec2(.045,.10); vec3 rc=vec3(0.); float lod=1.2+4.2*material.roughness; float dv=.012+.030*material.roughness;
   for(int i=-2;i<=2;i++) rc+=min(textureLod(tRefl,ruv+vec2(0.,float(i)*dv),lod).rgb,vec3(7.))*(i==0?.32:abs(i)==1?.22:.12);
   float fr=pow(1.-clamp(dot(geometryViewDir,normal),0.,1.),5.); reflectedLight.indirectSpecular=mix(reflectedLight.indirectSpecular,rc*(.045+.955*fr*(1.-material.roughness*.72)),${rk.toFixed(2)}); }`); }
    s.fragmentShader=head+s.fragmentShader; };
  m.customProgramCacheKey=()=>`${irr?'i':''}${rk}`+'|'+(irr||'')+ds+'|'+lift; return m; }

// ── Небо: тот же градиент, что в Blender
const sky=new THREE.Mesh(new THREE.SphereGeometry(500,32,24),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 d;void main(){float t=clamp(normalize(d).y/.55,0.,1.);gl_FragColor=vec4(mix(vec3(.027,.0215,.0190),vec3(.0095,.0078,.0080),t),1.);}'})); sky.frustumCulled=false; sky.renderOrder=-1; scene.add(sky);

// ── Зеркальные лампы: рассеянный свет уже запечён, эти источники дают только блики
const lamps=S.lights.filter(l=>!/panel|lobby/i.test(l.n)).map(l=>({...l,v:new THREE.Vector3(...l.p)})), pool=[];
for(let i=0;i<quality.lights;i++){ const p=new THREE.PointLight(0xffffff,0,34,2); pool.push(p); scene.add(p); }
function assignLamps(){ const c=camera.position; lamps.forEach(l=>l.k=l.w/(4+l.v.distanceToSquared(c)*.55)); lamps.sort((a,b)=>b.k-a.k); pool.forEach((p,i)=>{const l=lamps[i]; p.position.copy(l.v); p.color.setRGB(...l.c); p.intensity=l.w/(4*Math.PI)*(l.t==='AREA'?1.5:1)*.55;}); }

// ── Загрузка
const manager=new THREE.LoadingManager(), tl=new THREE.TextureLoader(manager), files={};
function progress(k,l,t){ files[k]=[l,t]; let a=0,b=0; for(const [x,y] of Object.values(files)){a+=x;b+=y;} const p=Math.min(99,b?a/b*100:0); $('#bar').style.width=p+'%'; $('.bar').setAttribute('aria-valuenow',p|0); }
const lmTex=(n,ch=1)=>tl.loadAsync(A+n+'.webp').then(t=>{t.flipY=false;t.channel=ch;t.colorSpace=THREE.NoColorSpace;t.generateMipmaps=true;t.minFilter=THREE.LinearMipmapLinearFilter;t.anisotropy=4;return t;});
const twinkle=[], TW={green:4.5,blue:26,red:17,amber:15,white:8,cyan:9,pink:12}; let ready=false;
async function load(){
  files.glb=[0,33e6];
  const gl=new GLTFLoader(manager).setMeshoptDecoder(MeshoptDecoder);
  const [g,lm,tg,tv,tf,ts,env]=await Promise.all([gl.loadAsync(A+'courtyard.glb',e=>progress('glb',e.loaded,e.total||33e6)),fetch(A+'lightmaps.json').then(r=>r.json()),lmTex('lm_ground'),lmTex('lm_veg'),lmTex('lm_facades'),lmTex('lm_structures'),new HDRLoader(manager).loadAsync(A+'env.hdr')]);
  $('#msg').textContent='Включаю свет';
  env.mapping=THREE.EquirectangularReflectionMapping; const pm=new THREE.PMREMGenerator(renderer); scene.environment=pm.fromEquirectangular(env).texture; scene.environmentIntensity=1; env.dispose(); pm.dispose();
  const LM={G:[tg,lm.lm_ground],V:[tv,lm.lm_veg],B:[tf,lm.lm_facades],S:[ts,lm.lm_structures]}, cache=new Map(), an=renderer.capabilities.getMaxAnisotropy();
  g.scene.traverse(o=>{ if(!o.isMesh) return; let n=o; while(n&&!/^[GSBFVN]_/.test(n.name)) n=n.parent; const grp=(n?n.name:'N_')[0], key=grp+o.material.name; let m=cache.get(key);
    if(!m){ m=o.material.clone(); m.name=o.material.name; cache.set(key,m); m.side=/^(twig|needle)$/.test(m.name)?THREE.DoubleSide:THREE.FrontSide; if(/^(glass|spandrel|e_|sign|rules|gifts)/.test(m.name)||grp==='F'||grp==='B') m.side=THREE.DoubleSide;
      for(const k of['map','normalMap','roughnessMap']) if(m[k]) m[k].anisotropy=Math.min(an,8); m.metalnessMap=null; if(grp==='V') m.envMapIntensity=.25; m.vertexColors=!!o.geometry.attributes.color&&/^(paver|twig|needle|tile)$/.test(m.name);
      const L=LM[grp]; if(L){ m.lightMap=L[0]; m.lightMapIntensity=Math.PI*L[1]*(grp==='V'?.42:m.name==='brick_red'?.72:m.name==='grass'?.6:1); if(m.name==='needle'&&n.name==='V_tree') m.lightMapIntensity*=.4; if(m.name==='tile') m.lightMapIntensity*=1.35; if(m.name==='paver') m.lightMapIntensity*=.88; }
      if(m.emissiveIntensity>14) m.emissiveIntensity=14; if(/^e_t_/.test(m.name)) twinkle.push(m); if(m.name==='gifts') m.emissiveIntensity=.28;
      const rk={tile:.95,paver:.30,concrete_lid:.0,asphalt:.35,paving_far:.25,joint:0}[m.name]||0; patch(m,{irr:grp==='F'?[.20,.175,.15]:grp==='N'?[.5,.45,.4]:null,refl:grp==='G'||m.name==='tile'?rk:0,ds:/^wood/.test(m.name)?.3:grp==='V'?.12:1,lift:m.name==='paver'?.022:0}); }
    o.material=m; o.matrixAutoUpdate=false; if(grp==='N'||grp==='B'||(n&&n.name==='V_tree')) o.layers.enable(1); if(m.name==='tile') o.layers.enable(0); });
  sky.layers.enable(1); pool.forEach(p=>p.layers.enableAll()); scene.add(g.scene); window.__scene=g.scene; assignLamps();
  $('#bar').style.width='100%'; renderer.compile(scene,camera); ready=true; dirty=8; requestAnimationFrame(()=>requestAnimationFrame(()=>{$('#load').classList.add('off'); document.documentElement.dataset.ready='1'; hint(coarse?'Вращайте одним пальцем, приближайте двумя':'Тяните мышью, колесо приближает. Клавиши 1–3 — виды');}));
}

// ── Плоское отражение земли (y=0): рисуются только огни, фасады и ёлка — слой 1
const vcam=new THREE.PerspectiveCamera(), plane=new THREE.Plane(), clip=new THREE.Vector4(), bias=new THREE.Matrix4().set(.5,0,0,.5,0,.5,0,.5,0,0,.5,.5,0,0,0,1), v1=new THREE.Vector3(),v2=new THREE.Vector3(),rm=new THREE.Matrix4(); vcam.layers.set(1);
function renderReflection(){
  if(!quality.reflect||camera.position.y<.05){refl.on.value=0;return;}
  rm.extractRotation(camera.matrixWorld); v1.set(0,0,-1).applyMatrix4(rm).add(camera.position); v1.y*=-1; vcam.position.copy(camera.position); vcam.position.y*=-1; v2.set(0,1,0).applyMatrix4(rm); v2.y*=-1; v2.negate(); vcam.up.copy(v2); vcam.lookAt(v1); vcam.updateMatrixWorld(); vcam.projectionMatrix.copy(camera.projectionMatrix);
  refl.matrix.copy(bias).multiply(vcam.projectionMatrix).multiply(vcam.matrixWorldInverse.copy(vcam.matrixWorld).invert());
  plane.set(new THREE.Vector3(0,1,0),-.02).applyMatrix4(vcam.matrixWorldInverse); clip.set(plane.normal.x,plane.normal.y,plane.normal.z,plane.constant); const p=vcam.projectionMatrix,q=new THREE.Vector4((Math.sign(clip.x)+p.elements[8])/p.elements[0],(Math.sign(clip.y)+p.elements[9])/p.elements[5],-1,(1+p.elements[10])/p.elements[14]); clip.multiplyScalar(2/clip.dot(q)); p.elements[2]=clip.x;p.elements[6]=clip.y;p.elements[10]=clip.z+1;p.elements[14]=clip.w;
  refl.on.value=0; refl.tex.value=null; renderer.setRenderTarget(refl.rt); renderer.clear(); renderer.render(scene,vcam); renderer.setRenderTarget(null); refl.tex.value=refl.rt.texture; refl.on.value=1;
}

// ── Постобработка: MSAA + ореолы + та же кривая, что в tools/grade.py
const rt=new THREE.WebGLRenderTarget(4,4,{type:THREE.HalfFloatType,samples:coarse?2:4}); const composer=new EffectComposer(renderer,rt); composer.addPass(new RenderPass(scene,camera)); const bloom=new UnrealBloomPass(new THREE.Vector2(256,256),.027,.42,1.3); composer.addPass(bloom);
const grade=new ShaderPass({uniforms:{tDiffuse:{value:null},ex:{value:1.8},t:{value:0},asp:{value:1}},vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:`varying vec2 u;uniform sampler2D tDiffuse;uniform float ex,t,asp;
 vec3 F(vec3 v){return (v*(2.51*v+.03))/(v*(2.43*v+.59)+.14);} float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233))+t)*43758.5453);}
 void main(){vec3 x=max(texture2D(tDiffuse,u).rgb,0.)*ex;float L=dot(x,vec3(.2126,.7152,.0722));vec3 T=F(x*.62);float l=F(vec3(L*.62)).x;vec3 y=x/max(L,1e-5)*l;float k=clamp((L-.6)/2.2,0.,1.);y=y*(1.-k)*.55+T*(1.-(1.-k)*.55);y=clamp(y,0.,1.);
 vec2 q=(u-.5)*vec2(min(asp,1.8),1.);y*=1.-.20*smoothstep(.35,1.1,length(q)); y=mix(y*12.92,1.055*pow(max(y,vec3(1e-6)),vec3(1./2.4))-.055,step(.0031308,y)); y+=(h(gl_FragCoord.xy)-.5)*.013; gl_FragColor=vec4(y,1.);}`}); composer.addPass(grade);

// ── Камера и управление
const orbit=new OrbitControls(camera,canvas); Object.assign(orbit,{enableDamping:true,dampingFactor:.07,minDistance:.6,maxDistance:46,maxPolarAngle:Math.PI*.515,zoomToCursor:true,panSpeed:.7,rotateSpeed:.62}); canvas.tabIndex=0; orbit.listenToKeyEvents?.(canvas);
let mode='orbit',dirty=4,yaw=0,pitch=0,tween=null,current=1; const reduce=matchMedia('(prefers-reduced-motion:reduce)').matches;
const VIEWS={1:{...S.views.VIEW_1_overview,dist:13},2:{...S.views.VIEW_2_canopy,dist:8.5},3:{...S.views.VIEW_3_closeup,dist:3.9}};
const vfov=(lens)=>{ const h=2*Math.atan(18/lens), a=camera.aspect; let v=2*Math.atan(Math.tan(h/2)/(16/9)); if(a<16/9) v=Math.min(1.36,2*Math.atan(Math.tan(h/2)/Math.max(a,.62)*(a<1?.80:1))); return THREE.MathUtils.radToDeg(v); };
let lens=21; function setLens(l){lens=l;camera.fov=vfov(l);camera.updateProjectionMatrix();}
function go(n,instant){ const V=VIEWS[n]; current=n; setMode('orbit',true); const p1=new THREE.Vector3(...V.p), t1=p1.clone().addScaledVector(new THREE.Vector3(...V.d),V.dist);
  document.querySelectorAll('[data-v]').forEach(b=>b.classList.toggle('on',+b.dataset.v===n)); if(instant||reduce){camera.position.copy(p1);orbit.target.copy(t1);setLens(V.lens);orbit.update();tween=null;dirty=6;return;}
  tween={t:0,p0:camera.position.clone(),q0:orbit.target.clone(),l0:lens,p1,t1,l1:V.lens}; }
function setMode(m,silent){ mode=m; orbit.enabled=m==='orbit'; $('#walk').setAttribute('aria-pressed',m==='walk'); $('#spin').setAttribute('aria-pressed',m==='spin'); $('#stick').hidden=!(m==='walk'&&coarse); if(m!=='orbit') document.querySelectorAll('[data-v]').forEach(b=>b.classList.remove('on'));
  const d=camera.getWorldDirection(new THREE.Vector3()); yaw=Math.atan2(-d.x,-d.z); pitch=Math.asin(THREE.MathUtils.clamp(d.y,-1,1));
  if(m==='orbit'&&!silent) orbit.target.copy(camera.position).addScaledVector(d,6); if(m==='walk'){tween=null;camera.position.y=1.62;hint(coarse?'Джойстик ведёт, палец поворачивает взгляд':'WASD или стрелки — идти, мышь — смотреть');} if(m==='spin'){tween=null;camera.position.set(0,1.56,0);setLens(33);pitch=.02;hint('Поворот из точки съёмки, как в исходном видео');} dirty=6; }
let ht; function hint(s){const h=$('#hint');h.textContent=s;h.classList.add('on');clearTimeout(ht);ht=setTimeout(()=>h.classList.remove('on'),4200);}
document.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>go(+b.dataset.v)); $('#walk').onclick=()=>setMode(mode==='walk'?'orbit':'walk'); $('#spin').onclick=()=>setMode(mode==='spin'?'orbit':'spin');
const keys={}; addEventListener('keydown',e=>{ if(['1','2','3'].includes(e.key)) go(+e.key); keys[e.code]=1; if(mode==='walk'&&e.code.startsWith('Arrow')) e.preventDefault(); }); addEventListener('keyup',e=>keys[e.code]=0); addEventListener('blur',()=>{for(const k in keys)keys[k]=0});
let drag=null; canvas.addEventListener('pointerdown',e=>{ if(mode!=='orbit'){drag=[e.clientX,e.clientY];canvas.setPointerCapture(e.pointerId);} else tween=null; }); canvas.addEventListener('pointermove',e=>{ if(!drag||mode==='orbit') return; const k=.0032*(camera.fov/50); yaw+=(e.clientX-drag[0])*k; pitch=THREE.MathUtils.clamp(pitch+(e.clientY-drag[1])*k,-1.2,1.2); drag=[e.clientX,e.clientY]; }); for(const t of['pointerup','pointercancel']) canvas.addEventListener(t,()=>drag=null);
const stick=$('#stick'), knob=stick.firstElementChild, sv=[0,0]; stick.addEventListener('pointerdown',e=>{stick.setPointerCapture(e.pointerId);mv(e)}); stick.addEventListener('pointermove',e=>{if(e.buttons||e.pressure)mv(e)}); for(const t of['pointerup','pointercancel']) stick.addEventListener(t,()=>{sv[0]=sv[1]=0;knob.style.transform=''}); function mv(e){const r=stick.getBoundingClientRect();let x=(e.clientX-r.left-56)/44,y=(e.clientY-r.top-56)/44;const l=Math.max(1,Math.hypot(x,y));sv[0]=x/l;sv[1]=y/l;knob.style.transform=`translate(${sv[0]*36}px,${sv[1]*36}px)`;}
// препятствия для прогулки: прямоугольники в плане (x0,z0,x1,z1)
const BLOCK=[[-1.4+.0,6.2,-2.05,8.2],[-5.05,6.2,-4.2,8.2],[-7.85,6.2,-7,8.2],[.9,7.3,4.9,8.1],[7.6,6.9,12.5,8.1],[12.2,-9.1,17.7,-4],[-9.8,-10.6,-3.9,-9.8],[-26.5,2.4,-23,6.1],[-9.4,8.4,12.9,9.4]].map(([a,b,c,d])=>[Math.min(a,c)-.25,Math.min(b,d)-.25,Math.max(a,c)+.25,Math.max(b,d)+.25]);
const free=(x,z)=>x>-33&&x<56&&z>-28.6&&z<27&&!BLOCK.some(b=>x>b[0]&&x<b[2]&&z>b[1]&&z<b[3]);

function resize(){ const [w,h]=Q.has('size')?Q.get('size').split('x').map(Number):[innerWidth,innerHeight]; renderer.setPixelRatio(quality.pr); renderer.setSize(w,h,false); composer.setPixelRatio(quality.pr); composer.setSize(w,h); camera.aspect=w/h; setLens(lens); grade.uniforms.asp.value=w/h; refl.rt?.dispose(); refl.rt=new THREE.WebGLRenderTarget(Math.max(2,w*quality.pr*quality.reflSize|0),Math.max(2,h*quality.pr*quality.reflSize|0),{type:THREE.HalfFloatType,generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter}); dirty=4; }
addEventListener('resize',resize); resize(); go(+(Q.get('view')||1)||1,true); if(Q.has('spin')) setMode('spin');
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();hint('Видеокарта сбросила сцену. Обновите страницу.');});

const timer=new THREE.Timer(); let acc=0,frames=0,slow=0; const last=new THREE.Matrix4(); const stats=window.__stats={};
function frame(){ requestAnimationFrame(frame); timer.update(); const dt=Math.min(.05,timer.getDelta()), T=timer.getElapsed(); if(!ready||document.hidden) return;
  if(tween){ tween.t=Math.min(1,tween.t+dt/2.1); const k=tween.t<.5?4*tween.t**3:1-(-2*tween.t+2)**3/2; camera.position.lerpVectors(tween.p0,tween.p1,k); orbit.target.lerpVectors(tween.q0,tween.t1,k); setLens(tween.l0+(tween.l1-tween.l0)*k); if(tween.t>=1) tween=null; }
  if(mode==='orbit'){ orbit.update(dt); const p=camera.position; if(p.y<.18) p.y=.18; orbit.target.clamp(new THREE.Vector3(-40,0,-34),new THREE.Vector3(60,14,34)); }
  else { if(mode==='spin'&&!drag&&!reduce) yaw-=dt*.105; if(mode==='walk'){ const f=(keys.KeyW||keys.ArrowUp?1:0)-(keys.KeyS||keys.ArrowDown?1:0)-sv[1], r=(keys.KeyD||keys.ArrowRight?1:0)-(keys.KeyA||keys.ArrowLeft?1:0)+sv[0]; if(f||r){ const sp=dt*(keys.ShiftLeft?4.6:2.2), dx=(-Math.sin(yaw)*f+Math.cos(yaw)*r)*sp, dz=(-Math.cos(yaw)*f-Math.sin(yaw)*r)*sp, p=camera.position; if(free(p.x+dx,p.z)) p.x+=dx; if(free(p.x,p.z+dz)) p.z+=dz; } } camera.quaternion.setFromEuler(new THREE.Euler(pitch,yaw,0,'YXZ')); }
  camera.updateMatrixWorld(); const moved=!last.equals(camera.matrixWorld); last.copy(camera.matrixWorld); if(moved) assignLamps();
  if(!reduce) for(let i=0;i<twinkle.length;i++) twinkle[i].emissiveIntensity=(TW[twinkle[i].name.slice(4)]||9)*(.55+.45*Math.sin(T*(1.1+i*.17)+i*2.1)); grade.uniforms.t.value=(T*7)%10;
  renderer.info.reset(); if(moved) dirty=Math.max(dirty,2); if(dirty>0||!refl.tex.value){ dirty--; renderReflection(); } // неподвижная камера — отражение не пересчитывается
  composer.render(dt); stats.tri=renderer.info.render.triangles; stats.calls=renderer.info.render.calls;
  acc+=timer.getDelta(); frames++; if(acc>1.5){ stats.fps=frames/acc; stats.pr=quality.pr; if(!Q.has('pr')&&stats.fps<27){ if(++slow>1){ slow=0; if(quality.pr>1){quality.pr=Math.max(1,quality.pr*.8);resize();} else if(quality.reflect){quality.reflect=false;} else if(quality.pr>.7){quality.pr*=.85;resize();} } } else slow=0; acc=0; frames=0; } }
frame(); load().catch(e=>{console.error(e);$('#msg').textContent='Не удалось загрузить сцену. Проверьте соединение и обновите страницу.';});
window.__view=(p,d,l)=>{setMode('orbit',true);camera.position.set(...p);orbit.target.copy(camera.position).add(new THREE.Vector3(...d).multiplyScalar(6));setLens(l);orbit.update();};
