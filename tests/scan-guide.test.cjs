const test=require("node:test"),assert=require("node:assert/strict");
const {steps,create,advance}=require("../app/scan-guide.js");
test("manual confirmation progresses exactly seven stages without mutating prior state",()=>{
 const initial=create();let state=initial;
 for(let i=0;i<steps.length;i++){assert.equal(state.index,i);state=advance(state);}
 assert.equal(state.index,7);assert.deepEqual(state.confirmed,steps.map(s=>s.id));
 assert.deepEqual(initial,{index:0,confirmed:[]});assert.equal(advance(state),state);
});
