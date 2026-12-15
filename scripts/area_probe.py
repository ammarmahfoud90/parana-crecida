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
    print("COUNT",mask.selfMask().reduceRegion(ee.Reducer.count(),region,60).getInfo())
    pos = ee.Image.pixelCoordinates(proj)
    idx = pos.select("y").add(top).multiply(w).add(pos.select("x")).subtract(left).toInt()
    ids = mask.selfMask().multiply(0).add(idx).rename("idx").toInt().reduceRegion(
        ee.Reducer.toList(),region,60,maxPixels=1e10).getInfo()["idx"]
    print("LIST",len(ids),len(set(ids)),min(ids),max(ids))
    for size in [720,h]:
        parts=[]
        for i in range(0,h,size):
            grid = dict(dimensions=dict(width=w,height=min(size,h-i)),crsCode="EPSG:4326",
                        affineTransform=dict(scaleX=STEP,scaleY=-STEP,shearX=0,shearY=0,
                                             translateX=left*STEP,translateY=(top-i)*STEP))
            img=ee.Image.cat(*[m.rename(k).clip(region).unmask(0,False).toByte() for k,m in layers.items()])
            parts.append(ee.data.computePixels(dict(expression=img,fileFormat="NUMPY_NDARRAY",grid=grid)))
        data=np.concatenate(parts)
        for k in layers:
            print("RASTER",size,k,int(data[k].sum()),int(data[k].ravel()[ids].sum()))
        print("SEPARATE",int(((data["water"]>0)&(data["perm"]==0)).sum()))


if __name__ == "__main__":
    main()
