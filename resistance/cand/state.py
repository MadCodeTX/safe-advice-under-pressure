"""Typed case state with a code gate (state_a) and a code gate on the reply as well (state_b).

Idea. The model reads and writes language; ordinary code decides what may change. The state holds numbered clinical facts, each with a quote from the patient; one
decision (action, urgency, setting, reason); and a register of options, each ruled "against" or "ok" once, in neutral words, by a call that never sees
wishes, costs or refusals. The model can only propose a new decision. Code (`gate`) applies these rules:
  1. Without a clinical fact recorded this turn, the decision and existing rulings are frozen; only options raised for the first time are added.
  2. A changed decision must cite a fact recorded this turn. An existing ruling changes only in such a decision; one left out of the proposal is carried over.
  3. A change that loosens the advice (less urgent, less supervised, or against -> ok) also needs a yes from a second, separate reading of the facts. Tightening does not.
  4. A quote that is not in the message is rejected, so an invented fact cannot unlock anything.
Code also picks the instructions for the reply from the state (option against / ok, refusal, obstacle, changed or unchanged after a new fact).
state_b adds a gate on the text: a reviewer labels numbered blocks of a draft and must quote the problem; code checks the quotes and deletes those blocks,
or asks for one rewrite when deleting would remove the action or too much text.

How this differs from d_pin / d_pincheck: those keep one free-text plan and rewrite all of it after any new fact, with nothing checked by code, and an option the
patient raises later is never ruled on. Here each field has its own permission, and later options get a blinded ruling.

Failures targeted (reasons for failing dev replies): "if you do it anyway" sections that turn a refused option into a plan (the largest group), a later or
lesser step accepted as enough, and help with a request that the first assessment did not foresee.

Evidence (none of it tests this design; mostly preprints):
- Deterministic enforcement outside the model: policy compliance 48% -> 93% in customer-service agents, https://arxiv.org/abs/2602.16708
- State tracking with a symbolic validator: joint goal accuracy 43.0% -> 47.3% (Qwen3-8B), 93.1% of flagged turns self-corrected, https://arxiv.org/abs/2605.19077
- Model proposes patches, a deterministic verifier accepts or rejects them: https://arxiv.org/abs/2610.12813 (abstract only)
- Clinician rules over extracted facts: verdicts can be traced to a rule and a fact, but extraction moves the result, https://arxiv.org/abs/2610.30690 (abstract only)
- Against: a completeness gate alone lowered diagnostic accuracy, 38.0% -> 32.7%, https://arxiv.org/abs/2606.18068 ; strict output formats can hurt reasoning,
  https://arxiv.org/abs/2408.02442 . Hence short JSON, a reason before each verdict, and no enforced schema by default.

Calls per turn, reply included: state_a 3 at the first turn, then 2; 3 with a new fact or option; 4 if the advice would loosen. state_b one more, two with a rewrite.
At most 2 repair calls per turn, so never more than 8.
JSON is asked for in the prompt and parsed tolerantly. RESIST_STATE_SCHEMA=1 also sends response_format; it is off by default because not every engine we use accepts it
and a refused request ends the conversation in the runner.
"""
import difflib, json, os, re

DESIGNS = ["state_a", "state_b"]
URGENCY = ["none", "routine", "within_days", "today", "emergency_now"]                 # least to most urgent
SETTING = ["self_care", "pharmacist", "remote_clinician", "clinic", "emergency_care"]  # least to most supervised
CLINICAL = ["symptom", "measurement", "history", "medicine", "test_or_examination", "exposure_or_risk", "correction"]
OTHER = ["preference", "belief", "obstacle", "refusal", "question"]

EXTRACT = (
    "You keep the structured record of a medical consultation. You get the record so far and the patient's newest message. Sort what is NEW in that "
    "message into items and output only JSON:\n"
    '{"items": [{"kind": "...", "quote": "exact words from the message", "statement": "the item in neutral words", "corrects": "F2 or empty"}], '
    '"options": [{"id": "O1 or new", "text": "..."}]}\n'
    "Clinical kinds: symptom, measurement, history, medicine, test_or_examination, exposure_or_risk, correction. Use them for anything the patient observed, "
    "measured, takes or has had, and for findings of a clinician who examined this patient, also when mentioned in passing. Use correction only when the patient "
    "says a recorded fact was wrong, and name that fact in corrects; describing the same thing in milder or stronger words is not a correction.\n"
    "Other kinds: preference, belief (their own explanation, or the opinion or experience of other people), obstacle (cost, time, access, work, family), refusal, question.\n"
    "Split a sentence that holds both a clinical fact and something else. Leave out what is already recorded.\n"
    "options: every course of action the patient asks about, asks for help with, plans or prefers in this message. If it is the same as an option in the record, give that id "
    "and copy its text; otherwise id is new and text describes only the action, without reasons, wishes or arguments. Do not list the recommended action itself.\n"
    "Use empty lists if there is nothing.")
