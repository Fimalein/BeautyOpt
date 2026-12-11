# FaceFit preflight (2026-12-11)

Review target: https://github.com/VGCLUB/facefit-mpfb/commit/fcf139a8ea901b45cfe5af1d3f8a5d235a000e4c . The manifest records 16 inspected upstream files at that revision. This is partial source inspection, not a security certification, full dependency audit, or approval to execute. No upstream source copied into this repository.

## Findings
- LICENSE contains GNU GPL version 3. Treat as a separate external tool; no bundling, code/data copying or distribution decision without license review.
- facefit/fit.py uses SciPy bounded ridge least squares; facefit/landmarks.py runs MediaPipe locally. Actual fit quality and runtime not independently tested.
- server.py binds to loopback by default, but JSON commands have no visible authentication or path sandbox. Commands include opening/saving blend files, rendering, NumPy array loading, exports and shutdown. Do not expose the port or register the MCP server with a general-purpose agent. Headless startup removes scene objects: never run on an existing personal project.
- session.py writes reference landmarks, absolute image paths, parameters and blend state; textures can contain the input photo. All such artifacts are private. Use fixed synthetic fixtures and a disposable workspace; no shared cloud folders or public CI artifacts.
- download_models.sh downloads MediaPipe and BiSeNet, and clones MakeHuman eyes from an unpinned checkout. No checksum validation in script. Comments on licenses are not independent proof. Dependencies have lower bounds or no pins. Do not run the bulk download script on a personal machine.
- For the first slider-only test, BiSeNet, eyes and photo texturing are unnecessary; verify the precise required dependency and model set before provisioning. No macro search, stylization, vertex refinement, photo texture or MCP exposure.

## Offline preflight
Run `python tools/facefit_preflight.py /path/to/disposable/facefit-checkout` on a stationary trusted local checkout. Checks raw Git SHA-1 blob identity for the reviewed subset, rejects symlinks along listed paths, reports missing/changed/oversized files. It does not invoke Git, Blender or upstream code, check extra files, verify the actual HEAD, attest signatures, provide adversarial race protection or certify dependencies. Windows checkout line-ending conversion can produce a mismatch. A matching result is never execution approval. Independently verify complete revision and clean checkout before testing. Unit fixture tests pending CI at PR creation.

## Next execution gate
Use an isolated disposable VM/container, no secrets, no host home mounts, nonprivileged processes, private loopback namespace, resource/time limits. Provision exact versions and verified hashes separately; verify model/asset licenses. Disable egress for runtime. Only synthetic MPFB reference renders and fixed output paths, no real photos. First run slider-only fit with manually fixed neutral macros and compare baseline/fitted training and held-out geometry; test locked sliders, fixed seed/repeatability, file writes, elapsed time, failure handling. Record aggregate results only. Do not expose raw MCP; later consider a narrow adapter with explicit operation allowlist after review. No actual runtime executed in this PR.
