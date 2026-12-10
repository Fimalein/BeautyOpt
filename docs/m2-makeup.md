# M2 makeup and comparison

An optional makeup layer with 20 relative controls and five colors, independent of identity and base palette. It is rendered above the base face and below the front hair. Cosmetics are schematic flat SVG approximations, not calibrated product appearance or physical simulation. No cosmetic edits modify face geometry. Makeup style has separate validated schema v1 JSON; identity and hair files are unchanged. Comparison pins a copy of hair and makeup only; both views share current identity and base palette, so face edits update both. Reference photo and comparison state are temporary and never exported. No external assets or user data are used.

Pre-commit checks: five model test callbacks and editor syntax passed in JavaScript isolate, including 512 mixed boundary cases. Formal Node and Chromium CI pending. Manual visual evaluation remains necessary.
