"""Fit the 20 MHR head identity coefficients to 2D face landmarks (Issue #58 step 4).

Pure geometry on arrays: nothing here opens, stores or sends images. The
caller supplies MediaPipe Face Landmarker pixel positions (first 468 of
478, the iris points are not used) for one or more views of one neutral
face. MediaPipe's relative depth is deliberately NOT used: in the #55
experiments a depth-scale error was absorbed as identity shape.

Frames and units: mesh in metres, +Y up, +Z forward (tools/mhr_measure.py,
rest pose, so the head does not turn relative to the body). Camera frame:
x right, y up, camera at the origin looking along -Z. Pixels: u right,
v down, principal point at the image centre, square pixels, no lens
distortion.

Unknowns: head coefficients c (unit-variance prior, clipped to +-3), one
focal length per shot set (free), and rotation + translation per view.
Overall size and focal length cannot be separated from images alone, so
camera distance gets a soft prior and absolute size comes from the
coefficient prior, or from hand measurements (for example face width).
"""
from dataclasses import dataclass

import numpy as np

N_LANDMARKS = 468
MIN_SIGMA_MM = 0.5
BINS = (("front", -12.0, 12.0), ("left", -60.0, -12.0), ("right", 12.0, 60.0))


def yaw_bin(yaw_deg):
    for i, (_, lo, hi) in enumerate(BINS):
        if lo <= yaw_deg <= hi:
            return i
    return None


@dataclass
class Correspondence:
    """Where each landmark sits on the MHR surface, and how reliable it is.

    tri (468,): triangle index, bary (468, 3): barycentric position,
    sigma (bins, 468): robust image-plane spread in mm per yaw bin, inf = unused.
    """
    tri: np.ndarray
    bary: np.ndarray
    sigma: np.ndarray

    def points(self, v, faces):
        return np.einsum("lk,...lkc->...lc", self.bary, v[..., faces[self.tri], :])


def rodrigues(w):
    theta = np.linalg.norm(w)
    if theta < 1e-12:
        return np.eye(3)
    k = skew(w / theta)
    return np.eye(3) + np.sin(theta) * k + (1 - np.cos(theta)) * k @ k


def skew(w):
    return np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])


def yaw_of(r):
    """Head yaw in degrees; positive when the face turns to +x in the image."""
    return float(np.degrees(np.arctan2(r[0, 2], r[2, 2])))


def project(p, focal, size):
    d = -p[:, 2]
    return np.stack([size[0] / 2 + focal * p[:, 0] / d, size[1] / 2 - focal * p[:, 1] / d], axis=1)


def initial_pose(x, uv, w, focal, size):
    """Weak-perspective pose from weighted 2D-3D correspondences."""
    s = w / w.sum()
    mx, mu = s @ x, s @ uv
    q = np.stack([uv[:, 0] - mu[0], -(uv[:, 1] - mu[1])], axis=1)
    a = np.linalg.lstsq((x - mx) * np.sqrt(s)[:, None], q * np.sqrt(s)[:, None], rcond=None)[0].T
    scale = 0.5 * (np.linalg.norm(a[0]) + np.linalg.norm(a[1]))
    m = np.vstack([a, np.cross(a[0], a[1]) / max(scale, 1e-12)]) / scale
    u, _, vt = np.linalg.svd(m)
    r = u @ np.diag([1, 1, np.sign(np.linalg.det(u @ vt))]) @ vt
    depth = focal / scale
    t = np.array([(mu[0] - size[0] / 2) / scale, -(mu[1] - size[1] / 2) / scale, -depth]) - r @ mx
    return r, t


