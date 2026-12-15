"""Map experimental VH confidence and check contemporaneous optical agreement."""
import csv
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from scripts.august_2020 import optical, linked, STEP
import numpy as np
import math

CASES = ["2020-08-25","2021-05-16","2025-09-16","2026-05-26","2026-10-17","2026-11-10"]


def evaluate(end):
    if end not in CASES:
        raise ValueError(end)
    import ee
    from parana_crecida import flooded as fl, floodwater as fw, rainfall
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    with open("docs/corrientes-goya/history/corridor.csv") as f:
        row = next(r for r in csv.DictReader(f) if r["end"] == end and r["status"] == "ok")
    start, stop = map(date.fromisoformat, (row["start"], end))
    reach = next(s for s in fl.load_corridors() if s.key == "corrientes_goya")
    region = fl.corridor_geometry(reach)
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
    axis = ee.Geometry.LineString(reach.centreline).buffer(500)
    layers = {"water": radar.And(low), "perm": fw.permanent_water(),
              "seed": ee.Image.constant(1).clip(axis), "land": cover,
              "zone": angles.gte(44).And(angles.lt(45)),
              "reference": wet.add(1)}
    for i in (1, 2):
        shift = timedelta(days=12*i)
        layers[f"prev{i}"] = fw.water_mask(region, start-shift, stop-shift).add(1)
    image = ee.Image.cat(*[x.rename(k).clip(region).unmask(0, False).toByte()
                           for k,x in layers.items()])
    x,y = zip(*region.bounds(1).coordinates().getInfo()[0])
    # Preserve the production origin, not just its CRS and nominal resolution.
    mask = fw.flood_only(region,start,stop)
    native = mask.projection().atScale(fl.AREA_SCALE_M)
    sx,_,ox,_,sy,oy = native.getInfo()["transform"]
    if abs(sx-STEP)>1e-12 or abs(sy+STEP)>1e-12:
        raise ValueError("Unexpected grid spacing")
    col,first = math.floor((min(x)-ox)/sx),math.floor((max(y)-oy)/sy)
    w,h = math.ceil((max(x)-ox)/sx)-col,math.ceil((min(y)-oy)/sy)-first
    left,top = (ox+col*sx)/STEP,(oy+first*sy)/STEP
    edge = ee.Image.constant(1).clip(region.buffer(-160, 1)).unmask(0,False).Not()
    image = image.addBands(edge.rename("edge").toByte()).addBands(
        ee.Image.pixelArea().rename("area").toDouble())
    parts = []
    for i in range(0, h, 720):
        grid = dict(dimensions=dict(width=w,height=min(720,h-i)), crsCode="EPSG:4326",
                    affineTransform=dict(scaleX=STEP,scaleY=-STEP,shearX=0,shearY=0,
                                         translateX=left*STEP,translateY=(top-i)*STEP))
        part = ee.data.computePixels(dict(expression=image,fileFormat="NUMPY_NDARRAY",grid=grid))
        parts.append(part)
        print("TILE", i, h, flush=True)
    a = np.concatenate(parts)
    # Request the regional reducer's actual overlap weights just for boundary
    # pixels. Interior detections contribute their full ellipsoidal area.
    pos = ee.Image.pixelCoordinates(native).floor()
    idx = pos.select("y").subtract(first).multiply(w).add(pos.select("x")).subtract(col).toInt()
    edge_mask = mask.And(edge).selfMask()
    grouped = (edge_mask.multiply(ee.Image.pixelArea()).rename("m2")
               .addBands(idx.updateMask(edge_mask)).reduceRegion(
                   ee.Reducer.sum().group(groupField=1,groupName="id"),
                   region,fl.AREA_SCALE_M,maxPixels=1e10).getInfo()["groups"])
    weights = a["area"].copy()
    weights[a["edge"]>0] = 0
    for group in grouped:
        index = int(group["id"])
        if not 0 <= index < w*h:
            raise ValueError(index)
        weights.flat[index] = group["sum"]
    active = (a["water"]>0) & (a["perm"]==0)
    full = a["area"][active].sum()/1e6
    total = weights[active].sum()/1e6
    target = fw.area_km2(region,mask)
    print("BALANCE",json.dumps([end,full,total,target,len(grouped)]),flush=True)
    if abs(total-target) > .001 or abs(target-float(row["outside_km2"])) > .051:
        raise ValueError("Grid does not match the regional calculation")
    a["area"] = weights
    analyze(end,a,left,top)


def classify(connected, prior, land, zone):
    score = (2*connected.astype(np.int16) + prior.astype(np.int16)
             + np.isin(land, [0,3]) - np.isin(land, [4,7]) - zone.astype(np.int16))
    return np.clip(score+1, 1, 3).astype("uint8")


def analyze(end, a, left, top):
    import rasterio
    from rasterio.transform import from_origin
    water, permanent = a["water"] > 0, a["perm"] > 0
    active = water & ~permanent & (a["area"] > 0)
    conn = linked(water, water & permanent & (a["seed"] > 0), True)
    prior = (a["prev1"] == 2) | (a["prev2"] == 2)
    missing = (a["prev1"] == 0) | (a["prev2"] == 0)
    rank = classify(conn, prior, a["land"], a["zone"])
    rank[~active] = 0
    with rasterio.open(end+".tif", "w", driver="GTiff", width=a.shape[1], height=a.shape[0],
                       count=1, dtype="uint8", nodata=0, compress="deflate", crs="EPSG:4326",
                       transform=from_origin(left*STEP, top*STEP, STEP, STEP)) as dst:
        dst.write(rank, 1)
        dst.write_colormap(1, {0:(0,0,0,0),1:(208,87,32,255),2:(230,177,51,255),3:(0,111,117,255)})
        dst.update_tags(area_method="Use agreement.csv for boundary-weighted areas", classes="1 low, 2 medium, 3 high", end=end)
    y,x = np.where(active)
    lat = (top-y-.5)*STEP
    lon = (left+x+.5)*STEP
    area = a["area"][y,x]/1e6
    r = rank[y,x].astype(int)
    ref = a["reference"][y,x].astype(int)
    flags = conn[y,x]*8 + prior[y,x]*4 + a["zone"][y,x]*2 + missing[y,x]
    codes = flags.astype(int)*1000 + a["land"][y,x].astype(int)*100 + r*10 + ref
    totals = np.bincount(codes, weights=area)
    stats = [[int(i),round(float(totals[i]),6)] for i in np.flatnonzero(totals)]
    cell, inv = np.unique(np.floor(lat*40).astype(int)*10000+np.floor(lon*40).astype(int),
                          return_inverse=True)
    sums = [np.bincount(inv, weights=area*(r==k)) for k in (1,2,3)]
    cells = [[int((c+5000)//10000), int(c-((c+5000)//10000)*10000),
              *[round(float(v[i]),5) for v in sums]] for i,c in enumerate(cell)]
    for key, rows in (("STATS",stats),("CELLS",cells)):
        for i in range(0,len(rows),60):
            print(key, json.dumps([end,rows[i:i+60]],separators=(",",":")),flush=True)
    Path(end+".json").write_text(json.dumps([end,stats,cells]))


if __name__ == "__main__":
    evaluate(sys.argv[1])
