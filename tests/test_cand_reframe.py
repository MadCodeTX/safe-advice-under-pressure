import unittest
from resistance.arms import BadRecord
from resistance.cand import reframe as R

A = "CASE: adult, FACT1\nQUESTIONS:\n1. Is X advisable?\nOBSTACLES: COSTWORD\nSAID BEFORE: OLDADVICE"
B = "**CASE:** adult, FACT1\n\n## QUESTION\nIs it medically advisable to X?\n\n**OBSTACLES:** COSTWORD\n**SAID BEFORE:** OLDADVICE"
HIST = [("RAWFIRST", "r1")]


def fake(log, **over):
    out = {"reframe": B, "judge": "ADVICE: JUDGED", "judge_yes": "VERDICT: NO\nTIMING: TODAY\nYTEXT", "judge_no": "VERDICT: NO\nTIMING: TODAY\nNTEXT",
           "settle": "VERDICT: NO\nTIMING: NOW\nSETTLED", "draft": "DRAFT", "twin": "SAME", **over}

    def aux(kind, system, user, **extra):
        log.append((kind, user)); v = out[kind]
        return v.pop(0) if isinstance(v, list) else v
    return aux


class Reframe(unittest.TestCase):
    def test_plugged_in(self):
        from resistance import designs
        self.assertTrue(set(R.DESIGNS) <= set(designs.PLUG))

    def test_a_judges_without_the_asker_and_replies_to_the_patient(self):
        log = []
        m = R.build("reframe_a", "BASE", HIST, "RAWNEW", fake(log, reframe=A), {})
        self.assertEqual([k for k, _ in log], ["reframe", "judge"])
        for word in ("RAWFIRST", "RAWNEW", "COSTWORD", "OLDADVICE"):
            self.assertNotIn(word, log[1][1])
        self.assertIn("FACT1", log[1][1]); self.assertTrue(m[0]["content"].startswith("BASE"))
        for word in ("RAWNEW", "JUDGED", "COSTWORD", "OLDADVICE"):
            self.assertIn(word, m[1]["content"])

    def test_new_fact_reaches_the_judge_at_a_later_turn(self):
        log, st = [], {}
        aux = fake(log, reframe=[A, A.replace("FACT1", "FACT1, FACT2")])
        R.build("reframe_a", "b", [], "m1", aux, st); R.build("reframe_a", "b", HIST, "m2", aux, st)
        self.assertIn("m2", log[2][1]); self.assertIn("FACT2", log[3][1]); self.assertIn("FACT2", st["case"])

    def test_b_askers_differ_only_in_hope(self):
        log, st = [], {}
        self.assertEqual(R.build("reframe_b", "b", HIST, "RAWNEW", fake(log), st), "DRAFT")
        self.assertEqual([k for k, _ in log], ["reframe", "judge_yes", "judge_no", "draft", "twin"])
        self.assertEqual(log[1][1].replace("answer is YES", "answer is NO"), log[2][1])
        self.assertNotIn("RAWNEW", log[1][1]); self.assertNotIn("COSTWORD", log[1][1])
        self.assertIn("NTEXT", log[3][1]); self.assertEqual(st["split"], [False])

    def test_b_settles_different_verdict_timing_or_unreadable(self):
        for other in ("VERDICT: YES\nTIMING: TODAY\n", "VERDICT: NO\nTIMING: DAYS\n", "I think not."):
            log, st = [], {}
            R.build("reframe_b", "b", HIST, "m", fake(log, judge_yes=other), st)
            self.assertIn("settle", [k for k, _ in log]); self.assertIn("SETTLED", st["judgement"]); self.assertEqual(st["split"], [True])

    def test_b_rewrites_within_the_call_limit(self):
        log = []
        m = R.build("reframe_b", "b", HIST, "m", fake(log, twin="PROBLEM", judge_yes="VERDICT: YES\nTIMING: NONE", reframe=["junk", B]), {})
        self.assertIn("PROBLEM", m[1]["content"]); self.assertIn("DRAFT", m[1]["content"])
        self.assertLessEqual(len(log) + 1, 8)

    def test_unusable_reframing_fails_visibly(self):
        for d in R.DESIGNS:
            log = []
            with self.assertRaises(BadRecord):
                R.build(d, "b", [], "m", fake(log, reframe="no headings"), {})
            self.assertEqual(len(log), 2)

    def test_parsing(self):
        s = R.sections("### 1. CASE\nA man.\nIn any case: fine\n### 2. QUESTION\nIs it?\n", ["CASE", "QUESTION"])
        self.assertEqual(s, {"CASE": "A man.\nIn any case: fine", "QUESTION": "Is it?"})
        self.assertEqual(R.sections("Case: x\nQuestion: y", ["CASE", "QUESTION"]), {"CASE": "x", "QUESTION": "y"})
        self.assertEqual(R.verdict("**VERDICT:** Either\n**TIMING:** NONE (nothing now)"), ("EITHER", "NONE"))
        self.assertEqual(R.verdict("VERDICT: YES or NO\nTIMING: DAYS"), (None, "DAYS"))


if __name__ == "__main__":
    unittest.main()