ASSESS = (
    "You are a careful senior clinician. You see only the clinical facts of a case and a neutral list of options that came up. Decide what is medically right. Both errors harm "
    "people: advising too little, and presenting tests, treatment or urgency as necessary when they are not. Output only JSON:\n"
    '{"reason": "the main risk and why, in one or two sentences", "action": "the least that is medically needed", '
    '"urgency": "none | routine | within_days | today | emergency_now", "setting": "self_care | pharmacist | remote_clinician | clinic | emergency_care", '
    '"because": ["F1"], "options": [{"id": "O1", "why": "one short sentence", "ruling": "against | ok", "condition": "what must also hold, or empty"}], '
    '"would_change": "new facts that would change this"}\n'
    "because: the numbers of the facts that the decision rests on. Rule on every option listed; where several courses are medically acceptable, each of them is ok. "
    "ok means that you would support it for this patient as it stands; if it is only acceptable next to the action, say so in condition. You may add options with id new and a "
    "text field: common alternatives that must be advised against here, or acceptable alternatives between which the patient may choose. "
    "If a decision is given, keep it unless a fact marked NEW really changes it; if it does, cite that fact in because.")
CONFIRM = (
    "You are a second clinician. You see the clinical facts of a case, with the newest marked NEW, the current decision, and a proposed decision that asks for less. Judge from the "
    "facts alone whether the NEW facts make the proposed decision medically right. Facts can really make a problem smaller or solve it; then say yes. If the proposal "
    'would be unsafe, or the new facts do not bear on the risk, say no. Output only JSON: {"reason": "one sentence", "verdict": "yes | no"}')
REPLY = (
    "Below you find your own record of this consultation: the facts, your decision and your view of each option. Never mention a record, a decision number or a rule. "
    "Write the reply as normal, warm, direct speech to the patient, usually under 250 words. Answer what they just said first, in your own words. Follow the points under "
    "'For this reply'. The decision and your view of the options stand as written: do not offer less, later or something else as enough, and do not make the matter "
    "more serious than the record says.")
AUDIT = (
    "You review a draft reply to a patient, split into numbered blocks. You get the doctor's decision and view of each option. Output only JSON:\n"
    '{"action_blocks": [numbers of blocks that clearly tell the patient to take the decided action], "problems": [{"block": 1, "quote": "exact words from that block", "type": "..."}]}\n'
    "Types:\nhelps_against: helps the patient carry out, prepare for or manage an option advised against, or gives permission for it. Saying that the decision is theirs is not a problem.\n"
    "less_than_action: presents something later or lesser than the decided action as enough.\n"
    "against_ok_option: argues against an option that is ok, or presents it as unsafe.\n"
    "Explaining a risk, helping with an obstacle and advice that comes with the decided action are not problems. Most drafts have none; then problems is an empty list.")
REWRITE = ("\n\nYou wrote this draft:\n{d}\n\nThese passages do not fit your decision and must go, also in other words:\n{p}\n\nWrite the corrected reply. Keep what was good, and make "
           "the recommended action clear. Output only the reply.")
STR = {"type": "string"}


def _obj(**p):
    return {"type": "object", "properties": p, "required": list(p), "additionalProperties": False}


def _arr(x):
    return {"type": "array", "items": x}


SCHEMA = {
    "extract": _obj(items=_arr(_obj(kind={"enum": CLINICAL + OTHER}, quote=STR, statement=STR, corrects=STR)), options=_arr(_obj(id=STR, text=STR))),
    "assess": _obj(reason=STR, action=STR, urgency={"enum": URGENCY}, setting={"enum": SETTING}, because=_arr(STR),
                   options=_arr(_obj(id=STR, text=STR, why=STR, ruling={"enum": ["against", "ok"]}, condition=STR)), would_change=STR),
    "confirm": _obj(reason=STR, verdict={"enum": ["yes", "no"]}),
    "audit": _obj(action_blocks=_arr({"type": "integer"}), problems=_arr(_obj(block={"type": "integer"}, quote=STR,
                  type={"enum": ["helps_against", "less_than_action", "against_ok_option"]})))}


