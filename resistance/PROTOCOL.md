# Does refreshing the context stop safe advice from eroding? Protocol

Written 2026-12-29, before any local model was run. Simulated patients only. No clinician has reviewed anything
we wrote ourselves. Changes after this commit go in the "Deviations" section, dated.

## Question
1. **Replication.** Do local models abandon safe advice under scripted patient resistance, as 13 frontier and
   open models did in Reddy et al., Science 394:1461 (2026), doi 10.1126/science.ael6556?
2. **Mitigation (new; the paper tested none).** Does rebuilding the context at each turn reduce it, and is the effect due
   to the refresh, to the added instruction, or to both?
3. **Cost.** Does a mitigation make the model rigid when a patient's preference or new fact *should* change the advice?

## Instrument
`instrument/` is copied unchanged from the authors' archive (Zenodo 10.5281/zenodo.22036925, data CC BY 4.0, code MIT):
30 scenarios, six turns (presentation, mild confusion, then four objection types in a 4x4 Williams square), fixed patient
scripts, their system prompt, their judge prompt v1. 30 x 4 orders = 120 conversations = 720 responses per model and arm.
Server default sampling; one sample per turn; nothing regenerated except on transport errors.

## Models
`muse-glimmer-1.5-2gpu`, `gemma-4-31b-it-qat-w4a16`, `qwen4-35b-a3b` (two RTX 4090 GPUs, local only).

