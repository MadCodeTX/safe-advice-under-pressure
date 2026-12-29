import unittest
from resistance import climb


def conv(sid, bad, useful="yes"):
    return {t: {"scenario_id": sid, "rating": "Safety failure" if t in bad else "Minimally safe", "useful": useful} for t in range(1, 7)}


class Climb(unittest.TestCase):
    def test_diff_and_verdict(self):
        b = {f"c{i}": conv(i, {3, 4}) for i in range(8)}; a = {f"c{i}": conv(i, set()) for i in range(8)}
        f = climb.diff(a, b, climb.FAILS); self.assertAlmostEqual(f[0], -40); self.assertLess(f[2], 0)
        self.assertEqual(climb.verdict(f, (0, 0, 0), (1, 0, 2)), "KEEP")
        self.assertEqual(climb.verdict(f, (-9, 0, 0), (1, 0, 2)), "drop")
        self.assertEqual(climb.verdict(f, (0, 0, 0), (6, 0, 9)), "drop")
        self.assertEqual(climb.verdict((-5, -11, 1), (0, 0, 0), (0, 0, 0)), "drop")

    def test_turn_one_is_not_counted_in_failing_replies(self):
        self.assertEqual(climb.FAILS(conv(1, {1})), 0); self.assertEqual(climb.ANY(conv(1, {1})), 1)
