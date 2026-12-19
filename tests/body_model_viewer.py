"""Load synthetic body-model GLBs in the BeautyOpt Three.js viewer (Issue #56).

Usage: python tests/body_model_viewer.py NAME=PATH.glb [NAME=PATH.glb ...]

The GLBs come from tests/body_model_probe.py and contain only synthetic
neutral meshes. The page is served from a temporary directory on
127.0.0.1; any request outside that origin fails the test.
"""
import functools
import http.server
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main(specs):
    glbs = []
    for spec in specs:
        name, _, path = spec.partition("=")
        assert name and path, f"expected NAME=PATH, got {spec!r}"
        glbs.append((name, Path(path)))
    assert glbs, "no GLB given"
    with tempfile.TemporaryDirectory() as tmp:
        site = Path(tmp)
        for file in ("viewer3d.html", "viewer3d.js", "glb-local.js", "morph-controls.js"):
            (site / file).write_bytes((ROOT / "app" / file).read_bytes())
        subprocess.run(["bash", str(ROOT / "tools/stage_three.sh"), str(site)], check=True)
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=tmp)
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(args=["--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
                page = browser.new_page()
                errors, external = [], []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("request", lambda r: external.append(r.url)
                        if not r.url.startswith((base + "/", "blob:", "data:")) else None)
                page.goto(base + "/viewer3d.html")
                expect(page.locator("#viewer-status")).to_contain_text("合成サンプル", timeout=15000)
                for name, path in glbs:
                    page.locator("#local-file").set_input_files(str(path))
                    expect(page.locator("#viewer-status")).to_contain_text("ローカルGLB", timeout=60000)
                    print(f"BODY_VIEWER {name}: {path.stat().st_size} bytes loaded in pinned viewer")
                    page.click("#clear")
                    expect(page.locator("#viewer-status")).to_have_text("モデル未選択")
                assert not errors, errors
                assert not external, external
                browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main(sys.argv[1:])
