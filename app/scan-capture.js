/* Local-only guided video recording. Manual stage confirmation, not face detection. */
"use strict";
const $=id=>document.getElementById(id),api=globalThis.BeautyOptScan;
const preview=$("preview"),instruction=$("instruction"),status=$("status"),progress=$("progress");
const start=$("start"),record=$("record"),next=$("next"),cancel=$("cancel"),save=$("save");
const camera=$("camera");
const MAX_BYTES=32*1024*1024,MAX_MS=60000,MIN_HOLD=1000;
let state=api.create(),phase="idle",stream=null,recorder=null,chunks=[],bytes=0,video=null,timer=null,holdTimer=null,epoch=0,stepStarted=0;
let urls=new Set();
function render(){
 const labels=["正面","左20","左35","右20","右35","上","下"];
 $("steps").replaceChildren(...api.steps.map((s,i)=>{
   const li=document.createElement("li");li.textContent=labels[i];li.className=i<state.index?"done":i===state.index&&phase==="recording"?"current":"";return li;
 }));
 progress.value=state.index;
 start.disabled=phase!=="idle"&&phase!=="ready";
 record.disabled=phase!=="preview";
 camera.disabled=phase!=="preview"||camera.options.length<2;
 next.disabled=phase!=="recording"||performance.now()-stepStarted<MIN_HOLD;
 cancel.disabled=phase==="idle";
 save.disabled=phase!=="ready"||!video;
 instruction.textContent=phase==="recording"?api.steps[state.index].label:phase==="preview"?"準備ができたら撮影開始":phase==="ready"?"撮影終了。保存するか破棄してください。":phase==="finishing"?"録画を終了中…":phase==="starting"?"カメラ許可を待っています":"カメラ開始を押す";
}
function stopTracks(){
 if(stream){for(const t of stream.getTracks())t.stop();stream=null;}
 preview.srcObject=null;
 camera.replaceChildren(new Option("既定のカメラ",""));
}
function reset(message="撮影データを破棄しました"){
 epoch++;clearTimeout(timer);clearTimeout(holdTimer);timer=holdTimer=null;
 if(recorder&&recorder.state!=="inactive"){try{recorder.stop();}catch{}}
 recorder=null;stopTracks();chunks=[];bytes=0;video=null;state=api.create();phase="idle";
 for(const url of urls)URL.revokeObjectURL(url);urls.clear();
 status.textContent=message;render();
}
function armHold(){clearTimeout(holdTimer);stepStarted=performance.now();holdTimer=setTimeout(render,MIN_HOLD);render();}
function cameraError(error){
 const messages={NotAllowedError:"カメラの権限が拒否されました。ブラウザのサイト設定を確認してください。",NotFoundError:"カメラが見つかりません。接続を確認してください。",NotReadableError:"カメラを使用できません。他のアプリを閉じて再試行してください。",OverconstrainedError:"選択したカメラを使用できません。既定のカメラで再試行してください。",AbortError:"カメラの開始が中断されました。"};
 return messages[error?.name]||"カメラを開始できません。HTTPS、権限、ブラウザ対応を確認してください。";
}
async function refreshCameras(ticket,media){
 try{
   const devices=await navigator.mediaDevices.enumerateDevices();
   if(ticket!==epoch||stream!==media||phase!=="preview")return;
   const active=media.getVideoTracks()[0]?.getSettings().deviceId;
   const options=[new Option("既定のカメラ","")];
   const seen=new Set();
   for(const d of devices){
     if(d.kind!=="videoinput"||!d.deviceId||seen.has(d.deviceId))continue;
     seen.add(d.deviceId);options.push(new Option(d.label||"カメラ "+seen.size,d.deviceId));
   }
   camera.replaceChildren(...options);
   camera.value=seen.has(active)?active:"";
   render();
 }catch{/* Enumeration is optional; retain the working camera. */}
}
async function openCamera(deviceId=""){
 reset("カメラの許可を待っています");phase="starting";render();const ticket=epoch;
 try{
   if(!navigator.mediaDevices?.getUserMedia||typeof MediaRecorder==="undefined")throw Error("unsupported");
   const media=await navigator.mediaDevices.getUserMedia({audio:false,video:{...(deviceId?{deviceId:{exact:deviceId}}:{facingMode:{ideal:"user"}}),width:{ideal:640,max:1280},height:{ideal:480,max:1280},frameRate:{ideal:24,max:30}}});
   if(ticket!==epoch){for(const t of media.getTracks())t.stop();return;}
   stream=media;
   for(const t of stream.getVideoTracks())t.addEventListener("ended",()=>{if(ticket===epoch&&(["starting","preview","recording"].includes(phase)))reset("カメラ接続が終了したため破棄しました");});
   preview.srcObject=media;await preview.play();
   if(ticket!==epoch)return;
   phase="preview";status.textContent="カメラ使用中・録画前";render();
   void refreshCameras(ticket,media);
 }catch(error){if(ticket===epoch)reset(cameraError(error));}
}
start.onclick=()=>openCamera();
camera.onchange=()=>{if(phase==="preview")void openCamera(camera.value);};
record.onclick=()=>{
 if(phase!=="preview"||!stream)return;
 const ticket=epoch;chunks=[];bytes=0;state=api.create();video=null;
 try{
   const type=["video/webm;codecs=vp8","video/mp4","video/webm"].find(t=>MediaRecorder.isTypeSupported(t));
   recorder=new MediaRecorder(stream,{...(type?{mimeType:type}:{}),videoBitsPerSecond:1200000});
   const r=recorder;
   r.ondataavailable=e=>{
     if(ticket!==epoch||!e.data.size)return;
     bytes+=e.data.size;
     if(bytes>MAX_BYTES){reset("動画が32MiBを超えたため破棄しました");return;}
     chunks.push(e.data);
   };
   r.onerror=()=>{if(ticket===epoch)reset("録画エラー。動画を破棄しました");};
   r.onstop=()=>{
     if(ticket!==epoch)return;
     stopTracks();clearTimeout(timer);clearTimeout(holdTimer);recorder=null;
     if(phase!=="finishing"||state.index!==api.steps.length||!bytes){reset("撮影が完了しなかったため破棄しました");return;}
     video=new Blob(chunks,{type:r.mimeType||chunks[0]?.type||"video/webm"});chunks=[];bytes=0;
     phase="ready";status.textContent="カメラ停止済み。動画はまだ保存されていません。";render();
   };
   r.start(500);phase="recording";status.textContent="録画中（音声なし）";timer=setTimeout(()=>reset("60秒を超えたため撮影を破棄しました"),MAX_MS);armHold();
 }catch{reset("録画を開始できません。動画を破棄しました");}
};
next.onclick=()=>{
 if(phase!=="recording"||performance.now()-stepStarted<MIN_HOLD)return;
 state=api.advance(state);
 if(state.index===api.steps.length){phase="finishing";clearTimeout(timer);clearTimeout(holdTimer);render();try{recorder.stop();}catch{reset("録画終了エラー");}}
 else armHold();
};
cancel.onclick=()=>reset();
save.onclick=()=>{
 if(phase!=="ready"||!video)return;
 const url=URL.createObjectURL(video);urls.add(url);
 const a=document.createElement("a");a.href=url;a.download="beautyopt-scan."+(video.type.includes("mp4")?"mp4":"webm");
 a.click();setTimeout(()=>{URL.revokeObjectURL(url);urls.delete(url);},30000);
 status.textContent="保存操作を開始しました。動画を公開しないでください。";
};
addEventListener("pagehide",()=>reset());
document.addEventListener("visibilitychange",()=>{if(document.hidden&&["starting","preview","recording","finishing"].includes(phase))reset("画面が非表示になったため撮影を破棄しました");});
render();
