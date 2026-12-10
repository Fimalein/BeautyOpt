"use strict";
(()=>{
 const get=id=>document.getElementById(id),out=get("trend-result"),load=get("trend-import");let generation=0;
 const percent=x=>(100*x).toFixed(1)+"%";
 function show(x){
   const data=TrendEngine.validate(x),r=TrendEngine.analyze(data);
   out.replaceChildren();
   const line=s=>{const p=document.createElement("p");p.textContent=s;out.append(p);};
   line(data.style+" / "+data.region+" / "+data.population+" / "+data.channel);
   line("出典・抽出条件: "+data.provenance);
   line("直近月 "+percent(r.latest)+"（標本数 "+r.latestTotal+"）／直近3か月平均 "+percent(r.recent)+"／前3か月との差 "+(100*r.delta).toFixed(1)+"ポイント");
   line("暫定状態: "+({rising:"増加",falling:"減少",stable_high:"高水準で安定",stable_low:"低水準で安定",stable_middle:"中水準で安定"}[r.phase])+"（閾値は未校正。季節性や一時的な急増を含む）");
   line("翌月予測: "+percent(r.next)+" / "+r.selected+"（検証期間で選択、独立テストなし）");
   for(const m of r.validation)line(m.method+" : MAE "+(m.mae===null?"未評価":(100*m.mae).toFixed(2)+"ポイント")+" / "+m.n+"時点");
 }
 get("trend-demo").addEventListener("click",()=>{generation++;load.value="";show({schemaVersion:1,style:"架空のスタイル（合成データ）",region:"架空地域",population:"架空標本",channel:"content",metric:"sample_share",provenance:"合成データのみ・実際の流行ではない",observations:Array.from({length:36},(_,i)=>({month:String(2023+Math.floor(i/12))+"-"+String(i%12+1).padStart(2,"0"),count:Math.round(250+100*Math.sin(i*Math.PI/6)),total:1000}))});});
 get("trend-clear").addEventListener("click",()=>{generation++;load.value="";out.replaceChildren();});
 load.addEventListener("change",async()=>{const file=load.files[0];if(!file)return;const token=++generation;try{if(file.size>65536)throw Error("size");const x=JSON.parse(await file.text());if(token===generation)show(x);}catch(e){if(token===generation)out.textContent="無効な時系列JSON。連続した月と分母を確認してね。";}finally{if(token===generation)load.value="";}});
})();
