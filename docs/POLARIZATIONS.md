# Radar comparison outside permanent water

[Run 49363774056](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49363774056) · [Paired measurements](polarizations-2026-12-14.json) · [Implementation](../scripts/compare_polarizations.py)

**Candidate for a fresh test: VH + VV < −42 dB** (sum of backscatter values
in dB). Leave the published mask unchanged. The adaptive variants did not
beat this fixed combination on mean IoU or mean absolute area discrepancy.

## Design

We reused the 22 [pilot](HOLDOUT_RESULTS.md) reach-windows with ≥1,000 km²
paired coverage before removing permanent water. Those dates now constitute
exploratory data. All five methods use the same paired pixels, outside the
JRC permanent mask, with HAND ≤10 m, same-day raw radar mosaic attribution
between methods and ≤3 days to the selected Sentinel-2 date. The comparison
uses the pilot's MNDWI reference and area weights. All 22 baseline IoUs
match the archived pilot to five decimals. No Delta case met the area cutoff.

A is the reach-window 75th percentile of filtered VH over permanent water
at 200 m plus 1 dB, bounded to [−27, −23]. All thresholds below use dB.
The table gives arithmetic means across reach-windows. Bias is radar minus
optical area, MAE is the mean absolute difference on the matched footprint.
Wins count strictly higher IoU than current.

| Rule | IoU | Precision | Recall | Bias km² | MAE km² | Wins |
|---|---:|---:|---:|---:|---:|---:|
| current · VH < −25 | 0.3406 | 0.5504 | 0.5169 | +8.81 | 40.97 | — |
| adaptive · VH < A | 0.3005 | 0.5052 | 0.5472 | +63.85 | 94.52 | 6 |
| both · VH < −25 and VV < −17 | 0.3539 | 0.6553 | 0.4608 | −25.84 | 37.72 | 15 |
| blend · VH + VV < −42 | 0.3806 | 0.6072 | 0.5392 | −7.27 | 33.16 | 19 |
| adaptive_blend · VH + VV < A − 17 | 0.3592 | 0.5742 | 0.5524 | +10.48 | 47.69 | 14 |

## Sensitivity to date

| Window end | Pairs | Current IoU | Blend IoU | Current MAE km² | Blend MAE km² |
|---|---:|---:|---:|---:|---:|
| 2023-11-26 | 2 | 0.3765 | 0.3221 | 124.86 | 160.68 |
| 2024-04-30 | 5 | 0.4190 | 0.4749 | 13.26 | 12.53 |
| 2025-07-30 | 7 | 0.3509 | 0.4115 | 31.75 | 10.18 |
| 2025-11-27 | 8 | 0.2736 | 0.3092 | 45.39 | 34.27 |

The fixed blend reduced absolute area discrepancy in 18/22 pairs. It lost
IoU in Posadas–Itá Ibaté and Itá Ibaté–Corrientes in November 2023 and
Paraná–Villa Constitución in April 2024. The two 2023 cases show greater
underestimation on average. Fifteen pairs came from 2025. Shared dates,
overlapping corridors and variable observed areas limit generalization.
Sentinel-2 is an imperfect reference. These measures do not establish true
inundated area or independent skill. Test the frozen blend on unseen dates
including high-water events before considering any production change.

Reproduce from the repository root with the gee extra installed and Earth
Engine authenticated using `python -m scripts.compare_polarizations`.
