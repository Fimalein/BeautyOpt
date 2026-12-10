"use strict";
function buildMeasurements(){
  // These are model-space quantities, not anthropometric measurements.
  const definitions=Object.freeze([
    ["faceAspect","輪郭の縦横比","輪郭の上下距離 / 最大幅（実際のベジェ曲線）","ratio"],
    ["eyeGapRatio","目の間隔比","左右内眼角間の距離 / 左右の眼幅の平均","ratio"],
    ["eyeAperture","目の開き比","眼裂の最大縦幅 / 眼幅（回転前）","ratio"],
    ["eyeTilt","目尻の傾き","左右の目尻の平均上向き角度","deg"],
    ["eyeHeightDiff","左右の目の高さの差","画面右−左の中心Y / 輪郭縦幅","percent"],
    ["browGap","眉と目の距離","眉の基準Yと目中心Yとの差 / 輪郭縦幅","percent"],
    ["noseLength","鼻の相対長さ","鼻のモデル長 / 輪郭縦幅","percent"],
    ["noseWidth","鼻の相対幅","鼻のモデル幅 / 輪郭横幅","percent"],
    ["mouthWidth","口の相対幅","口角間の幅 / 輪郭横幅","percent"],
    ["lipFullness","唇の厚さ比","上下唇の中心での合計厚さ / 口幅","ratio"],
    ["eyeToMouth","目から口まで","平均目中心Yから口中心Y / 輪郭縦幅","percent"],
    ["chinSegment","口から顎まで","口中心Yから顎先Y / 輪郭縦幅","percent"]
  ].map(Object.freeze));
  function compute(g){
    const {cx,cy,w,j,top,bottom,eyes,nose,mouth}=g;
    const height=bottom-top;
    // Face contour has x extrema at the cheek vertices cx±w.
    const width=2*w;
    if(!(height>0&&width>0&&eyes.length===2))throw new RangeError("Degenerate geometry");
    const [left,right]=eyes,avg=(a,b)=>(a+b)/2,rad=a=>a*Math.PI/180;
    const innerL={x:left.x+left.width*Math.cos(rad(left.angle)),y:left.y+left.width*Math.sin(rad(left.angle))};
    const innerR={x:right.x-right.width*Math.cos(rad(right.angle)),y:right.y-right.width*Math.sin(rad(right.angle))};
    const meanEyeWidth=left.width+right.width;
    const meanEyeY=avg(left.y,right.y);
    const values={
      faceAspect:height/width,
      eyeGapRatio:Math.hypot(innerR.x-innerL.x,innerR.y-innerL.y)/meanEyeWidth,
      eyeAperture:avg(left.height*1.45/(2*left.width),right.height*1.45/(2*right.width)),
      eyeTilt:avg(left.angle,-right.angle),
      eyeHeightDiff:(right.y-left.y)/height*100,
      browGap:avg(left.y-left.browY,right.y-right.browY)/height*100,
      noseLength:nose.length/height*100,
      noseWidth:2*nose.width/width*100,
      mouthWidth:2*mouth.width/width*100,
      lipFullness:(1.525*mouth.height-0.5*mouth.corner)/(2*mouth.width),
      eyeToMouth:(mouth.y-meanEyeY)/height*100,
      chinSegment:(bottom-mouth.y)/height*100
    };
    if(Object.values(values).some(v=>!Number.isFinite(v)))throw new RangeError("Nonfinite measurement");
    return values;
  }
  return Object.freeze({definitions,compute});
}
const FaceMeasurements=buildMeasurements();
if(typeof module!=="undefined")module.exports=FaceMeasurements;
