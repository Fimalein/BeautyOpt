"""Second and last go/no-go for photo fitting (Issue #58 step 4).

Question: do photos add anything over hand measurements alone, on faces
of a head model that was never used for calibration or tuning?

Fixed before the first run on GNM faces (2026-12-23, agreed with the owner):
  PASS if, on 16 new GNM faces, three views + hand measurements give
  - a mean error at least 25 % lower than the SAME measurements alone, and
  - a lower error on at least 14 of 16 faces.
  Otherwise the photo feature is dropped and the face is set by hand
  measurements, like the body. A FAIL is a result, not a broken test, so
  the exit code does not depend on it.

Changes from tests/mhr_photo_fit_probe.py:
1. Three hand measurements instead of one: face width, face height and jaw
   width, defined on any mesh from the nose tip (measure3). Both arms get
   the same exact values. A second table adds 1 mm (SD) reading errors.
2. Landmark positions are calibrated on renders of MHR AND Anny faces. An
   Anny face is first registered with MHR (surface fit), so its landmarks
   can be expressed on the MHR surface.

Result: not passed (19.2 % lower, 15 of 16 faces), see docs/m14-photo-fit.md.

GNM is used only for the final numbers. The seed differs from the first
probe, so these are not the faces reported before. Synthetic renders
only; no photo of a person is read.

  python tests/mhr_photo_fit_gate.py --assets DIR --model TASK --gnm-npz NPZ
Without --gnm-npz it runs on new Anny faces (smoke test, not the gate).
"""
import argparse
import multiprocessing
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "tools")]
import mhr_photo_fit as pf  # noqa: E402
import mhr_photo_fit_probe as probe  # noqa: E402
import synthetic_photo as sp  # noqa: E402

SEED = 20261224
CALIBRATION = 24  # faces per model
TUNING = 8
TEST = 16
PASS_REDUCTION = 0.25
PASS_FACES = 14
MEASURES3 = ("faceWidth", "faceHeight", "jawWidth")
IMAGE = (probe.SIZE - 1, probe.SIZE - 1)
emit = probe.emit


def midline(v, faces, tip, ys):
    """Front-most z of the x = nose-tip plane section at the heights ys."""
    x = v[:, 0] - v[tip, 0]
    x[x == 0] = 1e-12
    near = (v[:, 1] > ys.min() - 0.02) & (v[:, 1] < ys.max() + 0.02)
    f = faces[near[faces].all(1)]
    f = f[(x[f] > 0).any(1) & ~(x[f] > 0).all(1)]
    e = np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], axis=1)
    a, b = x[e[..., 0]], x[e[..., 1]]
    crossed = (a > 0) != (b > 0)
    t = a / np.where(crossed, a - b, 1.0)
    p = v[e[..., 0]] + t[..., None] * (v[e[..., 1]] - v[e[..., 0]])
    p = p[crossed].reshape(-1, 2, 3)
    lo, hi = p[:, 0], p[:, 1]
    swap = lo[:, 1] > hi[:, 1]
    lo, hi = np.where(swap[:, None], hi, lo), np.where(swap[:, None], lo, hi)
    s = (ys[:, None] - lo[:, 1]) / np.maximum(hi[:, 1] - lo[:, 1], 1e-12)
    z = np.where((s >= 0) & (s <= 1), lo[:, 2] + s * (hi[:, 2] - lo[:, 2]), -np.inf)
    return z.max(1)


def measure3(v, faces, tip):
    """Hand measurements in metres that need only the nose-tip vertex:
    faceWidth   widest section 0-35 mm above the nose tip (no ears)
    faceHeight  nose root (deepest midline point 15-55 mm above the tip) to
                chin bottom (lowest midline point at most 15 mm behind the
                most forward chin point)
    jawWidth    section width at 30 % of the way from chin bottom to nose tip
    """
    from mhr_face import JAW_WIDTH_DEPTH, section_width
    y0 = v[tip, 1]
    up = np.arange(0.015, 0.055, 0.0005)
    zu = midline(v, faces, tip, y0 + up)
    k = zu.argmin()
    down = np.arange(-0.110, -0.045, 0.0005)
    zd = midline(v, faces, tip, y0 + down)
    front = zd[(down > -0.095)].max()
    chin = down[np.flatnonzero(zd >= front - 0.015)[0]]
    assert -0.108 < chin < -0.046, f"chin not found: {chin}"
    return np.array([probe.level_width(v, faces, tip), up[k] - chin,
                     section_width(v, faces, y0 + 0.7 * chin, v[tip, 2] - JAW_WIDTH_DEPTH)])


