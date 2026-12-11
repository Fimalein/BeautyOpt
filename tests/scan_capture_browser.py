"""Local capture page browser smoke using Chromium's synthetic camera, never a real face."""
import functools
import http.server
from pathlib import Path
import threading
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(ROOT/"app")))
threading.Thread(target=server.serve_forever,daemon=True).start()
base=f"http://127.0.0.1:{server.server_port}"
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(args=["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
        context=browser.new_context(viewport={"width":390,"height":844},permissions=["camera"],accept_downloads=True)
        page=context.new_page()
        errors=[];external=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda r:external.append(r.url) if not r.url.startswith((base+"/","blob:","data:")) else None)
        page.goto(base+"/scan.html")
        expect(page.locator("#record")).to_be_disabled()
        page.click("#start")
        expect(page.locator("#record")).to_be_enabled(timeout=15000)
        assert page.evaluate("document.querySelector('video').srcObject.getAudioTracks().length")==0
        page.click("#record")
        for i in range(7):
            expect(page.locator("#next")).to_be_enabled(timeout=5000)
            page.click("#next")
        expect(page.locator("#save")).to_be_enabled(timeout=15000)
        assert page.evaluate("document.querySelector('video').srcObject===null")
        with page.expect_download() as d:
            page.click("#save")
        assert Path(d.value.path()).stat().st_size>0
        page.click("#cancel")
        expect(page.locator("#save")).to_be_disabled()
        page.click("#start")
        expect(page.locator("#record")).to_be_enabled(timeout=15000)
        page.click("#cancel")
        assert page.evaluate("document.querySelector('video').srcObject===null")
        assert not errors,errors
        assert not external,external
        browser.close()
    print("SCAN_CAPTURE: synthetic camera, seven manual confirmations, local download and discard passed")
finally:
    server.shutdown();server.server_close()
