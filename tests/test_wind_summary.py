import json
from pathlib import Path

import pytest

from scripts.radar_errors import cases
from scripts.radar_wind import COLUMNS, SOURCE
from scripts.wind_summary import paired, slope


def test_archived_wind_footprint():
    data = json.loads(Path("site/data/radar_wind.json").read_text())
    assert data["columns"] == COLUMNS and data["source"] == SOURCE
    expected = {(r["key"], r["optical_day"]): r["current"] for r in cases()}
    assert len(data["rows"]) == len(expected)
    for key, day, bins in data["rows"]:
        ref = expected.pop((key, day))
        assert len({tuple(b[:2]) for b in bins}) == len(bins)
        for utc, speed, water, fn, core, missed, vh, vv, lag in bins:
            assert utc.endswith(":00:00+00:00")
            assert speed is None or 0 <= speed < 99
            assert 0 <= missed <= min(fn, core) <= max(fn, core) <= water
            assert 0 <= lag <= 3 * core + 0.00001
        assert sum(b[2] for b in bins) == pytest.approx(ref["optical_km2"], abs=0.02)
        assert sum(b[3] for b in bins) == pytest.approx(ref["fn_km2"], abs=0.02)


def test_within_hour_slope_does_not_pool_passes():
    rows = [["a", "day", [["am", 1, 10, 7], ["am", 2, 10, 8],
                           ["pm", 5, 10, 0], ["pm", 6, 10, 1],
                           ["pm", None, 10, 10], ["other", 2, 1, 1]]]]
    estimate, positive, count = slope(rows, 2, 3)
    assert estimate == pytest.approx(0.1)
    assert positive == count == 2
    assert slope(rows, 2, 3, 11) == (None, 0, 0)


def test_temporal_guard_and_archived_summary():
    data = json.loads(Path("site/data/radar_wind.json").read_text())
    rows = list(paired(data["rows"]))
    assert sum(len(r[2]) for r in rows) == 22
    estimate, positive, n = slope(rows, 2, 3)
    assert (positive, n) == (3, 9)
    assert round(100 * estimate, 2) == -5.58
    assert slope(rows, 4, 7)[0] > 0
    assert slope([r for r in rows if r[1] != "2018-01-22"], 4, 7)[0] < 0
