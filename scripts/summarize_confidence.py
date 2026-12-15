"""Aggregate areas from the six Earth Engine workflow artifacts."""
import csv
import json
from pathlib import Path

from scripts.vh_confidence import CASES

ROOT = Path("docs/vh-confidence")


def report():
    for end in CASES:
        date, stats, cells = json.loads((ROOT / (end + ".json")).read_text())
        if date != end or len(set(k for k,v in stats)) != len(stats):
            raise ValueError(end)
        for rank in (1,2,3):
            counts = [sum(v for k,v in stats if k%100 == rank*10+t) for t in (0,1,2)]
            unknown, dry, wet = counts
            total = sum(counts)
            paired = dry + wet
            if abs(total - sum(r[rank+1] for r in cells)) > .02:
                raise ValueError("Cell and pixel totals disagree")
            yield dict(end=end, rank=rank, area=round(total,5), no_pair=round(unknown,5),
                       optical_dry=round(dry,5), optical_wet=round(wet,5),
                       coverage_pct=round(100*paired/total,2) if total else "",
                       agreement_pct=round(100*wet/paired,2) if paired else "")


def export(path):
    rows = list(report())
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    export(ROOT / "agreement.csv")
