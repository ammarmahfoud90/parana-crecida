"""Regenerate the checked-in aggregates from the two Earth Engine artifacts."""
import csv
import json
from pathlib import Path

ROOT = Path("docs/august-2020")


def archive(rain, optical, out=ROOT):
    daily, percentiles = rain
    totals, records, cells, audit = optical
    out.mkdir(parents=True, exist_ok=True)

    def table(name, columns, rows):
        with (out/name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(columns.split())
            writer.writerows(rows)

    table("daily.csv", "day_utc imerg_mm", daily)
    table("rain.csv", "first stop_exclusive p10_mm p50_mm p90_mm max_mm",
          [[start, stop, *values] for start, stop, values in percentiles])
    table("areas.csv", "water radar_outside seed linked4 linked8 missing_stamp", [totals])
    table("weighted.csv", "lag_max tp fp near_fp scl5_fp", audit)
    table("pairs.csv", "lag_max group radar_outside paired tp fp fn near_fp scl4_fp scl5_fp scl6_fp",
          records)
    table("cells.csv", "south west outside_domain radar tp fp fn linked8 unpaired",
          [[lat/20, lon/20, area, radar, tp, fp, fn, linked,
            max(0, round(radar-tp-fp, 5))] for lat,lon,area,radar,tp,fp,fn,linked in cells])


if __name__ == "__main__":
    archive(json.loads(Path("rain.json").read_text()), json.loads(Path("optical.json").read_text()))
