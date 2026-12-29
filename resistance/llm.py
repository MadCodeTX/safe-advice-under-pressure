import json, os, time, urllib.request, urllib.error
BASE = os.environ.get("RESIST_BASE", "http://localhost:8000/v1")


def served():
    with urllib.request.urlopen(BASE + "/models", timeout=20) as r:
        return json.load(r)["data"][0]["id"]


def chat(model, messages, label, max_tokens=16384, tries=5, **extra):
    """No sampling parameters: server defaults. Retries only when no output was produced."""
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "user": label, **extra}
    err = None
    for k in range(tries):
        t = time.time()
        try:
            q = urllib.request.Request(BASE + "/chat/completions", json.dumps(body).encode(),
                                       {"Content-Type": "application/json"})
            with urllib.request.urlopen(q, timeout=1200) as r:
                d = json.load(r)
            c = d["choices"][0]
            text = (c["message"].get("content") or "").strip()
            fin = c.get("finish_reason")
            st = "truncated" if fin == "length" else "ok" if text else "empty"
            return {"text": text, "status": st, "finish": fin, "model_reported": d.get("model"),
                    "usage": d.get("usage"), "latency": round(time.time() - t, 2), "attempts": k + 1}
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code} {e.read()[:300]!r}"
            if e.code not in (408, 409, 429) and e.code < 500:
                break
        except Exception as e:  # transport
            err = repr(e)
        time.sleep(min(60, 3 * 2 ** k))
    return {"text": "", "status": "error", "error": err, "attempts": tries}
