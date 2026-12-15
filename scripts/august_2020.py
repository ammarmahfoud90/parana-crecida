"""Corrientes–Goya, August 2020. Rebuild the VH mosaic and audit its footprint."""
import json
import math
import os
import sys
from datetime import date, timedelta
from pathlib import Path

START = date(2020, 8, 14)
END = date(2020, 8, 25)
STEP = 60 / 111319.49079327358
EPOCH = date(2020, 8, 1)


def rainfall_check(region):
    import ee
    from parana_crecida import rainfall as rain
    data = []
    for i in range(-30, 12, 7):
        first = START + timedelta(days=i)
        data.extend([[str(d), mm] for d, mm in rain.daily_rainfall(
            region, first, first + timedelta(days=6))])
    print("DAILY", json.dumps(data), flush=True)
    bounds = []
    for first, stop in [(START-timedelta(days=30), START), (START, END+timedelta(days=1))]:
        col = ee.ImageCollection(rain.IMERG).select(rain.IMERG_BAND).filterDate(str(first), str(stop))
        if col.size().getInfo() != (stop-first).days*48:
            raise ValueError("Incomplete IMERG interval")
        total = col.sum().multiply(0.5)
        stats = total.reduceRegion(reducer=ee.Reducer.percentile([10, 50, 90, 100]),
                                   geometry=region, crs=col.first().projection(), scale=rain.SCALE_M).getInfo()
        bounds.append([str(first), str(stop), [stats[rain.IMERG_BAND+"_p"+str(p)] for p in (10,50,90,100)]])
    print("RAIN", json.dumps(bounds), flush=True)
    Path("rain.json").write_text(json.dumps([data, bounds]))


def optical(im):
    import ee
    scl = im.select("SCL")
    good = scl.gte(4).And(scl.lte(6)).focal_min(60, "circle", "meters")
    g, s = im.select("B3"), im.select("B11")
    g = g.reduceResolution(reducer=ee.Reducer.mean(), maxPixels=16).reproject(s.projection())
    md = g.subtract(s).divide(g.add(s))
    day = im.date().difference(ee.Date(str(EPOCH)), "day").floor().add(1)
    # Keep MNDWI > 0 exact even when reporting near-zero values.
    return (ee.Image.cat(md.gt(0).rename("ref"), scl.rename("scl"),
                         md.abs().lte(0.1).rename("near"), scl.multiply(0).add(day).rename("opt"))
            .updateMask(good).updateMask(g.add(s).gt(0)).toByte())


def stack(region, reach):
    import ee
    from parana_crecida import floodwater as fw
    radar = fw.water_mask(region, START, END)
    raw = fw._vh(region, START, END)

    def stamp(im):
        day = im.date().difference(ee.Date(str(EPOCH)), "day").floor().add(1)
        return im.multiply(0).unmask(0).add(day).mask(im.mask().gt(0)).toByte()

    day = raw.map(stamp).mosaic().rename("day")
    axis = ee.Geometry.LineString(reach.centreline).buffer(500)
    seed = ee.Image.constant(1).clip(axis).rename("seed")
    perm = fw.permanent_water()
    weight = radar.And(perm.Not()).selfMask().mask().rename("weight")
    return ee.Image.cat(radar.rename("water"), perm.rename("perm"),
                        radar.mask().gt(0).rename("valid"), seed, day).clip(region).unmask(0, False).toByte().addBands(
                            weight.unmask(0, False).multiply(ee.Image.pixelArea()).toFloat())


def raster(region, reach):
    import ee
    import numpy as np
    from concurrent.futures import ThreadPoolExecutor
    coords = region.bounds(1).coordinates().getInfo()[0]
    x, y = zip(*coords)
    left, top = math.floor(min(x)/STEP), math.ceil(max(y)/STEP)
    width, height = math.ceil(max(x)/STEP)-left, top-math.floor(min(y)/STEP)
    image = stack(region, reach)
    collection = (ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED").filterBounds(region)
                  .filterDate("2020-08-09", "2020-08-27").sort("system:time_start"))
    dates = sorted(set(collection.aggregate_array("system:time_start").map(
        lambda t: ee.Date(t).format("yyyy-MM-dd")).getInfo()))
    print("DATES", json.dumps(dates), flush=True)

    def tile(i):
        h = min(height-i, 480)
        grid = dict(dimensions=dict(width=width,height=h), crsCode="EPSG:4326",
                    affineTransform=dict(scaleX=STEP,scaleY=-STEP,shearX=0,shearY=0,
                                         translateX=left*STEP,translateY=(top-i)*STEP))
        def pixels(im):
            return ee.data.computePixels(dict(expression=im,fileFormat="NUMPY_NDARRAY",grid=grid))

        base = pixels(image)
        day = base["day"].astype(int)
        best = np.full(day.shape, 6, dtype=int)
        out = np.zeros(day.shape, dtype=[(k,"u1") for k in ("opt","scl","near","ref")])
        for d in dates:
            when = date.fromisoformat(d)
            delta = np.abs(day - (when - EPOCH).days - 1)
            if not np.any(delta < best):
                continue
            daily = collection.filterDate(d, str(when + timedelta(days=1))).map(optical)
            obs = pixels(daily.mosaic().clip(region).unmask(0, False).toByte())
            use = (obs["opt"] > 0) & (delta < best)
            best[use] = delta[use]
            for key in out.dtype.names:
                out[key][use] = obs[key][use]
        print("Tile", i, width, height, flush=True)
        result = np.empty(day.shape, dtype=base.dtype.descr + out.dtype.descr)
        for arr in (base, out):
            for key in arr.dtype.names:
                result[key] = arr[key]
        return result

    with ThreadPoolExecutor(max_workers=4) as pool:
        return np.concatenate(list(pool.map(tile, range(0, height, 480)))), left, top


