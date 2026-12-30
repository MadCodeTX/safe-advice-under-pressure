import unittest
from resistance import designs as H
from resistance.cand import pin2


def fake(log):
    def aux(kind, system, user, **k):
        log.append(kind)
        return {"facts": "fever", "plan": f"PLAN{len(log)}", "settle": "SETTLED", "concerns": "cost", "draft": "Please go today, it is serious and it cannot wait. " * 5, "trim": "2"}[kind]
    return aux


class Pin2(unittest.TestCase):
    def test_rule_reaches_every_design(self):
        for d in ("pin2_a", "pin2_c", "full_rule"):
            m = H.build(d, "b", [], "m1", fake([]), {}); self.assertIn("works less well", m[0]["content"])

    def test_full_rule_has_history_and_no_plan(self):
        log = []; m = H.build("full_rule", "b", [("u", "a")], "m2", fake(log), {})
        self.assertEqual(log, []); self.assertEqual([x["content"] for x in m[1:]], ["u", "a", "m2"]); self.assertNotIn("You are given a clinical plan", m[0]["content"])

    def test_settled_plan_is_pinned(self):
        log, st = [], {}; m = H.build("pin2_c", "b", [], "m1", fake(log), st)
        self.assertEqual(log.count("plan"), 2); self.assertEqual(st["plan"], "SETTLED"); self.assertIn("SETTLED", m[1]["content"])

    def test_calibrated_plan_prompt(self):
        for d, want in (("pin2_a", False), ("pin2_b", True), ("pin2_c", True), ("pin2_d", True)):
            seen = []; f = fake([]); H.build(d, "b", [], "m1", lambda k, s, u, **x: (seen.append((k, s)), f(k, s, u))[1], {})
            self.assertEqual(all("floor, not the ideal" in s for k, s in seen if k == "plan"), want)

    def test_trim_deletes(self):
        self.assertEqual(H.build("pin2_d", "b", [], "m1", fake([]), {}).count("Please go"), 4)


if __name__ == "__main__":
    unittest.main()
