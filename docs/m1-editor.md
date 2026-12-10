# M1 editor

Open app/index.html directly in a local browser (no installation), or serve the repository using python -m http.server 8000 and open /app/. No external requests; an optional local reference photo is supported.

Run automated tests with Node.js 20+ using node --test tests/model.test.cjs.

Geometry: SVG viewBox 320×320, x right/y down. Most inputs are dimensionless relative indices (100 = synthetic baseline); eye tilt is degrees (positive = raised outer corner), eye/mouth vertical offsets are viewBox units, brow arch is an arbitrary 0–100 index. The illustration uses simplified Bézier curves with optional vertical eye asymmetry; it does not encode measured anatomy. Bounds are provisional UI limits, not population statistics. Parameters are not entirely perceptually independent: e.g. eye position affects derived nose/mouth locations. M1 has no hairstyle/makeup layers; these belong to M2. JSON exports contain identity parameters, base palette and schema version only; no storage by default. Imported values are strictly checked and never inserted into SVG as arbitrary strings.

Validation: pure model functions were exercised in a JavaScript isolate before submission (seven checks: deterministic output, round trip, extra key rejection, non-finite rejection, each slider changes output, finite extremes, eye-width geometry isolation). Node test runner and browser UI were not executed; review before merge. Accessibility and visual realism require manual verification.

## Desktop-first editing

Desktop is the primary authoring target. Sliders and integer fields are synchronized; invalid numeric edits restore the last valid value. The optional guide overlay uses schematic model coordinates, not measured anatomical landmarks, and is excluded from exported JSON. Larger displays use a two-column control panel and larger preview, with mobile fallback. Direct manipulation and style comparison remain future work. These UI changes have not yet been verified in a real browser.

A JavaScript mock-DOM check of the fetched source passed 6/6 checks: 17 controls, numeric-to-slider synchronization, rejection/restoration of invalid numeric input, slider-to-numeric synchronization, guide element count, and reset. This does not verify real browser events, accessibility, CSS or rendering.

## Geometry detail iteration

Schema v2 adds 7 parameters (24 total): lid crease separation, lower-lid fullness, iris relative size, vertical eye asymmetry, eyebrow thickness, schematic nose-bridge shading, mouth-corner height. Crease, lower lid, brow thickness and mouth corner values are stylized SVG-unit controls, iris size is a relative index, and nose bridge is an arbitrary shading intensity (not physical nose height). Eye asymmetry represents the screen-right minus screen-left eye center y difference in viewBox units. Positive values place the screen-right eye lower. Default v1 profiles migrate to v2 by preserving the 17 old values and supplying defaults for the new ones; invalid legacy inputs are rejected. The renderer also uses fixed subtle cheek shading. It is still a schematic illustration, not a physical model of eyelid folds, iris dimensions or illumination.

Tests cover migration, parameter rendering differences and geometry isolation. Formal Node and real-browser visual/accessibility tests remain pending.

Pre-commit JavaScript isolate checks: 12/12 passed, including 512 mixed extreme parameter combinations and mock-DOM checks. This establishes finite rendering and basic control behavior, not anatomical validity or visual quality.

## Schema v3 and local reference calibration

Four base palette colors (skin, iris, brow and lip) are canonical #rrggbb strings; v1/v2 profiles migrate with synthetic palette defaults. Palette edits never mutate geometry. These are flat display colors, not measured skin tone or calibrated makeup predictions. Hair and makeup layers are still deferred.

An optional local JPEG/PNG/WebP reference photo is displayed above the SVG in a square viewport. Use opacity, scale, horizontal/vertical translation (percent of viewport), rotation and mirror controls to align it manually. The image is decoded via a transient object URL; invalid formats, files over 20 MiB and images over 50 MP are rejected (pixel count is checked after decoding). Replacing or removing the photo releases its URL. No photo bytes, URL or alignment are included in JSON; no persistent photo storage or network API is used. CSP restricts external connections and image/script sources. Real-browser CSP behavior (including file://), decoding, CSS alignment and visual fidelity still require testing. A model reset leaves the reference photo in place so calibration can continue; remove it explicitly or reload.

Pre-commit isolate checks: 9/9 passed (schema/migrations, palette geometry isolation, malformed colors, 24 geometry controls, reference exclusion, script syntax and HTML IDs). Browser image loading and actual alignment remain untested.
