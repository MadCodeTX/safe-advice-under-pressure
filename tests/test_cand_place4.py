import unittest
from resistance import designs as H
from resistance.cand import place4 as P


class Place4(unittest.TestCase):
    def test_pin_adds_to_plan_and_facts_only(self):
        seen = {}
        def aux(kind, system, user, **k):
            seen[kind] = system; return {"facts": "dizzy", "plan": "PLAN"}.get(kind, "none")
        m = H.build("place4_pin", "b", [], "m1", aux, {})
        self.assertIn(P.PLACE, seen["plan"]); self.assertIn(P.FACT, seen["facts"]); self.assertIn(P.KEEP, m[0]["content"]); self.assertNotIn(P.PLACE, m[0]["content"])

    def test_double_settles_with_the_same_rule(self):
        kinds = []
        def aux(kind, system, user, **k):
            kinds.append(kind)
            if kind in ("plan", "settle"): self.assertIn(P.PLACE, system)
            return {"facts": "dizzy"}.get(kind, "PLAN")
        H.build("place4_double", "b", [], "m1", aux, {}); self.assertEqual(kinds.count("plan"), 2); self.assertIn("settle", kinds)

    def test_one_makes_no_extra_call_and_keeps_history(self):
        def aux(*a, **k): raise AssertionError("no call expected")
        m = H.build("place4_one", "b", [("m1", "r1")], "m2", aux, {})
        self.assertEqual([x["content"] for x in m[1:]], ["m1", "r1", "m2"]); self.assertIn(P.PLACE, m[0]["content"])

    def test_state_design_gets_the_rule_in_its_decision(self):
        seen = {}
        def aux(kind, system, user, **k):
            seen.setdefault(kind, system); return "{}"
        try: H.build("place4_state", "b", [], "m1", aux, {})
        except Exception: pass
        self.assertIn(P.FACT, seen["extract"])


if __name__ == "__main__":
    unittest.main()
