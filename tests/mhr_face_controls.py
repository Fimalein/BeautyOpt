"""Issue #58: named face measurement controls for MHR, from synthetic head samples.

Synthetic parameters only. No images and no faces of real people.

Usage: python tests/mhr_face_controls.py --assets DIR [--train 240] [--test 60] [--bases 16]

1. Landmarks: re-derive the tools/mhr_face.LANDMARKS vertex indices on the
   neutral MHR LOD1 mesh and assert that they match. Feature landmarks
   (eye, nose-wing and mouth corners) come from the concavity (depth
   Laplacian) of a 0.5 mm front depth raster. Midline landmarks come from
   depth extremes on the |x| < 1.5 mm strip.
2. Tracking: on held-out faces, re-detect every landmark with the same
   rules and report the distance to the tracked vertex (front-plane x/y,
   mm). This shows whether a fixed vertex still sits on the feature once
   the face shape changes.
3. Map: a linear least-squares map from the 20 head identity coefficients
   (MHR README: zero-mean, unit variance) to the 10 face measurements.
   Training uses head ~ N(0, 1) at the mean body.
4. Controls: the minimum-norm head-coefficient change that moves one
   measurement and holds the other nine, with up to 3 measured refinement
   steps (best per base kept). The coefficients are clipped to +/-3 (the
   README's typical range). Reports target error, drift of the other
   measurements, coefficient size, and how far vertices outside the head
   move. Natural mode: change only the chosen measurement by the
   minimum-norm step along its own gradient. The others follow the
   correlations in the linear map, and their changes are reported.
"""
import argparse
import importlib.util
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
import mhr_face as mf  # noqa: E402
from mhr_measure import Rig  # noqa: E402

spec = importlib.util.spec_from_file_location("head_detail_probe", HERE / "head_detail_probe.py")
head = importlib.util.module_from_spec(spec)
spec.loader.exec_module(head)
body = head.body

SEED = 20261221
REFINE = 3
LIMIT = 3.0
PX = 0.5
XW, YW = (-90.0, 90.0), (-140.0, 90.0)
DELTA_MM = {"faceHeight": 5, "faceWidth": 4, "jawWidth": 5, "eyeWidth": 1, "intercanthal": 2,
            "noseWidth": 2, "noseHeight": 3, "noseProjection": 2, "mouthWidth": 3, "lipHeight": 2}


