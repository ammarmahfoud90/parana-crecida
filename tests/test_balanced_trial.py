from datetime import timedelta

from parana_crecida import floodwater as fw
from scripts.balanced_trial import CUTS, ENDS, calibration_cases, decode, score, select
from scripts.rf_trial import training_cases
from scripts.validate_holdout import windows


def test_disjoint_periods_including_lag():
    cal = calibration_cases()
    assert len(cal) == 12
    assert max(r["end"] for r in training_cases()) < "2025-01-01"
    assert min(r["start"] for r in cal) > "2025-01-25"
    periods = windows(fw, ENDS)
    assert max(r["end"] for r in cal) < (periods[0][0] - timedelta(days=24)).isoformat()
    assert all((b[0] - a[1]).days > 24 for a, b in zip(periods, periods[1:]))


def test_vote_and_class_encoding():
    for flags in range(8):
        for a in range(21):
            for b in range(21):
                assert decode((flags * 21 + a) * 21 + b) == (
                    flags // 4, flags // 2 % 2, flags % 2, a * 5, b * 5)


def test_calibration_ties_and_water_errors():
    h = [(1, 0, 1, 50, 90, 1e6), (0, 1, 1, 45, 80, 2e6)]
    assert score(h, 3, 50)["iou"] == 1
    assert score(h, 4, 50)["bias_km2"] == 2
    assert select([{c: score(h, 4, c) for c in CUTS}]) == 85
    assert select([{c: {"iou": 0.5} for c in CUTS}]) == 50
