"""Solver check for tools/mhr_photo_fit.py: with exact landmarks and almost no
prior, known MHR heads must come back. Separates solver bugs from detector
error. Synthetic, no detector, no images.

  python tests/mhr_photo_fit_solver_test.py --assets DIR
"""
import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "tools")]
import mhr_photo_fit as pf  # noqa: E402
import mhr_photo_fit_gate as gate  # noqa: E402
import mhr_photo_fit_probe as probe  # noqa: E402
import synthetic_photo as sp  # noqa: E402


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    import head_detail_probe as hd
    from mhr_face import LANDMARKS
    from mhr_measure import Rig
    rig, tip, rng = Rig(args.assets), LANDMARKS["prn"], np.random.default_rng(7)
    faces = rig.faces
    neutral = rig.forward(np.zeros((1, 27)), np.zeros((1, 20)))[0][0]
    basis = rig.forward(np.zeros((20, 27)), np.eye(20))[0] - neutral
    region = np.flatnonzero(hd.visible_vertices(hd.face_frame(neutral, tip), faces))
    # Stand-in landmarks: random front-visible surface points.
    front = np.isin(faces, region).all(1)
    tri = rng.choice(np.flatnonzero(front), pf.N_LANDMARKS)
    corr = pf.Correspondence(tri, rng.dirichlet(np.ones(3), pf.N_LANDMARKS), np.ones((len(pf.BINS), pf.N_LANDMARKS)))
    x0, xb = corr.points(neutral, faces), corr.points(basis, faces)
    zero = gate.measure3(neutral, faces, tip)
    grad = np.stack([(gate.measure3(neutral + b, faces, tip) - gate.measure3(neutral - b, faces, tip)) / 2 for b in basis], axis=1)
    worst = 0.0
    for _ in range(12):
        c = np.clip(rng.standard_normal(20), -2.5, 2.5)
        v, uv = neutral + np.einsum("i,ivc->vc", c, basis), []
        for yaw in probe.YAWS:
            cam = probe.camera(rng, yaw)
            cam["distance"] = probe.ASSUMED_DISTANCE  # size is not observable from images: use the true distance and size below
            p = (corr.points(v, faces) - v[tip]) @ sp.rotation(*cam["angles"]).T + [*cam["offset"], -cam["distance"]]
            uv.append(pf.project(p, 2500.0, (639, 639)))
        r = pf.fit(corr, x0, xb, uv, [(639, 639)] * 3, inflation=0.01, measured=zero + grad @ c, measure_rows=(zero, grad), iterations=60)
        error = probe.error_mm((neutral + np.einsum("i,ivc->vc", r["coefficients"], basis))[region], v[region])
        worst = max(worst, error)
        probe.emit("solver", errorMm=error, landmarkRmsMm=r["rmsMm"], focal=r["focal"])
    assert worst < 0.1, f"solver does not recover exact data: {worst:.3f} mm"
    probe.emit("solver_passed", worstMm=worst, cases=12)


if __name__ == "__main__":
    main()
