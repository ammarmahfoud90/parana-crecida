"""Area-weighted joint histograms conditional on production radar detections."""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.radar_triplets import cases, diagnose, SCALE


def decode(code):
    # Half-dB bin indices. The extrema include the tails.
    label, pair = divmod(code, 65536)
    vh, vv = divmod(pair, 256)
    return label, vh - 160, vv - 160


def histogram(region, valid, category, vh, vv):
    import ee

    def index(band):
        return band.multiply(2).floor().add(160).clamp(0, 255).toInt()

    key = category.toInt().multiply(65536).add(index(vh).multiply(256)).add(index(vv))
    values = ee.Image.pixelArea().addBands(key.rename("code")).updateMask(
        valid.And(category.eq(1).Or(category.eq(3))))
    groups = values.reduceRegion(
        reducer=ee.Reducer.sum().group(groupField=1, groupName="code"),
        geometry=region, crs="EPSG:4326", scale=SCALE, maxPixels=100000000,
        tileScale=4).getInfo()["groups"]
    return sorted([[*decode(g["code"]), round(g["sum"], 2)] for g in groups])


def verify(bins, source):
    for label, name in ((1, "fp"), (3, "tp")):
        area = sum(m for c, _, _, m in bins if c == label) / 1e6
        if abs(area - source[name]["area"]) > 0.01 or area <= 0:
            raise ValueError(f"Area mismatch for {name}: {area}")


def main():
    from parana_crecida import rainfall, flooded
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reaches = {s.key: s for s in flooded.load_corridors()}
    archive = json.loads(Path("docs/radar-triplets.json").read_text())["rows"]
    previous = {(r["key"], r["day"]): r for r in archive}

    def evaluate(row):
        k, d = row["key"], row["optical_day"]
        bins = diagnose(row, reaches[k], distribution=histogram)
        verify(bins, previous[k, d])
        return [k, d, bins]

    results = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row in pool.map(evaluate, cases()):
            results.append(row)
            for i in range(0, len(row[2]), 80):
                print("BINS", json.dumps([*row[:2], i, row[2][i:i+80]], separators=(",", ":")))
    Path("distributions.json").write_text(json.dumps(results) + "\n")


if __name__ == "__main__":
    main()
