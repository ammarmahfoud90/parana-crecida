"""Summarize the archived Earth Engine exports without network access."""
import csv
import json
from pathlib import Path

from scripts.vh_check import CASES, CUTS

ROOT = Path("docs/vh-check")


def pct(part, total):
    return round(100 * part / total, 2) if total > 0 else ""


def summarize(folder=ROOT):
    with open("docs/corrientes-goya/history/corridor.csv") as f:
        history = {r["end"]: r for r in csv.DictReader(f)}
    for end in CASES:
        stamp, v = json.loads((folder / (end + ".json")).read_text())
        if stamp != end or abs(v["radar"] - float(history[end]["outside_km2"])) > .5:
            raise ValueError(end)
        for cut in CUTS:
            tp, fp, fn = (v[f"{k}{cut}"] for k in ("tp", "fp", "fn"))
            yield dict(end=end, corrientes_m=history[end]["corrientes_m"], vh_db=-cut,
                       paired_km2=v["paired"], both=tp, radar_only=fp, optical_only=fn,
                       disagreement_pct=pct(fp, tp+fp), recall_pct=pct(tp, tp+fn),
                       iou_pct=pct(tp,tp+fp+fn),
                       coverage_at_25_pct=pct(v["tp25"]+v["fp25"],v["radar"]))


if __name__ == "__main__":
    rows = list(summarize())
    with (ROOT / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
