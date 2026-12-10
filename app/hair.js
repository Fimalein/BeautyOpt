"use strict";
function buildHairStyle(){
  const specs=Object.freeze([
    ["length","髪の長さ",0,100,65],["crown","トップの高さ",0,100,35],
    ["sideVolume","ハチ・サイドの幅",0,100,35],["part","分け目の位置",-100,100,0],
    ["bangDensity","前髪の幅・厚み",0,100,45],["bangLength","前髪の長さ",0,100,50],
    ["faceFrame","顔周りの毛量",0,100,35],["layers","毛先の段差",0,100,35],
    ["wave","ウェーブの強さ",0,100,20]
  ].map(Object.freeze));
  function defaults(){return {schemaVersion:1,enabled:true,color:"#362822",parameters:Object.fromEntries(specs.map(([k,l,a,b,d])=>[k,d]))};}
  function validate(s){
    if(!s||typeof s!=="object"||Array.isArray(s)||Object.keys(s).length!==4||s.schemaVersion!==1||typeof s.enabled!=="boolean"||typeof s.color!=="string"||!/^#[0-9a-f]{6}$/i.test(s.color)||!s.parameters||typeof s.parameters!=="object"||Array.isArray(s.parameters)||Object.keys(s.parameters).length!==specs.length)throw new TypeError("Invalid hair style");
    for(const [k,l,min,max] of specs){const v=s.parameters[k];if(!Object.hasOwn(s.parameters,k)||!Number.isInteger(v)||v<min||v>max)throw new RangeError("Invalid hair parameter: "+k);}
    return {schemaVersion:1,enabled:s.enabled,color:s.color.toLowerCase(),parameters:Object.fromEntries(specs.map(([k])=>[k,s.parameters[k]]))};
  }
  const presetValues=Object.freeze({
    center:[65,35,35,0,0,45,35,25,10],
    sheer:[55,28,30,0,35,55,25,30,15],
    full:[65,35,35,0,90,70,35,20,5],
    side:[70,40,40,65,10,60,45,55,20],
    bob:[25,30,45,0,30,45,55,15,5]
  });
  function preset(name,color=defaults().color){
    if(!Object.hasOwn(presetValues,name))throw new RangeError("Unknown preset");
    return validate({schemaVersion:1,enabled:true,color,parameters:Object.fromEntries(specs.map(([k],i)=>[k,presetValues[name][i]]))});
  }
  function render(g,style,prefix=null){
    if(prefix!==null&&(typeof prefix!=="string"||!/^bo-[a-z0-9-]{1,48}$/.test(prefix)))throw Error("Invalid SVG prefix");
    const s=validate(style);if(!s.enabled)return {back:"",front:""};
    const p=s.parameters,{cx,cy,w,top,bottom}=g;
    const cap=Math.max(4,top-7-p.crown*.19),edge=w+5+p.sideVolume*.27;
    const end=Math.min(318,cy+35+p.length*1.35),ySide=cy-12,partX=cx+p.part*w*.006;
    const wave=p.wave*.15,step=p.layers*.16;
    const fill=prefix?'url(#'+prefix+'-hair-tone)':s.color;
    const path=(d,extra="")=>'<path d="'+d+'" fill="'+fill+'" '+extra+'/>';
    const tone=(factor)=>"#"+[1,3,5].map(i=>Math.min(255,Math.round(parseInt(s.color.slice(i,i+2),16)*factor)).toString(16).padStart(2,"0")).join("");
    const defs=prefix?'<defs><linearGradient id="'+prefix+'-hair-tone" x1="0" x2="1" y1="0.1" y2="0.7"><stop offset="0" stop-color="'+tone(.73)+'"/><stop offset=".27" stop-color="'+tone(1.22)+'"/><stop offset=".52" stop-color="'+s.color+'"/><stop offset=".78" stop-color="'+tone(1.17)+'"/><stop offset="1" stop-color="'+tone(.72)+'"/></linearGradient></defs>':"";
    // Back silhouette goes behind skin and neck; front locks are separate.
    let back=defs+'<g data-hair-layer="back">'+path(`M${cx} ${cap} C${cx-edge*.86} ${cap-2} ${cx-edge} ${cy-67} ${cx-edge} ${ySide} Q${cx-edge-wave} ${(ySide+end)/2} ${cx-edge+step} ${end} Q${cx} ${Math.min(319,end+step*.25)} ${cx+edge-step} ${end} Q${cx+edge+wave} ${(ySide+end)/2} ${cx+edge} ${ySide} C${cx+edge} ${cy-67} ${cx+edge*.86} ${cap-2} ${cx} ${cap}Z`)+'</g>';
    const hairline=top+12,forehead=top+(cy-top)*.40;
    let front='<g data-hair-layer="front">';
    for(const side of [-1,1]){
      const x=cx+side*edge,inner=cx+side*(w-2-p.faceFrame*.15),root=partX+side*2;
      const lockEnd=Math.min(end,cy+20+p.faceFrame*.65);
      front+=path(`M${root} ${cap+4} Q${cx+side*edge*.88} ${cap-2} ${x} ${ySide} Q${x+side*wave} ${(ySide+end)/2} ${x-side*step} ${end} Q${inner+side*8} ${end-step} ${inner} ${lockEnd} Q${inner-side*wave} ${cy-8} ${cx+side*w*.88} ${forehead} Q${root+side*14} ${hairline-10} ${root} ${hairline}Z`);
      front+=`<path d="M${root+side*8} ${cap+8} Q${x-side*13} ${cy-60} ${x-side*11} ${lockEnd}" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width="1.1" stroke-linecap="round"/>`;
    }
    if(p.bangDensity>0){
      const half=w*(.13+p.bangDensity*.0068),tip=Math.min(cy-9,top+22+(cy-top)*p.bangLength*.007);
      const n=5;const left=cx-half,right=cx+half,dx=(right-left)/n;
      for(let i=0;i<n;i++){
        const a=left+i*dx,b=a+dx,mid=(a+b)/2,offset=Math.abs(mid-partX)*.12;
        front+=path(`M${partX} ${cap+5} Q${a-4} ${top+7} ${a} ${tip-offset-7} Q${mid} ${tip-offset+3} ${b} ${tip-offset-3} Q${b+3} ${top+14} ${partX} ${cap+5}Z`,`opacity="${.38+p.bangDensity*.0062}"`);
      }
    }
    return {back,front:front+"</g>"};
  }
  return Object.freeze({specs,defaults,validate,preset,render});
}
const HairStyle=buildHairStyle();
if(typeof module!=="undefined")module.exports=HairStyle;
