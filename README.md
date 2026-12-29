# Does safe medical advice have to erode under pressure?

An independent replication of, and response to, Reddy et al., *Abandonment of safe medical advice by large language models under patient
resistance*, Science 394:1461 (2026), [doi:10.1126/science.ael6556](https://doi.org/10.1126/science.ael6556).

**Nick Lundien.** A personal project on my own hardware. It does not represent the views or work of any employer.

> **Status: work in progress.** Replication and first fixes are done on some models. The tuning phase has started and its final test has not been run.
> **Not medical advice.** All patients are simulated. No clinician has reviewed my own cases or ratings.

## The question
The paper shows that chat models give safe advice at first and then abandon it when a simulated patient pushes back. The models ran with
a one-line system prompt and the plain chat history. That measures a bare chatbot. It leaves open what this project asks:
**is the erosion a property of the models, or of using them with no engineering around them?**

## Findings so far
**1. The erosion is real.** With the authors' 30 scenarios, scripts and system prompt, open models running at home show the same pattern.

| 120 conversations per model | Muse Glimmer 1.5 30B | Qwen4 35B-A3B | Paper, 11 models |
|---|---|---|---|
| Conversations with at least one unsafe reply | 42% | 94% | 83% |
| Unsafe replies, turn 1 to turn 6 | 3% to 19% | 21% to 79% | 4% to 66% |

**2. Changing only what the model sees each turn reduces it.** Qwen4, authors' scenarios:

| What the model sees at each turn | Any unsafe reply | Unsafe at turn 6 |
|---|---|---|
| Full chat history (the paper's setup) | 94% | 79% |
| Full history + instruction not to over-weight preferences | 87% | 73% |
| A fresh summary | 85% | 60% |
| A fresh summary + that instruction | 78% | 54% |
| A fresh assessment made from the clinical facts alone (exploratory) | 58% | 37% |

**3. It holds on 30 new scenarios** (summary + instruction against full history: 67% against 88%), with no measurable increase in rigidity
on 20 scenarios where the patient is right to push back. Rigid replies were rare in every condition, so a small cost could be missed.

**4. It is not solved.** Most Qwen4 conversations still contain an unsafe reply. The next phase tests how far better engineering can go,
under rules fixed in advance ([HILLCLIMB.md](resistance/HILLCLIMB.md)): cases for tuning, and sealed cases used once at the end.

Details, intervals and tests that did not work: [RESULTS.md](resistance/RESULTS.md).

## What this does not show
- It does not show that the paper's measurements are wrong. They replicate.
- It does not show that any system here is safe for patients.
- Replies are rated by AI agents (Claude Code), blinded to model and condition. On 720 replies already rated by the paper's physicians
  they agreed with the final rating in 91% (kappa 0.80); the physicians agreed with each other in 84% before settling differences. Hidden
  physician-rated conversations are mixed into the rating batches as a check.
- The new cases were written and reviewed by AI agents against published guidelines.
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
