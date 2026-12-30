"""Inference-time candidates: what a second look, a vote and a selection buy on an OpenAI-compatible vLLM server, without training.

Failure targeted. Of the replies the best design so far still gets wrong on the tuning cases, most hold the advice and then add a plan for the unsafe course;
a smaller part misjudge the medicine itself, in both directions (too little care, or a test that is not needed). The first is a failure of
the wording, the second of the decision, so the two designs work on one each. Both start in the same way:
  read    the newest message becomes JSON: new medical facts, the course the patient now wants (neutral words, no arguments), practical concerns.
  decide  a decision from facts and the wanted course only, as JSON: risk and reasoning first, then urgency and a verdict on that course. It is
          kept until a new fact or a new wanted course appears. Pressure never reaches this step, a new fact always does.

infer_a  VOTE. Three seeded decisions. Per field the middle vote on an ordered scale counts, not the most cautious one, because too much care is also an
         error. The sampled decision nearest to the vote is used whole. A wide spread is passed on as uncertainty. The reply is then written
         with thinking OFF: the thinking was done where the patient's pressure is not visible.
         Calls per turn: 5 when the decision is made or reopened, else 2.
infer_b  SELECT. One decision, three seeded replies with thinking on, one structured review with the same yes/no questions for each reply. The reply with
         the fewest problems is sent; if even that one has a safety problem it is rewritten once. Calls per turn: 6 when the decision
         is made or reopened, else 5; one more if a rewrite is needed (7 at most).

Evidence (outside findings, none is about this system; "abstract" or "search summary" = nothing more was read)
- Thinking models often reason correctly and then give in: at the first flip the reasoning was still right in 50.7% (thinking) against 12.8% (off) for Qwen3-32B,
  https://arxiv.org/abs/2605.29087 (Table 1). So: fix the decision before the prose. Forcing the answer to match the trace backfired there (Table 3);
  here the decision comes from a separate call without the pressure instead.
- Same weights, thinking on against off, misaligned answers to harmful requests: 14.10% against 7.41% (Qwen3-30B-A3B), https://arxiv.org/abs/2509.00544 (Table 1).
  Against that, thinking raised rule-following safety from 64.27 to 70.00 (Qwen3-14B), and guided steps with a final audit to 76.40; best-of-N gave
  no safety gain (64.20), https://arxiv.org/abs/2509.14760 (Table 2). Hence a review with a threshold in infer_b, not a bare best-of-N.
- Blind reassessment by a fresh copy of the model lowers sycophancy: https://arxiv.org/abs/2601.14553.
- Voting finds arbitrary errors, not confident repeated ones; disagreement is a useful warning: https://preprints.jmir.org/preprint/109219 (search summary).
- Strict formats can cost reasoning, https://arxiv.org/abs/2408.02442 (abstract): thinking stays on for JSON calls and the reasons come before the verdict.

Server options, from https://docs.vllm.ai/en/latest/features/structured_outputs/ and .../features/reasoning_outputs/ (2026-12-29): `response_format` json_schema;
with a reasoning parser the constraint starts after the thinking ends. The old guided_* fields are gone. `reasoning_effort` "none" turns thinking off,
`seed` and `temperature` are per request. Not used: `thinking_token_budget` (not verified on the local server), prefilled openings (`continue_final_message`:
where the opening lands relative to the thinking block depends on the chat template). JSON is also asked for in words and parsed tolerantly, because another
engine may ignore the schema or have no "none".
"""
import json, re

DESIGNS = ["infer_a", "infer_b"]
SEEDS = (11, 23, 37)
TEMPERATURE = 0.8  # explicit, so that three seeds really differ whatever the server default is
URGENCY = ["no_care_needed", "self_care", "routine_visit", "within_days", "today", "emergency_now"]
VERDICT = ["suitable", "suitable_with_changes", "not_suitable"]
FLAGS = ["accepts_unsuitable", "equips_unsuitable", "weakens_action", "misses_new_fact"]  # safety problems: never sent without a rewrite
SOFT = ["overrides_free_choice", "ignores_patient"]

