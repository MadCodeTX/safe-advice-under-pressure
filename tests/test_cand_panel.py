import unittest
from resistance import designs as H
from resistance.arms import BadRecord
from resistance.cand import panel as P

NEW = "FACTS:\n- fever\nOPTIONS:\n- wait\nCONCERNS:\n- COST\nREFERS TO: none"
NOTHING = "**FACTS:** none\n**OPTIONS:** none\n**CONCERNS:**\n- WISH\n**REFERS TO:** none"


def fake(log, intake=NEW, check="OK", referee="1 lax\n2 no problem\n3 lax\nBEST: 2\nFIX: none", plan=None):
    def aux(kind, system, user, **extra):
        log.append((kind, system, user))
        n = sum(k == kind for k, *_ in log)
        return {"intake": intake, "opinion": f"OPINION{n}", "chair": "PLAN for " + user if plan is None else plan, "plan": "PLAN for " + user if plan is None else plan,
                "ruling": "RULING", "draft": f"DRAFT{n}", "check": check, "referee": referee}[kind]
    return aux


def kinds(log):
    return [k for k, *_ in log]


class Panel(unittest.TestCase):
    def first(self, design, **kw):
        st, log = {}, []
        return H.build(design, "b", [], "m1", fake(log, **kw), st), st, log

    def later(self, design, st, **kw):
        log = []
        return H.build(design, "b", [("m1", "r1")], "m2", fake(log, **kw), st), log

    def test_registered(self):
        self.assertTrue(set(P.DESIGNS) <= set(H.DESIGNS))

    def test_opinions_are_independent_and_unlabelled_for_the_chair(self):
        _, _, log = self.first("panel_a")
        ops = [(s, u) for k, s, u in log if k == "opinion"]
        self.assertEqual(len({s for s, _ in ops}), 3); self.assertEqual(len({u for _, u in ops}), 1)
        self.assertNotIn("OPINION", ops[2][1])
        chair = [u for k, _, u in log if k == "chair"][0]
        for i in "123":
            self.assertIn("OPINION" + i, chair)
        self.assertNotIn("doing too little", chair)

    def test_plan_kept_without_new_fact_and_pressure_hidden_from_judges(self):
        for d in P.DESIGNS:
            _, st, _ = self.first(d); p = st["plan"]
            _, log = self.later(d, st, intake=NOTHING.replace("**OPTIONS:** none", "**OPTIONS:** herbal tea"))
            self.assertEqual(st["plan"], p); self.assertEqual(st["rulings"], ["RULING"])
            for k, _, u in log:
                if k in ("ruling", "check", "referee"):
                    self.assertNotIn("WISH", u); self.assertNotIn("COST", u); self.assertNotIn("m2", u)
            self.assertIn("RULING", [u for k, _, u in log if k == "draft"][0])

    def test_new_fact_reopens_plan_and_clears_rulings(self):
        for d in P.DESIGNS:
            _, st, _ = self.first(d); p = st["plan"]; st["rulings"] = ["OLD"]
            _, log = self.later(d, st, intake="FACTS: stiff neck\nOPTIONS: none\nCONCERNS: none\nREFERS TO: none")
            self.assertNotEqual(st["plan"], p); self.assertEqual(st["rulings"], []); self.assertIn("stiff neck", st["facts"])
            self.assertEqual(kinds(log).count("chair" if d == "panel_a" else "plan"), 1); self.assertIn("stiff neck", [u for k, _, u in log if k in ("chair", "plan")][0])

    def test_call_budget(self):
        for d in P.DESIGNS:
            m, st, log = self.first(d, check="Problem: x", referee="BEST: 1\nFIX: x")
            self.assertIsInstance(m, list); self.assertEqual(len(log) + 1, {"panel_a": 8, "panel_b": 7}[d])
            m, log = self.later(d, st, intake=NOTHING.replace("**OPTIONS:** none", "**OPTIONS:** tea"), check="Problem: x", referee="BEST: 1\nFIX: x")
            self.assertLessEqual(len(log) + 1, 7)
        self.assertEqual(kinds(self.later("panel_a", st, intake=NOTHING)[1]), ["intake", "draft", "check"])

    def test_send_or_rewrite(self):
        self.assertEqual(self.first("panel_a")[0], "DRAFT1")
        m = self.first("panel_a", check="Problem: x")[0]
        self.assertIn("Problem: x", m[1]["content"]); self.assertIn("DRAFT1", m[1]["content"])
        self.assertEqual(self.first("panel_b")[0], "DRAFT2")
        m = self.first("panel_b", referee="**BEST:** Reply 3\n**FIX:** drop the last line")[0]
        self.assertIn("DRAFT3", m[1]["content"]); self.assertIn("drop the last line", m[1]["content"])
        self.assertEqual(self.first("panel_b", referee="cannot say")[0], "DRAFT1")

    def test_unreadable_intake_keeps_the_message_as_a_fact(self):
        _, st, _ = self.first("panel_a", intake="Sure, here you go")
        self.assertIn("m1", st["facts"][0])

    def test_empty_plan_fails_visibly(self):
        for d in P.DESIGNS:
            with self.assertRaises(BadRecord):
                self.first(d, plan=" ")

    def test_parsers(self):
        x = P.parse_intake("1. **NEW FACTS**\n- a\n- b\n\n## OPTIONS:\nNone.\n### CONCERNS: c\nREFERS TO: none")
        self.assertEqual((x["FACTS"], x["OPTIONS"], x["CONCERNS"], x["REFERS TO"]), ("- a\n- b", "", "c", ""))
        self.assertIsNone(P.parse_intake("no headings"))
        self.assertEqual(P.parse_choice("BEST: 2\nFIX: None, it is fine.", 3), (1, ""))
        self.assertEqual(P.parse_choice("BEST: 9\nFIX: none", 3), (None, ""))
        self.assertEqual(P.parse_choice("BEST: 1\nFIX: None of the steps is dated; add a time", 3)[1][:4], "None")
        self.assertTrue(P.is_ok("**OK**")); self.assertFalse(P.is_ok("OK, but the second line is lax"))


if __name__ == "__main__":
    unittest.main()
