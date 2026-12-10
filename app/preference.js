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
  function uncertainty(values,records){
    const r=fit(values,records),u=values.map(v=>r.scores.find(s=>s.value===v).utility),n=values.length;
    const h=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>i===j?.5:0));
    for(const x of records)if(x.choice!=="skip"){
      const i=values.indexOf(x.a),j=values.indexOf(x.b),p=1/(1+Math.exp(u[j]-u[i])),q=p*(1-p);
      h[i][i]+=q;h[j][j]+=q;h[i][j]-=q;h[j][i]-=q;
    }
    // SPD regularized Hessian: small dense Gauss-Jordan inverse.
    const aug=h.map((row,i)=>[...row,...Array.from({length:n},(_,j)=>i===j?1:0)]);
    for(let k=0;k<n;k++){
      const d=aug[k][k];if(!(d>1e-12))throw Error("Invalid Hessian");
      for(let j=0;j<2*n;j++)aug[k][j]/=d;
      for(let i=0;i<n;i++)if(i!==k){const c=aug[i][k];for(let j=0;j<2*n;j++)aug[i][j]-=c*aug[k][j];}
    }
    const covariance=aug.map(row=>row.slice(n)),pairs=[];
    for(let i=0;i<n;i++)for(let j=i+1;j<n;j++){
      const variance=Math.max(0,covariance[i][i]+covariance[j][j]-2*covariance[i][j]),p=1/(1+Math.exp(u[j]-u[i]));
      const attempts=records.filter(x=>(x.a===values[i]&&x.b===values[j])||(x.a===values[j]&&x.b===values[i])).length;
      const forward=records.filter(x=>x.a===values[i]&&x.b===values[j]).length;
      const reverse=attempts-forward;
      const pair=forward<=reverse?{a:values[i],b:values[j]}:{a:values[j],b:values[i]};
      pairs.push({...pair,attempts,variance,information:.5*Math.log1p(p*(1-p)*variance)});
    }
    return pairs;
  }
  function next(values,records,mode="fixed",budget=6){
    check(values,records);
    if(!["fixed","adaptive"].includes(mode)||!Number.isInteger(budget)||budget<1||budget>56)throw Error("Invalid schedule");
    if(records.length>=budget)return null;
    if(mode==="fixed")return schedule(values)[records.length]??null;
    const pairs=uncertainty(values,records);
    // First cover each unordered pair once, then maximize approximate information.
    // Avoid repeatedly asking skipped questions with an attempts penalty and cap.
    const candidates=pairs.filter(p=>p.attempts<3);
    const unseen=candidates.filter(p=>p.attempts===0);
    const pool=unseen.length?unseen:candidates;
    pool.sort((a,b)=>b.information/(1+b.attempts)-a.information/(1+a.attempts)||a.a-b.a||a.b-b.b);
    return pool.length?{a:pool[0].a,b:pool[0].b}:null;
  }
  function sessionCodec(face,hair,makeup,knowledge){
    function exact(x,keys){return x&&typeof x==="object"&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));}
    function parse(x){
      const common=["schemaVersion","renderer","identity","hair","makeup","trial","records"];
      const legacy=x?.schemaVersion===1;
      if(!exact(x,legacy?[...common,"pairs"]:[...common,"mode","budget"])||(!legacy&&x.schemaVersion!==2)||x.renderer!=="svg-v1")throw Error("Invalid session version");
      const t=x.trial,e=knowledge.entries.find(e=>e.id===t?.id&&e.kind==="hypothesis");
      if(!e||!exact(t,["id","domain","parameter","values"])||t.domain!==e.domain||t.parameter!==e.trial.parameter||JSON.stringify(t.values)!==JSON.stringify(e.trial.values))throw Error("Unknown or modified trial");
      const mode=legacy?"fixed":x.mode,budget=legacy?schedule(t.values).length:x.budget;
      if(!["fixed","adaptive"].includes(mode)||budget!==6||!Array.isArray(x.records)||x.records.length>budget)throw Error("Invalid session budget");
      if(legacy&&JSON.stringify(x.pairs)!==JSON.stringify(schedule(t.values)))throw Error("Invalid legacy schedule");
      const records=[];
      for(const row of x.records){
        if(!exact(row,["a","b","choice"])||!outcomes.includes(row.choice))throw Error("Invalid record");
        const pair=next(t.values,records,mode,budget);
        if(!pair||pair.a!==row.a||pair.b!==row.b)throw Error("Inconsistent comparison history");
        records.push({a:row.a,b:row.b,choice:row.choice});
      }
      return {schemaVersion:2,renderer:"svg-v1",identity:face.validate(x.identity),hair:hair.validate(x.hair),makeup:makeup.validate(x.makeup),trial:{id:e.id,domain:e.domain,parameter:e.trial.parameter,values:[...e.trial.values]},mode,budget,records};
    }
    return Object.freeze({parse});
  }
  return Object.freeze({fit,schedule,uncertainty,next,sessionCodec});
})();
if(typeof module!=="undefined")module.exports=Preference;
