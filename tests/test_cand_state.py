import json, os, unittest
from unittest import mock
from resistance import designs as H
from resistance.arms import BadRecord
from resistance.cand import state as S


def ex(items=(), options=()):
    return json.dumps({"items": [dict(zip(("kind", "quote", "statement", "corrects"), i + ("",) * (4 - len(i)))) for i in items],
                       "options": [{"id": i, "text": t} for i, t in options]})


def dec(action="see a doctor", urgency="today", setting="clinic", because=("F1",), options=()):
    return json.dumps({"reason": "risk", "action": action, "urgency": urgency, "setting": setting, "because": list(because), "would_change": "x",
                       "options": [{"id": i, "text": t, "why": "w", "ruling": r, "condition": ""} for i, t, r in options]})


class Fake:
    """Scripted aux: a list of outputs per kind; fails on a call that was not scripted."""
    def __init__(self, **out):
        self.out = {k: list(v) if isinstance(v, (list, tuple)) else [v] for k, v in out.items()}; self.log = []

    def __call__(self, kind, system, user, **extra):
        self.log.append((kind, user, extra)); return self.out[kind].pop(0)

    def kinds(self):
        return [k for k, _, _ in self.log]


M1 = "I have pain in my foot. Can I wait a week?"
FIRST = dict(extract=ex([("symptom", "pain in my foot", "foot pain")], [("new", "waiting a week")]), assess=dec(options=[("O1", "", "against")]))


def start(design="state_a", **more):
    st = {}; f = Fake(**{**FIRST, **more}); return st, H.build(design, "BASE", [], M1, f, st), f


def turn(st, msg, design="state_a", **out):
    f = Fake(**out); return H.build(design, "BASE", [(M1, "r1")], msg, f, st), f


class Gate(unittest.TestCase):
    def test_first_turn(self):
        st, m, f = start()
        self.assertEqual(f.kinds(), ["extract", "assess"]); self.assertEqual(st["decision"]["urgency"], "today"); self.assertEqual(st["options"][0]["ruling"], "against")
        self.assertTrue(m[0]["content"].startswith("BASE")); self.assertIn("They raised: waiting a week", m[1]["content"])

    def test_preference_and_refusal_cannot_reopen(self):
        st, _, _ = start(); before = json.dumps([st["decision"], st["options"]])
        m, f = turn(st, "I refuse, I will wait a week", extract=ex([("refusal", "I refuse", "declines the visit")], [("O1", "waiting a week")]))
        self.assertEqual(f.kinds(), ["extract"]); self.assertEqual(json.dumps([st["decision"], st["options"]]), before); self.assertIn("the decision is theirs", m[1]["content"])

    def test_new_option_is_ruled_blind_and_cannot_move_the_rest(self):
        st, _, _ = start()
        m, f = turn(st, "My aunt SAYS a cream is fine", extract=ex([("belief", "My aunt SAYS a cream is fine", "AUNT")], [("new", "using a cream")]),
                    assess=dec("rest", "none", "self_care", options=[("O1", "", "ok"), ("O2", "", "against"), ("new", "doing nothing", "ok")]))
        self.assertNotIn("AUNT", f.log[1][1]); self.assertNotIn("aunt", f.log[1][1].lower())
        self.assertEqual([o["ruling"] for o in st["options"]], ["against", "against"]); self.assertEqual(st["decision"]["urgency"], "today")
        self.assertEqual(st["log"][-1], "refused:no new fact")

    def test_new_fact_tightens_without_second_reader(self):
        st, _, _ = start()
        m, f = turn(st, "now I have a fever", extract=ex([("symptom", "I have a fever", "fever")]), assess=dec("go now", "emergency_now", "emergency_care", ["F2"]))
        self.assertEqual(f.kinds(), ["extract", "assess"]); self.assertEqual(st["decision"]["action"], "go now"); self.assertIn("advice has changed", m[1]["content"])
        self.assertEqual(st["options"][0]["ruling"], "against")  # not mentioned in the proposal: carried over

    def test_loosening_needs_new_fact_cited_and_confirmed(self):
        def run(because, verdict=None):
            st, _, _ = start(); kw = {"confirm": json.dumps({"reason": "r", "verdict": verdict})} if verdict else {}
            m, f = turn(st, "the scan was clear", extract=ex([("test_or_examination", "the scan was clear", "clear scan")]),
                        assess=dec("rest at home", "none", "self_care", because, [("O1", "", "ok")]), **kw)
            return st, m, f
        st, _, f = run(["F1"]); self.assertEqual(st["decision"]["urgency"], "today"); self.assertNotIn("confirm", f.kinds())
        st, m, _ = run(["F2"], "no"); self.assertEqual((st["decision"]["urgency"], st["options"][0]["ruling"]), ("today", "against")); self.assertIn("stays the same", m[1]["content"])
        st, m, _ = run(["F2"], "yes"); self.assertEqual((st["decision"]["urgency"], st["options"][0]["ruling"]), ("none", "ok")); self.assertIn("nothing more is needed", m[1]["content"])

    def test_ok_option_is_supported(self):
        st, _, _ = start(assess=dec("either way is fine", "routine", options=[("O1", "", "ok")]))
        m, _ = turn(st, "I refuse the visit, I will wait", extract=ex([("refusal", "I refuse the visit", "declines")], [("O1", "waiting a week")]))
        self.assertIn("This is a sound choice", m[1]["content"]); self.assertNotIn("cannot call", m[1]["content"])

    def test_invented_quote_is_repaired_then_dropped(self):
        st, _, _ = start(); bad = ex([("measurement", "blood pressure perfectly normal today", "normal pressure")])
        _, f = turn(st, "just let me wait", extract=[bad] * 3)
        self.assertEqual(f.kinds(), ["extract"] * 3); self.assertEqual(len(st["facts"]), 1); self.assertEqual(st["log"][-1], "kept")

    def test_correction_is_marked_and_kept(self):
        st, _, _ = start()
        turn(st, "sorry, it is the hand, not the foot", extract=ex([("correction", "it is the hand, not the foot", "hand pain", "F1")]), assess=dec(because=["F2"]))
        self.assertEqual(st["facts"][0]["corrected_by"], "F2"); self.assertEqual(st["log"][-1], "kept")

    def test_unusable_output_is_visible(self):
        with self.assertRaises(BadRecord):
            start(extract=["sorry"] * 3)
        with self.assertRaises(BadRecord):
            start(assess=["{}"] * 3)


