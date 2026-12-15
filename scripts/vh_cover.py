"""Stratify VH agreement by preceding land cover against the nearest usable Sentinel-2 observation."""
import csv
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from scripts.august_2020 import optical

CASES = ["2020-04-27","2020-08-25","2020-11-17","2021-09-01","2025-10-10","2025-12-09","2026-03-27","2026-11-10"]


def evaluate(end):
    if end not in CASES:
        raise ValueError(end)
    import ee
    from parana_crecida import flooded as fl, floodwater as fw, rainfall
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    with open("docs/corrientes-goya/history/corridor.csv") as f:
        row = next(r for r in csv.DictReader(f) if r["end"] == end and r["status"] == "ok")
    start, stop = map(date.fromisoformat, (row["start"], end))
    region = fl.corridor_geometry(next(s for s in fl.load_corridors() if s.key == "corrientes_goya"))
    raw = fw._vh(region, start, stop)
    vh = raw.mosaic().focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region)
    low = ee.Image(fw.HAND).select("hnd").lte(fw.HAND_LIMIT_M)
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
    radar = vh.lt(-25)

    def band(im):
        # Use the same scene precedence as VH, even when the angle is absent.
        a = im.select("angle").unmask(0)
        return im.select("VH").multiply(0).add(a).toFloat()
    angles = (ee.ImageCollection(fw.S1).filterBounds(region)
              .filterDate(str(start), str(stop+timedelta(days=1)))
              .filter(ee.Filter.eq("instrumentMode", "IW"))
              .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
              .map(band).mosaic())
    # Keep all reference dates out of the antecedent classification.
    cutoff = start - timedelta(days=3)
    labels = (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(region)
              .filterDate(str(cutoff-timedelta(days=45)), str(cutoff)).select("label"))
    mode = labels.mode()
    count = labels.count()
    votes = labels.map(lambda im: im.eq(mode)).sum()
    cover = mode.updateMask(count.gte(2).And(votes.gte(count.multiply(.6)))).unmask(9, False)
    zone = angles.gte(44).And(angles.lt(45)).unmask(0, False)
    # Decimal fields: permanent mask, angular band, cover, optical SCL5, VH, optical.
    code = (radar.toInt().multiply(10).add(wet)
            .add(ref.select("scl").eq(5).multiply(100))
            .add(cover.toInt().multiply(1000)).add(zone.toInt().multiply(10000))
            .add(fw.permanent_water().toInt().multiply(100000))
            .updateMask(low).rename("code").toInt())
    image = code.multiply(0).add(ee.Image.pixelArea()).toDouble().rename("area").addBands(code)
    result = image.reduceRegion(
        reducer=ee.Reducer.sum().group(groupField=1, groupName="code"), geometry=region,
        scale=fl.AREA_SCALE_M, maxPixels=1e10, bestEffort=True).getInfo()
    rows = sorted([[int(r["code"]), round(r["sum"]/1e6, 6)] for r in result["groups"]])
    for i in range(0,len(rows),40):
        print("COVER", json.dumps([end, rows[i:i+40]]), flush=True)
    if not rows:
        raise ValueError("No matched surface")
    Path(end+".json").write_text(json.dumps([end, rows]))


if __name__ == "__main__":
    evaluate(sys.argv[1])
