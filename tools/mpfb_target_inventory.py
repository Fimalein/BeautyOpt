"""Read-only inventory of installed modeling targets. Not a semantic mapping."""
from pathlib import Path
from collections import Counter

# Only terminal tokens with an explicit opposite. Names alone do not establish
# what moves or which axis/sign is appropriate.
OPPOSITES = (("decr", "incr"), ("min", "max"), ("down", "up"),
             ("left", "right"), ("in", "out"), ("back", "forward"),
             ("narrow", "wide"), ("short", "long"), ("small", "large"))
HEAD_TERMS = {"head", "face", "forehead", "chin", "jaw", "cheek", "eye",
              "eyes", "eyebrow", "eyebrows", "nose", "mouth", "lip", "lips",
              "eyelid", "eyelids", "brow", "brows"}

def inventory(root):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Expected target directory")
    paths = []
    for p in root.rglob("*.target.gz"):
        if p.is_file() and p.resolve().is_relative_to(root):
            paths.append(p.relative_to(root).as_posix())
    paths = sorted(set(paths))
    if not paths:
        raise ValueError("No compressed targets found")
    pairs = []
    known = set(paths)
    for name in paths:
        stem = name.removesuffix(".target.gz")
        for a, b in OPPOSITES:
            if not stem.endswith("-" + a):
                continue
            other = stem[:-(len(a))] + b + ".target.gz"
            if other not in known:
                continue
            tokens = set(stem.lower().replace("/", "-").replace("_", "-").split("-"))
            pairs.append({"a": name, "b": other, "tokens": [a,b],
                          "head_name_hint": bool(tokens & HEAD_TERMS)})
    return {"targets":len(paths),
            "directories":dict(sorted(Counter(p.split("/")[0] if "/" in p else "." for p in paths).items())),
            "pairs":pairs}
