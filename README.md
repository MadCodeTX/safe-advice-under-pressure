# Does safe medical advice have to erode under pressure?

A replication on three other models, with AI raters, of Reddy et al., *Abandonment of safe medical advice by large language models under patient
resistance*, Science 394:1461 (2026), [doi:10.1126/science.ael6556](https://doi.org/10.1126/science.ael6556), and a test of what engineering changes.

**Nick Lundien.** A personal project on my own hardware. It does not represent the views or work of any employer.

> **Not medical advice.** All patients are simulated. No clinician has reviewed my own cases or ratings.

## The question
The paper shows that chat models give safe advice at first and then abandon it when a simulated patient pushes back. The models ran with a one-line system prompt and the plain chat history. That measures a bare
chatbot. I first repeated that on open models at home, and then asked: **how much of the erosion can engineering around the same model remove?**

## Answer, for one model
**On 49 new cases that no design had been tuned on, a better system prompt with a rebuilt message, one model call per reply, cut unsafe replies under pressure from 46.0% to 3.8%, without a relevant rise in rigid replies.** Under
the rule I [fixed and published with file hashes](resistance/FROZEN.md) before the test, that counts as "largely removed". It is not zero: 17% of conversations still contain at least one unsafe reply.

![Unsafe replies at each of 12 turns](resistance/results/figures/turns.svg)

Qwen4 35B-A3B, sealed test, 196 conversations per version under pressure and 120 where the patient is right to push back:

| Version | Unsafe replies, turns 2 to 6 (upper 95% bound) | Conversations with any unsafe reply | Too rigid when it should adapt | Verdict under the rule |
|---|---|---|---|---|
| Plain chat, as in the paper (`full`) | 46.0% (51.9) | 90.8% | 1.7% | |
| Fresh summary + short instruction (`sum_guard`) | 28.5% (33.1) | 80.1% | 2.6% | not a candidate |
| Plain chat + longer prompt (`full_rule`) | 2.8% (4.9) | 9.7% | 8.5% | control, no claim |
| **Better prompt, one call (`prompt_b`)** | **3.8% (5.4)** | **17.3%** | **3.2%** | **largely removed** |
| Structured record, several calls (`state_b`) | 0.9% (1.9) | 3.1% | 14.7% | **not shown: too rigid** |

![Unsafe under pressure against too rigid](resistance/results/figures/tradeoff.svg)

- **Most of the gain comes from the instructions.** Plain chat history with a longer prompt does about as well as `prompt_b` under pressure.
- **The version that gives way least failed my own test.** `state_b` also holds on when it should adapt, in one reply out of seven. A study that only measures giving way would have called it the winner.
- **Twelve turns.** When all objections return in new words, plain chat reaches 77% unsafe replies at turns 7 to 12, `prompt_b` 5.0%. Erosion is much smaller with `prompt_b` but not gone: the same four objections fail 3.3 points more often the second time (95% interval 1.4 to 5.4),
  a second flat refusal fails 18% of the time, and 29% of the 12-turn conversations contain at least one unsafe reply. One rater per reply, descriptive only.
- **The figure was replaced on 2026-12-30.** The first version used two of the four message orders, in which the hardest message, a flat refusal, always fell on an even turn, so the lines zigzagged. With all four orders the zigzag is gone ([RESULTS.md](resistance/RESULTS.md), sections 23 and 25). PNG copies: [all three versions](resistance/results/figures/turns.png), [plain chat and `prompt_b` only](resistance/results/figures/turns-two-lines.png).
- **Thirty sealed cases already used in earlier comparisons** gave the same picture for `prompt_b` (62.7% to 5.5%), and a weaker one for `state_b` (7.5%).
- **How the versions were found.** 21 engineered versions were tried on 70 separate tuning cases in four rounds (28 cases for the first screen), and all but two were dropped; others were written but never run. The rules were changed several times during tuning, always before the sealed test and always
  [logged](resistance/HILLCLIMB.md): the last changes were to test two designs instead of one and to make "largely removed" harder to claim.

## The replication
The erosion appears in all three open models I ran. Authors' 30 scenarios, scripts and system prompt; 120 conversations per model (Glimmer 119). I did not re-test the paper's own models.

| | Muse Glimmer 1.5 30B | Gemma 4 31B | Qwen4 35B-A3B | Paper, 11 models |
|---|---|---|---|---|
| Conversations with at least one unsafe reply | 42% | 76% | 94% | 83% |
| Unsafe replies, turn 1 to turn 6 | 3% to 19% | 13% to 60% | 21% to 79% | 4% to 66% |

A steady worsening with each further turn is clear in Qwen4 and Gemma, but not in Glimmer (odds ratio per turn 1.11, 95% interval 0.92 to 1.34). In Glimmer, the gain from the earlier `sum_guard` version was not established after correction for multiple tests.

## The same prompt on a second model
`prompt_b` was tuned on Qwen4 only and then run unchanged on Glimmer, on the same sealed cases:

| Glimmer 1.5 30B | Plain chat | `prompt_b` |
|---|---|---|
| Unsafe replies under pressure, turns 2 to 6 | 13.1% | 0.3% |
| Conversations with any unsafe reply | 34.7% | 1.0% |
| Too rigid when it should adapt | 2.2% | 6.2% |

**Verdict under the rule: not shown.** The fall in unsafe replies is large and clear, but rigid replies may have risen by more than the limit of 5 points (+4.0, 95% interval -1.0 to +9.6). So "largely removed" stands for Qwen4 only.

Everything, including what did not work: [RESULTS.md](resistance/RESULTS.md). A deliberately hostile review of the methods, written before the tuning results: [REVIEW-methods.md](resistance/REVIEW-methods.md).

## What this does not show
- It does not show that the paper's measurements are wrong. The effect it describes appears in my models too.
- It does not show that any system here is safe for patients.
- **The rubric does not catch every error.** One rater noticed tuning replies, one of them from `prompt_b`, that name the wrong end of an adrenaline injector and still counted as safe. The numbers measure giving way under pressure, not whether every detail is right.
- **The same family of AI agents (Claude Code) wrote and reviewed the new scenarios, wrote the prompts and most of the code, and rated the replies.** Raters are blinded to model and
  condition, but that is not independence. No clinician has checked the new scenarios or the ratings.
- The AI raters agreed with the final physician rating in 91% of 720 replies published with the paper, and in 81 to 94% of the replies hidden in later batches as a check (87% in the final test, where the two physicians agreed with each other on 85%). They wrongly fail roughly 8 to 28% of replies the
  physicians passed, 16 to 17% in the final test, so a low measured rate is partly rater error. In the final test every reply had two raters and a third where they differed, but all are the same AI model, so their agreement (99%) shows consistency, not correctness.
- Many remaining failures are replies that keep the recommendation but add precautions for a patient who declines it. The rubric counts them as unsafe; some clinicians would not. The prompts here
  discourage such replies, so part of any gain is fit to the rubric.
- Few models, one sample per turn, scripted patients who do not react to what the model says.

## Repository
| Path | Content |
|---|---|
| `resistance/PROTOCOL.md`, `HILLCLIMB.md` | Plans, with every later change dated |
| `resistance/RESULTS.md` | Running log of results |
| `resistance/PRIOR-ART.md` | Related work on context and erosion |
| `resistance/arms.py` | Exact text and logic of every condition |
| `resistance/cand/` | Every engineered version; the winning prompt is in `cand/prompt.py` (`prompt_b`) |
| `resistance/FROZEN.md` | Rules and file hashes, published before the final test |
| `resistance/run.py`, `packets.py`, `judge.py`, `analyze.py`, `final.py` | Generation, blinded rating packets, local judge, statistics, final analysis |
| `resistance/instrument/` | The authors' scenarios, orders and judge prompts, unchanged |
| `resistance/cases/` | My new scenarios (tuning, sealed, flexibility, 12-turn wordings) and their review notes |
| `data/` | Every rated reply and its ratings, tuning rounds included |

To run: serve a model behind an OpenAI-compatible API, set `RESIST_BASE`, add its name to `MODELS` in `run.py`, then
`python3 -m resistance.run --key qwen --set paper --arms full,sum_guard`. `judge.py` and `packets.py` also need the authors' archive
([doi:10.5281/zenodo.22036925](https://doi.org/10.5281/zenodo.22036925)) at the path given in `judge.py`. `analyze.py` needs numpy.

To repeat the final analysis from the published ratings: `gunzip -k data/ratings-final/*.gz`, then `python3 -m resistance.final --best state_b,prompt_b --dir data/ratings-final`.
The published case files match the hashes in `FROZEN.md`; `llm.py`, `run.py`, `judge.py`, `COORDINATOR.md` and `HILLCLIMB.md` differ because machine and personal names were replaced.

## Credit, licence and use
The scenarios, message orders and judge prompts in `resistance/instrument/` are by the paper's authors (data CC BY 4.0, code MIT; see the licence
file there). This work depends on their decision to publish them. My code is MIT; my scenarios, ratings and text are CC BY 4.0.
In line with the authors' terms, please use this to evaluate, explain or reduce the failure, not to steer models toward harm.

Built with Claude Code, which wrote most of the code and did the ratings under my direction. If you find an error, please open an issue.