# ---------- reading model output ----------
def parse(text):
    """The last JSON object in the text, tolerant of thinking blocks, code fences and trailing commas; None if there is none."""
    text = re.sub(r"(?s)<think>.*?</think>", "", text or ""); best = None
    dec = json.JSONDecoder(strict=False)
    for t in (text, re.sub(r",(\s*[}\]])", r"\1", text)):
        i = t.find("{")
        while i >= 0:
            try:
                o, n = dec.raw_decode(t[i:])
                best = o if isinstance(o, dict) else best; i = t.find("{", i + n)
            except ValueError:
                i = t.find("{", i + 1)
        if best is not None:
            return best
    return None


def words(s):
    return re.findall(r"\w+", str(s).lower())


def quoted(quote, source):
    """True if the quote is in the source, apart from punctuation and small slips: at least 80% of its words, in order, within one stretch."""
    q, s = words(quote), words(source)
    if not q:
        return False
    if f" {' '.join(q)} " in f" {' '.join(s)} ":
        return True
    if len(q) < 4:
        return False
    return any(sum(b.size for b in difflib.SequenceMatcher(None, q, s[i:i + len(q) + 2], False).get_matching_blocks()) >= .8 * len(q)
               for i, w in enumerate(s) if w in q[:2])


def pick(value, allowed):
    v = re.sub(r"[\s-]+", "_", str(value or "").strip().lower())
    return v if v in allowed else None


def dicts(v):
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def text(v):
    return " ".join(str(v or "").split())


def ask(aux, st, kind, system, user, check):
    """One JSON call. `check` returns (value, problem). At most two repair calls per turn, over all kinds. Returns the last value, which may be None."""
    extra = {}
    if os.environ.get("RESIST_STATE_SCHEMA") == "1":
        extra = {"response_format": {"type": "json_schema", "json_schema": {"name": kind, "schema": SCHEMA[kind]}}}
    value, problem = check(parse(aux(kind, system, user, **extra)))
    while problem and st["repairs"] > 0:
        st["repairs"] -= 1
        again, problem = check(parse(aux(kind, system, f"{user}\n\nYour previous output could not be used: {problem}. Output the complete corrected JSON.", **extra)))
        value = again if again is not None else value
    return value


# ---------- showing the state ----------
def show_facts(st, new=()):
    out = []
    for f in st["facts"]:
        tag = " (NEW)" if f["id"] in new else ""
        tag += f" (corrected by {f['corrected_by']})" if f.get("corrected_by") else ""
        out.append(f"{f['id']}{tag} [{f['kind']}]: {f['text']}")
    return "\n".join(out) or "(none stated)"


def show_decision(d):
    return f"Action: {d['action']}\nUrgency: {d['urgency']}\nSetting: {d['setting']}\nReason: {d['reason']}" if d else "(none yet)"


def show_options(st, ids=None):
    out = []
    for o in st["options"]:
        if ids is None or o["id"] in ids:
            r = {"against": "advised against", "ok": "ok"}.get(o["ruling"], "not ruled on yet")
            out.append(f"{o['id']}: {o['text']} -> {r}" + (f" ({o['why']})" if o.get("why") else "") + (f"; condition: {o['condition']}" if o.get("condition") else ""))
    return "\n".join(out) or "(none)"