def register(neutral, basis, faces, tip, goal, goal_n, iterations=60, ridge=1e-2):
    """Fit MHR head coefficients and a rigid motion to a target surface
    (visible points in mm, nose tip at the origin). Returns the MHR vertices
    in that frame, in mm, and the symmetric point-to-plane RMS. Step limits
    and the ridge keep it from diverging; the settings were chosen on Anny
    faces (ridge 1e-3 left up to 2.4 mm where 1e-2 reached 1.7 mm)."""
    import cross_model_fit as cm
    import head_detail_probe as hd
    from scipy.spatial import cKDTree
    c, r, t = np.zeros(20), np.eye(3), np.zeros(3)
    tree = cKDTree(goal)
    inner_t = np.flatnonzero(cm.in_window(goal, cm.SHRINK_MM))
    front = np.flatnonzero(hd.visible_vertices(hd.face_frame(neutral, tip), faces))
    for i in range(iterations + 1):
        v = (neutral + np.einsum("i,ivc->vc", c, basis) - neutral[tip]) * 1000 @ r.T + t
        p, pn = v[front], sp.vertex_normals(v, faces)[front]
        inner = np.flatnonzero(cm.in_window(p, cm.SHRINK_MM))
        a, b = tree.query(p[inner])[1], cKDTree(p).query(goal[inner_t])[1]
        pick = np.concatenate([inner, b])
        n = np.concatenate([goal_n[a], pn[b]])
        res = ((p[pick] - np.concatenate([goal[a], goal[inner_t]])) * n).sum(1)
        if i == iterations:
            return v, float(np.sqrt((res ** 2).mean()))
        w = ((n * np.concatenate([pn[inner], goal_n[inner_t]])).sum(1) > 0.5).astype(float)
        w /= np.sqrt(w.sum())
        j = np.hstack([np.einsum("ilc,lc->li", basis[:, front[pick]] * 1000 @ r.T, n), np.cross(p[pick], n), n]) * w[:, None]
        step = np.linalg.lstsq(np.vstack([j, np.eye(20, 26) * np.sqrt(ridge)]), -np.concatenate([res * w, np.sqrt(ridge) * c]), rcond=None)[0]
        step *= min(1.0, 1.0 / np.abs(step[:20]).max(), 0.1 / np.linalg.norm(step[20:23]))
        c = np.clip(c + step[:20], -3, 3)
        d = pf.rodrigues(step[20:23])
        r, t = d @ r, d @ t + step[23:]


def closest(points, normals, v, faces, candidates):
    """Closest triangle and barycentrics among `candidates` that face the same way."""
    from scipy.spatial import cKDTree
    f = faces[candidates]
    tri = v[f]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    near = cKDTree(tri.mean(1)).query(points, k=16)[1]
    best = np.full(len(points), np.inf)
    out_t, out_b = np.zeros(len(points), int), np.zeros((len(points), 3))
    for q in near.T:
        a, e1, e2 = tri[q, 0], tri[q, 1] - tri[q, 0], tri[q, 2] - tri[q, 0]
        d = points - a
        d11, d12, d22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
        p1, p2 = (d * e1).sum(1), (d * e2).sum(1)
        det = np.maximum(d11 * d22 - d12 ** 2, 1e-18)
        b1, b2 = (d22 * p1 - d12 * p2) / det, (d11 * p2 - d12 * p1) / det
        w = np.clip(np.stack([1 - b1 - b2, b1, b2], axis=1), 0, 1)
        w /= w.sum(1, keepdims=True)  # exact inside, close enough on borders
        gap = np.linalg.norm(np.einsum("lk,lkc->lc", w, tri[q]) - points, axis=1)
        better = (gap < best) & ((fn[q] * normals).sum(1) > 0.3)
        best[better], out_t[better], out_b[better] = gap[better], candidates[q[better]], w[better]
    return np.where(np.isfinite(best), out_t, -1), out_b


_work = None


def run_work(job):
    return _work(*job)


