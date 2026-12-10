"use strict";
let model=FaceModel.defaults(), hair=HairStyle.defaults(), makeup=MakeupStyle.defaults(), comparison=null;
hair.enabled=false; // Preserve the M1 baseline; opt in to styling.
const face=document.getElementById("face"), controls=document.getElementById("controls"), status=document.getElementById("status"), guides=document.getElementById("guides");
const widgets=new Map(), paletteWidgets=new Map(), hairWidgets=new Map();
const groups=[["輪郭",0,4],["目",4,9],["眉",9,12],["鼻・口",12,17],["目元の詳細",17,21],["眉・鼻・口の詳細",21,24]];
function composite(h,mu){
  const base=FaceModel.render(model), g=FaceModel.geometry(model), layers=HairStyle.render(g,h);
  const start=base.indexOf('>')+1;
  return base.slice(0,start)+layers.back+base.slice(start,-6)+MakeupStyle.render(g,mu)+layers.front+'</svg>';
}
function draw(){
  updateMeasurements();
  face.innerHTML=composite(hair,makeup);
  const compare=document.getElementById("compare-face");
  document.getElementById("comparison").hidden=!comparison;
  compare.innerHTML=comparison?composite(comparison.hair,comparison.makeup):"";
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
  refreshMakeup();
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


const makeupField=document.createElement("fieldset");makeupField.id="makeup-controls";
const makeupLegend=document.createElement("legend");makeupLegend.textContent="メイク（独立レイヤー）";makeupField.append(makeupLegend);
const makeupWidgets=new Map(),makeupColors=new Map();
function makeupRow(name,input){const row=document.createElement("div");row.className="control";const label=document.createElement("label");label.htmlFor=input.id;label.textContent=name;row.append(label,input);makeupField.append(row);}
const makeupEnabled=document.createElement("input");Object.assign(makeupEnabled,{type:"checkbox",id:"makeup-enabled"});makeupRow("メイクを表示",makeupEnabled);
makeupEnabled.addEventListener("change",()=>{makeup=MakeupStyle.validate({...makeup,enabled:makeupEnabled.checked});draw();});
for(const [key,name] of [["lip","リップ"],["blush","チーク"],["shadow","アイシャドウ"],["liner","アイライン・まつ毛"],["brow","眉"]]){
 const input=document.createElement("input");Object.assign(input,{type:"color",id:"makeup-color-"+key});makeupRow(name+"の色",input);makeupColors.set(key,input);
 input.addEventListener("input",()=>{makeup=MakeupStyle.validate({...makeup,colors:{...makeup.colors,[key]:input.value}});draw();});
}
for(const [key,name,min,max] of MakeupStyle.specs){
 const input=document.createElement("input");Object.assign(input,{type:"range",id:"makeup-"+key,min,max,step:1});
 const number=document.createElement("input");Object.assign(number,{type:"number",id:"makeup-"+key+"-number",min,max,step:1});number.setAttribute("aria-label",name+"（数値入力）");
 const row=document.createElement("div");row.className="control";const label=document.createElement("label");label.htmlFor=input.id;label.textContent=name;
 function set(v){makeup=MakeupStyle.validate({...makeup,parameters:{...makeup.parameters,[key]:v}});refreshMakeup();draw();}
 input.addEventListener("input",()=>set(Number(input.value)));number.addEventListener("change",()=>{const v=number.valueAsNumber;if(Number.isInteger(v)&&v>=min&&v<=max)set(v);else{refreshMakeup();status.textContent=name+"：入力範囲外。";}});
 row.append(label,number,input);makeupField.append(row);makeupWidgets.set(key,{input,number});
}
function refreshMakeup(){makeupEnabled.checked=makeup.enabled;for(const [key,input] of makeupColors)input.value=makeup.colors[key];for(const [key,{input,number}] of makeupWidgets){input.value=String(makeup.parameters[key]);number.value=String(makeup.parameters[key]);}}
const makeupSave=document.createElement("button");makeupSave.type="button";makeupSave.id="makeup-save";makeupSave.textContent="メイクJSONを保存";makeupSave.addEventListener("click",()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(MakeupStyle.validate(makeup),null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="beautyopt-makeup.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
const makeupLoad=document.createElement("input");Object.assign(makeupLoad,{type:"file",id:"makeup-import",accept:".json,application/json"});makeupRow("メイクJSONを読み込む",makeupLoad);
makeupLoad.addEventListener("change",async()=>{const file=makeupLoad.files[0];if(!file)return;try{if(file.size>16384)throw Error("size");makeup=MakeupStyle.validate(JSON.parse(await file.text()));refresh();status.textContent="メイクの読み込み完了。";}catch{status.textContent="メイクJSONが無効。";}finally{makeupLoad.value="";}});
const makeupReset=document.createElement("button");makeupReset.type="button";makeupReset.textContent="メイクをリセット";makeupReset.addEventListener("click",()=>{makeup=MakeupStyle.defaults();refresh();});
makeupField.append(makeupSave,makeupReset);controls.append(makeupField);
document.getElementById("compare-pin").addEventListener("click",()=>{comparison={hair:HairStyle.validate(hair),makeup:MakeupStyle.validate(makeup)};draw();});
document.getElementById("compare-clear").addEventListener("click",()=>{comparison=null;draw();});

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
function updateMeasurements(){
  const values=FaceMeasurements.compute(FaceModel.geometry(model));
  for(const [key,label,description,unit] of FaceMeasurements.definitions){
    const out=document.getElementById("measure-"+key);
    if(out)out.textContent=values[key].toFixed(unit==="ratio"?3:1)+(unit==="percent"?"%":unit==="deg"?"°":"");
  }
}
function setupMeasurements(){
  const body=document.getElementById("measurement-values");
  for(const [key,label,description] of FaceMeasurements.definitions){
    const row=document.createElement("tr"), name=document.createElement("th"), cell=document.createElement("td"), out=document.createElement("output");
    name.scope="row";name.textContent=label;name.title=description;out.id="measure-"+key;cell.append(out);row.append(name,cell);body.append(row);
  }
}
setupMeasurements();
function setupInverseFit(){
  const body=document.getElementById("fit-targets"), report=document.getElementById("fit-report"), rows=document.getElementById("fit-residuals"), apply=document.getElementById("fit-apply");
  const fields=new Map();let proposal=null;
  function invalidate(){proposal=null;apply.disabled=true;rows.replaceChildren();report.textContent="";}
  for(const [key,label,description,unit] of FaceMeasurements.definitions){
    const row=document.createElement("tr"),cell=document.createElement("th"), value=document.createElement("td"), name=document.createElement("label"),input=document.createElement("input");
    cell.scope="row";name.textContent=label+(unit==="percent"?" (%)":unit==="deg"?" (°)":"");name.title=description;name.htmlFor="fit-"+key;cell.append(name);
    Object.assign(input,{id:"fit-"+key,type:"number",step:"any",min:-1000,max:1000,placeholder:"未指定"});
    input.addEventListener("input",invalidate);value.append(input);row.append(cell,value);body.append(row);fields.set(key,input);
  }
  const photoInput=document.getElementById("fit-photo-import");
  photoInput.addEventListener("change",async()=>{
    const file=photoInput.files[0];if(!file)return;
    try{
      if(file.size>8192)throw Error("size");
      const targets=PhotoTargets.parse(JSON.parse(await file.text()));
      invalidate();
      for(const [key,input] of fields)input.value=Object.hasOwn(targets,key)?String(targets[key]):"";
      report.textContent="写真由来の暫定特徴量"+Object.keys(targets).length+"項目を入力した。実測との対応は未検証。確認してから逆推定してね。";
    }catch(e){invalidate();report.textContent="写真特徴量JSONの形式が無効。";}
    finally{photoInput.value="";}
  });
  document.getElementById("fit-current").addEventListener("click",()=>{
    invalidate();const values=FaceMeasurements.compute(FaceModel.geometry(model));for(const [key,input] of fields)input.value=String(values[key]);
  });
  document.getElementById("fit-clear").addEventListener("click",()=>{invalidate();for(const input of fields.values())input.value="";});
  document.getElementById("fit-run").addEventListener("click",()=>{
    invalidate();
    try{
      const targets={};for(const [key,input] of fields){if(input.validity.badInput)throw Error("bad input");if(input.value!==""){if(!input.validity.valid)throw Error("invalid");targets[key]=input.valueAsNumber;}}
      const snapshot=JSON.stringify(FaceModel.validate(model)), result=InverseFit.fit(model,targets);
      proposal={snapshot,result};apply.disabled=false;
      report.textContent="正規化残差平方和: "+result.initialResidual.toPrecision(4)+" → "+result.residual.toPrecision(4)+" / 感度のある変数 "+result.active.length+" / 局所ランク "+result.rank+" / 局所零空間次元 "+result.localNullity+" / 固定 "+result.frozen.length+" / 境界到達 "+result.atBounds.length+(result.limited?" / 反復上限到達":"")+"。一意性・大域最適性は保証しない。";
      for(const item of result.residuals){
        const label=FaceMeasurements.definitions.find(d=>d[0]===item.key)[1],row=document.createElement("tr");
        for(const text of [label,item.target.toFixed(3),item.actual.toFixed(3),item.difference.toFixed(3)]){const cell=document.createElement("td");cell.textContent=text;row.append(cell);}rows.append(row);
      }
    }catch(e){invalidate();report.textContent="有効な目標値を1項目以上入力してね。";}
  });
  apply.addEventListener("click",()=>{
    if(!proposal)return;
    if(JSON.stringify(FaceModel.validate(model))!==proposal.snapshot){invalidate();report.textContent="顔モデルが変更されたため、再計算してね。";return;}
    model=FaceModel.validate(proposal.result.model);proposal=null;apply.disabled=true;refresh();report.textContent+=" 適用済み。";
  });
}
setupInverseFit();
refresh();