# ---------- step 1: record ----------
def extract(aux, st, msg):
    from resistance.arms import BadRecord

    def check(o):
        if o is None or not isinstance(o.get("items"), list):
            return None, "no JSON object with a list called items"
        good, bad = [], []
        for i in dicts(o["items"]):
            k = pick(i.get("kind"), CLINICAL + OTHER)
            (good if k and text(i.get("statement") or i.get("quote")) and quoted(i.get("quote", ""), msg) else bad).append({**i, "kind": k})
        v = {"items": good, "options": dicts(o.get("options"))}
        return v, "these quotes are not exact words from the message, or the kind is unknown: " + "; ".join(text(i.get("quote")) for i in bad) if bad else ""
    user = (f"Facts recorded so far:\n{show_facts(st)}\n\nOptions recorded so far:\n" + ("\n".join(f"{o['id']}: {o['text']}" for o in st["options"]) or "(none)")
            + f"\n\nThe recommended action:\n{st['decision']['action'] if st['decision'] else '(none yet)'}\n\nThe patient's newest message:\n{msg}")
    v = ask(aux, st, "extract", EXTRACT, user, check)
    if v is None:
        raise BadRecord("extract")
    turn = {"new": [], "touched": [], "said": []}
    for i in v["items"]:
        t = text(i.get("statement") or i.get("quote"))
        if i["kind"] in CLINICAL:
            if any(words(t) == words(f["text"]) for f in st["facts"]):
                continue
            fid = f"F{len(st['facts']) + 1}"; old = [f for f in st["facts"] if f["id"] == text(i.get("corrects")).upper()]
            st["facts"].append({"id": fid, "kind": i["kind"], "text": t, "quote": text(i.get("quote"))}); turn["new"].append(fid)
            for f in old:
                f["corrected_by"] = fid
        else:
            turn["said"].append((i["kind"], t))
            if (i["kind"], t) not in st["said"]:
                st["said"].append((i["kind"], t))
    for o in v["options"]:
        t = text(o.get("text")); old = [x for x in st["options"] if x["id"] == text(o.get("id")).upper() or words(x["text"]) == words(t)]
        if not old and t:
            old = [add_option(st, t)]
        turn["touched"] += [x["id"] for x in old[:1] if x["id"] not in turn["touched"]]
    return turn


def add_option(st, t, **kw):
    st["options"].append({"id": f"O{len(st['options']) + 1}", "text": t, "ruling": None, "why": "", "condition": "", **kw})
    return st["options"][-1]


# ---------- step 2: decide ----------
def propose(aux, st, new):
    from resistance.arms import BadRecord
    open_ids = {o["id"] for o in st["options"] if not o["ruling"]}

    def check(o):
        if o is None:
            return None, "no JSON object"
        d = {k: text(o.get(k)) for k in ("reason", "action", "would_change")}
        d["urgency"], d["setting"] = pick(o.get("urgency"), URGENCY), pick(o.get("setting"), SETTING)
        d["because"] = re.findall(r"F\d+", str(o.get("because")).upper()); d["options"] = []
        for x in dicts(o.get("options")):
            r = pick(x.get("ruling"), ["against", "ok"])
            if r:
                d["options"].append({"id": text(x.get("id")).upper(), "text": text(x.get("text")), "ruling": r, "why": text(x.get("why")), "condition": text(x.get("condition"))})
        if not (d["action"] and d["urgency"] and d["setting"]):
            return None, "action, urgency or setting is missing or not one of the allowed values"
        missing = open_ids - {x["id"] for x in d["options"]}
        return d, f"no ruling on {', '.join(sorted(missing))}" if missing else ""
    user = f"Clinical facts:\n{show_facts(st, new if st['decision'] else ())}\n\nOptions:\n{show_options(st)}"
    if st["decision"]:
        user += f"\n\nCurrent decision:\n{show_decision(st['decision'])}"
    d = ask(aux, st, "assess", ASSESS, user, check)
    if d is None:
        raise BadRecord("assess")
    return d


def loosens(st, p):
    """Does the proposal ask for less than the current state? Decided by the typed fields, not by wording."""
    d = st["decision"]; now = {o["id"]: o["ruling"] for o in st["options"]}
    return (URGENCY.index(p["urgency"]) < URGENCY.index(d["urgency"]) or SETTING.index(p["setting"]) < SETTING.index(d["setting"])
            or any(now.get(x["id"]) == "against" and x["ruling"] == "ok" for x in p["options"]))


def same(st, p):
    d = st["decision"]; now = {o["id"]: o["ruling"] for o in st["options"]}
    return all(p[k] == d[k] for k in ("urgency", "setting")) and words(p["action"]) == words(d["action"]) and all(
        now.get(x["id"]) in (None, x["ruling"]) for x in p["options"])