def main():
    global _work
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--gnm-npz", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    import cross_model_fit as cm
    import head_detail_probe as hd
    import torch
    from mhr_face import LANDMARKS
    from mhr_measure import Rig

    rng = np.random.default_rng(SEED)
    rig = Rig(args.assets)
    prn, faces = LANDMARKS["prn"], rig.faces
    heads = lambda c: rig.forward(np.zeros((len(c), 27)), c)[0]  # noqa: E731
    neutral = heads(np.zeros((1, 20)))[0]
    basis = heads(np.eye(20)) - neutral
    shape = lambda c: neutral + np.einsum("i,ivc->vc", c, basis)  # noqa: E731
    test_name = "gnm" if args.gnm_npz else "anny"
    models = cm.build_fitters(sorted({"anny", test_name}), argparse.Namespace(npz=args.gnm_npz, mhr_assets=args.assets))

    def sample(name):
        if name == "mhr":
            return heads(np.clip(rng.standard_normal((1, 20)), -3, 3))[0]
        m = models[name]
        c = np.clip(rng.standard_normal(m.dims) * (1 / 3 if name == "anny" else 1.0), -m.bound, m.bound)
        with torch.no_grad():
            return m.forward(torch.as_tensor(c)).numpy()

    mesh_of = {"mhr": (faces, prn), **{k: (np.asarray(m.faces), m.tip) for k, m in models.items()}}
    people = [(role, name, sample(name)) for role, name, n in (
        ("calibration", "mhr", CALIBRATION), ("calibration", "anny", CALIBRATION), ("tuning", "mhr", TUNING),
        ("tuning", "anny", TUNING), ("test", test_name, TEST)) for _ in range(n)]
    jobs, used = [], []
    for _, name, v in people:
        f, tip = mesh_of[name]
        f = f[(v[:, 1] > v[tip, 1] - 0.3)[f].all(1)]
        centre = v[tip] - [0, 0, 0.05]
        for yaw in probe.YAWS:
            jobs.append((v, f, centre, {**probe.camera(rng, yaw), "centre": centre}, args.model))
        used.append(f)

    def goal_of(i):
        _, name, v = people[i]
        f, tip = mesh_of[name]
        mm = hd.face_frame(v, tip)
        keep = hd.visible_vertices(mm, f)
        return mm[keep], sp.vertex_normals(mm, f)[keep]

    goals = [goal_of(i) for i in range(len(people))]
    with ProcessPoolExecutor(args.workers) as pool:
        seen = list(pool.map(probe.photograph, jobs, chunksize=4))
        anny = [i for i, p in enumerate(people) if p[0] == "calibration" and p[1] == "anny"]
        fitted = list(pool.map(register, *zip(*[(neutral, basis, faces, prn, *goals[i]) for i in anny])))
    emit("detection", images=len(jobs), found=sum(s is not None for s in seen))
    emit("registration", source="mhr", target="anny", cases=len(anny), rmsMmMean=float(np.mean([e for _, e in fitted])), rmsMmMax=float(np.max([e for _, e in fitted])))
    registered = {i: v / 1000 + people[i][2][mesh_of["anny"][1]] for i, (v, _) in zip(anny, fitted)}

    # Calibration shots, every landmark expressed on the MHR surface.
    front = hd.visible_vertices(hd.face_frame(neutral, prn), faces)
    near = np.flatnonzero(front[faces].any(1) | (np.abs(neutral[faces].mean(1) - neutral[prn]).max(1) < 0.10))
    shots = {"mhr": [], "anny": []}
    worlds = {}
    for i, (role, name, v) in enumerate(people):
        if role != "calibration":
            continue
        worlds[i] = registered.get(i, v)
        for k in range(3):
            s, cam = seen[3 * i + k], jobs[3 * i + k][3]
            if s is None:
                continue
            uv, tri, bary = s
            if name == "mhr":
                back = np.flatnonzero((v[:, 1] > v[prn, 1] - 0.3)[faces].all(1))
                tri = np.where(tri >= 0, back[tri], -1)
            else:
                f, hit = used[i], tri >= 0
                p = np.einsum("lk,lkc->lc", bary[hit], v[f[tri[hit]]])
                n = np.einsum("lk,lkc->lc", bary[hit], sp.vertex_normals(v, f)[f[tri[hit]]])
                tri, bary = np.full(len(tri), -1), np.zeros_like(bary)
                tri[hit], bary[hit] = closest(p, n, worlds[i], faces, near)
            shots[name].append((i, cam, (uv, tri, bary)))
    corr = {"mhr": probe.calibrate(shots["mhr"], worlds, faces, neutral),
            "mhr+anny": probe.calibrate(shots["mhr"] + shots["anny"], worlds, faces, neutral)}
    for name, c in corr.items():
        emit("landmarks", calibration=name, used=[int(np.isfinite(s).sum()) for s in c.sigma],
             sigmaMmMedian=[float(np.median(s[np.isfinite(s)])) for s in c.sigma])

    zero = measure3(neutral, faces, prn)
    grad = np.stack([(measure3(neutral + b, faces, prn) - measure3(neutral - b, faces, prn)) / 2 for b in basis], axis=1)
    marks = {k: (c.points(neutral, faces), c.points(basis, faces)) for k, c in corr.items()}

    def solve(i, measured, calibration=None, views=3, inflation=None):
        """calibration None: hand measurements only. The measurement model is
        linear, so one correction round re-anchors it at the first solution."""
        if calibration:
            uv = [s[0] for s in seen[3 * i:3 * i + views]]
        goal = measured
        for _ in range(2):
            if calibration:
                c = pf.fit(corr[calibration], *marks[calibration], uv, [IMAGE] * views, distance=probe.ASSUMED_DISTANCE,
                           inflation=inflation, measured=goal, measure_rows=(zero, grad))["coefficients"]
            else:
                c = pf.fit_measurements(goal, (zero, grad))
            goal = measured - (measure3(shape(c), faces, prn) - zero - grad @ c)
        return c

    def score(i, mesh):
        mm = hd.face_frame(mesh, prn)
        keep = hd.visible_vertices(mm, faces)
        return probe.surface_error_mm(mm[keep], sp.vertex_normals(mm, faces)[keep], *goals[i])

    def ready(role):
        return [i for i, p in enumerate(people) if p[0] == role and all(s is not None for s in seen[3 * i:3 * i + 3])]

    def work(i, measured, *how):
        return score(i, neutral if how == ("mean",) else shape(solve(i, measured, *how)))

    # Fork so the workers inherit the meshes; results do not depend on the pool.
    _work = work
    torch.set_num_threads(1)
    solver = ProcessPoolExecutor(args.workers, mp_context=multiprocessing.get_context("fork"))
    batch = lambda jobs: list(solver.map(run_work, jobs))  # noqa: E731
    tape = {i: measure3(people[i][2], *mesh_of[people[i][1]]) for i in ready("tuning") + ready("test")}
    best = {}
    alone = np.array(batch([(i, tape[i]) for i in ready("tuning")]))
    for name in corr:
        mean = {}
        for inflation in probe.INFLATIONS:
            # Relative to measurements alone, so both models count equally.
            ratio = np.array(batch([(i, tape[i], name, 3, inflation) for i in ready("tuning")])) / alone
            mean[inflation] = float(ratio.mean())
        best[name] = min(mean, key=mean.get)
        emit("tuning", calibration=name, errorRatioToMeasurementsOnly=mean, chosen=best[name])

    noise = {i: rng.normal(0, 0.001, 3) for i in ready("test")}
    for reading_error in (False, True):
        value = {i: tape[i] + (noise[i] if reading_error else 0) for i in ready("test")}
        rows = {"mean_face": batch([(i, m, "mean") for i, m in value.items()]), "measurements_only": batch(list(value.items()))}
        for key, name, views in (("three_views_old_calibration", "mhr", 3), ("front_only", "mhr+anny", 1), ("three_views", "mhr+anny", 3)):
            rows[key] = batch([(i, m, name, views, best[name]) for i, m in value.items()])
        ref = np.array(rows["measurements_only"])
        for key, e in rows.items():
            e = np.array(e)
            emit("result", targets=test_name, readingErrorMm=float(reading_error), variant=key, cases=len(e), meanMm=float(e.mean()), maxMm=float(e.max()),
                 reductionVsMeasurementsOnly=float(1 - e.mean() / ref.mean()), betterThanMeasurementsOnly=int((e < ref).sum()))
        if not reading_error:
            e = np.array(rows["three_views"])
            gain, better = float(1 - e.mean() / ref.mean()), int((e < ref).sum())
            emit("gate" if test_name == "gnm" else "smoke", targets=test_name, reduction=gain, better=better, cases=len(e),
                 required={"reduction": PASS_REDUCTION, "better": PASS_FACES, "cases": TEST},
                 passed=bool(len(e) == TEST and gain >= PASS_REDUCTION and better >= PASS_FACES))


if __name__ == "__main__":
    main()
