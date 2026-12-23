"""Cross-model face expressiveness (Issue #56 follow-up to gate 4).

Question: can a model's face parameters reproduce faces sampled from
another statistical head model? Targets are synthetic GNM Head faces
(the only scan-derived head model here with a rich identity space).
No images, measurements or personal meshes are used.

Usage (CI):
  python tests/cross_model_fit.py --targets gnm --npz gnm_head.npz \
      --mhr-assets DIR --fit gnm,mhr20,mhr45,anny
Local development without GNM weights:
  python tests/cross_model_fit.py --targets mhr --mhr-assets DIR --fit mhr20,anny

Method:
- Every mesh is put in the gate-4 face frame: metres to millimetres, +Y up,
  +Z forward, origin at the neutral nose-tip vertex of its own model.
- Target points: front-visible vertices of the target inside the gate-4
  window (tests/head_detail_probe.py), with vertex normals.
- Source points: vertices visible on the fitted model's neutral face,
  with a 15 mm margin around the window.
- Fitted: a similarity transform (scale, rotation, translation) plus the
  model's face coefficients, bounded with tanh (GNM/MHR +-3, Anny +-1).
- Loss: symmetric point-to-plane distance between the point sets. Nearest
  neighbours are recomputed every step. Each direction is restricted to
  a window shrunk by 10 mm, so cropped borders are not penalised. A
  1e-3 ridge on the normalised coefficients keeps the optimisation
  bounded.
- Baseline: the same fit with coefficients fixed at 0 (neutral face,
  similarity only).
- Control: fitting GNM itself (all 170 head dims) to GNM targets gives
  the residual left by this discretised metric and optimiser. A model
  can only be judged against that floor, not against zero.

Reported residual: RMS of point-to-plane distance over both directions,
in mm. Mesh density, eyeball geometry and mouth seams differ between
models and are part of the residual. This is a geometric expressiveness
test on synthetic data, not a realism, accuracy or attractiveness claim.
"""
import argparse
import importlib.util
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


head = load("head_detail_probe")
body = head.body

SEED = 20261220
TARGETS = 8
BASE_STEPS = 100
FIT_STEPS = 200
SHRINK_MM = 10.0
MARGIN_MM = 15.0
RIDGE = 1e-3


def to_frame(v, model):
    """Torch or numpy vertices to metres, +Y up, +Z forward (no centring)."""
    if model == "anny":
        return torch.stack([v[:, 0], v[:, 2], -v[:, 1]], dim=1) if torch.is_tensor(v) else np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
    if model == "mhr":
        return v / 100.0
    return v


def vertex_normals(v, faces):
    tri = v[faces]
    n = torch.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0], dim=1)
    out = torch.zeros_like(v).index_add_(0, faces.reshape(-1), n.repeat_interleave(3, dim=0))
    return out / out.norm(dim=1, keepdim=True).clamp_min(1e-12)


def in_window(p, shrink):
    return ((p[:, 0] >= head.WINDOW_X_MM[0] + shrink) & (p[:, 0] <= head.WINDOW_X_MM[1] - shrink)
            & (p[:, 1] >= head.WINDOW_Y_MM[0] + shrink) & (p[:, 1] <= head.WINDOW_Y_MM[1] - shrink))


def rodrigues(r):
    theta = r.norm().clamp_min(1e-12)
    k = r / theta
    kx = torch.zeros(3, 3, dtype=r.dtype)
    kx[0, 1], kx[0, 2], kx[1, 0], kx[1, 2], kx[2, 0], kx[2, 1] = -k[2], k[1], k[2], -k[0], -k[1], k[0]
    return torch.eye(3, dtype=r.dtype) + torch.sin(theta) * kx + (1 - torch.cos(theta)) * kx @ kx


class Fitter:
    """Differentiable face model in the face frame (millimetres)."""

    def __init__(self, name, forward, dims, bound, faces):
        self.name, self.forward, self.dims, self.bound = name, forward, dims, bound
        self.faces = torch.as_tensor(faces, dtype=torch.long)
        with torch.no_grad():
            v = forward(torch.zeros(dims, dtype=torch.float64)).numpy()
        floored = v - [0.0, v[:, 1].min(), 0.0]  # body head mask expects floor at y=0
        region = body.head_mask(floored) if name != "gnm" else np.ones(len(v), bool)
        self.tip, _ = head.nose_tip(floored, region)
        v_mm = head.face_frame(v, self.tip)
        saved = head.WINDOW_X_MM, head.WINDOW_Y_MM
        head.WINDOW_X_MM = (saved[0][0] - MARGIN_MM, saved[0][1] + MARGIN_MM)
        head.WINDOW_Y_MM = (saved[1][0] - MARGIN_MM, saved[1][1] + MARGIN_MM)
        try:
            self.source = torch.as_tensor(np.flatnonzero(head.visible_vertices(v_mm, faces)), dtype=torch.long)
        finally:
            head.WINDOW_X_MM, head.WINDOW_Y_MM = saved

    def points(self, coeff):
        v = self.forward(coeff)
        v_mm = (v - v[self.tip]) * 1000.0
        return v_mm, vertex_normals(v_mm, self.faces)


