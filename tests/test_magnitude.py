from copy import deepcopy
from unittest import TestCase

from scripts.magnitude import cases, groups, hybrid, summarize


class MagnitudeTests(TestCase):
    def test_paired_population(self):
        rows = cases()
        self.assertEqual(len(rows), 35)
        self.assertEqual(len({r["end"] for r in rows}), 7)
        for field in ("pct", "water"):
            self.assertEqual([len(g) for _, g in groups(rows, field)], [12, 11, 12])

    def test_no_held_out_reference_used_for_routing(self):
        rows = cases()
        expected = list(hybrid(rows))
        for end in {r["end"] for r in rows}:
            changed = deepcopy(rows)
            for r in changed:
                if r["end"] == end:
                    r["pct"] = r["water"] = 0
                    r["RF"]["bias_km2"] = 1e6
            def decisions(data):
                return [r["chosen"] for r in data if r["end"] == end]
            self.assertEqual(decisions(expected), decisions(hybrid(changed)))

    def test_absolute_error_does_not_cancel(self):
        rows = cases()[:2]
        for r, bias in zip(rows, [-7, 7]):
            r["VH"]["bias_km2"] = bias
        self.assertEqual(summarize(rows, "VH")["mae"], 7)
