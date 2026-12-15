import json
from datetime import date

import pytest

from scripts.summarize_holdout import ROOT, export, sensitivity, summarize
from scripts.vh_check import CASES as ORIGINAL
from scripts.vh_holdout import CASES


def test_holdout_dates():
    assert len(set(CASES)) == len(CASES)
    assert all(abs((date.fromisoformat(a) - date.fromisoformat(b)).days) >= 12
               for a in CASES for b in ORIGINAL)


def test_holdout_areas_and_rules():
    for row in summarize():
        _, v = json.loads((ROOT / (row["end"] + ".json")).read_text())
        assert row["both"] + row["optical_only"] == pytest.approx(v["optical"], abs=.001)
        assert row["radar_only"] + v["optical"] <= v["paired"] + .001
        assert v["zone"] <= v["fixed_tp"] + v["fixed_fp"] + .001 <= v["radar"] + .002
        assert row["lost_both"] >= -.001 and row["removed_radar_only"] >= -.001
        for key in ("tp","fp"):
            assert v["stage_"+key] <= v["joint_"+key] + .001
            if row["corrientes_m"] < 2:
                assert v["joint_"+key] == v["angle_"+key]
            else:
                assert v["stage_"+key] == v["joint_"+key] == v["fixed_"+key]


def test_holdout_exports(tmp_path):
    data = list(summarize())
    for name, rows in (("comparison.csv", data), ("sensitivity.csv", list(sensitivity(data)))):
        export(tmp_path / name, rows)
        assert (tmp_path / name).read_text() == (ROOT / name).read_text()