def residual(src, src_n, tgt, tgt_n):
    """Point-to-plane residuals in both directions, inside the shrunk window."""
    with torch.no_grad():
        t_sel = in_window(tgt, SHRINK_MM)
        s_sel = in_window(src, SHRINK_MM)
        nn_t = torch.cdist(tgt[t_sel], src).argmin(dim=1)
        nn_s = torch.cdist(src[s_sel], tgt).argmin(dim=1)
    q, p = tgt[t_sel], src[nn_t]
    a = ((q - p) * src_n[nn_t]).sum(dim=1)
    p2, q2 = src[s_sel], tgt[nn_s]
    b = ((p2 - q2) * tgt_n[nn_s]).sum(dim=1)
    return torch.cat([a, b])


def fit(fitter, tgt, tgt_n, shape=True, init=None):
    z = torch.zeros(fitter.dims, dtype=torch.float64, requires_grad=shape)
    log_s = torch.zeros(1, dtype=torch.float64, requires_grad=True)
    rot = torch.full((3,), 1e-6, dtype=torch.float64, requires_grad=True)
    trans = torch.zeros(3, dtype=torch.float64, requires_grad=True)
    if init is not None:
        with torch.no_grad():
            log_s.copy_(init[0]), rot.copy_(init[1]), trans.copy_(init[2])
    params = [log_s, rot, trans] + ([z] if shape else [])
    opt = torch.optim.Adam(params, lr=0.02)
    steps = FIT_STEPS if shape else BASE_STEPS
    for _ in range(steps):
        opt.zero_grad()
        coeff = fitter.bound * torch.tanh(z)
        v_mm, n = fitter.points(coeff)
        r = rodrigues(rot)
        src = torch.exp(log_s) * v_mm[fitter.source] @ r.T + trans
        src_n = n[fitter.source] @ r.T
        res = residual(src, src_n, tgt, tgt_n)
        loss = (res ** 2).mean() + RIDGE * ((coeff / fitter.bound) ** 2).sum()
        loss.backward()
        opt.step()
    with torch.no_grad():
        coeff = fitter.bound * torch.tanh(z)
        v_mm, n = fitter.points(coeff)
        r = rodrigues(rot)
        src = torch.exp(log_s) * v_mm[fitter.source] @ r.T + trans
        res = residual(src, n[fitter.source] @ r.T, tgt, tgt_n)
    rms = float(res.pow(2).mean().sqrt())
    return rms, (log_s.detach(), rot.detach(), trans.detach()), float(torch.exp(log_s))


def gnm_model(npz):
    from gnm.shape import gnm_numpy

    model = gnm_numpy.GNM.from_custom_file(str(npz))
    names = list(model.identity_names)
    head_dims = np.array([i for i, n in enumerate(names) if not any(k in n.lower() for k in ("eye", "teeth", "tooth"))])
    template = torch.as_tensor(np.asarray(model.template_vertex_positions), dtype=torch.float64)
    basis = torch.as_tensor(np.asarray(model.vertex_identity_basis), dtype=torch.float64)
    assert basis.shape == (model.identity_dim, model.num_vertices, 3), basis.shape

    def linear(coeff_head):
        full = torch.zeros(model.identity_dim, dtype=torch.float64)
        full = full.index_put((torch.as_tensor(head_dims),), coeff_head)
        return template + torch.einsum("i,ivc->vc", full, basis)

    # At zero rotation and expression, GNM is linear in identity; check it.
    rng = np.random.default_rng(1)
    probe = np.clip(rng.standard_normal(head_dims.size), -3, 3)
    full = np.zeros(model.identity_dim)
    full[head_dims] = probe
    reference = np.asarray(model(full, np.zeros(model.expression_dim), np.zeros((model.num_joints, 3)), np.zeros(3)))
    error = np.abs(linear(torch.as_tensor(probe)).numpy() - reference).max()
    assert error < 1e-6, f"GNM linear evaluation differs by {error} m"
    return linear, int(head_dims.size), np.asarray(model.triangles, dtype=np.int64)


