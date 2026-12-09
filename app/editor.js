"use strict";
let model=FaceModel.defaults();
const face=document.getElementById("face"), controls=document.getElementById("controls"), status=document.getElementById("status");
const widgets=new Map();
const groups=[["輪郭",0,4],["目",4,9],["眉",9,12],["鼻・口",12,17]];
function refresh(){
  face.innerHTML=FaceModel.render(model);
  for(const [key,{input,out}] of widgets){input.value=model.identity[key];out.value=String(model.identity[key]);}
}
for(const [title,from,to] of groups){
  const field=document.createElement("fieldset"), legend=document.createElement("legend");legend.textContent=title;field.append(legend);
  for(const [key,name,min,max] of FaceModel.specs.slice(from,to)){
    const row=document.createElement("div");row.className="control";
    const label=document.createElement("label");label.htmlFor=key;label.textContent=name;
    const out=document.createElement("output");out.htmlFor=key;
    const input=document.createElement("input");Object.assign(input,{type:"range",id:key,min,max,step:1});
    input.addEventListener("input",()=>{model.identity[key]=Number(input.value);refresh();});
    row.append(label,out,input);field.append(row);widgets.set(key,{input,out});
  }
  controls.append(field);
}
document.getElementById("reset").addEventListener("click",()=>{model=FaceModel.defaults();refresh();status.textContent="初期値に戻した。";});
document.getElementById("export").addEventListener("click",()=>{
  const blob=new Blob([JSON.stringify(FaceModel.validate(model),null,2)],{type:"application/json"});
  const url=URL.createObjectURL(blob), a=document.createElement("a");a.href=url;a.download="beautyopt-model.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
document.getElementById("import").addEventListener("change",async(event)=>{
  const file=event.target.files[0];if(!file)return;
  try{if(file.size>32768)throw Error("ファイルが大きすぎる");const next=FaceModel.validate(JSON.parse(await file.text()));model=next;refresh();status.textContent="読み込み完了。";}
  catch(e){status.textContent="読み込み失敗：無効なモデル形式。";}finally{event.target.value="";}
});
refresh();
