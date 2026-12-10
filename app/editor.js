"use strict";
let model=FaceModel.defaults();
const face=document.getElementById("face"), controls=document.getElementById("controls"), status=document.getElementById("status"), guides=document.getElementById("guides");
const widgets=new Map(), paletteWidgets=new Map();
const groups=[["輪郭",0,4],["目",4,9],["眉",9,12],["鼻・口",12,17],["目元の詳細",17,21],["眉・鼻・口の詳細",21,24]];
function draw(){
  face.innerHTML=FaceModel.render(model);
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
