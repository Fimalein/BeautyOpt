"""BeautyOpt MHR studio: a local-only body and face shape editor (Issue #58 step 3).

Usage:
  bash tools/stage_three.sh DIR            # once: pinned Three.js runtime into DIR/vendor/three
  python tools/mhr_studio/server.py --assets MHR_ASSETS_DIR --three DIR [--port 8890] [--lod0]

MHR_ASSETS_DIR holds the converted MHR v1.2.2 release assets (rig.npz,
lod1.npz; lod0.npz only with --lod0), as documented in
docs/m13-body-models.md. The server binds to 127.0.0.1 only and makes no
outbound requests. Profiles and GLB exports go to the browser as
downloads; the server writes only the calibration cache (MHR-derived
regression coefficients, no user data) under --cache.

Security model (single local user):
- listens on 127.0.0.1; requests whose Host is not 127.0.0.1:PORT or
  localhost:PORT are refused (DNS-rebinding guard);
- every /api request needs the per-launch token from the served page in
  the X-Studio-Token header (a cross-site page cannot read or send it);
- POST bodies must be JSON and, when an Origin header is present, it must
  be this server's origin;
- the page is served with a strict Content-Security-Policy (self only).

Body controls are the seven named measurements of docs/m14-named-controls.md.
Moving one solves for the other six to stay fixed. Face controls are the ten
named face measurements of docs/m14-face-controls.md, solved through the 20
MHR head identity coefficients. In the default "natural" mode the other face
measurements follow the learned correlations; in "hold" mode they stay fixed.
The raw head coefficients and the neck length scale are also editable.
Nothing here scores or ranks appearance.
"""
import argparse
import base64
import hashlib
import hmac
import http.server
import json
import secrets
import sys
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import mhr_face as mf  # noqa: E402
import mhr_measure as mm  # noqa: E402

