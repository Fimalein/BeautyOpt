"use strict";
function buildInverseFit(face,measurements){
  const specs=face.specs, definitions=measurements.definitions;
  const scales=Object.freeze(Object.fromEntries(definitions.map(([k,l,d,u])=>[k,u==="ratio"?.05:u==="deg"?3:2])));
  const features=m=>measurements.compute(face.geometry(m));
  function fit(initial,targets,options={}){
    const start=face.validate(initial);
    if(!targets||typeof targets!=="object"||Array.isArray(targets))throw new TypeError("Invalid targets");
    const keys=Object.keys(targets);
    if(!keys.length||keys.some(k=>!Object.hasOwn(scales,k)||typeof targets[k]!=="number"||!Number.isFinite(targets[k])||Math.abs(targets[k])>1000))throw new RangeError("Invalid feature targets");
    const lambda=options.lambda??.005,maxSweeps=options.maxSweeps??20;
    if(!Number.isFinite(lambda)||lambda<0||lambda>10||!Number.isInteger(maxSweeps)||maxSweeps<1||maxSweeps>100)throw new RangeError("Invalid options");
    const weights=options.weights??{}, locked=options.locked??[];
    if(!weights||typeof weights!=="object"||Array.isArray(weights)||Object.keys(weights).some(k=>!keys.includes(k)||!Number.isFinite(weights[k])||weights[k]<=0||weights[k]>100))throw new RangeError("Invalid weights");
    if(!Array.isArray(locked)||locked.some(k=>!specs.some(s=>s[0]===k)))throw new RangeError("Invalid locked parameters");
    const w=keys.map(k=>weights[k]??1);
    const copy=m=>({...m,identity:{...m.identity},palette:{...m.palette}});
    const at=(m,k,v)=>({...m,identity:{...m.identity,[k]:v}});
    let evaluations=0;
    function score(m){
      evaluations++;
      const v=features(m);
      const residual=keys.reduce((sum,k,i)=>sum+w[i]*((v[k]-targets[k])/scales[k])**2,0);
      const penalty=specs.reduce((sum,[k,l,min,max])=>sum+((m.identity[k]-start.identity[k])/(max-min))**2,0);
      return {loss:residual+lambda*penalty,residual,penalty,v};
    }
    const initialScore=score(start);
    // Determine observed sensitivity using endpoints and midpoint about the input model.
    const active=[], frozen=[];
    for(const s of specs){
      const [k,l,min,max]=s;
      if(locked.includes(k)){frozen.push({key:k,reason:"locked"});continue;}
      const points=[min,Math.round((min+max)/2),max].map(x=>features(at(start,k,x)));
      const sensitive=keys.some(key=>points.some(v=>Math.abs(v[key]-initialScore.v[key])>1e-10));
      if(sensitive)active.push(s);else frozen.push({key:k,reason:"no detected sensitivity at initial model"});
    }
    let current=copy(start), best=initialScore, sweeps=0, limited=false;
    // Deterministic bounded integer coordinate search with coarse-to-fine steps.
    for(const fraction of [.25,.10,.04,0]){
      let converged=false;
      for(let sweep=0;sweep<maxSweeps;sweep++){
        sweeps++;let changed=false;
        for(const [k,l,min,max] of active){
          const v=current.identity[k],step=Math.max(1,Math.round((max-min)*fraction));
          for(const candidate of [...new Set([Math.max(min,v-step),Math.min(max,v+step)])]){
            if(candidate===v)continue;
            const next=at(current,k,candidate),sc=score(next);
            if(sc.loss<best.loss-1e-12){current=next;best=sc;changed=true;}
          }
        }
        if(!changed){converged=true;break;}
      }
      if(!converged)limited=true;
    }
    // Local finite-difference Jacobian, columns scaled by permitted parameter ranges.
    const columns=active.map(([k,l,min,max])=>{
      const v=current.identity[k],a=Math.max(min,v-1),b=Math.min(max,v+1);
      const lo=features(at(current,k,a)),hi=features(at(current,k,b));
      return keys.map((key,i)=>Math.sqrt(w[i])*(hi[key]-lo[key])/(b-a)*(max-min)/scales[key]);
    });
    // Modified Gram-Schmidt with column pivoting; numerical rank is only a local diagnostic.
    const work=columns.map(c=>c.slice()),norm=c=>Math.hypot(...c);
    const tol=Math.max(1e-9,...work.map(norm))*1e-6;
    let rank=0;
    while(work.length){
      let pivot=0;for(let i=1;i<work.length;i++)if(norm(work[i])>norm(work[pivot]))pivot=i;
      const col=work.splice(pivot,1)[0],n=norm(col);if(n<=tol)break;
      const u=col.map(x=>x/n);rank++;
      for(const c of work){const dot=c.reduce((sum,x,i)=>sum+x*u[i],0);for(let i=0;i<c.length;i++)c[i]-=dot*u[i];}
    }
    return {model:face.validate(current),initialLoss:initialScore.loss,loss:best.loss,initialResidual:initialScore.residual,residual:best.residual,
      residuals:keys.map((key,i)=>({key,target:targets[key],actual:best.v[key],difference:best.v[key]-targets[key],scale:scales[key],weight:w[i]})),
      active:active.map(s=>s[0]),frozen,rank,localNullity:active.length-rank,limited,evaluations,sweeps,
      atBounds:active.filter(([k,l,a,b])=>current.identity[k]===a||current.identity[k]===b).map(s=>s[0])};
  }
  return Object.freeze({scales,fit});
}
const InverseFit=typeof module!=="undefined"&&module.exports?buildInverseFit(require("./model.js"),require("./measurements.js")):buildInverseFit(FaceModel,FaceMeasurements);
if(typeof module!=="undefined")module.exports=InverseFit;
