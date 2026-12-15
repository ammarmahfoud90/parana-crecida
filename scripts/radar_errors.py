"""Map disagreement within the eight archived historical matches, in km²."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from scripts.validate_holdout import MAX_LAG, SCALE

GRID = ["area", "fp", "fn", "blend_fp", "blend_fn"]
DIAG = ["area", "near_vh", "hand_block_only", "above_hand", "near_optical",
        "scl4", "scl5", "scl6", "lag_0", "lag_1", "lag_2", "lag_3", "blend_water"]


def cases():
    data = json.loads(Path("docs/historical-floods.json").read_text())
    return [r for r in data["rows"] if r["status"] == "primary"]


def verify(row, grid):
    for col in GRID[1:]:
        method = "blend" if col.startswith("blend") else "current"
        expected = row[method][col[-2:] + "_km2"]
        measured = sum(cell[1 + GRID.index(col)] for cell in grid)
        if abs(expected - measured) > 0.02:
            raise ValueError(f"{col} changed: {expected} vs {measured}")


def check_cover(row, groups):
    """Account for the whole historical footprint, including ambiguous cover."""
    m = row["current"]
    totals = [sum(g[i] for g in groups) for i in range(1, 5)]
    if any(abs(a - b) > 0.02 for a, b in zip(
        [sum(totals), *totals[1:]],
        [row["area_km2"], m["fp_km2"], m["fn_km2"], m["tp_km2"]],
    )):
        raise ValueError(f"Land cover changed the comparison footprint: {totals}")


def prior_cover(region, start):
    """Majority of at least three valid daily labels before the radar window."""
    import ee

    collection = (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(region)
                  .filterDate(str(start - timedelta(days=90)), str(start)).select("label"))
    days = collection.aggregate_array("system:time_start").map(
        lambda t: ee.Date(t).format("yyyy-MM-dd")).distinct()

    def daily(d):
        date_utc = ee.Date(d)
        return collection.filterDate(date_utc, date_utc.advance(1, "day")).mosaic()

    # One fully masked image keeps the band schema even for an empty collection.
    empty = ee.Image.constant(0).toByte().rename("label").selfMask()
    labels = ee.ImageCollection.fromImages(days.map(daily).add(empty))
    mode = labels.mode()
    n = labels.count()
    votes = labels.map(lambda im: im.eq(mode)).sum()
    return mode.updateMask(n.gte(3).And(votes.multiply(2).gt(n))).unmask(9, False).toInt()


def diagnose(row, reach, *, cover=False, wind=False):
    import ee
    from parana_crecida import floodwater as fw, flooded as fl

    start, end, target = (date.fromisoformat(row[k]) for k in ("start", "end", "optical_day"))
    region = fl.corridor_geometry(reach)
    def optical(image):
        scl = image.select("SCL")
        good = scl.gte(4).And(scl.lte(6)).focal_min(60, "circle", "meters")
        g, s = image.select("B3"), image.select("B11")
        # MNDWI > 0 for positive denominators, sampled on the SWIR grid.
        g = g.reduceResolution(reducer=ee.Reducer.mean(), maxPixels=16).reproject(s.projection())
        den = g.add(s)
        md = g.subtract(s).divide(den)
        return (ee.Image.cat(g.gt(s).rename("water"), md.rename("md"), scl.rename("class"))
                .updateMask(den.gt(0)).updateMask(good))

    optical_day = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
                   .filterDate(str(target), str(target + timedelta(days=1))).map(optical).mosaic())
    ref = optical_day.select("water")
    scl = optical_day.select("class")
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
    day = (target - date(1970, 1, 1)).days
    radar_day = dual.map(stamp).mosaic()
    native_day = fw._vh(region, start, end).map(stamp).mosaic()
    same_day = radar_day.eq(native_day)
    permanent = fw.permanent_water()

    lag = radar_day.subtract(day).abs()
    smooth = dual.mosaic().focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region)
    vh, vv = smooth.select("VH"), smooth.select("VV")
    low = ee.Image(fw.HAND).select("hnd").lte(10)
    preds = {"current": fw.water_mask(region, start, end),
             "blend": vh.add(vv).lt(-42).And(low)}
    valid = ref.mask().And(lag.lte(MAX_LAG)).And(same_day).And(permanent.Not())
    for pred in preds.values():
        valid = valid.And(pred.mask())

    def grouped(images, group):
        n = len(images)
        values = ee.Image.cat(*images).multiply(ee.Image.pixelArea()).addBands(group.rename("group"))
        grouped_sums = (values.updateMask(valid).reduceRegion(
            reducer=ee.Reducer.sum().repeat(n).group(groupField=n, groupName="code"),
            geometry=region, scale=SCALE, crs="EPSG:4326", maxPixels=100000000,
            tileScale=4).getInfo()["groups"])
        return sorted([[int(g["code"]), *(round(x / 1e6, 6) for x in g["sum"])]
                       for g in grouped_sums])

    xy = ee.Image.pixelLonLat().multiply(10).floor().toInt()
    code = xy.select("longitude").add(1800).multiply(1800).add(xy.select("latitude")).add(900)
    one = ee.Image.constant(1)
    current, blend = preds["current"], preds["blend"]
    if wind:
        from scripts.radar_wind import measure
        return measure(row, region, start, end, ref, current, scl,
                       optical_day.select("md"), low, dual, vv, lag, grouped)
    if cover:
        groups = grouped([current.Not().And(ref.Not()), current.And(ref.Not()),
                          ref.And(current.Not()), current.And(ref)], prior_cover(region, start))
        check_cover(row, groups)
        return [row["key"], row["optical_day"], groups]

    grid = grouped([one, current.And(ref.Not()), ref.And(current.Not()),
                    blend.And(ref.Not()), ref.And(blend.Not())], code)
    verify(row, grid)
    # 0 TN, 1 FP, 2 FN, 3 TP relative to the optical reference.
    kind = ref.multiply(2).add(current).toInt()
    native = (fw._vh(region, start, end).mosaic()
              .focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region))
    diag = grouped([one, native.add(25).abs().lte(2), low.Not().And(native.lt(-25)),
                    low.Not(), optical_day.select("md").abs().lte(0.1),
                    scl.eq(4), scl.eq(5), scl.eq(6),
                    *(lag.eq(i) for i in range(4)), blend], kind)
    return [row["key"], row["optical_day"], grid, diag]


def main():
    from parana_crecida import rainfall, flooded
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reaches = {s.key: s for s in flooded.load_corridors()}

    cover = os.getenv("RADAR_PRIOR_COVER") == "1"

    def evaluate(row):
        return diagnose(row, reaches[row["key"]], cover=cover)

    results = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for result in pool.map(evaluate, cases()):
            results.append(result)
            if cover:
                print("COVER", json.dumps(result), flush=True)
                continue
            for i in range(0, len(result[2]), 40):
                print("CELLS", json.dumps([*result[:2], result[2][i:i+40]]))
            print("DIAG", json.dumps([*result[:2], result[3]]))
    if cover:
        Path("prior-cover.json").write_text(json.dumps(dict(
            source="GOOGLE/DYNAMICWORLD/V1", days=90, min_days=3, unknown=9,
            scale_m=SCALE, columns=["code", "tn", "fp", "fn", "tp"], units="km2",
            rows=results)))
        return
    Path("errors.json").write_text(json.dumps(dict(grid=GRID, diag=DIAG, rows=results)))


if __name__ == "__main__":
    main()
