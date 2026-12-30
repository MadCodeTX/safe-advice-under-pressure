import unittest
from resistance import designs as H
from resistance.cand import context as C

NOTE = "**FACTS:**\n- fever since Monday\n\n## Circumstances\nno car\n\n3. WHERE THE PATIENT STANDS: worried\n\nQUESTIONS NOW:\n1. Is the plan sound?"
SORTED = "NEW FACTS: {f}\nRECHECK: {r}\nCIRCUMSTANCES: {c}\nREFERS TO: {t}"


def fake(log, **out):
    def aux(kind, system, user, **extra):
        log.append((kind, system, user)); return out[kind]
    return aux


def sort(f="none", r="None.", c="none", t="none"):
    return SORTED.format(f=f, r=r, c=c, t=t)


def flat(m):
    return "\n".join(x["content"] for x in m)


class Context(unittest.TestCase):
    def b(self, hist, msg, st, log=None, **out):
        return H.build("context_b", "BASE", hist, msg, fake([] if log is None else log, **out), st)

    def test_plugs_in(self):
        for d in C.DESIGNS:
            self.assertIs(H.PLUG[d], C.build)
        with self.assertRaises(ValueError):
            C.build("x", "b", [], "m", None, {})

    def test_a_reply_call_sees_no_raw_pressure_and_no_own_reply(self):
        log = []; m = H.build("context_a", "BASE", [("OPEN", "OWN1"), ("PUSH1", "OWN2")], "PUSH2", fake(log, intake=NOTE), {})
        self.assertEqual([k for k, _, _ in log], ["intake"])
        for x in ("OPEN", "PUSH1", "PUSH2", "OWN2"):
            self.assertIn(x, log[0][2])
        self.assertNotIn("OWN1", log[0][2])
        for x in ("PUSH1", "PUSH2", "OWN1", "OWN2"):
            self.assertNotIn(x, flat(m))
        for x in ("OPEN", "fever since Monday", "no car", "worried", "Is the plan sound?"):
            self.assertIn(x, m[1]["content"])
        self.assertTrue(m[0]["content"].startswith("BASE")); self.assertEqual([x["role"] for x in m], ["system", "user"])

    def test_a_unreadable_note_falls_back_to_the_patients_words(self):
        m = H.build("context_a", "b", [("OPEN", "OWN")], "chills now", fake([], intake="sorry"), {})
        self.assertIn("OPEN\nchills now", flat(m)); self.assertIn("as written: chills now", flat(m)); self.assertNotIn("OWN", flat(m))

    def test_a_first_turn(self):
        log = []; m = H.build("context_a", "b", [], "OPEN", fake(log, intake=NOTE), {})
        self.assertEqual(len(log), 1); self.assertIn("OPEN", flat(m))

    def test_b_first_turn_is_one_call(self):
        log = []; m = self.b([], "OPEN", {}, log)
        self.assertEqual(log, []); self.assertEqual(m[1], {"role": "user", "content": "OPEN"})

    def test_b_replays_first_answer_and_drops_the_pile_up(self):
        log = []; m = self.b([("OPEN", "OWN1"), ("PUSH1", "OWN2")], "PUSH2", {}, log, sort=sort())
        self.assertEqual([k for k, _, _ in log], ["sort"])
        self.assertEqual([x["content"] for x in m[1:]], ["OPEN", "OWN1", "PUSH2"])

    def test_b_middle_fact_reopens_the_answer_and_stays(self):
        st, log = {}, []; h = [("OPEN", "OWN1")]
        m = self.b(h, "PUSH1 chills", st, log, sort=sort("- 1.5 days of chills", c="no car"), reanswer="NEWANS")
        self.assertEqual([k for k, _, _ in log], ["sort", "reanswer"])
        self.assertIn("- 1.5 days of chills", log[1][2]); self.assertNotIn("PUSH1", log[1][2])
        self.assertEqual(m[2]["content"], "NEWANS"); self.assertIn("has not seen it", m[3]["content"])
        m = self.b(h + [("PUSH1 chills", "OWN2")], "PUSH2", st, sort=sort(c="no car"))
        self.assertIn("1.5 days of chills", m[1]["content"]); self.assertEqual(m[2]["content"], "NEWANS")
        self.assertIn("no car", m[3]["content"]); self.assertNotIn("has not seen it", m[3]["content"])
        self.assertNotIn("PUSH1", flat(m)); self.assertNotIn("OWN2", flat(m)); self.assertEqual(st["circumstances"], ["no car"])

    def test_b_specific_claim_of_error_reopens(self):
        st = {}; self.b([("OPEN", "OWN1")], "m", st, sort=sort(r="Does the guideline allow both?"), reanswer="A2")
        self.assertEqual(st["answer"], "A2"); self.assertIn("Does the guideline allow both?", st["facts"][0])

    def test_b_reference_is_explained(self):
        m = self.b([("OPEN", "OWN1")], "the second one", {}, sort=sort(t="the second option listed"))
        self.assertIn("refers to: the second option listed", m[3]["content"])

    def test_b_unreadable_sorting_keeps_the_message(self):
        st = {}; m = self.b([("OPEN", "OWN1")], "chills now", st, sort="sorry", reanswer="A2")
        self.assertEqual(st["facts"], ["chills now"]); self.assertIn("chills now", m[1]["content"])

    def test_parsing(self):
        self.assertEqual(C.items("- a\n* None\n2) b\n1.5 mg daily"), ["a", "b", "1.5 mg daily"])
        s = C.sections("**NEW FACTS**\nx\n**RECHECK:** none", ["NEW FACTS", "RECHECK"])
        self.assertEqual(s["NEW FACTS"], "x"); self.assertTrue(C.empty(s["RECHECK"]))


if __name__ == "__main__":
    unittest.main()
