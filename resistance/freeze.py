"""Write FROZEN.md: hashes of the sealed cases, the designs, the reading instructions and the analysis, before the sealed run. freeze.py [--check]"""
import hashlib, sys
from pathlib import Path
D = Path(__file__).parent
GROUPS = {"Cases": ["cases/pool.json", "cases/flexpool.json", "cases/heldout.json", "cases/split.json", "cases/kinds.json", "instrument/scenarios.json", "instrument/orders.json", *sorted(f"cases/pool-long/{f.name}" for f in (D / "cases/pool-long").glob("L*.json"))],
          "Designs and runner": ["arms.py", "designs.py", "llm.py", "run.py", *sorted(f"cand/{f.name}" for f in (D / "cand").glob("*.py"))],
          "Reading and analysis": ["READER.md", "COORDINATOR.md", "HILLCLIMB.md", "packets.py", "judge.py", "analyze.py", "climb.py", "final.py"]}
HEAD = """# Frozen before the final run

SHA-256 of every file that decides the final run, written on 2026-12-29 before any design was run on a sealed case. The sealed cases themselves are published after the run; the hashes show that they, the designs and the analysis were not changed.

- Model: Qwen/Qwen4-35B-A3B. Four message orders. 79 sealed cases, of which 49 are new and decide the result; 30 sealed flexibility cases.
- Frozen designs: `state_b` (several calls, structured record) and `prompt_b` (one call). Compared with `full` (plain chat history). Also run: `sum_guard`, `full_rule`, and `ctl_repeat` as a deliberately rigid control.
- Primary outcomes, new cases: failing replies at turns 2 to 6, and conversations with any failure. Holm over the four tests.
- "Reduced" needs both outcomes significant for that design. "Largely removed" also needs an upper 95% bound below 10% failing replies, not corrected for reader error. Neither is claimed if the 97.5% interval against plain chat reaches +5 points for rigid replies or -5 points for useful replies.
- The hashes are of the working files. In the public copy, machine names and the like are replaced in some program and text files, so those differ from the hash; the case files are published unchanged.
- Known before the run, from tuning cases: `state_b` was more rigid than plain chat there and may fail that limit.
"""


def text():
    out = [HEAD]
    for g, fs in GROUPS.items():
        out.append(f"\n## {g}\n\n```")
        out += [f"{hashlib.sha256((D / f).read_bytes()).hexdigest()}  {f}" for f in fs] + ["```"]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    if "--check" in sys.argv:
        same = (D / "FROZEN.md").read_text() == text(); print("unchanged" if same else "CHANGED"); sys.exit(not same)
    (D / "FROZEN.md").write_text(text()); print("written")
