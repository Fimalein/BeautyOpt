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
    ["mouthPosition","口の上下位置",-5,5,0]
  ].map(Object.freeze));
  function defaults(){return {schemaVersion:1,identity:Object.fromEntries(specs.map(([k,l,a,b,d])=>[k,d]))};}
  function validate(m){
    if(!m||typeof m!=="object"||Array.isArray(m)||m.schemaVersion!==1||Object.keys(m).length!==2||!m.identity||typeof m.identity!=="object"||Array.isArray(m.identity)) throw new TypeError("Invalid model schema");
    if(Object.keys(m.identity).length!==specs.length)throw new TypeError("Invalid identity keys");
    for(const [k,l,min,max] of specs){
      const v=m.identity[k];
      if(!Object.hasOwn(m.identity,k)||!Number.isInteger(v)||v<min||v>max)throw new RangeError("Invalid parameter: "+k);
    }
    return {schemaVersion:1,identity:Object.fromEntries(specs.map(([k])=>[k,m.identity[k]]))};
  }
  function geometry(model){
    const p=validate(model).identity; const w=.78*p.faceWidth,h=1.02*p.faceHeight,j=.37*p.jawWidth;
    const cx=160,cy=146,top=cy-h,bottom=cy+h+(p.chinLength-100)*.22;
    const e= .32*p.eyeSpacing,ew=.17*p.eyeWidth,eh=.066*p.eyeHeight,ey=cy-13+p.eyePosition;
    const t=p.eyeTilt*Math.PI/180,nh=.39*p.noseLength,nw=.11*p.noseWidth;
    const my=ey+nh+25+p.mouthPosition,mw=.22*p.mouthWidth,lh=.065*p.lipHeight;
    const eyes=[-1,1].map(side=>({side,x:cx+side*e,y:ey,width:ew,height:eh,angle:-side*p.eyeTilt,browY:ey-.23*p.browHeight,browWidth:.19*p.browWidth,arch:p.browArch*.085}));
    return {cx,cy,w,h,j,top,bottom,eyes,nose:{x:cx,y:ey+nh,width:nw,length:nh},mouth:{x:cx,y:my,width:mw,height:lh}};
  }
  function render(model){
    const g=geometry(model),{cx,cy,w,j,top,bottom,nose:n,mouth:m}=g;
    const skin="#e5bfa9",ink="#56423e";
    const path=(d,attrs)=>'<path d="'+d+'" '+attrs+'/>';
    let svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 320" role="img" aria-label="Schematic editable face model">';
    svg+=path(`M138 ${bottom-14} L135 280 Q110 286 83 307 H237 Q210 286 185 280 L182 ${bottom-14}Z`,`fill="${skin}" stroke="#ad8778"`);
    svg+=path(`M160 ${top} C${cx-w*.78} ${top-2} ${cx-w} ${cy-55} ${cx-w} ${cy-4} C${cx-w} ${cy+43} ${cx-j} ${bottom-5} 160 ${bottom} C${cx+j} ${bottom-5} ${cx+w} ${cy+43} ${cx+w} ${cy-4} C${cx+w} ${cy-55} ${cx+w*.78} ${top-2} 160 ${top}Z`,`fill="${skin}" stroke="#ad8778" stroke-width="1.3"`);
    for(const e of g.eyes){
      svg+=`<g transform="translate(${e.x} ${e.y}) rotate(${e.angle})">`;
      svg+=path(`M${-e.width} 0 Q0 ${-e.height*1.7} ${e.width} 0 Q0 ${e.height*1.2} ${-e.width} 0Z`,`fill="#fff8f1" stroke="${ink}" stroke-width="1.3"`);
      svg+=`<circle r="${Math.min(e.height*.72,e.width*.38)}" fill="#624b40"/><circle r="${Math.min(e.height*.35,e.width*.18)}" fill="#252120"/>`;
      svg+="</g>";
      svg+=path(`M${e.x-e.browWidth} ${e.browY+2} Q${e.x} ${e.browY-e.arch} ${e.x+e.browWidth} ${e.browY+1}`,`fill="none" stroke="${ink}" stroke-width="3" stroke-linecap="round"`);
    }
    svg+=path(`M${n.x-2} ${n.y-n.length*.74} Q${n.x-n.width*.35} ${n.y-5} ${n.x-n.width} ${n.y} Q${n.x} ${n.y+5} ${n.x+n.width} ${n.y}`,`fill="none" stroke="#a57d6f" stroke-width="1.5" stroke-linecap="round"`);
    svg+=path(`M${m.x-m.width} ${m.y} Q${m.x-m.width*.38} ${m.y-m.height*1.5} ${m.x} ${m.y-m.height*.65} Q${m.x+m.width*.38} ${m.y-m.height*1.5} ${m.x+m.width} ${m.y} Q${m.x} ${m.y+m.height*1.75} ${m.x-m.width} ${m.y}Z`,`fill="#bd8983" stroke="#93675f" stroke-width=".7"`);
    svg+=path(`M${m.x-m.width} ${m.y} Q${m.x} ${m.y+1.8} ${m.x+m.width} ${m.y}`,`fill="none" stroke="#93675f" stroke-width=".8"`);
    return svg+"</svg>";
  }
  return Object.freeze({specs,defaults,validate,geometry,render});
}
const FaceModel = buildModel();
if(typeof module !== "undefined") module.exports=FaceModel;
