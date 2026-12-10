"use strict";
// Independent deterministic two-group response model; not a q-voter replication.
const SocialFashion=(()=>{
 const finite=(x,min,max)=>typeof x==="number"&&Number.isFinite(x)&&x>=min&&x<=max;
 const sigmoid=x=>1/(1+Math.exp(-x));
 function simulate({a0=.6,b0=.5,within=6,cross=10,rate=.25,weight=.2,steps=400,anti=true}={}){
  if(![a0,b0,rate,weight].every(x=>finite(x,0,1))||![within,cross].every(x=>finite(x,0,30))||!Number.isInteger(steps)||steps<1||steps>10000||typeof anti!=="boolean")throw Error("Invalid parameters");
  let a=a0,b=b0;const rows=[{t:0,a,b,total:weight*a+(1-weight)*b}];
  for(let t=1;t<=steps;t++){
   const targetA=sigmoid(within*(a-.5)+(anti?-1:1)*cross*(b-.5));
   const targetB=sigmoid(within*(b-.5)+cross*(a-.5));
   a+=(targetA-a)*rate;b+=(targetB-b)*rate;
   rows.push({t,a,b,total:weight*a+(1-weight)*b});
  }
  return rows;
 }
 // Descriptive diagnostic only, not proof of limit cycle.
 function describe(rows){
  if(!Array.isArray(rows)||rows.length<40)throw Error("Require at least 40 steps");
  const tail=rows.slice(Math.floor(rows.length/2));
  const range=key=>Math.max(...tail.map(r=>r[key]))-Math.min(...tail.map(r=>r[key]));
  const crossings=[];for(let i=1;i<tail.length;i++)if(tail[i-1].a<.5&&tail[i].a>=.5)crossings.push(tail[i].t);
  const periods=crossings.slice(1).map((v,i)=>v-crossings[i]);
  return {aRange:range("a"),bRange:range("b"),totalRange:range("total"),upcrossings:crossings.length,meanPeriod:periods.length?periods.reduce((s,v)=>s+v,0)/periods.length:null};
 }
 return Object.freeze({simulate,describe});
})();
if(typeof module!=="undefined")module.exports=SocialFashion;
