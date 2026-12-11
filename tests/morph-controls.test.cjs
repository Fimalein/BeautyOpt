const test=require("node:test"),assert=require("node:assert/strict");
const {controls,apply}=require("../app/morph-controls.js");
const names=["noseWidth","noseLength","mouthWidth","chinLength","faceWidth","faceHeight"];
const dict=Object.fromEntries(names.flatMap((n,i)=>[[n+"_negative",2*i],[n+"_positive",2*i+1]]));
test("complete profile exposes six signed controls and switches branches",()=>{
 const weights=Array(12).fill(0),c=controls(dict,weights);
 assert.equal(c.length,6);
 for(let i=0;i<6;i++){apply(weights,c[i],-.7);assert.equal(weights[2*i],.7);assert.equal(weights[2*i+1],0);apply(weights,c[i],.4);assert.equal(weights[2*i],0);assert.equal(weights[2*i+1],.4);apply(weights,c[i],0);}
 assert.deepEqual(weights,Array(12).fill(0));assert.throws(()=>apply(weights,c[0],2));
});
test("preserves nonzero exclusive initial weight on reset",()=>{
 const w=Array(12).fill(0);w[0]=.35;const c=controls(dict,w)[0];assert.equal(c.initial,-.35);apply(w,c,.8);apply(w,c,c.initial);assert.equal(w[0],.35);assert.equal(w[1],0);
});
test("fallback for incomplete, ambiguous or simultaneously active pairs",()=>{
 const w=Array(12).fill(0);w[0]=.4;w[1]=.3;
 assert.equal(controls(dict,w).length,12);
 assert.equal(controls({foo:0,bar:1},w).length,2);
 assert.equal(controls({...dict,noseWidth_positive:0},w).length,11);
 assert.equal(controls({noseWidth_negative:0,noseWidth_positive:1},w).length,2);
});

test("signed profile JSON validates exactly six numeric keys",()=>{
 const {validateProfile,isSignedProfile}=require("../app/morph-controls.js");
 const p=Object.fromEntries(names.map((n,i)=>[n,(i-3)/4]));
 assert.deepEqual(validateProfile(p),p);
 assert.equal(isSignedProfile(controls(dict,Array(12).fill(0))),true);
 assert.equal(isSignedProfile(controls({foo:0},[0])),false);
 for(const bad of [null,[],{...p,extra:1},{...p,noseWidth:"0"},{...p,noseWidth:true},{...p,noseWidth:NaN},{...p,noseWidth:1.1},{}])assert.throws(()=>validateProfile(bad));
});
