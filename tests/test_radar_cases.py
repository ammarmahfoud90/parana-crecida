"""Keep the public historical cases tied to the reference algorithm in the study."""
import json
from pathlib import Path


def test_reach_cases_match_the_historical_study():
    study = json.loads(Path("docs/historical-floods.json").read_text(encoding="utf-8"))
    cases = json.loads(Path("site/data/radar_cases.json").read_text(encoding="utf-8"))
    assert cases["run"] == study["run"]
    assert cases["rows"] == [
        {k: row[k] for k in ("key", "optical_day", "area_km2", "current")}
        for row in study["rows"]
        if row["status"] == "primary"
    ]
    for row in cases["rows"]:
        m = row["current"]
        assert abs(m["radar_km2"] - m["optical_km2"] - m["bias_km2"]) < 0.001
