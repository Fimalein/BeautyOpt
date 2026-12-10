"use strict";
const s=require("../app/social-fashion.js");
for(const [within,cross] of [[2,2],[2,12],[6,10]])for(const rate of [.25,.1,.025]){
 const r=s.describe(s.simulate({within,cross,rate,steps:Math.round(200/rate)}));
 console.log(JSON.stringify({within,cross,rate,...r,rescaledPeriod:r.meanPeriod===null?null:r.meanPeriod*rate,eigenModulus:Math.hypot(1+rate*(within/4-1),rate*cross/4)}));
}
for(const params of [{anti:false},{cross:0},{a0:.5,b0:.5}])console.log(JSON.stringify({params,...s.describe(s.simulate({...params,steps:800}))}));
