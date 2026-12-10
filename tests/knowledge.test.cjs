"use strict";
const test=require("node:test"),a=require("node:assert/strict"),k=require("../app/knowledge.js"),h=require("../app/hair.js"),m=require("../app/makeup.js");
test("knowledge integrity and evidence separation",()=>{a.ok(k.validate());a.equal(k.list("all","empirical").length,4);a.equal(k.list("all","hypothesis").length,4);a.ok(k.list("all","empirical").every(e=>e.sources.length&&!e.trial));});
test("trial controls and bounds match implemented style schemas",()=>{for(const e of k.list("all","hypothesis")){const specs=e.domain==="hair"?h.specs:m.specs;const s=specs.find(x=>x[0]===e.trial.parameter);a.ok(s);a.ok(e.trial.values.every(v=>v>=s[2]&&v<=s[3]));}});
test("goal filter and immutability",()=>{a.ok(k.list("eye_emphasis").every(e=>e.goal==="eye_emphasis"));a.throws(()=>{k.entries[0].claim="changed";});a.throws(()=>{k.entries[0].sources.push("S99");});});
