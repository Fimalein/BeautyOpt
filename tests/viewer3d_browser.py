"""Exercise real Three.js staging in Chromium, with synthetic assets only."""
import functools
import http.server
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
def make_glb():
    doc={"asset":{"version":"2.0"},"buffers":[{"byteLength":36}],
        "bufferViews":[{"buffer":0,"byteLength":36,"target":34962}],
        "accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3",
          "min":[0,0,0],"max":[1,1,0]}],
        "meshes":[{"primitives":[{"attributes":{"POSITION":0}}]}],
        "nodes":[{"mesh":0}],"scenes":[{"nodes":[0]}],"scene":0}
    data=json.dumps(doc).encode()
    data+=b" "*((-len(data))%4)
    binary=struct.pack("<9f",0,0,0,1,0,0,0,1,0)
    return struct.pack("<III",0x46546c67,2,28+len(data)+len(binary))+struct.pack("<II",len(data),0x4e4f534a)+data+struct.pack("<II",len(binary),0x004e4942)+binary
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for name in ("viewer3d.html","viewer3d.js","glb-local.js"):
        (d/name).write_bytes((ROOT/"app"/name).read_bytes())
    subprocess.run(["bash",str(ROOT/"tools/stage_three.sh"),str(d)],check=True)
    handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=tmp)
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    base=f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(args=["--enable-unsafe-swiftshader","--use-gl=angle","--use-angle=swiftshader"])
            page=browser.new_page()
            errors=[];external=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:external.append(r.url) if not r.url.startswith((base+"/","blob:","data:")) else None)
            page.goto(base+"/viewer3d.html")
            page.wait_for_function("document.querySelector('#viewer-status').textContent.includes('合成サンプル')")
            slider=page.locator("#morphs input")
            assert slider.count()==1
            slider.fill("0.75")
            assert page.locator("#morphs output").inner_text()=="0.75"
            page.click("#reset-morphs")
            assert page.locator("#morphs output").inner_text()=="0.00"
            page.click("#side")
            page.locator("#local-file").set_input_files({"name":"triangle.glb","mimeType":"model/gltf-binary","buffer":make_glb()})
            page.wait_for_function("document.querySelector('#viewer-status').textContent.includes('ローカルGLB')")
            page.locator("#local-file").set_input_files({"name":"bad.glb","mimeType":"model/gltf-binary","buffer":b"bad"})
            page.wait_for_function("document.querySelector('#viewer-status').textContent.includes('読み込み失敗')")
            page.click("#clear")
            assert page.locator("#viewer-status").inner_text()=="モデル未選択"
            assert not errors,errors
            assert not external,external
            browser.close()
    finally:
        server.shutdown();server.server_close()
print("Three.js viewer browser smoke passed")
