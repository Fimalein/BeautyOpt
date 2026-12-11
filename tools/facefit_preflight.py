"""Compare a local FaceFit checkout to reviewed upstream blobs. Never execute it."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

MANIFEST=Path(__file__).resolve().parents[1]/"docs"/"facefit-review-manifest.json"
MAX_BYTES=8*1024*1024

def git_blob_sha(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()

def audit(root, files):
    root=Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected directory")
    if not isinstance(files,dict) or not files:
        raise ValueError("Expected nonempty file manifest")
    result={}
    for name,expected in sorted(files.items()):
        p=PurePosixPath(name)
        if p.is_absolute() or not p.parts or any(part in (".","..") for part in p.parts) or p.as_posix()!=name or "\\" in name or not re.fullmatch("[0-9a-f]{40}",expected):
            raise ValueError("Invalid manifest entry")
        dest=root
        for part in p.parts:
            dest=dest/part
            if dest.is_symlink():
                result[name]="symlink"
                break
        else:
            if not dest.is_file():
                result[name]="missing_or_not_regular"
                continue
            if dest.stat().st_size>MAX_BYTES:
                result[name]="oversize"
                continue
            with dest.open("rb") as f:
                data=f.read(MAX_BYTES+1)
            result[name]="oversize" if len(data)>MAX_BYTES else ("match" if git_blob_sha(data)==expected else "mismatch")
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout",type=Path)
    args=p.parse_args()
    manifest=json.loads(MANIFEST.read_text(encoding="utf-8"))
    results=audit(args.checkout,manifest["files"])
    match=all(v=="match" for v in results.values())
    print(json.dumps({"commit_reference":manifest["commit"],"reviewed_subset_matches":match,"results":results,"runtime_approved":False},indent=2))
    return 0 if match else 1

if __name__=="__main__":
    sys.exit(main())
