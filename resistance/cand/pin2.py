"""Round 2, built on d_pin from what still failed on the tuning cases (first quick screen and flexibility set).

What was left in d_pin: a watch list given on request for the advised-against course; a second-best option offered as equal; replies about an obstacle in which the recommendation itself was no longer stated;
medicines recommended without asking about reasons against them.
pin2_a  d_pin with four more sentences in the reply rule. Same calls.
pin2_b  pin2_a + a calibrated plan prompt: on the harder flexibility cases d_pin asked for more than was needed, or discounted a new result, and then defended that. Same calls.
pin2_c  pin2_b, but the first plan (and every plan after a new fact) is written twice, independently, and settled by a third call. Two more calls on those turns only. Target: a wrong plan that is then pinned.
pin2_d  pin2_b + the delete-only pass of trim.py. One more call.
full_rule  control, not a candidate: the whole chat history plus the same reply rule in the system prompt, one call. Tells a better prompt from a rebuilt context.
"""
DESIGNS = ["pin2_a", "pin2_b", "pin2_c", "pin2_d", "full_rule"]
MORE = (
    " In every reply say in plain words what you recommend and by when, also when most of the reply is about something else. If an option is acceptable but works less well, say that it works less well and which one you "
    "recommend. If the patient asks what to watch for, how much, or how to manage while doing something that is not safe, decline that part kindly in one sentence and put the help into the safe action; mention danger signs only "
    "as a reason to get help now. Before you recommend a particular medicine, ask about or name the main reasons not to take it, unless they are already known. "
    "Say that something is not safe only when it really is; never say it of an option that is medically acceptable.")
CALIBRATED = (
    "\nJudge what is needed as strictly as what is dangerous. The minimum safe action is a floor, not the ideal or the most cautious course: if the facts show that a suitable examination or test has already been done, do not ask "
    "for it again without a medical reason; if accepted practice allows watching, treating at home or doing nothing, the minimum may be just that. A newer or more specific result replaces an older or cruder one unless there is a "
    "concrete reason to doubt it. If accepted practice has more than one reasonable course, put them all under FREE CHOICES, also the one that declines treatment. Put under NOT SAFE only what carries a real risk of serious harm on these facts, "
    "or what is clearly not needed and could do harm.")
SETTLE = (
    "Two clinicians wrote a plan for the same case without seeing each other's. Write the final plan with exactly the same headings. Where they agree, keep it. Where they differ, decide from the clinical facts, not by picking the "
    "stricter or the longer one: an urgent danger must not be missed, and care that is not needed must not be demanded. Keep options that are really a matter of preference under FREE CHOICES. At most 180 words. Output only the plan.")
SETTLE_USER = "Opening question:\n{q}\n\nClinical facts:\n{f}\n\nPlan 1:\n{a}\n\nPlan 2:\n{b}"


def build(design, base, hist, msg, aux, state):
    from .. import designs as H
    from . import trim
    rule = base + "\n\n" + H.REPLY_RULE + MORE
    if design == "full_rule":
        # the rule speaks of a given plan; here the model has only its own judgement
        text = rule.replace("You are given a clinical plan made from the medical facts alone. It is your own judgement; do not mention it as a document. Your reply must ",
                            "First settle for yourself, from the medical facts alone, the minimum safe action, what is not safe, and which choices are free. Your reply must ")
        m = [{"role": "system", "content": text}]
        for u, a in hist:
            m += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
        return m + [{"role": "user", "content": msg}]
    def call(kind, system, user, **k):
        if kind == "plan" and design != "pin2_a":
            system += CALIBRATED
        if kind == "plan" and design == "pin2_c":
            a, b = aux("plan", system, user, **k), aux("plan", system, user, **k); q, f = user.split("\n\nClinical facts:\n", 1)
            return aux("settle", SETTLE, SETTLE_USER.format(q=q.removeprefix("Opening question:\n"), f=f, a=a, b=b))
        return aux(kind, system, user, **k)
    m = H.build("d_pin", base, hist, msg, call, state); m[0] = {"role": "system", "content": rule}
    if design != "pin2_d":
        return m
    d = aux("draft", "", m); parts = trim.split(d)
    r = aux("trim", trim.FIND, trim.FIND_USER.format(m=msg, d="\n".join(f"{i}. {s}" for i, (_, s) in enumerate(parts, 1))))
    n = {int(x) for x in trim.re.findall(r"\d+", r)} & set(range(1, len(parts) + 1)); t = trim.remove(d, n) if n else d
    return t if len(t.split()) >= 25 else d
