"use strict";
(()=>{
  const get=id=>document.getElementById(id), select=get("pref-trial"), note=get("pref-status"), panel=get("pref-pair"), summary=get("pref-results"), save=get("pref-save");
  const entries=BeautyKnowledge.list("all","hypothesis");let session=null;
  for(const e of entries){const o=document.createElement("option");o.value=e.id;o.textContent=e.claim;select.append(o);}
  function render(id,h,mu){
    const base=FaceModel.render(id),g=FaceModel.geometry(id),layers=HairStyle.render(g,h),start=base.indexOf(">")+1;
    return base.slice(0,start)+layers.back+base.slice(start,-6)+MakeupStyle.render(g,mu)+layers.front+"</svg>";
  }
  function candidate(value){
    const {identity,hair:baseHair,makeup:baseMakeup,trial}=session;
    let h=baseHair,mu=baseMakeup;
    if(trial.domain==="hair")h=HairStyle.validate({...h,enabled:true,parameters:{...h.parameters,[trial.parameter]:value}});
    else mu=MakeupStyle.validate({...mu,enabled:true,parameters:{...mu.parameters,[trial.parameter]:value}});
    return render(identity,h,mu);
  }
  function show(){
    summary.replaceChildren();save.disabled=!session||!session.records.length;
    const pair=session?.pairs[session.records.length];panel.hidden=!pair;
    if(!session){note.textContent="現在の顔・スタイルを固定して実験を開始する。";return;}
    const r=Preference.fit(session.trial.values,session.records);
    note.textContent=pair?"比較 "+(session.records.length+1)+" / "+session.pairs.length+"。設定値は回答後の結果に表示。":"比較終了。今回の固定条件に限った推定。";
    if(pair){get("pref-a").innerHTML=candidate(pair.a);get("pref-b").innerHTML=candidate(pair.b);}
    if(r.count){
      const p=document.createElement("p");p.textContent="有効回答 "+r.count+" / スキップ "+r.skipped+(r.connected?"。比較グラフは連結。":"。未比較の候補があり順位は未確定。");summary.append(p);
      if(!pair){for(const s of r.scores){const line=document.createElement("p");line.textContent="設定値 "+s.value+" / 相対効用 "+s.utility.toFixed(3)+" / 比較 "+s.comparisons+"回";summary.append(line);}}
    }
  }
  get("pref-start").addEventListener("click",()=>{
    if(session?.records.length&&!window.confirm("現在の未保存の比較履歴を置き換える？"))return;
    const e=entries.find(e=>e.id===select.value);if(!e)return;
    session={schemaVersion:1,renderer:"svg-v1",identity:FaceModel.validate(model),hair:HairStyle.validate(hair),makeup:MakeupStyle.validate(makeup),trial:{id:e.id,domain:e.domain,parameter:e.trial.parameter,values:[...e.trial.values]},pairs:Preference.schedule(e.trial.values),records:[]};show();
  });
  for(const [id,choice] of [["pref-choice-a","A"],["pref-choice-b","B"],["pref-tie","tie"],["pref-skip","skip"]])get(id).addEventListener("click",()=>{const pair=session?.pairs[session.records.length];if(!pair)return;session.records.push({...pair,choice});show();});
  get("pref-delete").addEventListener("click",()=>{session=null;get("pref-a").replaceChildren();get("pref-b").replaceChildren();show();});
  save.addEventListener("click",()=>{if(!session?.records.length)return;const url=URL.createObjectURL(new Blob([JSON.stringify(session,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="beautyopt-preference-private.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  show();
})();
