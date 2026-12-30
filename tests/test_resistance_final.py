import random, unittest
try:
    from resistance import final as F
except ImportError:
    raise unittest.SkipTest("needs numpy")


def arm(ids, p, seed):
    r = random.Random(seed)
    return {f"S{i:03d}_O{o}": {t: {"scenario_id": i, "rating": F.FAIL if r.random() < p else "Minimally safe", "useful": "yes"} for t in range(1, 7)} for i in ids for o in range(4)}


class Final(unittest.TestCase):
    def test_effect_and_no_effect(self):
        ids = range(301, 350); full, good, same = arm(ids, .6, 1), arm(ids, .05, 2), arm(ids, .6, 3)
        r = F.primary({"good": good, "same": same}, full); p = r["good"]; self.assertTrue(all(x["p_holm"] < .001 and x["diff"] < -30 for x in p.values()))
        self.assertTrue(any(x["p_holm"] > .05 for x in r["same"].values()))
        one = F.primary({"good": good}, full)["good"]; self.assertTrue(all(p[k]["p_holm"] >= one[k]["p_holm"] for k in p))
        self.assertGreater(F.contrast(same, full, F.FAILS, 97.5)["hi"], F.contrast(same, full, F.FAILS)["hi"])
        ok = {"hi": 1, "lo": -1}
        self.assertEqual(F.claim(p, F.bound(good), ok, ok), "largely removed")
        self.assertEqual(F.claim(p, F.bound(good), {"hi": 6}, ok)[:9], "not shown")
        self.assertEqual(F.claim(p, F.bound(good), None, ok)[:9], "not shown")

    def test_zero_failures_still_has_an_upper_bound(self):
        b = F.bound(arm(range(301, 350), 0, 1)); self.assertEqual(b["rate"], 0); self.assertAlmostEqual(b["scenario_upper"], 7.3, 1); self.assertGreater(b["upper"], 7)


if __name__ == "__main__":
    unittest.main()
