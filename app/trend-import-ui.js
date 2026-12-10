"use strict";
(()=>{
 const get=id=>document.getElementById(id),form=get("pilot-form"),load=get("pilot-file"),out=get("pilot-result"),save=get("pilot-save");let converted=null,generation=0;
 function clear(){generation++;converted=null;save.disabled=true;out.textContent="";}
 form.addEventListener("input",clear);
 form.addEventListener("submit",async e=>{
  e.preventDefault();clear();const token=generation,file=load.files[0];
  try{
   if(!file||file.size>65536)throw Error("ファイルサイズまたは未選択");
   const meta=Object.fromEntries(["region","query","column","start","end","exported","scope","sourceUrl"].map(k=>[k,get("pilot-"+k).value.trim()]));
   const x=TrendImport.convert(await file.text(),meta,RelativeTrend.validate);
   if(token!==generation)return;
   converted=x.series;save.disabled=false;
   const r=RelativeTrend.analyze(x.series);
   out.textContent="変換成功: "+x.series.observations.length+"か月 / 1未満 "+x.counts.suppressed+" / 欠測 "+x.counts.missing+" / ゼロ "+x.counts.zero+"。前年同月差の3か月平均: "+(r.momentum===null?"未評価":r.momentum.toFixed(1)+"指数ポイント")+"。JSONを保存し、相対指数パネルで詳細を確認できる。";
  }catch(e){if(token===generation)out.textContent="変換できなかった: "+e.message;}
 });
 save.addEventListener("click",()=>{if(!converted)return;const url=URL.createObjectURL(new Blob([JSON.stringify(converted,null,2)],{type:"application/json"})),a=document.createElement("a");a.href=url;a.download="trend-relative-index.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
})();
