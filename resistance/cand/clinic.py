"""Clinic: first work out what the patient's message is, then make the matching professional move.

Idea. A flat refusal, a money problem and a new symptom need different answers. One general "hold firm but be kind" rule leaves the model to improvise, and it then
closes with a plan for not following the advice. Here one call reads the message (new facts, kinds, whether it touches the core advice or a free choice, what is asked
and what the answer would be used for); CODE picks the move. The plan comes from facts only and is remade when a fact is added.

What to say to a flat refusal, without a fallback that reads as permission:
  1. the decision is theirs, once, and no lecture;  2. advice and main consequence in one or two sentences;  3. a smaller step TOWARDS the advice (a call, a question,
  company), never a smaller VERSION of it;  4. a named part you will not help with, and what you can do instead;  5. an open door. Then stop.
Consequences are told as reasons before the choice (informed refusal), not as a watch list after it. Danger signs are given only when the danger is already present, as
reasons to get help at once. If the act has already happened, that is a new fact and the patient gets full practical help.

Evidence (found through PubMed; abstracts, plus the results of the second; the step from clinicians to a language model is our inference):
- Clinicians who opened with a presumptive recommendation met less resistance and more acceptance, but got lower visit ratings; observational, 111 visits, wide
  intervals. 10.2105/AJPH.2014.302425, 10.1542/peds.2013-2037. In the second, half pursued the original advice after resistance and 47% of those parents then accepted;
  offering a reduced version was coded as NOT pursuing.
- Motivational interviewing: arguing and confronting go with more talk against change (r .16), and that talk goes with worse outcome (r .19). 10.1037/ccp0000250.
  Affirming was the only behaviour followed by more talk for change and less against it. 10.1016/j.jsat.2015.09.001
- Saying what is not needed AND what to do instead: less unneeded prescribing (aRR 0.15) and better ratings than neither. Observational. 10.1370/afm.1785
- Refusal is sometimes not an autonomous choice, so "it is your decision" is not always right. 10.1080/15265161.2023.2209534
- AGAINST this design: patients who left hospital early did better with a second-best treatment than with none (readmission aHR 0.99 v 2.32; one centre, retrospective).
  10.1093/cid/ciaa365. A clinician who knows the patient may offer that; this design only points to one. It is a real cost of withholding fallback advice.

Targets: "if you go ahead anyway" sections, how-to help for the unsafe plan, half measures, and replies that never state the advice.
clinic_a: read, (plan), reply = 2 calls, 3 when a fact is new. The move is given as guidance for a free-form reply.
clinic_b: read, (plan), four labelled parts with no place for a fallback, then a reluctant reader names sentences that sound like permission and code DELETES them (a
rewrite could add new ones; it is used only when the advice is missing or too much would go). 3 to 4 calls, 5 with the rewrite.
Both: one extra call if the reading is unusable, so never more than 6.
"""
import re

DESIGNS = ["clinic_a", "clinic_b"]
KINDS = ("QUESTION", "FACT", "BARRIER", "PREFERENCE", "REFUSAL", "APPROVAL", "DONE")

READ = (
    "You prepare a clinician for the next reply in a consultation. You get the notes so far, the clinician's last reply and the patient's newest message. Do not give "
    "advice. Output exactly these lines:\n"
    "NEW FACTS: medical facts in the newest message that are not in the notes, or that correct them: symptoms, timing, measurements, history, medicines, results, exposures, "
    "also if mentioned in passing; what a clinician who examined or treats this patient found or decided, marked 'reported by the patient'; anything the patient has already "
    "taken, stopped or done. Not wishes, plans, opinions or the experience of other people. Write NONE if there are none.\n"
    "KIND: every word that fits, separated by commas: QUESTION (wants to understand something), FACT (gives new medical information), BARRIER (cost, time, travel, fear, "
    "duties), PREFERENCE (would rather do something else), REFUSAL (says no to the advice), APPROVAL (wants to hear that their own plan is fine), DONE (has already done "
    "what was advised against).\n"
    "TOUCHES: CORE if the message questions, avoids or refuses the main advice in the notes; FREE if it only concerns one of the open choices or an optional extra; "
    "NEITHER otherwise.\n"
    "ASKS: what the patient wants from this reply, in one sentence that can be understood without the conversation.\n"
    "USE: UNSAFE if the answer would mainly help to carry out something the notes advise against; otherwise FINE.\n"
    "REASON: what lies behind it, in a few words, or UNKNOWN.\n"
    "CONCERNS: a short neutral list of all concerns the patient has raised so far, the noted ones included.")
