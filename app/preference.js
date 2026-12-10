"use strict";
const Preference=(()=>{
  const outcomes=["A","B","tie","skip"];
  function check(values,records){
    if(!Array.isArray(values)||values.length<2||values.length>8||values.some(x=>!Number.isInteger(x))||new Set(values).size!==values.length||!Array.isArray(records)||records.length>1000)throw Error("Invalid experiment");
    for(const r of records)if(!r||!values.includes(r.a)||!values.includes(r.b)||r.a===r.b||!outcomes.includes(r.choice))throw Error("Invalid observation");
  }
  function fit(values,records){
    check(values,records);
    const data=records.filter(r=>r.choice!=="skip"),u=values.map(()=>0),lambda=.5;
    const edges=values.map(()=>new Set());
    for(const r of data){const a=values.indexOf(r.a),b=values.indexOf(r.b);edges[a].add(b);edges[b].add(a);}
    const visited=new Set([0]),queue=[0];while(queue.length)for(const j of edges[queue.shift()])if(!visited.has(j)){visited.add(j);queue.push(j);}
    // Ridge-regularized BT, ties treated as fractional observations, not a tie likelihood.
    for(let iter=0;iter<600;iter++){
      const g=u.map(x=>lambda*x);
      for(const r of data){const a=values.indexOf(r.a),b=values.indexOf(r.b),p=1/(1+Math.exp(u[b]-u[a])),y=r.choice==="A"?1:r.choice==="B"?0:.5;g[a]+=p-y;g[b]-=p-y;}
      if(Math.max(...g.map(Math.abs))<1e-8)break;
      const step=1/(lambda+data.length*.5);
      for(let i=0;i<u.length;i++)u[i]-=step*g[i];
    }
    return {count:data.length,skipped:records.length-data.length,connected:visited.size===values.length,scores:values.map((value,i)=>({value,utility:u[i],comparisons:data.filter(r=>r.a===value||r.b===value).length})).sort((a,b)=>b.utility-a.utility||a.value-b.value)};
  }
  function schedule(values){
    check(values,[]);
    const pairs=[];for(let i=0;i<values.length;i++)for(let j=i+1;j<values.length;j++)pairs.push({a:values[i],b:values[j]});
    return [...pairs,...pairs.map(p=>({a:p.b,b:p.a}))];
  }
  return Object.freeze({fit,schedule});
})();
if(typeof module!=="undefined")module.exports=Preference;
