"""Isolate regional vs raster evaluation on the May 2021 control case."""
import os
import math
from datetime import date
import numpy as np
from scripts.august_2020 import STEP


def main():
    import ee
    from parana_crecida import floodwater as fw, flooded as fl, rainfall
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reach = next(s for s in fl.load_corridors() if s.key=="corrientes_goya")
    region = fl.corridor_geometry(reach)
    start, end = date(2021,5,5), date(2021,5,16)
    water = fw.water_mask(region,start,end)
    perm = fw.permanent_water()
    mask = water.And(perm.Not())
    print("PROJECTION", mask.projection().getInfo())
    proj = ee.Projection("EPSG:4326").atScale(60)
    print("GRID", proj.getInfo())
    x,y = zip(*region.bounds(1).coordinates().getInfo()[0])
    left, top = math.floor(min(x)/STEP), math.ceil(max(y)/STEP)
    w,h = math.ceil(max(x)/STEP)-left,top-math.floor(min(y)/STEP)
    area = ee.Image.pixelArea()
    layers = dict(raw=mask, water=water, perm=perm, pinned=mask.reproject(proj),
                  fixed=water.reproject(proj).And(perm.reproject(proj).Not()),
                  onlyperm=water.And(perm.reproject(proj).Not()),
                  onlywater=water.reproject(proj).And(perm.Not()))
    values = ee.Image.cat(*[m.selfMask().multiply(area).rename(k) for k,m in layers.items()])
    options = dict(geometry=region,maxPixels=1e10)
    for name,opts in [('native',dict(scale=60)),('tile4',dict(scale=60,tileScale=4)),
                      ('explicit',dict(crs=proj)),('box',dict(scale=60,geometry=region.bounds(1)))]:
        print("REDUCE",name,values.reduceRegion(reducer=ee.Reducer.sum(),**{**options,**opts}).getInfo())
    native = mask.projection().atScale(60)
    info = native.getInfo()
    print("NATIVE",info)
    print("PIN",fw.area_km2(region, mask.reproject(native)))
    sx,_,ox,_,sy,oy = info["transform"]
    left,top=math.floor((min(x)-ox)/sx),math.floor((max(y)-oy)/sy)
    w,h=math.ceil((max(x)-ox)/sx)-left,math.ceil((min(y)-oy)/sy)-top
    # The old grid and native grid must differ in this diagnostic.
    base = fw.area_km2(region,mask)
    if abs(base-fw.area_km2(region,mask.reproject(native))) > .001:
        raise ValueError("Native projection changed")


if __name__ == "__main__":
    main()
