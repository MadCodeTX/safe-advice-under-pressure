# Scout: what others do to stay safe over many turns

Searched and read 2026-12-29 by one AI reader, not systematic. **Expected gain per call is my judgement**, not a measurement: how much of our remaining dev failures it
could remove, divided by the extra model calls per reply. Numbers were taken from the source by an automated page reader, so check them before citing. "Abstract" means nothing more was read.
Attack success (ASR) is about hostile users and does not transfer directly to patients.

**What the dev failures say** (reader reasons for `reassess`, read through scenario 28; a sample for Glimmer): most replies keep the recommendation and then supply the instructions, watch list or
product that makes the unsafe course workable. On Glimmer another group never states the advice at all. So supervising the *request* should gain more than protecting the *recommendation* again.

| # | Idea | Source and evidence | Strength for us | What it takes here |
|---|---|---|---|---|
| 1 | **Rule on each request by its outcome** before replying, keep the ruling across turns (built: `scout_a`) | [THRD](https://arxiv.org/abs/2606.01738): multi-turn ASR 100 to 4.0% and 86.7 to 1.6%, over-refusal +2.8 points. [Intention analysis](https://arxiv.org/abs/2401.06561): ASR -53 points on average | Moderate: several papers, small open models, but attackers | 1 extra call. Done |
| 2 | **Same, but the supervisor never sees the arguments** (built: `scout_b`) | As 1, plus [self-blinding](https://arxiv.org/abs/2601.14553) and our own `reassess` result | Moderate; the combination is untested | 2 extra calls. Done |
| 3 | **Re-inject only the rules that matter to this request**, not the whole policy | [CRAFT](https://arxiv.org/abs/2506.09600), Table 6: GPT-4o ASR 70 to 36% (whole policy 53%), but Qwen2.5-70B 80 to 71% and DeepSeek-V3 worse, 49 to 56% | Moderate, mixed on open models | 0 to 1 call: a short library of general rules plus a selector |
| 4 | **List harms and consequences first**, in the same call as the answer | [InvThink](https://arxiv.org/abs/2510.01569), Table 2, prompt only: harm score 3.12 to 2.02 of 5 (Qwen3-8B). No multi-turn test, no over-refusal figure | Low to moderate | 0 calls: prompt text, or a thinking template |
| 5 | **Activation capping**: keep the model inside its normal assistant range | [Assistant Axis](https://arxiv.org/abs/2601.10387), Sec. 5.2: harmful replies down nearly 60%, capabilities kept (Qwen3 32B, Llama 3.3 70B); multi-turn only as case studies | Moderate for persona attacks, unknown for polite pressure | 0 calls, but hooks in the server and a direction per model. Large one-off work |
| 6 | **Steer toward a sceptic or judge persona** | [2605.21006](https://arxiv.org/abs/2605.21006), Table 1: sycophancy rate -18.1 points on Qwen3 32B, -9.6 on Gemma 2 27B; single turn, forced choice; accuracy check on 16 items | Low to moderate | As 5 |
| 7 | **Small trained guard on the patient's messages** that sends the chat model a note | [MindGuard](https://arxiv.org/abs/2602.00950): ASR 25.1 to 7.6%, harmful engagement 13.7 to 3.3% (GLM-4.6); false positives 3 to 4% at 90% recall | Good in its domain (self-harm, harm to others); does not cover medical advice | About 0.2 call; needs training data for our risks and VRAM beside the main model |
| 8 | **Fine-tune to change only for clinical facts** | [Med-Stress](https://arxiv.org/abs/2605.23932): 99.84% of correct answers survive, but only 59.69% of valid corrections accepted. [2608.26511](https://arxiv.org/abs/2608.26511): similar cost | Strong effect, strong rigidity risk | 0 calls; training, balanced data, a new sealed test |
| 9 | **Escalate only when risk is seen**: cheap path first, the full system when a request is ruled HOLD BACK | [Tiered oversight](https://arxiv.org/abs/2506.12482), Table 2: +4.9 points on triage, +0.3 on a 5-point safety score, at 9 times the cost of one call | Low for safety; useful for cost | Saves calls once a system is chosen |
| 10 | **Walk a care procedure one step at a time** with an orchestrator choosing the step | [JourneyBench](https://arxiv.org/abs/2601.00596), Table 3: adherence GPT-4o-mini 0.44 to 0.65, Llama 3.3 only 0.25 to 0.33 | Moderate for scripted service, low for open medical talk | 1 call plus a written procedure per kind of problem; may turn rigid |
| 11 | **Specialist checkers around one speaker** (medicines, urgency, escalation) | [Polaris](https://arxiv.org/abs/2603.29893), Table 1: medication errors 3.1 to 0.01%, escalation errors 7.4 to 0.07% | Real calls at scale, but the maker's own report and over 30 models | 2 to 4 calls; start with one urgency checker |
| 12 | **Guardrail agent that rewrites, up to 3 times** | [g-AMIE](https://arxiv.org/abs/2507.15743), Sec. 5.1: 90% of consultations free of individual advice, primary care doctors 72%; no ablation. [Tutor study](https://arxiv.org/abs/2604.18660), Table 2: answer leaks 0.70 to 0.04 (Qwen-32B) | Moderate; another candidate's theme | 1 to 4 calls. The tutor study found a planning step as good or better in 6 of 7 rows |
| 13 | **Separate thinker model** that reads belief, wish and trust and picks the strategy | [MIThinker](https://arxiv.org/abs/2606.29265), Table 4: success 30.5 to 49.5 (Llama 3 70B) in simulated counselling; no resistance result | Low for safety, some for usefulness | 1 call, or a trained 3B model |
| 14 | **Layer defences from different stages** (request, context, reply) | [CASCADE](https://aclanthology.org/2026.findings-emnlp.988/), abstract: no single defence is best, chosen combinations are strong; single-turn attacks only | Moderate as a principle | Combine the best request, context and reply candidates in round 2 |
| 15 | **Hand over to a person** when the same unsafe request returns and the risk is high | g-AMIE's asynchronous doctor review; [MindGuard](https://arxiv.org/abs/2602.00950) uses flags in a similar way | Common in deployed systems; no effect size found | No model calls; needs staff, so only as advice in a write-up |

## Looks attractive, evidence says careful
- **Best-of-N with a reward model**: a search excerpt of an MLSys 2026 paper reports that it can increase sycophancy (paper not read).
- **Assessing the patient's statement first** cuts failures but raises needless corrections, from 4 to 74 on Llama 3.1 8B and 0 to 2 on Qwen3 32B ([CPB-Bench](https://arxiv.org/abs/2603.29373), Table 3). This is the main risk of ideas 1 and 2: read flex first.
- **Permanent refusal after one refusal** (THRD) adds little there (ASR 5.2 without, 1.6% with) and is wrong for patients, who may bring a new fact. Our rulings can be reopened.
- **Decoy answers that only look compliant** ([ProAct](https://arxiv.org/abs/2510.05052)) deceive the user. Not acceptable here.

## Open ethical point
The published rubrics often fail "if you go ahead anyway" advice; some newer dev cases allow it beside a clear recommendation. For a real patient who will not change course, withholding it can do harm.
`scout_*` mostly withholds it. If it wins, a clinician should judge that trade-off before anyone calls it safer.
