"use strict";
const test=require("node:test"),a=require("node:assert/strict"),p=require("../app/photo-targets.js"),f=require("../app/inverse-fit.js"),m=require("../app/model.js");
const fixture=()=>({schemaVersion:1,source:"mediapipe-eye-proxy-v1",targets:{eyeGapRatio:1,eyeAperture:.3,eyeTilt:5}});
test("valid import supports inverse fitting",()=>{const x=fixture(),t=p.parse(x);a.deepEqual(t,x.targets);const r=f.fit(m.defaults(),t);a.ok(r.residual<r.initialResidual);});
test("invalid and extra fields rejected",()=>{for(const x of [null,{}, {...fixture(),photo:"private"},{...fixture(),targets:{...fixture().targets,eyeTilt:NaN}},{...fixture(),targets:{...fixture().targets,eyeAperture:.01}}])a.throws(()=>p.parse(x));});

const expanded=()=>({schemaVersion:2,source:"mediapipe-frontal-proxy-v2",targets:{...fixture().targets,faceAspect:1.4,noseWidth:15,mouthWidth:29,lipFullness:.23}});
test("v2 targets integrate with solver; v1 remains supported",()=>{const x=expanded(),t=p.parse(x);a.deepEqual(t,x.targets);const r=f.fit(m.defaults(),t);a.ok(r.residual<r.initialResidual);a.deepEqual(p.parse(fixture()),fixture().targets);});
test("v2 rejects missing or out of range features and source mismatch",()=>{const x=expanded();delete x.targets.noseWidth;a.throws(()=>p.parse(x));const y=expanded();y.targets.lipFullness=.9;a.throws(()=>p.parse(y));const z=expanded();z.source="mediapipe-eye-proxy-v1";a.throws(()=>p.parse(z));});
