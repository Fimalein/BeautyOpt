"""Named face measurements on MHR LOD1 (Issue #58, face controls).

Tracked landmark vertices plus two section widths, in metres. The input
is LOD1 vertices from tools/mhr_measure.Rig.forward (+Y up, +Z forward).

The landmark vertex indices are fixed for MHR v1.2.2 LOD1 topology
(lod1.npz digest in docs/m13-body-models.md). tests/mhr_face_controls.py
re-derives them from the neutral mesh with documented geometric rules,
asserts that they are unchanged, and checks how well the tracked vertices
follow re-detected features on other faces. See docs/m14-face-controls.md.

Landmark names follow common anthropometric abbreviations. The positions
are geometric proxies on a mesh, not palpated or ISO-defined landmarks:
  en/ex  inner/outer end of the eye-fissure crease
  al     most lateral point of the alar-facial groove (nose wing crease)
  ch     lateral end of the mouth-slit crease
  prn    nose tip (most forward midline point)
  n      deepest midline point between 15 and 55 mm above the nose tip
  sn     deepest midline point between the nose tip and the upper lip
  ls/li  most forward midline points of the upper/lower lip
  sto    deepest midline point between the lips
  me     lowest midline point of the chin front
Nothing here scores or ranks faces.
"""
import numpy as np

LANDMARKS = {
    "prn": 2767, "n": 2782, "sn": 2757, "ls": 2751, "sto": 2744, "li": 2736, "pg": 2830, "me": 2837,
    "en_l": 1255, "en_r": 4141, "ex_l": 1546, "ex_r": 4432,
    "al_l": 994, "al_r": 3880, "ch_l": 2338, "ch_r": 5224,
}
LOD1_VERTICES = 18439
FACE_MEASURES = ("faceHeight", "faceWidth", "jawWidth", "eyeWidth", "intercanthal",
                 "noseWidth", "noseHeight", "noseProjection", "mouthWidth", "lipHeight")
LABELS = {
    "faceHeight": "顔の高さ（鼻根〜あご先）", "faceWidth": "顔の幅（頬骨の高さで最大）",
    "jawWidth": "あごの幅（口〜あご先の中間の高さ）", "eyeWidth": "目の幅（目頭〜目尻）",
    "intercanthal": "目と目の間（目頭間）", "noseWidth": "小鼻の幅（小鼻の溝の間）",
    "noseHeight": "鼻の長さ（鼻根〜鼻の下）", "noseProjection": "鼻の高さ（鼻の下から鼻先の突出）",
    "mouthWidth": "口の幅（口角間）", "lipHeight": "唇の厚み（上唇〜下唇の前端）",
}
FACE_WIDTH_DEPTH = 0.090  # m behind the nose tip: excludes the ears
JAW_WIDTH_DEPTH = 0.110


def section_width(v, faces, y, zmin):
    """Width in x of the horizontal mesh section at height y, using only
    section points with z >= zmin."""
    s = v[:, 1] - y
    s[s == 0.0] = 1e-12
    above = s[faces] > 0
    f = faces[above.any(1) & ~above.all(1)]
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    a, b = s[e[:, 0]], s[e[:, 1]]
    e = e[(a > 0) != (b > 0)]
    a, b = s[e[:, 0]], s[e[:, 1]]
    p = v[e[:, 0]] + (a / (a - b))[:, None] * (v[e[:, 1]] - v[e[:, 0]])
    p = p[p[:, 2] >= zmin]
    return float(p[:, 0].max() - p[:, 0].min())


def measure_face(v, faces):
    assert len(v) == LOD1_VERTICES, "face landmarks are defined on MHR LOD1"
    P = {k: v[i] for k, i in LANDMARKS.items()}
    d = lambda a, b: float(np.linalg.norm(P[a] - P[b]))  # noqa: E731
    tip = P["prn"]
    eye_y = np.mean([P[k][1] for k in ("en_l", "en_r", "ex_l", "ex_r")])
    face_w = max(section_width(v, faces, y, tip[2] - FACE_WIDTH_DEPTH) for y in np.linspace(tip[1], eye_y, 6))
    jaw_y = 0.5 * (P["sto"][1] + P["me"][1])
    return {
        "faceHeight": d("n", "me"),
        "faceWidth": face_w,
        "jawWidth": section_width(v, faces, jaw_y, tip[2] - JAW_WIDTH_DEPTH),
        "eyeWidth": 0.5 * (d("en_l", "ex_l") + d("en_r", "ex_r")),
        "intercanthal": d("en_l", "en_r"),
        "noseWidth": d("al_l", "al_r"),
        "noseHeight": d("n", "sn"),
        "noseProjection": float(P["prn"][2] - P["sn"][2]),
        "mouthWidth": d("ch_l", "ch_r"),
        "lipHeight": d("ls", "li"),
    }
