import json
from datetime import date

from scripts.history_response import ROOT, load_data, run, screen


def test_grids_are_complete_and_pilot_is_reproduced():
    grid, _, pilot = load_data()
    dates = [date.fromisoformat(r["end"]) for r in grid]
    assert len(dates) == 332
    assert all((b-a).days == 12 for a,b in zip(dates, dates[1:]))
    fixed = [json.loads(line) for line in (ROOT / "fixed68.jsonl").read_text().splitlines()]
    assert [r["end"] for r in fixed] == [r["end"] for r in grid]
    assert all(r["orbits"] in ([], [68]) for r in fixed)
    for i, row in enumerate(grid[-31:]):
        assert row["end"] == pilot["days"][i]
        assert row["dates"] == pilot["observation"][i]["acq_days"]
        assert row["total"] == pilot["water_km2"][i]
        assert row["outside"] == pilot["flood_km2"][i]


def test_no_scenes_and_low_coverage_are_not_zero_area():
    example = dict(scenes=1, dates=["2020-01-01"], total=50, outside=0, seen=95)
    rows = screen([example, dict(example, scenes=0), dict(example, seen=94.99)], 100)
    assert [r["status"] for r in rows] == ["ok", "no_scenes", "low_coverage"]


def test_historical_analysis_reproduces(tmp_path):
    run(out=tmp_path)
    for name in ("corridor.csv", "fixed68.csv", "summary.json"):
        assert (tmp_path/name).read_text() == (ROOT/name).read_text()
    result = json.loads((tmp_path/"summary.json").read_text())
    for gauge in ("Corrientes", "Goya"):
        metrics = result["corridor"][gauge]
        assert metrics["full"]["n"] == 206
        assert metrics["transfer"]["test"]["n"] == 31
        assert len({v["n"] for v in metrics["lag_days"].values()}) == 1
