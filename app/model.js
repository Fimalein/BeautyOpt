"use strict";
function buildModel(){
  const specs=Object.freeze([
    ["faceWidth","顔の横幅",80,120,100],["faceHeight","顔の縦幅",85,115,100],
    ["jawWidth","顎の幅",65,125,100],["chinLength","顎の長さ",80,120,100],
    ["eyeSpacing","目の間隔",85,115,100],["eyeWidth","目の横幅",80,115,100],
    ["eyeHeight","目の開き",65,135,100],["eyeTilt","目尻の傾き",-12,12,0],
    ["eyePosition","目の上下位置",-8,8,0],["browHeight","眉と目の距離",75,125,100],
    ["browArch","眉山の高さ",0,100,40],["browWidth","眉の長さ",75,125,100],
    ["noseWidth","鼻幅",70,130,100],["noseLength","鼻の長さ",80,120,100],
    ["mouthWidth","口幅",75,125,100],["lipHeight","唇の厚さ",65,135,100],
    ["mouthPosition","口の上下位置",-5,5,0],
    ["lidCrease","二重ラインの間隔",0,8,3],["lowerLid","涙袋のふくらみ",0,8,2],
    ["irisSize","虹彩の相対サイズ",65,135,100],["eyeAsymmetry","左右の目の高さの差",-6,6,0],
    ["browThickness","眉の太さ",1,6,3],["noseBridge","鼻筋の陰影",0,100,35],
    ["mouthCorner","口角の高さ",-5,5,0]
  ].map(Object.freeze));
  const paletteDefaults=Object.freeze({skin:"#e5bfa9",iris:"#624b40",brow:"#56423e",lip:"#bd8983"});
  function defaults(){return {schemaVersion:3,identity:Object.fromEntries(specs.map(([k,l,a,b,d])=>[k,d])),palette:{...paletteDefaults}};}
  function validate(m){
    if(!m||typeof m!=="object"||Array.isArray(m)||m.schemaVersion!==3||Object.keys(m).length!==3||!m.identity||typeof m.identity!=="object"||Array.isArray(m.identity)) throw new TypeError("Invalid model schema");
    if(Object.keys(m.identity).length!==specs.length)throw new TypeError("Invalid identity keys");
    for(const [k,l,min,max] of specs){
      const v=m.identity[k];
      if(!Object.hasOwn(m.identity,k)||!Number.isInteger(v)||v<min||v>max)throw new RangeError("Invalid parameter: "+k);
    }
    const palette=m.palette;
    if(!palette||typeof palette!=="object"||Array.isArray(palette)||Object.keys(palette).length!==4)throw new TypeError("Invalid palette");
    for(const k of Object.keys(paletteDefaults))if(!Object.hasOwn(palette,k)||typeof palette[k]!=="string"||!/^#[0-9a-f]{6}$/i.test(palette[k]))throw new TypeError("Invalid color: "+k);
    return {schemaVersion:3,identity:Object.fromEntries(specs.map(([k])=>[k,m.identity[k]])),palette:Object.fromEntries(Object.keys(paletteDefaults).map(k=>[k,palette[k].toLowerCase()]))};
  }
  function importModel(m){
    if(m && (m.schemaVersion===1||m.schemaVersion===2)){
      const count=m.schemaVersion===1?17:24;
      if(Object.keys(m).length!==2||!m.identity||typeof m.identity!=="object"||Array.isArray(m.identity)||Object.keys(m.identity).length!==count)throw new TypeError("Invalid legacy schema");
      for(const [k,l,min,max] of specs.slice(0,count)){
        if(!Object.hasOwn(m.identity,k)||!Number.isInteger(m.identity[k])||m.identity[k]<min||m.identity[k]>max)throw new RangeError("Invalid legacy parameter: "+k);
      }
      return validate({schemaVersion:3,identity:{...defaults().identity,...m.identity},palette:{...paletteDefaults}});
    }
    return validate(m);
  }
  function geometry(model){
    const p=validate(model).identity; const w=.78*p.faceWidth,h=1.02*p.faceHeight,j=.37*p.jawWidth;
    const cx=160,cy=146,top=cy-h,bottom=cy+h+(p.chinLength-100)*.22;
    const e= .32*p.eyeSpacing,ew=.17*p.eyeWidth,eh=.066*p.eyeHeight,ey=cy-13+p.eyePosition;
    const nh=.39*p.noseLength,nw=.11*p.noseWidth;
    const my=ey+nh+25+p.mouthPosition,mw=.22*p.mouthWidth,lh=.065*p.lipHeight;
    const eyes=[-1,1].map(side=>({side,x:cx+side*e,y:ey+side*p.eyeAsymmetry/2,width:ew,height:eh,angle:-side*p.eyeTilt,browY:ey+side*p.eyeAsymmetry/2-.23*p.browHeight,browWidth:.19*p.browWidth,arch:p.browArch*.085,crease:p.lidCrease,lowerLid:p.lowerLid,iris:p.irisSize/100,browThickness:p.browThickness}));
    return {cx,cy,w,h,j,top,bottom,eyes,nose:{x:cx,y:ey+nh,width:nw,length:nh,bridge:p.noseBridge/100},mouth:{x:cx,y:my,width:mw,height:lh,corner:p.mouthCorner}};
  }
  function render(model){
    const g=geometry(model),{cx,cy,w,j,top,bottom,nose:n,mouth:m}=g;
    const {skin,iris:irisColor,brow,lip}=validate(model).palette,ink="#56423e";
    const path=(d,attrs)=>'<path d="'+d+'" '+attrs+'/>';
    let svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 320" role="img" aria-label="Schematic editable face model">';
    svg+=path(`M138 ${bottom-14} L135 280 Q110 286 83 307 H237 Q210 286 185 280 L182 ${bottom-14}Z`,`fill="${skin}" stroke="#ad8778"`);
    svg+=path(`M160 ${top} C${cx-w*.78} ${top-2} ${cx-w} ${cy-55} ${cx-w} ${cy-4} C${cx-w} ${cy+43} ${cx-j} ${bottom-5} 160 ${bottom} C${cx+j} ${bottom-5} ${cx+w} ${cy+43} ${cx+w} ${cy-4} C${cx+w} ${cy-55} ${cx+w*.78} ${top-2} 160 ${top}Z`,`fill="${skin}" stroke="#ad8778" stroke-width="1.3"`);
    // Subtle cheek and jaw shading; schematic lighting, not inferred depth.
    for(const side of [-1,1]){
      svg+=path(`M${cx+side*w*.84} ${cy+12} Q${cx+side*w*.75} ${cy+40} ${cx+side*j*.82} ${bottom-12} Q${cx+side*w*.48} ${cy+40} ${cx+side*w*.84} ${cy+12}Z`,'fill="#966c61" opacity=".10"');
    }
    for(const e of g.eyes){
      svg+=`<g transform="translate(${e.x} ${e.y}) rotate(${e.angle})">`;
      svg+=path(`M${-e.width} 0 Q0 ${-e.height*1.7} ${e.width} 0 Q0 ${e.height*1.2} ${-e.width} 0Z`,`fill="#fff8f1" stroke="${ink}" stroke-width="1.3"`);
      const iris=Math.min(e.height*.52,e.width*.34)*(0.6+0.4*e.iris);
      // The iris must remain within the schematic aperture even at the largest setting.
      const r=Math.min(iris,e.height*.56);
      svg+=`<circle r="${r}" fill="${irisColor}"/><circle r="${r*.48}" fill="#252120"/><circle cx="${-r*.28}" cy="${-r*.30}" r="${r*.17}" fill="#fff" opacity=".85"/>`;
      if(e.crease>0)svg+=path(`M${-e.width*.82} ${-e.height*.38-e.crease*.45} Q0 ${-e.height*1.7-e.crease*1.5} ${e.width*.82} ${-e.height*.38-e.crease*.45}`,'fill="none" stroke="#977067" stroke-width=".85" opacity=".70" stroke-linecap="round"');
      if(e.lowerLid>0)svg+=path(`M${-e.width*.72} ${e.height*.4} Q0 ${e.height*1.2+e.lowerLid} ${e.width*.72} ${e.height*.4}`,'fill="none" stroke="#ad8275" stroke-width=".8" opacity=".45" stroke-linecap="round"');
      svg+="</g>";
      svg+=path(`M${e.x-e.browWidth} ${e.browY+2} Q${e.x} ${e.browY-e.arch} ${e.x+e.browWidth} ${e.browY+1}`,`fill="none" stroke="${brow}" stroke-width="${e.browThickness}" stroke-linecap="round"`);
    }
    for(const side of [-1,1]){
      svg+=path(`M${n.x+side*3} ${n.y-n.length*.86} Q${n.x+side*n.width*.35} ${n.y-n.length*.35} ${n.x+side*n.width*.77} ${n.y-3}`,`fill="none" stroke="#98766b" stroke-width="2.2" opacity="${n.bridge*.45}" stroke-linecap="round"`);
      svg+=path(`M${n.x+side*n.width*.95} ${n.y-1} Q${n.x+side*n.width*.9} ${n.y-4} ${n.x+side*n.width*.42} ${n.y+1}`,'fill="none" stroke="#a57d6f" stroke-width="1.3" stroke-linecap="round"');
    }
    svg+=path(`M${n.x-n.width*.42} ${n.y+1} Q${n.x} ${n.y+5} ${n.x+n.width*.42} ${n.y+1}`,'fill="none" stroke="#a57d6f" stroke-width="1.2"');
    svg+=path(`M${m.x-m.width} ${m.y-m.corner} Q${m.x-m.width*.38} ${m.y-m.height*1.5} ${m.x} ${m.y-m.height*.65} Q${m.x+m.width*.38} ${m.y-m.height*1.5} ${m.x+m.width} ${m.y-m.corner} Q${m.x} ${m.y+m.height*1.75} ${m.x-m.width} ${m.y-m.corner}Z`,`fill="${lip}" stroke="#93675f" stroke-width=".7"`);
    svg+=path(`M${m.x-m.width} ${m.y-m.corner} Q${m.x} ${m.y+1.8} ${m.x+m.width} ${m.y-m.corner}`,`fill="none" stroke="#93675f" stroke-width=".8"`);
    return svg+"</svg>";
  }
  return Object.freeze({specs,paletteDefaults,defaults,validate,importModel,geometry,render});
}
const FaceModel = buildModel();
if(typeof module !== "undefined") module.exports=FaceModel;
