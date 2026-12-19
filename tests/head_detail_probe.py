"""Gate 4 of Issue #56: compare frontal face detail of Anny, MHR and GNM Head.

Synthetic parameters only. No images, measurements or personal meshes.

Usage:
  python tests/head_detail_probe.py anny
  python tests/head_detail_probe.py mhr --assets DIR --lod 1
  python tests/head_detail_probe.py gnm --npz PATH/gnm_head.npz

Method (identical for every model):
1. Normalise to metres, +Y up, +Z forward (tests/body_model_probe.py).
   GNM Head is assumed to already be metres, +Y up, +Z forward; the nose
   check below fails loudly if that assumption is wrong.
2. Head region: the body-model head mask, or the whole GNM head mesh.
   Nose tip: on the neutral mesh, the forward-most head-region vertex
   within 20 mm of the head midline; it must lie 40-85 % up the head
   region. The same vertex index anchors every random sample (shared
   topology), so an extreme chin cannot be mistaken for the nose.
3. Orthographic depth raster looking along -Z over a fixed face window
   x in [-70, 70] mm, y in [-80, 60] mm around the nose tip, 2 mm pixels.
   Only surfaces visible from the front count, so mouth interior, teeth
   and hidden eyeball parts are excluded the same way for every model.
4. Neutral detail: vertices visible from the front inside the window
   (within 1 mm of the front-most depth of a separate 0.5 mm raster),
   triangles with all vertices visible, and their median edge length.
5. Variation: 64 seeded random shapes, depth relative to the nose tip on
   pixels hit in every sample. Report per-pixel depth std (median, p90)
   and the number of principal components that explain 95 % of depth
   variance (capped by the sampled dimensions and by 63).

Sampling conventions differ by model and are part of the result:
- GNM: head identity coefficients N(0,1) clipped to [-3, 3]
  (upstream "typical range -3 to +3"); eyeball/teeth coefficients 0.
- MHR: head identity coefficients 20-39 N(0,1) clipped to [-3, 3];
  body and hand coefficients 0.
- Anny: face/head local changes N(0, 1/3) clipped to [-1, 1] (slider
  range), phenotypes at 0.5. Anny sliders are artist-made, not a
  statistical face distribution, so this std is a convention, not data.
Variation numbers therefore describe what each parameterisation produces
under its documented range, not human face statistics or realism.
"""
import argparse
import importlib.util
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("body_model_probe", HERE / "body_model_probe.py")
body = importlib.util.module_from_spec(spec)
spec.loader.exec_module(body)

SEED = 20261219
SAMPLES = 64
PIXEL_MM = 2.0
WINDOW_X_MM = (-70.0, 70.0)
WINDOW_Y_MM = (-80.0, 60.0)
MIDLINE_MM = 20.0


def nose_tip(v, region):
    idx = np.flatnonzero(region)
    centre_x = 0.5 * (v[idx, 0].min() + v[idx, 0].max())
    mid = idx[np.abs(v[idx, 0] - centre_x) <= MIDLINE_MM / 1000]
    tip = mid[np.argmax(v[mid, 2])]
    lo, hi = v[idx, 1].min(), v[idx, 1].max()
    frac = (v[tip, 1] - lo) / (hi - lo)
    assert 0.40 <= frac <= 0.85, f"nose tip at {frac:.2f} of head height: axis convention wrong?"
    return int(tip), float(frac)


def grid_shape(pixel_mm):
    nx = int(round((WINDOW_X_MM[1] - WINDOW_X_MM[0]) / pixel_mm)) + 1
    ny = int(round((WINDOW_Y_MM[1] - WINDOW_Y_MM[0]) / pixel_mm)) + 1
    return nx, ny


