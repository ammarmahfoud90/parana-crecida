"""Compare omission rates within reach and acquisition hour. No production changes."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from scripts.radar_errors import cases, diagnose

SOURCE = "ECMWF/ERA5_LAND/HOURLY"
COLUMNS = ["utc", "wind_floor_ms", "optical", "miss", "core", "core_miss",
           "core_vh_db_km2", "core_vv_db_km2", "core_lag_day_km2"]


def decode(row, sums, hours=None):
    result = []
    for code, *values in sums:
        hour, speed = divmod(code, 100)
        if hours is not None and hour not in hours:
            raise ValueError(f"Mixed acquisition hour: {hour}")
        stamp = datetime.fromtimestamp(hour * 3600, timezone.utc).isoformat()
        result.append([stamp, None if speed == 99 else speed, *values])
    for i, key in [(2, "optical_km2"), (3, "fn_km2")]:
        if abs(sum(g[i] for g in result) - row["current"][key]) > 0.02:
            raise ValueError(f"Mismatch in {key} for {row['key']}")
    return [row["key"], row["optical_day"], [g for g in result if g[2] > 0]]


def measure(row, region, start, end, ref, pred, scl, md, low, dual, vv, lag, grouped):
    import ee
    from parana_crecida import flooded as fl, floodwater as fw

    hourly = ee.ImageCollection(SOURCE).select(
        ["u_component_of_wind_10m", "v_component_of_wind_10m"])

    def tag(img):
        hour = img.date().millis().divide(3600000).round()
        when = ee.Date(hour.multiply(3600000))
        uv = hourly.filterDate(when, when.advance(1, "hour")).first()
        speed = uv.pow(2).reduce(ee.Reducer.sum()).sqrt().floor().unmask(99, False)
        # Do not blend categorical tags across partially masked swath edges.
        native = img.select("VH")
        mask = native.mask().gt(0)
        return (native.unmask(0).double().multiply(0).add(speed.double())
                .add(hour.multiply(100)).toInt().mask(mask))

    def time(img):
        return img.select("VH").double().multiply(0).add(img.date().millis())

    raw = fw._vh(region, start, end)
    code = raw.map(tag).mosaic()
    vh = raw.mosaic().focal_median(fl.SPECKLE_RADIUS_M, "circle", "meters").clip(region)
    matched = raw.map(time).mosaic().eq(dual.map(time).mosaic())
    core = ref.And(scl.eq(6)).And(md.gt(0.1)).And(low).And(matched)
    # All columns use the same paired domain as the historical study.
    miss = ref.And(pred.Not())
    groups = grouped([ref, miss, core, core.And(miss), core.multiply(vh),
                      core.multiply(vv), core.multiply(lag)], code)
    hours = {(t + 1800000) // 3600000 for t in raw.aggregate_array("system:time_start").getInfo()}
    return decode(row, groups, hours)


def main():
    from parana_crecida import rainfall, flooded
    rainfall.initialize(project=os.getenv("EE_PROJECT") or None)
    reaches = {s.key: s for s in flooded.load_corridors()}
    rows = []
    for row in cases():
        result = diagnose(row, reaches[row["key"]], wind=True)
        rows.append(result)
        print("WIND", json.dumps(result), flush=True)
    Path("wind.json").write_text(json.dumps(dict(source=SOURCE, columns=COLUMNS, rows=rows)))


if __name__ == "__main__":
    main()
