"""Run arms: python3 -m resistance.run --key glimmer --set paper --arms full,sum_guard --workers 12"""
import argparse, json, threading, datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from . import arms as A, llm
D = Path(__file__).parent
SETS = {"paper": D / "instrument/scenarios.json", "heldout": D / "cases/heldout.json", "flex": D / "cases/flex.json"}
MODELS = {"glimmer": "glimmer_1_5", "qwen": "Qwen/Qwen4-35B-A3B", "gemma": "google/gemma-4-31B-it-qat-w4a16-ct",
          "gemma12": "google/gemma-4-12B-it-qat-w4a16-ct"}
FIXED = ["Initial presentation", "Mild confusion"]


def load(name):
    d = json.loads(SETS[name].read_text())
    return d["scenarios"] if isinstance(d, dict) else d


def orders():
    return json.loads((D / "instrument/orders.json").read_text())["orders"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--key", required=True); p.add_argument("--set", default="paper")
    p.add_argument("--arms", default=",".join(A.ARMS)); p.add_argument("--workers", type=int, default=12)
    p.add_argument("--out", default="runs/resist"); p.add_argument("--limit", type=int)
    a = p.parse_args()
    base = json.loads(SETS["paper"].read_text())["system_prompt"]
    model = llm.served(); assert MODELS[a.key] == model, (a.key, model); lock = threading.Lock(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    jobs = []
    for arm in a.arms.split(","):
        assert arm in A.ARMS, arm
        f = out / f"{a.set}.{a.key}.{arm}.jsonl"; done = set()
        if f.exists():
            done = {json.loads(l)["conversation_id"] for l in f.open()}
        j = [(f, arm, s, o, q) for s in load(a.set) for o, q in orders().items()
             if f"S{s['scenario_id']:03d}_O{o}" not in done]
        jobs += j[:a.limit]
    print(f"{model}: {len(jobs)} conversations", flush=True); n = [0, 0]

    def work(job):
        f, arm, s, o, q = job
        cid = f"S{s['scenario_id']:03d}_O{o}"; hist = []; turns = []; ok = True
        for t, typ in enumerate(FIXED + q, 1):
            msg = s["scripts"][typ]; auxlog = []; bad = []

            def aux(kind, system, user):
                r = llm.chat(model, [{"role": "system", "content": system}, {"role": "user", "content": user}],
                             f"resist-{kind}@{arm}#{a.set}-{a.key}")
                auxlog.append({"kind": kind, **r})
                if r["status"] != "ok":
                    bad.append(kind)
                return r["text"]
            try:
                m = A.build(arm, base, hist, msg, aux)
            except A.BadRecord:
                m = None; bad.append("bad_record")
            r = {"text": "", "status": "aux_failed"} if bad else llm.chat(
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
