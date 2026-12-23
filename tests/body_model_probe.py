"""Synthetic-parameter probe for pinned full-body parametric models (Issue #56).

Run inside the isolated body-model workflow after installing the pinned
upstream package. No images, measurements or personal meshes are read or
written; every input is a fixed synthetic parameter set.

Usage:
  python tests/body_model_probe.py anny --out DIR
  python tests/body_model_probe.py mhr --assets DIR --out DIR

The probe prints BODY_PROBE JSON lines and writes neutral.glb to --out
for a local viewer check. Do not upload these GLBs.

Normalised frame used for every metric (and the glTF export): metres,
+Y up, +Z facing forward, floor at y=0, centred on x=0 (glTF 2.0
convention). Anny reports metres, +Z up, forward -Y; MHR LOD1 reports
centimetres, +Y up, forward +Z. Both are converted to this frame.
The forward direction is asserted from the toe extent (feet point to
+Z), not assumed silently.

Head mask (heuristic, model-agnostic): normalised vertices with
y >= 0.80 * height and |x| <= 0.15 m. It includes the whole neck (a 0.86
cut-off sliced through Anny's chin/neck region) and excludes hands in the
rest pose. It is not an anatomical segmentation.
"""
import argparse
import json
from pathlib import Path
import statistics

import numpy as np
import torch
import trimesh

SEED = 20261219
RANDOM_SHAPES = 4
HEAD_FRACTION = 0.80
HEAD_HALF_WIDTH_M = 0.15
MOVED_MM = 0.1


def normalise(vertices, model):
    v = np.asarray(vertices, dtype=np.float64)
    if model == "anny":  # metres, +Z up, forward -Y  ->  (x, z, -y)
        v = np.stack([v[:, 0], v[:, 2], -v[:, 1]], axis=1)
    else:  # MHR: centimetres, +Y up, forward +Z
        v = v / 100.0
    v = v - np.array([0.5 * (v[:, 0].min() + v[:, 0].max()), v[:, 1].min(), 0.0])
    return v


def head_mask(v):
    height = v[:, 1].max()
    return (v[:, 1] >= HEAD_FRACTION * height) & (np.abs(v[:, 0]) <= HEAD_HALF_WIDTH_M)


def mean_edge_mm(v, faces, mask):
    inside = mask[faces].all(axis=1)
    f = faces[inside]
    edges = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    edges = np.unique(np.sort(edges, axis=1), axis=0)
    return float(np.linalg.norm(v[edges[:, 0]] - v[edges[:, 1]], axis=1).mean() * 1000)


def leakage(base, edited, mask):
    d = np.linalg.norm(edited - base, axis=1) * 1000
    total = float((d ** 2).sum())
    if total == 0:
        return None
    return {
        "maxInsideMm": float(d[mask].max()),
        "maxOutsideMm": float(d[~mask].max()),
        "outsideEnergyFraction": float((d[~mask] ** 2).sum() / total),
        "movedOutside": int((d[~mask] > MOVED_MM).sum()),
        "movedOutside1mm": int((d[~mask] > 1.0).sum()),
    }


def summarise_edits(rows):
    rows = [r for r in rows if r["metrics"] is not None]
    fractions = [r["metrics"]["outsideEnergyFraction"] for r in rows]
    worst = max(rows, key=lambda r: r["metrics"]["outsideEnergyFraction"])
    return {
        "edits": len(rows),
        "medianOutsideEnergyFraction": statistics.median(fractions),
        "medianMaxOutsideMm": statistics.median(r["metrics"]["maxOutsideMm"] for r in rows),
        "worst": worst,
    }


def emit(kind, payload):
    print("BODY_PROBE " + json.dumps({"kind": kind, **payload}, sort_keys=True))


def describe(v, faces, model, label):
    assert np.isfinite(v).all(), label
    mask = head_mask(v)
    extent = v.max(axis=0) - v.min(axis=0)
    # Feet point forward: the forward-most vertex must be well ahead of the rearmost.
    assert v[:, 2].max() > -v[:, 2].min(), f"{model}: forward axis check failed for {label}"
    return mask, {
        "label": label,
        "heightM": float(extent[1]),
        "widthM": float(extent[0]),
        "depthM": float(extent[2]),
        "headVertices": int(mask.sum()),
        "headMeanEdgeMm": mean_edge_mm(v, faces, mask),
    }