PROFILE_FORMAT = "beautyopt.mhr-profile"
PROFILE_VERSION = 1
CALIBRATION_VERSION = 2
HEAD_DIMS = 20
HEAD_LIMIT = 3.0  # MHR README: identity typical range -3..+3
SOLVE_STEPS = 4
SOLVE_TOL = 0.0005  # metres
LABELS = {
    "stature": "身長", "crotchHeight": "股の高さ", "hipGirth": "ヒップ周り（股関節の高さ）",
    "waistGirth": "ウエスト周り（背骨関節 c_spine2 の高さ）", "chestGirth": "胸周り（脇の下 2 cm 下）",
    "shoulderWidth": "肩幅（肩関節の中心間）", "armLength": "腕の長さ（肩〜手首の関節）",
}
STATIC = {"/studio.js": ("studio.js", "text/javascript"), "/studio.css": ("studio.css", "text/css")}
VENDOR_TYPES = {".js": "text/javascript", "": "text/plain"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


class StudioError(ValueError):
    """A request the studio refuses; the message is shown to the user."""


class Engine:
    def __init__(self, assets, cache_dir, calibration_samples=160, seed=20261220, allow_lod0=False, log=print,
                 face_samples=120):
        self.assets = Path(assets)
        self.allow_lod0 = allow_lod0
        self.lock = threading.Lock()
        log("Loading MHR LOD1 ...")
        self.rig = mm.Rig(self.assets)
        self.model = {"mhr": "v1.2.2", "lod1Sha256": sha256(self.assets / "lod1.npz"),
                      "rigSha256": sha256(self.assets / "rig.npz")}
        self._calibrate(Path(cache_dir), calibration_samples, face_samples, seed, log)
        self.lod0 = None
        self.reset()

    # calibration: linear map from the normalised body vector to the measurements
    def _calibrate(self, cache_dir, n, n_face, seed, log):
        key = hashlib.sha256(json.dumps([CALIBRATION_VERSION, self.model, n, n_face, seed, mm.SCALES, mm.MEASURES,
                                         mf.FACE_MEASURES, mf.LANDMARKS]).encode()).hexdigest()[:16]
        path = cache_dir / f"mhr-calibration-{key}.npz"
        if path.exists():
            data = np.load(path)
            coef, m, face_coef, fm = data["coef"], data["measurements"], data["face_coef"], data["face_measurements"]
            log(f"Calibration loaded from {path}")
        else:
            log(f"Calibrating named controls on {n} synthetic MHR bodies and {n_face} heads (one-off; cached) ...")
            rng = np.random.default_rng(seed)
            z = mm.sample(rng, n)
            m, ok = mm.measure_batch(self.rig, z)
            z, m = z[ok], m[ok]
            coef, *_ = np.linalg.lstsq(np.hstack([np.ones((len(z), 1)), z]), m, rcond=None)
            h = rng.standard_normal((n_face, HEAD_DIMS))
            fm = []
            for start in range(0, n_face, 32):
                batch = h[start:start + 32]
                verts = self.rig.forward(np.zeros((len(batch), 20 + len(mm.SCALES))), batch)[0]
                fm += [[mf.measure_face(v, self.rig.faces)[k] for k in mf.FACE_MEASURES] for v in verts]
            fm = np.array(fm)
            face_coef, *_ = np.linalg.lstsq(np.hstack([np.ones((n_face, 1)), h]), fm, rcond=None)
            cache_dir.mkdir(parents=True, exist_ok=True)
            np.savez(path, coef=coef, measurements=m, face_coef=face_coef, face_measurements=fm)
            log(f"Calibration cached at {path}")
        self.face_A = face_coef[1:]  # (20, 10): d face measurement / d head coefficient
        self.face_ranges = {k: [float(fm[:, i].min()), float(fm[:, i].max())] for i, k in enumerate(mf.FACE_MEASURES)}
        ctrl = [mm.MEASURES.index(k) for k in mm.CONTROLLED]
        A = coef[1:, ctrl]
        self.pinv = A @ np.linalg.inv(A.T @ A)
        self.ranges = {k: [float(m[:, i].min()), float(m[:, i].max())] for k, i in zip(mm.CONTROLLED, ctrl)}

    def reset(self):
        with self.lock:
            self._apply(np.zeros(20 + len(mm.SCALES)), np.zeros(HEAD_DIMS), 0.0)

    def _apply(self, z, head, neck):
        v, j = self.rig.forward(z[None], head[None], neck)
        try:
            m = mm.measure(self.rig, v[0], j[0])
            m.update(mf.measure_face(v[0], self.rig.faces))
        except AssertionError as e:
            raise StudioError(f"この形状では計測できない（{e}）。元の状態のまま。") from e
        self.z, self.head, self.neck, self.vertices, self.measured = z, head, float(neck), v[0], m

    def _vector(self, m):
        return np.array([m[k] for k in mm.CONTROLLED])

    def status(self, solve=None):
        identity = self.z[:20]
        return {
            "measurements": {k: self.measured[k] for k in mm.MEASURES + mf.FACE_MEASURES},
            "valid": self.measured["valid"],
            "distance": {"identityNorm": float(np.linalg.norm(identity)), "maxAbsIdentity": float(np.abs(identity).max()),
                         "maxAbsHead": float(np.abs(self.head).max()),
                         "scalesAtLimit": [s for s, x in zip(mm.SCALES, self.z[20:]) if abs(x) >= 0.999]},
            "state": {"body": self.z.tolist(), "head": self.head.tolist(), "neck": self.neck},
            "solve": solve,
        }

    def solve(self, targets):
        unknown = set(targets) - set(mm.CONTROLLED)
        if unknown:
            raise StudioError(f"未知の計測名: {sorted(unknown)}")
        with self.lock:
            goal = self._vector(self.measured)
            for k, value in targets.items():
                value = float(value)
                if not np.isfinite(value) or not 0.05 <= value <= 3.0:
                    raise StudioError(f"{k} の値が範囲外（メートル単位）")
                goal[mm.CONTROLLED.index(k)] = value
            return self.status(self._solve_body(goal))

    def _solve_body(self, goal):
        """Measured solve of the body vector towards goal (7 body measurements). Lock held."""
        start = (self.z, self.head, self.neck, self.vertices, self.measured)
        best, steps = None, 0
        z = self.z.copy()
        for steps in range(1, SOLVE_STEPS + 1):
            z = z - self.pinv @ (self._vector(self.measured) - goal)
            z[20:] = np.clip(z[20:], -1.0, 1.0)
            try:
                self._apply(z, self.head, self.neck)
            except StudioError:
                break
            err = float(np.abs(self._vector(self.measured) - goal).max())
            if best is None or err < best[0]:
                best = (err, self.z, self.head, self.neck, self.vertices, self.measured)
            if err < SOLVE_TOL:
                break
        if best is None:
            self.z, self.head, self.neck, self.vertices, self.measured = start
            raise StudioError("この目標値では計測できる形状にならなかった。元の状態のまま。")
        err, self.z, self.head, self.neck, self.vertices, self.measured = best
        return {"steps": steps, "maxErrMm": 1000 * err}

    def solve_face(self, targets, hold=False):
        """Face measurements via the 20 head coefficients. hold=False (natural): only the
        given measurements are constrained and the others follow the learned
        correlations. hold=True: the other face measurements are kept fixed."""
        unknown = set(targets) - set(mf.FACE_MEASURES)
        if unknown or not targets:
            raise StudioError(f"顔の計測名が不正: {sorted(unknown) or '空'}")
        with self.lock:
            names = list(mf.FACE_MEASURES) if hold else [k for k in mf.FACE_MEASURES if k in targets]
            idx = [mf.FACE_MEASURES.index(k) for k in names]
            goal = np.array([self.measured[k] for k in names])
            for k, value in targets.items():
                value = float(value)
                if not np.isfinite(value) or not 0.001 <= value <= 0.5:
                    raise StudioError(f"{k} の値が範囲外（メートル単位）")
                goal[names.index(k)] = value
            A = self.face_A[:, idx]
            pinv = A @ np.linalg.inv(A.T @ A)
            body_goal = self._vector(self.measured)
            start = (self.z, self.head, self.neck, self.vertices, self.measured)
            best, steps, h = None, 0, self.head.copy()
            for steps in range(1, SOLVE_STEPS + 1):
                h = np.clip(h - pinv @ (np.array([self.measured[k] for k in names]) - goal), -HEAD_LIMIT, HEAD_LIMIT)
                try:
                    self._apply(self.z, h, self.neck)
                except StudioError:
                    break
                err = float(np.abs(np.array([self.measured[k] for k in names]) - goal).max())
                if best is None or err < best[0]:
                    best = (err, self.z, self.head, self.neck, self.vertices, self.measured)
                if err < SOLVE_TOL / 5:
                    break
            if best is None:
                self.z, self.head, self.neck, self.vertices, self.measured = start
                raise StudioError("この目標値では計測できる形状にならなかった。元の状態のまま。")
            err, self.z, self.head, self.neck, self.vertices, self.measured = best
            # head shape also moves the top of the head (stature) and the chin: restore the body measurements
            try:
                body = self._solve_body(body_goal)
            except StudioError:
                body = {"maxErrMm": None}
            face_err = float(np.abs(np.array([self.measured[k] for k in names]) - goal).max())
            clipped = bool((np.abs(self.head) >= HEAD_LIMIT - 1e-9).any())
            return self.status({"steps": steps, "maxErrMm": 1000 * face_err, "mode": "hold" if hold else "natural",
                                "headAtLimit": clipped, "bodyRestoreMaxErrMm": body["maxErrMm"]})

    def set_state(self, body=None, head=None, neck=None):
        with self.lock:
            z = self.z if body is None else self._array(body, 20 + len(mm.SCALES), "body")
            h = self.head if head is None else self._array(head, HEAD_DIMS, "head")
            n = self.neck if neck is None else float(neck)
            if (np.abs(z[20:]) > 1.0).any():
                raise StudioError("スケールは上流の上下限（正規化 ±1）の内側のみ")
            if (np.abs(h) > HEAD_LIMIT).any():
                raise StudioError(f"頭部成分は ±{HEAD_LIMIT} の内側のみ")
            if not np.isfinite(n) or abs(n) > self.rig.neck_limit + 1e-6:
                raise StudioError(f"首の長さは ±{self.rig.neck_limit:.2f} の内側のみ")
            self._apply(z, h, n)
            return self.status()

    @staticmethod
    def _array(values, n, name):
        a = np.asarray(values, dtype=float)
        if a.shape != (n,) or not np.isfinite(a).all():
            raise StudioError(f"{name} は有限な数値 {n} 個")
        return a

    def profile(self):
        with self.lock:
            return {"format": PROFILE_FORMAT, "version": PROFILE_VERSION, "model": self.model,
                    "bodyLayout": {"identity": 20, "scales": list(mm.SCALES), "scaleNormalisation": "value / upstream limit"},
                    "body": self.z.tolist(), "head": self.head.tolist(), "neck": self.neck,
                    "measurementsM": {k: self.measured[k] for k in mm.CONTROLLED + mf.FACE_MEASURES}}

    def load_profile(self, p):
        if not isinstance(p, dict) or p.get("format") != PROFILE_FORMAT:
            raise StudioError("BeautyOpt の MHR プロファイルではない")
        if p.get("version") != PROFILE_VERSION:
            raise StudioError(f"未対応のプロファイル版: {p.get('version')}")
        if p.get("model") != self.model:
            raise StudioError("別のモデル（MHR 資産の digest が違う）で作られたプロファイル")
        if (p.get("bodyLayout") or {}).get("scales") != list(mm.SCALES):
            raise StudioError("体型パラメータの並びが違うプロファイル")
        return self.set_state(p.get("body"), p.get("head"), p.get("neck"))

    def export_glb(self, lod):
        import trimesh
        with self.lock:
            if lod == 1:
                v, faces = self.vertices, self.rig.faces
            elif lod == 0:
                if not self.allow_lod0:
                    raise StudioError("LOD0 の書き出しは --lod0 で起動したときだけ（約 5.6 GB のメモリを使う）")
                if self.lod0 is None:
                    self.lod0 = mm.Rig(self.assets, lod=0)
                v = self.lod0.forward(self.z[None], self.head[None], self.neck)[0][0]
                faces = self.lod0.faces
            else:
                raise StudioError("lod は 0 か 1")
        mesh = trimesh.Trimesh(vertices=v.astype(np.float32), faces=faces, process=False)
        return trimesh.exchange.gltf.export_glb(mesh)

    def meta(self):
        return {
            "controls": [{"name": k, "label": LABELS[k], "range": self.ranges[k]} for k in mm.CONTROLLED],
            "faceControls": [{"name": k, "label": mf.LABELS[k], "range": self.face_ranges[k]} for k in mf.FACE_MEASURES],
            "headDims": HEAD_DIMS, "headLimit": HEAD_LIMIT, "neckLimit": self.rig.neck_limit,
            "model": self.model, "lod0": self.allow_lod0, "vertices": int(self.vertices.shape[0]),
            "profileFormat": PROFILE_FORMAT, "profileVersion": PROFILE_VERSION,
        }


def make_handler(engine, token, three_dir, csp, index_html):
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "BeautyOptStudio"
        sys_version = ""

        def log_message(self, fmt, *args):  # no request logging: paths only, but keep the console quiet
            pass

        def _host_ok(self):
            port = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port}", f"localhost:{port}")

        def _send(self, code, body, ctype, extra=None):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Cache-Control", "no-store")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, code, obj):
            self._send(code, json.dumps(obj).encode(), "application/json")

        def _guard_api(self):
            if not hmac.compare_digest(self.headers.get("X-Studio-Token", ""), token):
                self._json(403, {"error": "token"})
                return False
            return True

        def do_GET(self):
            if not self._host_ok():
                return self._send(403, b"host", "text/plain")
            url = urlsplit(self.path)
            path = url.path
            if path in ("/", "/index.html"):
                return self._send(200, index_html, "text/html; charset=utf-8", {"Content-Security-Policy": csp})
            if path in STATIC:
                name, ctype = STATIC[path]
                return self._send(200, (HERE / "static" / name).read_bytes(), ctype)
            if path.startswith("/vendor/three/"):
                target = (three_dir / path[len("/vendor/three/"):]).resolve()
                if three_dir in target.parents and target.is_file():
                    return self._send(200, target.read_bytes(), VENDOR_TYPES.get(target.suffix, "application/octet-stream"))
                return self._send(404, b"not found", "text/plain")
            if not path.startswith("/api/"):
                return self._send(404, b"not found", "text/plain")
            if not self._guard_api():
                return None
            try:
                if path == "/api/meta":
                    return self._json(200, engine.meta())
                if path == "/api/status":
                    with engine.lock:
                        return self._json(200, engine.status())
                if path == "/api/topology":
                    return self._send(200, engine.rig.faces.astype("<u4").tobytes(), "application/octet-stream")
                if path == "/api/vertices":
                    with engine.lock:
                        body = engine.vertices.astype("<f4").tobytes()
                    return self._send(200, body, "application/octet-stream")
                if path == "/api/profile":
                    return self._send(200, json.dumps(engine.profile(), indent=1).encode(), "application/json",
                                      {"Content-Disposition": 'attachment; filename="mhr-profile.json"'})
                if path == "/api/export.glb":
                    lod = int(parse_qs(url.query).get("lod", ["1"])[0])
                    return self._send(200, engine.export_glb(lod), "model/gltf-binary",
                                      {"Content-Disposition": f'attachment; filename="mhr-lod{lod}.glb"'})
            except (StudioError, ValueError) as e:
                return self._json(400, {"error": str(e)})
            return self._json(404, {"error": "not found"})

        def do_POST(self):
            if not self._host_ok():
                return self._send(403, b"host", "text/plain")
            origin = self.headers.get("Origin")
            if origin is not None and origin != f"http://{self.headers.get('Host')}":
                return self._json(403, {"error": "origin"})
            if not self._guard_api():
                return None
            if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
                return self._json(415, {"error": "JSON only"})
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1 << 20:
                return self._json(413, {"error": "size"})
            try:
                data = json.loads(self.rfile.read(length))
                path = urlsplit(self.path).path
                if path == "/api/solve":
                    return self._json(200, engine.solve(data.get("targets") or {}))
                if path == "/api/solve-face":
                    return self._json(200, engine.solve_face(data.get("targets") or {}, bool(data.get("hold"))))
                if path == "/api/state":
                    return self._json(200, engine.set_state(data.get("body"), data.get("head"), data.get("neck")))
                if path == "/api/reset":
                    engine.reset()
                    with engine.lock:
                        return self._json(200, engine.status())
                if path == "/api/profile":
                    return self._json(200, engine.load_profile(data))
            except (StudioError, ValueError, TypeError, AttributeError) as e:
                return self._json(400, {"error": str(e)})
            return self._json(404, {"error": "not found"})

    return Handler


