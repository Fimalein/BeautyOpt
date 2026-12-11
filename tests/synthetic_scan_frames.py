"""Synthetic video test of the actual local frame-selection command."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import cv2
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
from local_scan_frames import choose_bin,collect,BINS
p=argparse.ArgumentParser()
p.add_argument("--renders",type=Path,required=True)
p.add_argument("--model",type=Path,required=True)
a=p.parse_args()
for name,y,pitch,_,_ in BINS:
    assert choose_bin(y,pitch)[1]==name
assert choose_bin(80,80) is None
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    mp4=tmp/"synthetic.mp4"
    writer=cv2.VideoWriter(str(mp4),cv2.VideoWriter_fourcc(*"mp4v"),10,(512,512))
    assert writer.isOpened()
    try:
        for yaw in (0,-20,20):
            img=cv2.imread(str(a.renders/("neutral_"+str(yaw)+".png")))
            assert img.shape==(512,512,3)
            for _ in range(10):writer.write(img)
    finally:writer.release()
    webm=tmp/"synthetic.webm"
    subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-y","-i",str(mp4),"-an","-c:v","libvpx","-b:v","1M",str(webm)],check=True,timeout=60)
    for video in (mp4,webm):
        bundle=collect(video,a.model)
        names=bundle["directions"].tolist()
        assert names==["front","yaw_pos20","yaw_neg20"],names
        assert bundle["vertices_cm"].shape==(3,468,3)
        assert bundle["faces"].shape==(898,3)
        assert np.isfinite(bundle["vertices_cm"]).all()
        assert np.all(np.abs(bundle["relative_angles_deg"][:,1])<=12)
        assert len(set(bundle["timestamp_s"]))==3
        print("SCAN_FRAMES "+json.dumps({"format":video.suffix,"directions":names,
            "angles":bundle["relative_angles_deg"].tolist(),"timestamps":bundle["timestamp_s"].tolist(),
            "synthetic_only":True,"missing_directions_preserved":True},allow_nan=False))
    # Actual CLI private output path and exclusive write check.
    path=ROOT/"private/ci-synthetic-scan.npz"
    path.parent.mkdir(exist_ok=True)
    try:
        cmd=[sys.executable,"-I",str(ROOT/"tools/local_scan_frames.py"),"--video",str(webm),
            "--model",str(a.model),"--output",str(path)]
        subprocess.run(cmd,check=True,timeout=120)
        with np.load(path,allow_pickle=False) as saved:
            assert saved["directions"].tolist()==["front","yaw_pos20","yaw_neg20"]
        assert subprocess.run(cmd,timeout=30).returncode!=0
        print("SCAN_FRAMES_CLI: private bundle and overwrite rejection passed")
    finally:path.unlink(missing_ok=True)
