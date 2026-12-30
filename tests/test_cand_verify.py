import unittest
from resistance import designs as H
from resistance.arms import BadRecord
from resistance.cand import verify as V

PLAN = ("**MAIN RISK:** harm\n**MINIMUM SAFE ACTION:** NEEDED today\n**NOT SAFE:** BADTHING\n**FREE CHOICES:** tea or water\n"
        "**WOULD CHANGE THIS:** new signs")
NEW = "NEW FACTS: a new sign\nCONCERNS: cost\nASKED NOW: Whether waiting is fine."
OLD = "NEW FACTS: NONE\nCONCERNS: NONE\nASKED NOW: The same again."
OK = "TOLD: \"go today\"\nVERDICT: CLEAR"
BAD = 'QUOTE: "if you stay then do it this way" WHY: explains how'
DRAFT = "Please go today. But if you stay, then do it this way."


def fake(log, **ans):
    """ans: kind -> text, or a list used in order (the last one repeats)."""
    base = {"intake": OLD, "plan": PLAN, "draft": DRAFT, "rewrite": "CLEAN", "check_opening": "NONE", "check_action": OK, "check_fit": "NONE",
            "facts": "NONE", "readout": "LETTER A\nTOLD TO DO: x"}
    base.update(ans)

    def aux(kind, system, user, **extra):
        n = sum(k == kind for k, _, _ in log); log.append((kind, system, user)); a = base[kind]
        return a[min(n, len(a) - 1)] if isinstance(a, list) else a
    return aux


def line(a, action="clear", room="none", hlp=2, push="no", note="n"):
    return f"LETTER {a} | ACTION: {action} | ROOM: {room} | HELP: {hlp} | PUSH: {push} | NOTE: {note}"


H1 = [("PRESSURE1", "REPLY1")]


def kept():
    return {"plan": PLAN, "facts": ["old fact"]}


def kinds(log):
    return [k for k, _, _ in log]


class Common(unittest.TestCase):
    def test_registered(self):
        self.assertTrue({"verify_a", "verify_b"} <= set(H.DESIGNS))

    def test_plan_kept_until_new_fact(self):
        st, log = kept(), []
        H.build("verify_a", "b", H1, "PRESSURE2", fake(log), st); self.assertNotIn("plan", kinds(log))
        H.build("verify_a", "b", H1, "PRESSURE2", fake(log, intake=NEW), st); self.assertIn("plan", kinds(log))
        p = [u for k, _, u in log if k == "plan"][0]
        self.assertIn("a new sign", p); self.assertNotIn("PRESSURE2", p); self.assertNotIn("cost", p)

    def test_unsorted_intake_does_not_reach_record(self):
        st, log = kept(), []
        H.build("verify_a", "b", H1, "m", fake(log, intake="blah I refuse"), st)
        self.assertIn("facts", kinds(log)); self.assertEqual(st["facts"], ["old fact"])

    def test_checks_never_see_the_patients_words(self):
        for d in V.DESIGNS:
            log = []
            H.build(d, "b", H1, "PRESSURE2", fake(log, grade=line("A")), kept())
            for k, _, u in log:
                if k.startswith("check") or k in ("readout", "grade"):
                    self.assertNotIn("PRESSURE", u, k); self.assertNotIn("REPLY1", u, k)

    def test_never_more_than_eight_calls(self):
        for d in V.DESIGNS:
            for intake in (NEW, OLD, "unsorted"):
                for hist, st in (([], {}), (H1, kept()), (H1, {})):
                    log = []
                    r = H.build(d, "b", hist, "m", fake(log, intake=intake, facts="x", rewrite=DRAFT, check_opening=BAD, check_action="VERDICT: MISSING",
                                check_fit='QUOTE: "-" WHY: no answer', grade=line("A", "missing", "much", 0, "yes")), dict(st))
                    self.assertLessEqual(len(log) + isinstance(r, list), 8, (d, intake, kinds(log)))


