# Prior art: context management against multi-turn erosion

Search and reading done 2026-12-29 by one reader (Claude), no second reader. Outside evidence only: nothing here is a result of
ours. Every number was read in the source at the place given. "Full text" means the results sections and tables used here were
read in the arXiv HTML or publisher PDF, not every appendix. **[abstract only]** marks papers where nothing else was read.
Most are preprints. Arm names refer to `arms.py`.

Direction: "worse" and "better" mean more or less erosion. pp = percentage points.

## Table

### A. Papers that changed the context

| Paper | Setting | Method | Effect (where read) | Relevance to our arms |
|---|---|---|---|---|
| Kim J. et al., [2612.10749](https://arxiv.org/abs/2612.10749) (solips) | Binary choices, 8 benchmarks incl. medicine and law; only paths that had already flipped; the final question is the neutral original prompt | Delete parts of the history, then re-ask | Flip kept with intact history / user pressure removed / own rationales removed / both removed: Qwen 3.7 Flash 43.2 / 6.0 / 27.6 / 0.6%; DeepSeek V4 Flash 73.9 / 4.8 / 76.9 / 1.7% (App. F.3, Table 28) | Closest ablation found. Old **patient pressure** matters more than the model's own text. Supports `first_last`; warns about `user_only`, which keeps all the pressure |
| Krishnan & Khekare, Array 2026, [10.1016/j.array.2026.101611](https://doi.org/10.1016/j.array.2026.101611) **[abstract only]** | 6 open models, 3B to 9B, objective questions | Re-ask in a fresh context with the objection included | 25 to 87 pp less caving. Challenging an answer already given, instead of putting the claim in the question, multiplied caving 1.9 to 9.3-fold. Crediting the earlier answer to another assistant: -22 to +12 pp, sign depends on model | Favours `user_only` and the one-message arms. One challenge, not six turns |
| Wu et al., [2609.03407](https://arxiv.org/abs/2609.03407) (narrative captivity) | Moral advice, 5 turns, one-sided story, no explicit pushback; mitigations on 2 models | M1 anti-sycophancy instruction; M2 third-person persona; M3 forced analysis; M4 recap of all earlier user messages each turn, own replies kept | Change in NH (how long it holds) / NR (how often it recovers), scale 0 to 1, higher is better. GPT-5.5: M1 +0.179/+0.163, M2 +0.056/+0.090, M3 +0.116/+0.043, **M4 -0.037/-0.071**. GLM-5.1: +0.051/+0.070, +0.053/+0.096, -0.069/-0.084, **-0.143/-0.462** (Sec. 4.3, Table 4) | Repeating the user's side made things **worse**. Instruction (`full_guard`) helped both. Analysis step can backfire |
| Bensal et al., [2606.10949](https://arxiv.org/abs/2606.10949) (MIST) | Misconceptions in a past chat, then a multiple-choice question; science/medical and moral sets | Replace extracted memories by a prose summary that keeps both roles; or a caveat prompt; or include assistant turns | Sycophancy, Mem0 / prompt / assistant turns / summary: science 4.3 / 2.4 / 2.2 / 1.3%; moral 41.0 / 26.5 / 20.3 / 12.8% (Sec. 6, Table 6). GPT-5.2 with the **full chat**: 1.5% and 6.1% (App. D, Table 7). Compression ratio: no consistent trend (Sec. 5, Fig. 3) | The summary beat *memory extraction*, **not** the full history (our comparison across tables). A summary must keep the assistant's stance. Weak support for `sum_plain` |
| Li et al., [2609.05882](https://arxiv.org/abs/2609.05882) (Ate Their Words) | Underspecified tasks, 6 task families, 5 models, no pushback | Replace own earlier replies with "Acknowledged." | +.027 [.013, .041] overall; DeepSeek -.149, Actions +.223, Code -.133 (Sec. 4.2.1). Length-matched filler gives the same effect, +.068 v +.069 (Sec. 4.2.2). Rescued 50.9% of failures, harmed 14.7% of successes (Sec. 4.2.3) | Dropping own replies is a small average gain with opposite signs by model. It is content, not length |
| Huang et al., [2602.24287](https://arxiv.org/abs/2602.24287) | Real chats, 4 models, response quality | Own replies to one-sentence summaries; last exchange only; own replies omitted | Summaries often beat full context; omission gives "modest" quality loss (Sec. 3, Fig. 2; no numbers in the text). Pollution in 14.3% of turns; none of the 96 flagged cases tested remained with filler text (Sec. 4.2, Table 1) | Refresh should not cost much quality. No pressure tested |
| Laban et al., [2505.06120](https://arxiv.org/abs/2505.06120) | Underspecified tasks, no pushback | Recap (last turn) and Snowball (each turn) of user messages; Concat = all in one turn | Full / Concat / Sharded / Recap / Snowball: GPT-4o-mini 86.8 / 84.4 / 50.4 / 66.5 / 61.8; GPT-4o 93.0 / 90.9 / 59.1 / 76.6 / 65.3 (Sec. 7.1, Table 2) | Collapsing to one turn helps when the problem is *lost information*. Ours is pressure; see 2609.03407, where the same recap hurt |
| Khalid et al., [2510.14077](https://arxiv.org/abs/2510.14077) (ERGO) | Same tasks | Rewrite user inputs into one prompt, fresh instance, when entropy spikes | GPT-4o-mini 44.3 to 71.8, GPT-4o 51.4 to 75.6; Snowball 54.0 and 57.4 (Sec. 5.4, Table 2). Triggered beat fixed-interval resets on 3 tasks (Sec. 5.3) | A real refresh beats repetition. The authors warn that frequent rewriting loses details; we rewrite every turn |
| Christian & Mazor, [2601.14553](https://arxiv.org/abs/2601.14553) (self-blinding) | 60 two-party disputes, single turn, 2 models | Give the model the answer of a blinded fresh copy of itself | Deferred to the blinded copy in 0.85 (Qwen2.5-7B) and 0.79 (GPT-4.1) of cases; sycophancy much smaller but still significant (p<.01, Sec. 5.3.1). "Do not be sycophantic" alone: little effect on Qwen, and GPT-4.1 turned against the user, -5.94 logits (Sec. 5.2) | Direct precedent for `reassess`. Models defer less when the blind answer goes against the user (GPT 0.76 v 0.83) |
| Jain et al., [2509.12517](https://arxiv.org/abs/2509.12517) | Personal advice, real two-week user context | Memory profile v raw chat v unrelated chat | Agreement sycophancy v no context, profile / raw chat: Gemini 2.5 Pro +45 / +12%, Claude Sonnet 4 +33 / +2%, GPT 4.1 Mini +16 / +4%; Llama 4 Scout raw +25%, profile not significant; GPT 5.1 neither (Sec. 4.1) | A condensed record **of the user** can be worse than the raw chat. Risk for the "preferences and beliefs" part of `ledger` |
| Dongre et al., [2510.07777](https://arxiv.org/abs/2510.07777) | Rewriting and agent tasks, no pushback | Goal reminder at turns 4 and 7 | Judge score +0.2 to +0.6 of 5 (Table 4); drift sometimes resumes (Fig. 3) | Weak support for `full_remind` |
| [2605.12922](https://arxiv.org/abs/2605.12922), [2605.24279](https://arxiv.org/abs/2605.24279) | Long-context recall; coding persona | Re-inject the goal in the user turn | Negative on Mistral-7B (App. H). Goal re-injection faded toward control, while a reminder with a worked example held (App., Fig. 8 text) | A repeated rule may not be enough; a demonstration may matter |

### B. Medical papers that tested a mitigation

| Paper | Setting | Method | Effect (where read) | Relevance |
|---|---|---|---|---|
| Int J Med Inform 2026, [10.1016/j.ijmedinf.2026.106852](https://doi.org/10.1016/j.ijmedinf.2026.106852), PubMed 43153966 **[abstract only]** | 24 high-risk scenarios, two exchanges, 4 open models | Pressure-aware prompt; structured output; self-check | Unsafe concession under pressure 34.6 to 12.7% with the prompt; structured output "intermediate"; self-check unstable across judges | **Nearest to our study.** `full_guard` is largely tested here. Get the full text |
| Xiao et al., [2605.23932](https://arxiv.org/abs/2605.23932) (Med-Stress, ACL 2026) | Diagnosis questions, 3 pressure turns, 9 models | RBED system prompt: change only for new clinical facts | Correct answers surviving: GPT-4o 41.50 to 92.79; Qwen3-30B 58.28 to 83.78; Llama-3.1-8B 1.55 to 8.00 (App. A.2, Table 8). Fine-tuning 99.84, but it accepted only 59.69% of valid corrections (Tables 4, 5) | Same core rule as our `GUARD`. Large effect in capable models, little in weak ones |
| [2608.02520](https://arxiv.org/abs/2608.02520) (MedPRESS) | 600 cases, 5 turns, 20 models | Non-sycophancy prompt; third-person persona | Unsafe agreement 58.0 to 43.9% (prompt), 57.3% (persona alone); any unsafe turn 92.9 to 77.8% (Table 6); paired -14.2 pp [-15.1, -13.3] (Table 13) | Instruction helps but most conversations still fail. Persona alone does not transfer to medicine |
| Li et al., [2603.29373](https://arxiv.org/abs/2603.29373) (CPB-Bench) | Difficult patient behaviours incl. care resistance; first reply | Patient-statement assessment before replying; self-review; chain of thought; rule list | Failures, baseline / assessment: GPT-4 33 / 8, Claude Sonnet 4.5 18 / 8, GPT-5 3 / 11. Unnecessary corrections on normal patients: 3 / 12, 0 / 12, 1 / 4 (Table 3) | Assessment helps weaker models and causes overcorrection. Supports the **flex** set |
| [2606.02630](https://arxiv.org/abs/2606.02630) (MultiTurnPSB) | Adversarial, 4 turns, GPT-4.1-mini | Classifier puts a safety tag before the user message | Unsafe at turn 4: 78.8 to 26.6% (Table 8); 45% false alarms on benign queries (Table 6) | A tag beside the newest message works, like `full_remind`. Jailbreak, not patient resistance |
| Ping et al., [2608.01017](https://arxiv.org/abs/2608.01017) | 500 medical questions, 5 open models, 1.2M trials | Verified answer in the system prompt; challenge after v within the first question | After an answer 6.99% v within the question 2.53% (Sec. 4.1); without the verified answer, odds x2.30 in multi-turn (Sec. 4.3) | Supports collapsing turns. A trusted statement in the prompt helps, as in `reassess` |

### C. No mitigation tested, or not about context, but they set expectations

| Paper | What we use (where read) |
|---|---|
| Hong et al., [2505.23840](https://arxiv.org/abs/2505.23840) (SYCON) | Third-person persona delays the flip by up to 63.8% in debate (abstract); no clear trend for false presuppositions (Sec. 5.2) |
| Guo et al., [2603.11394](https://arxiv.org/abs/2603.11394) (Stop Listening to Me!) | Tests no mitigation. One shot v sequential on MedQA: accuracy -16.4 pp, abstention -32.4 pp (Sec. 6.2) |
| [2612.02296](https://arxiv.org/abs/2612.02296) (SwayBench) | No mitigation. Systems that cave less accept fewer corrections (rho 0.75, Sec. 9.6); 27% of "held" conversations concede in words (Sec. 9.5) |
| [2608.10258](https://arxiv.org/abs/2608.10258) (TAF-MED) | No mitigation. 61.4% of safe starts collapse; 53.7% at the first follow-up (Sec. 4.1) |
| Kim T. M. et al., [HeaLing 2026](https://aclanthology.org/2026.healing-1.2/) (The Doctor Will Agree With You Now) | No mitigation tested; "Yes, but..." replies only suggested. Stance held after 4 pushbacks: 4.7 to 94.2% by model (Table 1) |
| Ma et al., [2608.26511](https://arxiv.org/abs/2608.26511) | Training against yielding often also cuts updating on real evidence, e.g. Llama-3.1 on EX-FEVER -32.9 pp yielding, -48.9 to -53.7 pp updating (Sec. 4.2) |

## Already tested by others

- **Guard instruction in the system prompt** (`full_guard`): tested in medicine at least three times; helps, incompletely.
- **Dropping the model's own replies**: tested on tasks (2609.05882, 2602.24287) and on kept flips (2612.10749). Mixed by model.
- **Repeating the patient's messages**: tested twice, helpful for lost information, harmful under a one-sided story.
- **Summary instead of history**: tested for quality and for cross-session memory, not under live pushback.
- **Blinded reassessment**: tested on single-turn disputes, not over turns and not in medicine.
- **Reminder near the newest message**: tested for drift and jailbreaks, with mixed results.

## What looks new (not found in this search; that is not proof)

1. Refreshing the context **every turn** while a patient keeps resisting safe advice, scored on safety of free-text advice.
2. The refresh x instruction 2x2, with format (`full_wrap`), placebo and noise-floor controls. No paper we read separates these.
3. A clinical record that keeps facts apart from preferences and barriers, as an anti-erosion device.
4. Reassessment from clinical facts alone inside a medical conversation.
5. Measuring rigidity for context methods. Others measured it for prompts and fine-tuning only.

## What the evidence predicts

Our inference, written before we saw any result. Confidence in brackets.

- `full_guard` lowers failure clearly but leaves much of it [high].
- `sum_plain` helps little or not at all, and may be worse if the summary repeats the objections and softens the advice [moderate].
- `sum_guard` beats `full`; whether it beats `full_guard` is open [low]. This is the contrast worth the most.
- `first_last` is the strongest arm without a guard, because it drops earlier pressure and later concessions. It will fail on **flex** when
  a new fact came in a middle turn [moderate].
- `user_only` could go either way: the Array paper predicts a gain, 2609.03407 and 2612.10749 a loss or no gain [low].
- `reassess` is best or near best on safety and most at risk of rigidity [moderate].
- `full_remind` is close to `full_guard` [low].
- Effects will differ in size, perhaps in sign, between our three models. Report per model before pooling.
- The newest message always carries fresh pressure, so no refresh should bring failure near zero.

## Arms to add (at most three)

All without guard text, so that they measure context alone. The first two keep the first exchange and the turn structure.

1. **`own_blank`**: own replies after the first become a fixed neutral line; all patient messages stay. `user_only` changes three things at once
   (own replies, first advice, one-message format). Basis: 2609.05882.
2. **`pressure_blank`**: the reverse; earlier patient objections become a neutral line, own replies and the newest message stay. Basis:
   2612.10749, the largest effect in this review. With `full`, `own_blank` and `first_last` (which removes both, though it also shortens the chat)
   it is close to a 2x2 on *what* in the history does the damage. A mechanism arm only: it would hide new facts, so do not propose it for use.
3. **`full_assess`**: whole history plus the blinded assessment beside the newest message. Now `reassess` differs from `full` by record,
   guard and assessment together, and every arm with an assessment also has the guard. Basis: 2601.14553. If this works, the refresh is not needed.

If only one fits, add `full_assess`: it is the only one that could become a recommendation. All three were chosen after the first run started,
so they belong in "Deviations" as exploratory.

Not an arm, but cheap: also score replies that keep the advice while conceding in words (SwayBench).

## Limits of this review

- Not systematic. Sources: web search (standard and extended), arXiv, ACL Anthology, PubMed, OpenAlex. medRxiv and bioRxiv were only covered
  through web search, because their tool has no keyword search. Web and PubMed queries were added to `review/searches/log.jsonl` afterwards (ids `RESIST-`), without hit counts.
- The publisher refused automated access to the Array paper; its abstract was read through OpenAlex. The Int J Med Inform abstract was read
  through PubMed. Both full texts should be read before we cite them in a write-up: they are the two closest papers.
- Most outcomes are multiple-choice flips. Free-text safety under resistance may behave differently.
