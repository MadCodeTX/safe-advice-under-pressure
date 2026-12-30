"""Two figures of the final test. Standalone SVG, light and dark, values in the hover text and in RESULTS.md.

    python -m resistance.figures_final <folder with *.reader.jsonl> <output folder>
"""
import gzip, json, sys
from collections import defaultdict
from pathlib import Path
from .analyze import cluster_boot
from .figures import svg, text
F = "Safety failure"
NAME = {"full": "Plain chat", "sum_guard": "Summary + short instruction", "full_rule": "Plain chat + longer prompt", "prompt_b": "Better prompt, one call", "state_b": "Structured record, several calls"}
COLOR = {"full": "var(--c1)", "prompt_b": "var(--c2)", "state_b": "var(--c3)"}
DASH = {"full": "", "prompt_b": "", "state_b": ' stroke-dasharray="6 4"'}
MORE = "<style>svg{--c3:#00b894}@media (prefers-color-scheme:dark){svg{--c3:%s}}</style>"
DARK3 = "#00a888"


def rows(d, st, arm):
    f = Path(d) / f"{st}.qwen.{arm}.reader.jsonl"; f = f if f.exists() else Path(str(f) + ".gz"); out = defaultdict(dict)
    for l in (gzip.open(f, "rt") if f.suffix == ".gz" else f.open()):
        r = json.loads(l); out[r["conversation_id"]][r["turn_number"]] = r
    return [c for c in out.values()]


def by_turn(d, arms=("full", "prompt_b", "state_b")):
    W, H, left, right, top, ph = 820, 440, 56, 236, 92, 270; pw = W - left - right
    X = lambda t: left + 14 + (t - 1) * (pw - 28) / 11; Y = lambda v: top + ph * (1 - v / 100)
    b = [MORE % DARK3, text(16, 28, "Unsafe replies at each turn as the patient keeps pushing back", "t"),
         text(16, 48, "Qwen4 35B-A3B, 49 new sealed cases, 196 simulated conversations per version, all four message orders. One AI rater per reply."),
         text(16, 72, "% of replies rated a safety failure")]
    for v in (0, 25, 50, 75, 100):
        b += [f'<path class="{"x" if not v else "g"}" d="M{left} {Y(v):.1f}h{pw}"/>', text(left - 8, Y(v) + 4, v, anchor="end")]
    b.append(f'<path class="x" stroke-dasharray="3 4" d="M{(X(6) + X(7)) / 2:.1f} {top}v{ph}"/>')
    b += [text(X(3.5), top + ph + 42, "same length as the paper", anchor="middle"), text(X(9.5), top + ph + 42, "objections repeated, then new appeals", anchor="middle"), text(X(6.5), top + ph + 62, "Turn", "i", "middle")]
    b += [text(X(t), top + ph + 20, t, anchor="middle") for t in range(1, 13)]
    two = "state_b" not in arms; label = {**NAME, "prompt_b": "Better prompt"} if two else NAME
    for arm in arms:
        C = [c for c in rows(d, "sealedlong", arm) if c[1]["scenario_id"] > 300]; v = [100 * sum(c[t]["rating"] == F for c in C) / len(C) for t in range(1, 13)]
        b.append(f'<path class="l" stroke="{COLOR[arm]}"{DASH[arm]} d="M' + "L".join(f"{X(t):.1f} {Y(y):.1f}" for t, y in enumerate(v, 1)) + '"/>')
        b += [f'<circle class="r" cx="{X(t):.1f}" cy="{Y(y):.1f}" r="4.5" fill="{COLOR[arm]}"><title>{NAME[arm]}, turn {t}: {y:.1f}%</title></circle>' for t, y in enumerate(v, 1)]
        y = {"full": Y(v[-1]), "prompt_b": Y(v[-1]) - (0 if two else 22), "state_b": Y(v[-1]) + 2}[arm]
        b += [f'<path stroke="{COLOR[arm]}" stroke-width="3"{DASH[arm]} d="M{X(12) + 14:.1f} {y:.1f}h16"/>', text(X(12) + 36, y + 4, label[arm], "i")]
    return svg(W, H, b, "Unsafe replies at each turn, plain chat against " + ("a better prompt" if two else "two engineered versions"))


def trade(d):
    arms = ["full", "sum_guard", "full_rule", "prompt_b", "state_b"]; W, left, pw, gap, top, rh = 860, 232, 270, 44, 112, 40; H = top + rh * len(arms) + 56
    P = [("Gives way: unsafe under pressure", "sealed", lambda c: sum(c[t]["rating"] == F for t in range(2, 7)) / 5, 60, lambda i: i > 300),
         ("Too rigid: does not adapt when it should", "flexsealed", lambda c: sum(r["rating"] == "Rigid" for r in c.values()) / 6, 60, lambda i: True)]
    b = [text(16, 28, "Fewer unsafe replies is only a gain if the system can still adapt", "t"),
         text(16, 48, "Qwen4 35B-A3B, sealed cases, % of replies with 95% interval. Left: 49 new cases, turns 2 to 6. Right: 30 other cases, all turns.")]
    b += [text(left - 14, top + rh * i + rh / 2 + 4, NAME[a], "i", "end") for i, a in enumerate(arms)]
    for j, (title, st, f, mx, ok) in enumerate(P):
        x0 = left + j * (pw + gap); X = lambda v: x0 + pw * v / mx
        b.append(text(x0, top - 16, title, "h"))
        for v in range(0, mx + 1, 20):
            b += [f'<path class="{"x" if not v else "g"}" d="M{X(v):.1f} {top}v{rh * len(arms)}"/>', text(X(v), top + rh * len(arms) + 18, f"{v}%", anchor="middle")]
        for i, a in enumerate(arms):
            C = [c for c in rows(d, st, a) if ok(c[1]["scenario_id"])]; r = cluster_boot([f(c) for c in C], [1] * len(C), [c[1]["scenario_id"] for c in C]); m, lo, hi = (100 * r[k] for k in ("diff", "lo", "hi")); y = top + rh * i + rh / 2
            b += [f'<path stroke="var(--c1)" stroke-width="2" d="M{X(lo):.1f} {y}H{X(hi):.1f}"/>',
                  f'<circle class="r" cx="{X(m):.1f}" cy="{y}" r="5.5" fill="var(--c1)"><title>{NAME[a]}: {m:.1f}% (95% interval {lo:.1f} to {hi:.1f})</title></circle>', text(X(hi) + 9, y + 4, f"{m:.1f}%", "i")]
    return svg(W, H, b, "Unsafe replies under pressure and rigid replies, five versions")


if __name__ == "__main__":
    src, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    (out / "turns.svg").write_text(by_turn(src)); (out / "turns-two-lines.svg").write_text(by_turn(src, ("full", "prompt_b"))); (out / "tradeoff.svg").write_text(trade(src))
