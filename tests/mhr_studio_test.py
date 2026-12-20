"""Issue #58 step 3: local MHR studio server and page (synthetic state only).

Usage: python tests/mhr_studio_test.py --assets MHR_ASSETS_DIR

Starts tools/mhr_studio/server.py in-process on 127.0.0.1 with a small
calibration in a temporary cache, then checks:
- the local-only guards (Host, token, Origin, content type, LOD0 off);
- a named control reaches its target and holds the others;
- profile save/load round trip and refusal of a foreign model digest;
- LOD1 GLB export;
- the page in Chromium: loads, a slider edit solves, a profile downloads,
  no page errors and no request outside the server's origin.
Nothing is written outside temporary directories.
"""
import argparse
import http.client
import io
import json
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "mhr_studio"))
import server as studio  # noqa: E402


def request(port, method, path, token=None, body=None, host=None, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
    h = {"Host": host or f"127.0.0.1:{port}"}
    if token:
        h["X-Studio-Token"] = token
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    conn.request(method, path, body=data, headers=h)
    res = conn.getresponse()
    out = res.status, res.read(), dict(res.getheaders())
    conn.close()
    return out


def emit(kind, payload):
    print("STUDIO_TEST " + json.dumps({"kind": kind, **payload}, sort_keys=True))


def http_checks(port, token, engine):
    # guards
    assert request(port, "GET", "/api/meta")[0] == 403
    assert request(port, "GET", "/api/meta", token="wrong")[0] == 403
    assert request(port, "GET", "/api/meta", token=token, host="evil.example:80")[0] == 403
    assert request(port, "GET", "/", host=f"rebind.example:{port}")[0] == 403
    assert request(port, "POST", "/api/reset", token=token, body={}, headers={"Origin": "http://evil.example"})[0] == 403
    assert request(port, "POST", "/api/reset", token=token, body={}, headers={"Content-Type": "text/plain"})[0] == 415
    assert request(port, "GET", "/vendor/three/../../server.py")[0] == 404
    code, body, headers = request(port, "GET", "/")
    assert code == 200 and token.encode() in body
    assert "connect-src 'self'" in headers["Content-Security-Policy"]
    code, body, _ = request(port, "GET", "/api/export.glb?lod=0", token=token)
    assert code == 400, "LOD0 must be off without --lod0"
    emit("guards", {"passed": 8})

    meta = json.loads(request(port, "GET", "/api/meta", token=token)[1])
    faces = np.frombuffer(request(port, "GET", "/api/topology", token=token)[1], "<u4")
    verts = np.frombuffer(request(port, "GET", "/api/vertices", token=token)[1], "<f4")
    assert len(verts) == 3 * meta["vertices"] and faces.max() < meta["vertices"]

    # named control: +3 cm waist from the mean, others held
    start = json.loads(request(port, "GET", "/api/status", token=token)[1])["measurements"]
    goal = start["waistGirth"] + 0.03
    code, body, _ = request(port, "POST", "/api/solve", token=token, body={"targets": {"waistGirth": goal}})
    assert code == 200, body
    state = json.loads(body)
    m = state["measurements"]
    drift = max(abs(m[k] - start[k]) for k in studio.mm.CONTROLLED if k != "waistGirth")
    err = abs(m["waistGirth"] - goal)
    emit("solve", {"control": "waistGirth", "deltaMm": 30, "targetErrMm": 1000 * err, "otherDriftMaxMm": 1000 * drift,
                   "steps": state["solve"]["steps"]})
    assert err < 0.002 and drift < 0.003, (err, drift)
    assert request(port, "POST", "/api/solve", token=token, body={"targets": {"beauty": 1}})[0] == 400

    # head and neck, then profile round trip
    head = [0.0] * 20
    head[0], head[3] = 1.5, -1.0
    assert request(port, "POST", "/api/state", token=token, body={"head": head, "neck": 0.2})[0] == 200
    assert request(port, "POST", "/api/state", token=token, body={"head": [9.0] * 20})[0] == 400
    profile = json.loads(request(port, "GET", "/api/profile", token=token)[1])
    before = np.frombuffer(request(port, "GET", "/api/vertices", token=token)[1], "<f4").copy()
    assert request(port, "POST", "/api/reset", token=token, body={})[0] == 200
    assert request(port, "POST", "/api/profile", token=token, body=profile)[0] == 200
    after = np.frombuffer(request(port, "GET", "/api/vertices", token=token)[1], "<f4")
    assert np.array_equal(before, after)
    foreign = dict(profile, model=dict(profile["model"], lod1Sha256="0" * 64))
    assert request(port, "POST", "/api/profile", token=token, body=foreign)[0] == 400
    emit("profile", {"roundTripExact": True, "foreignDigestRefused": True, "keys": sorted(profile)})

    # export
    import trimesh
    code, glb, _ = request(port, "GET", "/api/export.glb?lod=1", token=token)
    assert code == 200
    mesh = trimesh.load(io.BytesIO(glb), file_type="glb", force="mesh", process=False)
    assert len(mesh.vertices) == meta["vertices"], len(mesh.vertices)
    emit("export", {"lod": 1, "bytes": len(glb), "vertices": len(mesh.vertices)})
    assert request(port, "POST", "/api/reset", token=token, body={})[0] == 200


def browser_checks(port):
    from playwright.sync_api import expect, sync_playwright
    base = f"http://127.0.0.1:{port}"
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--enable-unsafe-swiftshader", "--use-gl=angle", "--use-angle=swiftshader"])
        page = browser.new_page()
        errors, external = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("request", lambda r: external.append(r.url) if not r.url.startswith((base + "/", "blob:", "data:")) else None)
        page.goto(base + "/")
        expect(page.locator("#status")).to_contain_text("準備完了", timeout=60000)
        stature = page.get_by_role("spinbutton", name="身長 [cm]", exact=True)
        value = float(stature.input_value())
        stature.fill(f"{value + 4:.1f}")
        stature.dispatch_event("change")
        expect(page.locator("#status")).to_contain_text("身長を変更", timeout=60000)
        reached = float(stature.input_value())
        assert abs(reached - (value + 4)) < 0.2, (value, reached)
        with page.expect_download() as info:
            page.click("#profile-save")
        saved = json.loads(Path(info.value.path()).read_text())
        assert saved["format"] == studio.PROFILE_FORMAT
        assert page.locator("#export-lod0").is_hidden()
        assert not errors, errors
        assert not external, external
        emit("browser", {"statureCm": [value, reached], "profileDownloaded": True, "externalRequests": 0})
        browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--calibration-samples", type=int, default=64)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run(["bash", str(ROOT / "tools/stage_three.sh"), str(tmp / "site")], check=True)
        engine = studio.Engine(args.assets, tmp / "cache", args.calibration_samples)
        assert list((tmp / "cache").glob("mhr-calibration-*.npz")), "calibration cache missing"
        server, token = studio.build_server(engine, tmp / "site" / "vendor" / "three", port=0)
        assert server.server_address[0] == "127.0.0.1"
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            http_checks(port, token, engine)
            browser_checks(port)
        finally:
            server.shutdown()
            server.server_close()
        # second start reuses the cache
        logs = []
        studio.Engine(args.assets, tmp / "cache", args.calibration_samples, log=logs.append)
        assert any("loaded" in line for line in logs), logs
        emit("cache", {"reused": True})


if __name__ == "__main__":
    main()
