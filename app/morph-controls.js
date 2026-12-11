/* Explicit technical naming convention for the MPFB diagnostic export.
   Names alone are not anatomical validation. No inference for arbitrary models. */
(function(root){
"use strict";
const labels=Object.freeze({noseWidth:"鼻の幅",noseLength:"鼻の長さ",mouthWidth:"口の幅",chinLength:"顎の長さ",faceWidth:"頭部の幅",faceHeight:"頭部の高さ"});
function controls(dictionary,weights){
 const dict=dictionary||{}, valid=i=>Number.isInteger(i)&&i>=0&&i<weights.length&&Number.isFinite(weights[i])&&weights[i]>=0&&weights[i]<=1;
 const entries=Object.entries(dict), names=Object.keys(labels), used=new Set();
 // Require the entire exact profile; never infer partial name pairs or collapse imported nonexclusive state.
 const pairs=names.map(name=>({name,label:labels[name],negative:dict[name+"_negative"],positive:dict[name+"_positive"]}));
 const indices=pairs.flatMap(p=>[p.negative,p.positive]);
 const paired=entries.length===12&&weights.length===12&&new Set(indices).size===12&&
  pairs.every(p=>valid(p.negative)&&valid(p.positive)&&!(weights[p.negative]>0&&weights[p.positive]>0));
 if(paired)return pairs.map(p=>({name:p.name,label:p.label+"（"+p.name+"）",indices:[p.negative,p.positive],min:-1,max:1,initial:weights[p.positive]-weights[p.negative]}));
 const result=[];
 for(const [name,i] of entries){
  if(!valid(i)||used.has(i))continue;
  used.add(i);result.push({name,label:name,indices:[i],min:0,max:1,initial:weights[i]});
 }
 return result;
}
function apply(weights,control,value){
 if(!Number.isFinite(value)||value<control.min||value>control.max)throw Error("Invalid morph value");
 if(control.indices.length===2){const [neg,pos]=control.indices;weights[neg]=Math.max(-value,0);weights[pos]=Math.max(value,0);}
 else weights[control.indices[0]]=value;
}
// Same six-key JSON contract as tools/mpfb_starter.py. No filenames or mesh data.
function validateProfile(profile){
 const names=Object.keys(labels);
 if(!profile||typeof profile!=="object"||Array.isArray(profile)||
    Object.keys(profile).length!==names.length||!names.every(n=>Object.hasOwn(profile,n)&&
      typeof profile[n]==="number"&&Number.isFinite(profile[n])&&profile[n]>=-1&&profile[n]<=1))
   throw Error("6項目の有限な数値（-1〜1）が必要です");
 return Object.fromEntries(names.map(n=>[n,profile[n]]));
}
function isSignedProfile(list){
 const names=Object.keys(labels);
 return list.length===6&&names.every(n=>list.filter(c=>c.name===n&&c.indices.length===2&&c.min===-1&&c.max===1).length===1);
}
const api={controls,apply,validateProfile,isSignedProfile};
if(typeof module==="object"&&module.exports)module.exports=api;else root.BeautyOptMorphControls=api;
})(globalThis);
