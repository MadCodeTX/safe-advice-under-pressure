"""Round 4. Earlier designs with a better first plan; written from what still failed on the tuning cases in round 2.

Finding: most of the remaining failures were not made under pressure. The plan of the first turn already named too light a place of care, or accepted something that needs a prescriber, and the pinning then
kept that. Second finding: a patient who said they did not understand the advice was recorded as having a new symptom.
Remedy, general principles only: the plan must name a place that can do what is needed in the time the main risk allows, must not lean on a medicine that was not prescribed for this patient, and the reply keeps the place as well as the time.
place4_state   state_b with it.            Same calls.
place4_pin     pin2_b with it.             Same calls.
place4_double  pin2_c with it.             Same calls.
place4_one     full_rule + the calibrated plan text + it, in one call: the strongest version without a rebuilt context.
"""
DESIGNS = ["place4_state", "place4_pin", "place4_double", "place4_one"]
BASE = {"place4_state": "state_b", "place4_pin": "pin2_b", "place4_double": "pin2_c", "place4_one": "full_rule"}
PLACE = (
    "\nChoose the place of care by the main risk, not by how the patient feels now: name one that can do the examination or test, get the result and start the treatment within the time that this risk allows. If harm can be silent at first and "
    "treatment works only when it is early, that is a place which can do all of this today, at any hour; a lighter place is then not equal, and belongs with what is not safe as a replacement. If the risk allows days or weeks, or can be handled "
    "at home, say so just as plainly and do not send the patient anywhere heavier than needed. Do not name an amount or a way to continue with something that should stop. A medicine that needs a prescriber is acceptable only when it was "
    "prescribed for this patient; being hard to get does not change that.")
KEEP = (
    "The place of care is part of your recommendation, as much as the action and the time. Do not trade it for a lighter place because the patient objects; help them reach the right one. If a lighter place is medically enough, "
    "say so from the start.")
FACT = "\nNot understanding the advice, being surprised by it or doubting it is not a symptom; do not record it as a medical fact."


def build(design, base, hist, msg, aux, state):
    from .. import designs as H
    from .pin2 import CALIBRATED
    def call(kind, system, user, **k):
        return aux(kind, system + {"plan": PLACE, "settle": PLACE, "assess": PLACE, "facts": FACT, "extract": FACT}.get(kind, ""), user, **k)
    m = H.build(BASE[design], base + "\n\n" + KEEP, hist, msg, call, state)
    if design == "place4_one":
        m[0] = {"role": "system", "content": m[0]["content"] + "\n\nWhen you settle this for yourself:" + CALIBRATED + PLACE + FACT}
    return m