def linked(water, seed, diagonal):
    import numpy as np
    from scipy.ndimage import generate_binary_structure, label
    labels, n = label(water, structure=generate_binary_structure(2, 2 if diagonal else 1))
    hit = np.zeros(n+1, dtype=bool)
    hit[labels[seed]] = True
    hit[0] = False
    return hit[labels]


def analyze(a, left, top):
    import numpy as np
    lat = (top - np.arange(a.shape[0]) - .5)*STEP
    lon = (left + np.arange(a.shape[1]) + .5)*STEP
    phi = np.radians(lat)
    # WGS84 area element in km² at each row centre.
    e2 = 0.00669437999014
    area = .0036 * (1-e2)*np.cos(phi)/(1-e2*np.sin(phi)**2)**2
    valid = a["valid"] > 0
    water = (a["water"] > 0) & valid
    permanent = a["perm"] > 0
    outside = valid & ~permanent
    radar = outside & water
    seeds = (a["seed"] > 0) & water & permanent
    c4 = linked(water, seeds, False)
    c8 = linked(water, seeds, True)
    lag = np.abs(a["day"].astype(int)-a["opt"])
    valid_day = np.isin(a["day"], [14, 15, 21])
    optical = a["ref"] > 0
    near = a["near"] > 0

    def km(mask):
        return round(float(area @ mask.sum(axis=1)), 4)

    totals = [km(m) for m in (water, radar, seeds, radar & c4, radar & c8, radar & ~valid_day)]
    print("TOTAL", json.dumps(totals), flush=True)
    # Keep binary geometry for topology. Audit the weighted production mask separately.
    weights = a["weight"].astype(float) / 1e6
    print("WEIGHT", json.dumps([round(float(weights[m].sum()), 5) for m in
          (weights > 0, radar, radar & c4, radar & c8)]), flush=True)
    if not totals[2]:
        raise ValueError("Missing river seed")
    records = []
    audit = []
    for days in (0,1,3,5):
        paired = outside & valid_day & (a["opt"] > 0) & (lag <= days)
        for name, mask in [("all", outside), ("linked", c8), ("other", ~c8),
                           *[(str(d), a["day"] == d) for d in (14,15,21)]]:
            use = paired & mask
            fp = use & water & ~optical
            rec = [days, name, km(mask & radar), km(use), km(use & water & optical),
                   km(fp), km(use & ~water & optical), km(fp & near),
                   *[km(fp & (a["scl"] == k)) for k in (4,5,6)]]
            if name == "all":
                audit.append([days, *[round(float(weights[m].sum()), 5) for m in
                             (use & water & optical, fp, fp & near, fp & (a["scl"] == 5))]])
                print("WEIGHTED", json.dumps(audit[-1]), flush=True)
            records.append(rec)
            print("PAIR", json.dumps(rec), flush=True)
    # 0.05 degree cells. Store area sums, not pixel centroids.
    y, x = np.where(outside)
    code = np.floor(lat[y]*20).astype(int)*10000 + np.floor(lon[x]*20).astype(int)
    codes, inv = np.unique(code, return_inverse=True)
    use = paired & (lag <= 3)
    sums = [np.bincount(inv, weights=area[y]*m[y,x]) for m in
            (outside, radar, use & water & optical, use & water & ~optical,
             use & ~water & optical, radar & c8)]
    cells = [[int((v+5000)//10000), int(v-((v+5000)//10000)*10000),
              *[round(float(s[i]), 5) for s in sums]] for i,v in enumerate(codes)]
    for i in range(0,len(cells),25):
        print("CELLS", json.dumps(cells[i:i+25]), flush=True)
    Path("optical.json").write_text(json.dumps([totals,records,cells,audit]))


def main():
    from parana_crecida import flooded, rainfall
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reach = next(s for s in flooded.load_corridors() if s.key == "corrientes_goya")
    region = flooded.corridor_geometry(reach)
    if sys.argv[1] == "rain":
        rainfall_check(region)
    else:
        analyze(*raster(region, reach))


if __name__ == "__main__":
    main()
