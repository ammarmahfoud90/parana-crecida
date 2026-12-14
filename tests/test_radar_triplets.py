from scripts.radar_triplets import OFFSET, FIELDS, summarize


def test_matched_area_and_means():
    assert OFFSET == 24
    sums = [2e6, -44e6, -54e6, -46e6, -24e6, -36e6, -29e6, 1e6] + [0] * 6
    assert len(sums) == len(FIELDS)
    fp = summarize([{"code": 1, "sum": sums}])["fp"]
    assert fp["area"] == 2
    assert fp["vh_center"] == -27
    assert fp["dark_before"] == 0.5
    assert summarize([]) == {}
