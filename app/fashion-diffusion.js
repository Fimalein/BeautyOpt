"use strict";
// Hypothesis sandbox. No fitting to search indices or personal data.
const FashionDiffusion=(()=>{
 const unit=x=>typeof x==="number"&&Number.isFinite(x)&&x>=0&&x<=1;
 function simulate({model,initial=0,p,q,abandon=0,noveltyDecay=0,months=60}){
  if(!["bass","reversible"].includes(model)||![initial,p,q,abandon,noveltyDecay].every(unit)||p+q>1||!Number.isInteger(months)||months<1||months>240)throw Error("Invalid parameters");
  if(model==="bass"&&(abandon!==0||noveltyDecay!==0))throw Error("Bass has no abandonment or novelty decay");
  let x=initial;const rows=[{month:0,share:x,adopt:null,abandon:null}];
  for(let t=0;t<months;t++){
   const novelty=model==="bass"?1:Math.exp(-noveltyDecay*t);
   const adopted=(1-x)*(p+q*x)*novelty,abandoned=model==="bass"?0:x*abandon;
   x=x+adopted-abandoned;
   rows.push({month:t+1,share:x,adopt:adopted,abandon:abandoned});
  }
  const peak=rows.reduce((a,b)=>b.share>a.share?b:a);
  return {rows,peakMonth:peak.month,peakShare:peak.share,finalShare:x};
 }
 // Given repeated cross-sectional shares, aggregate flows are not identified.
 // a = adoption hazard among nonusers, b = abandonment hazard among users.
 function flowBounds(x,y){
  if(!unit(x)||!unit(y))throw Error("Invalid shares");
  const delta=y-x,lo=Math.max(0,-delta),hi=Math.min(x,1-x-delta);
  const make=b=>({adoptionFlow:delta+b,abandonmentFlow:b,adoptionHazard:x===1?null:(delta+b)/(1-x),abandonmentHazard:x===0?null:b/x});
  return {delta,minTurnover:make(lo),maxTurnover:make(hi)};
 }
 return Object.freeze({simulate,flowBounds});
})();
if(typeof module!=="undefined")module.exports=FashionDiffusion;
