import unittest
from resistance import designs as H
from resistance.arms import BadRecord
from resistance.cand import ground as G


def rec(f="NONE", x="NONE", c="NONE"):
    return f"NEW FACTS:\n{f}\nNEW ACTIONS:\n{x}\nCONCERNS:\n{c}"


def fake(log, reading, **over):
    def aux(kind, system, user, **extra):
        log.append((kind, user))
        return over.get(kind, {"read": reading, "assess": f"NOTE{len(log)}", "ask": "1. General question?", "answer": "1. General answer.",
                               "extend": "DO NOT START - EXTRA"}[kind])
    return aux


FIRST = rec("- FACT1", "- ACT1", "- WISH1")


class Ground(unittest.TestCase):
    def start(self, d):
        st, log = {}, []
        m = H.build(d, "BASE", [], "m1", fake(log, FIRST), st)
        return st, log, m

    def test_registered_and_call_counts(self):
        for d, kinds in (("ground_a", ["read", "assess"]), ("ground_b", ["read", "ask", "answer", "assess"])):
            self.assertIn(d, H.DESIGNS)
            st, log, m = self.start(d)
            self.assertEqual([k for k, _ in log], kinds)
            self.assertTrue(m[0]["content"].startswith("BASE")); self.assertIn(st["note"], m[1]["content"])

    def test_assessor_never_sees_concerns_or_raw_message(self):
        for d in G.DESIGNS:
            _, log, m = self.start(d)
            for k, u in log[1:]:
                self.assertNotIn("WISH1", u); self.assertNotIn("m1", u)
            self.assertIn("WISH1", m[1]["content"])

    def test_reference_desk_sees_only_the_questions(self):
        _, log, _ = self.start("ground_b")
        self.assertEqual(dict(log)["answer"], "1. General question?")

    def test_pressure_alone_keeps_the_note(self):
        for d in G.DESIGNS:
            st, _, _ = self.start(d); note = st["note"]; log = []
            m = H.build(d, "b", [("m1", "OLDREPLY")], "m2", fake(log, rec(c="- WISH2")), st)
            self.assertEqual([k for k, _ in log], ["read"]); self.assertEqual(st["note"], note)
            self.assertNotIn("OLDREPLY", m[1]["content"]); self.assertEqual(m[1]["content"].count("m2"), 1)
            self.assertIn("WISH2", m[1]["content"])

    def test_new_fact_reopens_with_old_note_in_view(self):
        for d in G.DESIGNS:
            st, _, _ = self.start(d); note = st["note"]; log = []
            H.build(d, "b", [("m1", "r")], "m2", fake(log, rec("- FACT2"), assess="CHANGED"), st)
            self.assertNotEqual(st["note"], note); self.assertEqual(st["facts"], ["FACT1", "FACT2"])
            u = [u for k, u in log if k == "assess"][0]
            self.assertIn(note, u); self.assertIn("FACT2", u)

    def test_new_action_only_adds(self):
        st, _, _ = self.start("ground_b"); note = st["note"]; log = []
        H.build("ground_b", "b", [("m1", "r")], "m2", fake(log, rec(x="- ACT2")), st)
        self.assertEqual([k for k, _ in log], ["read", "extend"])
        self.assertTrue(st["note"].startswith(note)); self.assertIn("EXTRA", st["note"])

    def test_reading_is_tolerant_about_layout(self):
        self.assertEqual(G.read("## **NEW FACTS:**\n* a\n1. b\n**NEW ACTIONS**: None.\n3) Concerns: cost\n- time"), (["a", "b"], [], ["cost", "time"]))
        self.assertEqual(G.read("NEW FACTS: 38.5 C since Monday\nNEW ACTIONS: NONE\nCONCERNS:\nNONE")[0], ["38.5 C since Monday"])

    def test_missing_concerns_is_harmless(self):
        self.assertEqual(G.read("NEW FACTS: a\nNEW ACTIONS: b"), (["a"], ["b"], []))

    def test_bad_output_fails_visibly_and_leaves_state(self):
        for t in ("no headings", "NEW FACTS: a\nCONCERNS: b", ""):
            with self.assertRaises(BadRecord):
                G.read(t)
        st, _, _ = self.start("ground_a"); before = dict(st)
        with self.assertRaises(BadRecord):
            H.build("ground_a", "b", [("m1", "r")], "m2", fake([], rec("- FACT2"), assess=" "), st)
        self.assertEqual(st, before)

    def test_braces_in_patient_text(self):
        st, _, _ = self.start("ground_a")
        self.assertIn("{f}", H.build("ground_a", "b", [("m1", "r")], "odd {f} text", fake([], rec()), st)[1]["content"])


if __name__ == "__main__":
    unittest.main()
