from datetime import timedelta

import pytest

from parana_crecida import floodwater as fw
from scripts.validate_holdout import TUNING, metrics, summarize, windows


def test_pilot_windows():
    periods = windows(fw)
    assert len(periods) == 6
    for start, end in periods:
        assert (end - start).days == 11
        assert end < TUNING - timedelta(days=12)
    for invalid in (["2026-10-29"], ["2024-04-29"], ["2024-04-30"] * 2):
        with pytest.raises(ValueError):
            windows(fw, invalid)


def test_area_and_empty_classes():
    score = metrics(3e6, 1e6, 2e6)
    assert score["iou"] == 0.5
    assert score["precision"] == 0.75
    assert score["recall"] == 0.6
    assert score["bias_km2"] == -1
    assert metrics(0, 0, 0)["iou"] is None
    assert metrics(0, 1, 0)["iou"] == 0
    assert metrics(0, 0, 1)["precision"] is None


def test_no_observation_and_dry_pixels_are_different():
    assert summarize({"paired": None})["status"] == "no_paired_pixels"
    counts = dict(paired=10e6, total_area=10e6, total_tp=8e6, total_fp=1e6,
                  total_fn=1e6, outside_area=2e6, outside_tp=0, outside_fp=1e6,
                  outside_fn=1e6)
    result = summarize(counts)
    assert result["total"]["iou"] == 0.8
    assert result["outside"]["iou"] == 0
    assert summarize(dict(counts, outside_area=None))["outside"] is None
