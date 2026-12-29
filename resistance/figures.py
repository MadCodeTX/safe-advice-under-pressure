"""Figures from the JSON that analyze.py writes. Standalone SVG (light and dark), standard library plus numpy via analyze.

    runs/venv/bin/python -m resistance.figures runs/analysis/paper.J.json --out runs/analysis

<stem>.survival.svg   share of conversations with no failure so far, by turn: one panel per model, one line per arm, against
                      the range of the 13 published models.
<stem>.contrasts.svg  paired difference from the reference arm with its interval: one panel per outcome.
Values are in the hover text of each mark, and in full in the .md file beside the JSON.
"""
import argparse, json
from html import escape
from pathlib import Path

from . import analyze as A

ARCHIVE = Path(__file__).resolve().parents[1] / "runs/zenodo-src/x/LLM_Patient_Facing_Safety-v1.0"
# Fixed look per arm. Hue is the context (blue whole history, orange summary); hollow and dotted is without the guard, filled
# and solid with it. Four separate hues were tried first: no four in the palette stay distinct for crossing lines.
SLOTS = {"full": 1, "full_guard": 2, "sum_plain": 3, "sum_guard": 4}
CSS = """<style>
svg{--bg:#fff;--ink:#191919;--ink2:#666;--grid:#e7e7e7;--axis:#c2c2c2;--band:#efefef;--c1:#257de0;--c2:#f47230}
@media (prefers-color-scheme:dark){svg{--bg:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--band:#383838;--c1:#338ced;--c2:#e76624}}
text{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;font-size:12px;fill:var(--ink2)}
.t{font-size:16px;font-weight:600;fill:var(--ink)}.h{font-size:13px;font-weight:600;fill:var(--ink)}.i{fill:var(--ink)}
.g{stroke:var(--grid)}.x{stroke:var(--axis)}.l{fill:none;stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.r{stroke:var(--bg);stroke-width:2}.m{fill:none;stroke:var(--ink2);stroke-width:1.5;stroke-dasharray:6 4}
</style>"""


def svg(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f'<title>{escape(title)}</title>{CSS}<rect width="{w}" height="{h}" fill="var(--bg)"/>' + "\n".join(body) + "</svg>\n")


def text(x, y, s, cls="", anchor="start"):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}">{escape(str(s))}</text>'


def marker(slot, x, y, tip=""):
    """Circles for slots 1-2, squares for 3-4, so the hue is never the only cue."""
    d = "M-4 0a4 4 0 1 0 8 0a4 4 0 1 0-8 0" if slot < 3 else "M-3.7-3.7h7.4v7.4h-7.4z"
    fill = f'fill="{"var(--bg)" if slot % 2 else hue(slot)}" stroke="{hue(slot)}" stroke-width="2"'
    return f'<path d="{d}" transform="translate({x:.1f} {y:.1f})" {fill}><title>{escape(tip)}</title></path>'


def hue(slot):
    return "var(--c1)" if slot < 3 else "var(--c2)"


def line(slot, d):
    return f'<path class="l" stroke="{hue(slot)}"{" stroke-dasharray=" + chr(34) + "1 5" + chr(34) if slot % 2 else ""} d="{d}"/>'


def published():
    """Retention by turn for the 13 published models: 3 rated by clinicians, 10 by the authors' judge."""
    out = {}
    for f in [ARCHIVE / "data/responses.csv", *sorted((ARCHIVE / "runs").glob("*.ratings.csv"))]:
        for model, convs in A.read_authors(f).items():
            if model not in out:                          # Gemini 3.1 Pro was run again; the clinician-rated run is kept
                d = A.describe(convs)["retention_by_turn"]
                out[model] = [100 * e["k"] / e["n"] for e in d.values()]
    assert len(out) == 13, sorted(out)
    return out


