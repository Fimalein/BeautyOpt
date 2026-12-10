"use strict";
// Separate comparable observations of one style, one population, one sampling channel.
const TrendEngine=(()=>{
 const methods=["last","mean3","linear6","seasonal12"];
 const exact=(x,ks)=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===ks.length&&ks.every(k=>Object.hasOwn(x,k));
 function monthIndex(s){if(typeof s!=="string"||!/^\d{4}-(0[1-9]|1[0-2])$/.test(s))throw Error("Invalid month");return Number(s.slice(0,4))*12+Number(s.slice(5))-1;}
 function validate(x){
   if(!exact(x,["schemaVersion","style","region","population","channel","metric","provenance","observations"])||x.schemaVersion!==1)throw Error("Invalid series");
   for(const k of ["style","region","population","provenance"])if(typeof x[k]!=="string"||!x[k].trim()||x[k].length>500)throw Error("Invalid metadata");
   if(!["adoption","content","search","sales"].includes(x.channel)||x.metric!=="sample_share")throw Error("Unsupported metric");
   if(!Array.isArray(x.observations)||x.observations.length<6||x.observations.length>240)throw Error("Require 6–240 months");
   let prev=null;
   for(const r of x.observations){
     if(!exact(r,["month","count","total"])||!Number.isSafeInteger(r.total)||r.total<1||!Number.isSafeInteger(r.count)||r.count<0||r.count>r.total)throw Error("Invalid observation");
     const t=monthIndex(r.month);if(prev!==null&&t!==prev+1)throw Error("Require contiguous ordered months; missing is not zero");prev=t;
   }
   return {...x,observations:x.observations.map(r=>({...r}))};
 }
 const rate=r=>r.count/r.total,mean=x=>x.reduce((a,b)=>a+b,0)/x.length,clip=x=>Math.min(1,Math.max(0,x));
 function slope(y){const mid=(y.length-1)/2;return y.reduce((s,v,i)=>s+(i-mid)*v,0)/y.reduce((s,v,i)=>s+(i-mid)**2,0);}
 function forecast(y,method,h=1){
   if(!methods.includes(method)||!Number.isInteger(h)||h<1||h>12||y.length<6||y.some(v=>!Number.isFinite(v)||v<0||v>1))throw Error("Invalid forecast input");
   if(method==="last")return y.at(-1);
   if(method==="mean3")return mean(y.slice(-3));
   if(method==="seasonal12")return y.length>=12?y[y.length-12+h-1]:null;
   const a=y.slice(-6);return clip(mean(a)+slope(a)*(2.5+h));
 }
 function analyze(input){
   const x=validate(input),y=x.observations.map(rate),recent=mean(y.slice(-3)),previous=mean(y.slice(-6,-3)),delta=recent-previous;
   // Heuristic thresholds, not calibrated lifecycle inference.
   const phase=delta>=.03?"rising":delta<=-.03?"falling":recent>=.2?"stable_high":recent<=.05?"stable_low":"stable_middle";
   // Same origin and horizon for every eligible method, no access to future values.
   const start=y.length>=18?12:6,eligible=y.length>=18?methods:methods.slice(0,3);
   const validation=eligible.map(method=>{
     const errors=[];for(let t=start;t<y.length;t++)errors.push(Math.abs(forecast(y.slice(0,t),method)-y[t]));
     return {method,mae:errors.length?mean(errors):null,n:errors.length};
   });
   // No method winner without at least six rolling predictions.
   const selected=validation.filter(r=>r.n>=6).sort((a,b)=>a.mae-b.mae||methods.indexOf(a.method)-methods.indexOf(b.method))[0]?.method??"last";
   const r=x.observations.at(-1),p=rate(r),z=1.96,d=1+z*z/r.total,center=(p+z*z/(2*r.total))/d,half=z*Math.sqrt(p*(1-p)/r.total+z*z/(4*r.total*r.total))/d;
   return {recent,previous,delta,phase,latest:p,latestTotal:r.total,latestWilson:[Math.max(0,center-half),Math.min(1,center+half)],validation,selected,next:forecast(y,selected),forecastHorizon:1};
 }
 return Object.freeze({validate,analyze,forecast,methods:Object.freeze(methods)});
})();
if(typeof module!=="undefined")module.exports=TrendEngine;
