"""Production-grid check and incidence-angle stratification for August 2020."""
import json
import os
from datetime import timedelta
from pathlib import Path

from scripts.august_2020 import START, END, EPOCH, optical

COLUMNS = ["code", "outside_radar", "paired", "tp", "fp", "fn", "scl5_fp", "near_fp", "tn_scl5", "inside_radar"]


def main():
    import ee
    from parana_crecida import flooded as fl, floodwater as fw, rainfall
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reach = next(s for s in fl.load_corridors() if s.key == "corrientes_goya")
    region = fl.corridor_geometry(reach)
    raw = (ee.ImageCollection(fw.S1).filterBounds(region)
           .filterDate(str(START), str(END+timedelta(days=1)))
           .filter(ee.Filter.eq("instrumentMode","IW"))
           .filter(ee.Filter.listContains("transmitterReceiverPolarisation","VH")))

    def stamp(im):
        day = im.date().difference(ee.Date(str(EPOCH)), "day").floor().add(1)
        theta = im.select("angle").unmask(0).floor()
        return (im.select("VH").unmask(0).multiply(0).add(theta).add(day.multiply(100))
                .mask(im.select("VH").mask().gt(0)).toInt())

    code = raw.map(stamp).mosaic().rename("code")
    day = code.divide(100).floor()
    water = fw.water_mask(region, START, END)
    perm = fw.permanent_water()
    radar = water.And(perm.Not())
    s2 = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
          .filterDate("2020-08-11","2020-08-25").sort("system:time_start"))
    days = sorted(set(s2.aggregate_array("system:time_start").map(
        lambda t: ee.Date(t).format("yyyy-MM-dd")).getInfo()))
    print("SCENES", json.dumps(days), flush=True)
    mosaics = {}
    for d in days:
        mosaics[int(d[-2:])] = s2.filterDate(d, ee.Date(d).advance(1,"day")).map(optical).mosaic()
    rows = []
    for d in [14, 15, 21]:
        order = sorted([k for k in mosaics if abs(k-d)<=3], key=lambda k:(abs(k-d), k), reverse=True)
        ref = ee.ImageCollection.fromImages([mosaics[k] for k in order]).mosaic()
        wet = ref.select("ref")
        paired = water.mask().gt(0).And(perm.Not()).And(wet.mask().gt(0))
        fp = radar.And(wet.Not())
        bare = ref.select("scl").eq(5)
        images = [radar, paired, radar.And(wet), fp, water.Not().And(perm.Not()).And(wet),
                  fp.And(bare), fp.And(ref.select("near")),
                  water.Not().And(perm.Not()).And(wet.Not()).And(bare), water.And(perm)]
        # Reduce bands independently. A shared mask would drop radar detections
        # outside the optical footprint. Preserve fractional pixel weights.
        values = ee.Image.cat(*[x.selfMask().rename(k) for k,x in zip(COLUMNS[1:],images,strict=True)])
        values = values.multiply(ee.Image.pixelArea())
        options = dict(reducer=ee.Reducer.sum(), geometry=region, scale=fl.AREA_SCALE_M,
                       maxPixels=1e10, bestEffort=True)
        by_day = code.updateMask(day.eq(d))
        tags = by_day.reduceRegion(**dict(options, reducer=ee.Reducer.frequencyHistogram())).getInfo()
        keys = sorted(int(float(k)) for k in (tags.get("code") or {}))
        for k in keys:
            result = values.updateMask(code.eq(k).unmask(0)).reduceRegion(**options).getInfo()
            row = [k, *[round((result.get(band) or 0)/1e6,5) for band in COLUMNS[1:]]]
            print("ANGLE", json.dumps(row), flush=True)
            rows.append(row)
    native = fw.area_km2(region, radar)
    print("NATIVE", native, flush=True)
    print("GRID", fw.area_km2(region, radar.And(code.unmask(0).gt(0))), flush=True)
    if abs(sum(r[1] for r in rows) - native) > 0.5:
        raise ValueError("Angle groups did not reproduce the native radar footprint")
    Path("angle.json").write_text(json.dumps([COLUMNS,rows,native]))


if __name__ == "__main__":
    main()
