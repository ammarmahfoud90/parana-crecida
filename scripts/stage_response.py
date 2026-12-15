"""Recompute the Corrientes–Goya pilot from a fixed or freshly extracted snapshot."""
import csv
import json
import sys
from datetime import date, timedelta
from pathlib import Path
from statistics import mean, median, correlation, linear_regression

LAGS = (-6, -3, 0, 3, 6)


def level(series, days, lag=0):
    # Positive lag means the gauge leads the radar acquisition dates.
    values = [series.get(str(d - timedelta(days=lag))) for d in days]
    return None if None in values else mean(values)


def pair(data, key):
    reach = data["reach"]
    series = data["stages"][reach[key]]
    rows = []
    for end, area, total, obs in zip(reach["days"], reach["flood_km2"],
                                     reach["water_km2"], reach["observation"], strict=True):
        first = date.fromisoformat(obs["window_start"])
        window = [first + timedelta(days=i) for i in range(12)]
        days = sorted(set(map(date.fromisoformat, obs["acq_days"])))
        if str(window[-1]) != end or obs["window_end"] != end or not days or not set(days) <= set(window):
            raise ValueError(f"Invalid acquisition dates at {end}")
        daily = [series.get(str(d)) for d in window]
        trend = None if None in daily else linear_regression(range(12), daily).slope
        phase = ("missing" if trend is None else "rising" if trend > 0.01
                 else "falling" if trend < -0.01 else "stable")
        rows.append(dict(gauge=reach[key+"_name"], start=str(first), end=end,
                         dates="|".join(map(str, days)), coverage=obs["coverage"],
                         outside_km2=area, total_km2=total, stage_m=level(series, days),
                         window_m=level(series, window), end_m=series.get(end),
                         trend_m_day=trend, phase=phase,
                         **{f"lag_{lag}": level(series, days, lag) for lag in LAGS}))
    return rows


def fit(rows, field="stage_m", target="outside_km2"):
    pairs = [(r[field], r[target]) for r in rows if r[field] is not None and r[target] is not None]
    if len(pairs) < 3 or min(pairs)[0] == max(pairs)[0]:
        return dict(n=len(pairs), r=None, km2_per_m=None)
    x, y = zip(*pairs)
    return dict(n=len(x), r=round(correlation(x, y), 4) if len(set(y)) > 1 else None,
                km2_per_m=round(linear_regression(x, y).slope, 2))


def contrasts(rows, tolerance=0.1):
    # Closest first, without reusing a window in another comparison.
    candidates = sorted((abs(a["stage_m"]-b["stage_m"]), i, j)
                        for i, a in enumerate(rows) for j, b in enumerate(rows)
                        if a["phase"] == "rising" and b["phase"] == "falling"
                        and a["stage_m"] is not None and b["stage_m"] is not None
                        and a["outside_km2"] is not None and b["outside_km2"] is not None)
    used, matches = set(), []
    for delta, i, j in candidates:
        if delta <= tolerance + 1e-9 and not used.intersection([i, j]):
            a, b = rows[i], rows[j]
            used.update([i, j])
            matches.append([a["end"], b["end"], round(delta, 4),
                            round(b["outside_km2"] - a["outside_km2"], 2)])
    return matches


def summarize(rows):
    common = [r for r in rows if all(r[f"lag_{lag}"] is not None for lag in LAGS)]
    matches = contrasts(rows)
    changes = [dict(stage_m=b["stage_m"] - a["stage_m"],
                    outside_km2=b["outside_km2"] - a["outside_km2"])
               for a, b in zip(rows, rows[1:])
               if date.fromisoformat(b["end"]) - date.fromisoformat(a["end"]) == timedelta(days=12)
               and all(r[k] is not None for r in (a,b) for k in ("stage_m","outside_km2"))]
    return dict(changes=fit(changes), full=fit(rows), window=fit(rows, "window_m"), end=fit(rows, "end_m"),
                total_end=fit(rows, "end_m", "total_km2"),
                before_october_2026=fit([r for r in rows if r["end"] < "2026-10-01"]),
                lag_days={str(lag): fit(common, f"lag_{lag}") for lag in LAGS},
                matched=matches, median_fall_minus_rise=round(median(m[3] for m in matches), 3) if matches else None)


def main(source, out):
    data = json.loads(source.read_text(encoding="utf-8"))
    out.mkdir(parents=True, exist_ok=True)
    rows = [pair(data, key) for key in ("from", "to")]
    with (out/"pairs.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0][0]), lineterminator="\n")
        writer.writeheader()
        for group in rows:
            for row in group:
                writer.writerow({k: round(v, 5) if isinstance(v, float) else v for k,v in row.items()})
    report = {group[0]["gauge"]: summarize(group) for group in rows}
    (out/"results.json").write_text(json.dumps(report, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