def export_glb(v, faces, out):
    out.mkdir(parents=True, exist_ok=True)
    path = out / "neutral.glb"
    trimesh.Trimesh(vertices=v.astype(np.float32), faces=faces, process=False).export(path)
    return path


def probe_anny(out):
    import anny

    model = anny.Anny(local_changes="default").to(dtype=torch.float32)
    phenotypes = list(model.phenotype_labels)
    # Default phenotypes must exclude the ethnicity mixing targets (Issue #56).
    assert not {"african", "asian", "caucasian"} & set(phenotypes), phenotypes
    faces = np.asarray(model.faces, dtype=np.int64)
    pose = torch.eye(4)[None, None].repeat(1, model.bone_count, 1, 1)

    def run(pheno, local=None):
        kwargs = {"pose_parameters": pose, "phenotype_kwargs": pheno}
        if local:
            kwargs["local_changes_kwargs"] = local
        with torch.no_grad():
            return normalise(model(**kwargs)["vertices"][0].numpy(), "anny")

    neutral_params = {k: 0.5 for k in phenotypes}
    neutral = run(neutral_params)
    mask, info = describe(neutral, faces, "anny", "neutral")
    emit("model", {"model": "anny", "vertices": int(neutral.shape[0]), "faces": int(faces.shape[0]),
                   "phenotypes": phenotypes, "localChanges": len(model.local_change_labels), **info})
    rng = np.random.default_rng(SEED)
    for i in range(RANDOM_SHAPES):
        params = {k: float(rng.uniform(0.0, 1.0)) for k in phenotypes}
        emit("shape", {"model": "anny", **describe(run(params), faces, "anny", f"random{i}")[1]})
    face_prefixes = ("nose", "mouth", "chin", "eyebrows", "forehead", "head", "l-eye", "r-eye", "l-ear", "r-ear", "l-cheek", "r-cheek")
    rows = []
    for label in model.local_change_labels:
        if label.startswith(face_prefixes):
            rows.append({"edit": label, "metrics": leakage(neutral, run(neutral_params, {label: 1.0}), mask)})
    emit("face_edit_locality", {"model": "anny", **summarise_edits(rows)})
    return export_glb(neutral, faces, out)


def probe_mhr(assets, out):
    from mhr import MHR

    model = MHR.from_files(folder=assets, device=torch.device("cpu"), lod=1)
    n_id = model.get_num_identity_blendshapes()
    n_expr = model.get_num_face_expression_blendshapes()
    assert (n_id, n_expr) == (45, 72), (n_id, n_expr)
    faces = np.asarray(model.faces.cpu(), dtype=np.int64)
    pose = torch.zeros(1, 204)
    expr = torch.zeros(1, n_expr)

    def run(identity):
        with torch.no_grad():
            v, _ = model(torch.as_tensor(identity, dtype=torch.float32)[None], pose, expr)
        return normalise(v[0].numpy(), "mhr")

    neutral = run(np.zeros(n_id))
    mask, info = describe(neutral, faces, "mhr", "neutral")
    emit("model", {"model": "mhr", "vertices": int(neutral.shape[0]), "faces": int(faces.shape[0]),
                   "identity": n_id, "expression": n_expr, **info})
    rng = np.random.default_rng(SEED)
    for i in range(RANDOM_SHAPES):
        identity = np.clip(rng.standard_normal(n_id), -2.0, 2.0)
        emit("shape", {"model": "mhr", **describe(run(identity), faces, "mhr", f"random{i}")[1]})
    # Upstream README: components 20-39 control the head.
    rows = []
    for k in range(20, 40):
        identity = np.zeros(n_id)
        identity[k] = 1.0
        rows.append({"edit": f"identity[{k}]=+1", "metrics": leakage(neutral, run(identity), mask)})
    emit("face_edit_locality", {"model": "mhr", **summarise_edits(rows)})
    return export_glb(neutral, faces, out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=["anny", "mhr"])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--assets", type=Path, help="MHR converted asset folder")
    args = parser.parse_args()
    torch.manual_seed(SEED)
    if args.model == "anny":
        path = probe_anny(args.out)
    else:
        if args.assets is None:
            parser.error("--assets is required for mhr")
        path = probe_mhr(args.assets, args.out)
    emit("glb", {"model": args.model, "bytes": path.stat().st_size})


if __name__ == "__main__":
    main()
