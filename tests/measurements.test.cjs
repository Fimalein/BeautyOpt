"use strict";
const test=require("node:test"),a=require("node:assert/strict"),m=require("../app/model.js"),q=require("../app/measurements.js");
const get=x=>q.compute(m.geometry(x));
test("12 finite model-space measurements",()=>{const v=get(m.defaults());a.equal(Object.keys(v).length,12);a.ok(Object.values(v).every(Number.isFinite));});
test("baseline formulas",()=>{const x=get(m.defaults());a.ok(Math.abs(x.faceAspect-204/156)<1e-10);a.ok(Math.abs(x.eyeGapRatio-30/34)<1e-10);a.equal(x.eyeTilt,0);a.equal(x.eyeHeightDiff,0);});
test("wider face lowers aspect; greater eye spacing raises gap",()=>{const b=m.defaults(),x=get(b);b.identity.faceWidth=120;a.ok(get(b).faceAspect<x.faceAspect);b.identity.eyeSpacing=115;a.ok(get(b).eyeGapRatio>x.eyeGapRatio);});
test("palette changes do not affect measurements",()=>{const b=m.defaults(),x=get(b);b.palette.skin="#123456";a.deepEqual(get(b),x);});
test("positive eye tilt and vertical asymmetry preserve signs",()=>{const b=m.defaults();b.identity.eyeTilt=12;b.identity.eyeAsymmetry=6;const x=get(b);a.equal(x.eyeTilt,12);a.ok(x.eyeHeightDiff>0);});
test("512 mixed boundary combinations yield finite outputs",()=>{for(let i=0;i<512;i++){const b=m.defaults();m.specs.forEach(([k,l,min,max],j)=>b.identity[k]=(i>>(j%9))&1?max:min);a.ok(Object.values(get(b)).every(Number.isFinite));}});
