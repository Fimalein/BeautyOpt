"use strict";
// Small finite-candidate GP preference prototype: logistic likelihood, Laplace approximation.
const KernelPreference=(()=>{
 const sigmoid=x=>x>=0?1/(1+Math.exp(-x)):Math.exp(x)/(1+Math.exp(x));
 const softplus=x=>Math.max(x,0)+Math.log1p(Math.exp(-Math.abs(x)));
 const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
 function chol(a){
   const n=a.length,l=Array.from({length:n},()=>Array(n).fill(0));
   for(let i=0;i<n;i++)for(let j=0;j<=i;j++){let s=a[i][j];for(let k=0;k<j;k++)s-=l[i][k]*l[j][k];if(i===j){if(!(s>1e-12))throw Error("Non-SPD");l[i][j]=Math.sqrt(s);}else l[i][j]=s/l[j][j];}return l;
 }
 function solve(l,b){
   const n=b.length,y=[],x=Array(n).fill(0);
   for(let i=0;i<n;i++){let s=b[i];for(let j=0;j<i;j++)s-=l[i][j]*y[j];y[i]=s/l[i][i];}
   for(let i=n-1;i>=0;i--){let s=y[i];for(let j=i+1;j<n;j++)s-=l[j][i]*x[j];x[i]=s/l[i][i];}return x;
 }
 function inverse(l){return l.map((_,i)=>solve(l,l.map((_,j)=>i===j?1:0)));}
 function fit(candidates,records,opts={}){
   const n=candidates?.length,d=candidates?.[0]?.length,ell=opts.lengthScale??.5,amp=opts.amplitude??1;
   if(!Array.isArray(candidates)||n<2||n>64||!Number.isInteger(d)||d<1||d>16||!candidates.every(x=>Array.isArray(x)&&x.length===d&&x.every(v=>Number.isFinite(v)&&v>=0&&v<=1))||new Set(candidates.map(x=>JSON.stringify(x))).size!==n||!Number.isFinite(ell)||ell<.05||ell>4||!Number.isFinite(amp)||amp<.1||amp>10||!Array.isArray(records)||records.length>256)throw Error("Invalid candidate set or options");
   for(const r of records)if(!r||!Number.isInteger(r.a)||!Number.isInteger(r.b)||r.a<0||r.b<0||r.a>=n||r.b>=n||r.a===r.b||!["A","B","tie","skip"].includes(r.choice))throw Error("Invalid record");
   const data=records.filter(r=>r.choice!=="skip").map(r=>({...r,y:r.choice==="A"?1:r.choice==="B"?0:.5}));
   const K=candidates.map((x,i)=>candidates.map((y,j)=>amp*Math.exp(-x.reduce((s,v,k)=>s+(v-y[k])**2,0)/(2*ell**2))+(i===j?1e-6:0)));
   const Q=inverse(chol(K));
   function evaluate(u){
     const g=Q.map(row=>dot(row,u)),h=Q.map(row=>row.slice());let loss=.5*dot(u,g);
     for(const {a,b,y} of data){const z=u[a]-u[b],p=sigmoid(z),w=p*(1-p);loss+=softplus(z)-y*z;g[a]+=p-y;g[b]-=p-y;h[a][a]+=w;h[b][b]+=w;h[a][b]-=w;h[b][a]-=w;}
     return {g,h,loss};
   }
   let u=Array(n).fill(0),state=evaluate(u),iterations=0;
   for(;iterations<50;iterations++){
     if(Math.max(...state.g.map(Math.abs))<1e-7)break;
     const step=solve(chol(state.h),state.g);let accepted=false;
     for(let t=1;t>=1/1024;t/=2){const v=u.map((x,i)=>x-t*step[i]),s=evaluate(v);if(s.loss<=state.loss+1e-12){u=v;state=s;accepted=true;break;}}
     if(!accepted)break;
   }
   const covariance=inverse(chol(state.h)),converged=Math.max(...state.g.map(Math.abs))<1e-7;
   return {mean:u,covariance,converged,iterations,observations:data.length,loss:state.loss};
 }
 function recommend(candidates,records,opts={}){
   const f=fit(candidates,records,opts);if(!f.converged)throw Error("MAP did not converge");
   const pairs=[];
   for(let a=0;a<candidates.length;a++)for(let b=a+1;b<candidates.length;b++){
     const attempts=records.filter(r=>(r.a===a&&r.b===b)||(r.a===b&&r.b===a)).length;
     const p=sigmoid(f.mean[a]-f.mean[b]),v=Math.max(0,f.covariance[a][a]+f.covariance[b][b]-2*f.covariance[a][b]);
     pairs.push({a,b,attempts,variance:v,score:.5*Math.log1p(p*(1-p)*v)/(1+attempts)});
   }
   pairs.sort((a,b)=>b.score-a.score||a.a-b.a||a.b-b.b);
   const pair=pairs.find(x=>x.attempts<3);
   return {fit:f,pair:pair??null,best:f.mean.indexOf(Math.max(...f.mean))};
 }
 return Object.freeze({fit,recommend});
})();
if(typeof module!=="undefined")module.exports=KernelPreference;
