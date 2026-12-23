"""Software perspective renderer for synthetic heads (Issue #58 step 4 tests).

Clay shading only (one key light + ambient): no skin texture, hair, lashes
or iris, so a detector sees an easier background and a harder face than in
a photo. Camera convention as in tools/mhr_photo_fit.py.
"""
import numpy as np


def rotation(yaw, pitch, roll=0.0):
    """Degrees. Positive yaw turns the face towards +x in the image."""
    y, p, r = np.radians([yaw, pitch, roll])
    ry = np.array([[np.cos(y), 0, np.sin(y)], [0, 1, 0], [-np.sin(y), 0, np.cos(y)]])
    rx = np.array([[1, 0, 0], [0, np.cos(p), -np.sin(p)], [0, np.sin(p), np.cos(p)]])
    rz = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]])
    return rz @ rx @ ry


def raster(uv, inv_depth, faces, size):
    """Nearest triangle and barycentrics per pixel centre (integer pixel
    coordinates). 1/depth is affine in the image, so this is exact."""
    tri = uv[faces]
    lo = np.maximum(np.ceil(tri.min(1)), 0).astype(int)
    hi = np.minimum(np.floor(tri.max(1)), size - 1).astype(int)
    keep = np.flatnonzero((hi >= lo).all(1))
    w, h = (hi[keep] - lo[keep] + 1).T
    count = w * h
    t = np.repeat(keep, count)
    local = np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count)
    gx = np.repeat(lo[keep, 0], count) + local % np.repeat(w, count)
    gy = np.repeat(lo[keep, 1], count) + local // np.repeat(w, count)
    a, b, c = tri[t, 0], tri[t, 1], tri[t, 2]
    det = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(det) > 1e-12
    det = np.where(ok, det, 1.0)
    l0 = ((b[:, 1] - c[:, 1]) * (gx - c[:, 0]) + (c[:, 0] - b[:, 0]) * (gy - c[:, 1])) / det
    l1 = ((c[:, 1] - a[:, 1]) * (gx - c[:, 0]) + (a[:, 0] - c[:, 0]) * (gy - c[:, 1])) / det
    bary = np.stack([l0, l1, 1 - l0 - l1], axis=1)
    inside = ok & (bary >= -1e-9).all(1)
    t, bary, pixel = t[inside], bary[inside], (gy * size + gx)[inside]
    q = (bary * inv_depth[faces[t]]).sum(1)
    order = np.lexsort((-q, pixel))
    first = order[np.unique(pixel[order], return_index=True)[1]]
    tri_id = np.full(size * size, -1)
    out = np.zeros((size * size, 3))
    tri_id[pixel[first]] = t[first]
    out[pixel[first]] = bary[first]
    return tri_id, out


def vertex_normals(v, faces):
    n = np.cross(v[faces[:, 1]] - v[faces[:, 0]], v[faces[:, 2]] - v[faces[:, 0]])
    out = np.stack([np.bincount(faces.ravel(), np.repeat(n[:, k], 3), len(v)) for k in range(3)], axis=1)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def shoot(v, faces, centre, rot, distance, focal, size, light=(0.35, 0.45, 0.82), offset=(0.0, 0.0)):
    """Render v seen from `distance` metres to `centre`. Returns the uint8 RGB
    image, triangle ids, barycentrics (screen space) and camera-frame vertices."""
    p = (v - centre) @ rot.T + [offset[0], offset[1], -distance]
    d = -p[:, 2]
    uv = np.stack([size / 2 + focal * p[:, 0] / d, size / 2 - focal * p[:, 1] / d], axis=1)
    tri_id, bary = raster(uv, 1.0 / d, faces, size)
    hit = tri_id >= 0
    n = np.einsum("lk,lkc->lc", bary[hit], vertex_normals(p, faces)[faces[tri_id[hit]]])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    key = np.asarray(light) / np.linalg.norm(light)
    img = np.full((size * size, 3), 200.0)
    img[hit] = (0.3 + 0.7 * np.clip(n @ key, 0, 1))[:, None] * np.array([225.0, 180.0, 155.0])
    return img.reshape(size, size, 3).astype(np.uint8), tri_id, bary, p
