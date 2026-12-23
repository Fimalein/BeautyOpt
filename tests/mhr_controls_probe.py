"""Issue #58 step 1: map MHR's named scale parameters and body identity.

Synthetic parameters only. No images, measurements or personal meshes.

Usage: python tests/mhr_controls_probe.py --assets DIR

MHR forward takes identity (45), model parameters (204) and expression
(72). The 204 model parameters are the first 204 entries of the rig's
parameter list (assets/rig.npz): 6 rigid, 130 pose and 68 named
"scale_*" parameters. This probe reports, at LOD1, in the normalised
frame of tests/body_model_probe.py (metres, +Y up, floor at y=0):

- each non-finger scale parameter's upstream limit, whether it is
  locked (limit [0, 0]), and the stature change at its upper limit;
- the stature range reachable by the unlocked parameters that change
  stature, both as a sum of single-parameter extremes and with all of them
  set to their limits together;
- face deformation caused by each parameter after rigid alignment of the
  gate-4 front-face vertices, split into face (>= 40 mm below the nose
  tip and above) and chin/neck band (40-80 mm below);
- girth changes of the 20 body identity coefficients at +1, from mesh
  sections at 72 / 62 / 52 % of stature. The torso loop is the section
  loop whose centroid is closest to x=0. These are geometric indicators,
  not tape-measure definitions; arm contact can merge loops.
"""
import argparse
import importlib.util
from pathlib import Path

import numpy as np
import torch
import trimesh

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("head_detail_probe", HERE / "head_detail_probe.py")
head = importlib.util.module_from_spec(spec)
spec.loader.exec_module(head)
body = head.body

FINGERS = ("index", "middle", "ring", "pinky", "thumb")
GIRTH_LEVELS = {"chest72": 0.72, "waist62": 0.62, "hip52": 0.52}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, required=True)
    args = parser.parse_args()
    from mhr import MHR

    rig = np.load(args.assets / "rig.npz")
    names = [str(n) for n in rig["parameter_names"]]
    # upstream rig masks: pose (136) includes the 6 rigid parameters
    rigid, pose = rig["rigid_parameters"][:204], rig["pose_parameters"][:204]
    assert rigid.sum() == 6 and pose.sum() == 136 and not (rigid & ~pose).any()
    scaling = np.flatnonzero(rig["scaling_parameters"][:204])
    assert len(scaling) == 68 and all(names[i].startswith("scale_") for i in scaling)
    limits = {int(i): (float(lo), float(hi)) for i, lo, hi in zip(rig["limit_parameter_index"], rig["limit_min"], rig["limit_max"])}

    model = MHR.from_files(folder=args.assets, device=torch.device("cpu"), lod=1)
    faces = np.asarray(model.faces.cpu())

    def run(params=None, identity=None):
        with torch.no_grad():
            v, _ = model(torch.zeros(1, 45) if identity is None else identity[None],
                         (torch.zeros(204) if params is None else params)[None], torch.zeros(1, 72))
        v = v[0].double().numpy() / 100.0
        return v - [0.0, v[:, 1].min(), 0.0]

    base = run()
    stature = base[:, 1].max()
    tip, _ = head.nose_tip(base, body.head_mask(base))
    base_mm = head.face_frame(base, tip)
    face = head.visible_vertices(base_mm, faces)
    upper = face & (base_mm[:, 1] >= -40.0)
    chin = face & (base_mm[:, 1] < -40.0)

    def face_deform(v):
        a = base[face] - base[face].mean(0)
        b = v[face] - v[face].mean(0)
        u, _, vt = np.linalg.svd(b.T @ a)
        d = np.zeros(len(v))
        d[face] = 1000 * np.linalg.norm(b @ (u @ vt) - a, axis=1)
        return {"faceMaxMm": float(d[upper].max()), "chinNeckMaxMm": float(d[chin].max())}

    def girths(v):
        mesh = trimesh.Trimesh(v, faces, process=False)
        out = {}
        for name, frac in GIRTH_LEVELS.items():
            loops = mesh.section([0, 1, 0], [0, frac * v[:, 1].max(), 0]).discrete
            torso = min(loops, key=lambda loop: abs(loop[:, 0].mean()))
            out[name] = float(np.linalg.norm(np.diff(torso, axis=0), axis=1).sum())
        return out

    g0 = girths(base)
    body.emit("mhr_controls_base", {"statureM": float(stature), "faceVertices": int(face.sum()), **g0})
    reach = {"up": 0.0, "down": 0.0}
    joint = {"up": torch.zeros(204), "down": torch.zeros(204)}
    for i in scaling:
        if any(f in names[i] for f in FINGERS):
            continue
        lo, hi = limits.get(int(i), (None, None))
        locked = lo == hi == 0.0
        row = {"index": int(i), "name": names[i], "limit": [lo, hi], "locked": bool(locked)}
        if not locked and hi is not None:
            for bound, key in ((hi, "up"), (lo, "down")):
                params = torch.zeros(204)
                params[i] = bound
                v = run(params)
                delta = float(v[:, 1].max() - stature)
                if key == "up":
                    row["statureAtMaxMm"] = 1000 * delta
                    row.update(face_deform(v))
                reach[key] += delta
                if abs(delta) > 1e-3:
                    joint[key][i] = bound
        body.emit("mhr_scale_param", row)
    body.emit("mhr_stature_reach", {
        "sumOfSingleMinM": float(stature + reach["down"]), "sumOfSingleMaxM": float(stature + reach["up"]),
        "jointMinM": float(run(joint["down"])[:, 1].max()), "jointMaxM": float(run(joint["up"])[:, 1].max()),
        "jointParameters": [names[i] for i in np.flatnonzero(joint["up"].numpy())],
    })
    for k in range(20):
        identity = torch.zeros(45)
        identity[k] = 1.0
        v = run(identity=identity)
        g = girths(v)
        body.emit("mhr_body_identity", {
            "component": k, "statureMm": 1000 * float(v[:, 1].max() - stature),
            **{f"{n}Mm": 1000 * (g[n] - g0[n]) for n in GIRTH_LEVELS}, **face_deform(v),
        })


if __name__ == "__main__":
    main()
