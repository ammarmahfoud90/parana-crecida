"""Paired exploration on previously scored pixels, never a new holdout."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from scripts.validate_holdout import MAX_LAG, SCALE, metrics

SOURCE = Path("docs/holdout-2026-12-14.json")
METHODS = ("current", "adaptive", "both", "blend", "adaptive_blend")


def cases():
    rows = json.loads(SOURCE.read_text())["rows"]
    return [r for r in rows if r["status"] == "ok" and r["paired_km2"] >= 1000]


def cutoff(p75):
    # Track variation in permanent water brightness without using optical labels.
    if p75 is None:
        raise ValueError("No permanent-water reference")
    return max(-27.0, min(-23.0, p75 + 1.0))


def compare(row, reach):
    import ee
    from parana_crecida import floodwater as fw, flooded as fl

    region = fl.corridor_geometry(reach)
    start, end, target = (date.fromisoformat(row[k]) for k in ("start", "end", "optical_day"))
    def optical(image):
        scl = image.select("SCL")
        good = scl.gte(4).And(scl.lte(6)).focal_min(60, "circle", "meters")
        g, s = image.select("B3"), image.select("B11")
        # MNDWI > 0 for positive denominators, sampled on the SWIR grid.
        g = g.reduceResolution(reducer=ee.Reducer.mean(), maxPixels=16).reproject(s.projection())
        return g.gt(s).updateMask(g.add(s).gt(0)).updateMask(good).rename("water")


    ref = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
           .filterDate(str(target), str(target + timedelta(days=1))).map(optical).mosaic())
    scenes = (ee.ImageCollection(fw.S1).filterBounds(region)
              .filterDate(str(start), str(end + timedelta(days=1)))
              .filter(ee.Filter.eq("instrumentMode", "IW"))
              .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
              .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV")))

    def pair(img):
        pol = img.select(["VH", "VV"])
        return pol.updateMask(pol.mask().reduce(ee.Reducer.min()))

    def stamp(img):
        return img.select("VH").multiply(0).add(img.date().millis().divide(86400000).floor())

    dual = scenes.map(pair)
    lag = dual.map(stamp).mosaic().subtract((target - date(1970, 1, 1)).days).abs()
    smooth = dual.mosaic().focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region)
    vh, vv = smooth.select("VH"), smooth.select("VV")
    permanent = fw.permanent_water()
    stats = vh.updateMask(permanent).reduceRegion(
        reducer=ee.Reducer.percentile([75]), geometry=region, crs="EPSG:4326",
        scale=200, maxPixels=10000000, tileScale=2).getInfo()
    p75 = next(iter(stats.values()), None)
    threshold = cutoff(p75)
    low = ee.Image(fw.HAND).select("hnd").lte(fw.HAND_LIMIT_M)
    preds = {
        "current": fw.water_mask(region, start, end),
        "adaptive": vh.lt(threshold).And(low),
        "both": vh.lt(-25).And(vv.lt(-17)).And(low),
        "blend": vh.add(vv).lt(-42).And(low),
        "adaptive_blend": vh.add(vv).lt(threshold - 17).And(low),
    }
    same_pass = dual.map(stamp).mosaic().eq(fw._vh(region, start, end).map(stamp).mosaic())
    valid = ref.mask().And(lag.lte(MAX_LAG)).And(same_pass).And(permanent.Not())
    for pred in preds.values():
        valid = valid.And(pred.mask())
    bands = [ee.Image.constant(1).rename("area"), ref.rename("reference")]
    for key, pred in preds.items():
        bands.extend([pred.rename(key), pred.And(ref).rename(key + "_tp")])
    values = (ee.Image.cat(*bands).updateMask(valid).multiply(ee.Image.pixelArea())
              .reduceRegion(reducer=ee.Reducer.sum(), geometry=region, scale=SCALE,
                            crs="EPSG:4326", maxPixels=100000000, tileScale=4).getInfo())
    if not values.get("area"):
        raise ValueError("Empty common mask")
    result = dict(key=row["key"], end=row["end"], optical_day=row["optical_day"],
                  area_km2=round(values["area"] / 1e6, 3), p75=p75, threshold=threshold)
    for k in preds:
        tp = values[k + "_tp"]
        result[k] = metrics(tp, max(0, values[k] - tp), max(0, values["reference"] - tp))
    return result


def main():
    from parana_crecida import flooded, rainfall
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reaches = {s.key: s for s in flooded.load_corridors()}

    def evaluate(row):
        try:
            return compare(row, reaches[row["key"]])
        except Exception as exc:
            print(type(exc).__name__, str(exc)[:250], flush=True)
            return dict(key=row["key"], end=row["end"], error=type(exc).__name__)

    results = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for result in pool.map(evaluate, cases()):
            results.append(result)
            print("PAIR", json.dumps(result), flush=True)
            Path("comparison.json").write_text(json.dumps(results, indent=2) + "\n")
    if not results or any("error" in r for r in results):
        raise SystemExit("Incomplete paired comparison")


if __name__ == "__main__":
    main()
