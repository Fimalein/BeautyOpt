"use strict";
(function(){
  const goal=document.getElementById("knowledge-goal"),kind=document.getElementById("knowledge-kind"),list=document.getElementById("knowledge-list");
  for(const [value,label] of Object.entries(BeautyKnowledge.goals)){const o=document.createElement("option");o.value=value;o.textContent=label;goal.append(o);}
  function show(){
    list.replaceChildren();
    for(const e of BeautyKnowledge.list(goal.value,kind.value)){
      const article=document.createElement("article"),heading=document.createElement("strong"),claim=document.createElement("p"),limit=document.createElement("p");
      heading.textContent=e.kind==="empirical"?"研究知見 · "+e.id:"比較実験の仮説 · "+e.id;claim.textContent=e.claim;limit.className="hint";limit.textContent=e.caveat;article.append(heading,claim,limit);
      if(e.trial){const p=document.createElement("p");p.className="hint";p.textContent="比較する設定: "+e.trial.parameter+" = "+e.trial.values.join(" / ")+"（試験用の値）";article.append(p);}
      for(const id of e.sources){const s=BeautyKnowledge.sources.find(x=>x.id===id),p=document.createElement("p"),a=document.createElement("a");a.href=s.url;a.target="_blank";a.rel="noopener noreferrer";a.textContent=s.title+" ("+s.year+")";p.className="hint";p.append(a,document.createTextNode(" — "+s.limit));article.append(p);}
      list.append(article);
    }
  }
  goal.addEventListener("change",show);kind.addEventListener("change",show);show();
})();
