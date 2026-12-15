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
    layers = {"water":fw.water_mask(region,start,stop),"perm":fw.permanent_water()}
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
    pos = ee.Image.pixelCoordinates(native)
    idx = pos.select("y").subtract(first).multiply(w).add(pos.select("x")).subtract(col).toInt()
    image = image.addBands(idx.rename("idx"))
    parts = []
    for i in range(0,h,1440):
        grid = dict(dimensions=dict(width=w,height=min(1440,h-i)), crsCode="EPSG:4326",
                    affineTransform=dict(scaleX=STEP,scaleY=-STEP,shearX=0,shearY=0,
                                         translateX=left*STEP,translateY=(top-i)*STEP))
        part = ee.data.computePixels(dict(expression=image,fileFormat="NUMPY_NDARRAY",grid=grid))
        parts.append(part)
        print("TILE", i, h, flush=True)
    a = np.concatenate(parts)
    # Request the regional reducer's actual overlap weights just for boundary
    # pixels. Interior detections contribute their full ellipsoidal area.
    pos = ee.Image.pixelCoordinates(native)
    idx = pos.select("y").subtract(first).multiply(w).add(pos.select("x")).subtract(col).toInt()
    edge_mask = mask.And(edge).selfMask()
    grouped = (edge_mask.multiply(ee.Image.pixelArea()).rename("m2")
               .addBands(idx.updateMask(edge_mask)).reduceRegion(
                   ee.Reducer.sum().group(groupField=1,groupName="id"),
                   region,fl.AREA_SCALE_M,maxPixels=1e10).getInfo()["groups"])
    weights = a["area"].copy()
    print("DEBUG",w,h, a["idx"][0,0],a["idx"][-1,-1],str(grouped[:3]),sum(g["sum"] for g in grouped))
    print("EDGE",np.count_nonzero((a["water"]>0)&(a["perm"]==0)&(a["edge"]>0)),np.where(((a["water"]>0)&(a["perm"]==0)&(a["edge"]>0)).ravel())[0][:5])
    print("LOCAL",a["idx"].ravel()[int(grouped[0]["id"])])
    print("ACTIVE",sum(a["water"].flat[int(g["id"])]>0 and a["perm"].flat[int(g["id"])]==0 for g in grouped))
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


if __name__ == "__main__":
    evaluate("2021-05-16")
    evaluate("2020-08-25")
