# Blender / MPFB feasibility spike

This is a generic shape-key bridge, NOT an automatic MPFB face converter. No MPFB/Blender source, assets or weights are bundled. A trusted user-prepared local Blender mesh with relative, undriven shape keys is required. MPFB live basemesh targets and refitting logic must not be bypassed: create a separate experimental copy with explicitly prepared neutral Basis and morphs. Export-copy documentation explains baking and helper removal, which can also remove the shape keys needed here. Verify the copy actually retains the intended targets. Do not assume names or auto-map unverified MPFB targets.

Official references:
- https://www.makehumancommunity.org/mpfb/docs/exporting/index.html
- https://github.com/makehumancommunity/mpfb2/blob/master/docs/services/targetservice.md
- https://github.com/makehumancommunity/mpfb2/blob/master/LICENSE.md

## Local usage
Install Blender 4.2+ and MPFB separately. Create a synthetic human, inspect core asset provenance, save a trusted working copy under private/. Prepare two relative-to-Basis shape keys per supported BeautyOpt parameter (negative and positive displacement from the neutral). The neutral must correspond to the BeautyOpt defaults; verify deformation sign and magnitude empirically. Keep all other shape keys unchanged. Unsupported parameters stay unmapped, and palette, hair, makeup are not transferred.

Inspect key names (replace Blender path and object name; run from repo root):
```powershell
blender --background --disable-autoexec private/fixture.blend --python-exit-code 1 --python tools/blender_shape_bridge.py -- --object "Human"
```
Example mapping JSON (names are hypothetical custom keys, NOT verified MPFB names):
```json
{"schemaVersion":1,"parameters":{"faceWidth":{"negative":"narrow","positive":"wide"}}}
```
Save as private/mapping.json. Export a BeautyOpt identity JSON locally to private/profile.json.
```powershell
blender --background --disable-autoexec private/fixture.blend --python-exit-code 1 --python tools/blender_shape_bridge.py -- --object "Human" --profile private/profile.json --mapping private/mapping.json --output private/result.blend
```
Output must be new and inside private/. Input blend is not overwritten. Use only trusted files and keep personal models out of Git. For real personal meshes, use Blender offline. The bridge validates identity values but does not use palette. No live MPFB call, no glTF export, no claim of anatomical calibration. Direction and scaling are provisional linear interpolation within user-provided keys.

CI uses an original synthetic ellipsoid to test width changes at both bounds and front/side renders; only synthetic PNG artifacts are published. Actual MPFB integration, realistic rendering, matched landmarks, hair/skin/makeup and 3D browser rendering remain unverified. Review actual CI results separately.
