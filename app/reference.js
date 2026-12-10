"use strict";
// Reference files are transient local object URLs, never part of a profile.
(function(){
  const get=id=>document.getElementById(id);
  const fileInput=get("reference-file"), image=get("reference-image"), settings=get("reference-settings"), status=get("ref-status");
  const keys=["opacity","scale","x","y","rotation"];
  const initial={opacity:50,scale:100,x:0,y:0,rotation:0};
  const controls=Object.fromEntries(keys.map(k=>[k,get("ref-"+k)]));
  const mirror=get("ref-mirror");
  let activeUrl=null,pendingUrl=null,sequence=0;
  function adjust(){
    const p=Object.fromEntries(keys.map(k=>[k,Number(controls[k].value)]));
    image.style.opacity=String(p.opacity/100);
    image.style.transform="translate("+p.x+"%,"+p.y+"%) rotate("+p.rotation+"deg) scale("+p.scale/100+") scaleX("+(mirror.checked?-1:1)+")";
    for(const k of keys)get("ref-"+k+"-value").value=String(p[k])+(k==="opacity"||k==="scale"?"%":k==="rotation"?"°":"");
  }
  function reset(){for(const k of keys)controls[k].value=String(initial[k]);mirror.checked=false;adjust();}
  function releasePending(){if(pendingUrl){URL.revokeObjectURL(pendingUrl);pendingUrl=null;}}
  function remove(){
    sequence++;releasePending();
    image.hidden=true;image.removeAttribute("src");
    if(activeUrl){URL.revokeObjectURL(activeUrl);activeUrl=null;}
    settings.disabled=true;fileInput.value="";reset();status.textContent="写真を外した。";
  }
  for(const k of keys)controls[k].addEventListener("input",adjust);
  mirror.addEventListener("change",adjust);
  get("ref-reset").addEventListener("click",reset);
  get("ref-remove").addEventListener("click",remove);
  fileInput.addEventListener("change",async()=>{
    const file=fileInput.files[0];if(!file)return;
    const ticket=++sequence;releasePending();fileInput.value="";
    if(!["image/jpeg","image/png","image/webp"].includes(file.type)||file.size>20*1024*1024||file.size===0){status.textContent="JPEG・PNG・WebP（20 MB以下）を選んでね。";return;}
    const url=URL.createObjectURL(file);pendingUrl=url;
    const probe=new Image();probe.src=url;
    try{
      await probe.decode();
      if(ticket!==sequence)return;
      if(!probe.naturalWidth||!probe.naturalHeight||probe.naturalWidth*probe.naturalHeight>50000000)throw Error("Invalid dimensions");
      const previous=activeUrl;activeUrl=url;pendingUrl=null;
      image.src=url;image.hidden=false;settings.disabled=false;reset();status.textContent="参考写真を端末内で表示中。";
      if(previous)URL.revokeObjectURL(previous);
    }catch(e){
      if(ticket!==sequence)return;
      releasePending();status.textContent="画像を読み込めなかった（形式・破損・解像度を確認）。";
    }
  });
  reset();
})();
