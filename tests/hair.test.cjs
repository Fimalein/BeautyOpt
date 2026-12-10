"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),h=require("../app/hair.js"),m=require("../app/model.js");
const g=m.geometry(m.defaults());
test("hair off and deterministic layers",()=>{const a=h.defaults();a.enabled=false;assert.deepEqual(h.render(g,a),{back:"",front:""});const b=h.defaults();assert.deepEqual(h.render(g,b),h.render(g,h.validate(JSON.parse(JSON.stringify(b)))));});
test("all 9 controls affect output",()=>{for(const [k,l,min,max] of h.specs){const a=h.defaults(),b=h.defaults();a.parameters[k]=min;b.parameters[k]=max;assert.notDeepEqual(h.render(g,a),h.render(g,b),k);}});
test("all 512 boundary combinations finite",()=>{for(let i=0;i<512;i++){const s=h.defaults();h.specs.forEach(([k,l,a,b],j)=>s.parameters[k]=(i>>j)&1?b:a);assert.doesNotMatch(JSON.stringify(h.render(g,s)),/NaN|Infinity/);}});
test("style does not change face geometry or accept invalid colors",()=>{const before=JSON.stringify(g);h.render(g,h.preset("bob"));assert.equal(JSON.stringify(g),before);const s=h.defaults();s.color='red';assert.throws(()=>h.validate(s));s.color="#123456";s.parameters.part=101;assert.throws(()=>h.validate(s));});
