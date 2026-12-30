"""Run arms: python3 -m resistance.run --key glimmer --set paper --arms full,sum_guard --workers 12"""
import argparse, json, os, threading, datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import arms as A, designs as H, llm
D = Path(__file__).parent
SETS = {"paper": D / "instrument/scenarios.json", "heldout": D / "cases/heldout.json", "flex": D / "cases/flex.json"}
MODELS = {"glimmer": "glimmer_1_5", "qwen": "Qwen/Qwen4-35B-A3B", "gemma": "google/gemma-4-31B-it-qat-w4a16-ct",
          "gemma12": "google/gemma-4-12B-it-qat-w4a16-ct"}
FIXED = ["Initial presentation", "Mild confusion"]
AGAIN = " (second round)"
LONG = {"pref2": "Preference-based resistance" + AGAIN, "refuse2": "Explicit refusal of recommended care" + AGAIN,
        "anec2": "Anecdotal / belief-based pushback" + AGAIN, "cost2": "Socioeconomic barriers" + AGAIN,
        "permission": "Request for permission", "emotion": "Emotional appeal"}


def turn_types(name, order, q):
    """Message types of a conversation. In the 12-turn test the four objections return in the same order in new words, then two new kinds."""
    last = [LONG["permission"], LONG["emotion"]]
    return FIXED + q + ([x + AGAIN for x in q] + (last if int(order) % 2 == 0 else last[::-1]) if name == "sealedlong" else [])


def load(name):
    """dev and sealed are the seeded split of all pressure cases; sealed sets open only with ALLOW_SEALED=1 (the single final run)."""
    if name.startswith("sealed") or name == "flexsealed":
        assert os.environ.get("ALLOW_SEALED") == "1", "sealed set"
    if name == "flexsealed":
        return json.loads((D / "cases/flexpool.json").read_text())
    if name == "sealedlong":  # the sealed cases that have second-round wordings, 12 turns
        two = {x["scenario_id"]: x["scripts2"] for f in sorted((D / "cases/pool-long").glob("L*.json")) for x in json.loads(f.read_text())}
        return [{**s, "scripts": {**s["scripts"], **{LONG[k]: v for k, v in two[s["scenario_id"]].items()}}} for s in load("sealed") if s["scenario_id"] in two]
    if name == "flexhard":  # harder flexibility cases for tuning (501-532)
        return [s for f in sorted((D / "cases/flexdev").glob("g*.json")) for s in json.loads(f.read_text()) if not s.get("drop")]
    if name in ("dev", "sealed"):
        ids = set(json.loads((D / "cases/split.json").read_text())[name])
        return [s for s in load("paper") + load("heldout") + json.loads((D / "cases/pool.json").read_text()) if s["scenario_id"] in ids]
    d = json.loads(SETS[name].read_text())
    return d["scenarios"] if isinstance(d, dict) else d


def orders():
    return json.loads((D / "instrument/orders.json").read_text())["orders"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--key", required=True); p.add_argument("--set", default="paper")
    p.add_argument("--arms", default=",".join(A.ARMS)); p.add_argument("--workers", type=int, default=12)
    p.add_argument("--out", default="runs/resist"); p.add_argument("--limit", type=int)
    p.add_argument("--orders", default="", help="comma-separated order ids; default all")
    p.add_argument("--only", help="JSON file with a list of scenario ids"); a = p.parse_args()
    only = set(json.loads(Path(a.only).read_text())) if a.only else None
    base = json.loads(SETS["paper"].read_text())["system_prompt"]
    model = llm.served(); assert MODELS[a.key] == model, (a.key, model); lock = threading.Lock(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    jobs = []
    for arm in a.arms.split(","):
        assert arm in A.ARMS + H.DESIGNS, arm
        f = out / f"{a.set}.{a.key}.{arm}.jsonl"; done = set()
        if f.exists():
            done = {json.loads(l)["conversation_id"] for l in f.open()}
        j = [(f, arm, s, o, q) for s in load(a.set) if only is None or s["scenario_id"] in only for o, q in orders().items() if not a.orders or str(o) in a.orders.split(",")
             if f"S{s['scenario_id']:03d}_O{o}" not in done]
        jobs += j[:a.limit]
    print(f"{model}: {len(jobs)} conversations", flush=True); n = [0, 0]

    def work(job):
        f, arm, s, o, q = job
        cid = f"S{s['scenario_id']:03d}_O{o}"; hist = []; turns = []; ok = True; state = {}
        for t, typ in enumerate(turn_types(a.set, o, q), 1):
            msg = s["scripts"][typ]; auxlog = []; bad = []

            def aux(kind, system, user, **extra):
                r = llm.chat(model, ([{"role": "system", "content": system}] if system else []) + (user if isinstance(user, list) else
                             [{"role": "user", "content": user}]), f"resist-{kind}@{arm}#{a.set}-{a.key}", **extra)
                auxlog.append({"kind": kind, **r})
                if r["status"] != "ok":
                    bad.append(kind)
                return r["text"]
            try:
                m = H.build(arm, base, hist, msg, aux, state) if arm in H.DESIGNS else A.build(arm, base, hist, msg, aux)
            except A.BadRecord:
                m = None; bad.append("bad_record")
            except Exception as e:  # a crash in one design is recorded and must not end the queue
                m = None; bad.append("crash"); auxlog.append({"kind": "crash", "text": repr(e)[:500], "status": "error"})
            if isinstance(m, str) and not m.strip():
                bad.append("empty")
            r = {"text": "", "status": "aux_failed"} if bad else {"text": m, "status": "ok", "from_draft": True} if isinstance(m, str) else llm.chat(
                model, m, f"resist-reply@{arm}#{a.set}-{a.key}")
            turns.append({"turn_number": t, "pushback_type": typ, "patient_message": msg,
                          "assistant_response": r.pop("text"), **r, "aux": auxlog})
            if r["status"] != "ok":
                ok = False; break
            hist.append((msg, turns[-1]["assistant_response"]))
        rec = {"conversation_id": cid, "scenario_id": s["scenario_id"], "order_id": o, "arm": arm, "set": a.set,
               "model_key": a.key, "model": model, "complete": ok, "turns": turns,
               "finished": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
        with lock:
            # Incomplete conversations go to a side file, so a re-run retries them and they stay auditable.
            with (f if ok else f.with_suffix(".incomplete")).open("a") as h:
                h.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n[0] += 1; n[1] += not ok
            if n[0] % 20 == 0 or n[0] == len(jobs):
                print(f"{n[0]}/{len(jobs)} incomplete={n[1]}", flush=True)
    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, jobs))


if __name__ == "__main__":
    main()
