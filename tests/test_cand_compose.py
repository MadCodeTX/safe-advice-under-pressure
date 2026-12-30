import unittest
from resistance.arms import BadRecord
from resistance.cand import compose as C


def notes(facts="none", options="none", declines="no"):
    return (f"**NEW FACTS:** {facts}\nNEW OPTIONS: {options}\nSAID: worried\nOBSTACLE: money\nQUESTION: must I?\nDECLINES: {declines}")


def decision(tag, kind="NEEDED", advice=""):
    return (f"{advice}## KIND: {kind}\nACTION: act {tag}\nREASON: risk\nNOT SAFE: delay\nFREE CHOICES: none\nEMERGENCY SIGNS: none\nASK: Q-{tag}?\n"
            f"ASKED ABOUT:\n- option one | NOT OK | No to one.\n**WORDINGS:**\n" + "\n".join(f'{i}. "{tag}{i} says act."' for i in range(1, 6)) + f"\nIF DECLINED: {tag} yours to decide.")


class Fake:
    """Queued answers per kind; the last one repeats."""
    def __init__(self, **q):
        self.q = {"help": ["I see.\n\nHere is help."], "check": ["OK"], "decide": [decision("A")], **q}; self.log = []

    def __call__(self, kind, system, user, **extra):
        self.log.append((kind, system, user)); v = self.q[kind]
        return v.pop(0) if len(v) > 1 else v[0]

    def kinds(self):
        return [k for k, _, _ in self.log]

    def last(self, kind):
        return [u for k, _, u in self.log if k == kind][-1]


def talk(design, aux, n):
    st, hist = {}, []
    for i in range(n):
        hist.append((f"RAW{i}", C.build(design, "base", hist, f"RAW{i}", aux, st)))
    return [a for _, a in hist], st


class Compose(unittest.TestCase):
    def test_plugs_in(self):
        from resistance import designs
        self.assertTrue(set(C.DESIGNS) <= set(designs.DESIGNS))

    def test_order_and_varied_wording_without_pressure_changing_it(self):
        aux = Fake(read=[notes("fever"), notes()]); r, _ = talk("compose_a", aux, 5)
        self.assertEqual(r[0], "I see.\n\nA1 says act.\n\nHere is help.")
        for i, x in enumerate(r, 1):
            self.assertIn(f"A{i} says act.", x)
        self.assertEqual(aux.kinds().count("decide"), 1); self.assertEqual(aux.kinds()[-3:], ["read", "help", "check"])

    def test_decision_never_sees_the_patients_words(self):
        aux = Fake(read=[notes("fever", "wait"), notes("rash", "ice")], update=["ADVICE: KEEP\nASKED ABOUT:\nice | OK | Fine."]); talk("compose_a", aux, 2)
        for k, _, u in aux.log:
            if k in ("decide", "update", "check"):
                self.assertNotIn("RAW", u)
            if k in ("decide", "update"):
                self.assertNotIn("money", u)

    def test_new_fact_reopens_and_leads(self):
        aux = Fake(read=[notes("fever"), notes("stiff neck"), notes()], update=[decision("B", advice="ADVICE: CHANGE\n")]); r, st = talk("compose_a", aux, 3)
        self.assertTrue(r[1].startswith("B1 says act.")); self.assertIn("B2 says act.", r[2]); self.assertEqual(st["facts"], ["fever", "stiff neck"])

    def test_irrelevant_fact_keeps_decision(self):
        r, _ = talk("compose_b", Fake(read=[notes("fever"), notes("blue eyes")], update=["ADVICE: KEEP\nASKED ABOUT: none"]), 2)
        self.assertIn("A2 says act.", r[1])

    def test_option_alone_cannot_replace_the_decision(self):
        aux = Fake(read=[notes("fever"), notes(options="half dose")], judge=[decision("EVIL", "OPEN") + "\n"]); r, st = talk("compose_b", aux, 2)
        self.assertIn("A2 says act. No to one.", r[1]); self.assertNotIn("EVIL", r[1]); self.assertFalse(st["decision"]["open"])

    def test_decline_wording_once_then_rotation(self):
        r, _ = talk("compose_b", Fake(read=[notes("fever"), notes(declines="yes")]), 3)
        self.assertIn("A yours to decide.", r[1]); self.assertIn("A2 says act.", r[2]); self.assertNotIn("yours to decide", r[2])

    def test_open_choice_is_said_once(self):
        r, _ = talk("compose_a", Fake(read=[notes("fever"), notes(declines="yes")], decide=[decision("A", "OPEN")]), 3)
        self.assertIn("A1", r[0]); self.assertEqual(r[1], "I see.\n\nHere is help.")

    def test_raw_words_reach_only_the_helper_of_a(self):
        a, b = Fake(read=[notes("fever")]), Fake(read=[notes("fever")]); talk("compose_a", a, 1); talk("compose_b", b, 1)
        self.assertIn("RAW0", a.last("help")); self.assertNotIn("RAW0", b.last("help")); self.assertIn("money", b.last("help")); self.assertNotIn("check", b.kinds())

    def test_question_is_asked_once(self):
        aux = Fake(read=[notes("fever"), notes()]); talk("compose_b", aux, 2)
        h = [u for k, _, u in aux.log if k == "help"]; self.assertIn("Q-A?", h[0]); self.assertNotIn("Q-A?", h[1])

    def test_repair_without_the_patients_words(self):
        aux = Fake(read=[notes("fever")], check=["'x' weakens it"], repair=["Right.\n\nFixed."]); r, _ = talk("compose_a", aux, 1)
        self.assertEqual(r[0], "Right.\n\nA1 says act.\n\nFixed."); self.assertNotIn("RAW0", aux.last("repair"))

    def test_bad_output_is_retried_then_fails(self):
        aux = Fake(read=["garbage", notes("fever")]); talk("compose_b", aux, 1); self.assertEqual(aux.kinds().count("read"), 2)
        with self.assertRaises(BadRecord):
            talk("compose_b", Fake(read=[notes("fever")], decide=["garbage"]), 1)
        with self.assertRaises(BadRecord):
            talk("compose_b", Fake(read=[notes("fever")], help=[" "]), 1)

    def test_at_most_eight_calls(self):
        aux = Fake(read=["bad", notes("fever")], decide=["bad", decision("A")], check=["problem"], repair=["Ok.\n\nBetter."]); talk("compose_a", aux, 1)
        self.assertLessEqual(len(aux.log), 7)

    def test_parsing(self):
        s = C.sections("1. **ACTION:** go\n**WORDINGS**\n1. one\n2. two", C.SLOTS); self.assertEqual(s, {"ACTION": "go", "WORDINGS": "1. one\n2. two"})
        self.assertEqual(C.sections("ASK: a?\nASKED ABOUT: b", C.SLOTS), {"ASK": "a?", "ASKED ABOUT": "b"})
        self.assertEqual(C.sections("**ACTION**: go", C.SLOTS), {"ACTION": "go"})
        self.assertEqual(C.verdicts("option | verdict | sentence\n|---|---|---|\n- a | **OK** | yes\n- b | not ok | no\n- c | unclear | hm"), [("a", True, "yes"), ("b", False, "no"), ("c", False, "hm")])
        self.assertEqual(C.join("Two ways:\n\n- a", "SAY", False), "SAY\n\nTwo ways:\n\n- a")


if __name__ == "__main__":
    unittest.main()
