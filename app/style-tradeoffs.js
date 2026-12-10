"use strict";
const StyleTradeoffs=(()=>{
 const axes=Object.freeze([Object.freeze([0,35,75]),Object.freeze([15,35,60])]);
 const grid=Object.freeze(axes[0].flatMap(bangDensity=>axes[1].map(linerWidth=>Object.freeze({id:"b"+bangDensity+"-l"+linerWidth,bangDensity,linerWidth,vector:Object.freeze([bangDensity/100,linerWidth/100])}))));
 const exact=(x,keys)=>x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
 function evidence(x){
  const keys=["schemaVersion","metric","month","scope","provenance","mappingNote","total","counts"];
  if(!exact(x,keys)||x.schemaVersion!==1||x.metric!=="sample_share"||typeof x.month!=="string"||!/^\d{4}-(0[1-9]|1[0-2])$/.test(x.month)||!Number.isSafeInteger(x.total)||x.total<1||!["scope","provenance","mappingNote"].every(k=>typeof x[k]==="string"&&x[k].trim()&&x[k].length<=1000)||!Array.isArray(x.counts)||x.counts.length!==grid.length)throw Error("Invalid evidence");
  const counts=new Map();
  for(const row of x.counts){if(!exact(row,["id","count"])||!grid.some(c=>c.id===row.id)||counts.has(row.id)||!Number.isSafeInteger(row.count)||row.count<0||row.count>x.total)throw Error("Invalid candidate count");counts.set(row.id,row.count);}
  return {schemaVersion:1,metric:"sample_share",month:x.month,scope:x.scope,provenance:x.provenance,mappingNote:x.mappingNote,total:x.total,counts:grid.map(c=>({id:c.id,count:counts.get(c.id)}))};
 }
 function evaluate(fit,obs){
  if(!fit||fit.converged!==true||!Number.isInteger(fit.observations)||fit.observations<6||!Array.isArray(fit.mean)||fit.mean.length!==grid.length||!fit.mean.every(Number.isFinite))throw Error("Require at least six valid observations and converged fit");
  const e=obs===null?null:evidence(obs);
  const rows=grid.map((c,i)=>({...c,preference:fit.mean[i],trend:e?e.counts[i].count/e.total:null}));
  // Treat differences at numerical tolerance as equal; no arbitrary weighted score.
  const eps=1e-9;
  const frontier=e?rows.filter(a=>!rows.some(b=>b.id!==a.id&&b.preference>=a.preference-eps&&b.trend>=a.trend-eps&&(b.preference>a.preference+eps||b.trend>a.trend+eps))).map(x=>x.id):null;
  return {rows:rows.sort((a,b)=>b.preference-a.preference||a.id.localeCompare(b.id)),frontier,trendScope:e?{month:e.month,scope:e.scope,provenance:e.provenance,mappingNote:e.mappingNote,total:e.total}:null};
 }
 function styles(candidate,baseHair,baseMakeup,hair,makeup){
  const c=grid.find(x=>x.id===candidate);if(!c)throw Error("Unknown candidate");
  const h=hair.validate(baseHair),m=makeup.validate(baseMakeup);
  if(m.parameters.linerOpacity===0)throw Error("Enable visible eyeliner before comparison");
  return {hair:hair.validate({...h,enabled:true,parameters:{...h.parameters,bangDensity:c.bangDensity}}),makeup:makeup.validate({...m,enabled:true,parameters:{...m.parameters,linerWidth:c.linerWidth}})};
 }
 return Object.freeze({grid,evidence,evaluate,styles});
})();
if(typeof module!=="undefined")module.exports=StyleTradeoffs;
