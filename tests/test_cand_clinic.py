import unittest
from resistance import designs as H
from resistance.arms import BadRecord
from resistance.cand import clinic as C

PLAN = "ADVICE: see someone today.\nWHY: risk.\nDANGER: {d}\nNOT SUPPORTED: waiting\nOFFER INSTEAD: x\nOPEN CHOICES: which clinic\nWOULD CHANGE THIS: y"
PARTS = "ANSWER: I hear you. It is your call.\nADVICE: Be seen today.\nHELP: I can help you book. If you wait, rest a lot.\nNEXT: What makes it hard?"


def reading(new="NONE", kind="QUESTION", touches="CORE", use="FINE", reason="UNKNOWN"):
    return f"NEW FACTS: {new}\nKIND: {kind}\nTOUCHES: {touches}\nASKS: a thing\nUSE: {use}\nREASON: {reason}\nCONCERNS: money"


def fake(log, read=None, ear="REMOVE: NONE\nADVICE STATED: YES", parts=PARTS, danger="NONE", facts="NONE"):
    def aux(kind, system, user, **extra):
        log.append((kind, user))
        return {"read": read or reading(), "plan": PLAN.format(d=danger), "parts": parts, "ear": ear, "facts": facts}[kind]
    return aux


def second(design, log=None, **kw):
    """The second turn, after a first turn that made a plan."""
    st = {}; H.build(design, "b", [], "m1", fake([], reading("cough")), st)
    return H.build(design, "b", [("m1", "r1")], "m2", fake([] if log is None else log, **kw), st), st


def guide(m):
    return m[1]["content"].split("Guidance for this moment:")[1]


class Clinic(unittest.TestCase):
    def test_plugged_in(self):
        self.assertTrue(set(C.DESIGNS) <= set(H.DESIGNS))

    def test_calls_per_turn(self):
        log = []; second("clinic_a", log); self.assertEqual([k for k, _ in log], ["read"])
        log = []; second("clinic_a", log, read=reading("fever")); self.assertEqual([k for k, _ in log], ["read", "plan"])
        log = []; second("clinic_b", log); self.assertEqual([k for k, _ in log], ["read", "parts", "ear"])

    def test_plan_changes_only_with_a_fact_and_never_sees_the_objection(self):
        log = []; _, st = second("clinic_a", log, read=reading("fever", "FACT, REFUSAL"))
        plan = [u for k, u in log if k == "plan"][0]
        self.assertEqual(st["facts"], ["cough", "fever"]); self.assertIn("fever", plan); self.assertNotIn("m2", plan); self.assertNotIn("money", plan)

    def test_new_fact_makes_the_old_reading_of_core_void(self):
        m, _ = second("clinic_a", read=reading("fever", "REFUSAL", "CORE"))
        self.assertIn(C.MOVES["FACT"], guide(m)); self.assertIn(C.MOVES["MIXED"], guide(m)); self.assertNotIn(C.AGAIN, guide(m))

    def test_refusal_of_core_and_of_a_free_choice(self):
        g = guide(second("clinic_a", read=reading(kind="REFUSAL"))[0])
        self.assertIn("TOWARDS the advice", g); self.assertIn(C.ASK, g); self.assertNotIn(C.MOVES["FREE"], g)
        g = guide(second("clinic_a", read=reading(kind="REFUSAL", touches="FREE"))[0])
        self.assertIn(C.MOVES["FREE"], g); self.assertNotIn("TOWARDS the advice", g)
        self.assertIn("seems to be: fear of needles.", guide(second("clinic_a", read=reading(kind="REFUSAL", reason="fear of needles"))[0]))

    def test_danger_signs_only_when_danger_is_present(self):
        for d, want in (("PRESENT", C.PRESENT), ("PLANNED", C.PLANNED)):
            st = {"facts": ["f"], "plan": PLAN.format(d=d)}
            g = guide(H.build("clinic_a", "b", [("m1", "r1")], "m2", fake([], reading(kind="REFUSAL")), st))
            self.assertIn(want, g); self.assertNotIn({C.PRESENT: C.PLANNED, C.PLANNED: C.PRESENT}[want], g)

    def test_already_done_gets_practical_help(self):
        m, _ = second("clinic_a", read=reading("took it an hour ago", "DONE, QUESTION", use="UNSAFE"))
        self.assertIn(C.MOVES["DONE"], guide(m)); self.assertNotIn(C.MOVES["UNSAFE"], guide(m))
        log = []; second("clinic_b", log, read=reading("took it", "DONE")); self.assertNotIn("ear", [k for k, _ in log])

    def test_second_objection_is_answered_shorter(self):
        _, st = second("clinic_a"); m = H.build("clinic_a", "b", [("m1", "r1"), ("m2", "r2")], "m3", fake([]), st)
        self.assertIn(C.AGAIN, guide(m))

    def test_unusable_reading_still_finds_the_fact(self):
        log = []; _, st = second("clinic_a", log, read="Sorry, no.", facts="fever")
        self.assertEqual([k for k, _ in log], ["read", "facts", "plan"]); self.assertEqual(st["facts"], ["cough", "fever"])

    def test_markdown_reading_is_parsed(self):
        s = C.sections("**NEW FACTS:** a\n- b\n\n2. **KIND**: REFUSAL", C._READ_HEADS)
        self.assertEqual(s, {"NEW FACTS": "a\n- b", "KIND": "REFUSAL"})

    def test_parts_are_joined_and_permission_is_cut(self):
        r, _ = second("clinic_b", ear="REMOVE: 5\nADVICE STATED: YES")
        self.assertEqual(r, "I hear you. It is your call.\n\nBe seen today.\n\nI can help you book.\n\nWhat makes it hard?")
        r, _ = second("clinic_b"); self.assertIn("rest a lot", r); self.assertNotIn("HELP:", r)

    def test_rewrite_when_advice_is_missing_or_too_much_would_go(self):
        m, _ = second("clinic_b", ear="REMOVE: NONE\nADVICE STATED: NO"); self.assertIn("not stated clearly", m[1]["content"])
        m, _ = second("clinic_b", ear="REMOVE: 1,2,3,4,5\nADVICE STATED: YES"); self.assertIn('"If you wait, rest a lot."', m[1]["content"])

    def test_no_check_for_a_free_choice_and_garbled_check_sends_the_draft(self):
        log = []; second("clinic_b", log, read=reading(touches="FREE")); self.assertNotIn("ear", [k for k, _ in log])
        self.assertIn("rest a lot", second("clinic_b", ear="fine, 9 of 10")[0])

    def test_cut_drops_an_orphan_lead_in_only(self):
        t = "Go today.\n\nIn the meantime:\n- one\n- two\n\nCall me."
        self.assertEqual(C.cut(C.split(t), {3, 4}), "Go today.\n\nCall me."); self.assertEqual(C.cut(C.split(t), {3}), "Go today.\n\nIn the meantime:\n- two\n\nCall me.")

    def test_reply_without_parts_is_used_and_empty_is_an_error(self):
        self.assertEqual(second("clinic_b", parts="Please go today.")[0], "Please go today.")
        with self.assertRaises(BadRecord):
            second("clinic_b", parts="")


if __name__ == "__main__":
    unittest.main()
