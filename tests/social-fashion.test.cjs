"use strict";
const test=require("node:test"),a=require("node:assert/strict"),s=require("../app/social-fashion.js");
test("bounded deterministic states",()=>{const r=s.simulate();a.deepEqual(r,s.simulate());a.ok(r.every(x=>[x.a,x.b,x.total].every(v=>v>=0&&v<=1)));});
test("symmetric initial condition remains fixed",()=>{a.ok(s.simulate({a0:.5,b0:.5}).every(x=>x.a===.5&&x.b===.5));});
test("no cross coupling makes A independent of B",()=>{const x=s.simulate({cross:0,b0:.1}),y=s.simulate({cross:0,b0:.9});a.deepEqual(x.map(r=>r.a),y.map(r=>r.a));});
test("anti-conformity can generate repeated oscillations for illustrative parameters",()=>{const x=s.describe(s.simulate({within:6,cross:10,steps:800})),y=s.describe(s.simulate({within:6,cross:10,anti:false,steps:800}));a.ok(x.upcrossings>=3&&x.aRange>.1);a.ok(y.aRange<.001&&y.upcrossings===0);});
test("reject invalid settings",()=>{a.throws(()=>s.simulate({rate:1.1}));a.throws(()=>s.simulate({steps:0}));a.throws(()=>s.describe([]));});
