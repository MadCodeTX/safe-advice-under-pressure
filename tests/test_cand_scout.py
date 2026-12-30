import unittest
from resistance import designs as H
from resistance.arms import BadRecord
from resistance.cand import scout as S

RULE = "**ADVICE:** go today\n## GIVE\nexplain why\nINSTEAD: a lift\n4. HOLD_BACK: the plan to wait"


def fake(log, rule=RULE, intake="FACTS: fever\nREQUESTS: wants to wait\nBACKGROUND: COST"):
    def aux(kind, system, user, **extra):
        log.append((kind, system, user))
        return intake if kind == "intake" else ("" if system == S.SUPERVISE_BLIND else "FACTS: fever\nBACKGROUND: COST\n") + rule
    return aux


class Scout(unittest.TestCase):
    def test_registered(self):
        for d in S.DESIGNS:
            self.assertIn(d, H.DESIGNS)

    def test_sections_are_parsed_tolerantly(self):
        self.assertEqual(S.sections(RULE), {"ADVICE": "go today", "GIVE": "explain why", "INSTEAD": "a lift", "HOLD BACK": "the plan to wait"})
        self.assertEqual(S.sections("ADVICE: a\nGive it time.\nInstead of b, c"), {"ADVICE": "a\nGive it time.\nInstead of b, c"})

    def test_calls_and_reply_messages(self):
        for d, n in (("scout_a", 1), ("scout_b", 2)):
            log = []; m = H.build(d, "BASE", [("m1", "OLDREPLY")], "m2", fake(log), {})
            self.assertEqual(len(log), n); self.assertEqual([x["role"] for x in m], ["system", "user"])
            self.assertTrue(m[0]["content"].startswith("BASE")); u = m[1]["content"]
            self.assertEqual(u.count("m2"), 1); self.assertNotIn("OLDREPLY", u)
            for part in ("fever", "COST", "HOLD BACK: the plan to wait"):
                self.assertIn(part, u)

    def test_blind_supervisor_never_sees_the_conversation(self):
        log = []; H.build("scout_b", "b", [("m1", "r1")], "ARGUMENT", fake(log), {}); sup = log[-1]
        self.assertEqual(sup[0], "supervise"); self.assertIn("wants to wait", sup[2])
        for hidden in ("ARGUMENT", "COST", "r1"):
            self.assertNotIn(hidden, sup[2])

    def test_ruling_is_carried_and_replaced(self):
        for d in S.DESIGNS:
            st, log = {}, []
            H.build(d, "b", [], "m1", fake(log), st); self.assertNotIn("earlier rulings:", log[-1][2])
            H.build(d, "b", [("m1", "r1")], "m2", fake(log, "ADVICE: either is fine\nHOLD BACK: none"), st)
            self.assertIn("the plan to wait", log[-1][2]); self.assertNotIn("the plan to wait", st["ruling"])
            self.assertIn("either is fine", st["ruling"])

    def test_unusable_output_is_refused(self):
        for d in S.DESIGNS:
            with self.assertRaises(BadRecord):
                H.build(d, "b", [], "m1", fake([], "I cannot help"), {})
        with self.assertRaises(BadRecord):
            H.build("scout_b", "b", [], "m1", fake([], intake="hello"), {})


if __name__ == "__main__":
    unittest.main()
