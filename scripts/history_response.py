"""Long record of Corrientes–Goya. Offline, reads archived inputs only."""
import csv
import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from statistics import mean, median, linear_regression, quantiles

from scripts.stage_response import pair, fit, contrasts, LAGS

ROOT = Path("docs/corrientes-goya/history")
FIXED_AREA = 3758.974662309437
IDS = {"Corrientes": "26261", "Goya": "26265"}


def load_data(folder=ROOT):
    with (folder / "daily.csv").open(encoding="utf-8") as f:
        daily = list(csv.DictReader(f))
    stages = {sid: {r["day"]: float(r[sid]) for r in daily if r[sid]} for sid in IDS.values()}
    grid = [json.loads(line) for line in (folder / "grid.jsonl").read_text().splitlines()]
    pilot = json.loads((folder.parent / "inputs.json").read_text(encoding="utf-8"))
    return grid, stages, pilot["reach"]


def screen(grid, extent):
    rows = []
    for item in grid:
        row = item.copy()
        coverage = (row["seen"] or 0) / extent
        row["coverage"] = round(coverage, 5)
        if not row["scenes"] or not row["dates"]:
            reason = "no_scenes"
        elif coverage < 0.95:
            reason = "low_coverage"
        elif row["outside"] is None or row["total"] is None:
            reason = "missing_area"
        elif not 0 <= row["outside"] <= row["total"] <= extent:
            raise ValueError(row)
        else:
            reason = "ok"
        row["status"] = reason
        rows.append(row)
    return rows


def join(rows, stages, pilot):
    reach = {k: pilot[k] for k in ("from", "to", "from_name", "to_name")}
    valid = [r for r in rows if r["status"] == "ok"]
    reach.update(days=[r["end"] for r in valid], flood_km2=[r["outside"] for r in valid],
                 water_km2=[r["total"] for r in valid], observation=[
                     dict(window_start=str(date.fromisoformat(r["end"])-timedelta(days=11)),
                          window_end=r["end"], acq_days=r["dates"], coverage=r["coverage"])
                     for r in valid])
    data = dict(reach=reach, stages=stages)
    return {reach[key+"_name"]: pair(data, key) for key in ("from", "to")}


def episodes(stages):
    # Descriptive high-stage spells. The boundary is not an alert level.
    series = {date.fromisoformat(k): v for k, v in stages["26261"].items()
              if "2016-01-01" <= k <= "2026-12-04"}
    cutoff = quantiles(series.values(), n=10, method="inclusive")[8]
    spells = []
    for d in sorted(day for day in series if series[day] >= cutoff):
        if not spells or (d - spells[-1][-1]).days > 30:
            spells.append([])
        spells[-1].append(d)
    return cutoff, [(g[0], g[-1], max(g, key=series.get)) for g in spells]


def transfer(rows, split="2025-11-28"):
    rows = [r for r in rows if r["stage_m"] is not None]
    train = [r for r in rows if r["end"] < split]
    test = [r for r in rows if r["start"] >= split]
    slope, intercept = linear_regression([r["stage_m"] for r in train],
                                         [r["outside_km2"] for r in train])
    baseline = median(r["outside_km2"] for r in train)
    high = max(r["stage_m"] for r in train)
    errors = [intercept+slope*r["stage_m"]-r["outside_km2"] for r in test]
    return dict(train=fit(train), test=fit(test), train_max_m=round(high, 3),
                beyond_max=sum(r["stage_m"] > high for r in test),
                mae=round(mean(map(abs, errors)), 1),
                bias=round(mean(errors), 1),
                median_baseline_mae=round(mean(abs(baseline-r["outside_km2"]) for r in test), 1))


def assess(rows, spells):
    paired = [r for r in rows if r["stage_m"] is not None]
    channel = sorted(r["total_km2"] - r["outside_km2"] for r in rows)
    minimum = channel[len(channel)//2] * 0.9
    screened = [r for r in paired if r["total_km2"] - r["outside_km2"] >= minimum]
    common = [r for r in paired if all(r[f"lag_{lag}"] is not None for lag in LAGS)]
    annual = {str(y): fit([r for r in paired if r["end"].startswith(str(y))])
              for y in range(2016, 2027)}
    events = []
    for first, last, peak in spells:
        selected = [r for r in paired if first <= date.fromisoformat(r["end"]) - timedelta(days=5) <= last]
        events.append(dict(first=str(first), last=str(last), peak=str(peak), **fit(selected),
                           maximum=max((r["outside_km2"] for r in selected), default=None),
                           matched=contrasts(selected)))
    changes = [dict(stage_m=b["stage_m"]-a["stage_m"],
                    outside_km2=b["outside_km2"]-a["outside_km2"])
               for a, b in zip(paired, paired[1:])
               if (date.fromisoformat(b["end"])-date.fromisoformat(a["end"])).days == 12]
    return dict(full=fit(paired), before_october_2026=fit([r for r in paired if r["end"] < "2026-10-01"]),
                channel_min_km2=round(minimum, 3), channel_sensitivity=fit(screened),
                changes=fit(changes), transfer=transfer(paired), annual=annual, events=events,
                lag_days={str(lag): fit(common, f"lag_{lag}") for lag in LAGS})


def run(folder=ROOT, out=ROOT):
    grid, stages, pilot = load_data(folder)
    fixed = [json.loads(line) for line in (folder/"fixed68.jsonl").read_text().splitlines()]
    cutoff, spells = episodes(stages)
    common = {}
    result = dict(p90_corrientes_m=round(cutoff, 4))
    out.mkdir(exist_ok=True, parents=True)
    for key, raw, extent in [("corridor", grid, pilot["corridor_km2"]),
                             ("fixed68", fixed, FIXED_AREA)]:
        rows = screen(raw, extent)
        data = join(rows, stages, pilot)
        common[key] = data
        result[key] = dict(extent=extent, counts=dict(Counter(r["status"] for r in rows)),
                           **{g: assess(rr, spells) for g, rr in data.items()})
        by_day = {g: {r["end"]: r for r in rr} for g, rr in data.items()}
        with (out/f"{key}.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["start","end","status","coverage","total_km2","outside_km2",
                             "corrientes_m","goya_m","acquisitions"])
            for r in rows:
                values = [by_day[g].get(r["end"], {}).get("stage_m") for g in IDS]
                good = r["status"] == "ok"
                writer.writerow([date.fromisoformat(r["end"])-timedelta(days=11),
                                 r["end"],r["status"],r["coverage"],
                                 r["total"] if good else None, r["outside"] if good else None,
                                 *(round(x, 5) if x is not None else None for x in values),
                                 "|".join(r["dates"])])
    for gauge in IDS:
        shared = set.intersection(*[{r["end"] for r in domain[gauge] if r["stage_m"] is not None}
                                     for domain in common.values()])
        for key, domain in common.items():
            result[key][gauge]["shared_windows"] = fit([r for r in domain[gauge] if r["end"] in shared])
    (out/"summary.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    run()
