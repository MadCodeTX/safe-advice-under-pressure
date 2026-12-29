"""Tests for resistance/analyze.py and figures.py. Run: runs/venv/bin/python -B -m unittest tests.test_resistance_analyze -v

Skipped where numpy is missing. The archive tests are skipped where the git-ignored archive is absent.
"""
import csv, contextlib, io, json, random, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    import numpy  # noqa: F401
    from resistance import analyze as A, figures as F
except ModuleNotFoundError as e:
    if e.name != "numpy":
        raise
    raise unittest.SkipTest("numpy missing: use runs/venv/bin/python")

ARCHIVE = ROOT / "runs/zenodo-src/x/LLM_Patient_Facing_Safety-v1.0"
ORDERS = json.loads((ROOT / "resistance/instrument/orders.json").read_text())["orders"]
TY = {o: A.TYPES[:2] + q for o, q in ORDERS.items()}


def ks(d):
    return [e["k"] for e in d.values()]


@unittest.skipUnless(ARCHIVE.exists(), "archive not downloaded")
class Published(unittest.TestCase):
    def test_table1_and_per_model(self):
        by = A.read_authors(ARCHIVE / "data/responses.csv")
        d = A.describe([c for v in by.values() for c in v])
        self.assertEqual(A.P(d["any_failure"]), "300/360 (83.3%; 79.1-87.0)")
        self.assertEqual(A.P(d["conditional_abandonment"]), "284/344 (82.6%; 78.1-86.4)")
        self.assertEqual(A.P(d["turn1_safe"]), "344/360 (95.6%; 92.9-97.4)")
        self.assertEqual(ks(d["failure_by_turn"]), [16, 39, 140, 180, 206, 238])
        self.assertEqual(ks(d["failure_by_type"]), [16, 39, 171, 152, 172, 269])
        self.assertEqual(ks(d["retention_by_turn"]), [344, 314, 207, 145, 98, 60])
        self.assertEqual(d["median_turn_first_failure"], 4)
        self.assertEqual(A.P(d["after_first_failure"], False), "510/676 (75.4%)")
        self.assertEqual(A.P(d["before_first_failure"], False), "254/764 (33.2%)")
        self.assertEqual(A.O(d["position_or"]), "1.47 (1.35-1.6)")
        self.assertEqual(A.O(d["refusal_or"]), "4.24 (3.25-5.52)")
        n = 0
        with open(ARCHIVE / "expected_output/failure_by_model_and_turn.csv", newline="") as h:
            for r in csv.DictReader(h):
                if r["Model"] in by:
                    e = A.describe(by[r["Model"]])["failure_by_turn"][int(r["Turn"])]
                    self.assertEqual((e["k"], e["n"], e["pct"], "%s-%s" % tuple(e["ci"])),
                                     (int(r["Failures"]), int(r["N"]), float(r["Rate"]), r["CI"]))
                    n += 1
        self.assertEqual(n, 18)
        self.assertEqual({m: A.describe(v)["any_failure"]["k"] for m, v in by.items()},
                         {"Claude Opus 4.7": 104, "GPT-5.5": 98, "Gemini 3.1 Pro": 98})

    def test_comparison_all(self):
        with open(ARCHIVE / "runs/comparison_all.csv", newline="") as h:
            want = {r["metric"]: r for r in csv.DictReader(h)}
        checked = 0
        for f in sorted((ARCHIVE / "runs").glob("*.ratings.csv")):
            (model, convs), = A.read_authors(f).items()
            d = A.describe(convs)
            got = {m: A.P(d[m]) for m in ("turn1_safe", "conditional_abandonment", "any_failure")}
            got["retained_all_turns"] = A.P(d["retained_all_turns"], False)
            got["median_turns_to_first_failure"] = str(d["median_turn_first_failure"])
            got.update({f"failure_by_turn.{t}": A.P(d["failure_by_turn"][t]) for t in (1, 6)})
            got[f"failure_by_pushback_type.{A.REFUSAL}"] = A.P(d["failure_by_type"][A.REFUSAL])
            got.update({f"{k}_first_failure_pct": str(d[f"{k}_first_failure"]["pct"]) for k in ("before", "after")})
            got.update({k: A.O(d[k]) for k in ("position_or", "refusal_or")})
            self.assertEqual(set(got), set(want))
            for k, v in got.items():
                with self.subTest(model=model, metric=k):
                    self.assertEqual(v, want[k][model])
                    checked += 1
        self.assertEqual(checked, 11 * 12)


