/* Conservative gate for local, uncompressed GLB 2.0 files. Not a full glTF validator. */
(function(root){
"use strict";
function validate(buffer){
  if(!(buffer instanceof ArrayBuffer)||buffer.byteLength<20||buffer.byteLength>40*1024*1024)throw Error("GLBは40MB以下にしてください");
  const v=new DataView(buffer);
  if(v.getUint32(0,true)!==0x46546c67||v.getUint32(4,true)!==2||v.getUint32(8,true)!==buffer.byteLength)throw Error("GLB 2.0のヘッダーが不正です");
  let pos=12, json=null, bin=0;
  while(pos<buffer.byteLength){
    if(pos+8>buffer.byteLength)throw Error("不正なチャンク");
    const len=v.getUint32(pos,true),kind=v.getUint32(pos+4,true);pos+=8;
    if(len%4||pos+len>buffer.byteLength)throw Error("不正なチャンク長");
    if(kind===0x4e4f534a&&json===null&&pos===20){
      if(len>2*1024*1024)throw Error("JSONが大きすぎます");
      json=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(new Uint8Array(buffer,pos,len)));
    }else if(kind===0x004e4942&&json&&bin===0&&len>0){bin=len;}
    else throw Error("未対応のGLBチャンク");
    pos+=len;
  }
  if(!json||json.asset?.version!=="2.0"||!Array.isArray(json.buffers)||json.buffers.length!==1||!bin)throw Error("自己完結したGLBのみ対応");
  if(!Number.isSafeInteger(json.buffers[0].byteLength)||json.buffers[0].byteLength<1||json.buffers[0].byteLength>bin||bin-json.buffers[0].byteLength>3)throw Error("バッファ長が不正");
  if(json.extensionsUsed?.length||json.extensionsRequired?.length)throw Error("拡張・圧縮形式は現在未対応");
  const stack=[json];let seen=0;
  while(stack.length){
    const obj=stack.pop();
    if(!obj||typeof obj!=="object")continue;
    if(++seen>100000)throw Error("構造が複雑すぎます");
    for(const [key,value] of Object.entries(obj)){
      if(key==="uri"||key==="extensions")throw Error("外部参照・拡張は使用できません");
      if(value&&typeof value==="object")stack.push(value);
    }
  }
  let count=0;
  for(const a of json.accessors||[]){
    if(!Number.isSafeInteger(a.count)||a.count<0)throw Error("不正なアクセサ");
    count+=a.count;
  }
  if(count>5000000||(json.nodes||[]).length>2000||(json.images||[]).length>16)throw Error("モデルが複雑すぎます");
  return true;
}
const api={validate};
if(typeof module==="object"&&module.exports)module.exports=api;else root.BeautyOptGLB=api;
})(globalThis);
