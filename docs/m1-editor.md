# M1 editor

Open app/index.html directly in a local browser (no installation), or serve the repository using python -m http.server 8000 and open /app/. No external requests or photo inputs.

Run automated tests with Node.js 20+ using node --test tests/model.test.cjs.

Geometry: SVG viewBox 320×320, x right/y down. Most inputs are dimensionless relative indices (100 = synthetic baseline); eye tilt is degrees (positive = raised outer corner), eye/mouth vertical offsets are viewBox units, brow arch is an arbitrary 0–100 index. The illustration uses simplified symmetric Bézier curves; it does not encode measured anatomy. Bounds are provisional UI limits, not population statistics. Parameters are not entirely perceptually independent: e.g. eye position affects derived nose/mouth locations. M1 has no hairstyle/makeup layers; these belong to M2. JSON exports contain identity parameters and schema version only; no storage by default. Imported values are strictly checked and never inserted into SVG as arbitrary strings.

Validation: pure model functions were exercised in a JavaScript isolate before submission (seven checks: deterministic output, round trip, extra key rejection, non-finite rejection, each slider changes output, finite extremes, eye-width geometry isolation). Node test runner and browser UI were not executed; review before merge. Accessibility and visual realism require manual verification.

## Desktop-first editing

Desktop is the primary authoring target. Sliders and integer fields are synchronized; invalid numeric edits restore the last valid value. The optional guide overlay uses schematic model coordinates, not measured anatomical landmarks, and is excluded from exported JSON. Larger displays use a two-column control panel and larger preview, with mobile fallback. Direct manipulation, reference-image overlays, and style comparison remain future work. These UI changes have not yet been verified in a real browser.

A JavaScript mock-DOM check of the fetched source passed 6/6 checks: 17 controls, numeric-to-slider synchronization, rejection/restoration of invalid numeric input, slider-to-numeric synchronization, guide element count, and reset. This does not verify real browser events, accessibility, CSS or rendering.