def build_fitters(names, args):
    fitters = {}
    for name in names:
        if name == "gnm":
            linear, dims, faces = gnm_model(args.npz)
            fitters[name] = Fitter("gnm", linear, dims, 3.0, faces)
        elif name in ("mhr20", "mhr45"):
            from mhr import MHR

            model = MHR.from_files(folder=args.mhr_assets, device=torch.device("cpu"), lod=1).double()
            n_id = model.get_num_identity_blendshapes()
            pose = torch.zeros(1, 204, dtype=torch.float64)
            expr = torch.zeros(1, model.get_num_face_expression_blendshapes(), dtype=torch.float64)
            active = torch.arange(20, 40) if name == "mhr20" else torch.arange(n_id)

            def forward(coeff, model=model, active=active, n_id=n_id, pose=pose, expr=expr):
                identity = torch.zeros(n_id, dtype=torch.float64).index_put((active,), coeff)
                v, _ = model(identity[None], pose, expr)
                return to_frame(v[0], "mhr")

            fitters[name] = Fitter("mhr", forward, int(active.numel()), 3.0, np.asarray(model.faces.cpu()))
            fitters[name].name = name
        elif name == "anny":
            import anny

            model = anny.Anny(local_changes="default").to(dtype=torch.float64)
            prefixes = ("nose", "mouth", "chin", "eyebrows", "forehead", "head", "l-eye", "r-eye", "l-ear", "r-ear", "l-cheek", "r-cheek")
            labels = [label for label in model.local_change_labels if label.startswith(prefixes)]
            pose = torch.eye(4, dtype=torch.float64)[None, None].repeat(1, model.bone_count, 1, 1)
            pheno = {k: torch.tensor([0.5], dtype=torch.float64) for k in model.phenotype_labels}

            def forward(coeff, model=model, labels=labels, pose=pose, pheno=pheno):
                local = {label: coeff[i:i + 1] for i, label in enumerate(labels)}
                out = model(pose_parameters=pose, phenotype_kwargs=pheno, local_changes_kwargs=local)
                return to_frame(out["vertices"][0], "anny")

            fitters[name] = Fitter("anny", forward, len(labels), 1.0, np.asarray(model.faces))
        else:
            raise SystemExit(f"unknown fitter {name}")
    return fitters


def targets(args):
    rng = np.random.default_rng(SEED)
    if args.targets == "gnm":
        linear, dims, faces = gnm_model(args.npz)
        neutral = linear(torch.zeros(dims, dtype=torch.float64)).numpy()
        tip, _ = head.nose_tip(neutral, np.ones(len(neutral), bool))
        sample = lambda: linear(torch.as_tensor(np.clip(rng.standard_normal(dims), -3, 3))).numpy()  # noqa: E731
    else:  # mhr head coefficients, for local development without GNM weights
        from mhr import MHR

        model = MHR.from_files(folder=args.mhr_assets, device=torch.device("cpu"), lod=1)
        faces = np.asarray(model.faces.cpu())

        def evaluate(identity):
            with torch.no_grad():
                v, _ = model(torch.as_tensor(identity, dtype=torch.float32)[None], torch.zeros(1, 204), torch.zeros(1, 72))
            return to_frame(v[0].double().numpy(), "mhr")

        neutral = evaluate(np.zeros(45))
        tip, _ = head.nose_tip(neutral - [0.0, neutral[:, 1].min(), 0.0], body.head_mask(neutral - [0.0, neutral[:, 1].min(), 0.0]))

        def sample():
            identity = np.zeros(45)
            identity[20:40] = np.clip(rng.standard_normal(20), -3, 3)
            return evaluate(identity)

    face_t = torch.as_tensor(faces, dtype=torch.long)
    out = []
    for _ in range(args.targets_count):
        v_mm = head.face_frame(sample(), tip)
        visible = head.visible_vertices(v_mm, faces)
        v = torch.as_tensor(v_mm, dtype=torch.float64)
        n = vertex_normals(v, face_t)
        out.append((v[visible], n[visible]))
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--targets", choices=["gnm", "mhr"], required=True)
    parser.add_argument("--npz", type=Path)
    parser.add_argument("--mhr-assets", type=Path)
    parser.add_argument("--fit", default="gnm,mhr20,mhr45,anny")
    parser.add_argument("--targets-count", type=int, default=TARGETS)
    args = parser.parse_args()
    torch.manual_seed(SEED)
    goal = targets(args)
    fitters = build_fitters(args.fit.split(","), args)
    for name, fitter in fitters.items():
        rows = []
        for i, (tgt, tgt_n) in enumerate(goal):
            base, init, _ = fit(fitter, tgt, tgt_n, shape=False)
            full, _, scale = fit(fitter, tgt, tgt_n, shape=True, init=init)
            rows.append({"target": i, "neutralRmsMm": base, "fittedRmsMm": full, "scale": scale})
            body.emit("cross_fit_case", {"targets": args.targets, "fitter": name, **rows[-1]})
        base = np.array([r["neutralRmsMm"] for r in rows])
        full = np.array([r["fittedRmsMm"] for r in rows])
        body.emit("cross_fit", {
            "targets": args.targets, "fitter": name, "dims": fitter.dims, "cases": len(rows),
            "sourcePoints": int(fitter.source.numel()),
            "neutralRmsMeanMm": float(base.mean()), "fittedRmsMeanMm": float(full.mean()),
            "fittedRmsMaxMm": float(full.max()),
            "meanReduction": float(((base - full) / base).mean()),
        })


if __name__ == "__main__":
    main()
