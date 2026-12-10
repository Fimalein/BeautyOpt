"use strict";
const test=require("node:test"),a=require("node:assert/strict"),p=require("../app/photo-targets.js"),f=require("../app/inverse-fit.js"),m=require("../app/model.js");
const fixture=()=>({schemaVersion:1,source:"mediapipe-eye-proxy-v1",targets:{eyeGapRatio:1,eyeAperture:.3,eyeTilt:5}});
test("valid import supports inverse fitting",()=>{const x=fixture(),t=p.parse(x);a.deepEqual(t,x.targets);const r=f.fit(m.defaults(),t);a.ok(r.residual<r.initialResidual);});
test("invalid and extra fields rejected",()=>{for(const x of [null,{}, {...fixture(),photo:"private"},{...fixture(),targets:{...fixture().targets,eyeTilt:NaN}},{...fixture(),targets:{...fixture().targets,eyeAperture:.01}}])a.throws(()=>p.parse(x));});
