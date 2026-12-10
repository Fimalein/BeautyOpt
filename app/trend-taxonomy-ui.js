"use strict";
(()=>{
 const get=id=>document.getElementById(id),axes=get("taxonomy-axes"),sources=get("taxonomy-sources"),region=get("taxonomy-region");
 for(const a of TrendTaxonomy.axes){const p=document.createElement("p");p.textContent=a.ja+" / "+a.ko+" — "+a.values.join(" / ")+" ／ "+({proxy:"近似対応",partial:"部分対応",unsupported:"未対応"}[a.mapping]);axes.append(p);}
 function show(){sources.replaceChildren();for(const s of TrendTaxonomy.sources.filter(s=>region.value==="all"||s.region===region.value)){const a=document.createElement("a"),p=document.createElement("p"),note=document.createElement("span");a.href=s.url;a.target="_blank";a.rel="noopener noreferrer";a.textContent=s.name;note.textContent=" — "+s.metric+" ／ "+s.use+"。"+s.limit;p.append(a,note);sources.append(p);}}
 region.addEventListener("change",show);show();
})();
