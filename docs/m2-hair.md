# M2 hair editor (first increment)

The hair layer is separately validated and rendered before/after the unchanged face SVG. Nine integer controls, arbitrary RGB hair color, visibility and five schematic presets. Hair has its own schema v1 JSON import/export; M1 identity files remain unchanged. Geometry and style never share mutable state. Hair starts hidden. Style reset is separate from identity reset.

Controls are relative illustration parameters, not centimeters or measured hair characteristics. Length is limited by the 320×320 viewBox. Density approximates coverage and opacity; side volume, crown, parting, fringe, framing, layers and wave are simplified curves, not physical hair simulation. No asset or photograph is included. Makeup and A/B comparison are future increments of #2.

Pre-commit isolate checks: 9/9 passed including 512 boundary combinations. Node and browser CI results must be checked separately. Review visual quality before merge.
