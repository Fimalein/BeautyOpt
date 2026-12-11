import os
import pathlib
import unittest
from playwright.sync_api import sync_playwright, expect

ROOT = pathlib.Path(__file__).resolve().parents[1]

class RenderAuditTest(unittest.TestCase):
    def test_gallery_and_screenshot(self):
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            errors, requests = [], []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda req: requests.append(req.url) if not req.url.startswith(("file:","blob:")) else None)
            page.goto((ROOT / "app/render-audit.html").as_uri())
            expect(page.locator("#audit-grid article")).to_have_count(35)
            expect(page.locator("#audit-grid svg")).to_have_count(70)
            expect(page.locator("#audit-status")).to_contain_text("構造チェック不合格 0")
            self.assertTrue(page.evaluate("""() => {
                const ids = [...document.querySelectorAll('svg [id]')].map(n=>n.id);
                return ids.length === new Set(ids).size && [...document.querySelectorAll('svg')].every(s=>s.getBoundingClientRect().width>0 && s.getBoundingClientRect().height>0);
            }"""))
            destination = os.environ.get("RENDER_AUDIT_OUT")
            if destination:
                out = pathlib.Path(destination)
                out.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(out / "render-audit.png"), full_page=True, animations="disabled")
            # Equal viewport and image dimensions, check rendered pixels at identical position.
            # Reuse the same DOM slot so background, layout and antialias alignment agree.
            comparison = page.evaluate("""async () => {
                const rows = RenderAudit.fixtures(FaceModel,HairStyle,MakeupStyle);
                async function pixels(svg) {
                    const url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));
                    try {
                        const img=new Image();
                        img.src=url; await img.decode();
                        const canvas=document.createElement('canvas');
                        canvas.width=320;canvas.height=320;
                        const ctx=canvas.getContext('2d');
                        ctx.fillStyle='#fff';ctx.fillRect(0,0,320,320);ctx.drawImage(img,0,0,320,320);
                        return ctx.getImageData(0,0,320,320).data;
                    } finally {URL.revokeObjectURL(url);}
                }
                const results=[];
                for(const row of rows){
                    const one=await pixels(RenderAudit.render(row,'v1',FaceModel,HairStyle,MakeupStyle,BeautyRenderer));
                    const two=await pixels(RenderAudit.render(row,'v2',FaceModel,HairStyle,MakeupStyle,BeautyRenderer));
                    let changed=0;
                    for(let i=0;i<one.length;i+=4)if(one[i]!==two[i]||one[i+1]!==two[i+1]||one[i+2]!==two[i+2])changed++;
                    results.push({id:row.id,changed});
                }
                return results;
            }""")
            for r in comparison:
                if r["id"].endswith("-bare"):
                    self.assertEqual(r["changed"],0,r["id"])
                else:
                    self.assertGreater(r["changed"],0,r["id"])
            print("AUDIT_PIXEL_COUNTS",comparison)
            if destination:
                import json
                (out / "pixel-counts.json").write_text(json.dumps(comparison,indent=2),encoding="utf-8")
            page.locator("#audit-filter").select_option("narrow-long")
            expect(page.locator("#audit-grid article")).to_have_count(7)
            page.set_viewport_size({"width":390,"height":844})
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"),391)
            self.assertEqual(errors,[])
            self.assertEqual(requests,[])
            browser.close()

if __name__ == "__main__":
    unittest.main()