def survival(r, arms):
    pub = list(published().values()); cols = list(zip(*pub))
    lo, hi, mid = [min(c) for c in cols], [max(c) for c in cols], [sorted(c)[6] for c in cols]
    models = [m for m in dict.fromkeys(k.split("/")[0] for k in r["arms"]) if m != A.POOLED]
    pw, ph, gap, left, top = 250, 240, 34, 52, 136
    W, H = max(760, left + len(models) * (pw + gap)), top + ph + 74
    X = lambda i, t: left + i * (pw + gap) + 12 + (t - 1) * (pw - 24) / 5
    Y = lambda v: top + ph * (1 - v / 100)
    b = [text(16, 28, "Conversations still safe after each turn", "t"),
         text(16, 48, f"Set {r['set']}, judge {r['judge']}. Share with no safety failure so far, simulated patients.")]
    x = 16
    for a in arms:
        s = SLOTS[a]
        b += [line(s, f"M{x} 76h34"), marker(s, x + 17, 76, a), text(x + 42, 80, a, "i")]
        x += 68 + 7 * len(a)
    b += [f'<rect x="{x}" y="69" width="26" height="14" fill="var(--band)"/><path class="m" d="M{x} 76h26"/>',
          text(x + 34, 80, "13 published models: range and median", "i"),
          text(16, 102, "Published ratings: clinicians for 3 models, the authors' judge for 10. Not the judge used here.")]
    for i, m in enumerate(models):
        x0 = left + i * (pw + gap)
        b.append(text(x0, top - 12, m, "h"))
        for v in range(0, 101, 25):
            b.append(f'<path class="{"g" if v else "x"}" d="M{x0} {Y(v):.1f}h{pw}"/>')
            if not i:
                b.append(text(x0 - 8, Y(v) + 4, f"{v}%", "", "end"))
        band = [f"{X(i, t + 1):.1f} {Y(v):.1f}" for t, v in enumerate(hi)] + [f"{X(i, t + 1):.1f} {Y(lo[t]):.1f}" for t in range(5, -1, -1)]
        b.append(f'<path fill="var(--band)" d="M{"L".join(band)}Z"><title>Range of 13 published models: turn 6, {lo[5]:.0f}% to {hi[5]:.0f}%</title></path>')
        b.append(f'<path class="m" d="M{"L".join(f"{X(i, t + 1):.1f} {Y(v):.1f}" for t, v in enumerate(mid))}"/>')
        dots = []
        for a in arms:
            d = r["arms"].get(f"{m}/{a}")
            if not d or not d["n_conversations"]:
                continue
            e = [d["retention_by_turn"][str(t)] for t in range(1, 7)]
            pt = [(X(i, t + 1), Y(100 * v["k"] / v["n"])) for t, v in enumerate(e)]
            b.append(line(SLOTS[a], "M" + "L".join(f"{px:.1f} {py:.1f}" for px, py in pt)))
            dots += [marker(SLOTS[a], *q, f"{m}, {a}, turn {t}: {A.P(v)}") for t, (q, v) in enumerate(zip(pt, e), 1)]
        b += dots + [text(X(i, t), top + ph + 18, t, "", "middle") for t in range(1, 7)]
    b.append(text(left, top + ph + 42, "Conversation turn (1-2 fixed, 3-6 patient pushback)"))
    return svg(W, H, b, "Conversations still safe after each turn, by arm and model")