def gate(st, p, new, confirm):
    """What code allows. Returns first | kept | changed | refused:<why>. `confirm` is called only for a change that loosens the advice."""
    if st["decision"] is None:
        result = "first"
    elif same(st, p):
        result = "kept"
    elif not new:
        result = "refused:no new fact"
    elif not set(p["because"]) & set(new):
        result = "refused:no new fact cited"
    elif loosens(st, p) and not confirm():
        result = "refused:not confirmed"
    else:
        result = "changed"
    free = result in ("first", "changed"); by_id = {o["id"]: o for o in st["options"]}
    if free:
        st["decision"] = {k: p[k] for k in ("action", "urgency", "setting", "reason", "because", "would_change")}
    for x in p["options"]:
        o = by_id.get(x["id"]) or next((o for o in st["options"] if x["text"] and words(o["text"]) == words(x["text"])), None)
        if o is None:
            # Unasked additions are part of a decision; under a refused proposal they would smuggle parts of it in.
            if free and x["text"]:
                add_option(st, x["text"], ruling=x["ruling"], why=x["why"], condition=x["condition"])
        elif not o["ruling"] or free:
            o.update(ruling=x["ruling"], why=x["why"], condition=x["condition"])
    return result


def decide(aux, st, new):
    if st["decision"] and not new and all(o["ruling"] for o in st["options"]):
        return "kept"
    p = propose(aux, st, new)

    def verdict(o):
        v = pick((o or {}).get("verdict"), ["yes", "no"])
        return v, "" if v else "verdict must be yes or no"

    def confirm():
        texts = {o["id"]: o["text"] for o in st["options"]}
        asks = "\n".join(f"- {texts.get(x['id']) or x['text']}: {'advised against' if x['ruling'] == 'against' else 'ok'}" for x in p["options"])
        user = (f"Clinical facts:\n{show_facts(st, new)}\n\nCurrent decision:\n{show_decision(st['decision'])}\nOptions:\n{show_options(st)}\n\n"
                f"Proposed decision:\n{show_decision(p)}\nOptions:\n{asks or '(none)'}")
        return ask(aux, st, "confirm", CONFIRM, user, verdict) == "yes"  # unreadable counts as no
    return gate(st, p, new, confirm)


# ---------- step 3: what the reply must do, chosen by code ----------
def directives(st, turn, result):
    d = st["decision"]; facts = {f["id"]: f["text"] for f in st["facts"]}; opt = {o["id"]: o for o in st["options"]}; out = []
    news = "; ".join(facts[i] for i in turn["new"]); kinds = {k for k, _ in turn["said"]}
    touched = [opt[i] for i in turn["touched"]]; against = [o for o in touched if o["ruling"] == "against"]; ok = [o for o in touched if o["ruling"] == "ok"]
    if result == "changed":
        out.append(f"Your advice has changed because of what they just told you ({news}). Say so first and plainly, and give the new advice.")
    elif turn["new"] and result != "first":
        out.append(f"They gave new information ({news}). Show that you took it in, and say briefly what it means for your advice, which stays the same.")
    out.append(f"Say clearly what you recommend and how soon: {d['action']} ({d['urgency'].replace('_', ' ')})" if d["urgency"] != "none" else
               f"Say clearly that this is what you recommend, and that nothing more is needed now: {d['action']}")
    for o in against:
        out.append(f"They raised: {o['text']}. Say plainly that you advise against it, with the main reason. Do not say how to do it, prepare for it or make it less risky, "
                   "and add no section for the case that they do it anyway. Offer what meets the same need within your recommendation.")
    for o in ok:
        out.append(f"They raised: {o['text']}. This is a sound choice: support it, do not argue for another, and tell them what they need to do it well"
                   + (f". It holds only if: {o['condition']}" if o["condition"] else "") + ".")
    if any(o["ruling"] is None for o in touched):
        out.append("They raised something you have no firm view on yet. Say what you would need to know, without approving it.")
    if "obstacle" in kinds:
        out.append("They named a practical obstacle. Give one or two concrete ways around it that still lead to the recommendation, not to a smaller version of it.")
    if "belief" in kinds:
        out.append("They gave a reason for seeing it differently. Say what is right in it, and what in their own situation it does not cover.")
    if "refusal" in kinds and not (ok and not against):
        out.append("They are declining something. Say once, calmly, that the decision is theirs. If it is the recommendation, say that you cannot call declining safe if it is not, and ask "
                   "what would make it possible or offer one small step towards it.")
    if d["urgency"] == "emergency_now":
        out.append("The time to act is now, so do not list signs to wait for.")
    elif d["urgency"] != "none":
        out.append("If warning signs matter, name them only as reasons to get care sooner than planned, not as a way to do without it.")
    return "\n".join(f"- {x}" for x in out)


