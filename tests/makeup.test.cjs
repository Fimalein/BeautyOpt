"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),m=require("../app/model.js"),mu=require("../app/makeup.js");
const g=m.geometry(m.defaults());
function active(){return {...mu.defaults(),enabled:true};}
test("disabled layer is empty; enabled deterministic and round trips",()=>{assert.equal(mu.render(g,mu.defaults()),"");const x=active();assert.equal(mu.render(g,x),mu.render(g,mu.validate(JSON.parse(JSON.stringify(x)))));});
test("each of 20 parameters affects the layer",()=>{for(const [k,l,min,max] of mu.specs){const a=active(),b=active();a.parameters[k]=min;b.parameters[k]=max;assert.notEqual(mu.render(g,a),mu.render(g,b),k);}});
test("colors change overlay and geometry stays unchanged",()=>{const before=JSON.stringify(g);for(const k of Object.keys(mu.colors)){const a=active(),b=active();b.colors[k]="#123456";assert.notEqual(mu.render(g,a),mu.render(g,b));}assert.equal(JSON.stringify(g),before);});
test("reject markup, invalid bounds and unexpected fields",()=>{for(const c of ["red","#123","#abcdef\" onclick=\"x"]){const a=active();a.colors.lip=c;assert.throws(()=>mu.validate(a));}const a=active();a.parameters.linerAngle=99;assert.throws(()=>mu.validate(a));});
test("512 mixed boundary combinations finite",()=>{for(let i=0;i<512;i++){const a=active();mu.specs.forEach(([k,l,min,max],j)=>a.parameters[k]=(i>>(j%9))&1?max:min);assert.doesNotMatch(mu.render(g,a),/NaN|Infinity/);}});
