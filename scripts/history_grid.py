"""Measure the historical Corrientes–Goya grid with the production VH mask."""
import json
import os
import sys
from datetime import date, timedelta, timezone, datetime
from pathlib import Path
from time import sleep

from parana_crecida import flooded as fl, floodwater as fw, rainfall


def windows():
    end = date(2026, 12, 4)
    while end - timedelta(days=11) >= date(2016, 1, 1):
        yield end
        end -= timedelta(days=12)


def measure(region, end, common=False):
    import ee
    start = end - timedelta(days=11)
    scenes = fw._vh(region, start, end)
    if common:
        # A single fixed footprint chosen by date, not by detected water.
        footprint = (fw._vh(region, date(2023, 1, 7), date(2023, 1, 18))
                     .filter(ee.Filter.eq("relativeOrbitNumber_start", 68))
                     .mosaic().clip(region).mask().gt(0))
        scenes = scenes.filter(ee.Filter.eq("relativeOrbitNumber_start", 68))
        vh = scenes.mosaic().focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region)
        water = (vh.lt(fw.VH_THRESHOLD_DB)
                 .And(ee.Image(fw.HAND).select("hnd").lte(fw.HAND_LIMIT_M))
                 .updateMask(footprint))
    else:
        water = fw.water_mask(region, start, end)
    outside = water.And(fw.permanent_water().Not())
    pixels = ee.Image.pixelArea()

    def reduce(img, scale):
        return img.multiply(pixels).reduceRegion(
            reducer=ee.Reducer.sum(), geometry=region, scale=scale,
            maxPixels=1e10, bestEffort=True)

    areas = reduce(ee.Image.cat(water.selfMask().rename("total"),
                                outside.selfMask().rename("outside")), fl.AREA_SCALE_M)
    mask = scenes.mosaic().clip(region).mask()
    if common:
        mask = mask.updateMask(footprint)
    seen = reduce(mask.rename("seen"), 200)
    return ee.Dictionary(dict(end=str(end), times=scenes.aggregate_array("system:time_start"),
        orbits=scenes.aggregate_array("relativeOrbitNumber_start").distinct().sort(),
        satellites=scenes.aggregate_array("platform_number").distinct().sort(),
        stats=ee.Algorithms.If(scenes.size(), ee.Dictionary(areas).combine(seen), ee.Dictionary({}))))


def batch(region, dates):
    import ee
    for attempt in range(3):
        try:
            return ee.List([measure(region, end, os.getenv("DOMAIN") == "fixed68") for end in dates]).getInfo()
        except Exception:
            if len(dates) > 1:
                mid = len(dates)//2
                return batch(region, dates[:mid]) + batch(region, dates[mid:])
            if attempt == 2:
                raise
            sleep(4 * (attempt + 1))


def main(part):
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reach = next(s for s in fl.load_corridors() if s.key == "corrientes_goya")
    region = fl.corridor_geometry(reach)
    if os.getenv("DOMAIN") == "fixed68":
        import ee
        footprint = (fw._vh(region, date(2023, 1, 7), date(2023, 1, 18))
                     .filter(ee.Filter.eq("relativeOrbitNumber_start", 68))
                     .mosaic().clip(region).mask().gt(0))
        extent = footprint.rename("area").multiply(ee.Image.pixelArea()).reduceRegion(
            reducer=ee.Reducer.sum(), geometry=region, scale=200, maxPixels=1e10).getInfo()
        print("EXTENT", extent["area"]/1e6)
    dates = sorted(windows())[part::4]
    with Path(f"grid-{part}.jsonl").open("w") as f:
        for i in range(0, len(dates), 4):
            for item in batch(region, dates[i:i+4]):
                times = item.pop("times")
                item["dates"] = sorted({str(datetime.fromtimestamp(t/1000, timezone.utc).date())
                                        for t in times})
                item["scenes"] = len(times)
                s = item.pop("stats")
                for name in ("total", "outside", "seen"):
                    value = s.get(name)
                    item[name] = None if value is None else round(value/1e6, 1)
                line = json.dumps(item, separators=(",", ":"))
                print("GRID", line, flush=True)
                print(line, file=f, flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]))
