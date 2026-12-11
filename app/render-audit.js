"use strict";
// All fixtures are generated from public defaults and explicit synthetic parameters.
const RenderAudit=(()=>{
 function fixtures(face,hair,makeup){
  const identity=(patch,palette={})=>{const m=face.defaults();return face.validate({...m,identity:{...m.identity,...patch},palette:{...m.palette,...palette}});};
  const identities=[
   ["neutral",identity({})],
   ["narrow-long",identity({faceWidth:80,faceHeight:115,jawWidth:65,chinLength:120,eyeSpacing:115,eyeHeight:65})],
   ["wide-short",identity({faceWidth:120,faceHeight:85,jawWidth:125,chinLength:80,eyeSpacing:85,eyeHeight:135})],
   ["tilted",identity({eyeTilt:12,eyeAsymmetry:6,browHeight:75,lipHeight:135,mouthCorner:-5})],
   ["deep-palette",identity({}, {skin:"#865a46",iris:"#30251f",brow:"#251d1b",lip:"#88514d"})]
  ];
  const active=patch=>{const m=makeup.defaults();return makeup.validate({...m,enabled:true,parameters:{...m.parameters,...patch}});};
  const styles=[
   ["bare",{...hair.defaults(),enabled:false},makeup.defaults()],
   ...["center","sheer","full","side","bob"].map(name=>[name,hair.preset(name),active({})]),
   ["high-contrast",hair.validate({...hair.defaults(),color:"#d3a66e",parameters:{...hair.defaults().parameters,bangDensity:75,sideVolume:100,wave:100}}),active({blushOpacity:100,blushSize:100,blushX:100,blushY:100,linerWidth:100,linerLength:100,lashLength:100,lipGloss:100,overlip:100})]
  ];
  return identities.flatMap(([name,identity])=>styles.map(([style,hair,makeup])=>({id:name+"-"+style,identity:face.validate(identity),hair:hair,makeup:makeup})));
 }
 function render(row,version,face,hair,makeup,renderer){
  if(version==="v2")return renderer.render(row.identity,row.hair,row.makeup,face,hair,makeup,"bo-audit-"+row.id);
  if(version!=="v1")throw Error("Unknown renderer");
  const base=face.render(row.identity),g=face.geometry(row.identity),layers=hair.render(g,row.hair),i=base.indexOf(">")+1;
  return base.slice(0,i)+layers.back+base.slice(i,-6)+makeup.render(g,row.makeup)+layers.front+"</svg>";
 }
 function inspect(svg){
  const ids=[...svg.matchAll(/\bid="([^"]+)"/g)].map(x=>x[1]);
  const refs=[...svg.matchAll(/url\(#([^)]*)\)/g)].map(x=>x[1]);
  return {finite:!/(NaN|Infinity)/.test(svg),uniqueIds:new Set(ids).size===ids.length,localRefs:refs.every(x=>ids.includes(x)),root:svg.startsWith("<svg ")&&svg.endsWith("</svg>")};
 }
 return Object.freeze({fixtures,render,inspect});
})();
if(typeof module!=="undefined")module.exports=RenderAudit;
