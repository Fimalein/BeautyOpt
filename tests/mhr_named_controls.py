"""Issue #58 step 2: named body measurement controls for MHR, learned from synthetic samples.

Synthetic parameters only. No images and no measurements of real people.

Usage: python tests/mhr_named_controls.py --assets DIR [--train 384] [--test 96] [--bases 24]

Control parameters (27): the 20 body identity coefficients, which the MHR
README describes as zero-mean and unit-variance, plus 7 unlocked named
scale parameters (feet, hands and fingers excluded), divided by their upstream limit. The neck is left out:
it is the only scale that moves the area under the jaw (step 1) and stays
a separate control. Sampling: identity ~ N(0, 1); scales ~ U(limit). This
is a sampling choice for learning, not a population distribution.

Measurements (metres, rest pose, normalised frame of body_model_probe):
  stature        highest minus lowest vertex
  crotchHeight   scanning down from the hip joint centres, the level where
                 the torso loop splits into two legs (bisected to 2 mm)
  armpitHeight   scanning down from the shoulder joints, the highest
                 level whose section still has arm loops separate from the
                 torso (bisected to 2 mm)
  hipGirth       torso section perimeter at the hip joint centre height
                 (mean of l_upleg / r_upleg)
  waistGirth     torso section perimeter at the c_spine2 joint height
  chestGirth     torso section perimeter 2 cm below the armpit level
  waistMinGirth  (not controlled) min torso perimeter, c_spine1 .. armpit-2 cm
  chestMaxGirth  (not controlled) max torso perimeter, waistMin level .. armpit-1 cm
Waist and chest are controlled at joint/landmark levels because the
narrowest/widest level jumps between samples (a local check put the
narrowest level 127 mm below to 40 mm above c_spine2, 5th-95th
percentile), which makes a control discontinuous.
  shoulderWidth  distance between l_uparm and r_uparm joint centres
  armLength      uparm->lowarm + lowarm->wrist joint distances (mean of sides)
The torso loop is the connected section component whose x-range spans
0 roughly symmetrically. These are
geometric indicators defined on joints and horizontal sections. They are
not tape-measure definitions (no ISO landmarks, no arm-under-tape
convention).

Learning: a linear map from the normalised control parameters to the
measurements, by least squares on the training set, checked on a
held-out set. A named control for measurement k and delta d is the
minimum-norm parameter change in normalised space (unit-variance
identity, limit-scaled scales). It changes k by d and keeps the other
six controlled measurements fixed under the linear map. Armpit height,
waistMinGirth and chestMaxGirth are reported but not controlled.

Validation, on held-out bases: apply each control at +/- DELTA, clip the
scales to the upstream limits, re-measure, and report the achieved
change and the drift of the other controlled measurements: one-shot, and
the best of up to REFINE (3) refinement steps per base (smallest
worst-case error; a step can overshoot where a landmark jumps). A refinement step re-solves with the measured
residual using the same linear map. Also reports the face deformation of
each control, after rigid alignment, in the gate-4 window.
"""
import argparse
import importlib.util
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("head_detail_probe", HERE / "head_detail_probe.py")
head = importlib.util.module_from_spec(spec)
spec.loader.exec_module(head)
body = head.body

SEED = 20261220
REFINE = 3
SCALES = ("scale_spine_length", "scale_shoulder_width", "scale_uparms", "scale_lowarms",
          "scale_hip_width", "scale_uplegs", "scale_lowlegs")
CONTROLLED = ("stature", "crotchHeight", "hipGirth", "waistGirth", "chestGirth", "shoulderWidth", "armLength")
MEASURES = CONTROLLED + ("armpitHeight", "waistMinGirth", "chestMaxGirth")
DELTA = {"stature": 0.05, "crotchHeight": 0.03, "hipGirth": 0.05, "waistGirth": 0.05,
         "chestGirth": 0.05, "shoulderWidth": 0.02, "armLength": 0.03}


