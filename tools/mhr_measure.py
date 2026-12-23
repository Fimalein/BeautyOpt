"""MHR body measurements and parameter layout shared by Issue #58 step 2 and the local studio.

Rest-pose measurements on MHR LOD1 in metres, in the normalised frame of
tests/body_model_probe.py (+Y up, floor at y=0). Definitions and their
limitations are documented in docs/m14-named-controls.md. Synthetic or
user-entered parameters only; nothing here reads images or files of people.

Normalised body vector z (27): 20 body identity coefficients (MHR README:
zero-mean, unit variance) followed by the 7 SCALES divided by their
upstream limit (so each is in [-1, 1]). Neck length and the 20 head
identity coefficients are separate inputs of Rig.forward.
"""
import numpy as np
import torch

SCALES = ("scale_spine_length", "scale_shoulder_width", "scale_uparms", "scale_lowarms",
          "scale_hip_width", "scale_uplegs", "scale_lowlegs")
CONTROLLED = ("stature", "crotchHeight", "hipGirth", "waistGirth", "chestGirth", "shoulderWidth", "armLength")
MEASURES = CONTROLLED + ("armpitHeight", "waistMinGirth", "chestMaxGirth")

class Rig:
    def __init__(self, assets, lod=1):
        from mhr import MHR
        rig = np.load(assets / "rig.npz")
        self.names = [str(n) for n in rig["parameter_names"]]
        joints = [str(n) for n in rig["joint_names"]]
        self.joint = {n: joints.index(n) for n in ("c_spine1", "c_spine2", "l_upleg", "r_upleg", "l_uparm", "r_uparm", "l_lowarm", "r_lowarm", "l_wrist", "r_wrist")}
        limits = {int(i): float(hi) for i, lo, hi in zip(rig["limit_parameter_index"], rig["limit_min"], rig["limit_max"])}
        self.scale_index = [self.names.index(n) for n in SCALES]
        self.scale_limit = np.array([limits[i] for i in self.scale_index])
        assert (self.scale_limit > 0).all()
        self.neck_index = self.names.index("scale_neck_length")
        self.neck_limit = limits[self.neck_index]
        self.model = MHR.from_files(folder=assets, device=torch.device("cpu"), lod=lod)
        self.faces = np.asarray(self.model.faces.cpu())
        self.slicer = Slicer(self.faces)

    def forward(self, z, head=None, neck=None):
        """z: (n, 27) normalised body vector; head: (n, 20) head identity; neck: (n,)
        scale_neck_length in its own units (limit self.neck_limit).
        Returns vertices (n, V, 3) and joints (n, J, 3) in metres, floored."""
        z = np.atleast_2d(z)
        identity = torch.zeros(len(z), 45)
        identity[:, :20] = torch.as_tensor(z[:, :20], dtype=torch.float32)
        if head is not None:
            identity[:, 20:40] = torch.as_tensor(np.atleast_2d(head), dtype=torch.float32)
        params = torch.zeros(len(z), 204)
        scales = z[:, 20:] * self.scale_limit
        params[:, self.scale_index] = torch.as_tensor(scales, dtype=torch.float32)
        if neck is not None:
            params[:, self.neck_index] = torch.as_tensor(np.broadcast_to(neck, (len(z),)).copy(), dtype=torch.float32)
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