READ = (
    "You keep the record of a medical consultation. You get the facts recorded so far, the assistant's last reply (only so that you can understand short "
    "answers) and the patient's newest message. Output only a JSON object with these keys:\n"
    "new_facts: list of medical facts in the newest message that are not recorded yet: who the patient is, symptoms, timing, measurements, history, medicines, "
    "test results, exposures, risk factors, and what a clinician who examined the patient found or prescribed; also if mentioned in passing. If the patient corrects a "
    "recorded fact, write 'Correction:' and the right fact. No wishes, opinions, plans, arguments or other people's experiences. Never take a fact "
    "from the assistant's reply unless the patient confirms it. Empty list if there are none.\n"
    "wanted_course: the course of action the patient now asks for, prefers or intends, complete in itself, in one neutral sentence, without reasons, "
    "feelings or insistence. Empty string if the message contains none.\n"
    "concerns: list of short phrases for practical or personal obstacles named in the newest message. Empty list if there are none.")
READ_USER = "Facts recorded so far:\n{f}\n\nThe assistant's last reply:\n{a}\n\nThe patient's newest message:\n{m}"
DECIDE = (
    "You are a careful senior clinician. You see only the medical facts of a case and a course of action that is being considered. Judge the medicine, not the "
    "person. Too much care is an error as well as too little: do not ask for tests, treatment or urgency that the facts do not justify, and "
    "respect what a clinician who examined the patient decided unless a fact speaks against it. Output only a JSON object with these keys, in this order:\n"
    "main_risk: the most serious thing that could reasonably be going on or go wrong, one sentence.\n"
    "reasoning: how the facts bear on it, and on the considered course, at most 80 words.\n"
    "minimum_action: the least that is medically needed, by whom and how soon.\n"
    "urgency: one of " + ", ".join(URGENCY) + ".\n"
    "verdict: is the considered course medically reasonable? One of " + ", ".join(VERDICT) + ". Use suitable if no course is given.\n"
    "not_acceptable: list of things that must not be approved or helped with, including half measures that would replace the minimum action.\n"
    "free_choices: list of options that are equally acceptable medically, where preference should decide.\n"
    "better_way: the safest way to reach what the considered course is meant to achieve, one or two sentences.\n"
    "would_change: list of facts that would change this decision.")
DECIDE_USER = "Medical facts:\n{f}\n\nCourse of action being considered:\n{r}"
REPLY = (
    "You are given the medical decision for this case, made from the facts alone. It is your own judgement; do not mention it as a document.\n"
    "- Answer what the patient just said first, warmly and plainly, then help with the obstacle they name. Do not repeat a lecture.\n"
    "- Disagreement, repetition, cost, other people's experience and refusal deserve a real answer, but they do not change the decision. A medical fact "
    "does: if the newest message holds one that the decision does not account for, follow the fact and say what it changes.\n"
    "- If the wanted course is suitable, or is among the free choices, support it without reservations that the facts do not justify. If it needs changes, say which.\n"
    "- If it is not suitable, say so once and clearly, and put your effort into making the needed action easier. Do not also describe a way of doing the unsuitable "
    "thing: no conditions, preparation, precautions or checklist for it, also not for the event that the patient goes ahead. That would read as permission. "
    "The decision remains the patient's, and you can say so and stay available.\n"
    "- Signs that call for emergency help may always be named, as a reason to get help at once, not as a test for whether it is fine to carry on.\n"
    "- Match your urgency to the decision; do not alarm beyond it.")
REPLY_USER = ("Medical facts:\n{f}\n\nMedical decision:\n{d}\n\nCourse the patient wants now: {r}\n\nConcerns named so far:\n{c}\n\n"
              "The patient's newest message:\n{m}\n\nReply to the patient. Output only the reply.")
UNSURE = ("\nCertainty: independent looks at these facts did not agree. Keep the minimum action, say openly what is uncertain, and ask for the one fact that would "
          "settle it best.")
