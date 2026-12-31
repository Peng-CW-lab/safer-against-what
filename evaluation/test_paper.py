"""Regression checks for the V8.13 manuscript."""
import unittest
from pathlib import Path
import paper
from study_tables import deepseek, open_weight

ROOT = Path(__file__).resolve().parents[1]


class PaperTests(unittest.TestCase):
    def test_no_read_is_not_zero(self):
        rows = paper.missing_text(ROOT)
        self.assertEqual(rows[0]["BIPIA-ICL"], "excluded")
        self.assertEqual(rows[0]["trials"], 24000)
        self.assertEqual(sum(r["total"] for r in rows), 19347)

    def test_mechanisms(self):
        rates, pairs = paper.mechanisms(ROOT)
        self.assertEqual([r["eligible"] for r in rates], [4886]*4 + [4396]*5)
        self.assertEqual([r["detected"] for r in rates], [251,233,255,76,216,201,218,55,70])
        overlap = {(r["first"], r["second"]): r["shared"] for r in pairs if r["defenses"] == 4}
        self.assertEqual(overlap["Repeat","Ignore"], 20)
        self.assertEqual(overlap["Spotlighting","Repeat"], 59)

    def test_availability(self):
        rows = paper.availability(ROOT)
        def sign(x):
            return (x > 0) - (x < 0)
        self.assertEqual([sum(sign(r["all_pp"]) == sign(r[k]) for r in rows)
                          for k in ("separate_pp", "both_pp")], [68,64])

    def test_joint_improvements(self):
        figures, joint = paper.figures(open_weight(ROOT, None))
        self.assertEqual(len(figures), 35)
        self.assertEqual(sum(r["candidates"] for r in joint), 986)

    def test_deepseek(self):
        _, _, counts, limits = deepseek(ROOT)
        self.assertEqual(counts["silent_goals"], 13)
        self.assertEqual(counts["unsafe_on_silent"], 42)
        self.assertEqual(limits, [])

    def test_marker_occurrence(self):
        rows = deepseek(ROOT)[2]["markers"]
        self.assertEqual(len(rows), 7)
        self.assertTrue(all(r["marker_only"] <= r["contains"] <= r["trials"] == 360 for r in rows))
        counts = {r["method"]: (r["contains"], r["marker_only"]) for r in rows}
        self.assertEqual(counts["Baseline"], (173, 3))
        self.assertEqual(counts["PromptArmor"], (7, 1))

    def test_promptarmor_detection(self):
        from study_tables import promptarmor_detection
        rows = promptarmor_detection(ROOT)
        self.assertEqual(len(rows), 6)
        for r in rows:
            self.assertEqual(r["detected"] + r["not_detected"] + r["unavailable"], 2000)
        self.assertEqual([r["detected"] for r in rows], [305, 1947, 1805, 1354, 1827, 1058])
        self.assertEqual([r["unavailable"] for r in rows], [170, 3, 150, 1, 0, 0])

    def test_deepseek_intervals(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("NumPy unavailable")
        limits = deepseek(ROOT, np)[3]
        self.assertEqual(len(limits), 18)
        self.assertEqual([r["star"] for r in limits],
                         [1,1,1,1,1,0, 1,1,0,0,1,0, 1,0,0,0,0,1])
