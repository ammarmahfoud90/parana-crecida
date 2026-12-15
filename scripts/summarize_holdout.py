"""Summarize matched areas. All files are local and fractions use unrounded inputs."""
import csv
import json
from pathlib import Path
from statistics import median

from scripts.vh_holdout import CASES

ROOT = Path("docs/vh-holdout")
POLICIES = ("fixed", "stage", "joint", "angle")


def ratio(numerator, denominator):
    return 100 * numerator / denominator if denominator else None


def summarize():
    with open("docs/corrientes-goya/history/corridor.csv") as f:
        history = {r["end"]: r for r in csv.DictReader(f)}
    for end in CASES:
        stamp, v = json.loads((ROOT / (end + ".json")).read_text())
        h = float(history[end]["corrientes_m"])
        if stamp != end or abs(v["radar"] - float(history[end]["outside_km2"])) > .5:
            raise ValueError(end)
        coverage = ratio(v["fixed_tp"] + v["fixed_fp"], v["radar"])
        base = ratio(v["fixed_tp"], v["optical"] + v["fixed_fp"])
        for policy in POLICIES:
            tp, fp, fn = (v[policy + "_" + key] for key in ("tp", "fp", "fn"))
            score = ratio(tp, v["optical"] + fp)
            yield dict(end=end, corrientes_m=h, policy=policy, coverage_pct=coverage,
                       both=tp, radar_only=fp, optical_only=fn, iou_pct=score,
                       recall_pct=ratio(tp, v["optical"]),
                       delta_pp=None if score is None or base is None else score - base,
                       lost_both=v["fixed_tp"] - tp, removed_radar_only=v["fixed_fp"] - fp)


def sensitivity(rows):
    for minimum in (20, 40):
        for policy in ("stage", "joint"):
            samples = [r for r in rows if r["policy"] == policy and r["corrientes_m"] < 2
                       and (r["coverage_pct"] or 0) >= minimum and r["delta_pp"] is not None]
            if not samples:
                continue
            changes = [r["delta_pp"] for r in samples]
            yield dict(min_coverage_pct=minimum, policy=policy, windows=len(samples),
                       improved=sum(x > 0 for x in changes), worse=sum(x < 0 for x in changes),
                       median_delta_pp=median(changes),
                       lost_both=sum(r["lost_both"] for r in samples),
                       removed_radar_only=sum(r["removed_radar_only"] for r in samples))


def export(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(x, 5) if isinstance(x, float) else x for k,x in row.items()})


if __name__ == "__main__":
    data = list(summarize())
    export(ROOT / "comparison.csv", data)
    export(ROOT / "sensitivity.csv", list(sensitivity(data)))
