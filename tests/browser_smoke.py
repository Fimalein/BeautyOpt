"""Browser smoke test using only synthetic fixtures; never loads real user photos."""
import base64
import functools
import json
import pathlib
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright, expect

ROOT = pathlib.Path(__file__).resolve().parents[1]
# Valid synthetic 1x1 PNG (not a face).
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jR1sAAAAASUVORK5CYII=")

class BrowserSmoke(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(SimpleHTTPRequestHandler, directory=str(ROOT)))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}/app/"
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def test_editor(self):
        page = self.browser.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True)
        errors, external = [], []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.on("request", lambda req: external.append(req.url) if req.url.startswith(("http:", "https:")) and not req.url.startswith(self.url.rsplit("/app/", 1)[0] + "/") else None)
        try:
            page.goto(self.url)
            expect(page.locator("#face svg")).to_be_visible()
            expect(page.locator("#controls input[type=range]:not([id^=hair-]):not([id^=makeup-])")).to_have_count(24)
            expect(page.locator("#hair-controls input[type=range]")).to_have_count(9)
            expect(page.locator("#makeup-controls input[type=range]")).to_have_count(20)
            baseline = page.locator("#face").inner_html()
            page.locator("#makeup-enabled").check()
            expect(page.locator("#face [data-makeup-layer]")).to_have_count(1)
            page.locator("#compare-pin").click()
            expect(page.locator("#compare-face [data-makeup-layer]")).to_have_count(1)
            page.locator("#makeup-enabled").uncheck()
            expect(page.locator("#face [data-makeup-layer]")).to_have_count(0)
            expect(page.locator("#compare-face [data-makeup-layer]")).to_have_count(1)
            page.locator("#compare-clear").click()
            expect(page.locator("#comparison")).to_be_hidden()
            page.locator(".fit-panel summary").click()
            expect(page.locator("#fit-targets input")).to_have_count(12)
            photo_targets={"schemaVersion":1,"source":"mediapipe-eye-proxy-v1","targets":{"eyeGapRatio":1.0,"eyeAperture":0.3,"eyeTilt":5}}
            page.locator("#fit-photo-import").set_input_files({"name":"synthetic-targets.json","mimeType":"application/json","buffer":json.dumps(photo_targets).encode()})
            expect(page.locator("#fit-eyeTilt")).to_have_value("5")
            expect(page.locator("#fit-faceAspect")).to_have_value("")
            expanded={"schemaVersion":2,"source":"mediapipe-frontal-proxy-v2","targets":{**photo_targets["targets"],"faceAspect":1.4,"noseWidth":15,"mouthWidth":29,"lipFullness":.23}}
            page.locator("#fit-photo-import").set_input_files({"name":"synthetic-v2.json","mimeType":"application/json","buffer":json.dumps(expanded).encode()})
            expect(page.locator("#fit-faceAspect")).to_have_value("1.4")
            expect(page.locator("#fit-noseWidth")).to_have_value("15")
            page.locator("#fit-clear").click()
            page.locator("#fit-eyeTilt").fill("9")
            page.locator("#fit-run").click()
            expect(page.locator("#fit-apply")).to_be_enabled()
            expect(page.locator("#eyeTilt-number")).to_have_value("0")
            expect(page.locator("#fit-residuals tr")).to_have_count(1)
            page.locator("#fit-apply").click()
            expect(page.locator("#eyeTilt-number")).to_have_value("9")
            page.locator("#reset").click()
            page.locator("#fit-clear").click()
            page.locator(".fit-panel summary").click()
            page.locator("#hair-enabled").check()
            expect(page.locator("[data-hair-layer]")).to_have_count(2)
            page.locator("#hair-preset").select_option("bob")
            expect(page.locator("#hair-length")).to_have_value("25")
            page.locator("#hair-enabled").uncheck()
            expect(page.locator("[data-hair-layer]")).to_have_count(0)
            page.locator(".measurements summary").click()
            expect(page.locator("#measurement-values tr")).to_have_count(12)
            aspect_before = page.locator("#measure-faceAspect").inner_text()
            number = page.locator("#faceWidth-number")
            number.fill("112")
            number.press("Tab")
            expect(page.locator("#faceWidth")).to_have_value("112")
            self.assertNotEqual(aspect_before, page.locator("#measure-faceAspect").inner_text())
            self.assertNotEqual(baseline, page.locator("#face").inner_html())
            number.fill("999")
            number.press("Tab")
            expect(number).to_have_value("112")
            page.locator("#guides").check()
            expect(page.locator(".guide-layer")).to_have_count(1)
            page.locator("#palette-skin").evaluate("(el) => {el.value='#123456';el.dispatchEvent(new Event('input',{bubbles:true}));}")
            expect(page.locator('#face path[fill="#123456"]').first).to_be_visible()
            page.locator(".photo-controls summary").click()
            page.locator("#reference-file").set_input_files({"name":"synthetic.png","mimeType":"image/png","buffer":PNG})
            expect(page.locator("#reference-image")).to_be_visible()
            page.locator("#ref-opacity").evaluate("(el) => {el.value='25';el.dispatchEvent(new Event('input',{bubbles:true}));}")
            expect(page.locator("#reference-image")).to_have_css("opacity","0.25")
            with page.expect_download() as dl:
                page.locator("#export").click()
            data = json.loads(pathlib.Path(dl.value.path()).read_text())
            self.assertEqual(data["schemaVersion"], 3)
            self.assertEqual(data["identity"]["faceWidth"], 112)
            self.assertEqual(data["palette"]["skin"], "#123456")
            self.assertEqual(set(data), {"schemaVersion", "identity", "palette"})
            page.locator("#ref-remove").click()
            expect(page.locator("#reference-image")).to_be_hidden()
            self.assertIsNone(page.locator("#reference-image").get_attribute("src"))
            page.locator("#reset").click()
            expect(number).to_have_value("100")
            page.locator("#import").set_input_files({"name":"synthetic.json","mimeType":"application/json","buffer":json.dumps(data).encode()})
            expect(number).to_have_value("112")
            expect(page.locator("#palette-skin")).to_have_value("#123456")
            page.locator(".knowledge summary").click()
            expect(page.locator("#knowledge-list article")).to_have_count(8)
            page.locator("#knowledge-kind").select_option("empirical")
            expect(page.locator("#knowledge-list article")).to_have_count(4)
            page.locator("#knowledge-goal").select_option("eye_emphasis")
            expect(page.locator("#knowledge-list article")).to_have_count(2)
            page.locator(".preference summary").click()
            page.locator("#pref-trial").select_option("H01")
            page.locator("#pref-start").click()
            expect(page.locator("#pref-a svg")).to_be_visible()
            expect(page.locator("#pref-b svg")).to_be_visible()
            for _ in range(6):
                page.locator("#pref-choice-a").click()
            expect(page.locator("#pref-pair")).to_be_hidden()
            expect(page.locator("#pref-results")).to_contain_text("有効回答 6")
            expect(page.locator("#pref-save")).to_be_enabled()
            with page.expect_download() as dl:
                page.locator("#pref-save").click()
            pref=json.loads(pathlib.Path(dl.value.path()).read_text())
            self.assertEqual(len(pref["records"]),6)
            self.assertEqual(pref["trial"]["id"],"H01")
            page.locator("#pref-delete").click()
            expect(page.locator("#pref-save")).to_be_disabled()
            page.locator("#pref-import").set_input_files({"name":"synthetic-pref.json","mimeType":"application/json","buffer":json.dumps(pref).encode()})
            expect(page.locator("#pref-results")).to_contain_text("有効回答 6")
            page.locator("#pref-delete").click()
            page.locator("#pref-mode").select_option("adaptive")
            page.locator("#pref-start").click()
            page.locator("#pref-tie").click()
            with page.expect_download() as dl:
                page.locator("#pref-save").click()
            partial=json.loads(pathlib.Path(dl.value.path()).read_text())
            self.assertEqual(partial["mode"],"adaptive")
            self.assertEqual(len(partial["records"]),1)
            page.locator("#pref-delete").click()
            page.locator("#pref-import").set_input_files({"name":"partial.json","mimeType":"application/json","buffer":json.dumps(partial).encode()})
            expect(page.locator("#pref-status")).to_contain_text("比較 2 / 6")
            expect(page.locator("#pref-a svg")).to_be_visible()
            page.locator("#pref-delete").click()
            page.locator("#trend-summary").click()
            page.locator("#trend-demo").click()
            expect(page.locator("#trend-result")).to_contain_text("合成データ")
            expect(page.locator("#trend-result")).to_contain_text("seasonal12")
            page.locator("#trend-clear").click()
            expect(page.locator("#trend-result")).to_be_empty()
            page.locator("#taxonomy-summary").click()
            expect(page.locator("#taxonomy-axes p")).to_have_count(18)
            expect(page.locator("#taxonomy-sources p")).to_have_count(10)
            page.locator("#taxonomy-region").select_option("KR")
            expect(page.locator("#taxonomy-sources p")).to_have_count(4)
            expect(page.locator("#taxonomy-sources")).to_contain_text("NAVER DataLab")
            page.locator("#relative-summary").click()
            page.locator("#relative-demo").click()
            expect(page.locator("#relative-result")).to_contain_text("上方変化の継続候補")
            expect(page.locator("#relative-result")).to_contain_text("30.0 指数ポイント")
            page.locator("#relative-clear").click()
            expect(page.locator("#relative-result")).to_be_empty()
            page.locator("#pilot-summary").click()
            csv="Month,synthetic\n2025-01,20\n2025-02,30\n2025-03,<1\n2025-04,0\n2025-05,60\n2025-06,100\n"
            page.locator("#pilot-file").set_input_files({"name":"synthetic.csv","mimeType":"text/csv","buffer":csv.encode()})
            for key,val in {"region":"JP","query":"synthetic","column":"synthetic","start":"2025-01","end":"2025-06","exported":"2025-07-01","scope":"synthetic fixture","sourceUrl":"https://trends.google.com/trends/explore?geo=JP"}.items():
                page.locator("#pilot-"+key).fill(val)
            page.locator("#pilot-convert").click()
            expect(page.locator("#pilot-result")).to_contain_text("変換成功: 6か月")
            with page.expect_download() as dl:
                page.locator("#pilot-save").click()
            converted=json.loads(pathlib.Path(dl.value.path()).read_text())
            self.assertEqual(converted["metric"],"relative_index")
            self.assertIsNone(converted["observations"][2]["value"])
            self.assertEqual(converted["observations"][3]["value"],0)
            page.locator("#multi-summary").click()
            page.locator("#multi-start").click()
            expect(page.locator("#multi-a svg")).to_be_visible()
            expect(page.locator("#multi-a svg #bo-multi-a-hair-tone")).to_have_count(1)
            expect(page.locator("#multi-b svg #bo-multi-b-face-clip")).to_have_count(1)
            self.assertTrue(page.evaluate("""() => {
                const nodes = Array.from(document.querySelectorAll('svg defs [id]'));
                return new Set(nodes.map(n => n.id)).size === nodes.length;
            }"""))
            self.assertNotEqual(page.locator("#multi-a svg").screenshot(), page.locator("#multi-b svg").screenshot())
            for _ in range(12):
                page.locator("#multi-choice-a").click()
            expect(page.locator("#multi-pair")).to_be_hidden()
            expect(page.locator("#multi-results")).to_contain_text("有効回答 12")
            expect(page.locator("#multi-results")).to_contain_text("流行データ未評価")
            expect(page.locator("#multi-results article")).to_have_count(9)
            expect(page.locator("#multi-results svg radialGradient")).to_have_count(9)
            self.assertTrue(page.evaluate("""() => {
                const nodes = Array.from(document.querySelectorAll('svg defs [id]'));
                return new Set(nodes.map(n => n.id)).size === nodes.length;
            }"""))
            obs={"schemaVersion":1,"metric":"sample_share","month":"2026-01","scope":"synthetic fixture","provenance":"synthetic fixture","mappingNote":"synthetic mapping","total":100,"counts":[{"id":f"b{b}-l{l}","count":20} for b in [0,35,75] for l in [15,35,60]]}
            page.locator("#multi-evidence").set_input_files({"name":"synthetic-evidence.json","mimeType":"application/json","buffer":json.dumps(obs).encode()})
            expect(page.locator("#multi-results")).to_contain_text("パレート候補")
            page.locator("#multi-evidence-clear").click()
            expect(page.locator("#multi-results")).to_contain_text("流行データ未評価")
            page.locator("#multi-reset").click()
            expect(page.locator("#multi-results")).to_be_empty()
            self.assertEqual(errors, [])
            self.assertEqual(external, [])
        finally:
            page.close()

    def test_file_open_and_narrow_view(self):
        page = self.browser.new_page(viewport={"width": 390, "height": 844})
        try:
            page.goto((ROOT / "app/index.html").as_uri())
            expect(page.locator("#face svg")).to_be_visible()
            expect(page.locator("#faceWidth-number")).to_have_value("100")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 391)
        finally:
            page.close()

if __name__ == "__main__":
    unittest.main()
