"""Paired comparison outside permanent water, Corrientes-Goya."""
import csv
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from scripts.august_2020 import optical

CASES = ["2025-05-31","2025-07-06","2025-08-23","2025-09-28","2025-11-15","2025-12-21","2026-02-07","2026-04-20","2026-06-07","2026-08-06","2026-09-23","2026-12-04","2020-08-25","2026-11-10"]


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
    scenes = (ee.ImageCollection(fw.S1).filterBounds(region)
              .filterDate(str(start), str(stop+timedelta(days=1)))
              .filter(ee.Filter.eq("instrumentMode", "IW"))
              .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH")))
    if scenes.filter(ee.Filter.listContains("transmitterReceiverPolarisation","VV")).size().getInfo() != scenes.size().getInfo():
        raise ValueError("Single polarization")
    raw = scenes.select("VH")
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

    def dual(im):
        vh0 = im.select("VH")
        return vh0.addBands(im.select(["VV","angle"]).unmask(-999, False).updateMask(vh0.mask()))
    mosaic = scenes.map(dual).mosaic()
    angles = mosaic.select("angle")
    vv = mosaic.select("VV").updateMask(mosaic.select("VV").gt(-999)).focal_median(fl.SPECKLE_RADIUS_M,"circle","meters")
    # Keep all reference dates out of the antecedent classification.
    cutoff = start - timedelta(days=3)
    labels = (ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1").filterBounds(region)
              .filterDate(str(cutoff-timedelta(days=45)), str(cutoff)).select("label"))
    mode = labels.mode()
    count = labels.count()
    votes = labels.map(lambda im: im.eq(mode)).sum()
    cover = mode.updateMask(count.gte(2).And(votes.gte(count.multiply(.6)))).unmask(9, False)
    zone = angles.gte(44).And(angles.lt(45)).unmask(0, False)
    full = vh.mask().gt(0).And(low).And(fw.permanent_water().Not())
    # Require valid VV and angle from the same mosaic source.
    common = full.And(mosaic.select("VH").eq(raw.mosaic())).And(vv.mask().gt(0)).And(angles.gt(0)).And(mosaic.select("VV").gt(-999))
    risk = zone.And(cover.eq(4).Or(cover.eq(7)))
    total = vh.add(vv)
    methods = {"A":radar, "B":radar.And(zone.Not().Or(vh.lt(-26))),
               "C":total.lt(-42), "D":total.lt(-42).And(risk.Not().Or(total.lt(-45)))}
    paired = common.And(wet.mask().gt(0))
    stats = {"full":full, "common":common, "paired":paired,
             "reference":paired.And(wet), "risk":paired.And(risk)}
    for name, x in methods.items():
        stats[name+"_tp"] = paired.And(x).And(wet)
        stats[name+"_fp"] = paired.And(x).And(wet.Not())
        stats[name+"_fn"] = paired.And(x.Not()).And(wet)
    stack = ee.Image.cat(*[x.selfMask().rename(k) for k,x in stats.items()])
    result = stack.multiply(ee.Image.pixelArea()).reduceRegion(
        reducer=ee.Reducer.sum(), geometry=region, scale=fl.AREA_SCALE_M,
        maxPixels=100000000, tileScale=4).getInfo()
    values = {k:round((result[k] or 0)/1e6,6) for k in stats}
    assert 0 <= values["paired"] <= values["common"]+.001 <= values["full"]+.002
    for name in methods:
        assert abs(values[name+"_tp"]+values[name+"_fn"]-values["reference"])<.001
    print("TRIAL4", json.dumps([end,values]), flush=True)
    Path(end+".json").write_text(json.dumps([end,values]))


if __name__ == "__main__":
    evaluate(sys.argv[1])
