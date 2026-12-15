"""Evaluate fixed VH cutoffs against the nearest usable Sentinel-2 observation."""
import csv
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from scripts.august_2020 import optical

CASES = ["2018-02-01","2018-02-13","2019-05-27","2019-06-08","2019-06-20","2019-10-30","2020-08-25","2021-09-01","2025-08-11","2026-03-03","2026-10-29","2026-11-10"]
CUTS = (24, 25, 26, 27, 28)


def evaluate(end):
    import ee
    from parana_crecida import flooded as fl, floodwater as fw, rainfall
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    with open("docs/corrientes-goya/history/corridor.csv") as f:
        row = next(r for r in csv.DictReader(f) if r["end"] == end and r["status"] == "ok")
    start, stop = map(date.fromisoformat, (row["start"], end))
    region = fl.corridor_geometry(next(s for s in fl.load_corridors() if s.key == "corrientes_goya"))
    raw = fw._vh(region, start, stop)
    vh = raw.mosaic().focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region)
    outside = ee.Image(fw.HAND).select("hnd").lte(fw.HAND_LIMIT_M).And(fw.permanent_water().Not())
    def stamp(im):
        return im.multiply(0).add(im.date().difference(ee.Date(str(start)), "day").floor()).toInt()
    source = raw.map(stamp).mosaic()
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
          .filterDate(str(start-timedelta(days=3)), str(stop+timedelta(days=4))).sort("system:time_start"))
    dates = sorted(set(s2.aggregate_array("system:time_start").map(
        lambda t: ee.Date(t).format("yyyy-MM-dd")).getInfo()))
    refs = {date.fromisoformat(d): s2.filterDate(d, ee.Date(d).advance(1,"day"))
            .map(optical).select(["ref","scl","near"]).mosaic() for d in dates}
    mosaics = []
    for day in map(date.fromisoformat, row["acquisitions"].split("|")):
        order = sorted([k for k in refs if abs((k-day).days)<=3],
                       key=lambda k:(abs((k-day).days), k), reverse=True)
        if order:
            mosaics.append(ee.ImageCollection.fromImages([refs[k] for k in order]).mosaic()
                           .updateMask(source.eq((day-start).days)))
    ref = (ee.ImageCollection.fromImages(mosaics).mosaic() if mosaics else
           ee.Image.constant([0,0,0]).rename(["ref","scl","near"]).selfMask())
    wet = ref.select("ref")
    base = vh.lt(-25).And(outside)
    fp = base.And(wet.Not())
    angles = (ee.ImageCollection(fw.S1).filterBounds(region)
              .filterDate(str(start),str(stop+timedelta(days=1)))
              .filter(ee.Filter.eq("instrumentMode","IW"))
              .filter(ee.Filter.listContains("transmitterReceiverPolarisation","VH"))
              .map(lambda im: im.select("angle").updateMask(im.select("VH").mask())).mosaic())
    metrics = {"radar": base, "paired": vh.mask().gt(0).And(outside).And(wet.mask().gt(0)), "bare": fp.And(ref.select("scl").eq(5)),
               "near": fp.And(ref.select("near")), "angle44": fp.And(angles.gte(44)).And(angles.lt(45)),
               "tp44": base.And(wet).And(angles.gte(44)).And(angles.lt(45))}
    for cut in CUTS:
        radar = vh.lt(-cut).And(outside)
        metrics[f"tp{cut}"] = radar.And(wet)
        metrics[f"fp{cut}"] = radar.And(wet.Not())
        metrics[f"fn{cut}"] = vh.gte(-cut).And(outside).And(wet)
    values = ee.Image.cat(*[x.selfMask().rename(k) for k,x in metrics.items()])
    result = values.multiply(ee.Image.pixelArea()).reduceRegion(
        reducer=ee.Reducer.sum(), geometry=region, scale=fl.AREA_SCALE_M,
        maxPixels=1e10, bestEffort=True).getInfo()
    areas = {k: round((result.get(k) or 0)/1e6, 5) for k in metrics}
    print("AREAS", json.dumps([end, list(areas), list(areas.values())]), flush=True)
    if abs(areas["radar"]-float(row["outside_km2"])) > .5:
        raise ValueError("Recheck historical footprint")
    Path(end+".json").write_text(json.dumps([end, areas]))


if __name__ == "__main__":
    evaluate(sys.argv[1])
