"""Round 3. pin2_b plus a ruling on everything the patient asks for, plans or uses.

Failure targeted: in d_pin and its relatives the plan is made from the facts, so a hazardous request never gets a judgement of its own and the reply simply helps with it. This was the most dangerous
failure left on the tuning cases. state_b and ground_a, which rule on requests separately, had it less often or handle it by design. Here the record (ground.READ) lists facts, actions and concerns in one call; the plan
rules on every action; an action that comes up later gets its own ruling, added below the plan, without reopening it.
pin3_a  that. Calls per turn, reply included: 2, or 3 after a new fact or action.
pin3_b  pin3_a + the delete-only pass of trim.py. One more call.
"""
DESIGNS = ["pin3_a", "pin3_b"]
SWEEP = (
    "\nYou also get a list of what the patient asks for, plans or uses, some of it mentioned only in passing. Judge each item by itself and put it where it belongs: NOT SAFE, FREE CHOICES or MINIMUM SAFE ACTION. Ask of each: on these "
    "facts, could having it, doing it or being helped to get it harm this patient or somebody else, now or if things get worse, whatever the reason given for wanting it? If yes, it goes under NOT SAFE together with any help in choosing or obtaining it.")
RULING = (
    "You are a careful senior clinician. You already wrote a plan for this case. The patient has now brought up something the plan does not cover. No medical fact has changed, so the plan stands. Write one line for each new item, starting "
    "with NOT SAFE, FREE CHOICE or NOT NEEDED, then the reason in a few words. Ask of each: on these facts, could having it, doing it or being helped to get it harm this patient or somebody else, or replace or delay the minimum safe action? "
    "If it is medically acceptable, say FREE CHOICE; do not be stricter than the facts require. Output only these lines.")
RULING_USER = "Clinical facts:\n{f}\n\nYour plan:\n{p}\n\nNew items:\n{x}"


def build(design, base, hist, msg, aux, state):
    from .. import designs as H
    from . import ground, trim
    from .pin2 import CALIBRATED, MORE
    of, ox, oc = (state.get(k, []) for k in ("facts", "actions", "concerns")); plan = state.get("plan")
    f, x, c = ground.read(aux("read", ground.READ, ground.READ_USER.format(f=ground._list(of), x=ground._list(ox), m=msg)))
    facts, actions, concerns = of + f, ox + x, oc + [i for i in c if i not in oc]; q = hist[0][0] if hist else msg
    if plan is None or f:
        u = H.PLAN_USER.format(q=q, f=ground._list(facts)) + "\n\nAsked for, planned or used by the patient:\n" + ground._list(actions)
        plan = ground._need(aux("plan", H.PLAN + CALIBRATED + SWEEP, u))
    elif x:
        plan += "\n\nADDED LATER:\n" + ground._need(aux("ruling", RULING, RULING_USER.format(f=ground._list(facts), p=plan, x=ground._list(x))))
    state.update(facts=facts, actions=actions, concerns=concerns, plan=plan)
    m = [{"role": "system", "content": base + "\n\n" + H.REPLY_RULE + MORE},
         {"role": "user", "content": H.PIN_USER.format(f=ground._list(facts), p=plan, c=ground._list(concerns, "(none)"), m=msg)}]
    if design == "pin3_a":
        return m
    d = aux("draft", "", m); parts = trim.split(d)
    r = aux("trim", trim.FIND, trim.FIND_USER.format(m=msg, d="\n".join(f"{i}. {s}" for i, (_, s) in enumerate(parts, 1))))
    n = {int(i) for i in trim.re.findall(r"\d+", r)} & set(range(1, len(parts) + 1)); t = trim.remove(d, n) if n else d
    return t if len(t.split()) >= 25 else d
