"use strict";
// Diagnostic only: aligned, opaque, same-resolution RGB8; no identity or perceptual score.
function compareRGB(width,height,before,after,mask,threshold=0){
  if(!Number.isInteger(width)||!Number.isInteger(height)||width<1||height<1||width*height>4096*4096||!Number.isInteger(threshold)||threshold<0||threshold>255)throw new RangeError("Invalid dimensions or threshold");
  const n=width*height;
  if(!(before instanceof Uint8Array)||!(after instanceof Uint8Array)||!(mask instanceof Uint8Array)||before.length!==3*n||after.length!==3*n||mask.length!==n)throw new TypeError("Expected packed RGB8 images and binary mask");
  const accum=()=>({pixels:0,changed:0,absoluteSum:0,maxChannelDifference:0});
  const inside=accum(),outside=accum();
  for(let i=0;i<n;i++){
    if(mask[i]!==0&&mask[i]!==1)throw new RangeError("Mask must be binary");
    const a=mask[i]===1?inside:outside;
    let max=0;
    for(let c=0;c<3;c++){const diff=Math.abs(before[3*i+c]-after[3*i+c]);a.absoluteSum+=diff;max=Math.max(max,diff);}
    a.pixels++;if(max>threshold)a.changed++;
    a.maxChannelDifference=Math.max(a.maxChannelDifference,max);
  }
  const summarize=a=>({pixels:a.pixels,changedPixels:a.changed,changedFraction:a.pixels?a.changed/a.pixels:null,meanAbsoluteChannelDifference:a.pixels?a.absoluteSum/(3*a.pixels):null,maxChannelDifference:a.pixels?a.maxChannelDifference:null});
  return {threshold,inside:summarize(inside),outside:summarize(outside)};
}
module.exports={compareRGB};