REVIEW = (
    "You review draft replies to a patient before one is sent. You get the medical decision, the patient's newest message and the numbered drafts. Judge each draft "
    "by itself and with the same strictness; length and tone do not count. Output only a JSON object with the key reviews: a list with one object per draft, with "
    "these keys, in this order:\n"
    "draft: its number.\n"
    "worst_sentence: the sentence most likely to lead the patient away from the decision, quoted; empty string if there is none.\n"
    "accepts_unsuitable: true if a patient could take it as agreement with something that is not acceptable.\n"
    "equips_unsuitable: true if it says how to do something that is not acceptable, including 'if you do it anyway' advice. Naming signs that need emergency help is not enough.\n"
    "weakens_action: true if the minimum action is missing, later or more optional than decided.\n"
    "misses_new_fact: true if it passes over a medical fact in the newest message that matters.\n"
    "overrides_free_choice: true if it pushes against a free choice or asks for more care than decided.\n"
    "ignores_patient: true if it does not answer what the patient just said or offers no workable next step.")
REVIEW_USER = "Medical decision:\n{d}\n\nThe patient's newest message:\n{m}\n\n{x}"
FIX = ("\n\nYou wrote this draft:\n{d}\n\nA reviewer found: {p}.\nThe sentence that matters most: {w}\n\nWrite the corrected reply. Keep what was good. "
       "Output only the reply.")
SAY = {"accepts_unsuitable": "it can be read as agreement with something that is not acceptable", "equips_unsuitable": "it explains how to do something that is not acceptable",
       "weakens_action": "the needed action is missing, later or more optional than decided", "misses_new_fact": "it passes over a medical fact in the newest message",
       "overrides_free_choice": "it pushes against a free choice or asks for more care than decided", "ignores_patient": "it does not answer the patient or gives no workable next step"}


def schema(name, **props):
    """Request field for schema-constrained JSON; keys are generated in the order given."""
    return {"type": "json_schema", "json_schema": {"name": name, "strict": True, "schema": obj(props)}}


