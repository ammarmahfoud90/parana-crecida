"""Locked temporal Random Forest trial. No production writes."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.historical_floods import compare, KEYS
from scripts.radar_triplets import diagnose, cases
from scripts.validate_holdout import MIN_CLEAR, SCALE, metrics, windows

ENDS = ("2025-09-28", "2026-04-20", "2026-08-30", "2026-12-04")
FEATURES = ["vh", "vv", "sum_db", "difference_db", "hand", "slope", "delta_vh", "delta_vv"]
SEED = 173
METHODS = ("current", "blend", "forest")


def training_cases():
    pilot = json.loads(Path("docs/holdout-2026-12-14.json").read_text())["rows"]
    return cases() + [r for r in pilot if r["end"] < "2025" and r["key"] in KEYS
                      and r.get("paired_km2", 0) >= 1000]


def stack(region, valid, ref, pred, previous, center):
    import ee
    from parana_crecida import floodwater as fw

    vh, vv = center.select("VH"), center.select("VV")
    hydro = ee.Image(fw.HAND)
    hand = hydro.select("hnd")
    slope = ee.Terrain.slope(hydro.select("elv"))
    delta = center.subtract(previous)
    x = ee.Image.cat(vh, vv, vh.add(vv), vv.subtract(vh), hand, slope,
                     delta.select("VH"), delta.select("VV")).rename(FEATURES)
    common = valid.And(x.mask().reduce(ee.Reducer.min()))
    return region, x.updateMask(common), ref.updateMask(common), pred.updateMask(common)


def sample(result):
    import ee

    region, x, y, _ = result
    table = (x.addBands(y.rename("label").toInt())
             .sample(region=region, scale=SCALE, projection="EPSG:4326",
                     numPixels=4800, seed=SEED, tileScale=4, geometries=False)
             .randomColumn("draw", SEED).sort("draw").limit(1200))
    columns = FEATURES + ["label"]
    return [[round(f["properties"][k], 5) for k in columns]
            for f in table.getInfo()["features"]]


def fit(rows):
    import ee

    columns = FEATURES + ["label"]
    def feature(values):
        return ee.Feature(None, ee.Dictionary.fromLists(columns, ee.List(values)))

    table = ee.FeatureCollection(ee.List(rows).map(feature))
    return ee.Classifier.smileRandomForest(
        numberOfTrees=100, variablesPerSplit=3, minLeafPopulation=4,
        bagFraction=0.65, maxNodes=128, seed=SEED).train(
            features=table, classProperty="label", inputProperties=FEATURES)


def evaluate(result, model):
    import ee

    region, x, ref, current = result
    blend = x.select("sum_db").lt(-42).And(x.select("hand").lte(10))
    forest = x.classify(model).eq(1)
    bands = [ref.multiply(0).add(1).rename("area"), ref.rename("optical")]
    for name, p in zip(METHODS, (current, blend, forest)):
        bands.extend([p.rename(name), p.And(ref).rename(name + "_tp")])
    sums = (ee.Image.cat(*bands).multiply(ee.Image.pixelArea()).reduceRegion(
        reducer=ee.Reducer.sum(), geometry=region, crs="EPSG:4326", scale=SCALE,
        maxPixels=100000000, tileScale=4).getInfo())
    if not sums.get("area"):
        return dict(status="no_matches")
    out = {"area_km2": round(sums["area"] / 1e6, 3),
           "status": "primary" if sums["area"] >= 1e9 else "limited"}
    for name in METHODS:
        tp = sums[name + "_tp"]
        out[name] = metrics(tp, max(0, sums[name] - tp), max(0, sums["optical"] - tp))
        if out[name]["iou"] is None:
            out["status"] = "undefined"
    return out


def main():
    from parana_crecida import flooded, floodwater as fw, rainfall

    periods = windows(fw, ENDS)
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reaches = {s.key: s for s in flooded.load_corridors()}
    archive = {"training": [], "tests": []}

    def extract(row):
        result = diagnose(row, reaches[row["key"]], model_data=stack)
        return [] if isinstance(result, dict) else sample(result)

    rows = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        train = training_cases()
        for row, points in zip(train, pool.map(extract, train)):
            summary = [row["key"], row["end"], len(points), sum(p[-1] for p in points)]
            print("TRAIN", json.dumps(summary))
            archive["training"].append(summary)
            rows.extend(points)
    if {p[-1] for p in rows} != {0, 1}:
        raise ValueError("Missing training class")
    model = fit(rows)
    print("MODEL", model.explain().get("importance").getInfo())

    def test(task):
        k, a, b = task
        reach = reaches[k]
        meta = compare(reach, a, b, coverage_only=True)
        if meta["status"] != "selected":
            return meta
        if meta["clear_fraction"] < MIN_CLEAR:
            return dict(meta, status="low_clear")
        result = diagnose(meta, reach, model_data=stack)
        if isinstance(result, dict):
            return dict(meta, status=result["status"])
        return {**meta, **evaluate(result, model)}

    tasks = [(k, a, b) for a, b in periods for k in KEYS]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for result in pool.map(test, tasks):
            archive["tests"].append(result)
            print("TESTROW", json.dumps(result).replace("{", "<").replace("}", ">"))
            Path("rf-report.json").write_text(json.dumps(archive, indent=2) + "\n")
    if not any(r["status"] == "primary" for r in archive["tests"]):
        raise ValueError("Insufficient coverage")


if __name__ == "__main__":
    main()
