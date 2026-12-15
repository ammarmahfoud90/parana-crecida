import csv
from pathlib import Path

import numpy as np
import pytest

from scripts.august_2020 import linked

ROOT = Path("docs/august-2020")


def read(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))


def test_diagonal_contact_only_counts_with_eight_neighbors():
    water = np.eye(3, dtype=bool)
    seed = np.zeros_like(water)
    seed[0,0] = True
    assert linked(water, seed, False).sum() == 1
    assert linked(water, seed, True).sum() == 3
    assert not linked(water, ~water, True).any()


def test_august_comparison_conserves_areas():
    a = read("areas.csv")[0]
    radar = float(a["radar_outside"])
    # Separate centre-sampled grid, distinct from the production reduction.
    assert radar == pytest.approx(1045.0206, abs=.001)
    assert 0 < float(a["linked4"]) <= float(a["linked8"]) <= radar
    table = read("pairs.csv")
    observed = []
    for days in ("0","1","3","5"):
        rows = {r["group"]:r for r in table if r["lag_max"] == days}
        for key in ("tp","fp","fn","radar_outside","paired"):
            assert float(rows["all"][key]) == pytest.approx(
                float(rows["linked"][key])+float(rows["other"][key]), abs=.001)
        row = rows["all"]
        assert sum(float(row[f"scl{k}_fp"]) for k in (4,5,6)) == pytest.approx(float(row["fp"]), abs=.001)
        observed.append(float(row["tp"])+float(row["fp"]))
        assert observed[-1] <= radar+.001
        if days == "3":
            cells = read("cells.csv")
            for key in ("tp", "fp", "fn"):
                assert sum(float(c[key]) for c in cells) == pytest.approx(float(row[key]), abs=.02)
            assert sum(float(c["radar"]) for c in cells) == pytest.approx(radar, abs=.02)
    assert observed == sorted(observed)
    rain = read("daily.csv")
    assert len(rain) == 42
    assert all(float(r["imerg_mm"]) >= 0 for r in rain)


def test_angle_areas():
    rows = read("angles.csv")
    assert len({r["code"] for r in rows}) == len(rows)
    assert sum(float(r["outside_radar"]) for r in rows) == pytest.approx(1031.08768, abs=.5)
    for row in rows:
        assert 0 <= float(row["scl5_fp"]) <= float(row["fp"])
        assert float(row["tp"]) + float(row["fp"]) <= float(row["outside_radar"]) + .001