def fit(corr, neutral, basis, uv, sizes, distance=1.5, distance_rel_sigma=0.15,
        prior=1.0, inflation=1.0, measured=None, measure_rows=None, iterations=25):
    """neutral (468, 3) and basis (20, 468, 3): landmark surface points in metres.
    uv: list of (468, 2) pixels; sizes: list of (width_px, height_px).
    inflation multiplies every landmark sigma: detector errors are correlated
    between neighbouring landmarks, so 468 points are not 468 independent facts.
    measured: optional hand measurements (m,) in metres, with measure_rows =
    (values (m,) at c=0, gradient (m, 20)) and a 1 mm sigma each.
    Returns dict with coefficients, rotations, translations, focal, rmsMm."""
    n_views, k = len(uv), len(basis)
    c = np.zeros(k)
    front = np.where(np.isfinite(corr.sigma[0]), 1.0 / np.maximum(corr.sigma[0], MIN_SIGMA_MM) ** 2, 0.0)
    # With distance fixed at its prior mean, the first view's scale sets the focal length.
    r0, t0 = initial_pose(neutral, uv[0], front, 1000.0, sizes[0])
    focal = 1000.0 * distance / max(-(r0 @ (front / front.sum() @ neutral) + t0)[2], 1e-6)
    poses = [initial_pose(neutral, u, front, focal, s) for u, s in zip(uv, sizes)]
    log_f = np.log(focal)
    centre = front / front.sum() @ neutral
    n = k + 1 + 6 * n_views
    lam = 1e-3

    def system(c, log_f, poses, jac=True):
        f = np.exp(log_f)
        x = neutral + np.einsum("i,ilc->lc", c, basis)
        rows, res, sq = [], [], []
        for i, (r, t) in enumerate(poses):
            b = yaw_bin(yaw_of(r))
            if b is None:
                b = 1 if yaw_of(r) < 0 else 2
            sigma = np.maximum(corr.sigma[b], MIN_SIGMA_MM)
            use = np.isfinite(sigma)
            rx = x[use] @ r.T
            p = rx + t
            d = -p[:, 2]
            mm = 1000.0 * d / f  # millimetres on the face per pixel
            e = (project(p, f, sizes[i]) - uv[i][use]) * mm[:, None]
            s = sigma[use] * inflation
            huber = np.sqrt(np.minimum(1.0, 2.0 / np.maximum(np.linalg.norm(e, axis=1) / sigma[use], 1e-9)))
            g = huber / s
            sq.append((np.linalg.norm(e, axis=1) ** 2, use))
            res.append((e * g[:, None]).reshape(-1))
            if not jac:
                continue
            m = len(p)
            jp = np.zeros((m, 2, 3))  # mm per metre of camera-frame motion
            jp[:, 0, 0] = 1000.0
            jp[:, 1, 1] = -1000.0
            jp[:, 0, 2] = 1000.0 * p[:, 0] / d
            jp[:, 1, 2] = -1000.0 * p[:, 1] / d
            j = np.zeros((m, 2, n))
            j[:, :, :k] = np.einsum("lab,ilb->lai", jp, basis[:, use] @ r.T)
            j[:, 0, k] = 1000.0 * p[:, 0]
            j[:, 1, k] = -1000.0 * p[:, 1]
            o = k + 1 + 6 * i
            for a in range(3):
                j[:, :, o + a] = np.einsum("lab,lb->la", jp, np.cross(np.eye(3)[a], rx))
            j[:, :, o + 3:o + 6] = jp
            rows.append((j * g[:, None, None]).reshape(-1, n))
        extra_r, extra_j = [c / prior], [np.eye(k, n) / prior]
        for i, (r, t) in enumerate(poses):
            depth = -(r @ centre + t)[2]
            extra_r.append([np.log(depth / distance) / distance_rel_sigma])
            row = np.zeros((1, n))
            row[0, k + 1 + 6 * i + 5] = -1.0 / depth / distance_rel_sigma
            extra_j.append(row)
        if measured is not None:
            extra_r.append((measure_rows[0] + measure_rows[1] @ c - measured) * 1000.0)
            row = np.zeros((len(measured), n))
            row[:, :k] = measure_rows[1] * 1000.0
            extra_j.append(row)
        res = np.concatenate(res + [np.ravel(q) for q in extra_r])
        return res, (np.vstack(rows + extra_j) if jac else None), sq

    res, jac, sq = system(c, log_f, poses)
    for _ in range(iterations):
        h = jac.T @ jac
        step = np.linalg.solve(h + lam * np.diag(np.diag(h)), -jac.T @ res)
        trial_c = np.clip(c + step[:k], -3.0, 3.0)
        trial_poses = [(rodrigues(step[k + 1 + 6 * i:k + 4 + 6 * i]) @ r, t + step[k + 4 + 6 * i:k + 7 + 6 * i])
                       for i, (r, t) in enumerate(poses)]
        trial_f = log_f + step[k]
        if all(-(r @ centre + t)[2] > 0.2 for r, t in trial_poses):
            new, _, _ = system(trial_c, trial_f, trial_poses, jac=False)
            if new @ new < res @ res:
                done = res @ res - new @ new < 1e-6 * (res @ res)
                c, log_f, poses, lam = trial_c, trial_f, trial_poses, lam * 0.3
                res, jac, sq = system(c, log_f, poses)
                if done:
                    break
                continue
        lam *= 10.0
        if lam > 1e8:
            break
    return {"coefficients": c, "focal": float(np.exp(log_f)), "poses": poses,
            "rmsMm": float(np.sqrt(np.concatenate([q for q, _ in sq]).mean()))}


def fit_measurements(measured, measure_rows, prior=1.0):
    """Most probable coefficients from hand measurements alone (same prior and
    1 mm sigma as in fit)."""
    g = measure_rows[1] * 1000.0
    k = g.shape[1]
    r = (measured - measure_rows[0]) * 1000.0
    return np.clip(np.linalg.solve(g.T @ g + np.eye(k) / prior ** 2, g.T @ r), -3.0, 3.0)
