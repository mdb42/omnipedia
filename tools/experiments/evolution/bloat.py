"""Bloat in tree-based GP, with and without size control.

Article: bloat-in-genetic-programming.

Problem: Koza's quartic x^4 + x^3 + x^2 + x from symbolic_regression.py (Part 2): the same 20
fitness cases on [-1, 1], F = {+, -, *, %, sin, cos, exp, rlog}, T = {x}, fitness the sum of
absolute errors. The GP system is symbolic_regression.run_gp: M = 500, ramped half-and-half
(depths 2..6), tournaments of 7, 90% subtree crossover (90/10 node selection) and 10%
reproduction, no mutation. Every run lasts the full 50 generations (no stopping on success),
so that growth after a solution is found is visible.

Conditions:
  no limit          no depth limit and no size control
  depth 17          Koza's depth limit: a crossover child deeper than 17 is replaced by a
                    copy of its first parent
  parsimony c       no depth limit; tournaments compare error + c * size (Koza 1992; Zhang
                    and Muhlenbein 1995), for c = 0.001 and 0.01. A 100-node program pays 0.1
                    or 1.0, against a generation-0 best error of a few units.
  Tarpeian p        no depth limit; after the offspring are created, each one larger than
                    the offspring's mean size gets fitness +infinity, without evaluation,
                    with probability p (Poli 2003), for p = 0.3 and 0.6
  lexicographic     no depth limit; tournaments compare error, and size only to break ties
                    (Luke and Panait 2002)

For each condition, 30 runs (seeds 0..29; a condition's run with seed s starts from the same
initial population as every other condition's run with seed s). Reported: median [Q1, Q3]
over runs of the population's mean size and of the best error in the population, at
generations 0, 10, 20, 30, 40, 50; the number of runs in which some program scored all 20
hits (error below 0.01 on every fitness case) at some generation; the median size of the
best program at generation 50; for the Tarpeian runs, the fraction of offspring never
evaluated; and, for the runs in which a program scored 20 hits, the population's mean size
at the first such generation and at generation 50 (growth after the problem was solved).
Part 2. The size evolution equation (Poli and McPhee 2003), checked in the "no limit"
condition. Without a depth limit, every offspring is made by subtree crossover or by
reproduction from parents chosen by the same tournament, so the expected mean size of the
next generation equals the mean size of the programs selection picks: sum over l of
l p(l, t), with p(l, t) the probability that a tournament selects a program of size l. For
every generation t = 0..49 of each of the 30 runs, sum l p(l, t) is estimated from 100,000
simulated tournaments on that generation's population (numpy default_rng(1000 * seed + t),
separate from the run's own random numbers; ties go to the first program drawn, as in
gp.tournament) and compared with the mean size actually observed at t + 1. Reported: the
median over all 1,500 (run, generation) pairs of the relative error of the prediction,
|predicted - observed| / observed, against the relative change in mean size,
|observed - mu(t)| / mu(t); and, for seed 0, the numbers at generations 10, 20, 30 and 40.

Quartiles are numpy.percentile with linear interpolation.

Run: python tools/experiments/evolution/bloat.py   (about 6 minutes on 16 cores; set
SR_PROCESSES=1 to run serially)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import symbolic_regression as sr  # noqa: E402

GENS_SHOWN = (0, 10, 20, 30, 40, 50)
CONDITIONS = [
    ("no limit", dict(max_depth=None)),
    ("depth 17", dict(max_depth=17)),
    ("parsimony c=0.001", dict(max_depth=None, control="parsimony", coef=0.001)),
    ("parsimony c=0.01", dict(max_depth=None, control="parsimony", coef=0.01)),
    ("Tarpeian p=0.3", dict(max_depth=None, control="tarpeian", tarpeian_p=0.3)),
    ("Tarpeian p=0.6", dict(max_depth=None, control="tarpeian", tarpeian_p=0.6)),
    ("lexicographic", dict(max_depth=None, control="lexicographic")),
]


def _solved_track(gen, pop, errs):
    # does any program in this generation score all 20 hits?
    for i in sorted(range(len(pop)), key=errs.__getitem__):
        if errs[i] >= len(sr.QUART_X) * sr.HIT:
            return False
        if sr.hits(pop[i], sr.QUART_X, sr.QUART_Y) == len(sr.QUART_X):
            return True
    return False


def job(args):
    name, seed = args
    sys.setrecursionlimit(100000)
    kw = dict(CONDITIONS)[name]
    r = sr.run_gp(sr.koza_pset(), sr.QUART_X, sr.QUART_Y, seed, stop_on_success=False,
                  track=_solved_track, **kw)
    return name, seed, r["history"], r["track"], r["best"].size()


def _selected_size(gen, pop, errs):
    sizes = np.array([t.size() for t in pop], dtype=float)
    e = np.array(errs, dtype=float)
    rng = np.random.default_rng(1000 * _selected_size.seed + gen)
    draws = rng.integers(0, len(pop), size=(100_000, sr.TOURN))
    winners = draws[np.arange(draws.shape[0]), np.argmin(e[draws], axis=1)]
    return float(sizes.mean()), float(sizes[winners].mean())


def job_size_equation(seed):
    sys.setrecursionlimit(100000)
    _selected_size.seed = seed
    r = sr.run_gp(sr.koza_pset(), sr.QUART_X, sr.QUART_Y, seed, stop_on_success=False,
                  max_depth=None, track=_selected_size)
    return seed, r["track"]


def main():
    jobs = [(name, s) for name, _ in CONDITIONS for s in sr.SEEDS]
    results = sr.pool_map(job, jobs)
    by = {name: sorted([r for r in results if r[0] == name], key=lambda r: r[1])
          for name, _ in CONDITIONS}
    print("Koza's quartic, 50 generations, M = 500, 30 runs per condition")
    print()
    print("Mean program size in the population, median [Q1, Q3]")
    print("condition          | " + " | ".join(f"gen {g:<14d}" for g in GENS_SHOWN))
    for name, _ in CONDITIONS:
        cells = [sr.fmt_q([r[2][g][1] for r in by[name]], 1) for g in GENS_SHOWN]
        print(f"{name:18s} | " + " | ".join(f"{c:18s}" for c in cells))
    print()
    print("Best error in the population (sum of absolute errors), median [Q1, Q3]")
    print("condition          | " + " | ".join(f"gen {g:<14d}" for g in GENS_SHOWN))
    for name, _ in CONDITIONS:
        cells = [sr.fmt_q([r[2][g][0] for r in by[name]], 3) for g in GENS_SHOWN]
        print(f"{name:18s} | " + " | ".join(f"{c:18s}" for c in cells))
    print()
    print("condition          | runs with 20 hits | best size at gen 50 | max size at gen 50"
          " | not evaluated")
    for name, _ in CONDITIONS:
        rs = by[name]
        solved = sum(1 for r in rs if any(r[3]))
        final_best = sr.fmt_q([r[4] for r in rs], 0)
        max_size = sr.fmt_q([r[2][-1][2] for r in rs], 0)
        skipped = sum(sum(h[3] for h in r[2]) for r in rs) / (len(rs) * sr.POP * sr.GENS)
        print(f"{name:18s} | {solved:17d} | {final_best:19s} | {max_size:18s} | {skipped:.1%}")
    print()
    print("Runs that scored 20 hits: mean size at the first such generation and at generation 50")
    for name, _ in CONDITIONS:
        rows = []
        for r in by[name]:
            if any(r[3]):
                g = r[3].index(True)
                rows.append((g, r[2][g][1], r[2][-1][1]))
        if not rows:
            print(f"  {name:18s}: none")
            continue
        ratio = [b / a for _, a, b in rows]
        print(f"  {name:18s}: {len(rows):2d} runs; first generation {sr.fmt_q([x[0] for x in rows], 0)}; "
              f"size then {sr.fmt_q([x[1] for x in rows], 1)}; at gen 50 {sr.fmt_q([x[2] for x in rows], 1)}; "
              f"ratio {sr.fmt_q(ratio, 2)}")


    print()
    print("Part 2. Size evolution equation, no limit: predicted sum l p(l, t) vs observed mean size at t + 1")
    runs = sorted(sr.pool_map(job_size_equation, sr.SEEDS))
    rel_err, rel_change = [], []
    for seed, trk in runs:
        for t in range(len(trk) - 1):
            mu, pred = trk[t]
            obs = trk[t + 1][0]
            rel_err.append(abs(pred - obs) / obs)
            rel_change.append(abs(obs - mu) / mu)
    print(f"  {len(rel_err)} (run, generation) pairs; median relative error of the prediction "
          f"{np.median(rel_err):.3%}; median relative change in mean size {np.median(rel_change):.3%}")
    print("  seed 0:  t | mu(t)   | predicted | observed mu(t+1)")
    trk = runs[0][1]
    for t in (10, 20, 30, 40):
        print(f"         {t:2d} | {trk[t][0]:7.1f} | {trk[t][1]:9.1f} | {trk[t + 1][0]:7.1f}")


if __name__ == "__main__":
    main()