class Rig:
    def __init__(self, assets):
        from mhr import MHR
        rig = np.load(assets / "rig.npz")
        self.names = [str(n) for n in rig["parameter_names"]]
        joints = [str(n) for n in rig["joint_names"]]
        self.joint = {n: joints.index(n) for n in ("c_spine1", "c_spine2", "l_upleg", "r_upleg", "l_uparm", "r_uparm", "l_lowarm", "r_lowarm", "l_wrist", "r_wrist")}
        limits = {int(i): float(hi) for i, lo, hi in zip(rig["limit_parameter_index"], rig["limit_min"], rig["limit_max"])}
        self.scale_index = [self.names.index(n) for n in SCALES]
        self.scale_limit = np.array([limits[i] for i in self.scale_index])
        assert (self.scale_limit > 0).all()
        self.model = MHR.from_files(folder=assets, device=torch.device("cpu"), lod=1)
        self.faces = np.asarray(self.model.faces.cpu())
        self.slicer = Slicer(self.faces)

    def forward(self, z):
        """z: (n, 27) normalised controls -> vertices (n, V, 3) m, floored; joints (n, J, 3) m."""
        z = np.atleast_2d(z)
        identity = torch.zeros(len(z), 45)
        identity[:, :20] = torch.as_tensor(z[:, :20], dtype=torch.float32)
        params = torch.zeros(len(z), 204)
        scales = z[:, 20:] * self.scale_limit
        params[:, self.scale_index] = torch.as_tensor(scales, dtype=torch.float32)
        with torch.no_grad():
            v, skel = self.model(identity, params, torch.zeros(len(z), 72))
        v = v.double().numpy() / 100.0
        j = skel[..., :3].double().numpy() / 100.0
        floor = v[:, :, 1].min(axis=1)
        v[:, :, 1] -= floor[:, None]
        j[:, :, 1] -= floor[:, None]
        return v, j

    def clip(self, z):
        z = np.array(z, dtype=float)
        z[..., 20:] = np.clip(z[..., 20:], -1.0, 1.0)
        return z


class Slicer:
    """Horizontal sections of a fixed-topology mesh, as connected components.

    Each component is a dict with perimeter (m), xmin, xmax and xmean
    (segment-length weighted). Components are found by joining crossing
    triangles that share a crossed edge, so segments need no ordering.
    """

    def __init__(self, faces):
        self.faces = faces
        e = np.stack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]], axis=1)
        e.sort(axis=2)
        _, self.edge_id = np.unique(e.reshape(-1, 2), axis=0, return_inverse=True)
        self.edge_id = self.edge_id.reshape(-1, 3)
        self.edges = e

    def __call__(self, v, y):
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        s = v[:, 1] - y
        s[s == 0.0] = 1e-12
        above = s[self.faces] > 0
        fi = np.flatnonzero(above.any(1) & ~above.all(1))
        if len(fi) == 0:
            return []
        e = self.edges[fi]
        sa, sb = s[e[..., 0]], s[e[..., 1]]
        crossed = (sa > 0) != (sb > 0)
        assert (crossed.sum(1) == 2).all()
        with np.errstate(divide="ignore", invalid="ignore"):  # uncrossed edges are dropped below
            t = (sa / np.where(crossed, sa - sb, 1.0))[..., None]
        pts = v[e[..., 0]] + t * (v[e[..., 1]] - v[e[..., 0]])
        order = np.argsort(~crossed, axis=1, kind="stable")[:, :2]
        rows = np.arange(len(fi))[:, None]
        p, ids = pts[rows, order], self.edge_id[fi][rows, order]
        uniq, local = np.unique(ids, return_inverse=True)
        local = local.reshape(-1, 2)
        graph = coo_matrix((np.ones(len(fi)), (local[:, 0], local[:, 1])), shape=(len(uniq), len(uniq)))
        n, label = connected_components(graph, directed=False)
        comp = label[local[:, 0]]
        length = np.linalg.norm(p[:, 0] - p[:, 1], axis=1)
        x = p[..., 0]
        out = []
        for c in range(n):
            m = comp == c
            out.append({"perimeter": float(length[m].sum()), "xmin": float(x[m].min()), "xmax": float(x[m].max()),
                        "xmean": float((0.5 * x[m].sum(1) * length[m]).sum() / max(length[m].sum(), 1e-12))})
        return out


def torso(loops):
    """The section component that spans x=0 roughly symmetrically (a single
    thigh that crosses x=0 does not count)."""
    crossing = [loop for loop in loops
                if min(-loop["xmin"], loop["xmax"]) > 0.5 * max(-loop["xmin"], loop["xmax"])]
    return max(crossing, key=lambda loop: loop["xmax"] - loop["xmin"]) if crossing else None


def extremum(section, lo, hi, sign):
    """Max (sign=+1) or min (sign=-1) torso perimeter on [lo, hi]: 1 cm scan, 2 mm refine."""
    def value(y):
        loop = torso(section(y))
        return -np.inf if loop is None else sign * loop["perimeter"]
    ys = np.linspace(lo, hi, max(3, int(round((hi - lo) / 0.01)) + 1))
    best = ys[int(np.argmax([value(y) for y in ys]))]
    fine = np.linspace(max(lo, best - 0.01), min(hi, best + 0.01), 11)
    vals = [value(y) for y in fine]
    k = int(np.argmax(vals))
    return float(fine[k]), float(sign * vals[k])


def bisect(pred, lo, hi, tol=0.002):
    """Smallest y in [lo, hi] with pred(y) True, assuming pred(lo) False and pred(hi) True."""
    assert not pred(lo) and pred(hi), (lo, hi)
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if pred(mid) else (mid, hi)
    return 0.5 * (lo + hi)


