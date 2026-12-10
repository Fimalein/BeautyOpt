"use strict";
// Exact enumeration of binary response histories under an assumed BT oracle.
// No user data, ties, skips, order bias or distribution shift.
const P=require("../app/preference.js");
const values=[15,35,60],sigmoid=x=>1/(1+Math.exp(-x));
function evaluate(truth,mode,budget){
  let accuracy=0,regret=0,logLoss=0,mass=0,leaves=0;
  function walk(records,prob){
    const pair=P.next(values,records,mode,budget);
    if(pair){
      const p=sigmoid(truth[values.indexOf(pair.a)]-truth[values.indexOf(pair.b)]);
      walk([...records,{...pair,choice:"A"}],prob*p);
      walk([...records,{...pair,choice:"B"}],prob*(1-p));return;
    }
    const fit=P.fit(values,records),u=values.map(v=>fit.scores.find(s=>s.value===v).utility),chosen=values.indexOf(fit.scores[0].value),best=Math.max(...truth);
    let loss=0,count=0;
    for(let i=0;i<values.length;i++)for(let j=i+1;j<values.length;j++){
      const p=sigmoid(truth[i]-truth[j]),q=sigmoid(u[i]-u[j]);loss-=p*Math.log(q)+(1-p)*Math.log(1-q);count++;
    }
    accuracy+=prob*Number(truth[chosen]===best);regret+=prob*(best-truth[chosen]);logLoss+=prob*loss/count;mass+=prob;leaves++;
  }
  walk([],1);
  return {mode,budget,accuracy,regret,logLoss,mass,leaves};
}
const cases={monotone:[-1,0,1],peak:[0,1.5,-.5],nearTie:[0,.1,-.1],strong:[-2,0,2]};
function run(){return Object.entries(cases).flatMap(([name,truth])=>["fixed","adaptive"].map(mode=>({name,...evaluate(truth,mode,6)})));}
if(require.main===module)console.log(JSON.stringify(run(),null,2));
module.exports={evaluate,run};
