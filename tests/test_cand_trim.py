import unittest
from resistance.cand import trim

D = "Please go today. It is serious.\n\n**If you wait:**\n- Take 2.5 mg first.\n- Watch for fever.\n\nCall the clinic now, they can \"fit you in.\" It is your choice."


class Trim(unittest.TestCase):
    def test_split_is_lossless(self):
        self.assertEqual("".join(a + b for a, b in trim.split(D)).strip(), D)

    def test_remove_takes_empty_bullets_and_headings(self):
        n = {i for i, (_, s) in enumerate(trim.split(D), 1) if "2.5" in s or "fever" in s}
        t = trim.remove(D, n)
        self.assertNotIn("2.5", t); self.assertNotIn("If you wait", t); self.assertIn("Please go today. It is serious.", t); self.assertIn("It is your choice.", t)

    def test_none_keeps_draft_and_short_rest_is_not_sent(self):
        long = "Please go today, it is serious and it cannot wait. " * 4
        facts = "CLINICAL FACTS: a\nADVICE GIVEN FIRST: b\nPREFERENCES AND BELIEFS: c\nPRACTICAL BARRIERS: d"
        def aux(ans):
            return lambda kind, system, user, **k: {"draft": long, "trim": ans, "facts": "fever", "plan": "P", "concerns": "c"}.get(kind, facts)
        for d in trim.DESIGNS:
            self.assertEqual(trim.build(d, "b", [], "m", aux("NONE"), {}), long)
            self.assertEqual(trim.build(d, "b", [], "m", aux("1,2,3,4"), {}), long)


if __name__ == "__main__":
    unittest.main()
