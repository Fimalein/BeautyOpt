"use strict";
const f=require("../app/fashion-diffusion.js");
const cases=[
 ["bass",{model:"bass",p:.02,q:.4}],
 ["rise_fall",{model:"reversible",p:.02,q:.5,abandon:.12,noveltyDecay:.05}],
 ["short_fad",{model:"reversible",p:.02,q:.5,abandon:.12,noveltyDecay:.12}],
 ["persistent",{model:"reversible",p:.02,q:.5,abandon:.02,noveltyDecay:.01}]
];
for(const [name,params] of cases){const r=f.simulate(params);console.log(JSON.stringify({name,params,peakMonth:r.peakMonth,peakShare:r.peakShare,finalShare:r.finalShare,at12:r.rows[12].share,at24:r.rows[24].share}));}
console.log(JSON.stringify({observationalEquivalence:f.flowBounds(.3,.4)}));