def rasterise(v_mm, faces, pixel_mm=PIXEL_MM):
    """Front-most depth and triangle id per pixel, orthographic along -Z."""
    nx, ny = grid_shape(pixel_mm)
    tri = v_mm[faces]  # (T, 3, 3)
    px = (tri[..., 0] - WINDOW_X_MM[0]) / pixel_mm
    py = (tri[..., 1] - WINDOW_Y_MM[0]) / pixel_mm
    x0 = np.maximum(np.ceil(px.min(1)), 0).astype(int)
    x1 = np.minimum(np.floor(px.max(1)), nx - 1).astype(int)
    y0 = np.maximum(np.ceil(py.min(1)), 0).astype(int)
    y1 = np.minimum(np.floor(py.max(1)), ny - 1).astype(int)
    keep = np.flatnonzero((x1 >= x0) & (y1 >= y0))
    w = x1[keep] - x0[keep] + 1
    h = y1[keep] - y0[keep] + 1
    count = w * h
    t = np.repeat(keep, count)
    local = np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count)
    gx = np.repeat(x0[keep], count) + local % np.repeat(w, count)
    gy = np.repeat(y0[keep], count) + local // np.repeat(w, count)
    ax, ay = px[t, 0], py[t, 0]
    bx, by = px[t, 1], py[t, 1]
    cx, cy = px[t, 2], py[t, 2]
    det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    ok = np.abs(det) > 1e-12
    det = np.where(ok, det, 1.0)
    l0 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / det
    l1 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / det
    l2 = 1 - l0 - l1
    eps = -1e-9
    inside = ok & (l0 >= eps) & (l1 >= eps) & (l2 >= eps)
    z = l0 * tri[t, 0, 2] + l1 * tri[t, 1, 2] + l2 * tri[t, 2, 2]
    t, gx, gy, z = t[inside], gx[inside], gy[inside], z[inside]
    pixel = gy * nx + gx
    order = np.lexsort((-z, pixel))
    pixel, t, z = pixel[order], t[order], z[order]
    first = np.ones(len(pixel), bool)
    first[1:] = pixel[1:] != pixel[:-1]
    depth = np.full(nx * ny, np.nan)
    tri_id = np.full(nx * ny, -1)
    depth[pixel[first]] = z[first]
    tri_id[pixel[first]] = t[first]
    return depth, tri_id


def face_frame(v, tip):
    return (v - v[tip]) * 1000.0


def visible_vertices(v_mm, faces, fine_mm=0.5):
    """Vertices inside the window that are no more than 1 mm behind the
    front-most depth of a fine raster at their pixel."""
    fine, _ = rasterise(v_mm, faces, fine_mm)
    nx, ny = grid_shape(fine_mm)
    gx = np.rint((v_mm[:, 0] - WINDOW_X_MM[0]) / fine_mm).astype(int)
    gy = np.rint((v_mm[:, 1] - WINDOW_Y_MM[0]) / fine_mm).astype(int)
    inside = (gx >= 0) & (gx < nx) & (gy >= 0) & (gy < ny)
    visible = np.zeros(len(v_mm), bool)
    front = fine[gy[inside] * nx + gx[inside]]
    visible[inside] = np.isfinite(front) & (v_mm[inside, 2] >= front - 1.0)
    return visible


def neutral_detail(v_mm, faces):
    """Visible-vertex detail. Counting 2 mm raster hits saturates once
    triangles are smaller than a pixel, so vertices are tested directly
    against a fine 0.5 mm raster (visible_vertices)."""
    depth, _ = rasterise(v_mm, faces)
    visible = visible_vertices(v_mm, faces)
    f = faces[visible[faces].all(axis=1)]
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    lengths = np.linalg.norm(v_mm[edges[:, 0]] - v_mm[edges[:, 1]], axis=1)
    return {
        "pixels": int(depth.size),
        "coverage": float(np.isfinite(depth).mean()),
        "visibleVertices": int(visible.sum()),
        "visibleTriangles": int(f.shape[0]),
        "medianVisibleEdgeMm": float(np.median(lengths)),
    }


def variation(depths, sampled_dims):
    stack = np.stack(depths)
    valid = np.isfinite(stack).all(axis=0)
    d = stack[:, valid]
    std = d.std(axis=0)
    centred = d - d.mean(axis=0)
    s = np.linalg.svd(centred, compute_uv=False) ** 2
    cumulative = np.cumsum(s) / s.sum()
    return {
        "samples": len(depths),
        "sampledDims": sampled_dims,
        "validPixels": int(valid.sum()),
        "depthStdMedianMm": float(np.median(std)),
        "depthStdP90Mm": float(np.percentile(std, 90)),
        "pcaDims95": int(np.searchsorted(cumulative, 0.95) + 1),
    }


