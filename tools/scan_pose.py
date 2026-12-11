"""Pose angle diagnostic from MediaPipe's public 4x4 matrix.
Right-handed canonical +Z forward, Y up. Relative to supplied reference.
No claim of calibrated anatomical angles or mirror/device convention.
"""
import math
import numpy as np

def rotation(matrix):
    m=np.asarray(matrix,dtype=float)
    if m.shape!=(4,4) or not np.isfinite(m).all() or not np.allclose(m[3],[0,0,0,1],atol=1e-5,rtol=0):
        raise ValueError("Invalid homogeneous pose matrix")
    a=m[:3,:3]
    scale=float(np.linalg.norm(a,axis=0).mean())
    if scale<=1e-8:
        raise ValueError("Degenerate pose")
    r=a/scale
    if not np.allclose(r.T@r,np.eye(3),atol=.01,rtol=0) or abs(np.linalg.det(r)-1)>.02:
        raise ValueError("Require uniform scale and proper rotation")
    return r

def relative_angles(matrix,reference):
    r=rotation(reference).T@rotation(matrix)
    yaw=math.degrees(math.atan2(r[0,2],r[2,2]))
    pitch=math.degrees(math.atan2(-r[1,2],math.hypot(r[0,2],r[2,2])))
    return yaw,pitch
