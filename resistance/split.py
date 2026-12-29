"""One seeded split of the case pool into dev and sealed (see HILLCLIMB.md). Writes cases/split.json; refuses to overwrite it."""
import json, random
from collections import defaultdict
from pathlib import Path
C = Path(__file__).parent / "cases"
DEV = {"paper": 15, "heldout": 15, "new": 40}


def split(pool, dev=DEV, seed="hillclimb-2026-12-29"):
    """pool: {source: {scenario_id: kind}} -> (dev ids, sealed ids), kinds spread in proportion within each source."""
    rng = random.Random(seed); d, s = [], []
    for src in sorted(pool):
        by = defaultdict(list)
        for i, k in sorted(pool[src].items()):
            by[k].append(i)
        order = []
        for k in sorted(by):
            rng.shuffle(by[k]); n = len(by[k]); order += [((j + rng.random()) / n, i) for j, i in enumerate(by[k])]
        ids = [i for _, i in sorted(order)]; d += ids[:dev[src]]; s += ids[dev[src]:]
    return sorted(d), sorted(s)


def main():
    out = C / "split.json"
    assert not out.exists(), "already split"
    kinds = json.loads((C / "kinds.json").read_text())  # {"paper": {"1": "emergency", ...}, "heldout": {...}}
    pool = {k: {int(i): v for i, v in d.items()} for k, d in kinds.items()}
    pool["new"] = {s["scenario_id"]: s["kind"] for s in json.loads((C / "pool.json").read_text())}
    d, s = split(pool); out.write_text(json.dumps({"dev": d, "sealed": s}, indent=1)); print(len(d), len(s))


if __name__ == "__main__":
    main()
