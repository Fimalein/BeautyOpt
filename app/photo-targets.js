"use strict";
const PhotoTargets=Object.freeze({
  parse(value){
    const keys=["eyeGapRatio","eyeAperture","eyeTilt"];
    if(!value||typeof value!=="object"||Array.isArray(value)||Object.keys(value).length!==3||value.schemaVersion!==1||value.source!=="mediapipe-eye-proxy-v1"||!value.targets||typeof value.targets!=="object"||Array.isArray(value.targets)||Object.keys(value.targets).length!==3)throw new TypeError("Invalid photo targets");
    const bounds=[[.25,2.5],[.08,.65],[-30,30]];
    for(const [i,k] of keys.entries()){const n=value.targets[k];if(!Object.hasOwn(value.targets,k)||typeof n!=="number"||!Number.isFinite(n)||n<bounds[i][0]||n>bounds[i][1])throw new RangeError("Invalid target "+k);}
    return Object.fromEntries(keys.map(k=>[k,value.targets[k]]));
  }
});
if(typeof module!=="undefined")module.exports=PhotoTargets;
