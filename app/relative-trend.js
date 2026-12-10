"use strict";
const RelativeTrend=(()=>{
 const exact=(x,ks)=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===ks.length&&ks.every(k=>Object.hasOwn(x,k));
 const text=x=>typeof x==="string"&&x.trim().length>0&&x.length<=1000;
 function month(s){if(typeof s!=="string"||!/^\d{4}-(0[1-9]|1[0-2])$/.test(s))throw Error("Invalid month");return +s.slice(0,4)*12+(+s.slice(5))-1;}
 function validate(x){
  if(!exact(x,["schemaVersion","metric","provider","region","query","scope","provenance","observations"])||x.schemaVersion!==1||x.metric!=="relative_index"||!["google_trends","naver_datalab","synthetic"].includes(x.provider))throw Error("Invalid relative-index series");
  for(const k of ["region","query","scope","provenance"])if(!text(x[k]))throw Error("Missing metadata");
  if(!Array.isArray(x.observations)||x.observations.length<6||x.observations.length>240)throw Error("Require 6–240 months");
  let prev=null;
  for(const r of x.observations){
   if(!exact(r,["month","value"])||!(r.value===null||typeof r.value==="number"&&Number.isFinite(r.value)&&r.value>=0&&r.value<=100))throw Error("Invalid index");
   const t=month(r.month);if(prev!==null&&t!==prev+1)throw Error("Explicit missing months required");prev=t;
  }
  return {...x,observations:x.observations.map(r=>({...r}))};
 }
 const median=xs=>{const a=[...xs].sort((a,b)=>a-b),m=Math.floor(a.length/2);return a.length%2?a[m]:(a[m-1]+a[m])/2;};
 const mean=xs=>xs.reduce((a,b)=>a+b,0)/xs.length;
 // Google zero may indicate suppressed/low volume; neither zero nor missing is proof of no interest.
 const usable=v=>v!==null&&v>0;
 function analyze(input){
  const x=validate(input),y=x.observations.map(r=>r.value),d=y.map((v,i)=>i>=12&&usable(v)&&usable(y[i-12])?v-y[i-12]:null);
  const signals=d.map((v,i)=>{
   const base=d.slice(Math.max(0,i-12),i).filter(v=>v!==null);
   if(v===null||base.length<8)return {month:x.observations[i].month,difference:v,center:null,scale:null,score:null,alert:null};
   const center=median(base),scale=Math.max(3,1.4826*median(base.map(z=>Math.abs(z-center)))),score=(v-center)/scale;
   return {month:x.observations[i].month,difference:v,center,scale,score,alert:score>=3?"up":score<=-3?"down":null};
  });
  const recent=d.slice(-3),momentum=recent.every(v=>v!==null)?mean(recent):null;
  const alerts=signals.slice(-3).map(s=>s.alert);
  const status=alerts.length===3&&alerts.every(v=>v==="up")?"persistent_up_candidate":alerts.length===3&&alerts.every(v=>v==="down")?"persistent_down_candidate":signals.at(-1).alert?"latest_anomaly":"no_confirmed_shift";
  return {latest:y.at(-1),momentum,signals,status,usable:y.filter(usable).length,missing:y.filter(v=>v===null).length,zero:y.filter(v=>v===0).length};
 }
 return Object.freeze({validate,analyze});
})();
if(typeof module!=="undefined")module.exports=RelativeTrend;
