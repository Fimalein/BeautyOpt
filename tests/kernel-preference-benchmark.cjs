"use strict";
const P=require("../app/kernel-preference.js");
const candidates=[0,.5,1].flatMap(a=>[0,.5,1].map(b=>[a,b]));
const pairs=[[0,4],[4,8],[0,8],[2,6],[4,6],[2,4]];
const sigmoid=x=>1/(1+Math.exp(-x));
const heldout=[];for(let a=0;a<candidates.length;a++)for(let b=a+1;b<candidates.length;b++)if(!pairs.some(([i,j])=>(i===a&&j===b)||(i===b&&j===a)))heldout.push([a,b]);
function evaluate(truth,lengthScale){
 let logLoss=0,regret=0,accuracy=0,mass=0,leaves=0;
 function walk(records,prob){
   if(records.length<pairs.length){const [a,b]=pairs[records.length],p=sigmoid(truth[a]-truth[b]);walk([...records,{a,b,choice:"A"}],prob*p);walk([...records,{a,b,choice:"B"}],prob*(1-p));return;}
   const f=P.fit(candidates,records,{lengthScale});if(!f.converged)throw Error("nonconverged");
   const chosen=f.mean.indexOf(Math.max(...f.mean)),best=Math.max(...truth);
   let loss=0;for(const [a,b] of heldout){const p=sigmoid(truth[a]-truth[b]),q=sigmoid(f.mean[a]-f.mean[b]);loss-=p*Math.log(q)+(1-p)*Math.log(1-q);}
   logLoss+=prob*loss/heldout.length;regret+=prob*(best-truth[chosen]);accuracy+=prob*Number(truth[chosen]===best);mass+=prob;leaves++;
 }
 walk([],1);return {lengthScale,logLoss,regret,accuracy,mass,leaves,heldout:heldout.length};
}
const truths={linear:candidates.map(([a,b])=>2*a+b),peak:candidates.map(([a,b])=>-5*((a-.5)**2+(b-.5)**2)),irregular:[1,-2,.2,-1,1.5,-2,0,2,-.5]};
function run(){return Object.entries(truths).flatMap(([scenario,truth])=>[.05,.5].map(ell=>({scenario,...evaluate(truth,ell)})));}
if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={run};
