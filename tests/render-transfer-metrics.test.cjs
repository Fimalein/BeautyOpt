"use strict";
const test=require("node:test");
const {compareRGB}=require("../tools/render-transfer-metrics.cjs");
test("in-mask only",()=>{const a=compareRGB(2,1,new Uint8Array([20,20,20,20,20,20]),new Uint8Array([50,20,20,20,20,20]),new Uint8Array([1,0]));if(a.inside.meanAbsoluteChannelDifference!==10||a.inside.changedFraction!==1||a.outside.changedFraction!==0)throw Error("local change");});
test("threshold is exclusive",()=>{const a=compareRGB(2,1,new Uint8Array(6),new Uint8Array([0,0,0,2,5,9]),new Uint8Array([1,0]),9);if(a.outside.changedPixels!==0||a.outside.maxChannelDifference!==9||a.outside.meanAbsoluteChannelDifference!==16/3)throw Error("threshold");});
test("empty region is unknown",()=>{const a=compareRGB(1,1,new Uint8Array(3),new Uint8Array(3),new Uint8Array([1]));if(a.outside.changedFraction!==null||a.outside.meanAbsoluteChannelDifference!==null||a.outside.maxChannelDifference!==null)throw Error("empty region");});
test("reject malformed mask",()=>{for(const mask of [new Uint8Array([2]),new Uint8Array([])]){let failed=false;try{compareRGB(1,1,new Uint8Array(3),new Uint8Array(3),mask)}catch{failed=true}if(!failed)throw Error("invalid mask accepted");}});
test("unsigned difference and empty target",()=>{const a=compareRGB(1,1,new Uint8Array([255,0,5]),new Uint8Array([0,255,5]),new Uint8Array([0]));if(a.outside.meanAbsoluteChannelDifference!==170||a.outside.maxChannelDifference!==255||a.inside.changedFraction!==null)throw Error("difference");});
