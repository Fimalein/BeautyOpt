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
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from mhr_measure import CONTROLLED, MEASURES, SCALES, Rig, measure_batch, sample  # noqa: E402
spec = importlib.util.spec_from_file_location("head_detail_probe", HERE / "head_detail_probe.py")
head = importlib.util.module_from_spec(spec)
spec.loader.exec_module(head)
body = head.body

SEED = 20261220
REFINE = 3
DELTA = {"stature": 0.05, "crotchHeight": 0.03, "hipGirth": 0.05, "waistGirth": 0.05,
         "chestGirth": 0.05, "shoulderWidth": 0.02, "armLength": 0.03}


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
