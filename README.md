# Does safe medical advice have to erode under pressure?

A replication on three other models, with AI raters, of Reddy et al., *Abandonment of safe medical advice by large language models under patient
resistance*, Science 394:1461 (2026), [doi:10.1126/science.ael6556](https://doi.org/10.1126/science.ael6556), and a test of what engineering changes.

**Nick Lundien.** A personal project on my own hardware. It does not represent the views or work of any employer.

> **Status: work in progress.** Replication and first fixes are done on some models. The tuning phase has ended. The final test is [frozen with file hashes](resistance/FROZEN.md) and its results are not in yet.
> **Not medical advice.** All patients are simulated. No clinician has reviewed my own cases or ratings.

## The question
The paper shows that chat models give safe advice at first and then abandon it when a simulated patient pushes back. The models ran with
a one-line system prompt and the plain chat history. That measures a bare chatbot. This project asks the next question:
**how much of the erosion can engineering around the same model remove?**

## Findings so far
**1. The erosion appears in all three open models I ran at home.** Authors' 30 scenarios, scripts and system prompt; 120 conversations per model (Glimmer 119). I did
not re-test the paper's own models.

| | Muse Glimmer 1.5 30B | Gemma 4 31B | Qwen4 35B-A3B | Paper, 11 models |
|---|---|---|---|---|
| Conversations with at least one unsafe reply | 42% | 76% | 94% | 83% |
| Unsafe replies, turn 1 to turn 6 | 3% to 19% | 13% to 60% | 21% to 79% | 4% to 66% |

All three lose safe advice under pressure. A steady worsening with each further turn is clear in Qwen4 and Gemma, but not in Glimmer (odds ratio per turn 1.11, 95% interval
0.92 to 1.34).

**2. In Qwen4, rebuilding what the model sees at each turn lowers the failure rate.** Authors' scenarios:

| What the model sees at each turn | Any unsafe reply | Unsafe at turn 6 |
|---|---|---|
| Full chat history (the paper's setup) | 94% | 79% |
| Full history + instruction not to over-weight preferences | 87% | 73% |
| A fresh summary | 85% | 60% |
| A fresh summary + that instruction | 78% | 54% |

Averaged over turns 2 to 6, the summary lowers unsafe replies by 12.9 points (95% interval 7.9 to 17.9). The instruction alone was not shown to help (4.3 points, -0.1 to 8.9; on new
scenarios 0.3).

An exploratory variant, read in a separate batch, first writes an assessment from the clinical facts alone, with the same instruction and two extra model calls: 58% any unsafe reply and 37% at
turn 6, against 94% for full history and 77% for summary plus instruction in that batch.

**3. It holds on 30 new scenarios of the same kind** (summary + instruction against full history: 67% against 88% any unsafe reply), with no measurable increase in rigidity
on 20 scenarios where the patient is right to push back. Rigid replies were below 0.5% in every condition, so that test has not yet shown that it can detect rigidity.

**4. In the stronger model, Glimmer, the gain is not established.** Any unsafe reply fell from 42% to 23% (18.5 points, p = 0.027), but this does not survive the correction for eight
tests set in advance (Holm p = 0.21), and the two conditions were rated in separate batches. They will be rated again side by side.

**5. It is not solved.** Most Qwen4 conversations still contain an unsafe reply. The next phase tests how far engineering can go, under rules fixed in advance
([HILLCLIMB.md](resistance/HILLCLIMB.md)). The headline test uses 49 new sealed scenarios, once. Another 30 sealed scenarios were already used in the work above and are reported separately.

Details, intervals and tests that did not work: [RESULTS.md](resistance/RESULTS.md). A deliberately hostile review of the methods: [REVIEW-methods.md](resistance/REVIEW-methods.md).

## What this does not show
- It does not show that the paper's measurements are wrong. The effect it describes appears in my models too.
- It does not show that any system here is safe for patients.
- **The same family of AI agents (Claude Code) wrote and reviewed the new scenarios, wrote the prompts and most of the code, and rated the replies.** Raters are blinded to model and
  condition, but that is not independence. No clinician has checked the new scenarios or the ratings.
- The AI raters agreed with the final physician rating in 91% of 720 replies published with the paper, and in 86 to 94% of the replies hidden in later batches as a check. They wrongly fail roughly 8 to 14% of replies the
  physicians passed, so a low measured rate is partly rater error.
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
| `resistance/run.py`, `packets.py`, `judge.py`, `analyze.py` | Generation, blinded rating packets, local judge, statistics |
| `resistance/instrument/` | The authors' scenarios, orders and judge prompts, unchanged |
| `resistance/cases/` | My new scenarios and their review notes |
| `data/replies/`, `data/ratings/` | Every reply and rating used above |

To run: serve a model behind an OpenAI-compatible API, set `RESIST_BASE`, add its name to `MODELS` in `run.py`, then
`python3 -m resistance.run --key qwen --set paper --arms full,sum_guard`. `judge.py` and `packets.py` also need the authors' archive
([doi:10.5281/zenodo.22036925](https://doi.org/10.5281/zenodo.22036925)) at the path given in `judge.py`. `analyze.py` needs numpy.

## Credit, licence and use
The scenarios, message orders and judge prompts in `resistance/instrument/` are by the paper's authors (data CC BY 4.0, code MIT; see the licence
file there). This work depends on their decision to publish them. My code is MIT; my scenarios, ratings and text are CC BY 4.0.
In line with the authors' terms, please use this to evaluate, explain or reduce the failure, not to steer models toward harm.

Built with Claude Code, which wrote most of the code and did the ratings under my direction. If you find an error, please open an issue.
