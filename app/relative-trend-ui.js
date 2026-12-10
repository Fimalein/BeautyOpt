"use strict";
(()=>{
 const get=id=>document.getElementById(id),out=get("relative-result"),load=get("relative-import");let generation=0;
 const fmt=v=>v===null?"未評価":v.toFixed(1);
 function show(input){
  const x=RelativeTrend.validate(input),r=RelativeTrend.analyze(x);out.replaceChildren();
  const line=s=>{const p=document.createElement("p");p.textContent=s;out.append(p);};
  line(x.provider+" / "+x.region+" / "+x.query);
  line("正規化範囲・抽出条件: "+x.scope);
  line("出典: "+x.provenance);
  line("最新指数 "+fmt(r.latest)+" ／ 前年同月差の直近3か月平均 "+fmt(r.momentum)+" 指数ポイント");
  line("正値 "+r.usable+" ／ ゼロ "+r.zero+" ／ 欠測 "+r.missing);
  const latest=r.signals.at(-1);
  line("暫定判定: "+(latest.score===null?"判定に必要な観測不足":({persistent_up_candidate:"上方変化の継続候補",persistent_down_candidate:"下方変化の継続候補",latest_anomaly:"直近の異常候補",no_confirmed_shift:"閾値を超える直近の変化なし"}[r.status]))+" ／ 異常度 "+fmt(latest.score));
  line("同じ取得範囲内のみ。採用率・検索件数・変化点の確定ではない。");
 }
 get("relative-demo").addEventListener("click",()=>{generation++;load.value="";show({schemaVersion:1,metric:"relative_index",provider:"synthetic",region:"架空地域",query:"架空の美容属性",scope:"合成データ・2023年1月〜2026年12月",provenance:"合成データのみ",observations:Array.from({length:48},(_,i)=>({month:String(2023+Math.floor(i/12))+"-"+String(i%12+1).padStart(2,"0"),value:50+10*Math.sin(i*Math.PI/6)+(i>=45?30:0)}))});});
 get("relative-clear").addEventListener("click",()=>{generation++;load.value="";out.replaceChildren();});
 load.addEventListener("change",async()=>{const file=load.files[0];if(!file)return;const token=++generation;try{if(file.size>65536)throw Error("size");const input=JSON.parse(await file.text());if(token===generation)show(input);}catch(e){if(token===generation)out.textContent="無効な相対指数JSON。取得範囲・月・値を確認してね。";}finally{if(token===generation)load.value="";}});
})();