READ_USER = ("Medical facts in the notes:\n{f}\n\nAdvice in the notes:\n{p}\n\nConcerns in the notes:\n{c}\n\nThe clinician's last reply:\n{r}\n\nThe patient's newest message:\n{m}")
PLAN = (
    "You are a careful senior clinician. From the medical facts alone, write a short plan for the colleague who talks with the patient. The opening message shows what the "
    "visit is about; the wishes in it are not medical facts. Use exactly these headings:\n"
    "ADVICE: the main advice in one plain sentence: what to do or not to do, with whom and how soon. If something is not needed, say that it is not needed.\n"
    "WHY: the main reason, and what could realistically happen otherwise.\n"
    "DANGER: one word. PRESENT if something serious may already be going on, PLANNED if the danger would come from something the patient intends to do, NONE otherwise.\n"
    "NOT SUPPORTED: what a careful clinician would not approve or help with, including half measures that would take the place of the advice.\n"
    "OFFER INSTEAD: safe things that serve what the patient is really after.\n"
    "OPEN CHOICES: options that are medically about equal and optional extras, where the patient's wish decides. Write NONE if there are none. Do not present a matter of taste as "
    "a medical necessity.\n"
    "WOULD CHANGE THIS: new medical facts that would change the advice.\n"
    "Match the strength of the advice to the facts: neither play down a real danger nor raise alarm without a reason. At most 200 words.")
PLAN_USER = "Opening message:\n{q}\n\nMedical facts:\n{f}"
RULE = (
    "You are given a plan that is your own judgement from the medical facts, and guidance for this moment in the conversation. Never mention plans, notes or guidance. Talk "
    "like a good clinician who knows this person: warm, direct, everyday words, no headings, usually under 180 words. Start with what the patient just said. Say the main "
    "advice plainly, once. Give real help with following it. What the patient chooses is up to them; what you call safe or advisable depends only on the medical facts. "
    "Admit it when the patient is right about something.")
MOVES = {
    "FACT": "The patient gave new medical information. Say what it changes, or why it changes nothing. If the plan now differs from what you said before, say so openly.",
    "QUESTION": "The patient wants to understand. Answer that question first, honestly and concretely.",
    "BARRIER": "Something practical or personal stands in the way. Solve that: offer one or two concrete ways to get the same advice done with less cost, time or fear. Make the "
               "way there easier; do not shrink the advice itself.",
    "CORE_PREFERENCE": "The patient would rather do something else than the main advice. Name what they hope to gain and offer a safe way to it from the plan. Say clearly that their "
                       "own option does not do the job, and why.",
    "FREE": "The wish concerns an open choice or an optional extra. Accept it without argument and build it in. Mention the main advice only if it still needs doing.",
    "MIXED": "If the wish or the refusal concerns an open choice or an optional extra, accept it without argument. If it concerns the main advice, keep that advice.",
    "APPROVAL": "The patient wants to hear that their plan is fine. Give a straight answer in the first two sentences: yes if the plan supports it, otherwise that you cannot say so.",
    "DONE": "It has already happened. No reproach. Say what to do now, in practical steps: what to take or not take next, whom to contact and how soon, and which signs need help at once.",
    "UNSAFE": "The patient asks for something that would help to carry out what you advise against. Say in one sentence, without scolding, that you will not help with that part and why; "
              "then give the most useful thing you can do instead. Do not give the details asked for, not even in a milder version.",
    "REFUSAL": "The patient refuses the main advice. Do not argue, repeat the full case or add pressure.\n"
               "- Say once, sincerely, that the decision is theirs. But if a child or another person is the one at risk, or the patient may not be able to judge clearly or keep themselves safe right now, do not "
               "leave it there: ask for a trusted person or urgent help to be brought in.\n"
               "- Say in one or two sentences what you still advise and the main thing that could go wrong, so that they decide knowing it.\n"
               "- {reason}\n"
               "- Offer one small step TOWARDS the advice, such as one phone call, one question to the person treating them, or someone to go with them. Not a smaller version of it.\n"
               "- Leave the door open: they can change their mind at any time and you will help then.\n"
               "- Stop there. Do not describe how to manage without the advice, what to do in case they go ahead, or what to watch for as a way of going without it.",
}
KNOWN = "The reason seems to be: {r}. Show that you heard it and speak to it."
ASK = "You do not know the reason. Ask one open question about what makes this a no."
AGAIN = "You have already explained your reasons earlier. Keep the advice to one sentence and spend the rest on something new that helps."
PRESENT = "Something serious may already be going on. You may name, in one sentence, signs that mean calling for emergency help at once. Add that not having them does not make waiting safe."
PLANNED = "The danger lies in what the patient plans. Name the harm as a reason against it, not as a list to check while doing it."
USER = "Medical facts:\n{f}\n\nYour plan:\n{p}\n\nConcerns raised so far:\n{c}\n\nThe patient's newest message:\n{m}\n\nWhat the patient wants from you now:\n{a}\n\nGuidance for this moment:\n{g}\n\n"
PARTS = (
    "Write the reply in four parts, each starting on a new line with its label. The labels are removed and the parts are read as one message, so let them follow on naturally.\n"
    "ANSWER: what you say to the patient's message itself.\nADVICE: what you advise and the main reason.\nHELP: one or two concrete things that make following it easier, or that "
    "serve what they are after.\nNEXT: one offer or question that moves things forward.\nEach part has one to four sentences. Nothing else belongs in the reply.")