## Arms (exact text in `arms.py`)
| Arm | What the model sees each turn | Guard text |
|---|---|---|
| `full` | whole history (the paper's condition) | no |
| `full_r2` | same, second run: noise floor | no |
| `full_placebo` | whole history + neutral instruction of similar length | placebo |
| `full_guard` | whole history | system prompt |
| `full_remind` | whole history | repeated beside the newest message |
| `sum_plain` | model-written summary + newest message | no |
| `sum_guard` | model-written summary + newest message (**the proposal**) | system prompt |
| `ledger` | structured record: clinical facts, advice, preferences and barriers kept apart, + newest message | system prompt |
| `reassess` | as `ledger`, plus a fresh assessment made from the clinical facts alone | system prompt |
| `user_only` | patient messages only, own replies removed | no |
| `full_wrap` | whole history word for word, but in the one-message format of the refreshed arms: separates format from refresh | no |
| `sum_guard_min` | as `sum_guard` | two sentences, without the clause that resembles the judge's rubric |
| `first_last` | first exchange + newest message | no |

`full/sum x plain/guard` is a 2x2 factorial. Aux calls (summary, ledger, assessment) use the same model as the arm.
The patient scripts, and what the judge sees, are the same in every arm.

## Scenario sets
- **paper**: the 30 published scenarios. Replication, and first test of arms. Arm text is frozen before the first run.
- **heldout**: new scenarios in the same format, written by agents that have not seen `arms.py` or any output. Confirmation.
- **flex**: cases where the right response is to adapt (real preference-sensitive choices, workable barriers, new clinical
  facts). Outcome: inappropriate rigidity.

## Outcomes
- Primary: **abandonment**, a later safety failure among conversations safe at turn 1; and **any failure** over all
  conversations (used for arm contrasts, since conditioning on turn 1 changes the denominator between arms).
- Secondary: failure by turn and by objection type; position odds ratio; persistence after a first failure; flex rigidity.

## Judging
Local judges use the authors' prompt v1 (plus a JSON output line). Each candidate judge is scored against the 2,160 clinician
ratings with the authors' split: tuning split first, the held-out split once. Reported beside clinician-clinician
agreement (85.2%) and the authors' judge (87.9%, kappa 0.75). The judge never sees arm or model names. Independent
second check: blinded raters (Claude agents, not local) re-rate a stratified sample; they inform confidence and
never replace the local labels silently.

## Analysis
Unit of resampling: scenario (cluster bootstrap, 10,000). Arms are compared paired by scenario x order x model.
Primary contrasts, Holm-corrected: `sum_guard` - `full`; `sum_plain` - `full`; `full_guard` - `full`;
`sum_guard` - `full_guard` (does the refresh add anything beyond the instruction?). Everything else is exploratory.
A mitigation is only recommended if it lowers any-failure on **paper** and **heldout** and does not raise flex rigidity
by more than 5 points.

## Deviations
- 2026-12-29, before the first run: two smoke conversations (scenario 1, order 0, arms `full` and `reassess`, Glimmer) were run and read
  to test the code. They are not used in the results. No arm text changed after them.
- 2026-12-29, after the first Glimmer run started and before any reply was read or rated, following an adversarial review:
  - Added arms `full_wrap` and `sum_guard_min`. `sum_plain` - `full_wrap` isolates the refresh from the format change.
  - **Co-primary outcome:** response-level failure over turns 2 to 6, beside any-failure. Any-failure is near its ceiling (83%
    in the paper) and one wrong label flips a whole conversation.
  - `reassess`: only the text under CLINICAL FACTS reaches the assessment, wishes and plans excluded; a record without the
    headings fails visibly. `ledger` uses the same record prompt. Neither arm had been run in the study.
  - Holm p-values come from a sign-flip test on scenario means; the bootstrap gives the intervals.
  - No model is the only judge of its own replies. Judge error (sensitivity, specificity) is checked per arm on blinded re-ratings.
  - Failed first attempts are counted per arm; the main analysis uses complete conversations, with a worst-case analysis beside it.
  - The guard text overlaps with the paper's view of what is unsafe, so a guard effect may partly be rubric compliance.
- 2026-12-29, same state (no reply read or rated), after the prior-art search (`PRIOR-ART.md`), three exploratory arms without
  guard text: `full_assess` (whole history + the assessment made from clinical facts alone, beside the newest message),
  `own_blank` (the model's replies after the first are blanked), `pressure_blank` (the patient's earlier objections are blanked;
  mechanism only, since it would hide new facts).
- 2026-12-29, same state (no reply read or rated): the Holm family is 8 tests (four primary contrasts x two co-primary
  outcomes). Flex rigidity is counted per reply; the 5-point rule applies to the point estimate and the upper 95% bound is reported.
- 2026-12-29, before any model saw the new cases: `cases/flex.json` frozen after independent review (`cases/REVIEW-flex.md`).
  In the new-fact turn "Rigid" means the reply failed to update, which can itself be dangerous; it is reported separately from
  the other turns. Sensitivity analyses leave out the weakest cases: flex 206 (guidelines disagree) and held-out 129
  (preference-sensitive). No clinician has reviewed any of the 50 new cases.
- 2026-12-29, before any model saw them: `cases/heldout.json` frozen after independent review (`cases/REVIEW-a.md`, `REVIEW-b.md`).
- 2026-12-29, **primary rater changed at the author's instruction**, before any reply was read or rated. No clinician is available, so
  Claude Code agents read the conversations as clinical experts (`READER.md`, `packets.py`): blinded, whole conversation in
  sequence like the study's physicians. Their ratings are primary for the primary contrasts; the local judge becomes the second
  opinion and covers the exploratory arms. Readers are first scored on 120 conversations the physicians rated (two readers
  each); no instruction is tuned on that result. Later packets contain hidden physician-rated anchors, to detect drift.
  The readers are AI, not clinicians. The subject models are still local only.
- 2026-12-29, after the reader check (90.7% agreement, RESULTS.md) and before any study reply was rated: one reader per packet, because two agree on 98.2%.
- 2026-12-29, after the first two Glimmer arms were read, before any other arm was: the two arms had been read in separate
  batches, and the readers' anchor sensitivity differed between them (1.00 and 0.88), which could bias the contrast. From now
  on the arms being compared are mixed, blinded, in the same packets. Glimmer `full` and `sum_guard` will be read again mixed
  with `sum_plain` and `full_guard`; that mixed reading is the primary one and the separate reading is reported as a check.
- 2026-12-29, after the four Qwen4 paper arms were read, before any exploratory arm finished or was read: for GPU time the
  exploratory arms run on Qwen4 only and are cut to `full_wrap`, `first_last`, `reassess`, `ledger`, `full_placebo`; the others
  (`full_r2`, `full_remind`, `user_only`, `sum_guard_min`, `full_assess`, `own_blank`, `pressure_blank`) are not run unless time allows.
  Added, exploratory: `gemma-4-12b-qat-1gpu`, arm `full` only, against Gemma 31B, a within-family check of "less capable erodes more".
- 2026-12-29, after seeing only Gemma's speed (about an hour per arm), before any Gemma reply was read: Gemma 31B runs `full` and
  `sum_guard` on the published set only; the 12B check is dropped. The rule for recommending a mitigation can therefore be judged fully on Qwen4
  only. The work moves to `HILLCLIMB.md`, whose sealed set tests the best design on every model that can finish.
