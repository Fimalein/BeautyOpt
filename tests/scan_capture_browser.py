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
        for viewport in ({"width":390,"height":844},{"width":1280,"height":900}):
            context=browser.new_context(viewport=viewport,permissions=["camera"],accept_downloads=True)
            page=context.new_page()
            errors=[];external=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.on("request",lambda r:external.append(r.url) if not r.url.startswith((base+"/","blob:","data:")) else None)
            page.goto(base+"/scan.html")
            expect(page.locator("#record")).to_be_disabled()
            expect(page.locator("#camera")).to_be_disabled()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.click("#start")
            expect(page.locator("#record")).to_be_enabled(timeout=15000)
            assert page.evaluate("document.querySelector('video').srcObject.getAudioTracks().length")==0
            expect(page.locator("#camera")).to_be_enabled(timeout=10000)
            device_id=page.evaluate("document.querySelector('video').srcObject.getVideoTracks()[0].getSettings().deviceId")
            assert device_id
            page.evaluate("window.previousTrack=document.querySelector('video').srcObject.getVideoTracks()[0]")
            page.select_option("#camera",value="")
            expect(page.locator("#record")).to_be_enabled(timeout=15000)
            assert page.evaluate("window.previousTrack.readyState==='ended'")
            expect(page.locator("#camera")).to_be_enabled(timeout=10000)
            assert page.evaluate("document.querySelector('video').srcObject.getVideoTracks()[0].readyState==='live'")
            page.click("#record")
            expect(page.locator("#camera")).to_be_disabled()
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
            context.close()
        context=browser.new_context()
        page=context.new_page()
        page.add_init_script("""navigator.mediaDevices.getUserMedia=async()=>{throw new DOMException("denied","NotAllowedError")}""")
        page.goto(base+"/scan.html")
        page.click("#start")
        expect(page.locator("#status")).to_contain_text("権限が拒否")
        expect(page.locator("#record")).to_be_disabled()
        expect(page.locator("#start")).to_be_enabled()
        assert page.evaluate("document.querySelector(\'video\').srcObject===null")
        context.close()
        browser.close()
    print("SCAN_CAPTURE: synthetic desktop/mobile camera, manual confirmations, local download, discard and permission error passed")
finally:
    server.shutdown();server.server_close()