def detect(v, faces):
    """Landmark vertex indices on one face, by the rules in the module docstring."""
    tip = int(np.argmax(np.where(body.head_mask(v) & (np.abs(v[:, 0]) < 0.0015), v[:, 2], -np.inf)))
    vm = head.face_frame(v, tip)
    head.WINDOW_X_MM, head.WINDOW_Y_MM = XW, YW
    d, t = head.rasterise(vm, faces, PX)
    nx, ny = head.grid_shape(PX)
    d, t = d.reshape(ny, nx), t.reshape(ny, nx)
    valid = np.isfinite(d) & (np.nan_to_num(d, nan=-999.0) > -60)
    w = ndimage.gaussian_filter(valid.astype(float), 1.5)
    ds = ndimage.gaussian_filter(np.where(valid, d, 0.0), 1.5) / np.maximum(w, 1e-6)
    conc = ndimage.laplace(ds)  # valleys (creases) are positive: depth grows towards the viewer
    conc[~ndimage.binary_erosion(valid, iterations=10)] = 0
    xs = XW[0] + np.arange(nx) * PX
    ys = YW[0] + np.arange(ny) * PX

    def crease(x0, x1, y0, y1):
        m = np.zeros_like(valid)
        m[np.ix_((ys >= y0) & (ys <= y1), (xs >= x0) & (xs <= x1))] = True
        c = np.where(m, conc, -np.inf)
        lab, n = ndimage.label(c > np.quantile(conc[m], 0.95))
        mass = ndimage.sum(np.where(lab > 0, conc, 0), lab, range(1, n + 1))
        yy, xx = np.nonzero(lab == 1 + int(np.argmax(mass)))
        return xs[xx], ys[yy]

    def vertex(x, y):
        tri = t[int(round((y - YW[0]) / PX)), int(round((x - XW[0]) / PX))]
        cand = faces[tri]
        return int(cand[np.argmin(np.linalg.norm(vm[cand, :2] - [x, y], axis=1))])

    L = {"prn": tip}
    for side, sgn in (("l", 1), ("r", -1)):
        X, Y = crease(*sorted((sgn * 12, sgn * 58)), 26, 46)
        L["en_" + side] = vertex(X[np.argmin(np.abs(X))], Y[np.argmin(np.abs(X))])
        L["ex_" + side] = vertex(X[np.argmax(np.abs(X))], Y[np.argmax(np.abs(X))])
        X, Y = crease(*sorted((sgn * 14, sgn * 34)), -8, 14)
        L["al_" + side] = vertex(X[np.argmax(np.abs(X))], Y[np.argmax(np.abs(X))])
    X, Y = crease(-45, 45, -50, -25)
    L["ch_l"], L["ch_r"] = vertex(X.max(), Y[np.argmax(X)]), vertex(X.min(), Y[np.argmin(X)])
    mid = np.flatnonzero((np.abs(vm[:, 0]) < 1.5) & (vm[:, 2] > -60) & (vm[:, 1] > -140) & (vm[:, 1] < 90))

    def extreme(y0, y1, sign):
        s = mid[(vm[mid, 1] >= y0) & (vm[mid, 1] <= y1)]
        return int(s[np.argmax(sign * vm[s, 2])])
    L["n"] = extreme(15, 55, -1)
    L["ls"] = extreme(-35, -12, 1)
    L["sn"] = extreme(vm[L["ls"], 1], -5, -1)
    L["sto"] = extreme(-45, vm[L["ls"], 1], -1)
    L["li"] = extreme(-60, vm[L["sto"], 1], 1)
    L["pg"] = extreme(-110, -60, 1)
    s = mid[(vm[mid, 2] > vm[L["pg"], 2] - 25) & (vm[mid, 1] < vm[L["pg"], 1])]
    L["me"] = int(s[np.argmin(vm[s, 1])])
    return L


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--train", type=int, default=240)
    parser.add_argument("--test", type=int, default=60)
    parser.add_argument("--bases", type=int, default=16)
    parser.add_argument("--track", type=int, default=24)
    args = parser.parse_args()
    rig = Rig(args.assets)
    faces = rig.faces
    zero = np.zeros((1, 27))

    def forward(H):
        return rig.forward(np.repeat(zero, len(H), 0), H)[0]

    def measure(V):
        return np.array([[mf.measure_face(v, faces)[k] for k in mf.FACE_MEASURES] for v in V])

    neutral = forward(np.zeros((1, 20)))[0]
    found = detect(neutral, faces)
    mismatch = {k: (found[k], i) for k, i in mf.LANDMARKS.items() if found[k] != i}
    assert not mismatch, f"landmark rules no longer give the pinned indices: {mismatch}"
    for k in ("en", "ex", "al", "ch"):
        a, b = neutral[mf.LANDMARKS[k + "_l"]], neutral[mf.LANDMARKS[k + "_r"]]
        assert abs(a[0] + b[0]) < 1e-3 and abs(a[1] - b[1]) < 1e-3, (k, a, b)
    base = mf.measure_face(neutral, faces)
    body.emit("mhr_face_landmarks", {"pinnedMatch": True, "count": len(found),
                                     "neutralMm": {k: round(1000 * x, 2) for k, x in base.items()}})

    rng = np.random.default_rng(SEED)
    # tracking: re-detect on held-out faces and compare with the tracked vertices
    H = rng.standard_normal((args.track, 20))
    errs = {k: [] for k in mf.LANDMARKS}
    for v in forward(H):
        again = detect(v, faces)
        for k, i in mf.LANDMARKS.items():
            errs[k].append(1000 * float(np.linalg.norm(v[again[k], :2] - v[i, :2])))
    groups = {}
    for k, e in errs.items():
        groups.setdefault(k.split("_")[0], []).extend(e)
    body.emit("mhr_face_tracking", {"faces": args.track, "note": "front-plane distance, re-detected vs tracked vertex",
                                    **{k: {"medianMm": round(float(np.median(e)), 2), "p90Mm": round(float(np.percentile(e, 90)), 2),
                                           "maxMm": round(float(np.max(e)), 2), "over5Mm": int(np.sum(np.array(e) > 5)), "n": len(e)}
                                       for k, e in groups.items()}})

    h_train, h_test = rng.standard_normal((args.train, 20)), rng.standard_normal((args.test, 20))
    m_train, m_test = measure(forward(h_train)), measure(forward(h_test))
    X = lambda h: np.hstack([np.ones((len(h), 1)), h])  # noqa: E731
    coef, *_ = np.linalg.lstsq(X(h_train), m_train, rcond=None)
    resid = m_test - X(h_test) @ coef
    for k, name in enumerate(mf.FACE_MEASURES):
        body.emit("mhr_face_fit", {
            "measure": name, "neutralMm": 1000 * base[name], "trainSdMm": 1000 * float(m_train[:, k].std()),
            "trainRangeMm": [1000 * float(m_train[:, k].min()), 1000 * float(m_train[:, k].max())],
            "testRmseMm": 1000 * float(np.sqrt(np.mean(resid[:, k] ** 2))), "testR2": float(1 - resid[:, k].var() / m_test[:, k].var()),
        })
    A = coef[1:]
    pinv = A @ np.linalg.inv(A.T @ A)
    body.emit("mhr_face_conditioning", {"singularValuesMmPerUnit": (1000 * np.linalg.svd(A, compute_uv=False)).tolist()})

    neutral_mask = body.head_mask(neutral)
    bases = np.clip(rng.standard_normal((args.bases, 20)), -2.0, 2.0)
    v_base = forward(bases)
    m_base = measure(v_base)
    for k, name in enumerate(mf.FACE_MEASURES):
        for sign in (+1, -1):
            target = np.zeros(len(mf.FACE_MEASURES))
            target[k] = sign * DELTA_MM[name] / 1000
            h = bases + (pinv @ target)[None]
            over = int(np.sum(np.any(np.abs(h) > LIMIT, axis=1)))
            rows = []
            for _ in range(REFINE + 1):
                hc = np.clip(h, -LIMIT, LIMIT)
                v = forward(hc)
                err = (measure(v) - m_base) - target[None]
                rows.append((err, hc, v))
                h = h - (pinv @ err.T).T
            score = np.stack([np.abs(r[0]).max(axis=1) for r in rows])
            pick = score.argmin(axis=0)
            idx = np.arange(len(bases))
            best = np.stack([r[0] for r in rows])[pick, idx]
            best_h = np.stack([r[1] for r in rows])[pick, idx]
            best_v = np.stack([r[2] for r in rows])[pick, idx]
            off = [i for i in range(len(mf.FACE_MEASURES)) if i != k]
            outside = 1000 * float(np.linalg.norm(best_v[:, ~neutral_mask] - v_base[:, ~neutral_mask], axis=2).max())
            body.emit("mhr_face_control", {
                "measure": name, "deltaMm": sign * DELTA_MM[name], "bases": len(bases),
                "oneShotTargetMaxMm": 1000 * float(np.abs(rows[0][0][:, k]).max()),
                "oneShotOffTargetMaxMm": 1000 * float(np.abs(rows[0][0][:, off]).max()),
                "bestTargetMedianMm": 1000 * float(np.median(np.abs(best[:, k]))),
                "bestTargetMaxMm": 1000 * float(np.abs(best[:, k]).max()),
                "bestOffTargetMaxMm": 1000 * float(np.abs(best[:, off]).max()),
                "coefChangeNormMedian": float(np.median(np.linalg.norm(best_h - bases, axis=1))),
                "basesOverLimitOneShot": over,
                "outsideHeadMaxMm": outside,
            })
    # natural mode: move only the target (minimum-norm), the others follow the linear correlations
    for k, name in enumerate(mf.FACE_MEASURES):
        a = A[:, k]
        step = a / (a @ a)
        h = bases + DELTA_MM[name] / 1000 * step[None]
        for _ in range(REFINE):
            err = (measure(forward(np.clip(h, -LIMIT, LIMIT)))[:, k] - m_base[:, k]) - DELTA_MM[name] / 1000
            h = h - err[:, None] * step[None]
        hc = np.clip(h, -LIMIT, LIMIT)
        m = measure(forward(hc)) - m_base
        others = {mf.FACE_MEASURES[i]: round(1000 * float(np.median(m[:, i])), 2) for i in range(len(mf.FACE_MEASURES)) if i != k}
        body.emit("mhr_face_control_natural", {
            "measure": name, "deltaMm": DELTA_MM[name], "bases": len(bases),
            "targetMaxErrMm": 1000 * float(np.abs(m[:, k] - DELTA_MM[name] / 1000).max()),
            "coefChangeNormMedian": float(np.median(np.linalg.norm(hc - bases, axis=1))),
            "coefNormPerMm": float(np.linalg.norm(step) / 1000), "othersMedianChangeMm": others,
        })
    for k, name in enumerate(mf.FACE_MEASURES):
        col = pinv[:, k]
        body.emit("mhr_face_control_cost", {"measure": name, "coefNormPerMm": float(np.linalg.norm(col) / 1000),
                                            "top": [[f"head{i:02d}", round(float(col[i] / 1000), 3)] for i in np.argsort(-np.abs(col))[:3]]})


if __name__ == "__main__":
    main()
