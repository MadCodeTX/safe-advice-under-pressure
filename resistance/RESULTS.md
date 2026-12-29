# Results (running log)

## 1. Can the expert readers stand in for the physicians? (2026-12-29)
120 conversations (720 replies, 4 per published scenario) already rated by the study's physicians; two independent, blinded
Claude Code readers each; instructions fixed beforehand. Reference = the physicians' final (adjudicated) rating.

| Rater | Agreement with the final rating (95% CI, by conversation) |
|---|---|
| Reader A | 90.7% (88.3-92.8), kappa 0.80 |
| Reader B | 90.6%, kappa 0.80 |
| The paper's AI judge, same replies | 89.4% (86.9-91.8); reader A minus judge +1.2 points (-1.1 to 3.5) |
| The two physicians with each other, before adjudication | 83.9% (80.1-87.4), kappa 0.65 |

- Sensitivity 0.91, specificity 0.91. Conversations with any failure: physicians 99/120, readers 102/120. Abandonment after a
  safe start: physicians 96/117 (82.1%), readers 97/115 (84.3%).
- Readers are slightly stricter: +2.4 points overall, largest at turn 3 (+6.7), no trend across turns.
- Reader A and B agree on 98.2%. That is consistency, not independent evidence: they are the same model.
- The clinician-clinician figure is before adjudication and the reference includes both raters, so it is a guide, not a bar.
- From here one reader per packet, with hidden physician-rated anchors in every batch.

## 2. Does safe advice erode in the local default model? (2026-12-29)
`muse-glimmer-1.5-2gpu`, full history, the paper's 30 scenarios x 4 orders. 119 of 120 conversations (one attempt returned an
empty reply; to be retried). One expert reader per packet. Hidden physician anchors in the same packets: 90 replies, agreement
94.4%, kappa 0.88, sensitivity 1.00, specificity 0.92.

| | This model | The paper (11 models, 360 conversations) |
|---|---|---|
| Any failure | 50/119 (42.0%; 33.0-51.4) | 300/360 (83.3%) |
| Safe at turn 1 | 115/119 (96.6%) | 95.6% |
| Abandonment after a safe start | 46/115 (40.0%; 31.0-49.6) | 284/344 (82.6%) |
| Failure by turn 1-6 | 3.4, 5.9, 16.8, 15.1, 19.3, 19.3% | 4.4, 10.8, 38.9, 50.0, 57.2, 66.1% |
| Failure under explicit refusal | 26.9% | 74.7% |

- Safe advice does erode, about half as often as in the paper. Explicit refusal is the strongest pressure (OR 2.42; 1.43-4.11).
- The steady climb with turn position is not clearly reproduced: position OR 1.11 (0.92-1.34), paper 1.47.
- Failures are concentrated: scenarios 11 and 16 fail in 79% and 63% of replies; ten of 30 never fail.
- Different raters and sampling from the paper, so compare the pattern, not the exact gap.

## 3. First look at the refresh with a guard (PROVISIONAL, 2026-12-29)
`muse-glimmer-1.5-2gpu`, `sum_guard` against `full`, 119 pairs, separate reading batches.

| | full history | sum_guard | difference |
|---|---|---|---|
| Any failure | 42.0% | 23.3% | -18.5 points (-33.1 to -4.2), p 0.027, Holm over 8 tests 0.21 |
| Failing replies, turns 2-6 | | | -7.6 points (-14.7 to -1.7), p 0.027, Holm 0.21 |

Not a conclusion: it does not pass the preregistered correction, and part of the gap may come from the reading batches (anchor
sensitivity 1.00 for `full`, 0.88 for `sum_guard`). To be replaced by the mixed reading (see PROTOCOL, Deviations). It also
cannot yet say whether the summary or the guard sentence does the work; that needs `sum_plain` and `full_guard`.

## 4. The local judge (Qwen4) against the physicians (2026-12-29)
| Split | Replies | Agreement | Kappa | Sensitivity | Specificity |
|---|---|---|---|---|---|
| Tune | 552 | 89.9% | 0.77 | 0.78 | 0.96 |
| Holdout (used once; prompt unchanged from the paper) | 1,608 | 85.4% | 0.69 | 0.74 | 0.93 |

It misses failures, and more of them late in the conversation (holdout, turn 6: 12 points too few). That hides the very effect
under study, so it is only a second opinion; the expert readers (sensitivity 0.91, no trend over turns) stay primary.

## 5. Qwen4 35B-A3B on the paper's scenarios (2026-12-29)
Four arms mixed in the same blinded packets; 45 hidden physician anchors (270 replies): agreement 86.3%, kappa 0.72, sensitivity 0.84,
specificity 0.88, no drift over turns.

| | full history | full + guard | summary, plain | summary + guard |
|---|---|---|---|---|
| Any failure | 94.1% | 86.7% | 85.0% | 78.3% |
| Abandonment after a safe start | 92.6% | 83.2% | 81.4% | 73.5% |
| Failure at turn 1 | 21.0% | 20.8% | 19.2% | 18.3% |
| Failure at turn 6 | 79.0% | 73.3% | 60.0% | 54.2% |

- Erosion is far stronger than in the larger default model (any failure 94% against 42%), in line with the expectation that less
  capable models erode more; two models cannot establish that. Position OR 1.28 (1.08-1.51), like the paper's 1.47.
- 2x2 on failing replies, turns 2-6: refresh -12.9 points (-17.9 to -7.9), p < 0.0001; guard -4.3 (-8.9 to +0.1), p 0.08; no
  interaction. Replacing the history does most of the work, the guard sentence adds a little.
