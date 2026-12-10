# BeautyOpt

Open-source parametric appearance modeling, virtual beauty simulation, and personalized style optimization.

## Vision

Create an editable personal appearance model instead of relying on repeated AI photo manipulation. Explore hairstyles, makeup and eventually clothing while keeping identity geometry consistent. Recommendations should reflect the user's goals and preferences, not universal beauty scores.

## Status

Early schematic prototype: M1 face editor and the first M2 hairstyle increment are merged. Node and Chromium smoke tests passed for both implementation PRs. Manual visual-quality review and makeup/A/B features remain pending.

## Try locally

Download the repository as ZIP, extract it, and open `app/index.html` in Chromium/Chrome/Edge. No dependencies or paid API are needed. Or run `python -m http.server 8000` at the repository root and open `http://127.0.0.1:8000/app/`.

For a public demo, enable GitHub Pages with **GitHub Actions** as the source and manually run **Publish BeautyOpt demo** from the Actions tab (main branch). The workflow packages only the five explicitly allowed app files, not user data or the repository root. Deployment is not yet verified.

## First milestone

- Browser-based 2D face model with manually adjustable proportions.
- Independent hair and makeup layers.
- Local model export/import and side-by-side comparisons.
- Synthetic examples, deterministic rendering, automated validation.
- No backend or paid API required.

Photo calibration, beauty knowledge, preference learning and 3D integration are later milestones.

## Documentation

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
