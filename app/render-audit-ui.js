"use strict";
(()=>{
 const grid=document.getElementById("audit-grid"),filter=document.getElementById("audit-filter"),status=document.getElementById("audit-status");
 const rows=RenderAudit.fixtures(FaceModel,HairStyle,MakeupStyle);
 function draw(){
  grid.replaceChildren();let failed=0,count=0;
  for(const row of rows){
   if(filter.value!=="all"&&!row.id.startsWith(filter.value+"-"))continue;
   const card=document.createElement("article"),title=document.createElement("h2"),pair=document.createElement("div");
   card.dataset.fixture=row.id;title.textContent=row.id;pair.className="pair";card.append(title,pair);
   for(const v of ["v1","v2"]){
    const fig=document.createElement("figure"),cap=document.createElement("figcaption"),slot=document.createElement("div");
    const svg=RenderAudit.render(row,v,FaceModel,HairStyle,MakeupStyle,BeautyRenderer);
    if(!Object.values(RenderAudit.inspect(svg)).every(Boolean))failed++;
    slot.innerHTML=svg;cap.textContent=v;fig.append(slot,cap);pair.append(fig);count++;
   }
   grid.append(card);
  }
  status.textContent=grid.children.length+"組 / "+count+"描画 / 構造チェック不合格 "+failed+"。目視評価は別途必要。";
 }
 filter.addEventListener("change",draw);draw();
})();
