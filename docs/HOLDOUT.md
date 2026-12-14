# Temporal holdout pilot for open water

Run `python scripts/validate_holdout.py` from the repository root with the
project and its gee extra installed and Earth Engine authenticated. The output
is a separate local holdout.json. No change to mask_skill.json, thresholds,
website or publication decisions. The GitHub pilot saves a run artifact.

## Design frozen before scoring

- Known tuning target: 2026-10-22 ±6 days, Sentinel-2 MNDWI > 0.
  Default tuning reaches: Corrientes–Goya, Goya–La Paz and Paraná–Villa
  Constitución. Keep production VH < −25 dB and HAND ≤ 10 m fixed.
- Six calendar windows ending 2023-11-26, 2024-04-30, 2024-09-21,
  2025-02-24, 2025-07-30 and 2025-11-27. These sample several seasons,
  without claiming independent hydrologic events or spatial holdout.
  No overlapping windows, no dates within 12 days of the tuning target.
- For each corridor and window, use the single clearest UTC day by valid
  Sentinel-2 area at 200 m (earliest on ties). Keep SCL 4–6, erode by 60 m,
  require positive denominator, average green to SWIR grid before MNDWI.
  Require ≥60% optical coverage. No additional cloud probability or projected
  shadow filter yet.
- Score only joint observations with raw VH mosaic dates within three UTC
  days of that optical day. The date describes the central pixel before
  spatial filtering. The matched subset may represent little of the reach.
  Read paired_km2 and outside_km2_evaluated alongside each score.
- At 60 m on EPSG:6933, compute area-weighted confusion terms for all open
  water, then exclude the same permanent-water mask from **both** sensors.
  Bias is radar minus optical km² on the matched footprint. A null metric
  means undefined. No-data windows are retained with a status.
- Do not add overlapping reaches or extrapolate to the whole river. Optical
  water is a proxy and may miss water under vegetation. These are preliminary
  comparisons, not a replacement for event-stratified validation, an
  independent reference or uncertainty estimates. If results guide tuning,
  reserve fresh dates for the next test.
