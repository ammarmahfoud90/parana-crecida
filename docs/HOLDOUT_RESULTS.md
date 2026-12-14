# First temporal holdout pilot · 2026-12-14

[Protocol](HOLDOUT.md) · [54 rows](holdout-2026-12-14.json) · [Earth Engine run](https://github.com/ammarmahfoud90/parana-crecida/actions/runs/49355616899)

Of 54 reach-windows, 3 lacked radar, 13 fell below 60% optical coverage,
14 had no matched pixels and 24 had some common area. One was dry in
both products, leaving 23 defined IoUs. Outside the permanent mask, IoU
fell in all 23 relative to total water. Arithmetic means across these
reach-windows were **0.755 total and 0.326 outside**. No pooled area or
river-wide accuracy is implied.

## Sensitivity to matched area

Two footprints covered only 0.210 and 0.208 km², respectively. The latter
was the only Delta pair and had just 0.003 km² classified as water by radar.
The next smallest footprint was over 1,100 km². The following **post hoc**
sensitivity analysis excludes both tiny footprints. It is not a new gate.

| Reach | Pairs ≥1,000 km² | Mean IoU total | Mean IoU outside |
|---|---:|---:|---:|
| puerto_iguazu_libertador | 1 | 0.882 | 0.552 |
| libertador_posadas | 2 | 0.943 | 0.442 |
| posadas_ita_ibate | 4 | 0.887 | 0.409 |
| ita_ibate_corrientes | 3 | 0.696 | 0.279 |
| corrientes_goya | 3 | 0.771 | 0.370 |
| goya_la_paz | 3 | 0.664 | 0.271 |
| la_paz_parana | 3 | 0.672 | 0.271 |
| parana_villa_constitucion | 3 | 0.591 | 0.284 |
| villa_constitucion_ibicuy | 0 | — | — |
| All qualifying pairs | 22 | 0.750 | 0.341 |

At ≥3,000 km², 15 pairs remain (0.762 total, 0.349 outside).
The date mix differs across reaches. September 2024 contributed no usable
pair. Do not rank reaches or infer performance for the Delta. Adjacent
corridors overlap and multiple pairs share acquisition dates.

For La Paz–Paraná on 26 November 2025, the paired footprint contained
99.74 km² of radar water outside the permanent mask versus 20.88 km²
optically (IoU 0.117). Inspect pixels and timing before attributing
disagreement to either sensor. Keep these dates separate from any future
independent test if they inform changes to the method.
