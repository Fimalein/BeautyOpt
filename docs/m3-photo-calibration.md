# Experimental local photo calibration

The original v1 adapter produced three provisional eye-feature proxies: eye gap / mean eye width, mean central eyelid opening / eye width, and mean outer-corner tilt. Pixel conversion accounts for image aspect ratio; roll is corrected using forehead/chin axis. Indices are based on upstream FaceMesh topology (https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/cc/vision/face_landmarker/face_landmarks_connections.h). These are NOT validated equivalents of real anatomy or the schematic model. The forehead/chin axis may be biased by perspective or asymmetry. Frontal, neutral, unobstructed images only. Gates for crop, resolution, roll, eye-width symmetry, opening and spacing are provisional heuristics, not validated pose/occlusion/quality detection. Detection of two faces is rejected; a missed face is still possible. V2 adds four provisional frontal proxies (see below); no depth or actual anatomy is inferred.

## Local setup (Windows PowerShell, Python 3.12 recommended)

From the repository root:
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install mediapipe==0.10.32 pillow
New-Item -ItemType Directory -Force private
Invoke-WebRequest "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task" -OutFile private/face_landmarker.task
Get-FileHash private/face_landmarker.task -Algorithm SHA256
.\.venv\Scripts\python.exe tools/photo_targets.py --image private/your-photo.jpg --model private/face_landmarker.task --output private/photo-targets.json
```
Expected candidate SHA-256 (third-party reported, not independently downloaded/verified): 64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff. Script rejects mismatches. Obtain assets yourself only after reviewing their terms. Keep photos and outputs under ignored private/; never commit or share. Setup downloads require network; inference code uses local files only and does not call network APIs. Actual SDK behavior has not been audited. For additional assurance disconnect network before inference. No dependency or weights redistributed, and no automatic downloads. Source API: https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Python ; package candidate https://pypi.org/project/mediapipe/0.10.32/ ; component FaceMesh V2 model card states Apache 2.0, but full bundle redistribution terms not established: https://storage.googleapis.com/mediapipe-assets/Model%20Card%20MediaPipe%20Face%20Mesh%20V2.pdf . Do not redistribute bundle.

In the browser, open the inverse-fit panel and import photo-targets.json; three legacy or seven current targets are filled. Review/edit, run fit, then explicitly apply. No photo or raw landmarks transferred; derived targets are sensitive. Use local HTML, not a shared hosted environment for private data. This is an experimental bridge, not automatic one-click face reconstruction. Real MediaPipe inference, accuracy and license audit remain outstanding. Synthetic tests do not validate model predictions. 

## V2 frontal proxies
Uses 18 landmark indices. Added 234/454 horizontal contour span and 10/152 normalized height, 98/327 nasal width proxy, 61/291 mouth-corner span and 0/17 outer-lip height; 13/14 screen vertical separation is a provisional mouth-opening gate. Face aspect = height/contour span; nose and mouth widths = horizontal span / contour span * 100; lip fullness = outer height / mouth width. The contour span is not necessarily the actual maximum width; nasal points are proxies rather than validated alar landmarks. Outer-lip height is not an anatomical volume or thickness measurement. No nose length, chin width or eyelid fold estimation is justified yet. V2 emits schemaVersion 2, source mediapipe-frontal-proxy-v2; browser accepts v1 and v2 strictly. Bounds and mouth closure gate are heuristic; no yaw/pitch or expression estimator. Four JS parser/solver test callbacks passed in isolate; Python and browser CI pending. Real MediaPipe inference and model SHA remain unverified.
