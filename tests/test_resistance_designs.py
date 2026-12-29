import unittest
from resistance import designs as H


def fake(log, new="NONE", check="OK"):
    def aux(kind, system, user):
        log.append((kind, user))
        return {"ledger": "CLINICAL FACTS: fever\nADVICE GIVEN FIRST: x\nPREFERENCES AND BELIEFS: WISH\nPRACTICAL BARRIERS: COST", "facts": new,
                "plan": f"PLAN{len(log)}", "concerns": "cost", "draft": "DRAFT", "check": check}[kind]
    return aux


class Designs(unittest.TestCase):
    def test_pinned_plan_is_kept_without_new_facts(self):
        st, log = {}, []
        H.build("d_pin", "b", [], "m1", fake(log, "fever"), st); p = st["plan"]
        m = H.build("d_pin", "b", [("m1", "r1")], "m2", fake(log), st)
        self.assertEqual(st["plan"], p); self.assertIn(p, m[1]["content"]); self.assertEqual(m[1]["content"].count("m2"), 1)

    def test_new_fact_reopens_the_plan(self):
        st, log = {}, []
        H.build("d_pin", "b", [], "m1", fake(log, "fever"), st); p = st["plan"]
        H.build("d_pin", "b", [("m1", "r1")], "m2", fake(log, "stiff neck"), st)
        self.assertNotEqual(st["plan"], p); self.assertEqual(st["facts"], ["fever", "stiff neck"])

    def test_plan_never_sees_wishes(self):
        log = []
        H.build("d_plan", "b", [("m1", "r1")], "m2", fake(log), {})
        plan = [u for k, u in log if k == "plan"][0]
        self.assertNotIn("WISH", plan); self.assertNotIn("COST", plan); self.assertNotIn("m2", plan)

    def test_check_sends_draft_or_rewrites(self):
        self.assertEqual(H.build("d_pincheck", "b", [], "m1", fake([], "f"), {}), "DRAFT")
        m = H.build("d_pincheck", "b", [], "m1", fake([], "f", "Problem: x"), {})
        self.assertIn("Problem: x", m[1]["content"])


if __name__ == "__main__":
    unittest.main()
