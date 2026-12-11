/* Guided capture protocol; no camera or biometric processing in this module. */
(function(root){
"use strict";
const steps=Object.freeze([
 ["front","正面を向く"],["left20","ゆっくり左を向く（約20°）"],
 ["left35","もう少し左を向く（無理のない範囲）"],["right20","ゆっくり右を向く（約20°）"],
 ["right35","もう少し右を向く（無理のない範囲）"],["up","少し上を向く"],["down","少し下を向く"]
].map(([id,label])=>Object.freeze({id,label})));
function create(){return {index:0,confirmed:[]};}
function advance(state){
 if(state.index>=steps.length)return state;
 return {index:state.index+1,confirmed:[...state.confirmed,steps[state.index].id]};
}
const api={steps,create,advance};
if(typeof module==="object"&&module.exports)module.exports=api;else root.BeautyOptScan=api;
})(globalThis);