def run_anny():
    import anny

    model = anny.Anny(local_changes="default").to(dtype=torch.float32)
    faces = np.asarray(model.faces, dtype=np.int64)
    pose = torch.eye(4)[None, None].repeat(1, model.bone_count, 1, 1)
    pheno = {k: 0.5 for k in model.phenotype_labels}
    prefixes = ("nose", "mouth", "chin", "eyebrows", "forehead", "head", "l-eye", "r-eye", "l-ear", "r-ear", "l-cheek", "r-cheek")
    labels = [label for label in model.local_change_labels if label.startswith(prefixes)]

    def forward(local):
        with torch.no_grad():
            out = model(pose_parameters=pose, phenotype_kwargs=pheno, local_changes_kwargs=local)
        return body.normalise(out["vertices"][0].numpy(), "anny")

    rng = np.random.default_rng(SEED)
    samples = (dict(zip(labels, np.clip(rng.normal(0, 1 / 3, len(labels)), -1, 1).tolist())) for _ in range(SAMPLES))
    return faces, forward({}), (forward(s) for s in samples), len(labels), body.head_mask


def run_mhr(assets, lod):
    from mhr import MHR

    model = MHR.from_files(folder=assets, device=torch.device("cpu"), lod=lod)
    faces = np.asarray(model.faces.cpu(), dtype=np.int64)
    pose, expr = torch.zeros(1, 204), torch.zeros(1, model.get_num_face_expression_blendshapes())
    n_id = model.get_num_identity_blendshapes()

    def forward(identity):
        with torch.no_grad():
            v, _ = model(torch.as_tensor(identity, dtype=torch.float32)[None], pose, expr)
        return body.normalise(v[0].numpy(), "mhr")

    rng = np.random.default_rng(SEED)

    def samples():
        for _ in range(SAMPLES):
            identity = np.zeros(n_id)
            identity[20:40] = np.clip(rng.standard_normal(20), -3, 3)
            yield forward(identity)

    return faces, forward(np.zeros(n_id)), samples(), 20, body.head_mask


def run_gnm(npz):
    from gnm.shape import gnm_numpy

    model = gnm_numpy.GNM.from_custom_file(str(npz))
    faces = np.asarray(model.triangles, dtype=np.int64)
    names = list(model.identity_names)
    excluded = [i for i, n in enumerate(names) if any(k in n.lower() for k in ("eye", "teeth", "tooth"))]
    head = np.array([i for i in range(model.identity_dim) if i not in set(excluded)])
    body.emit("gnm_model", {
        "vertices": int(model.num_vertices), "triangles": int(faces.shape[0]),
        "identityDim": int(model.identity_dim), "headIdentityDims": int(head.size),
        "excludedIdentityNames": sorted({names[i].rstrip("0123456789_") for i in excluded}),
        "componentNames": list(model.mesh_component_names),
        "nativeMin": np.asarray(model.template_vertex_positions).min(0).tolist(),
        "nativeMax": np.asarray(model.template_vertex_positions).max(0).tolist(),
    })
    rotations, translation = np.zeros((model.num_joints, 3)), np.zeros(3)
    expression = np.zeros(model.expression_dim)

    def forward(identity):
        return np.asarray(model(identity, expression, rotations, translation), dtype=np.float64)

    rng = np.random.default_rng(SEED)

    def samples():
        for _ in range(SAMPLES):
            identity = np.zeros(model.identity_dim)
            identity[head] = np.clip(rng.standard_normal(head.size), -3, 3)
            yield forward(identity)

    whole = lambda v: np.ones(len(v), bool)  # noqa: E731 - GNM Head is head-only
    return faces, forward(np.zeros(model.identity_dim)), samples(), int(head.size), whole


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=["anny", "mhr", "gnm"])
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--lod", type=int, default=1)
    parser.add_argument("--npz", type=Path)
    args = parser.parse_args()
    if args.model == "anny":
        name, loaded = "anny", run_anny()
    elif args.model == "mhr":
        if args.assets is None:
            parser.error("--assets is required for mhr")
        name, loaded = f"mhr-lod{args.lod}", run_mhr(args.assets, args.lod)
    else:
        if args.npz is None:
            parser.error("--npz is required for gnm")
        name, loaded = "gnm", run_gnm(args.npz)
    faces, neutral, samples, dims, region_of = loaded
    tip, frac = nose_tip(neutral, region_of(neutral))
    detail = neutral_detail(face_frame(neutral, tip), faces)
    depths = [rasterise(face_frame(v, tip), faces)[0] for v in samples]
    body.emit("head_detail", {"model": name, "noseHeightFraction": frac, "neutral": detail,
                              "variation": variation(depths, dims)})


if __name__ == "__main__":
    main()