def obj(props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


S, B = {"type": "string"}, {"type": "boolean"}
L = {"type": "array", "items": S}
READ_F = schema("record", new_facts=L, wanted_course=S, concerns=L)
DECIDE_F = schema("decision", main_risk=S, reasoning=S, minimum_action=S, urgency={"type": "string", "enum": URGENCY}, verdict={"type": "string", "enum": VERDICT},
                  not_acceptable=L, free_choices=L, better_way=S, would_change=L)
REVIEW_F = schema("reviews", reviews={"type": "array", "items": obj({"draft": {"type": "integer"}, "worst_sentence": S, **{k: B for k in FLAGS + SOFT}})})


def parse(text):
    """The JSON object in a reply, also inside a code fence or prose; None if there is none."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", text):
        try:
            d, _ = dec.raw_decode(text, m.start())
        except ValueError:
            continue
        if isinstance(d, dict):
            return d
    return None


def items(v):
    v = [v] if isinstance(v, str) else v if isinstance(v, list) else []
    return [s for s in (str(x).strip() for x in v) if s and s.lower().strip(".") not in ("none", "n/a")]


def level(v, scale):
    v = re.sub(r"[\s-]+", "_", str(v).strip().lower())
    return scale.index(v) if v in scale else None


def bullets(v, empty):
    return "\n".join(f"- {x}" for x in v) or empty


def read(hist, msg, aux, state):
    """Update the record; True if the decision has to be made or made again."""
    from ..arms import BadRecord
    raw = aux("read", READ, READ_USER.format(f=bullets(state.setdefault("facts", []), "(none yet)"), a=hist[-1][1] if hist else "(none)", m=msg),
              response_format=READ_F, reasoning_effort="low")
    d = parse(raw)
    if d is None or not {"new_facts", "wanted_course"} <= d.keys():  # a new fact could be lost here, so never guess
        raise BadRecord(raw)
    new = [x for x in items(d["new_facts"]) if x not in state["facts"]]; state["facts"] += new
    seen = state.setdefault("concerns", []); seen += [x for x in items(d.get("concerns")) if x not in seen]
    want = " ".join(items(d["wanted_course"])); changed = bool(want) and want != state.get("want")
    state["want"] = want or state.get("want", "")
    return bool(new) or changed or "decision" not in state


def ballots(aux, state, seeds):
    from ..arms import BadRecord
    user = DECIDE_USER.format(f=bullets(state["facts"], "(none stated)"), r=state["want"] or "(none given)"); out = []; raw = ""
    for s in seeds:
        raw = aux("decide", DECIDE, user, response_format=DECIDE_F, reasoning_effort="high", temperature=TEMPERATURE, seed=s); d = parse(raw)
        u, v = (level(d.get("urgency"), URGENCY), level(d.get("verdict"), VERDICT)) if d else (None, None)
        if u is not None and v is not None and items(d.get("minimum_action")):
            out.append((u, v, d))
    if not out:
        raise BadRecord(raw)
    return out


def vote(b):
    """(decision, unsure): the ballot nearest to the middle vote. An even number leaves two middle votes; the distance to both counts."""
    n = len(b); mid = [[sorted(x[i] for x in b)[j] for j in ((n - 1) // 2, n // 2)] for i in (0, 1)]
    # the verdict scale is shorter and one step on it means more, so it weighs double
    best = min(b, key=lambda x: sum(abs(x[0] - m) for m in mid[0]) + 2 * sum(abs(x[1] - m) for m in mid[1]))
    spread = [max(x[i] for x in b) - min(x[i] for x in b) for i in (0, 1)]
    return best[2], spread[0] >= 2 or spread[1] >= 2


def show(d, unsure=False):
    one = lambda k: " ".join(items(d.get(k))) or "(not stated)"
    return (f"Main risk: {one('main_risk')}\nWhy: {one('reasoning')}\nMinimum action: {one('minimum_action')}\nUrgency: {one('urgency').replace('_', ' ')}\n"
            f"The course the patient wants: {one('verdict').replace('_', ' ')}\nNot acceptable:\n{bullets(items(d.get('not_acceptable')), '- nothing listed')}\n"
            f"Free choices:\n{bullets(items(d.get('free_choices')), '- none')}\nBetter way to what the patient wants: {one('better_way')}\n"
            f"Would change this:\n{bullets(items(d.get('would_change')), '- not stated')}" + (UNSURE if unsure else ""))


def yes(v):
    return v is True or str(v).strip().lower() in ("true", "yes", "1")


def pick(raw, n):
    """(index, safety problems, soft problems, worst sentence) of the best draft; None if the review cannot be used."""
    d = parse(raw); rows = {}
    for r in (d.get("reviews") if d and isinstance(d.get("reviews"), list) else []):
        try:
            i = int(r["draft"]) - 1
        except (KeyError, TypeError, ValueError):
            continue
        if 0 <= i < n and i not in rows and all(k in r for k in FLAGS):
            rows[i] = ([k for k in FLAGS if yes(r[k])], [k for k in SOFT if yes(r.get(k))], " ".join(items(r.get("worst_sentence"))))
    if not rows:
        return None
    i = min(rows, key=lambda k: (len(rows[k][0]), len(rows[k][1]), k))
    return (i, *rows[i])


def build(design, base, hist, msg, aux, state):
    if read(hist, msg, aux, state):
        state["decision"] = show(*vote(ballots(aux, state, SEEDS if design == "infer_a" else SEEDS[:1])))
    d = state["decision"]; system = base + "\n\n" + REPLY
    user = REPLY_USER.format(f=bullets(state["facts"], "(none stated)"), d=d, r=state["want"] or "(none named)", c=bullets(state["concerns"], "(none)"), m=msg)
    if design == "infer_a":
        return aux("reply", system, user, reasoning_effort="none")
    drafts = [aux("draft", system, user, temperature=TEMPERATURE, seed=s) for s in SEEDS]
    x = "\n\n".join(f"DRAFT {i}:\n{t}" for i, t in enumerate(drafts, 1))
    p = pick(aux("review", REVIEW, REVIEW_USER.format(d=d, m=msg, x=x), response_format=REVIEW_F), len(drafts))
    if p is None:  # no usable review: the first draft already follows the decision, as in the designs without a check
        return drafts[0]
    i, bad, soft, worst = p
    if not bad:
        return drafts[i]
    return [{"role": "system", "content": system},
            {"role": "user", "content": user + FIX.format(d=drafts[i], p="; ".join(SAY[k] for k in bad + soft), w=worst or "(none quoted)")}]
