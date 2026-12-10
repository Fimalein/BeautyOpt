"use strict";
function buildMakeup(){
  const specs=Object.freeze([
    ["lipOpacity","リップの濃さ",0,100,65],["lipGloss","リップのツヤ",0,100,25],["overlip","オーバーリップ",0,100,0],
    ["blushOpacity","チークの濃さ",0,100,30],["blushX","チークの横位置",-100,100,0],["blushY","チークの高さ",-100,100,0],["blushSize","チークの範囲",0,100,40],["blushAngle","チークの角度",-45,45,15],
    ["shadowOpacity","アイシャドウの濃さ",0,100,35],["shadowSize","アイシャドウの範囲",0,100,40],
    ["linerOpacity","アイラインの濃さ",0,100,75],["linerWidth","アイラインの太さ",0,100,25],["linerLength","目尻ラインの長さ",0,100,30],["linerAngle","目尻ラインの角度",-30,45,15],
    ["lashLength","まつ毛の長さ",0,100,30],["lashDensity","まつ毛の密度",0,100,40],["lashCurl","まつ毛のカール",0,100,40],
    ["browOpacity","眉メイクの濃さ",0,100,25],["highlight","ハイライト",0,100,20],["contour","シェーディング",0,100,20]
  ].map(Object.freeze));
  const colors=Object.freeze({lip:"#b45c70",blush:"#c77b86",shadow:"#94766e",liner:"#41332f",brow:"#5e473f"});
  function defaults(){return {schemaVersion:1,enabled:false,colors:{...colors},parameters:Object.fromEntries(specs.map(([k,l,a,b,d])=>[k,d]))};}
  function validate(s){
    if(!s||typeof s!=="object"||Array.isArray(s)||Object.keys(s).length!==4||s.schemaVersion!==1||typeof s.enabled!=="boolean"||!s.colors||typeof s.colors!=="object"||Array.isArray(s.colors)||Object.keys(s.colors).length!==5||!s.parameters||typeof s.parameters!=="object"||Array.isArray(s.parameters)||Object.keys(s.parameters).length!==specs.length)throw new TypeError("Invalid makeup");
    for(const k of Object.keys(colors))if(!Object.hasOwn(s.colors,k)||typeof s.colors[k]!=="string"||!/^#[0-9a-f]{6}$/i.test(s.colors[k]))throw new TypeError("Invalid color: "+k);
    for(const [k,l,min,max] of specs){const v=s.parameters[k];if(!Object.hasOwn(s.parameters,k)||!Number.isInteger(v)||v<min||v>max)throw new RangeError("Invalid makeup parameter: "+k);}
    return {schemaVersion:1,enabled:s.enabled,colors:Object.fromEntries(Object.keys(colors).map(k=>[k,s.colors[k].toLowerCase()])),parameters:Object.fromEntries(specs.map(([k])=>[k,s.parameters[k]]))};
  }
  function render(g,style,prefix=null){
    if(prefix!==null&&(typeof prefix!=="string"||!/^bo-[a-z0-9-]{1,48}$/.test(prefix)))throw Error("Invalid SVG prefix");
    const s=validate(style);if(!s.enabled)return "";
    const p=s.parameters,c=s.colors,{cx,cy,w,j,top,bottom,nose:n,mouth:m}=g;
    const path=(d,a)=>'<path d="'+d+'" '+a+'/>';
    const ellipse=(x,y,rx,ry,color,op,angle=0)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="'+color+'" opacity="'+op+'" transform="rotate('+angle+' '+x+' '+y+')"/>';
    let svg='<g data-makeup-layer="true" pointer-events="none">';
    if(prefix){
      const outline=`M${cx} ${top} C${cx-w*.78} ${top-2} ${cx-w} ${cy-55} ${cx-w} ${cy-4} C${cx-w} ${cy+43} ${cx-j} ${bottom-5} ${cx} ${bottom} C${cx+j} ${bottom-5} ${cx+w} ${cy+43} ${cx+w} ${cy-4} C${cx+w} ${cy-55} ${cx+w*.78} ${top-2} ${cx} ${top}Z`;
      svg+='<defs><clipPath id="'+prefix+'-face-clip">'+path(outline,'fill="white"')+'</clipPath><radialGradient id="'+prefix+'-blush"><stop offset="0" stop-color="'+c.blush+'" stop-opacity=".88"/><stop offset=".55" stop-color="'+c.blush+'" stop-opacity=".42"/><stop offset="1" stop-color="'+c.blush+'" stop-opacity="0"/></radialGradient><linearGradient id="'+prefix+'-lip" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="'+c.lip+'"/><stop offset=".55" stop-color="'+c.lip+'"/><stop offset="1" stop-color="'+c.lip+'" stop-opacity=".75"/></linearGradient></defs><g data-skin-makeup="true" clip-path="url(#'+prefix+'-face-clip)">';
    }
    for(const side of [-1,1]){
      const bx=cx+side*w*(.46+p.blushX*.0015),by=cy+23-p.blushY*.11;
      if(prefix)svg+=ellipse(bx,by,8+p.blushSize*.13,4+p.blushSize*.065,'url(#'+prefix+'-blush)',p.blushOpacity*.008,-side*p.blushAngle);
      else for(const factor of [1,.76,.48])svg+=ellipse(bx,by,(8+p.blushSize*.13)*factor,(4+p.blushSize*.065)*factor,c.blush,p.blushOpacity*.0024,-side*p.blushAngle);
      svg+=path(`M${cx+side*w*.82} ${cy+22} Q${cx+side*w*.68} ${cy+48} ${cx+side*w*.39} ${bottom-13}`,`fill="none" stroke="#78574d" stroke-width="7" opacity="${p.contour*.0022}" stroke-linecap="round"`);
      svg+=ellipse(cx+side*w*.48,cy+8,12,3,"#fff7e8",p.highlight*.003,-side*12);
    }
    svg+=ellipse(n.x,n.y-n.length*.4,2.1,n.length*.22,"#fff7e8",p.highlight*.0035);
    if(prefix)svg+="</g>";
    for(const e of g.eyes){
      const a=e.width,b=e.height,outer=e.side,tail=p.linerLength*.13,dy=Math.tan(p.linerAngle*Math.PI/180)*tail;
      svg+=`<g transform="translate(${e.x} ${e.y}) rotate(${e.angle})">`;
      svg+=path(`M${-a} 0 Q0 ${-b*1.7} ${a} 0 Q0 ${-b*1.7-2-p.shadowSize*.18} ${-a} 0Z`,`fill="${c.shadow}" opacity="${p.shadowOpacity*.007}"`);
      if(p.linerWidth>0)svg+=path(`M${-outer*a} 0 Q0 ${-b*1.7} ${outer*a} 0 L${outer*(a+tail)} ${-dy}`,`stroke="${c.liner}" stroke-width="${.25+p.linerWidth*.035}" opacity="${p.linerOpacity/100}" fill="none" stroke-linecap="round"`);
      if(p.lashLength>0&&p.lashDensity>0){
        const count=2+Math.round(p.lashDensity*.12);
        for(let i=0;i<count;i++){
          const t=-.9+1.8*i/(count-1),x=t*a,y=-b*.85*(1-t*t),len=1+p.lashLength*.085;
          // The quadratic eyelid has x linear in t and y=-.85*b*(1-t²); roots remain on its curve.
          svg+=path(`M${x} ${y} Q${x+t*len*.25} ${y-len*.5} ${x+t*len*(.35+p.lashCurl*.008)} ${y-len}`,`stroke="${c.liner}" stroke-width=".85" opacity=".88" fill="none" stroke-linecap="round"`);
        }
      }
      svg+="</g>";
      svg+=path(`M${e.x-e.browWidth} ${e.browY+2} Q${e.x} ${e.browY-e.arch} ${e.x+e.browWidth} ${e.browY+1}`,`stroke="${c.brow}" stroke-width="${e.browThickness+.8}" opacity="${p.browOpacity/100}" fill="none" stroke-linecap="round"`);
    }
    const mw=m.width*(1+p.overlip*.002),lh=m.height*(1+p.overlip*.0025);
    svg+=path(`M${m.x-mw} ${m.y-m.corner} Q${m.x-mw*.38} ${m.y-lh*1.5} ${m.x} ${m.y-lh*.65} Q${m.x+mw*.38} ${m.y-lh*1.5} ${m.x+mw} ${m.y-m.corner} Q${m.x} ${m.y+lh*1.75} ${m.x-mw} ${m.y-m.corner}Z`,`fill="${prefix?'url(#'+prefix+'-lip)':c.lip}" opacity="${p.lipOpacity/100}"`);
    if(prefix&&p.lipOpacity>0)svg+=path(`M${m.x-m.width} ${m.y-m.corner} Q${m.x} ${m.y+1.8} ${m.x+m.width} ${m.y-m.corner}`,`fill="none" stroke="#77534f" stroke-width=".7" opacity="${p.lipOpacity*.006}" stroke-linecap="round"`);
    svg+=path(`M${m.x-mw*.34} ${m.y+lh*.55} Q${m.x} ${m.y+lh*.83} ${m.x+mw*.34} ${m.y+lh*.55}`,`fill="none" stroke="#fff" stroke-width="1.4" opacity="${p.lipGloss*.007}" stroke-linecap="round"`);
    return svg+"</g>";
  }
  return Object.freeze({specs,colors,defaults,validate,render});
}
const MakeupStyle=buildMakeup();
if(typeof module!=="undefined")module.exports=MakeupStyle;
