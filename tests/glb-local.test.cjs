const test=require('node:test'),assert=require('node:assert/strict');
const {validate}=require('../app/glb-local.js');
function glb(doc,bin=4){
  let json=Buffer.from(JSON.stringify(doc));json=Buffer.concat([json,Buffer.alloc((4-json.length%4)%4,32)]);
  const b=Buffer.alloc(28+json.length+bin);b.writeUInt32LE(0x46546c67,0);b.writeUInt32LE(2,4);b.writeUInt32LE(b.length,8);
  b.writeUInt32LE(json.length,12);b.writeUInt32LE(0x4e4f534a,16);json.copy(b,20);
  b.writeUInt32LE(bin,20+json.length);b.writeUInt32LE(0x004e4942,24+json.length);
  return b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
}
const base={asset:{version:'2.0'},buffers:[{byteLength:4}],accessors:[{count:3}]};
test('accepts self-contained header fixture',()=>assert.equal(validate(glb(base)),true));
test('rejects external references including nested and data URIs',()=>{for(const uri of ['https://example.invalid/x','data:image/png;base64,AA','local.png'])assert.throws(()=>validate(glb({...base,images:[{uri}]})));});
test('rejects extensions and invalid buffer sizes',()=>{assert.throws(()=>validate(glb({...base,extensionsUsed:['KHR_draco_mesh_compression']})));assert.throws(()=>validate(glb({...base,buffers:[{byteLength:8}]})));});
test('rejects bad header and accessor count',()=>{const b=glb(base);new DataView(b).setUint32(8,0,true);assert.throws(()=>validate(b));assert.throws(()=>validate(glb({...base,accessors:[{count:6000000}]})));});
