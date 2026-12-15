"""Descriptive within-pass slopes. Each reach/date/hour has its own intercept."""
import json
from collections import defaultdict
from pathlib import Path
from datetime import date


def paired(rows):
    """Recheck UTC day lag after assigning discrete swath labels."""
    for key, day, bins in rows:
        yield key, day, [b for b in bins if abs((date.fromisoformat(b[0][:10])
                         - date.fromisoformat(day)).days) <= 3]


def slope(rows, base, numerator, min_area=0):
    groups = defaultdict(list)
    for key, day, bins in rows:
        for b in bins:
            if b[1] is not None and b[base] > 0 and b[base] >= min_area:
                groups[key, day, b[0]].append(b)
    cov = var = n = positive = 0
    for bins in groups.values():
        if len({b[1] for b in bins}) < 2:
            continue
        avg = sum(b[1]*b[base] for b in bins) / sum(b[base] for b in bins)
        cross = sum((b[1]-avg)*b[numerator] for b in bins)
        cov += cross
        var += sum((b[1]-avg)**2*b[base] for b in bins)
        positive += int(cross > 0)
        n += 1
    return (cov / var if var else None, positive, n)


if __name__ == "__main__":
    rows = json.loads(Path("site/data/radar_wind.json").read_text())["rows"]
    rows = list(paired(rows))
    for subset in (rows, [r for r in rows if r[1] != "2018-01-22"]):
        for minimum in (0, 1, 5):
            print("Cases", len(subset), "minimum km²", minimum)
            for base, target in ((2, 3), (4, 5), (4, 6), (4, 7)):
                print(base, target, slope(subset, base, target, minimum))