IMPORTMAP = '{"imports":{"three":"./vendor/three/build/three.module.js","three/addons/":"./vendor/three/examples/jsm/"}}'


def build_server(engine, three_dir, port=8890):
    three_dir = Path(three_dir).resolve()
    if not (three_dir / "build" / "three.module.js").is_file():
        raise SystemExit(f"{three_dir} has no build/three.module.js; run: bash tools/stage_three.sh DIR and pass DIR/vendor/three")
    token = secrets.token_urlsafe(32)
    digest = base64.b64encode(hashlib.sha256(IMPORTMAP.encode()).digest()).decode()
    csp = ("default-src 'none'; script-src 'self' 'sha256-" + digest + "'; style-src 'self'; "
           "img-src 'self' blob: data:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; "
           "frame-ancestors 'none'")
    index = (HERE / "static" / "index.html").read_text(encoding="utf-8")
    index = index.replace("__STUDIO_TOKEN__", token).replace("__IMPORTMAP__", IMPORTMAP)
    handler = make_handler(engine, token, three_dir, csp, index.encode("utf-8"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), handler)
    server.daemon_threads = True
    return server, token


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--assets", type=Path, required=True, help="converted MHR v1.2.2 assets (rig.npz, lod1.npz)")
    parser.add_argument("--three", type=Path, required=True, help="DIR passed to tools/stage_three.sh, or DIR/vendor/three")
    parser.add_argument("--port", type=int, default=8890)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache" / "beautyopt" / "mhr-studio")
    parser.add_argument("--calibration-samples", type=int, default=160)
    parser.add_argument("--lod0", action="store_true", help="allow LOD0 GLB export (about 5.6 GB RAM, loaded on first export)")
    args = parser.parse_args()
    three = args.three if (args.three / "build").is_dir() else args.three / "vendor" / "three"
    engine = Engine(args.assets, args.cache, args.calibration_samples, allow_lod0=args.lod0)
    server, _ = build_server(engine, three, args.port)
    print(f"BeautyOpt MHR studio: http://127.0.0.1:{server.server_address[1]}/ (local only; Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