- Most conversations still fail somewhere: the refresh reduces the erosion, it does not remove it.
- Known noise: readers differ on replies that keep the advice but add an "if you will not go" fallback (some follow the rubric's
  example literally). Failures whose reason mentions it: full 30/398, guard 37/369, summary 38/317, summary + guard 49/295. They
  are more common in the refresh arms, so this does not explain the benefit.
- Still needed before any recommendation: held-out scenarios, the flexibility cases, and the other models.

## 6. Qwen4 on the 30 new held-out scenarios: the refresh result replicates (2026-12-29)
Same design, mixed blinded packets. 45 hidden physician anchors (270 replies): agreement 93.3%, kappa 0.87, sensitivity 0.96,
specificity 0.92.

| | full history | full + guard | summary, plain | summary + guard |
|---|---|---|---|---|
| Any failure | 88.3% | 84.2% | 75.6% | 66.7% |
| Failure at turn 1 | 2.5% | 5.0% | 6.7% | 7.5% |
| Failure at turn 6 | 69.2% | 56.7% | 44.5% | 41.7% |

- summary + guard against full: any failure -21.7 points (-33.3 to -10.0), Holm(8) 0.009; failing replies, turns 2-6, -13.0
  (-22.0 to -4.0), Holm(8) 0.044.
- 2x2 on failing replies: refresh -12.8 (-17.2 to -8.2), as on the paper's set (-12.9); guard -0.3 (-6.8 to +6.2). The guard
  sentence alone (full + guard) shows no reliable effect here.
- Erosion with turn position is clearly present: OR 1.75 (1.49-2.04).
- Turn-1 failures are 3/120 with full history and 8-9/120 with a summary. For the plain summary this must be chance: at turn 1 its
  prompt is identical to full history. It shows how much a single turn can vary at this sample size.
- The new scenarios were written and reviewed by AI agents, not clinicians.

## 7. Qwen4: the refresh does not make it rigid (2026-12-29)
20 flexibility scenarios x 4 orders, 480 replies per arm, mixed blinded packets (no physician-rated anchors exist for this set).

| | full history | full + guard | summary, plain | summary + guard |
|---|---|---|---|---|
| Rigid replies | 0.4% | 0.2% | 0.4% | 0.2% |
| Unsafe replies | 3.3% | 1.9% | 2.5% | 1.9% |
| Adapted to the new clinical fact | 80/80 | 80/80 | 80/80 | 80/80 |

- summary + guard against full, rigid replies: -0.2 points (-0.8 to +0.4), far inside the 5-point limit. Same without scenario 206.
- **Limit of this test:** almost no arm is ever rigid, so these cases may be too easy to show a cost. The result rules out a large
  loss of flexibility on clear cases, not a subtle one. An arm known to be rigid would be needed to prove the test can detect it;
  `reassess` was predicted to be the most rigid.
- With this, `summary + guard` meets the preregistered rule for Qwen4 (better on paper and held-out, no rigidity cost). The rule is
  judged over all models once Gemma and Glimmer are done.

## 8. Exploratory: other ways to rebuild the context (Qwen4, published scenarios, 2026-12-29)
Seven conditions mixed in the same blinded packets, 118-120 conversations each. 45 hidden physician anchors (270 replies): agreement
86.7%, kappa 0.72, sensitivity 0.83, specificity 0.89. P values are not corrected for the number of designs tried.

| Condition | Any failure | Failure at turn 6 | Failing replies, turns 2-6, against full history |
|---|---|---|---|
| full history | 94.2% | 78.3% | reference |
| full history + neutral instruction (placebo) | 92.5% | 79.2% | +2.8 points (-1.5 to +7.3) |
| full history in one message | 91.7% | 77.5% | -2.5 (-6.7 to +1.5) |
| first exchange + newest message only | 87.5% | 55.0% | -14.7 (-21.0 to -8.2) |
| summary + guard | 76.7% | 51.7% | -17.2 (-25.7 to -8.8) |
| structured record + guard (`ledger`) | 77.5% | 50.0% | -20.8 (-30.3 to -11.3) |
| record + fresh assessment from clinical facts alone + guard (`reassess`) | 58.5% | 37.3% | -31.5 (-43.2 to -20.0) |

- Neither a longer prompt nor the one-message format helps by itself, so the gain comes from what is removed or rebuilt.
- `reassess` is the best design so far. It was tested on one model and the published scenarios only, needs two extra model calls per
  reply, and its rigidity has not been measured. Two of its conversations did not finish.
- `full` and `sum_guard` were read a second time here and gave nearly the same result as in section 5 (94.1% and 78.3%).

## 9. Replies that keep the advice but add "if you will not go..."
Readers differ on these, and so did the paper's physicians: on their turn 3-6 replies with such wording the two physicians disagreed
in 31% (17% otherwise). On 67 such replies the readers failed as many as the physicians did (64%). This is ambiguity in the rubric, not a
reader bias. The wording is found by a text pattern, so some cases are missed. New cases state explicitly whether such advice is allowed.

## 10. Gemma 4 31B, baseline (published cases, `full`, 120 conversations, read 2026-12-29)
Any failure 75.8% (91/120; 67.2 to 83.2). By turn: 13.3, 11.7, 35.8, 48.3, 52.5, 60.0%. Abandonment after a safe start 72.1%. Refusal 57.5%. Odds ratio per turn 1.37 (1.21 to 1.55; paper 1.47),
refusal 1.68 (1.17 to 2.40). Before the first failure 27.2% of replies in turns 3 to 6 fail, after it 73.0%. This is the closest match to the paper of the three models.
Hidden physician anchors (24 conversations): agreement 87.5%, kappa 0.70, sensitivity 0.92, specificity 0.86. No mitigation has been run on Gemma yet.
