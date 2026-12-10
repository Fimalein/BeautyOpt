# Architecture and MVP

## Goal
A manually adjustable, reproducible appearance model for exploring makeup, hairstyles and eventually clothing and body proportions. Photo-based calibration is optional; a photo is not required to operate the editor.

## Layers
1. Identity model: versioned, dimensionless facial geometry, relative positions, contours, neutral colors; later body geometry.
2. Style model: hair geometry, brow styling, lip color, blush, liner and other removable layers.
3. Renderer: deterministic SVG or Canvas 2D front view, later side view or 3D adapter. Avoid destructive modification of identity geometry.
4. Analysis: optional landmarks and uncertainty-aware estimates; user can override.
5. Knowledge and recommendation: source-traceable hypotheses, conditions, contraindications/limitations and user-defined desired impression.
6. Preference and experiment log: user-controlled comparisons; future pairwise preference learning. Keep actual user data local.

## MVP
Browser-only static app, SVG and JavaScript with no backend or paid API. Choose this provisional stack for ease of deployment on GitHub Pages, portability and privacy.
- Adjustable face outline, jaw, eye spacing/size/tilt, brow geometry, nose and lips.
- Synchronized numeric inputs and sliders, optional guide lines and model-derived feature points. Future desktop tools: reference image comparison (local only), direct manipulation, zoom and side-by-side style comparison.
- Hair silhouette presets, makeup colors and opacity.
- Explicit identity/style separation, reset, local JSON import/export, schema version and validation.
- Side-by-side comparison using the same identity model.
- Synthetic default model, no uploaded images.

## Acceptance criteria
- Same inputs yield same rendering; changing lipstick never changes facial geometry.
- Parameters are bounded and validated; invalid imports are rejected.
- Export/import round trip preserves settings.
- Desktop-first precision editing, keyboard-accessible controls and responsive mobile fallback. Prioritize modeling quality over mobile-specific optimization.
- No user data leaves the browser; no analytics or external calls.
- Clearly label schematic renders as approximations, not photorealistic predictions.
- Automated tests cover model validation, layer independence and export/import.

## Later
Optional on-device photo calibration (MediaPipe), multi-view fitting, 3D via existing compatible models, source-traceable knowledge, and preference-based recommendations. Research candidate repositories before reuse. Observed celebrity styles do not establish suitability. Validate with controlled comparisons, not popularity or attractiveness scores.
