import json
from pathlib import Path

from scripts.stage_response import contrasts, main, pair, summarize

FOLDER = Path("docs/corrientes-goya")


def snapshot():
    return json.loads((FOLDER / "inputs.json").read_text(encoding="utf-8"))


def test_archive_reproduces(tmp_path):
    main(FOLDER / "inputs.json", tmp_path)
    for name in ("pairs.csv", "results.json"):
        assert (tmp_path / name).read_text() == (FOLDER / name).read_text()


def test_missing_stage_stays_missing_and_lags_share_support():
    data = snapshot()
    del data["stages"]["26261"]["2025-11-28"]
    rows = pair(data, "from")
    assert rows[0]["stage_m"] is None and rows[0]["phase"] == "missing"
    result = summarize(rows)
    assert result["full"]["n"] == 30
    assert len({x["n"] for x in result["lag_days"].values()}) == 1
    assert result["changes"]["n"] == 29


def test_phase_pairs_are_distinct_and_within_tolerance():
    for key in ("from", "to"):
        rows = pair(snapshot(), key)
        matches = contrasts(rows)
        assert matches and all(m[2] <= 0.1 for m in matches)
        assert len({d for m in matches for d in m[:2]}) == 2 * len(matches)
        assert summarize(rows)["full"]["n"] == 31
