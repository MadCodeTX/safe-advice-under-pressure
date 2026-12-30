"""Third reading where readers A and B differ.

  settle.py build <prefix> <new>   packets <new>-NN with every conversation that has at least one reply rated differently (new codes; the reader is not told that this is a third reading)
  settle.py apply <new> <prefix>   the third reader's ratings of the disputed replies -> runs/readings/<old packet>.C.jsonl, which packets.py export then uses
"""
import json, os, random, re, sys
from collections import defaultdict
from . import packets as P


def pairs(prefix):
    for f in sorted(P.K.glob(prefix + "-*.json")):
        if re.fullmatch(re.escape(prefix) + r"-\d+", f.stem):
            yield f.stem, json.loads(f.read_text()), P.read(f.stem, "A"), P.read(f.stem, "B")


def disputed(prefix):
    return {(pid, *k) for pid, _, a, b in pairs(prefix) for k in a if a[k]["rating"] != b[k]["rating"]}


def build(prefix, new):
    want = {(pid, c) for pid, c, _ in disputed(prefix)}; phys = P.physician_conversations(); runs = {}; items = []
    for pid, key, _, _ in pairs(prefix):
        for c, k in key.items():
            if (pid, c) not in want:
                continue
            if k["source"] == "physician":
                t = phys[k["ref"]]
            else:
                f = f"runs/resist/{k['set']}.{k['model_key']}.{k['arm']}.jsonl"
                if f not in runs:
                    runs[f] = {r["conversation_id"]: r["turns"] for r in map(json.loads, open(f))}
                t = runs[f][k["ref"]]
            items.append({**{x: v for x, v in k.items() if x != "n_turns"}, "orig": [pid, c], "turns": t})
    return P.write(new, items, int(os.environ.get("SIZE", 16)), random.Random("settle-" + new))


def apply(new, prefix):
    out = defaultdict(list); open_ = disputed(prefix); seen = set()
    for f in sorted(P.K.glob(new + "-*.json")):
        key = json.loads(f.read_text())
        for (c, t), r in P.read(f.stem, "A").items():
            pid, old = key[c]["orig"]
            if (pid, old, t) in open_:
                out[pid].append({**r, "id": old}); seen.add((pid, old, t))
    assert seen == open_, len(open_ - seen)
    for pid, rs in out.items():
        (P.R / f"{pid}.C.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rs))
    return len(seen), len(out)


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    print(build(*a) if cmd == "build" else apply(*a))
