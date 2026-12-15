"""Reproduce magnitude diagnostics using only the archived comparison tables."""
import csv
from pathlib import Path
import json
from statistics import mean, quantiles
from bisect import bisect_right
from collections import Counter

DOCS = Path("docs")
METHODS = ("VH", "VV+VH", "RF")
LEVELS = ("baja", "media", "alta")


def cases():
    data = []
    seen = set()
    for file, forest in [("rf-trial", "forest"), ("balanced-trial", "original")]:
        for r in json.loads((DOCS / (file + ".json")).read_text())["tests"]:
            if r["status"] != "primary":
                continue
            key = (r["key"], r["end"])
            if key in seen:
                raise ValueError("Duplicated pair")
            seen.add(key)
            models = dict(zip(METHODS, (r["current"], r["blend"], r[forest])))
            water = r["current"]["optical_km2"]
            area = r["area_km2"]
            if not 0 < water <= area:
                raise ValueError("Invalid reference")
            for d in models.values():
                if d["optical_km2"] != water or d["iou"] is None:
                    raise ValueError("Inconsistent reference")
                if abs(d["radar_km2"] - water - d["bias_km2"]) > 0.00011:
                    raise ValueError("Inconsistent area error")
            data.append(dict(reach=key[0], end=key[1], day=r["optical_day"], source=file,
                             area=area, water=water, pct=100*water/area,
                             proxy=100*r["blend"]["radar_km2"]/area, **models))
    return sorted(data, key=lambda r: (r["end"], r["reach"]))


def cuts(rows, field):
    return quantiles((r[field] for r in rows), n=3, method="inclusive")


def summarize(rows, method):
    records = [r[method] for r in rows]
    return dict(iou=mean(d["iou"] for d in records),
                bias=mean(d["bias_km2"] for d in records),
                mae=mean(abs(d["bias_km2"]) for d in records),
                relative=100*mean(abs(r[method]["bias_km2"])/r["area"] for r in rows))


def groups(rows, field, limits=None):
    limits = limits or cuts(rows, field)
    for i, level in enumerate(LEVELS):
        selected = [r for r in rows if bisect_right(limits, r[field]) == i]
        if selected:
            yield level, selected


def winner(rows, metric):
    sign = -1 if metric == "iou" else 1
    return min(METHODS, key=lambda m: sign*summarize(rows, m)[metric])


def hybrid(rows):
    # Choose by operational radar fraction. Never route on optical labels.
    for end in sorted({r["end"] for r in rows}):
        train = [r for r in rows if r["end"] != end]
        limits = cuts(train, "proxy")
        lookup = {level: winner(subset, "mae")
                  for level, subset in groups(train, "proxy", limits)}
        for r in rows:
            if r["end"] == end:
                level = LEVELS[bisect_right(limits, r["proxy"])]
                chosen = lookup[level]
                yield dict(r, hybrid=r[chosen], chosen=chosen)


def main():
    rows = cases()
    dates = sorted({r["end"] for r in rows})
    for field in ("pct", "water"):
        print(field, cuts(rows, field))
        for level, subset in groups(rows, field):
            print(level, len(subset), Counter(r["end"] for r in subset))
            for m in METHODS:
                print(m, *(round(v, 4) for v in summarize(subset, m).values()))
        for fixed in (True, False):
            votes = {level: Counter() for level in LEVELS}
            for date in dates:
                train = [r for r in rows if r["end"] != date]
                for level, subset in groups(train, field, cuts(rows, field) if fixed else None):
                    votes[level][winner(subset, "mae")] += 1
            print("fixed" if fixed else "recomputed", votes)

    scored = list(hybrid(rows))
    for m in (*METHODS, "hybrid"):
        print(m, summarize(scored, m))
    with (DOCS / "magnitude.csv").open("w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["tramo", "fin", "fecha_optica", "ensayo", "area_comun_km2",
                      "agua_optica_km2", "agua_pct", "grupo_pct", "grupo_km2", "modelo",
                      "iou", "sesgo_km2", "error_abs_km2", "elegido_hibrido"])
        for r in scored:
            for m in METHODS:
                out.writerow([r["reach"], r["end"], r["day"], r["source"], r["area"],
                              r["water"], round(r["pct"], 6),
                              *(LEVELS[bisect_right(cuts(rows, k), r[k])] for k in ("pct", "water")),
                              m, r[m]["iou"], r[m]["bias_km2"], abs(r[m]["bias_km2"]),
                              int(m == r["chosen"])])


if __name__ == "__main__":
    main()
