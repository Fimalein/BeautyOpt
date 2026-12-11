"""Exercise real Three.js staging in Chromium, with synthetic assets only."""
import functools
import http.server
import json
import os
import re
from pathlib import Path
import struct
import subprocess
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
def make_glb():
    doc={"asset":{"version":"2.0"},"buffers":[{"byteLength":72}],
        "bufferViews":[{"buffer":0,"byteLength":36,"target":34962},
          {"buffer":0,"byteOffset":36,"byteLength":36,"target":34962}],
        "accessors":[{"bufferView":0,"componentType":5126,"count":3,"type":"VEC3",
          "min":[0,0,0],"max":[1,1,0]},
          {"bufferView":1,"componentType":5126,"count":3,"type":"VEC3","min":[0,0,0],"max":[0,.5,0]}],
        "meshes":[{"weights":[0],"extras":{"targetNames":["synthetic-height"]},
          "primitives":[{"attributes":{"POSITION":0},"targets":[{"POSITION":1}]}]}],
        "nodes":[{"mesh":0}],"scenes":[{"nodes":[0]}],"scene":0}
    data=json.dumps(doc).encode()
    data+=b" "*((-len(data))%4)
    binary=struct.pack("<18f",0,0,0,1,0,0,0,1,0, 0,0,0,0,0,0,0,.5,0)
    return struct.pack("<III",0x46546c67,2,28+len(data)+len(binary))+struct.pack("<II",len(data),0x4e4f534a)+data+struct.pack("<II",len(binary),0x004e4942)+binary
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    for name in ("viewer3d.html","viewer3d.js","glb-local.js","morph-controls.js"):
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
            expect(page.locator("#viewer-status")).to_contain_text("合成サンプル", timeout=15000)
            expect(page.locator("#profile-save")).to_be_disabled()
            slider=page.locator("#morphs input")
            assert slider.count()==1
            slider.fill("0.75")
            assert page.locator("#morphs output").inner_text()=="0.75"
            page.click("#reset-morphs")
            assert page.locator("#morphs output").inner_text()=="0.00"
            page.click("#side")
            page.locator("#local-file").set_input_files({"name":"triangle.glb","mimeType":"model/gltf-binary","buffer":make_glb()})
            expect(page.locator("#viewer-status")).to_contain_text("ローカルGLB", timeout=15000)
            expect(page.locator("#morphs label")).to_contain_text("synthetic-height")
            page.locator("#morphs input").fill("0.6")
            expect(page.locator("#morphs output")).to_have_text("0.60")
            page.click("#reset-morphs")
            expect(page.locator("#morphs output")).to_have_text("0.00")
            fixture=os.environ.get("MPFB_GLB_FIXTURE")
            if fixture:
                page.locator("#local-file").set_input_files(fixture)
                expect(page.locator("#viewer-status")).to_contain_text("ローカルGLB", timeout=30000)
                labels=page.locator("#morphs label")
                expect(labels).to_have_count(6)
                for name in ("noseWidth","noseLength","mouthWidth","chinLength","faceWidth","faceHeight"):
                    slider=page.get_by_role("slider",name=re.compile(re.escape("（"+name+"）")+"$"))
                    expect(slider).to_have_count(1)
                    expect(slider).to_have_attribute("min","-1")
                    slider.fill("-0.5")
                expect(page.locator("#morphs output")).to_have_text(["-0.50"]*6)
                for slider in page.locator("#morphs input").all():
                    slider.fill("0.5")
                expect(page.locator("#morphs output")).to_have_text(["0.50"]*6)
                page.click("#reset-morphs")
                expect(page.locator("#morphs output")).to_have_text(["0.00"]*6)
                expect(page.locator("#profile-save")).to_be_enabled()
                page.locator("#morphs input").first.fill("-0.35")
                with page.expect_download() as download:
                    page.click("#profile-save")
                profile=json.loads(Path(download.value.path()).read_text(encoding="utf-8"))
                assert profile["noseWidth"]==-.35 and len(profile)==6
                page.click("#reset-morphs")
                page.locator("#profile-file").set_input_files({"name":"profile.json","mimeType":"application/json","buffer":json.dumps(profile).encode()})
                expect(page.locator("#profile-status")).to_contain_text("適用しました")
                expect(page.locator("#morphs output").first).to_have_text("-0.35")
                bad={**profile,"noseWidth":2}
                page.locator("#profile-file").set_input_files({"name":"bad.json","mimeType":"application/json","buffer":json.dumps(bad).encode()})
                expect(page.locator("#profile-status")).to_contain_text("適用失敗")
                expect(page.locator("#morphs output").first).to_have_text("-0.35")
                print("MPFB_GLB_BROWSER: six signed controls, reset, profile export/import and invalid rejection passed")
            page.locator("#local-file").set_input_files({"name":"bad.glb","mimeType":"model/gltf-binary","buffer":b"bad"})
            expect(page.locator("#viewer-status")).to_contain_text("読み込み失敗", timeout=15000)
            page.click("#clear")
            assert page.locator("#viewer-status").inner_text()=="モデル未選択"
            expect(page.locator("#profile-save")).to_be_disabled()
            assert not errors,errors
            assert not external,external
            browser.close()
    finally:
        server.shutdown();server.server_close()
print("Three.js viewer browser smoke passed")
