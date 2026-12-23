# BeautyOpt

Open-source parametric appearance modeling, virtual beauty simulation, and personalized style optimization.

## Vision

Create an editable personal appearance model instead of relying on repeated AI photo manipulation. Explore hairstyles, makeup and eventually clothing while keeping identity geometry consistent. Recommendations should reflect the user's goals and preferences, not universal beauty scores.

## Status

Public 2D schematic prototype: adjustable face geometry, hair and makeup, local photo reference, A/B comparison, preference experiments and provisional trend analysis. 3D viewer is experimental; no integrated face reconstruction or anatomical validation.

## Try locally

Download the repository as ZIP, extract it, and open `app/index.html` in Chromium/Chrome/Edge. No dependencies or paid API are needed. Or run `python -m http.server 8000` at the repository root and open `http://127.0.0.1:8000/app/`.

Public demo: https://fimalein.github.io/BeautyOpt/ (initial deployment succeeded in Actions run 48718902728). Pages stages explicit public app files only. The experimental 3D viewer requires the staged Three.js runtime; to try locally use a separate output folder with the three viewer files and run `bash tools/stage_three.sh <output-dir>`, then serve that folder over localhost. No models or photos are included.

## First milestone

- Browser-based 2D face model with manually adjustable proportions.
- Independent hair and makeup layers.
- Local model export/import and side-by-side comparisons.
- Synthetic examples, deterministic rendering, automated validation.
- No backend or paid API required.

Photo calibration, beauty knowledge, preference learning and 3D integration are later milestones.

## Documentation

- [Generate a local editable MPFB starter GLB](docs/m10-mpfb-starter.md)

- [Local prepared-mesh GLB export (experimental)](docs/m10-local-glb-export.md)

- [M13 Anny vs MHR full-body model evaluation (experimental)](docs/m13-body-models.md)
- [M14 step 1: MHR named scale parameters and body identity (diagnostic)](docs/m14-mhr-controls.md)
- [M14 step 2: MHR named body measurement controls (diagnostic)](docs/m14-named-controls.md)
- [M14 step 3: local MHR studio (optional PC tool, experimental)](docs/m14-studio.md)
- [M14: MHR named face measurement controls (diagnostic)](docs/m14-face-controls.md)
- [M14: photo fitting on synthetic renders (gate not passed, not used)](docs/m14-photo-fit.md)

- [Architecture and acceptance criteria](docs/architecture.md)
- [Roadmap](docs/roadmap.md)
- [Privacy and third-party licensing](docs/privacy.md)
- [Agent contribution rules](AGENTS.md)

## Privacy

This is a public repository. Never commit real photos, personal geometry, body measurements, personal profiles, preference logs or API credentials. Keep personal data local and use fictional examples in public development.

## License

MIT for original project code. Third-party components, model weights and datasets retain their respective terms.

## 日本語

本人の顔を数値モデルとして調整し、メイクや髪型を比較できるオープンソースの美容シミュレーター。最初は2D・ブラウザ内処理・手動編集を優先し、将来的に画像からの校正や個人の選好に応じた提案へ拡張する。
