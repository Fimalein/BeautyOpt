#!/usr/bin/env bash
# Download only pinned Three.js runtime modules, never user files.
set -euo pipefail
dest="${1:?Specify the staged site directory}/vendor/three"
base=https://raw.githubusercontent.com/mrdoob/three.js/0af9729d0c143a86a1d725d6e2c3ad83301f3f34
fetch() {
  local path="$1" expected="$2"
  mkdir -p "$dest/$(dirname "$path")"
  curl --fail --location --proto '=https' --retry 2 --connect-timeout 20 --max-time 90 "$base/$path" -o "$dest/$path"
  test "$(git hash-object "$dest/$path")" = "$expected"
}
fetch LICENSE cf781430404b0ae0ba7d8dea3457a3515dd7c9b9
fetch build/three.module.js 477ca4dafa7af919a2b9818e01b5ae25198d4aa4
fetch build/three.core.js 7dcd0fbcbc04b8d9a20ecb96c1ce344cb55150d5
fetch examples/jsm/loaders/GLTFLoader.js 38f8c14fb500631f01d39cd54c202eefddcf0987
fetch examples/jsm/controls/OrbitControls.js eea26706dae735dade19367026185f6e68f5cf55
fetch examples/jsm/utils/BufferGeometryUtils.js c84dc7b2bbc99849373e17a6efae609e326f9536