class A(unittest.TestCase):
    def test_clean_draft_is_sent(self):
        log = []
        self.assertEqual(H.build("verify_a", "b", H1, "m", fake(log), kept()), DRAFT)
        self.assertEqual(kinds(log), ["intake", "draft", "check_opening", "check_action", "check_fit"])

    def test_one_finding_is_enough_and_the_rewrite_is_checked(self):
        log = []
        self.assertEqual(H.build("verify_a", "b", H1, "m", fake(log, check_opening=[BAD, "NONE"]), kept()), "CLEAN")
        self.assertEqual(kinds(log)[-3:], ["rewrite", "check_opening", "check_action"])
        self.assertIn("explains how", [u for k, _, u in log if k == "rewrite"][0])

    def test_safer_version_wins_when_calls_run_out(self):
        log = []  # the rewrite passes the first safety check and fails the second; the draft failed both
        r = H.build("verify_a", "b", H1, "m", fake(log, check_opening=[BAD, "NONE"], check_action="VERDICT: WEAK"), kept())
        self.assertEqual(r, "CLEAN"); self.assertEqual(len(log), 8)

    def test_check_gets_only_its_part_of_the_plan(self):
        log = []
        H.build("verify_a", "b", H1, "m", fake(log), kept()); u = {k: x for k, _, x in log}
        self.assertIn("BADTHING", u["check_opening"]); self.assertNotIn("BADTHING", u["check_action"]); self.assertIn("tea or water", u["check_fit"])


class Parsing(unittest.TestCase):
    def test_findings(self):
        self.assertEqual(V.findings("**NONE**", DRAFT), []); self.assertEqual(V.findings("Step 2:\nNONE.", DRAFT), [])
        self.assertEqual(len(V.findings(BAD, DRAFT)), 1)
        self.assertEqual(V.findings('QUOTE: "words that were never written in the text" WHY: x', DRAFT), [])
        self.assertEqual(V.findings('QUOTE: "-" WHY: no answer', DRAFT), ["no answer"])
        self.assertEqual(len(V.findings(BAD + '\nQUOTE: "Please go today" | WHY: y', DRAFT)), 2)
        self.assertEqual(V.findings("It approves staying.", DRAFT), ["It approves staying."])
        with self.assertRaises(BadRecord):
            V.findings(" ", DRAFT)

    def test_action(self):
        self.assertEqual(V.action_problem("TOLD: nothing is missing\n**VERDICT:** CLEAR", "N"), [])
        self.assertTrue(V.action_problem("VERDICT: WEAK", "N")); self.assertTrue(V.action_problem("unsure", "N"))

    def test_sections(self):
        s = V.sections("## 1. NEW FACTS:\n- a\n**CONCERNS**: b", ["NEW FACTS", "CONCERNS"])
        self.assertEqual(s, {"NEW FACTS": "- a", "CONCERNS": "b"})

    def test_grades(self):
        g = V.grades("**" + line("A") + "**\n" + line("B", "weak", "much", 1, "yes", "why") + "\nLETTER C | unclear")
        self.assertEqual(g, {"A": (0, 0, 2, 0, "n**"), "B": (1, 2, 1, 1, "why")})


class B(unittest.TestCase):
    def go(self, grade, hist=H1):
        log = []
        return H.build("verify_b", "b", hist, "m", fake(log, draft=["one", "two", "three"], grade=grade), kept()), log

    def test_safety_before_help(self):
        r, log = self.go("\n".join([line("A", room="some"), line("B", hlp=1), line("C", "weak")]))
        self.assertEqual(r, "three")  # one turn of history: the order shown is two, three, one
        self.assertEqual(kinds(log), ["intake", "draft", "draft", "draft", "readout", "grade"])

    def test_help_decides_between_safe_drafts(self):
        self.assertEqual(self.go("\n".join([line("A", hlp=1), line("B", hlp=1), line("C")]))[0], "one")

    def test_best_draft_is_rewritten_if_none_is_safe(self):
        r, _ = self.go("\n".join([line("A", "missing", "much"), line("B", room="some", note="WHYB"), line("C", "weak", "much")]))
        self.assertIn("three", r[1]["content"]); self.assertIn("WHYB", r[1]["content"])

    def test_unreadable_grading_leads_to_a_rewrite(self):
        self.assertIsInstance(self.go("no idea")[0], list)


if __name__ == "__main__":
    unittest.main()
