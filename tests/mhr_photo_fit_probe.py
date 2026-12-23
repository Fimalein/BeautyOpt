"""Does fitting MHR to photo landmarks beat the mean face? (Issue #58 step 4, go/no-go)

Synthetic only: random MHR heads are rendered as untextured clay, a real
detector (MediaPipe Face Landmarker, official float16/1 model) finds the
landmarks, tools/mhr_photo_fit.py fits 20 head coefficients, and the
result is compared with the known truth. No photo of a person is read.

  python tests/mhr_photo_fit_probe.py --assets DIR --model face_landmarker.task

Three disjoint identity sets: `calibration` (where each landmark lies on
the mesh, and how much it moves), `tuning` (one number: sigma inflation)
and `test` (reported). All are drawn N(0,1) clipped to +-3.

Error: RMS distance over front-visible face vertices after rigid
alignment (no scale), in mm. Baselines: the mean face, and the mean face
scaled to the true face width, because one tape measurement alone already
removes part of the error.

The calibration and test images share the renderer and the shape model,
so that result is optimistic. `--external gnm,anny` therefore also
photographs faces of other head models (other mesh, other shape space)
that calibration never saw. Those have no vertex correspondence, so the
error there is the symmetric point-to-plane RMS of
tests/cross_model_fit.py after a rigid alignment without scale. Neither
test shows that real photos work.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "tools")]
import mhr_photo_fit as pf  # noqa: E402
import synthetic_photo as sp  # noqa: E402

SEED = 20261223
SETS = {"calibration": 24, "tuning": 8, "test": 24}
EXTERNAL = 16
SIZE = 640
YAWS = (0.0, -25.0, 25.0)
INFLATIONS = (1.0, 2.0, 4.0, 8.0, 16.0)
ASSUMED_DISTANCE = 1.5
_detector = None


def emit(kind, **row):
    print("RESULT", json.dumps({"kind": kind, **row}, sort_keys=True), flush=True)


def detector(model):
    global _detector
    if _detector is None:
        from mediapipe.tasks import python as tasks
        from mediapipe.tasks.python import vision
        _detector = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
            base_options=tasks.BaseOptions(model_asset_path=str(model)), num_faces=1))
    return _detector


def photograph(job):
    """Render one view and detect. Returns detected pixels and, for every
    landmark, the mesh triangle under it (-1 off the head)."""
    import mediapipe as mp
    v, faces, centre, cam, model = job
    rot = sp.rotation(*cam["angles"])
    img, tri_id, bary, _ = sp.shoot(v, faces, centre, rot, cam["distance"], cam["focal"], SIZE, cam["light"], cam["offset"])
    found = detector(model).detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(img))).face_landmarks
    if len(found) != 1:
        return None
    uv = np.array([[q.x * SIZE, q.y * SIZE] for q in found[0][:pf.N_LANDMARKS]])
    # MediaPipe x*width is measured from the left image edge; pixel centres are at +0.5.
    uv -= 0.5
    ij = np.clip(np.rint(uv).astype(int), 0, SIZE - 1)
    pixel = ij[:, 1] * SIZE + ij[:, 0]
    return uv, tri_id[pixel], bary[pixel]


def camera(rng, yaw, close=False):
    distance = rng.uniform(0.35, 0.45) if close else rng.uniform(1.3, 1.7)
    return {"angles": (yaw + rng.uniform(-5, 5), rng.uniform(-6, 6), rng.uniform(-4, 4)),
            "distance": distance, "focal": distance * rng.uniform(1500, 1900),
            "light": (rng.uniform(-0.6, 0.6), rng.uniform(0.1, 0.7), 0.8),
            "offset": (rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02))}


def calibrate(shots, heads, faces, neutral):
    """Medoid surface point per landmark, and its spread per yaw bin."""
    hits = [[] for _ in range(pf.N_LANDMARKS)]
    for subject, cam, seen in shots:
        uv, tri, bary = seen
        for k in np.flatnonzero(tri >= 0):
            hits[k].append((tri[k], bary[k]))
    tri = np.zeros(pf.N_LANDMARKS, int)
    bary = np.zeros((pf.N_LANDMARKS, 3))
    for k, h in enumerate(hits):
        if not h:
            continue
        t = np.array([q[0] for q in h])
        b = np.array([q[1] for q in h])
        p = np.einsum("lk,lkc->lc", b, neutral[faces[t]])
        best = np.linalg.norm(p[:, None] - p[None], axis=2).sum(1).argmin()
        tri[k], bary[k] = t[best], b[best]
    corr = pf.Correspondence(tri, bary, np.full((len(pf.BINS), pf.N_LANDMARKS), np.inf))
    err = [[] for _ in pf.BINS]
    facing = [[] for _ in pf.BINS]
    for subject, cam, seen in shots:
        rot = sp.rotation(*cam["angles"])
        b = pf.yaw_bin(cam["angles"][0])
        v = heads[subject]
        x = corr.points(v, faces) - cam["centre"]
        p = x @ rot.T + [*cam["offset"], -cam["distance"]]
        e = (pf.project(p, cam["focal"], (SIZE - 1, SIZE - 1)) - seen[0]) * (-p[:, 2:3]) / cam["focal"] * 1000
        n = np.einsum("lk,lkc->lc", bary, sp.vertex_normals(v, faces)[faces[tri]]) @ rot.T
        err[b].append(np.linalg.norm(e, axis=1))
        facing[b].append((n * -p).sum(1) / np.linalg.norm(p, axis=1) / np.linalg.norm(n, axis=1))
    for b in range(len(pf.BINS)):
        sigma = np.median(err[b], axis=0) / 1.1774  # median of a 2D Gaussian radius
        usable = (np.quantile(facing[b], 0.1, axis=0) > 0.25) & (sigma < 6.0) & np.array([len(h) > 0 for h in hits])
        corr.sigma[b] = np.where(usable, sigma, np.inf)
    return corr


def rigid(a, b):
    ma, mb = a.mean(0), b.mean(0)
    u, _, vt = np.linalg.svd((a - ma).T @ (b - mb))
    r = (u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt).T
    return (a - ma) @ r.T + mb


def error_mm(a, b):
    return float(np.sqrt(((rigid(a, b) - b) ** 2).sum(1).mean()) * 1000)


def surface_error_mm(src, src_n, tgt, tgt_n):
    """Rigid point-to-plane alignment (no scale) of two visible face point
    sets in mm, nose tips at the origin; symmetric RMS after alignment."""
    from scipy.spatial import cKDTree
    import cross_model_fit as cm
    r, t, tree = np.eye(3), np.zeros(3), cKDTree(tgt)
    for i in range(31):
        p, pn = src @ r.T + t, src_n @ r.T
        inner = np.flatnonzero(cm.in_window(p, cm.SHRINK_MM))
        inner_t = np.flatnonzero(cm.in_window(tgt, cm.SHRINK_MM))
        a, b = tree.query(p[inner])[1], cKDTree(p).query(tgt[inner_t])[1]
        q = np.concatenate([p[inner], p[b]])
        n = np.concatenate([tgt_n[a], pn[b]])
        res = np.concatenate([((p[inner] - tgt[a]) * tgt_n[a]).sum(1), ((p[b] - tgt[inner_t]) * pn[b]).sum(1)])
        if i == 30:
            return float(np.sqrt((res ** 2).mean()))
        step = np.linalg.lstsq(np.hstack([np.cross(q, n), n]), -res, rcond=None)[0]
        d = pf.rodrigues(step[:3])
        r, t = d @ r, d @ t + step[3:]


def level_width(v, faces, tip):
    """Face width usable on any mesh: widest section 0-35 mm above the nose tip."""
    from mhr_face import FACE_WIDTH_DEPTH, section_width
    return max(section_width(v, faces, v[tip, 1] + h, v[tip, 2] - FACE_WIDTH_DEPTH) for h in np.linspace(0, 0.035, 6))


def external(name, args, rng, pool, corr, x0, xb, neutral, basis, faces, inflation):
    import cross_model_fit as cm
    import head_detail_probe as hd
    import torch
    from mhr_face import LANDMARKS
    model = cm.build_fitters([name], argparse.Namespace(npz=args.gnm_npz, mhr_assets=args.assets))[name]
    spread = 1 / 3 if name == "anny" else 1.0  # sampling conventions of tests/head_detail_probe.py
    tri = np.asarray(model.faces)

    def visible(v, f, tip):
        mm = hd.face_frame(v, tip)
        keep = hd.visible_vertices(mm, f)
        return mm[keep], sp.vertex_normals(mm, f)[keep]

    truth, jobs = [], []
    for _ in range(EXTERNAL):
        c = np.clip(rng.standard_normal(model.dims) * spread, -model.bound, model.bound)
        with torch.no_grad():
            v = model.forward(torch.as_tensor(c)).numpy()
        truth.append(v)
        drawn = tri[(v[:, 1] > v[model.tip, 1] - 0.3)[tri].all(1)]
        for yaw in YAWS:
            centre = v[model.tip] - [0, 0, 0.05]
            jobs.append((v, drawn, centre, {**camera(rng, yaw), "centre": centre}, args.model))
    seen = list(pool.map(photograph, jobs, chunksize=2))
    emit("detection", targets=name, images=len(jobs), found=sum(s is not None for s in seen))
    prn = LANDMARKS["prn"]
    width0 = level_width(neutral, faces, prn)
    grad = np.array([(level_width(neutral + b, faces, prn) - level_width(neutral - b, faces, prn)) / 2 for b in basis])
    rows = {k: [] for k in ("meanFace", "meanFaceScaledToWidth", "front_only", "three_views", "front_only_width", "three_views_width")}
    for s, v in enumerate(truth):
        got = seen[3 * s:3 * s + 3]
        if any(g is None for g in got):
            continue
        goal, w = visible(v, tri, model.tip), level_width(v, tri, model.tip)
        meshes = {"meanFace": neutral, "meanFaceScaledToWidth": neutral * w / width0}
        for key, views, width in (("front_only", 1, None), ("three_views", 3, None), ("front_only_width", 1, w), ("three_views_width", 3, w)):
            r = pf.fit(corr, x0, xb, [g[0] for g in got[:views]], [(SIZE - 1, SIZE - 1)] * views, distance=ASSUMED_DISTANCE,
                       inflation=inflation, measured=None if width is None else np.array([width]), measure_rows=(np.array([width0]), grad[None]))
            meshes[key] = neutral + np.einsum("i,ivc->vc", r["coefficients"], basis)
        for key, mesh in meshes.items():
            rows[key].append(surface_error_mm(*visible(mesh, faces, prn), *goal))
    for key, e in rows.items():
        ref = np.array(rows["meanFaceScaledToWidth" if key.endswith("width") else "meanFace"])
        emit("external", targets=name, variant=key, cases=len(e), meanMm=float(np.mean(e)), maxMm=float(np.max(e)), betterThanBaseline=int((np.array(e) < ref).sum()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--external", default="", help="comma list of gnm, anny")
    parser.add_argument("--gnm-npz", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    import head_detail_probe as hd
    from mhr_face import FACE_MEASURES, LANDMARKS, measure_face
    from mhr_measure import Rig

    rig = Rig(args.assets)
    rng = np.random.default_rng(SEED)
    heads_of = lambda c: rig.forward(np.zeros((len(c), 27)), c)[0]  # noqa: E731
    neutral = heads_of(np.zeros((1, 20)))[0]
    basis = heads_of(np.eye(20)) - neutral
    coeff = {k: np.clip(rng.standard_normal((n, 20)), -3, 3) for k, n in SETS.items()}
    truth = {k: heads_of(c) for k, c in coeff.items()}
    linear = max(np.abs(neutral + np.einsum("i,ivc->vc", c, basis) - v).max() for c, v in zip(coeff["test"], truth["test"]))
    assert linear < 1e-5, f"head identity is not linear: {linear} m"

    faces = rig.faces
    near = neutral[:, 1] > neutral[LANDMARKS["me"], 1] - 0.20
    drawn = faces[near[faces].all(1)]
    centre = lambda v: v[LANDMARKS["prn"]] - [0, 0, 0.05]  # noqa: E731
    jobs, meta = [], []
    for name, vs in truth.items():
        for s, v in enumerate(vs):
            for close in ((False, True) if name == "test" else (False,)):
                for yaw in YAWS:
                    cam = {**camera(rng, yaw, close), "centre": centre(v)}
                    jobs.append((v, drawn, cam["centre"], cam, args.model))
                    meta.append((name, s, close, yaw, cam))
    with ProcessPoolExecutor(args.workers) as pool:
        seen = list(pool.map(photograph, jobs, chunksize=4))
    emit("detection", images=len(jobs), found=sum(s is not None for s in seen))
    shots = {(m[0], m[1], m[2], m[3]): (m[4], s) for m, s in zip(meta, seen) if s is not None}

    corr = calibrate([(k[1], c, s) for k, (c, s) in shots.items() if k[0] == "calibration"], truth["calibration"], drawn, neutral)
    for b, (name, _, _) in enumerate(pf.BINS):
        ok = np.isfinite(corr.sigma[b])
        emit("landmarks", view=name, used=int(ok.sum()), sigmaMmMedian=float(np.median(corr.sigma[b][ok])), sigmaMmP90=float(np.quantile(corr.sigma[b][ok], 0.9)))

    x0, xb = corr.points(neutral, drawn), corr.points(basis, drawn)
    widths = lambda c: measure_face(neutral + np.einsum("i,ivc->vc", c, basis), faces)["faceWidth"]  # noqa: E731
    grad = np.array([(widths(e) - widths(-e)) / 2 for e in np.eye(20)])
    width_rows = (np.array([widths(np.zeros(20))]), grad[None])
    # Rasterise around the nose tip with the gate-4 window (tests/head_detail_probe.py).
    region = np.flatnonzero(hd.visible_vertices(hd.face_frame(neutral, LANDMARKS["prn"]), faces))

    def run(name, s, close, yaws, inflation, use_width=False, exact=False):
        got = [shots.get((name, s, close, y)) for y in yaws]
        if any(g is None for g in got):
            return None
        uv = [g[1][0] for g in got]
        if exact:
            uv = []
            for cam, _ in got:
                p = (corr.points(truth[name][s], drawn) - cam["centre"]) @ sp.rotation(*cam["angles"]).T + [*cam["offset"], -cam["distance"]]
                uv.append(pf.project(p, cam["focal"], (SIZE - 1, SIZE - 1)))
        w = measure_face(truth[name][s], faces)["faceWidth"] if use_width else None
        # Pixel centres are integers here, so the principal point is (SIZE-1)/2 up to the renderer's half pixel.
        return pf.fit(corr, x0, xb, uv, [(SIZE - 1, SIZE - 1)] * len(uv), distance=ASSUMED_DISTANCE,
                      inflation=inflation, measured=None if w is None else np.array([w]), measure_rows=width_rows)

    shape = lambda c: neutral + np.einsum("i,ivc->vc", c, basis)  # noqa: E731
    score = {}
    for inflation in INFLATIONS:
        e = []
        for s in range(SETS["tuning"]):
            r = run("tuning", s, False, YAWS, inflation)
            if r:
                e.append(error_mm(shape(r["coefficients"])[region], truth["tuning"][s][region]))
        score[inflation] = float(np.mean(e))
        emit("tuning", inflation=inflation, meanMm=score[inflation], cases=len(e))
    best = min(score, key=score.get)

    base, scaled = [], []
    for v in truth["test"]:
        k = measure_face(v, faces)["faceWidth"] / width_rows[0][0]
        base.append(error_mm(neutral[region], v[region]))
        scaled.append(error_mm(neutral[region] * k, v[region]))
    emit("baseline", meanFaceMm=float(np.mean(base)), meanFaceScaledToWidthMm=float(np.mean(scaled)), cases=len(base), vertices=len(region))
    variants = {
        "three_views": dict(close=False, yaws=YAWS),
        "three_views_width": dict(close=False, yaws=YAWS, use_width=True),
        "front_only": dict(close=False, yaws=YAWS[:1]),
        "front_only_width": dict(close=False, yaws=YAWS[:1], use_width=True),
        "three_views_from_40cm_assumed_150cm": dict(close=True, yaws=YAWS),
        "three_views_exact_landmarks": dict(close=False, yaws=YAWS, exact=True),
    }
    for name, kw in variants.items():
        rows, ref = [], []
        measured = {k: [] for k in FACE_MEASURES}
        for s in range(SETS["test"]):
            r = run("test", s, inflation=best, **kw)
            if r is None:
                continue
            v, t = shape(r["coefficients"]), truth["test"][s]
            rows.append(error_mm(v[region], t[region]))
            ref.append((scaled if kw.get("use_width") else base)[s])
            a, b, n = (measure_face(q, faces) for q in (v, t, neutral))
            for k in FACE_MEASURES:
                measured[k].append((abs(a[k] - b[k]) * 1000, abs(n[k] - b[k]) * 1000))
        rows, ref = np.array(rows), np.array(ref)
        emit("fit", variant=name, cases=len(rows), meanMm=float(rows.mean()), maxMm=float(rows.max()), baselineMm=float(ref.mean()),
             betterThanBaseline=int((rows < ref).sum()), reduction=float(1 - rows.mean() / ref.mean()))
        emit("measures", variant=name, fitVsMeanFaceAbsErrMm={k: [round(float(q), 2) for q in np.mean(m, axis=0)] for k, m in measured.items()})

        if name == "three_views_width":
            assert (rows < ref).mean() >= 0.75, "fit no longer beats the scaled mean face on its own model"

    if args.external:
        with ProcessPoolExecutor(args.workers) as pool:
            for i, name in enumerate(args.external.split(",")):
                external(name, args, np.random.default_rng(SEED + 1 + i), pool, corr, x0, xb, neutral, basis, faces, best)


if __name__ == "__main__":
    main()
