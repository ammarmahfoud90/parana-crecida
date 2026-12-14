"""Compare sampling and water vote thresholds on disjoint windows."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from scripts.historical_floods import KEYS, compare
from scripts.radar_triplets import diagnose
from scripts.rf_trial import FEATURES, SEED, sample, stack, training_cases
from scripts.validate_holdout import MIN_CLEAR, SCALE, metrics, windows

ENDS = ("2026-01-26", "2026-03-15", "2026-06-19", "2026-10-05")
CUTS = tuple(range(5, 100, 5))
MODELS = ("original", "balanced")


def calibration_cases():
    rows = json.loads(Path("docs/holdout-2026-12-14.json").read_text())["rows"]
    return [r for r in rows if r["key"] in KEYS and r["end"].startswith("2025")
            and r.get("paired_km2", 0) >= 1000]


def stratified(result):
    region, x, y, _ = result
    table = x.addBands(y.rename("label").toInt()).stratifiedSample(
        numPoints=600, classBand="label", region=region, scale=SCALE,
        projection="EPSG:4326", seed=SEED, tileScale=4, geometries=False)
    groups = {0: [], 1: []}
    for f in table.getInfo()["features"]:
        values = [round(f["properties"][k], 5) for k in FEATURES + ["label"]]
        groups[values[-1]].append(values)
    n = min(map(len, groups.values()))
    return groups[0][:n] + groups[1][:n]


def fit(rows):
    import ee

    columns = FEATURES + ["label"]
    def feature(values):
        return ee.Feature(None, ee.Dictionary.fromLists(columns, ee.List(values)))

    table = ee.FeatureCollection(ee.List(rows).map(feature))
    return ee.Classifier.smileRandomForest(
        numberOfTrees=100, variablesPerSplit=3, minLeafPopulation=4,
        bagFraction=0.65, maxNodes=128, seed=SEED).setOutputMode("MULTIPROBABILITY").train(
            features=table, classProperty="label", inputProperties=FEATURES)



def decode(code):
    flags, balanced = divmod(code, 21)
    flags, original = divmod(flags, 21)
    return flags // 4, (flags // 2) % 2, flags % 2, 5 * original, 5 * balanced


def histogram(result, models):
    import ee

    region, x, ref, current = result
    blend = x.select("sum_db").lt(-42).And(x.select("hand").lte(10))
    code = ref.toInt().multiply(4).add(current.multiply(2)).add(blend).toInt()
    for model in models:
        # Water is class 1. Group votes at exact multiples of 5 percentage points.
        votes = x.classify(model).arrayGet([1]).multiply(100).round()
        code = code.multiply(21).add(votes.divide(5).floor().toInt()).toInt()
    groups = (ee.Image.pixelArea().addBands(code.rename("code")).updateMask(code.mask())
              .reduceRegion(reducer=ee.Reducer.sum().group(groupField=1, groupName="code"),
                            geometry=region, scale=SCALE, crs="EPSG:4326",
                            maxPixels=100000000, tileScale=4).getInfo().get("groups") or [])
    return [(*decode(g["code"]), g["sum"]) for g in groups]


def score(hist, index, cut=1):
    tp = fp = fn = 0
    for row in hist:
        positive = row[index] >= cut
        if positive and row[0]:
            tp += row[-1]
        elif positive:
            fp += row[-1]
        elif row[0]:
            fn += row[-1]
    return metrics(tp, fp, fn)


def select(curves):
    if not curves:
        raise ValueError("No calibration data")
    def rank(c):
        return (mean(row[c]["iou"] for row in curves), -abs(c - 50), c)
    return max(CUTS, key=rank)


def emit(label, data):
    print(label, json.dumps(data, separators=(",", ":")).replace("{", "<").replace("}", ">"))


def main():
    from parana_crecida import flooded, floodwater as fw, rainfall

    periods = windows(fw, ENDS)
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reaches = {s.key: s for s in flooded.load_corridors()}
    archive = {"training": [], "calibration": [], "tests": []}

    def extract(row):
        result = diagnose(row, reaches[row["key"]], model_data=stack)
        return ([], []) if isinstance(result, dict) else (sample(result), stratified(result))

    samples = [[], []]
    train = training_cases()
    with ThreadPoolExecutor(max_workers=2) as pool:
        for r, pair in zip(train, pool.map(extract, train)):
            item = [r["key"], r["end"]]
            for group, points in zip(samples, pair):
                group.extend(points)
                item.extend([len(points), sum(p[-1] for p in points)])
            archive["training"].append(item)
            emit("FITROW", item)
    if any({p[-1] for p in group} != {0, 1} for group in samples):
        raise ValueError("Missing training class")
    models = [fit(group) for group in samples]

    def measure(meta):
        row = {k: meta[k] for k in ("key", "end", "optical_day")}
        result = diagnose(meta, reaches[meta["key"]], model_data=stack)
        if isinstance(result, dict):
            return dict(row, status=result["status"]), []
        hist = histogram(result, models)
        area = sum(g[-1] for g in hist)
        row["area_km2"] = round(area / 1e6, 3)
        row["status"] = "primary" if area >= 1e9 else "limited"
        if area and not any(g[0] and g[-1] > 0 for g in hist):
            row["status"] = "no_reference_water"
        return row, hist

    curves = [[], []]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row, hist in pool.map(measure, calibration_cases()):
            if row["status"] == "primary":
                for i, name in enumerate(MODELS):
                    curve = {c: score(hist, i + 3, c) for c in CUTS}
                    curves[i].append(curve)
                    row[name] = [curve[c]["iou"] for c in CUTS]
            archive["calibration"].append(row)
            emit("CALROW", row)
    cuts = [select(group) for group in curves]
    archive["cuts"] = cuts
    emit("LOCKED", cuts)

    def test(task):
        key, a, b = task
        meta = compare(reaches[key], a, b, coverage_only=True)
        if meta["status"] != "selected":
            return meta
        if meta["clear_fraction"] < MIN_CLEAR:
            return dict(meta, status="low_clear")
        row, hist = measure(meta)
        if hist:
            row.update(current=score(hist, 1), blend=score(hist, 2))
            for i, name in enumerate(MODELS):
                row[name] = score(hist, i + 3, 50)
                row[name + "_tuned"] = score(hist, i + 3, cuts[i])
        return row

    tasks = [(k, a, b) for a, b in periods for k in KEYS]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row in pool.map(test, tasks):
            archive["tests"].append(row)
            emit("FINALROW", row)
            Path("balanced.json").write_text(json.dumps(archive, indent=2) + "\n")
    if not any(r["status"] == "primary" for r in archive["tests"]):
        raise ValueError("No valid test pairs")


if __name__ == "__main__":
    main()