def measure(rig, v, j):
    def section(y):
        return rig.slicer(v, y)
    J = {n: j[i] for n, i in rig.joint.items()}
    stature = float(v[:, 1].max())
    spine1_y = float(J["c_spine1"][1])
    hip_y = 0.5 * float(J["l_upleg"][1] + J["r_upleg"][1])
    # crotch: scanning down from the hip joints, where the torso loop splits into legs
    lo = hip_y
    while torso(section(lo)) is not None:
        lo -= 0.01
        assert lo > 0.3 * stature, "no leg split above 0.3 * stature"
    crotch = bisect(lambda y: torso(section(y)) is not None, lo, lo + 0.01)

    def merged(y):
        loops = section(y)
        t = torso(loops)
        return t is not None and all(loop is t or abs(loop["xmean"]) < max(-t["xmin"], t["xmax"]) for loop in loops)
    shoulder_y = 0.5 * (J["l_uparm"][1] + J["r_uparm"][1])
    # scan down from the shoulder joints to the first level with separate arm loops
    lo = shoulder_y - 0.01
    while merged(lo):
        lo -= 0.01
        assert lo > spine1_y, "no separate arm loops between spine1 and shoulder"
    armpit = bisect(merged, lo, min(lo + 0.01, shoulder_y))
    waist_y = float(J["c_spine2"][1])
    waist = torso(section(waist_y))["perimeter"]
    chest = torso(section(armpit - 0.02))["perimeter"]
    hip = torso(section(hip_y))["perimeter"]
    min_y, waist_min = extremum(section, spine1_y, armpit - 0.02, -1)
    _, chest_max = extremum(section, min_y, armpit - 0.01, +1)
    arm = np.mean([np.linalg.norm(J[f"{s}_uparm"] - J[f"{s}_lowarm"]) + np.linalg.norm(J[f"{s}_lowarm"] - J[f"{s}_wrist"]) for s in "lr"])
    return {"stature": stature, "crotchHeight": float(crotch), "hipGirth": hip, "waistGirth": waist,
            "chestGirth": chest, "shoulderWidth": float(np.linalg.norm(J["l_uparm"] - J["r_uparm"])),
            "armLength": float(arm), "armpitHeight": float(armpit),
            "waistMinGirth": waist_min, "chestMaxGirth": chest_max,
            "valid": bool(hip_y > crotch + 0.02 and hip_y + 0.02 < waist_y < armpit - 0.04)}


def measure_batch(rig, z):
    out = []
    for start in range(0, len(z), 32):
        v, j = rig.forward(z[start:start + 32])
        for vi, ji in zip(v, j):
            m = measure(rig, vi, ji)
            out.append([m[k] for k in MEASURES] + [float(m["valid"])])
    out = np.array(out)
    return out[:, :-1], out[:, -1].astype(bool)


