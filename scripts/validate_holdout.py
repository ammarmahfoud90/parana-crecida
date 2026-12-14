"""Temporal holdout pilot. Does not write production skill or change publication."""
from __future__ import annotations

import json
import os
from datetime import date, timedelta
from pathlib import Path

# Fixed before viewing any scores. Dates are the ends of production cycles.
ENDS = ("2023-11-26", "2024-04-30", "2024-09-21",
        "2025-02-24", "2025-07-30", "2025-11-27")
TUNING = date(2026, 10, 22)
MAX_LAG = 3
MIN_CLEAR = 0.60
SCALE = 60


def windows(fw, ends=ENDS):
    result = []
    for value in ends:
        end = date.fromisoformat(value)
        start = end - timedelta(days=fw.WINDOW_DAYS - 1)
        if not fw.on_grid(end) or (result and start <= result[-1][1]):
            raise ValueError("Expected ordered disjoint production windows")
        if start <= TUNING + timedelta(days=12) and end >= TUNING - timedelta(days=12):
            raise ValueError("Window too close to tuning")
        result.append((start, end))
    return result


def metrics(tp, fp, fn):
    """Inputs in square metres, computed only where both sensors saw ground."""
    def ratio(a, b):
        return round(a / b, 5) if b else None

    return {
        "tp_km2": round(tp / 1e6, 4), "fp_km2": round(fp / 1e6, 4),
        "fn_km2": round(fn / 1e6, 4),
        "optical_km2": round((tp + fn) / 1e6, 4),
        "radar_km2": round((tp + fp) / 1e6, 4),
        "bias_km2": round((fp - fn) / 1e6, 4),
        "iou": ratio(tp, tp + fp + fn), "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
    }


def summarize(counts):
    # A fully masked reduction can return null. A measured zero is valid.
    if not counts.get("paired"):
        return {"status": "no_paired_pixels"}
    result = {"status": "ok", "paired_km2": round(counts["paired"] / 1e6, 3)}
    for name in ("total", "outside"):
        area = counts.get(name + "_area")
        result[name + "_km2_evaluated"] = round(area / 1e6, 3) if area else None
        result[name] = (metrics(*(counts[name + "_" + k] for k in ("tp", "fp", "fn")))
                        if area else None)
    return result


def compare(region, start, end, fw):
    import ee

    def reduce(image, scale):
        return image.multiply(ee.Image.pixelArea()).reduceRegion(
            reducer=ee.Reducer.sum(), geometry=region, crs="EPSG:6933",
            scale=scale, maxPixels=100_000_000, tileScale=4)

    def optical(image):
        scl = image.select("SCL")
        good = scl.gte(4).And(scl.lte(6)).focal_min(60, "circle", "meters")
        g, s = image.select("B3"), image.select("B11")
        # MNDWI > 0 for positive denominators, sampled on the SWIR grid.
        g = g.reduceResolution(reducer=ee.Reducer.mean(), maxPixels=16).reproject(s.projection())
        return g.gt(s).updateMask(g.add(s).gt(0)).updateMask(good).rename("water")

    images = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
              .filterDate(start.isoformat(), (end + timedelta(days=1)).isoformat()))
    radar = fw._vh(region, start, end)
    info = ee.Dictionary({"times": images.aggregate_array("system:time_start"),
                          "radar": radar.size()}).getInfo()
    if not info["radar"]:
        return {"status": "no_radar"}
    days = sorted({int(t // 86400000) for t in info["times"]})
    if not days:
        return {"status": "no_optical"}

    def reference(day):
        d = ee.Date(day * 86400000)
        return images.filterDate(d, d.advance(1, "day")).map(optical).mosaic()

    # Choose the clearest date without looking at agreement or water area.
    masks = [ee.Image.constant(1).rename("all")]
    for day in days:
        masks.append(reference(day).mask().rename("d" + str(day)))
    coverage = reduce(ee.Image.cat(*masks), 200).getInfo()
    fractions = {d: (coverage.get("d" + str(d)) or 0) / coverage["all"] for d in days}
    day = max(days, key=fractions.get)
    meta = {"optical_day": (date(1970, 1, 1) + timedelta(days=day)).isoformat(),
            "clear_fraction_200m": round(fractions[day], 4)}
    if fractions[day] < MIN_CLEAR:
        return dict(meta, status="low_optical_coverage")

    def stamp(image):
        # Same order and native mask as the VH mosaic, before speckle filtering.
        return image.multiply(0).add(image.date().millis().divide(86400000).floor())

    lag = radar.map(stamp).mosaic().subtract(day).abs()
    ref, pred = reference(day), fw.water_mask(region, start, end)
    valid = ref.mask().And(pred.mask()).And(lag.lte(MAX_LAG))
    paired = ee.Image.constant(1).updateMask(valid)
    bands = [paired.rename("paired")]
    for name, domain in (("total", paired),
                         ("outside", paired.updateMask(fw.permanent_water().Not()))):
        bands.extend([domain.rename(name + "_area"),
                      ref.And(pred).updateMask(domain).rename(name + "_tp"),
                      ref.Not().And(pred).updateMask(domain).rename(name + "_fp"),
                      ref.And(pred.Not()).updateMask(domain).rename(name + "_fn")])
    counts = reduce(ee.Image.cat(*bands), SCALE).getInfo()
    return {**meta, **summarize(counts)}


def main():
    from parana_crecida import flooded, floodwater as fw, rainfall

    periods = windows(fw)
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    rows = []
    report = {"schema": 1, "mask_version": fw.MASK_VERSION,
              "tuning_day": TUNING.isoformat(), "max_lag_days": MAX_LAG,
              "min_clear": MIN_CLEAR, "scale_m": SCALE, "rows": rows}
    for reach in flooded.load_corridors():
        region = flooded.corridor_geometry(reach)
        for start, end in periods:
            row = {"key": reach.key, "start": str(start), "end": str(end)}
            try:
                row.update(compare(region, start, end, fw))
            except Exception as exc:
                row.update(status="error", error_type=type(exc).__name__)
                print(str(exc)[:300], flush=True)
            rows.append(row)
            print(json.dumps(row), flush=True)
            Path("holdout.json").write_text(json.dumps(report, indent=2) + "\n")
    if any(r["status"] == "error" for r in rows) or not any(
            r.get("outside") and r["outside"]["iou"] is not None for r in rows):
        raise SystemExit("Incomplete pilot. Inspect holdout.json before using results.")


if __name__ == "__main__":
    main()