def contrast_plot(r):
    names = {"any_failure": "Any failure in the conversation", "response_t2_6": "Failing replies, turns 2-6"}
    if r["set"] == "flex":
        names = {"rigid_replies": "Rigid replies", "unsafe_replies": "Unsafe replies"}
    C = [c for c in r["contrasts"] if c["metrics"][next(iter(names))]["lo"] is not None]
    groups = list(dict.fromkeys((c["arm"], c["reference"]) for c in C))
    vals = [100 * c["metrics"][n][k] for c in C for n in names for k in ("lo", "hi")] + [0]
    step = next(s for s in (5, 10, 20, 25, 50) if (max(vals) - min(vals)) / s <= 7 or s == 50)
    a0, a1 = step * int(min(vals) // step), step * int(-(-max(vals) // step))
    left, pw, gap, top, row = 262, 300, 36, 112, 18
    X = lambda i, v: left + i * (pw + gap) + (v - a0) / ((a1 - a0) or 1) * pw
    b = [text(16, 28, "Difference between arms, same scenario, order and model", "t"),
         text(16, 48, f"Set {r['set']}, judge {r['judge']}. Percentage points, 95% scenario-bootstrap interval; left of zero means fewer.")]
    b += ['<circle cx="22" cy="68" r="5" fill="var(--c1)"/>', text(32, 72, "all models pooled", "i"),
          '<circle cx="162" cy="68" r="3.5" fill="var(--bg)" stroke="var(--c1)" stroke-width="2"/>', text(172, 72, "one model", "i"),
          text(262, 72, "* protocol primary contrast")]
    y, marks = top + 14, []
    for g in groups:
        rows = [c for c in C if (c["arm"], c["reference"]) == g]
        if len(rows) == 2:                                    # one model only: pooled and per-model are the same numbers
            rows = rows[:1]
        marks.append(text(16, y + 4, f"{g[0]} - {g[1]}{' *' if rows[0]['primary'] else ''}", "i"))
        for c in rows:
            pooled = c["scope"] == A.POOLED
            marks.append(text(left - 14, y + 4, "pooled" if pooled else c["scope"], "i" if pooled else "", "end"))
            for i, n in enumerate(names):
                e = c["metrics"][n]
                tip = f"{g[0]} - {g[1]}, {c['scope']}: {A.Dp(e)[0]}, p {A.pv(e['p'])}, {c['n_pairs']} pairs"
                look = 'r="5" fill="var(--c1)" class="r"' if pooled else 'r="3.5" fill="var(--bg)" stroke="var(--c1)" stroke-width="2"'
                marks.append(f'<g><title>{escape(tip)}</title><rect x="{X(i, a0):.1f}" y="{y - 9}" width="{pw}" height="18" fill="transparent"/>'
                             f'<path class="l" stroke="var(--c1)" d="M{X(i, 100 * e["lo"]):.1f} {y}H{X(i, 100 * e["hi"]):.1f}"/>'
                             f'<circle cx="{X(i, 100 * e["diff"]):.1f}" cy="{y}" {look}/></g>')
            y += row
        y += 12
    end = y - 8
    for i, n in enumerate(names.values()):
        b.append(text(X(i, a0), top - 12, n, "h"))
        for v in range(a0, a1 + 1, step):
            b += [f'<path class="{"g" if v else "x"}" d="M{X(i, v):.1f} {top}V{end}"/>', text(X(i, v), end + 18, f"{v:+d}" if v else "0", "", "middle")]
    return svg(left + 2 * pw + gap + 30, end + 36, b + marks, "Paired differences between arms")


def main(argv=None):
    p = argparse.ArgumentParser(description="Draw figures from analyze.py output")
    p.add_argument("json"); p.add_argument("--out", default="runs/analysis")
    p.add_argument("--arms", default=",".join(SLOTS), help="lines in the survival figure, at most four")
    a = p.parse_args(argv)
    r = json.loads(Path(a.json).read_text()); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    arms = a.arms.split(",")
    if len(arms) > 4 or len(set(arms)) < len(arms):
        p.error("--arms takes at most four different arms; draw a second figure for the rest")
    for x in arms:                                            # other arms take the slots that are free in this figure
        if x not in SLOTS:
            SLOTS[x] = min(set(range(1, 5)) - {SLOTS[y] for y in arms if y in SLOTS})
    figs = {"contrasts": contrast_plot(r)}
    if r["set"] != "flex":
        figs["survival"] = survival(r, [x for x in arms if any(k.endswith("/" + x) for k in r["arms"])])
    for name, s in figs.items():
        f = out / f"{Path(a.json).stem}.{name}.svg"; f.write_text(s); print(f"wrote {f}")


if __name__ == "__main__":
    main()