def sample(rng, n):
    return np.hstack([rng.standard_normal((n, 20)), rng.uniform(-1, 1, (n, len(SCALES)))])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--train", type=int, default=320)
    parser.add_argument("--test", type=int, default=80)
    parser.add_argument("--bases", type=int, default=16)
    args = parser.parse_args()
    rig = Rig(args.assets)
    rng = np.random.default_rng(SEED)

    z_train, z_test = sample(rng, args.train), sample(rng, args.test)
    (m_train, ok_train), (m_test, ok_test) = measure_batch(rig, z_train), measure_batch(rig, z_test)
    body.emit("mhr_measure_validity", {"train": [int(ok_train.sum()), len(ok_train)], "test": [int(ok_test.sum()), len(ok_test)],
                                       "note": "invalid = landmark order broken (crotch < hip joints < c_spine2 < armpit); excluded"})
    z_train, m_train, z_test, m_test = z_train[ok_train], m_train[ok_train], z_test[ok_test], m_test[ok_test]
    X = lambda z: np.hstack([np.ones((len(z), 1)), z])  # noqa: E731
    coef, *_ = np.linalg.lstsq(X(z_train), m_train, rcond=None)
    pred = X(z_test) @ coef
    for k, name in enumerate(MEASURES):
        resid = m_test[:, k] - pred[:, k]
        body.emit("mhr_measure_fit", {
            "measure": name, "trainMeanM": float(m_train[:, k].mean()), "trainSdM": float(m_train[:, k].std()),
            "trainRangeM": [float(m_train[:, k].min()), float(m_train[:, k].max())],
            "testRmseMm": 1000 * float(np.sqrt(np.mean(resid ** 2))), "testMaxAbsMm": 1000 * float(np.abs(resid).max()),
            "testR2": float(1 - resid.var() / m_test[:, k].var()),
        })
    col = {k: MEASURES.index(k) for k in MEASURES}
    body.emit("mhr_measure_sanity", {
        "hipGtWaist": float(np.mean(m_train[:, col["hipGirth"]] > m_train[:, col["waistGirth"]])),
        "chestGtWaist": float(np.mean(m_train[:, col["chestGirth"]] > m_train[:, col["waistGirth"]])),
    })

    ctrl = [col[k] for k in CONTROLLED]
    A = coef[1:, ctrl]  # (27, 7): d measurement / d z
    pinv = A @ np.linalg.inv(A.T @ A)  # minimum-norm solve: dz = pinv @ dm
    body.emit("mhr_control_conditioning", {"singularValues": np.linalg.svd(A, compute_uv=False).tolist()})

    base_v, _ = rig.forward(np.zeros((1, 20 + len(SCALES))))
    tip, _ = head.nose_tip(base_v[0], body.head_mask(base_v[0]))
    face_mm = head.face_frame(base_v[0], tip)
    face = head.visible_vertices(face_mm, rig.faces)
    upper = face_mm[face, 1] >= -40.0

    def face_max(v0, v1):
        """Max deformation (mm) after rigid alignment: (face, chin/neck band), as in step 1."""
        a = v0[face] - v0[face].mean(0)
        b = v1[face] - v1[face].mean(0)
        u, _, vt = np.linalg.svd(b.T @ a)
        d = 1000 * np.linalg.norm(b @ (u @ vt) - a, axis=1)
        return np.array([d[upper].max(), d[~upper].max()])

    # held-out bases, scales halved to leave room for the control; keep valid ones
    bases = sample(rng, 2 * args.bases)
    bases[:, 20:] *= 0.5
    m_base, ok = measure_batch(rig, bases)
    bases, m_base = bases[ok][:args.bases], m_base[ok][:args.bases, ctrl]
    assert len(bases) == args.bases
    v_base, _ = rig.forward(bases)
    for k, name in enumerate(CONTROLLED):
        for sign in (+1, -1):
            target = np.zeros(len(CONTROLLED))
            target[k] = sign * DELTA[name]
            z = bases + (pinv @ target)[None]
            clipped = int(np.sum(np.any(np.abs(z[:, 20:]) > 1.0, axis=1)))
            rows = []
            for step in range(REFINE + 1):
                zc = rig.clip(z)
                m, valid = measure_batch(rig, zc)
                err = (m[:, ctrl] - m_base) - target[None]
                rows.append((err, zc, valid))
                z = z - (pinv @ err.T).T
            off = [i for i in range(len(CONTROLLED)) if i != k]
            # per base, keep the iterate with the smallest worst-case error (steps can overshoot)
            score = np.stack([np.abs(err).max(axis=1) + 1e9 * ~valid for err, _, valid in rows])
            pick = score.argmin(axis=0)
            idx = np.arange(len(bases))
            best_err = np.stack([r[0] for r in rows])[pick, idx]
            best_z = np.stack([r[1] for r in rows])[pick, idx]
            best_ok = np.stack([r[2] for r in rows])[pick, idx]
            v_ctrl, _ = rig.forward(best_z)

            def stats(err):
                return {"targetMedianMm": 1000 * float(np.median(np.abs(err[:, k]))),
                        "targetMaxMm": 1000 * float(np.abs(err[:, k]).max()),
                        "offTargetMedianMm": 1000 * float(np.median(np.abs(err[:, off]).max(axis=1))),
                        "offTargetMaxMm": 1000 * float(np.abs(err[:, off]).max())}
            body.emit("mhr_named_control", {
                "measure": name, "deltaMm": 1000 * sign * DELTA[name], "bases": len(bases),
                "oneShot": stats(rows[0][0]), "best": stats(best_err),
                "bestStepCounts": np.bincount(pick, minlength=REFINE + 1).tolist(),
                "basesOver5MmAfter": int((np.abs(best_err).max(axis=1) > 0.005).sum()),
                "invalidAfter": int((~best_ok).sum()),
                "paramNormMedian": float(np.median(np.linalg.norm(rows[0][1] - bases, axis=1))),
                "clippedBases": clipped,
                **dict(zip(("faceMaxMm", "chinNeckMaxMm"),
                           np.max([face_max(v_base[i], v_ctrl[i]) for i in range(len(bases))], axis=0).tolist())),
            })
    labels = [f"id{i:02d}" for i in range(20)] + list(SCALES)
    for k, name in enumerate(CONTROLLED):
        target = np.zeros(len(CONTROLLED))
        target[k] = DELTA[name]
        dz = pinv @ target
        top = np.argsort(-np.abs(dz))[:4]
        body.emit("mhr_control_direction", {"measure": name, "deltaMm": 1000 * DELTA[name],
                                            "top": [[labels[i], round(float(dz[i]), 3)] for i in top]})


if __name__ == "__main__":
    main()
