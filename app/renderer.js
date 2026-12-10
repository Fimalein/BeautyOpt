"use strict";
// Versioned composer: existing session files are SVG-v1; use v2 only for new views.
const BeautyRenderer=(()=>{
 function render(identity,hair,makeup,face,hairMod,makeupMod,prefix){
  if(typeof prefix!=="string"||!/^bo-[a-z0-9-]{1,48}$/.test(prefix))throw Error("Invalid SVG prefix");
  const base=face.render(identity),g=face.geometry(identity),layers=hairMod.render(g,hair,prefix),i=base.indexOf(">")+1;
  return base.slice(0,i)+layers.back+base.slice(i,-6)+makeupMod.render(g,makeup,prefix)+layers.front+"</svg>";
 }
 return Object.freeze({render,version:"svg-v2"});
})();
if(typeof module!=="undefined")module.exports=BeautyRenderer;
