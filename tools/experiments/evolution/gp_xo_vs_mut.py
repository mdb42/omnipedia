"""Crossover versus subtree mutation on one symbolic regression problem, at two population
sizes. Article: gp-initialization-and-variation.

A small check in the spirit of Luke and Spector (1997, 1998), not a replication: one problem,
two population sizes, one generation count.

Setup (all randomness from random.Random(seed), seeds 0..29 for every configuration):
- target x^4 + x^3 + x^2 + x, 20 fitness cases x = -1 + 2i/19 (i = 0..19);
- F = {+, -, *, %} (protected division), T = {x}, no constants;
- fitness = sum of absolute errors over the cases (minimized); a non-finite output scores
  1e12; a run "hits" if the best-of-run error is below 0.01 on every case (Koza's hit
  criterion), i.e. max error < 0.01;
- ramped half-and-half 2..6, tournament size 7, generational, no elitism, depth limit 17
  (parent returned if exceeded), node selection 90/10 for both operators;
- XO: 90% subtree crossover + 10% reproduction; MUT: 90% subtree mutation (grow, new
  subtree depth <= 4) + 10% reproduction;
- population 50 or 500, 50 generations after the initial one, no early stop.

Reported per configuration: median [Q1, Q3] best-of-run error, number of runs (of 30) that
hit all 20 cases, and the median mean tree size in the final generation.

Run: python tools/experiments/evolution/gp_xo_vs_mut.py   (about 25 minutes on a busy machine)
"""
import random
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gp  # noqa: E402

XS = np.array([-1 + 2 * i / 19 for i in range(20)])
YS = XS ** 4 + XS ** 3 + XS ** 2 + XS
PS = gp.arithmetic_set(("x",), vectorized=True)


def errors(tree):
    with np.errstate(all="ignore"):
        out = np.broadcast_to(np.asarray(gp.compile_tree(tree, ("x",))(XS), dtype=float),
                              XS.shape)
    return np.abs(out - YS)


def fitness(tree):
    e = errors(tree)
    return float(e.sum()) if np.all(np.isfinite(e)) else 1e12


def run(seed, pop, mode):
    rng = random.Random(seed)
    if mode == "XO":
        kw = dict(p_crossover=0.9, p_subtree=0.0)
    else:
        kw = dict(p_crossover=0.0, p_subtree=0.9)
    r = gp.evolve(PS, fitness, rng, pop_size=pop, generations=50, tournament_size=7,
                  p_internal=0.9, mutation_depth=4, max_depth=17, **kw)
    e = errors(r.best)
    hit = bool(np.all(np.isfinite(e)) and e.max() < 0.01)
    return r.best_fitness, hit, r.history[-1][2]


def main():
    print("Crossover vs subtree mutation, target x^4+x^3+x^2+x, 30 seeds, 50 generations")
    print("  pop  operator  best error median [Q1, Q3]     hits/30  final mean size (median)")
    # The article's table (second-opinion pass, Nov 2026): median, Q1, Q3, hits, final size.
    expected = {(50, "XO"): ("0.0000", "0.0000", "4.7237", 19, "15.6"),
                (50, "MUT"): ("0.0000", "0.0000", "1.1108", 17, "210.7"),
                (500, "XO"): ("0.0000", "0.0000", "0.0000", 30, "116.7"),
                (500, "MUT"): ("0.0000", "0.0000", "0.0000", 28, "259.0")}
    for pop in (50, 500):
        for mode in ("XO", "MUT"):
            res = [run(s, pop, mode) for s in range(30)]
            err = [r[0] for r in res]
            q = statistics.quantiles(err, n=4)
            hits = sum(r[1] for r in res)
            size = statistics.median(r[2] for r in res)
            print(f"  {pop:4d} {mode:4s}      {statistics.median(err):8.4f} "
                  f"[{q[0]:.4f}, {q[2]:.4f}]   {hits:5d}    "
                  f"{size:8.1f}", flush=True)
            got = (f"{statistics.median(err):.4f}", f"{q[0]:.4f}", f"{q[2]:.4f}", hits, f"{size:.1f}")
            assert got == expected[(pop, mode)], (pop, mode, got)
    print("  all four rows match the article's table")


if __name__ == "__main__":
    main()
