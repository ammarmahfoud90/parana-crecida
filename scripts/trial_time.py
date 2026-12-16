"""Same-orbit temporal comparison outside permanent water, Corrientes-Goya."""
import csv
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from scripts.august_2020 import optical

CASES = ["2025-06-12","2025-07-18","2025-09-04","2025-10-22","2025-11-03","2026-01-14","2026-02-19","2026-04-08","2026-05-14","2026-07-25","2026-08-30","2026-09-11","2020-08-25","2026-11-10"]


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

    def orbit(im):
        return im.select("VH").multiply(0).add(ee.Number(im.get("relativeOrbitNumber_start"))).toInt()
    track = scenes.map(orbit).mosaic()
    tracks = sorted(set(scenes.aggregate_array("relativeOrbitNumber_start").getInfo()))
    archive = (ee.ImageCollection(fw.S1).filterBounds(region)
               .filterDate(str(start-timedelta(days=180)), str(start))
               .filter(ee.Filter.eq("instrumentMode","IW"))
               .filter(ee.Filter.listContains("transmitterReceiverPolarisation","VH"))
               .filter(ee.Filter.listContains("transmitterReceiverPolarisation","VV")))
    layers = []
    for num in tracks:
        series = archive.filter(ee.Filter.eq("relativeOrbitNumber_start", num))
        days = sorted({date(1970,1,1)+timedelta(days=int(ms)//86400000)
                       for ms in series.aggregate_array("system:time_start").getInfo()})

        def daily(d):
            images = series.filterDate(str(d),str(d+timedelta(days=1))).select(["VH","VV"])
            x = images.mosaic()
            ok = x.mask().reduce(ee.Reducer.min())
            return x.focal_median(fl.SPECKLE_RADIUS_M,"circle","meters").updateMask(ok).toFloat()

        blank = ee.Image.constant([0,0]).rename(["VH","VV"]).toFloat().selfMask()
        split = start-timedelta(days=36)
        past = ee.ImageCollection.fromImages([blank]+[daily(d) for d in days if d<split])
        recent = ee.ImageCollection.fromImages([blank]+[daily(d) for d in days if d>=split])
        def dark(im):
            return im.select("VH").add(im.select("VV")).lt(-42).rename("dark")
        layer = (past.median().rename(["medh","medv"])
                 .addBands(past.select("VH").count().rename("n"))
                 .addBands(recent.map(dark).sum().rename("repeat"))
                 .addBands(recent.select("VH").count().rename("nr")))
        layers.append(layer.toFloat().updateMask(track.eq(num)))
    hist = ee.ImageCollection.fromImages(layers).mosaic()
    full = vh.mask().gt(0).And(low).And(fw.permanent_water().Not())
    common = full.And(angles.gt(0)).And(mosaic.select("VV").gt(-999)).And(vv.mask().gt(0))
    paired = common.And(wet.mask().gt(0))
    known = hist.select("n").unmask(0,False).gte(4)
    repeat = hist.select("repeat").unmask(0,False).gte(2)
    drop = hist.select("medh").subtract(vh).add(hist.select("medv").subtract(vv)).divide(2)
    total = vh.add(vv)
    c = total.lt(-42)
    change = drop.unmask(0,False).gte(2)
    e = c.And(known.Not().Or(change))
    f = e.Or(c.And(repeat))
    g = f.Or(total.lt(-39).And(known).And(drop.unmask(0,False).gte(3)))
    methods = {"A":radar, "C":c, "E":e, "F":f, "G":g}
    stats = {"full":full,"common":common,"paired":paired,"reference":paired.And(wet),
             "history":paired.And(known),"recent":paired.And(hist.select("nr").unmask(0,False).gte(2)),
             "repeat":paired.And(repeat),"fallback":paired.And(c).And(known.Not())}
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
    print("TIME5", json.dumps([end,values]), flush=True)
    Path(end+".json").write_text(json.dumps([end,values]))


if __name__ == "__main__":
    evaluate(sys.argv[1])
