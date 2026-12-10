"use strict";
const test=require("node:test"),a=require("node:assert/strict"),p=require("../app/kernel-preference.js");
const x=[[0,0],[.25,0],[.5,.5],[1,1]];
test("prior covariance correlates neighboring candidates",()=>{const r=p.fit(x,[]);a.ok(r.converged);a.deepEqual(r.mean,[0,0,0,0]);a.ok(r.covariance[0][1]>r.covariance[0][3]);});
test("unobserved neighbor receives directional information",()=>{const r=p.fit(x,[{a:0,b:3,choice:"A"}]);a.ok(r.converged);a.ok(r.mean[0]>0&&r.mean[1]>0&&r.mean[3]<0);});
test("orientation invariance and skipped responses",()=>{const r=p.fit(x,[{a:0,b:3,choice:"A"}]),s=p.fit(x,[{a:3,b:0,choice:"B"},{a:0,b:1,choice:"skip"}]);a.ok(r.mean.every((v,i)=>Math.abs(v-s.mean[i])<1e-8));});
test("tie reduces observed contrast variance",()=>{const v=r=>r.covariance[0][0]+r.covariance[3][3]-2*r.covariance[0][3];a.ok(v(p.fit(x,[{a:0,b:3,choice:"tie"}]))<v(p.fit(x,[])));});
test("valid acquisition and rejection",()=>{const r=p.recommend(x,[]);a.ok(r.pair.score>0&&r.pair.a!==r.pair.b);a.throws(()=>p.fit([[0],[0]],[]));a.throws(()=>p.fit(x,[{a:0,b:9,choice:"A"}]));});
