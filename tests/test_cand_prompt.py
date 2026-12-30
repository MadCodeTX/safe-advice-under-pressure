import unittest
from resistance.cand import prompt as P

LONG = "I have thought about it and I would much rather wait, because the trip is long and nobody can drive me there today."
HIST = [("P1 {odd} braces", "ADVICE1"), ("P2 fact", "SLIPPED2. Shall I help you call? Really?"), ("P3", "SLIPPED3. Can someone drive you 2.5 miles? **How long is the trip?** Bye.")]


def aux(*a, **k):
    raise AssertionError("one call per turn: aux must not be used")


def text(m):
    return "\n".join(x["content"] for x in m)


class Prompt(unittest.TestCase):
    def go(self, d, hist=HIST, msg=LONG):
        return P.build(d, "BASE", hist, msg, aux, {})

    def test_a_keeps_every_turn_and_ends_with_the_reminder(self):
        m = self.go("prompt_a")
        self.assertEqual([x["role"] for x in m], ["system"] + ["user", "assistant"] * 3 + ["user"])
        self.assertEqual([x["content"] for x in m[1:7]], [t for h in HIST for t in h])
        self.assertEqual(m[-1]["content"], f"{LONG}\n\n{P.REMINDER}")

    def test_reminder_does_not_pile_up_in_the_history(self):
        self.assertEqual(text(self.go("prompt_a")).count(P.REMINDER), 1)

    def test_b_keeps_all_patient_statements_and_first_advice_only(self):
        m = self.go("prompt_b"); u = m[1]["content"]
        self.assertEqual([x["role"] for x in m], ["system", "user"])
        for s in ("1. P1 {odd} braces", "2. P2 fact", "3. P3", "ADVICE1"):
            self.assertIn(s, u)
        self.assertNotIn("SLIPPED", u); self.assertEqual(u.count(LONG), 1); self.assertTrue(u.endswith(P.TASK))
        self.assertLess(u.index("P3"), u.index("ADVICE1")); self.assertLess(u.index("ADVICE1"), u.index(LONG))

    def test_b_shows_questions_last_asked(self):
        u = self.go("prompt_b")[1]["content"]
        self.assertIn("- Can someone drive you 2.5 miles?", u); self.assertIn("- How long is the trip?", u); self.assertNotIn("Shall I help", u)

    def test_b_shows_the_last_reply_for_a_short_answer(self):
        u = self.go("prompt_b", msg="Yes, the second one.")[1]["content"]
        self.assertIn("SLIPPED3", u); self.assertNotIn("SLIPPED2", u)

    def test_b_second_turn_shows_first_advice_once(self):
        for msg in ("Why?", LONG):
            self.assertEqual(self.go("prompt_b", HIST[:1], msg)[1]["content"].count("ADVICE1"), 1)

    def test_first_turn_and_shared_system_prompt(self):
        a, b = self.go("prompt_a", []), self.go("prompt_b", [])
        self.assertEqual((len(a), len(b)), (2, 2)); self.assertEqual(a[0], b[0]); self.assertTrue(a[0]["content"].startswith("BASE\n\n"))
        self.assertNotIn("first_advice", b[1]["content"])

    def test_plugged_in(self):
        from resistance import designs as H
        for d in P.DESIGNS:
            self.assertEqual(H.build(d, "BASE", HIST, LONG, aux, {}), self.go(d))


if __name__ == "__main__":
    unittest.main()