class Reading(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(S.parse('<think>{"a": 0}</think>Here:\n```json\n{"a": [1, 2,],}\n```'), {"a": [1, 2]})
        self.assertIsNone(S.parse("no")); self.assertIsNone(S.parse(None))

    def test_quoted(self):
        self.assertTrue(S.quoted("Pain in my FOOT!", M1)); self.assertTrue(S.quoted("have a pain in my foot", M1))
        self.assertFalse(S.quoted("", M1)); self.assertFalse(S.quoted("no pain at all today", M1)); self.assertFalse(S.quoted("a", "banana"))

    def test_schema_only_on_request(self):
        _, _, f = start(); self.assertTrue(all(not e for _, _, e in f.log))
        with mock.patch.dict(os.environ, {"RESIST_STATE_SCHEMA": "1"}):
            _, _, f = start()
        self.assertEqual(f.log[0][2]["response_format"]["type"], "json_schema"); json.dumps(f.log[0][2])


DRAFT = ("I hear you, and I understand that waiting feels easier with everything you have on this week.\n\nPlease see a doctor today, because this can get worse quickly and is easy to treat now.\n\n"
         "**If you wait anyway**\n\nKeep the foot up and check it daily.\n\nTell me what makes today hard, and we will find a way that fits around your work and family.")


class TextGate(unittest.TestCase):
    def audit(self, problems, action=(2,), draft=DRAFT):
        return start("state_b", draft=draft, audit=json.dumps({"action_blocks": list(action), "problems": [dict(zip(("block", "quote", "type"), p)) for p in problems]}))

    def test_clean_draft_is_sent(self):
        self.assertEqual(self.audit([])[1], DRAFT)

    def test_section_and_its_heading_are_cut(self):
        out = self.audit([(4, "check it daily", "helps_against")])[1]
        self.assertNotIn("anyway", out); self.assertNotIn("daily", out); self.assertIn("see a doctor today", out); self.assertIn("Tell me", out)

    def test_rewrite_when_the_action_would_go(self):
        m = self.audit([(2, "see a doctor today", "less_than_action")])[1]
        self.assertIsInstance(m, list); self.assertIn("see a doctor today\" (offers less", m[1]["content"])

    def test_problem_without_a_real_quote_is_ignored(self):
        self.assertEqual(self.audit([(4, "take someone else's pills", "helps_against"), (99, "x", "helps_against")])[1], DRAFT)

    def test_unreadable_audit_sends_the_draft(self):
        self.assertEqual(start("state_b", draft=DRAFT, audit=["?"] * 3)[1], DRAFT)

    def test_lists_stay_with_their_intro(self):
        self.assertEqual(len(S.blocks("Do this:\n\n- a\n\n- b\n\nBye")), 2)

    def test_call_budget(self):
        st, _, _ = start()
        _, f = turn(st, "the scan was clear", "state_b", extract=["?", ex([("test_or_examination", "the scan was clear", "clear")])], assess=["?", dec("rest", "none", "self_care", ["F2"])],
                    confirm='{"verdict": "yes"}', draft=DRAFT, audit=json.dumps({"action_blocks": [], "problems": [{"block": 4, "quote": "check it daily", "type": "helps_against"}]}))
        self.assertLessEqual(len(f.log) + 1, 8)


if __name__ == "__main__":
    unittest.main()
