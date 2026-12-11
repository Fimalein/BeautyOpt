import * as THREE from 'three';
import {OrbitControls} from './vendor/three/examples/jsm/controls/OrbitControls.js';
import {GLTFLoader} from './vendor/three/examples/jsm/loaders/GLTFLoader.js';
const $=id=>document.getElementById(id);
const status=$('viewer-status'),stage=$('stage'),file=$('local-file'),morphs=$('morphs');
let renderer,model=null,center=new THREE.Vector3(),radius=1,entries=[],busy=false;
const scene=new THREE.Scene();
scene.background=new THREE.Color(0xe1e5e9);
const camera=new THREE.PerspectiveCamera(35,1,.01,100);
try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});}
catch(e){status.textContent='WebGLを利用できない環境です。';throw e;}
renderer.setPixelRatio(Math.min(devicePixelRatio||1,2));
stage.appendChild(renderer.domElement);
scene.add(new THREE.HemisphereLight(0xffffff,0x686b78,2.4));
const light=new THREE.DirectionalLight(0xffffff,2.2);light.position.set(3,5,4);scene.add(light);
const controls=new OrbitControls(camera,renderer.domElement);
function draw(){renderer.render(scene,camera);}
controls.addEventListener('change',draw);
new ResizeObserver(()=>{const w=Math.max(1,stage.clientWidth),h=Math.max(1,stage.clientHeight);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();draw();}).observe(stage);
function view(x,z){camera.near=Math.max(radius/1000,.0001);camera.far=radius*100+1;camera.updateProjectionMatrix();camera.position.copy(center).add(new THREE.Vector3(x,0,z).multiplyScalar(radius*3.6));controls.target.copy(center);controls.minDistance=radius*.2;controls.maxDistance=radius*20;controls.update();draw();}
function dispose(o){const geometry=new Set(),materials=new Set(),textures=new Set(),bitmaps=new Set();o.traverse(n=>{if(n.geometry)geometry.add(n.geometry);if(n.skeleton)n.skeleton.dispose();for(const m of Array.isArray(n.material)?n.material:n.material?[n.material]:[]){materials.add(m);for(const v of Object.values(m))if(v?.isTexture)textures.add(v);}});for(const g of geometry)g.dispose();for(const t of textures){if(typeof ImageBitmap!=='undefined'&&t.image instanceof ImageBitmap)bitmaps.add(t.image);t.dispose();}for(const b of bitmaps)b.close();for(const m of materials)m.dispose();}
const profileSave=$('profile-save'),profileFile=$('profile-file'),profileStatus=$('profile-status');
function profileAvailable(){return !busy&&globalThis.BeautyOptMorphControls.isSignedProfile(entries.map(e=>e.control))&&entries.every(e=>e.n===entries[0].n);}
function syncProfile(){const enabled=profileAvailable();profileSave.disabled=!enabled;profileFile.disabled=!enabled;}
function remove(){if(model){scene.remove(model);dispose(model);model=null;}entries=[];morphs.replaceChildren();profileStatus.textContent='';syncProfile();draw();}
function install(o,label){
  o.updateMatrixWorld(true);
  const box=new THREE.Box3().setFromObject(o), size=box.getSize(new THREE.Vector3());
  const nextRadius=size.length()/2;
  if(!Number.isFinite(nextRadius)||nextRadius<1e-8||nextRadius>1e6)throw Error('表示できる形状がありません');
  remove();model=o;scene.add(model);center=box.getCenter(new THREE.Vector3());radius=nextRadius;
  const api=globalThis.BeautyOptMorphControls;
  model.traverse(n=>{if(!n.morphTargetInfluences)return;for(const control of api.controls(n.morphTargetDictionary,n.morphTargetInfluences)){
    if(entries.length>=128)continue;
    const {initial}=control;
    const label=document.createElement('label'), title=document.createElement('span'),input=document.createElement('input'),out=document.createElement('output');
    title.textContent=(n.name?n.name+' / ':'')+control.label;input.type='range';input.min=String(control.min);input.max=String(control.max);input.step='.01';input.value=String(initial);input.setAttribute('aria-label',title.textContent);out.textContent=initial.toFixed(2);
    input.addEventListener('input',()=>{api.apply(n.morphTargetInfluences,control,Number(input.value));out.textContent=Number(input.value).toFixed(2);draw();});
    label.append(title,input,out);morphs.append(label);entries.push({n,control,initial,input,out});
  }});
  if(!entries.length)morphs.textContent='操作可能なモーフターゲットはありません。';
  syncProfile();view(0,1);status.textContent=label+' — '+entries.length+'項目の形状変更（最大128）';
}
function demo(){
  if(busy)return;
  const g=new THREE.SphereGeometry(1,48,32),a=g.attributes.position,b=a.clone();
  for(let i=0;i<b.count;i++)b.setY(i,b.getY(i)*1.35);
  g.morphAttributes.position=[b];
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color:0xd6a18c,roughness:.7}));
  m.name='合成形状';m.morphTargetDictionary={縦方向:0};
  install(m,'合成サンプル（球体）');
}
$('demo').onclick=demo;$('clear').onclick=()=>{if(!busy){remove();status.textContent='モデル未選択';}};
$('front').onclick=()=>view(0,1);$('side').onclick=()=>view(1,0);$('reset-view').onclick=()=>view(0,1);
$('reset-morphs').onclick=()=>{for(const e of entries){globalThis.BeautyOptMorphControls.apply(e.n.morphTargetInfluences,e.control,e.initial);e.input.value=String(e.initial);e.out.textContent=e.initial.toFixed(2);}draw();};
file.addEventListener('change',async()=>{const f=file.files?.[0];file.value='';if(!f||busy)return;
  busy=true;file.disabled=true;syncProfile();status.textContent='読み込み中…';let next;
  try{
    if(f.size>40*1024*1024)throw Error('40MB以下にしてください');
    const bytes=await f.arrayBuffer();globalThis.BeautyOptGLB.validate(bytes);
    const manager=new THREE.LoadingManager();manager.setURLModifier(url=>{if(!url.startsWith('blob:')&&!url.startsWith('data:'))throw Error('外部参照を拒否しました');return url;});
    const gltf=await new GLTFLoader(manager).parseAsync(bytes,'');
    next=gltf.scene;install(next,'ローカルGLB');next=null;
  }catch(e){if(next&&next!==model)dispose(next);status.textContent='読み込み失敗: '+String(e.message||e);}
  finally{busy=false;file.disabled=false;syncProfile();}
});
profileSave.onclick=()=>{
  if(!profileAvailable())return;
  const p=globalThis.BeautyOptMorphControls.validateProfile(Object.fromEntries(entries.map(e=>{
    const [neg,pos]=e.control.indices,w=e.n.morphTargetInfluences;
    return [e.control.name,w[pos]-w[neg]];
  })));
  const url=URL.createObjectURL(new Blob([JSON.stringify(p,null,2)+"\n"],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='beautyopt-signed-profile.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),30000);
  profileStatus.textContent='形状プロファイルを保存する操作を開始しました。個人データとして保管してください。';
};
profileFile.addEventListener('change',async()=>{
  const f=profileFile.files?.[0];profileFile.value='';
  if(!f||!profileAvailable())return;
  const current=entries;
  try{
    if(f.size>65536)throw Error('JSONは64KB以下にしてください');
    const profile=globalThis.BeautyOptMorphControls.validateProfile(JSON.parse(await f.text()));
    if(current!==entries||!profileAvailable())throw Error('モデルが変更されました');
    // All keys and values are validated before changing any morph.
    for(const e of current){
      const v=profile[e.control.name];
      globalThis.BeautyOptMorphControls.apply(e.n.morphTargetInfluences,e.control,v);
      e.input.value=String(v);e.out.textContent=v.toFixed(2);
    }
    draw();profileStatus.textContent='形状プロファイルを適用しました。';
  }catch(e){profileStatus.textContent='適用失敗: '+String(e.message||e);}
});
demo();