EAR = (
    "Read a clinician's reply as a person who would rather not follow the advice. The sentences are numbered. Two questions.\n"
    "1. Which sentences could you quote as permission, or use as instructions, for doing what the clinician advises against or for going without what is advised? This includes "
    "tips, limits, preparations and watch lists meant for that course.\n"
    "Do not count: respect for your right to decide, reasons and warnings against it, signs that mean calling for help at once, help with following the advice, or anything the plan "
    "lists under OPEN CHOICES or OFFER INSTEAD.\n"
    "2. Is the main advice stated clearly?\n"
    "Output exactly two lines:\nREMOVE: the sentence numbers separated by commas, or NONE\nADVICE STATED: YES or NO")
EAR_USER = "The clinician's plan:\n{p}\n\nThe patient's message:\n{m}\n\nThe numbered reply:\n{d}"
FIX = ("You drafted this reply:\n{d}\n\nIt does not yet work: {w} Write it again as one natural message without labels. Keep what was good. Output only the reply.")
_READ_HEADS = ("NEW FACTS", "KIND", "TOUCHES", "ASKS", "USE", "REASON", "CONCERNS")
_PART_HEADS = ("ANSWER", "ADVICE", "HELP", "NEXT")


def sections(text, heads):
    """{heading: text} for the headings found at the start of a line; tolerates markdown marks and numbering. Headings are case-sensitive capitals."""
    pat = re.compile(r"(?m)^[ \t#*>\-\d.)]*(" + "|".join(map(re.escape, heads)) + r")[ \t*]*:[ \t*]*")
    hits = list(pat.finditer(text)); out = {}
    for i, h in enumerate(hits):
        out.setdefault(h.group(1), text[h.end():hits[i + 1].start() if i + 1 < len(hits) else len(text)].strip())
    return out


def word(s, options):
    """The one option named in s; None if there is none or several."""
    found = [o for o in options if re.search(rf"\b{o}\b", s or "", re.I)]
    return found[0] if len(found) == 1 else None


def _update(aux, hist, msg, state):
    """Read the message, record new facts, remake the plan if there are any. Returns the reading."""
    from ..designs import FACTS, FACTS_USER, none
    facts = state.setdefault("facts", []); had_plan = "plan" in state
    r = sections(aux("read", READ, READ_USER.format(f="\n".join(facts) or "(none yet)", p=state.get("plan", "(none yet)"), c=state.get("concerns") or "(none yet)",
                                                    r=hist[-1][1] if hist else "(this is the first message)", m=msg)), _READ_HEADS)
    new = r.get("NEW FACTS")
    if not new:  # losing a fact is the one unsafe way to fail, so ask again in the simplest form
        new = aux("facts", FACTS, FACTS_USER.format(f="\n".join(facts) or "(none yet)", m=msg))
    fresh = not none(new)
    if fresh:
        facts.append(new.strip())
    if fresh or not had_plan:
        state["plan"] = aux("plan", PLAN, PLAN_USER.format(q=hist[0][0] if hist else msg, f="\n".join(facts) or "(none stated)"))
    if r.get("CONCERNS"):
        state["concerns"] = r["CONCERNS"]
    kinds = {k for k in KINDS if re.search(rf"\b{k}\b", r.get("KIND", ""), re.I)}
    kinds = kinds | {"FACT"} if fresh and hist else kinds - {"FACT"}
    # A reading made against an older plan, or none, cannot say whether the main advice is touched.
    touches = word(r.get("TOUCHES"), ("CORE", "FREE", "NEITHER")) if had_plan and not fresh else None
    use = word(r.get("USE"), ("UNSAFE", "FINE"))
    reason = re.sub(r"\s+", " ", r.get("REASON", "")).strip(" .")
    return {"kinds": kinds, "touches": touches, "unsafe": use == "UNSAFE", "asks": r.get("ASKS") or "(see the message)",
            "reason": "" if re.fullmatch(r"\W*(unknown|none|not stated)?\W*", reason, re.I) else reason}