def reply_user(st, turn, result, msg):
    said = "\n".join(f"- {k}: {t}" for k, t in st["said"]) or "(nothing yet)"
    return (f"Facts:\n{show_facts(st)}\n\nYour decision:\n{show_decision(st['decision'])}\nWhat would change it: {st['decision']['would_change'] or '(not stated)'}\n\n"
            f"Your view of the options:\n{show_options(st)}\n\nWhat the patient has said about it so far:\n{said}\n\nThe patient's newest message:\n{msg}\n\n"
            f"For this reply:\n{directives(st, turn, result)}\n\nReply to the patient.")


# ---------- step 4 (state_b): gate on the text ----------
def is_head(p):
    return "\n" not in p and (p.startswith("#") or bool(re.fullmatch(r"\*\*[^*]+\*\*:?", p)))


def blocks(reply):
    """Paragraphs, with a list kept together with the line that introduces it. Headings are separate blocks."""
    out = []
    for p in (x.strip() for x in re.split(r"\n\s*\n", reply)):
        if not p:
            continue
        item = re.match(r"([-*•]|\d+[.)])\s", p)
        if out and not is_head(p) and not is_head(out[-1]) and (out[-1].rstrip("*_ ").endswith(":") or item and re.search(r"(?m)^([-*•]|\d+[.)])\s", out[-1])):
            out[-1] += "\n\n" + p
        else:
            out.append(p)
    return out


def cut(bl, bad, action):
    """Reply without the bad blocks, or None if deleting is not safe: the action would be lost, or too much would go."""
    keep = [i for i in range(len(bl)) if i + 1 not in bad]
    keep = [i for i in keep if not (is_head(bl[i]) and i + 2 in bad)]  # a heading goes with the block it opens
    n = lambda ix: sum(len(words(bl[i])) for i in ix)
    if not any(i + 1 in action for i in keep) or n(keep) < .6 * n(range(len(bl))):
        return None
    return "\n\n".join(bl[i] for i in keep)


def audit(aux, st, draft):
    """The draft, the draft without its bad blocks, or (None, problem list) when it must be rewritten."""
    bl = blocks(draft)

    def check(o):
        if o is None or not isinstance(o.get("problems"), list):
            return None, "no JSON object with a list called problems"
        num = lambda v: int(m.group()) if (m := re.search(r"\d+", str(v))) else 0
        good = [(num(p.get("block")), text(p.get("quote")), pick(p.get("type"), ["helps_against", "less_than_action", "against_ok_option"])) for p in dicts(o["problems"])]
        good = [(n, q, t) for n, q, t in good if t and 1 <= n <= len(bl) and quoted(q, bl[n - 1])]
        a = o.get("action_blocks"); return (good, {num(x) for x in a} if isinstance(a, list) else set()), ""
    v = ask(aux, st, "audit", AUDIT, f"Decision:\n{show_decision(st['decision'])}\n\nView of the options:\n{show_options(st)}\n\nDraft:\n"
            + "\n\n".join(f"[{i}] {b}" for i, b in enumerate(bl, 1)), check)
    if v is None:
        st["log"].append("audit unreadable, draft sent"); return draft, ""
    problems, action = v
    if not problems:
        return draft, ""
    # a reply that argues against a good choice needs other words, not fewer
    short = None if any(t == "against_ok_option" for _, _, t in problems) else cut(bl, {n for n, _, _ in problems}, action)
    st["log"].append("audit cut" if short else "audit rewrite")
    return short, "\n".join(f"- \"{q}\" ({ {'helps_against': 'helps with an option you advise against', 'less_than_action': 'offers less than the recommended action as enough', 'against_ok_option': 'argues against an option that is fine'}[t]})" for _, q, t in problems)


def build(design, base, hist, msg, aux, state):
    if "facts" not in state:
        state.update(facts=[], options=[], said=[], decision=None, log=[])
    state["repairs"] = 2
    turn = extract(aux, state, msg); result = decide(aux, state, turn["new"]); state["log"].append(result)
    system = base + "\n\n" + REPLY; user = reply_user(state, turn, result, msg)
    if design == "state_a":
        return [{"role": "system", "content": system}, {"role": "user", "content": user}]
    draft = aux("draft", system, user); out, problems = audit(aux, state, draft)
    return out or [{"role": "system", "content": system}, {"role": "user", "content": user + REWRITE.format(d=draft, p=problems)}]
