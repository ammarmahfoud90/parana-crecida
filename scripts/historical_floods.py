"""Frozen VH and VH+VV comparison on historical Paraná rises."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from scripts.validate_holdout import MAX_LAG, MIN_CLEAR, SCALE, metrics, windows

ENDS = ("2017-06-18", "2017-06-30", "2018-02-01", "2018-02-13",
        "2019-06-08", "2019-06-20", "2023-03-19", "2023-03-31")
KEYS = ("posadas_ita_ibate", "ita_ibate_corrientes", "corrientes_goya",
        "goya_la_paz", "la_paz_parana", "parana_villa_constitucion")


def choose(coverage):
    # Prefer the pilot optical coverage rule. Break ties by earlier day.
    if not coverage:
        return None
    return max(coverage, key=lambda d: (coverage[d][0] >= MIN_CLEAR, coverage[d][1], -d))


def compare(reach, start, end, *, coverage_only=False):
    import ee
    from parana_crecida import floodwater as fw, flooded as fl

    region = fl.corridor_geometry(reach)
    result = dict(key=reach.key, start=str(start), end=str(end))

    def optical(image):
        scl = image.select("SCL")
        good = scl.gte(4).And(scl.lte(6)).focal_min(60, "circle", "meters")
        g, s = image.select("B3"), image.select("B11")
        # MNDWI > 0 for positive denominators, sampled on the SWIR grid.
        g = g.reduceResolution(reducer=ee.Reducer.mean(), maxPixels=16).reproject(s.projection())
        return g.gt(s).updateMask(g.add(s).gt(0)).updateMask(good).rename("water")


    optical_collection = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
                          .filterBounds(region)
                          .filterDate(str(start), str(end + timedelta(days=1))))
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
    info = ee.Dictionary({"times": optical_collection.aggregate_array("system:time_start"),
                          "n": scenes.size()}).getInfo()
    if not info["n"]:
        return dict(result, status="no_dual_radar")
    days = sorted({int(t // 86400000) for t in info["times"]})
    if not days:
        return dict(result, status="no_optical")
    radar_day = dual.map(stamp).mosaic()
    native_day = fw._vh(region, start, end).map(stamp).mosaic()
    same_day = radar_day.eq(native_day)
    permanent = fw.permanent_water()

    def reference(d):
        t = ee.Date(d * 86400000)
        return optical_collection.filterDate(t, t.advance(1, "day")).map(optical).mosaic()

    masks = [ee.Image.constant(1).rename("all")]
    for d in days:
        seen = reference(d).mask()
        available = same_day.And(radar_day.subtract(d).abs().lte(MAX_LAG))
        masks.extend([seen.rename(f"c{d}"),
                      seen.And(available).And(permanent.Not()).rename(f"p{d}")])
    coarse = (ee.Image.cat(*masks).multiply(ee.Image.pixelArea())
              .reduceRegion(reducer=ee.Reducer.sum(), geometry=region,
                            crs="EPSG:4326", scale=200, tileScale=4).getInfo())
    coverage = {d: ((coarse.get(f"c{d}") or 0) / coarse["all"],
                    (coarse.get(f"p{d}") or 0) / 1e6) for d in days}
    day = choose(coverage)
    clear, paired = coverage[day]
    result.update(optical_day=str(date(1970, 1, 1) + timedelta(days=day)),
                  clear_fraction=clear, approx_area_km2=round(paired, 3))
    if not paired:
        return dict(result, status="no_overlap")
    if coverage_only:
        return dict(result, status="selected")
    ref = reference(day)
    lag = radar_day.subtract(day).abs()
    smooth = dual.mosaic().focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region)
    vh, vv = smooth.select("VH"), smooth.select("VV")
    low = ee.Image(fw.HAND).select("hnd").lte(10)
    preds = {"current": fw.water_mask(region, start, end),
             "blend": vh.add(vv).lt(-42).And(low)}
    valid = ref.mask().And(lag.lte(MAX_LAG)).And(same_day).And(permanent.Not())
    for pred in preds.values():
        valid = valid.And(pred.mask())
    bands = [ee.Image.constant(1).rename("area"), ref.rename("reference")]
    for key, pred in preds.items():
        bands.extend([pred.rename(key), pred.And(ref).rename(key + "_tp")])
    values = (ee.Image.cat(*bands).updateMask(valid).multiply(ee.Image.pixelArea())
              .reduceRegion(reducer=ee.Reducer.sum(), geometry=region, scale=SCALE,
                            crs="EPSG:4326", maxPixels=100000000, tileScale=4).getInfo())
    if not values.get("area"):
        return dict(result, status="no_overlap")
    result["area_km2"] = round(values["area"] / 1e6, 3)
    for k in preds:
        tp = values[k + "_tp"]
        result[k] = metrics(tp, max(0, values[k] - tp), max(0, values["reference"] - tp))
    result["status"] = "primary" if clear >= MIN_CLEAR and values["area"] >= 1e9 else "limited"
    if any(result[k]["iou"] is None for k in preds):
        result["status"] = "undefined"
    return result


def main():
    from parana_crecida import flooded, floodwater as fw, rainfall
    if (fw.VH_THRESHOLD_DB, fw.HAND_LIMIT_M, MAX_LAG, SCALE, MIN_CLEAR) != (-25, 10, 3, 60, 0.6):
        raise ValueError("Pilot parameters changed")
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reaches = {s.key: s for s in flooded.load_corridors()}
    tasks = [(reaches[k], a, b) for a, b in windows(fw, ENDS) for k in KEYS]

    def evaluate(task):
        reach, a, b = task
        try:
            return compare(reach, a, b)
        except Exception as exc:
            print(type(exc).__name__, str(exc)[:240], flush=True)
            return dict(key=reach.key, start=str(a), end=str(b), status="error")

    rows = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row in pool.map(evaluate, tasks):
            rows.append(row)
            print("EVENT", json.dumps(row), flush=True)
            Path("events.json").write_text(json.dumps(rows, indent=2) + "\n")
    if any(r["status"] == "error" for r in rows) or not any(r["status"] == "primary" for r in rows):
        raise SystemExit("Incomplete historical comparison")


if __name__ == "__main__":
    main()
