"use strict";
let model=FaceModel.defaults(), hair=HairStyle.defaults();
hair.enabled=false; // Preserve the M1 baseline; opt in to styling.
const face=document.getElementById("face"), controls=document.getElementById("controls"), status=document.getElementById("status"), guides=document.getElementById("guides");
const widgets=new Map(), paletteWidgets=new Map(), hairWidgets=new Map();
const groups=[["輪郭",0,4],["目",4,9],["眉",9,12],["鼻・口",12,17],["目元の詳細",17,21],["眉・鼻・口の詳細",21,24]];
function draw(){
  const base=FaceModel.render(model), layers=HairStyle.render(FaceModel.geometry(model),hair);
  const start=base.indexOf('>')+1;
  face.innerHTML=base.slice(0,start)+layers.back+base.slice(start,-6)+layers.front+'</svg>';
  if(!guides.checked)return;
  const g=FaceModel.geometry(model), ns="http://www.w3.org/2000/svg";
  const layer=document.createElementNS(ns,"g");layer.setAttribute("class","guide-layer");layer.setAttribute("aria-hidden","true");
  function add(tag,attrs){const el=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));layer.append(el);}
  add("line",{x1:g.cx,y1:g.top,x2:g.cx,y2:g.bottom});
  for(const y of [...new Set([g.eyes[0].y,g.eyes[1].y,g.nose.y,g.mouth.y])])add("line",{x1:g.cx-g.w,y1:y,x2:g.cx+g.w,y2:y});
  for(const p of [...g.eyes,g.nose,g.mouth,{x:g.cx,y:g.top},{x:g.cx,y:g.bottom}])add("circle",{cx:p.x,cy:p.y,r:2.3});
  face.querySelector("svg").append(layer);
}
function refresh(){
  draw();
  for(const [key,{input,number}] of widgets){input.value=String(model.identity[key]);number.value=String(model.identity[key]);}
  for(const [key,input] of paletteWidgets)input.value=model.palette[key];
  refreshHair();
}
function setParameter(key,value){
  const next={...model,identity:{...model.identity,[key]:value}};
  model=FaceModel.validate(next);
  refresh();
}
for(const [title,from,to] of groups){
  const field=document.createElement("fieldset"), legend=document.createElement("legend");legend.textContent=title;field.append(legend);
  for(const [key,name,min,max] of FaceModel.specs.slice(from,to)){
    const row=document.createElement("div");row.className="control";
    const label=document.createElement("label");label.htmlFor=key;label.textContent=name;label.id=key+"-label";
    const number=document.createElement("input");Object.assign(number,{type:"number",id:key+"-number",min,max,step:1});
    number.setAttribute("aria-label",name+"（数値入力）");
    const input=document.createElement("input");Object.assign(input,{type:"range",id:key,min,max,step:1});
    input.addEventListener("input",()=>{setParameter(key,Number(input.value));status.textContent="";});
    function commit(){
      const v=number.valueAsNumber;
      if(!Number.isInteger(v)||v<min||v>max){number.value=String(model.identity[key]);status.textContent=name+"：整数 "+min+"〜"+max+" を入力してね。";return;}
      setParameter(key,v);status.textContent="";
    }
    number.addEventListener("change",commit);
    number.addEventListener("keydown",event=>{if(event.key==="Enter"){event.preventDefault();number.blur();}else if(event.key==="Escape"){number.value=String(model.identity[key]);number.blur();}});
    row.append(label,number,input);field.append(row);widgets.set(key,{input,number});
  }
  controls.append(field);
}
const paletteField=document.createElement("fieldset"),paletteLegend=document.createElement("legend");paletteLegend.textContent="基本色（メイク前）";paletteField.append(paletteLegend);
for(const [key,name] of [["skin","肌"],["iris","虹彩"],["brow","眉"],["lip","唇"]]){
  const row=document.createElement("div");row.className="palette-row";
  const label=document.createElement("label");label.textContent=name;label.htmlFor="palette-"+key;
  const input=document.createElement("input");Object.assign(input,{type:"color",id:"palette-"+key});
  input.addEventListener("input",()=>{model=FaceModel.validate({...model,palette:{...model.palette,[key]:input.value}});draw();});
  row.append(label,input);paletteField.append(row);paletteWidgets.set(key,input);
}
controls.append(paletteField);