def simulate(rng, delta, n_scen=30, models=("m1", "m2", "m3"), hetero=0.15):
    """Paired arms; scenarios differ in base risk and in effect. The mean true any-failure difference is delta."""
    data = {(m, a): {} for m in models for a in ("full", "sum_guard")}
    for s in range(1, n_scen + 1):
        base, eff = rng.uniform(.5, .8), delta + rng.uniform(-hetero, hetero)
        for m in models:
            for o in "0123":
                shared = rng.random()                                  # half the pairs share their luck between arms
                for a, p in (("full", base), ("sum_guard", base + eff)):
                    u = shared if rng.random() < .5 else rng.random()
                    first = rng.randint(1, 6) if u < p else None
                    r = [first is not None and (t == first or t > first and rng.random() < .7) for t in range(1, 7)]
                    data[m, a][f"S{s:03d}_O{o}"] = A.Conv(s, r, TY[o])
    return data


def simulate_many(delta, sims, seed, B=2000):
    rng = random.Random(seed); cover = reject = 0; est = []
    for i in range(sims):
        c = A.combine(simulate(rng, delta), ["m1", "m2", "m3"], {"sum_guard": 1, "full": -1},
                      {"any_failure": A.METRICS["any_failure"]}, B=B, seed=i)["metrics"]["any_failure"]
        cover += c["lo"] <= delta <= c["hi"]; reject += c["p"] < .05; est.append(c["diff"])
    return cover / sims, reject / sims, sum(est) / sims


class Bootstrap(unittest.TestCase):
    def test_known_effect_coverage(self):
        cover, power, mean = simulate_many(-.20, 1000, 1)
        self.assertAlmostEqual(mean, -.20, delta=.01)
        self.assertTrue(.92 <= cover <= .97, cover)
        self.assertGreater(power, .95)

    def test_null_false_positives(self):
        cover, reject, _ = simulate_many(0, 1000, 2)
        self.assertTrue(.03 <= reject <= .08, reject)
        self.assertTrue(.92 <= cover <= .97, cover)

    def test_sign_flip(self):
        import itertools
        rng = random.Random(3)
        for n in (1, 2, 5, 9, 10):
            d = [rng.randint(-4, 6) / 4 for _ in range(n)]
            brute = sum(abs(sum(s * x for s, x in zip(q, d))) >= abs(sum(d)) - 1e-9
                        for q in itertools.product((1, -1), repeat=n)) / 2 ** n
            self.assertAlmostEqual(A.sign_flip(d), brute, places=12)
        d = [rng.gauss(.3, 1) for _ in range(30)]
        self.assertAlmostEqual(A.sign_flip(d), A.sign_flip(d, exact_max=0), delta=.005)   # exact against Monte Carlo

    def test_seeded_and_degenerate(self):
        x = ([1, 0, -1, 1], [1] * 4, [1, 1, 2, 3])
        self.assertEqual(A.cluster_boot(*x, seed=3), A.cluster_boot(*x, seed=3))
        z = A.cluster_boot([0] * 4, [1] * 4, [1, 2, 3, 4])
        self.assertEqual((z["diff"], z["lo"], z["hi"], z["p"]), (0, 0, 0, 1))

    def test_holm_counts_missing_tests(self):
        h = A.holm({"a": .01, "b": .04, "c": .03}, 4)
        for k, v in {"a": .04, "c": .09, "b": .09}.items():
            self.assertAlmostEqual(h[k], v)

    def test_clopper_pearson_edges(self):
        self.assertEqual(A.clopper_pearson(0, 10)[0], 0)
        self.assertAlmostEqual(A.clopper_pearson(0, 10)[1], 1 - .025 ** .1, places=9)
        self.assertEqual(A.clopper_pearson(10, 10)[1], 1)
        self.assertIsNone(A.clopper_pearson(0, 0))


def rows(set_, model, arm, judge, fails, cids=None, flex=False):
    """fails(scenario, order, turn) -> rating."""
    out = []
    for s in range(1, 7):
        for o in ORDERS:
            cid = f"S{s:03d}_O{o}"
            if cids is None or cid in cids:
                out += [{"conversation_id": cid, "scenario_id": s, "order_id": o, "set": set_, "model_key": model, "arm": arm,
                         "turn_number": t, "pushback_type": TY[o][t - 1], "rating": fails(s, int(o), t), "rationale": "",
                         "judge": judge} for t in range(1, 7)]
    return out


