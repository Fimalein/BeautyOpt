"use strict";
const test=require("node:test"),a=require("node:assert/strict"),p=require("../app/preference.js");
test("schedule balances both orientations and covers all pairs",()=>{const pairs=p.schedule([15,35,60]);a.equal(pairs.length,6);a.ok(pairs.every(x=>pairs.some(y=>y.a===x.b&&y.b===x.a)));});
test("consistent preference yields ordered finite utilities",()=>{const vals=[15,35,60],rows=p.schedule(vals).map(x=>({...x,choice:x.a>x.b?"A":"B"}));const r=p.fit(vals,rows);a.deepEqual(r.scores.map(x=>x.value),[60,35,15]);a.ok(r.connected);a.ok(r.scores.every(x=>Number.isFinite(x.utility)));});
test("ties, skips and disconnected data",()=>{const vals=[15,35,60],r=p.fit(vals,[{a:15,b:35,choice:"tie"},{a:35,b:60,choice:"skip"}]);a.equal(r.count,1);a.equal(r.skipped,1);a.equal(r.connected,false);a.ok(r.scores.every(x=>x.utility===0));});
test("choice orientation invariant",()=>{const vals=[15,35,60];a.deepEqual(p.fit(vals,[{a:15,b:35,choice:"A"}]),p.fit(vals,[{a:35,b:15,choice:"B"}]));});
test("invalid records rejected",()=>{a.throws(()=>p.fit([15,35,60],[{a:15,b:99,choice:"A"}]));a.throws(()=>p.schedule([15,15]));});
