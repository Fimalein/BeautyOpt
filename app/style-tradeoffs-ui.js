"use strict";
(()=>{
 const get=id=>document.getElementById(id),note=get("multi-status"),panel=get("multi-pair"),out=get("multi-results"),load=get("multi-evidence"),eStatus=get("multi-evidence-status");
 const vectors=StyleTradeoffs.grid.map(c=>c.vector);let session=null,obs=null,pair=null,token=0;
 function render(index){
  const c=StyleTradeoffs.grid[index],s=StyleTradeoffs.styles(c.id,session.hair,session.makeup,HairStyle,MakeupStyle),g=FaceModel.geometry(session.identity),base=FaceModel.render(session.identity),layers=HairStyle.render(g,s.hair),i=base.indexOf(">")+1;
  return base.slice(0,i)+layers.back+base.slice(i,-6)+MakeupStyle.render(g,s.makeup)+layers.front+"</svg>";
 }
 function results(){
  out.replaceChildren();if(!session||session.records.length<12)return;
  const f=KernelPreference.fit(vectors,session.records);
  if(!f.converged||f.observations<6){out.textContent="推定に必要な有効回答が不足、または収束しなかった。";return;}
  const r=StyleTradeoffs.evaluate(f,obs);
  const line=(txt)=>{const p=document.createElement("p");p.textContent=txt;out.append(p);};
  line("有効回答 "+f.observations+" / 12。推定値は固定条件内の相対効用（不確実性あり）。");
  line(r.frontier===null?"流行データ未評価。選好の推定のみ。":"選好と標本内出現割合のパレート候補（観測条件・対応関係は利用者の申告、検証済みではない）。");
  if(r.trendScope)line("観測: "+r.trendScope.month+" / "+r.trendScope.scope+" / n="+r.trendScope.total+" / "+r.trendScope.provenance+" / 対応: "+r.trendScope.mappingNote);
  for(const row of r.rows){
   const article=document.createElement("article"),fig=document.createElement("div"),p=document.createElement("p");
   fig.className="multi-thumb";fig.innerHTML=render(StyleTradeoffs.grid.findIndex(c=>c.id===row.id));
   p.textContent=row.id+" 前髪 "+row.bangDensity+" / ライン "+row.linerWidth+" / 相対効用 "+row.preference.toFixed(3)+" / 標本内割合 "+(row.trend===null?"未評価":(row.trend*100).toFixed(1)+"%")+(r.frontier?.includes(row.id)?" / パレート候補":"");
   article.append(fig,p);out.append(article);
  }
 }
 function show(){
  pair=null;panel.hidden=true;out.replaceChildren();
  if(!session){note.textContent="現在の顔とスタイルを固定して9候補を比較する。";return;}
  if(session.records.length>=12){note.textContent="比較終了。";results();return;}
  try{
   const next=KernelPreference.recommend(vectors,session.records).pair;if(!next)throw Error("No pair");
   let {a,b}=next;
   const forward=session.records.filter(x=>x.a===a&&x.b===b).length,reverse=session.records.filter(x=>x.a===b&&x.b===a).length;
   if(forward>reverse||(forward===reverse&&session.records.length%2===1))[a,b]=[b,a];
   pair={a,b};get("multi-a").innerHTML=render(a);get("multi-b").innerHTML=render(b);panel.hidden=false;
   note.textContent="比較 "+(session.records.length+1)+" / 12";
  }catch(e){note.textContent="比較を続けられなかった: "+e.message;}
 }
 get("multi-start").addEventListener("click",()=>{
  if(session?.records.length&&!window.confirm("現在の比較履歴を置き換える？"))return;
  try{
   const next={identity:FaceModel.validate(model),hair:HairStyle.validate(hair),makeup:MakeupStyle.validate(makeup),records:[]};
   StyleTradeoffs.styles(StyleTradeoffs.grid[0].id,next.hair,next.makeup,HairStyle,MakeupStyle);
   session=next;show();
  }catch(e){note.textContent="実験を開始できなかった。アイラインの濃さを0より大きくしてね。";}
 });
 for(const [id,choice] of [["multi-choice-a","A"],["multi-choice-b","B"],["multi-tie","tie"],["multi-skip","skip"]])get(id).addEventListener("click",()=>{if(!pair||!session)return;session.records.push({...pair,choice});show();});
 get("multi-reset").addEventListener("click",()=>{session=null;obs=null;token++;load.value="";eStatus.textContent="流行データ未評価";get("multi-a").replaceChildren();get("multi-b").replaceChildren();show();});
 get("multi-evidence-clear").addEventListener("click",()=>{obs=null;token++;load.value="";eStatus.textContent="流行データ未評価";results();});
 load.addEventListener("change",async()=>{
  const file=load.files[0];if(!file)return;const current=++token;obs=null;eStatus.textContent="読み込み中";results();
  try{if(file.size>65536)throw Error("size");const e=StyleTradeoffs.evidence(JSON.parse(await file.text()));if(current!==token)return;obs=e;eStatus.textContent="利用者提供の集計を読み込んだ。真実性・利用許諾・対応関係は自動検証していない。";results();}
  catch(e){if(current===token){obs=null;eStatus.textContent="集計JSONが無効。9候補の同一標本の出現数が必要。";results();}}
  finally{if(current===token)load.value="";}
 });
 show();
})();