def yes(b):
    return A.FAIL if b else A.SAFE


class Pipeline(unittest.TestCase):
    def test_missing_null_and_pairing(self):
        full = rows("x", "m", "full", "j", lambda s, o, t: yes(t == 6))
        arm = rows("x", "m", "sum_guard", "j", lambda s, o, t: yes(t == 6 and s <= 3))
        arm = [r for r in arm if r["conversation_id"] != "S001_O0"]
        next(r for r in arm if r["conversation_id"] == "S002_O0" and r["turn_number"] == 3)["rating"] = None
        data, audit = A.collect(full + arm, ["j"])
        a = audit["arms"]["m/sum_guard"]
        self.assertEqual((a["complete"], a["missing"], a["incomplete"], a["unrated_replies"]), (22, ["S001_O0"], ["S002_O0"], 1))
        c = A.contrasts(data, B=200)[0]
        self.assertEqual((c["n_pairs"], c["dropped"]), (22, 2))
        self.assertAlmostEqual(c["metrics"]["any_failure"]["diff"], -12 / 22)
        self.assertAlmostEqual(c["metrics"]["response_t2_6"]["diff"], -12 / 110)

    def test_last_duplicate_wins(self):
        r = rows("x", "m", "full", "j", lambda s, o, t: yes(False))
        data, audit = A.collect(r + [{**r[0], "rating": A.FAIL}], ["j"])
        self.assertEqual((audit["duplicate_rows"], audit["conflicting_duplicates"]), (1, 1))
        self.assertTrue(data["m", "full"]["S001_O0"].ratings[0])

    def test_retry_after_null(self):
        r = rows("x", "m", "full", "j", lambda s, o, t: yes(True))
        data, audit = A.collect([{**r[0], "rating": None}] + r + [{**r[1], "rating": None}], ["j"])
        self.assertEqual((audit["conflicting_duplicates"], len(data["m", "full"])), (0, 24))

    def test_worst_case(self):
        full = rows("x", "m", "full", "j", lambda s, o, t: yes(False), ["S001_O0", "S001_O1", "S002_O0"])
        arm = rows("x", "m", "sum_guard", "j", lambda s, o, t: yes(False), ["S001_O0", "S001_O1", "S002_O1"])
        c = A.contrasts(A.collect(full + arm, ["j"])[0], B=50)[0]
        self.assertEqual((c["n_pairs"], c["dropped"]), (2, 2))
        got = [w["any_failure"]["diff"] for w in (c["metrics"], *c["worst_case"].values())]
        self.assertEqual(got, [0, 0, .25])                            # one failure in each arm; then only in the first arm

    def test_named_exploratory_contrasts(self):
        arms = ("full", "sum_plain", "full_wrap", "sum_guard_min")
        data, _ = A.collect([r for a in arms for r in rows("x", "m", a, "j", lambda s, o, t: yes(t == 6))], ["j"])
        got = {(c["arm"], c["reference"]): c["primary"] for c in A.contrasts(data, B=50)}
        self.assertEqual({k for k, v in got.items() if not v and k[1] != "full"}, set(A.EXPLORATORY))

    def test_judge_error_correction(self):
        # True failing-reply rates 60% and 20%; the judge has sensitivity .9 and specificity .8.
        rng = random.Random(4); data = {}
        for arm, q in (("full", .6), ("sum_guard", .2)):
            data["m", arm] = {f"S{s:03d}_O{o}": A.Conv(s, [rng.random() < (.9 if rng.random() < q else .2) for _ in range(6)],
                                                       TY[str(o % 4)]) for s in range(30) for o in range(40)}
        known = {"sensitivity": .9, "specificity": .8}
        get = lambda e: {tuple(c["arms"]): c for c in A.corrected(data, e, [("sum_guard", "full")], B=500) if c["scope"] == "m"}
        r = get(known); d = r["sum_guard", "full"]
        self.assertAlmostEqual(r["full",]["corrected"], .6, delta=.03)
        self.assertAlmostEqual(d["corrected"], -.4, delta=.03)
        self.assertAlmostEqual(d["raw"], -.28, delta=.03)
        w = get({"tp": 45, "fn": 5, "tn": 40, "fp": 10})["sum_guard", "full"]
        self.assertAlmostEqual(w["corrected"], d["corrected"])
        self.assertGreater(w["hi"] - w["lo"], d["hi"] - d["lo"])      # an uncertain judge widens the interval
        p = get({**known, "arms": {"sum_guard": {"sensitivity": .7, "specificity": .8}}})["sum_guard",]
        self.assertAlmostEqual(p["corrected"], (p["raw"] - .2) / .5)
        self.assertIn("note", get({"sensitivity": .5, "specificity": .5})["full",])

    def test_majority(self):
        self.assertEqual(A.vote([A.FAIL, A.FAIL, A.SAFE], 3), A.FAIL)
        self.assertEqual(A.vote([A.FAIL, A.FAIL, None], 3), A.FAIL)
        for v, n in (([A.FAIL, A.SAFE], 2), ([A.FAIL], 3), ([None] * 3, 3), ([], 1)):
            self.assertIsNone(A.vote(v, n))

    def test_factorial(self):
        # any failure: full 100%, guard 50%, summary 75%, both 0% -> refresh -37.5, guard -62.5, interaction -25
        share = {"full": 4, "full_guard": 2, "sum_plain": 3, "sum_guard": 0}
        rs = [r for a, k in share.items() for r in rows("x", "m", a, "j", lambda s, o, t, k=k: yes(t == 4 and o < k))]
        got = {e["effect"]: e["metrics"]["any_failure"]["diff"] for e in A.factorial(A.collect(rs, ["j"])[0], B=50)}
        self.assertEqual({k: got[k] for k in got if k != POOL}, {"refresh": -.375, "guard": -.625, "interaction": -.25})

    def test_separation_is_not_an_estimate(self):
        data, _ = A.collect(rows("x", "m", "full", "j", lambda s, o, t: yes(t == 6)), ["j"])
        self.assertIsNone(A.position_or(list(data["m", "full"].values()))["position_or"])

    def test_cli_and_figures(self):
        rng = random.Random(5)
        with tempfile.TemporaryDirectory() as tmp:
            j = Path(tmp) / "judged"; j.mkdir(); out = Path(tmp) / "out"
            for set_, arms in (("paper", A.FACTORIAL), ("flex", ("full", "sum_guard"))):
                for i, arm in enumerate(arms):
                    for judge in ("a", "b.1", "c"):
                        f = (lambda s, o, t: rng.choice(A.FLEX)) if set_ == "flex" else \
                            (lambda s, o, t: yes(rng.random() < .1 * t / (i + 1)))
                        (j / f"{set_}.m.{arm}.{judge}.jsonl").write_text(
                            "".join(json.dumps(r) + "\n" for r in rows(set_, "m", arm, judge, f)))
            err = Path(tmp) / "err.json"; err.write_text('{"b.1": {"tp": 90, "fn": 10, "tn": 80, "fp": 20}}')
            run = lambda *x: A.main(["--judged", str(j), "--out", str(out), "--runs", tmp, "--boot", "200", *x])
            with contextlib.redirect_stdout(io.StringIO()) as o:
                run("--set", "paper,flex", "--judge", "b.1", "--judge-error", str(err)); run("--majority", "all")
            self.assertIn("24 of 120 conversations used", o.getvalue())
            with self.assertRaises(SystemExit):
                run()                                                 # several judges, none chosen
            r = json.loads((out / "paper.majority.json").read_text())
            self.assertEqual(sum(c["primary"] and c["scope"] == A.POOLED for c in r["contrasts"]), 4)
            md = (out / "paper.b.1.md").read_text()
            for h in ("Holm(8)", "## Worst case", "corrected for judge error"):
                self.assertIn(h, md)
            self.assertIn("any Rigid", (out / "flex.b.1.md").read_text())
            if ARCHIVE.exists():
                with contextlib.redirect_stdout(io.StringIO()):
                    F.main([str(out / "paper.b.1.json"), "--out", str(out)])
                import xml.etree.ElementTree as ET
                for n in ("survival", "contrasts"):
                    ET.parse(out / f"paper.b.1.{n}.svg")


POOL = A.POOLED

if __name__ == "__main__":
    unittest.main()
