"use strict";
const PhotoTargets=Object.freeze({
  parse(value){
    const v1=["eyeGapRatio","eyeAperture","eyeTilt"];
    const v2=[...v1,"faceAspect","noseWidth","mouthWidth","lipFullness"];
    if(!value||typeof value!=="object"||Array.isArray(value)||Object.keys(value).length!==3||!value.targets||typeof value.targets!=="object"||Array.isArray(value.targets))throw new TypeError("Invalid photo targets");
    const keys=value.schemaVersion===1&&value.source==="mediapipe-eye-proxy-v1"?v1:value.schemaVersion===2&&value.source==="mediapipe-frontal-proxy-v2"?v2:null;
    if(!keys||Object.keys(value.targets).length!==keys.length)throw new TypeError("Invalid photo target version or keys");
    const bounds=[[.25,2.5],[.08,.65],[-30,30],[.7,2.4],[5,40],[10,60],[.03,.65]];
    for(const [i,k] of keys.entries()){const n=value.targets[k];if(!Object.hasOwn(value.targets,k)||typeof n!=="number"||!Number.isFinite(n)||n<bounds[i][0]||n>bounds[i][1])throw new RangeError("Invalid target "+k);}
    return Object.fromEntries(keys.map(k=>[k,value.targets[k]]));
  }
});
if(typeof module!=="undefined")module.exports=PhotoTargets;