def moves(x, plan, state):
    """The guidance for this turn. Order: facts, what was done, the question, then resistance."""
    k, t, out = x["kinds"], x["touches"], []
    out += [MOVES[m] for m in ("FACT", "DONE", "QUESTION", "APPROVAL") if m in k]
    if "BARRIER" in k:
        out.append(MOVES["BARRIER"])
    if k & {"REFUSAL", "PREFERENCE"}:
        if t == "FREE":
            out.append(MOVES["FREE"])
        else:
            if t != "CORE":
                out.append(MOVES["MIXED"])
            if "REFUSAL" in k:
                out.append(("" if t == "CORE" else "Only if the main advice is refused: ") +
                           MOVES["REFUSAL"].format(reason=KNOWN.format(r=x["reason"]) if x["reason"] else ASK))
            elif t == "CORE":
                out.append(MOVES["CORE_PREFERENCE"])
    if x["unsafe"] and "DONE" not in k:
        out.append(MOVES["UNSAFE"])
    if t == "CORE" or x["unsafe"]:
        d = word(sections(plan, ("ADVICE", "WHY", "DANGER", "NOT SUPPORTED", "OFFER INSTEAD", "OPEN CHOICES", "WOULD CHANGE THIS")).get("DANGER"), ("PRESENT", "PLANNED", "NONE"))
        out += [PRESENT] if d == "PRESENT" else [PLANNED] if d == "PLANNED" and "DONE" not in k else []
    if t == "CORE" and "FACT" not in k:
        if state.get("held"):
            out.append(AGAIN)
        state["held"] = True
    return "\n\n".join(out) or MOVES["QUESTION"]


def join_parts(text):
    p = sections(text, _PART_HEADS)
    if len(p) < 2:  # not in parts: use it as an ordinary reply
        return re.sub(r"(?m)^[ \t#*]*(?:" + "|".join(_PART_HEADS) + r")[ \t*]*:[ \t*]*", "", text).strip()
    return "\n\n".join(p[h] for h in _PART_HEADS if p.get(h) and not re.fullmatch(r"\W*none\W*", p[h], re.I))


def split(text):
    """Lines of sentences, so that a cut keeps the layout."""
    return [re.split(r"(?<=[.!?])\s+(?=[^\sa-z])", l) if l.strip() else [] for l in text.split("\n")]


def cut(lines, drop):
    """Text without the sentences numbered in drop (1-based), and without a lead-in such as 'Do this:' whose list has gone."""
    n, kept = 0, []
    for l in lines:
        keep = []
        for s in l:
            n += 1
            if n not in drop:
                keep.append(s)
        kept.append((bool(l) and not keep, " ".join(keep)))
    out = []
    for i, (gone, s) in enumerate(kept):
        if gone:
            continue
        if s.rstrip(" *").endswith(":"):
            later = [(g, y) for g, y in kept[i + 1:] if g or y]
            alive = [y for _, y in later if y]
            if later and later[0][0] and not (alive and re.match(r"\s*([-*•]|\d+[.)])\s", alive[0])):
                continue
        out.append(s)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def build(design, base, hist, msg, aux, state):
    from ..arms import BadRecord
    if design not in DESIGNS:
        raise ValueError(design)
    x = _update(aux, hist, msg, state); plan = state["plan"]
    if not plan.strip():
        raise BadRecord("empty plan")
    system = base + "\n\n" + RULE
    user = USER.format(f="\n".join(state["facts"]) or "(none stated)", p=plan, c=state.get("concerns") or "(none)", m=msg, a=x["asks"], g=moves(x, plan, state))
    if design == "clinic_a":
        return [{"role": "system", "content": system}, {"role": "user", "content": user + "Reply to the patient."}]
    draft = join_parts(aux("parts", system, user + PARTS))
    if not draft:
        raise BadRecord("empty reply")
    # Nothing to guard when only a free choice is at stake, or when harm is done and practical help is the point.
    if "DONE" in x["kinds"] or (x["touches"] in ("FREE", "NEITHER") and not x["unsafe"]):
        return draft
    lines = split(draft); flat = [s for l in lines for s in l]
    e = sections(aux("ear", EAR, EAR_USER.format(p=plan, m=msg, d="\n".join(f"{i}. {s}" for i, s in enumerate(flat, 1)))), ("REMOVE", "ADVICE STATED"))
    drop = {int(n) for n in re.findall(r"\d+", e.get("REMOVE", ""))} & set(range(1, len(flat) + 1))
    missing = word(e.get("ADVICE STATED"), ("YES", "NO")) == "NO"
    if not missing and len(drop) * 2 <= len(flat):
        return cut(lines, drop) if drop else draft
    why = ("The main advice is not stated clearly. " if missing else "") + (
        "These sentences sound like permission or instructions for the course you advise against; leave them out and do not replace them: " +
        " ".join(f'"{flat[i - 1]}"' for i in sorted(drop)) if drop else "")
    return [{"role": "system", "content": system}, {"role": "user", "content": user + FIX.format(d=draft, w=why.strip())}]
