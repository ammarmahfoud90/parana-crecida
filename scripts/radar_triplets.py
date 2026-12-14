"""Matched Sentinel-1 triplets over previously classified pixels."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

from scripts.radar_errors import cases
from scripts.validate_holdout import MAX_LAG, SCALE

OFFSET = 24
FIELDS = ("area", "vh_before", "vh_center", "vh_after", "vv_before",
          "vv_center", "vv_after", "dark_before", "dark_after", "dark_both",
          "drop_3db", "dip_3db", "all_dark", "only_center_dark")


def summarize(groups):
    result = {}
    for g in groups:
        sums = g["sum"]
        if not sums[0]:
            continue
        if len(sums) != len(FIELDS):
            raise ValueError("Unexpected band count")
        result[("tn", "fp", "fn", "tp")[g["code"]]] = {
            name: round(value / (sums[0] if i else 1e6), 6)
            for i, (name, value) in enumerate(zip(FIELDS, sums))
        }
    return result


def diagnose(row, reach, *, distribution=None, model_data=None):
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

    def mosaic(a, b):
        scenes = (ee.ImageCollection(fw.S1).filterBounds(region)
                  .filterDate(str(a), str(b + timedelta(days=1)))
                  .filter(ee.Filter.eq("instrumentMode", "IW"))
                  .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
                  .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV")))

        def tag(img):
            pol = img.select(["VH", "VV"])
            zero = pol.select("VH").multiply(0)
            direction = ee.Number(ee.Algorithms.If(
                ee.Algorithms.IsEqual(img.get("orbitProperties_pass"), "ASCENDING"), 1, -1))
            orbit = ee.Number(img.get("relativeOrbitNumber_start")).multiply(direction)
            day = img.date().millis().divide(86400000).floor()
            return ee.Image.cat(pol, zero.add(orbit).rename("orbit").toInt(),
                                zero.add(day).rename("day").toInt()).updateMask(
                                    pol.mask().reduce(ee.Reducer.min()))

        if not scenes.size().getInfo():
            return None
        return scenes.map(tag).mosaic()

    offsets = (-OFFSET, 0) if model_data is not None else (-OFFSET, 0, OFFSET)
    images = [mosaic(start + timedelta(days=d), end + timedelta(days=d)) for d in offsets]
    before, center = images[:2]
    meta = dict(key=row["key"], optical_day=str(target), end=str(end))
    if any(x is None for x in images):
        return dict(meta, status="missing_window")

    def smooth(img):
        return img.select(["VH", "VV"]).focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region)

    def native_tag(img):
        return img.select("VH").toDouble().multiply(0).add(img.date().millis().divide(1000).floor())

    def dual_tag(img):
        return native_tag(img).updateMask(img.select("VV").mask())

    raw = (ee.ImageCollection(fw.S1).filterBounds(region)
           .filterDate(str(start), str(end + timedelta(days=1)))
           .filter(ee.Filter.eq("instrumentMode", "IW"))
           .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
           .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV")))
    same = raw.map(dual_tag).mosaic().eq(fw._vh(region, start, end).map(native_tag).mosaic())
    lag = center.select("day").subtract((target - date(1970, 1, 1)).days).abs()
    valid = ref.mask().And(lag.lte(MAX_LAG)).And(same).And(fw.permanent_water().Not())
    for other, shift in zip(images, offsets):
        if shift == 0:
            continue
        valid = (valid.And(other.select("orbit").eq(center.select("orbit")))
                 .And(other.select("day").subtract(center.select("day")).eq(shift)))

    series = [smooth(img) for img in images]
    for sm in series:
        valid = valid.And(sm.mask().reduce(ee.Reducer.min()))
    b = series[1].select("VH")
    pred = fw.water_mask(region, start, end)
    valid = valid.And(pred.mask()).And(ee.Image(fw.HAND).select("hnd").mask())
    if model_data is not None:
        return model_data(region, valid, ref, pred, series[0], series[1])
    a, c = series[0].select("VH"), series[2].select("VH")
    category = ref.multiply(2).add(pred).toInt()
    if distribution is not None:
        return distribution(region, valid, category, b, series[1].select("VV"))
    pre, now, post = a.lt(-25), b.lt(-25), c.lt(-25)
    drop = a.subtract(b).gte(3)
    images = [ee.Image.constant(1), a, b, c, *(sm.select("VV") for sm in series),
              pre, post, pre.And(post), drop, drop.And(c.subtract(b).gte(3)),
              pre.And(now).And(post), pre.Not().And(now).And(post.Not())]
    values = (ee.Image.cat(*images).multiply(ee.Image.pixelArea())
              .addBands(category.rename("group")).updateMask(valid))
    n = len(images)
    groups = values.reduceRegion(
        reducer=ee.Reducer.sum().repeat(n).group(groupField=n, groupName="code"),
        geometry=region, scale=SCALE, crs="EPSG:4326", maxPixels=100000000,
        tileScale=4).getInfo().get("groups", [])
    classes = summarize(groups)
    area = sum(d["area"] for d in classes.values())
    if area > row["area_km2"] + 0.1:
        raise ValueError("Matched area exceeds source")
    return dict(meta, status="ok" if area else "no_triplets",
                coverage=round(area / row["area_km2"], 5), classes=classes)


def main():
    from parana_crecida import rainfall, flooded
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reaches = {s.key: s for s in flooded.load_corridors()}

    def evaluate(row):
        return diagnose(row, reaches[row["key"]])

    results = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for result in pool.map(evaluate, cases()):
            results.append(result)
            print("SERIES", json.dumps([result["key"], result["optical_day"], result["status"],
                  result.get("coverage"), [[k, *v.values()] for k, v in result.get("classes", {}).items()]]))
    Path("triplets.json").write_text(json.dumps(results, indent=2) + "\n")
    if not any(r["status"] == "ok" for r in results):
        raise SystemExit("No matched triplets")


if __name__ == "__main__":
    main()
