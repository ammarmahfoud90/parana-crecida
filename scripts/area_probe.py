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
    pos = ee.Image.pixelCoordinates(native)
    idx = pos.select("y").subtract(top).multiply(w).add(pos.select("x")).subtract(left).toInt()
    eearea = mask.selfMask().multiply(area).rename("area")
    sums = eearea.addBands(idx).reduceRegion(ee.Reducer.sum().group(groupField=1,groupName="id"),
        region,60,maxPixels=1e10).getInfo()["groups"]
    print("GROUP",len(sums),sum(r["sum"] for r in sums))
    grid = dict(dimensions=dict(width=w,height=h),crsCode="EPSG:4326",
                affineTransform=dict(scaleX=sx,scaleY=sy,shearX=0,shearY=0,
                                     translateX=ox+left*sx,translateY=oy+top*sy))
    img=eearea.unmask(0,False).toFloat()
    a=ee.data.computePixels(dict(expression=img,fileFormat="NUMPY_NDARRAY",grid=grid))["area"].ravel()
    ids = np.array([int(r["id"]) for r in sums])
    print("CHECK", w,h,min(ids),max(ids),np.count_nonzero(a),a.sum(dtype=float))
    if min(ids)>=0 and max(ids)<len(a):
        print("MATCH",np.count_nonzero(a[ids]),len(ids),np.sum(abs(a[ids]-[r["sum"] for r in sums])>.01))


if __name__ == "__main__":
    main()
