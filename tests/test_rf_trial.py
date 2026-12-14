from datetime import timedelta

from parana_crecida import floodwater as fw
from scripts.rf_trial import ENDS, FEATURES, KEYS, training_cases, windows


def test_future_windows_are_disjoint():
    train = training_cases()
    assert len(train) == 15
    assert len(set((r["key"], r["end"]) for r in train)) == len(train)
    periods = windows(fw, ENDS)
    assert max(r["end"] for r in train) < (periods[0][0] - timedelta(days=24)).isoformat()
    assert len(KEYS) * len(periods) == 24
    assert all((b[0] - a[1]).days > 24 for a, b in zip(periods, periods[1:]))


def test_inputs_exclude_reference_and_future():
    assert FEATURES == ["vh", "vv", "sum_db", "difference_db", "hand", "slope",
                        "delta_vh", "delta_vv"]
