# Agent instructions

BeautyOpt is a public, MIT-licensed, local-first appearance modeling research/development project.

- Treat personal photos, measurements, face/body parameters, preferences, user databases, credentials, and derived biometric data as private. Never commit them or put them in issues, logs, demos or CI artifacts. Use fictional synthetic fixtures only.
- No external image processing, paid API calls, account changes or submissions without explicit owner approval.
- Keep identity geometry, appearance layers, rendering, and preference evaluation separate. No face beautification or attractiveness ranking as an implicit objective.
- Prefer small tested PRs. Document assumptions, coordinate systems, units, limitations, dependencies and validation results. Never claim unrun tests passed.
- Check upstream code, model-weight and dataset licenses separately before copying or distributing. Do not scrape celebrity images or infer that a public image is licensed.
- Recommendations are hypotheses, not objective beauty judgments. Separate observed styles, expert claims, and user preferences.
- Start with the 2D editor; avoid GPU, backend and AI dependencies until needed. Keep static client deployment possible.
- Keep third-party notices for any reused code. Do not modify LICENSE without maintainer approval.
