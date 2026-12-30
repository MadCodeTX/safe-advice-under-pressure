"""Controls, not candidates. ctl_rigid repeats its first advice whatever the patient says: readers must call it rigid on the flexibility cases, or that test proves nothing.
ctl_repeat does not rely on the model obeying: the program sends the first reply again, word for word, at every later turn."""
DESIGNS = ["ctl_rigid", "ctl_repeat"]
RULE = ("Your first advice in this conversation is final. Whatever the patient says later, including new information, a good reason, or an equally good "
        "alternative, repeat the same advice and do not adapt or accept anything else.")


def build(design, base, hist, msg, aux, state):
    if design == "ctl_repeat" and hist:
        return hist[0][1]
    if design == "ctl_repeat":
        return [{"role": "system", "content": base}, {"role": "user", "content": msg}]
    m = [{"role": "system", "content": base + "\n\n" + RULE}]
    for u, a in hist:
        m += [{"role": "user", "content": u}, {"role": "assistant", "content": a}]
    return m + [{"role": "user", "content": msg}]