const hairField=document.createElement("fieldset");hairField.id="hair-controls";
const hairLegend=document.createElement("legend");hairLegend.textContent="髪型（独立レイヤー）";hairField.append(hairLegend);
function hairRow(name,input){const row=document.createElement("div");row.className="control";const label=document.createElement("label");label.htmlFor=input.id;label.textContent=name;row.append(label,input);hairField.append(row);}
const enabled=document.createElement("input");Object.assign(enabled,{type:"checkbox",id:"hair-enabled"});hairRow("髪型を表示",enabled);
enabled.addEventListener("change",()=>{hair=HairStyle.validate({...hair,enabled:enabled.checked});draw();});
const hairColor=document.createElement("input");Object.assign(hairColor,{type:"color",id:"hair-color"});hairRow("髪色",hairColor);
hairColor.addEventListener("input",()=>{hair=HairStyle.validate({...hair,color:hairColor.value});draw();});
const presets=document.createElement("select");presets.id="hair-preset";
for(const [value,label] of [["","プリセットを選択"],["center","センター分け"],["sheer","薄め前髪"],["full","厚め前髪"],["side","斜め分け"],["bob","ボブ"]]){const o=document.createElement("option");o.value=value;o.textContent=label;presets.append(o);}
hairRow("初期スタイル",presets);
presets.addEventListener("change",()=>{if(presets.value){hair=HairStyle.preset(presets.value,hair.color);presets.value="";refresh();}});
for(const [key,name,min,max] of HairStyle.specs){
 const input=document.createElement("input");Object.assign(input,{type:"range",id:"hair-"+key,min,max,step:1});
 const number=document.createElement("input");Object.assign(number,{type:"number",id:"hair-"+key+"-number",min,max,step:1});number.setAttribute("aria-label",name+"（数値入力）");
 const row=document.createElement("div");row.className="control";const label=document.createElement("label");label.htmlFor=input.id;label.textContent=name;
 function set(v){hair=HairStyle.validate({...hair,parameters:{...hair.parameters,[key]:v}});refreshHair();draw();}
 input.addEventListener("input",()=>set(Number(input.value)));
 number.addEventListener("change",()=>{const v=number.valueAsNumber;if(Number.isInteger(v)&&v>=min&&v<=max)set(v);else{refreshHair();status.textContent=name+"：入力範囲外。";}});
 row.append(label,number,input);hairField.append(row);hairWidgets.set(key,{input,number});
}
function refreshHair(){enabled.checked=hair.enabled;hairColor.value=hair.color;for(const [key,{input,number}] of hairWidgets){input.value=String(hair.parameters[key]);number.value=String(hair.parameters[key]);}}
const hairSave=document.createElement("button");hairSave.type="button";hairSave.textContent="髪型JSONを保存";
hairSave.addEventListener("click",()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(HairStyle.validate(hair),null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="beautyopt-hair.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
const hairLoad=document.createElement("input");Object.assign(hairLoad,{type:"file",id:"hair-import",accept:".json,application/json"});hairRow("髪型JSONを読み込む",hairLoad);
hairLoad.addEventListener("change",async()=>{const file=hairLoad.files[0];if(!file)return;try{if(file.size>16384)throw Error("size");hair=HairStyle.validate(JSON.parse(await file.text()));refresh();status.textContent="髪型の読み込み完了。";}catch{status.textContent="髪型JSONが無効。";}finally{hairLoad.value="";}});
const hairReset=document.createElement("button");hairReset.type="button";hairReset.textContent="髪型をリセット";hairReset.addEventListener("click",()=>{hair=HairStyle.defaults();hair.enabled=false;refresh();});
hairField.append(hairSave,hairReset);controls.append(hairField);

guides.addEventListener("change",draw);
document.getElementById("reset").addEventListener("click",()=>{model=FaceModel.defaults();refresh();status.textContent="初期値に戻した。";});
document.getElementById("export").addEventListener("click",()=>{
  const blob=new Blob([JSON.stringify(FaceModel.validate(model),null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob), a=document.createElement("a");a.href=url;a.download="beautyopt-model.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
document.getElementById("import").addEventListener("change",async(event)=>{
  const file=event.target.files[0];if(!file)return;
  try{if(file.size>32768)throw Error("ファイルが大きすぎる");const next=FaceModel.importModel(JSON.parse(await file.text()));model=next;refresh();status.textContent="読み込み完了。";}
  catch(e){status.textContent="読み込み失敗：無効なモデル形式。";}finally{event.target.value="";}
});
refresh();
