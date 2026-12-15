"""Convert grouped areas into auditable confusion tables, without Earth Engine."""
import csv
import json
from collections import defaultdict
from pathlib import Path

from scripts.vh_cover import CASES

ROOT = Path("docs/vh-cover")
CLASSES = ("water", "trees", "grass", "flooded_vegetation", "crops",
           "shrub", "built", "bare", "snow_ice", "uncertain")


def records():
    for day in CASES:
        stamp, rows = json.loads((ROOT / (day + ".json")).read_text())
        if day != stamp or len({k for k, a in rows}) != len(rows):
            raise ValueError(day)
        for code, area in rows:
            perm, zone, cover, scl5, radar, optical = map(int, f"{code:06d}")
            if max(perm, zone, scl5, radar, optical) > 1 or area < 0:
                raise ValueError((day, code))
            yield day, perm, zone, CLASSES[cover], scl5, radar, optical, area


def percent(x, total):
    return round(100*x/total, 4) if total else ""


def table(by_day=False, by_zone=False):
    groups = defaultdict(lambda: [0.0]*5)
    for day, perm, zone, label, scl5, radar, optical, area in records():
        key = (day if by_day else "all", perm, zone if by_zone else "all", label)
        values = groups[key]
        values[2*radar + optical] += area
        if radar and not optical and scl5:
            values[4] += area
    for (day, perm, zone, label), (tn, fn, fp, tp, nonveg) in sorted(groups.items()):
        yield dict(end=day, permanent=perm, angle44=zone, cover=label,
                   neither=round(tn,6), optical_only=round(fn,6), radar_only=round(fp,6),
                   both=round(tp,6), radar_only_scl5=round(nonveg,6),
                   radar_given_optical_dry_pct=percent(fp, tn+fp),
                   disagreement_given_radar_pct=percent(fp, tp+fp),
                   missed_given_optical_pct=percent(fn, tp+fn))


def export(path, rows):
    rows = list(rows)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    export(ROOT / "cover.csv", table())
    export(ROOT / "dates.csv", table(by_day=True))
    export(ROOT / "angles.csv", table(by_day=True, by_zone=True))
