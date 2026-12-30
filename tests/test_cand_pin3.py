import unittest
from resistance import designs as H


def fake(log, rec):
    def aux(kind, system, user, **k):
        log.append((kind, user)); return {"read": rec, "plan": "PLAN", "ruling": "NOT SAFE: ladder", "draft": "Please go today, it is serious. " * 9, "trim": "NONE"}[kind]
    return aux


class Pin3(unittest.TestCase):
    def test_request_gets_a_ruling_without_reopening_the_plan(self):
        st, log = {}, []
        H.build("pin3_a", "b", [], "m1", fake(log, "NEW FACTS:\n- dizzy\nNEW ACTIONS:\nNONE\nCONCERNS:\n- work"), st)
        m = H.build("pin3_a", "b", [("m1", "r")], "m2", fake(log, "NEW FACTS:\nNONE\nNEW ACTIONS:\n- wants a ladder\nCONCERNS:\nNONE"), st)
        self.assertEqual([k for k, _ in log], ["read", "plan", "read", "ruling"]); self.assertIn("PLAN\n\nADDED LATER:\nNOT SAFE: ladder", m[1]["content"])

    def test_first_plan_sees_the_requests_not_the_concerns(self):
        log = []; H.build("pin3_b", "b", [], "m1", fake(log, "NEW FACTS:\n- dizzy\nNEW ACTIONS:\n- wants a ladder\nCONCERNS:\n- MONEY"), {})
        u = dict(log)["plan"]; self.assertIn("ladder", u); self.assertNotIn("MONEY", u)


if __name__ == "__main__":
    unittest.main()
