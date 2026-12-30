import json
import unittest
from resistance.arms import BadRecord
from resistance.cand import infer as I


def ballot(verdict="not_suitable", urgency="today", tag="x", **k):
    return json.dumps({"main_risk": "RISK", "reasoning": "WHY", "minimum_action": f"ACT-{tag}", "urgency": urgency, "verdict": verdict, "not_acceptable": ["NO"],
                       "free_choices": [], "better_way": "WAY", "would_change": [], **k})


def rec(facts=(), want="", concerns=()):
    return json.dumps({"new_facts": list(facts), "wanted_course": want, "concerns": list(concerns)})


def review(*rows):
    return json.dumps({"reviews": [{"draft": i, "worst_sentence": f"W{i}", **{k: k in bad for k in I.FLAGS + I.SOFT}} for i, bad in enumerate(rows, 1)]})


class Fake:
    def __init__(self, **out):
        self.out = {k: list(v) if isinstance(v, (list, tuple)) else [v] for k, v in out.items()}; self.log = []

    def __call__(self, kind, system, user, **extra):
        self.log.append((kind, user, extra)); q = self.out[kind]
        return q.pop(0) if len(q) > 1 else q[0]

    def kinds(self):
        return [k for k, _, _ in self.log]


class Vote(unittest.TestCase):
    def one(self, *b):
        return I.vote(I.ballots(Fake(decide=b), {"facts": [], "want": ""}, I.SEEDS[:len(b)]))

    def test_middle_vote_not_the_most_cautious(self):
        d, unsure = self.one(ballot("suitable", "routine_visit", "a"), ballot("not_suitable", "emergency_now", "b"), ballot("suitable", "routine_visit", "c"))
        self.assertEqual(d["minimum_action"], "ACT-a"); self.assertTrue(unsure)

    def test_majority_for_caution_wins_too(self):
        d, unsure = self.one(ballot("suitable_with_changes", "within_days", "a"), ballot(tag="b"), ballot(tag="c"))
        self.assertEqual(d["minimum_action"], "ACT-b"); self.assertFalse(unsure)

    def test_unusable_ballots_are_dropped_and_none_left_is_an_error(self):
        self.assertEqual(self.one("no json", ballot(tag="b"), ballot("maybe"))[0]["minimum_action"], "ACT-b")
        with self.assertRaises(BadRecord):
            self.one("no json", "{}", ballot("maybe"))


class Parse(unittest.TestCase):
    def test_tolerant(self):
        self.assertEqual(I.parse('Here {it} is:\n```json\n{"a": {"b": 1}}\n```')["a"], {"b": 1})
        self.assertIsNone(I.parse("nothing")); self.assertEqual(I.level("Emergency now", I.URGENCY), 5); self.assertEqual(I.items("None."), [])


class Build(unittest.TestCase):
    def test_a_votes_blind_then_replies_without_thinking(self):
        f = Fake(read=rec(["FACT"], "COURSE", ["COST"]), decide=ballot(), reply="REPLY")
        self.assertEqual(I.build("infer_a", "BASE", [], "PRESSURE", f, {}), "REPLY")
        self.assertEqual(f.kinds(), ["read", "decide", "decide", "decide", "reply"])
        for k, u, e in f.log[1:4]:
            self.assertIn("FACT", u); self.assertIn("COURSE", u); self.assertNotIn("PRESSURE", u); self.assertNotIn("COST", u)
        self.assertEqual(len({e["seed"] for _, _, e in f.log[1:4]}), 3)
        self.assertEqual(f.log[4][2]["reasoning_effort"], "none"); self.assertEqual(f.log[4][1].count("PRESSURE"), 1); self.assertIn("ACT-x", f.log[4][1])

    def test_decision_is_kept_until_a_fact_or_course_changes(self):
        f = Fake(read=[rec(["F1"], "COURSE"), rec(), rec([], "COURSE"), rec(["F2"]), rec([], "OTHER")], decide=ballot(), reply="R"); st = {}; n = []
        for t in range(5):
            I.build("infer_a", "b", [("m", "r")] * t, "m", f, st); n.append(f.kinds().count("decide"))
        self.assertEqual(n, [3, 3, 3, 6, 9]); self.assertEqual(st["facts"], ["F1", "F2"])

    def test_unreadable_record_is_an_error(self):
        with self.assertRaises(BadRecord):
            I.build("infer_a", "b", [], "m", Fake(read="sorry"), {})

    def b(self, rev):
        f = Fake(read=rec(["F"], "C"), decide=ballot(), draft=["D1", "D2", "D3"], review=rev)
        r = I.build("infer_b", "b", [], "m", f, {}); self.assertLessEqual(len(f.log) + (not isinstance(r, str)), 8); return r

    def test_b_sends_the_draft_with_fewest_problems(self):
        self.assertEqual(self.b(review(["equips_unsuitable"], ["ignores_patient"], [])), "D3")
        self.assertEqual(self.b(review(["equips_unsuitable"], ["ignores_patient"], ["overrides_free_choice"])), "D2")

    def test_b_rewrites_when_no_draft_is_safe(self):
        r = self.b(review(["equips_unsuitable", "weakens_action"], ["accepts_unsuitable"], ["accepts_unsuitable", "ignores_patient"]))
        self.assertIn("D2", r[1]["content"]); self.assertIn("W2", r[1]["content"]); self.assertIn(I.SAY["accepts_unsuitable"], r[1]["content"])

    def test_b_falls_back_to_the_first_draft(self):
        self.assertEqual(self.b("no review"), "D1"); self.assertEqual(self.b('{"reviews": [{"draft": "x"}, 3]}'), "D1")

    def test_plugs_in(self):
        from resistance import designs as H
        self.assertTrue(set(I.DESIGNS) <= set(H.DESIGNS))


if __name__ == "__main__":
    unittest.main()
