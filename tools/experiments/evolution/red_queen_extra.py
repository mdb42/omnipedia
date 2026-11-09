"""Red Queen dynamics: a two-population arms race, disengagement, and a Pareto-coevolution example.

Article: red-queen-dynamics. Complements red_queen.py (one-population games).

Part 1. A two-population numbers game in the spirit of Watson and Pollack (2001); the
details are ours. Hosts and parasites are real numbers; a host x beats a parasite y when
x > y, and the parasite wins otherwise. Each population has N = 50 members; every host meets
every parasite. A host's relative fitness is the fraction of the 50 parasites it beats, a
parasite's the fraction of hosts it beats. Each population is then replaced by binary
tournament selection on its own relative fitness (two draws with replacement, the fitter
wins, ties to the first) and Gaussian mutation with sigma = 0.05. No crossover, no elitism.
300 generations, seeds 0..29 (numpy.random.default_rng(seed)).
  engaged      both populations start uniform on [0, 1)
  disengaged   hosts start uniform on [0, 1), parasites on [3, 4): every parasite beats
               every host, so every individual of each population has the same fitness
  asymmetric   both start uniform on [0, 1), but hosts mutate with sigma = 0.02 and
               parasites with sigma = 0.2
Recorded per generation (before selection): the mean value of each population (an absolute
measure the algorithm never sees), the mean relative fitness of the hosts, and whether the
populations are engaged (some host beats some parasite and some parasite beats some host,
so that not every contest has the same outcome). Printed: median [Q1, Q3] over 30 runs at
generations 0, 100, 200, 299, the number of runs still disengaged at the end, and the
generation at which disengaged runs first make contact. Curves in data/red_queen_two_pop.json.

Part 2. Pareto coevolution on a small learner-by-test outcome matrix of our own (1 = the
learner passes the test). For each learner: total score and the learners that Pareto-
dominate it (at least as good on every test, better on one). For each test: the number of
learners that fail it and the number of unordered pairs of learners it distinguishes (one
passes, the other fails).

Run: python tools/experiments/evolution/red_queen_extra.py
"""
import json
from itertools import combinations
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data"
N, G, SIGMA = 50, 300, 0.05
SEEDS = range(30)


def tournament(rng, fit, pop):
    a = rng.integers(0, len(pop), len(pop))
    b = rng.integers(0, len(pop), len(pop))
    return pop[np.where(fit[b] > fit[a], b, a)]


def run(cond, seed):
    rng = np.random.default_rng(seed)
    sh, sp = (0.02, 0.2) if cond == "asymmetric" else (SIGMA, SIGMA)
    hosts = rng.random(N)
    paras = rng.random(N) + (3.0 if cond == "disengaged" else 0.0)
    rec = {"host_mean": [], "para_mean": [], "host_fit": [], "engaged": []}
    for g in range(G):
        win = hosts[:, None] > paras[None, :]          # host i beats parasite j
        hf = win.mean(axis=1)
        pf = (~win).mean(axis=0)
        rec["host_mean"].append(float(hosts.mean()))
        rec["para_mean"].append(float(paras.mean()))
        rec["host_fit"].append(float(hf.mean()))
        rec["engaged"].append(bool(win.any() and (~win).any()))
        hosts = tournament(rng, hf, hosts) + rng.normal(0, sh, N)
        paras = tournament(rng, pf, paras) + rng.normal(0, sp, N)
    return {k: np.array(v) for k, v in rec.items()}


def q(x):
    m, a, b = np.percentile(x, [50, 25, 75])
    return f"{m:.3f} [{a:.3f}, {b:.3f}]"


def part1():
    print("Part 1. Two-population numbers game, N = 50, sigma = 0.05, 30 seeds")
    out = {}
    for cond in ("engaged", "disengaged", "asymmetric"):
        runs = [run(cond, s) for s in SEEDS]
        H = np.array([r["host_mean"] for r in runs])
        P = np.array([r["para_mean"] for r in runs])
        F = np.array([r["host_fit"] for r in runs])
        E = np.array([r["engaged"] for r in runs])
        print(f"  {cond}:")
        for g in (0, 100, 200, 299):
            print(f"    gen {g:3d}: host mean {q(H[:, g])}, parasite mean {q(P[:, g])}, "
                  f"host relative fitness {q(F[:, g])}")
        print(f"    host relative fitness averaged over generations 50..299: "
              f"{q(F[:, 50:].mean(axis=1))}")
        if cond == "engaged":
            spells = []
            for f in F[:, 50:]:
                side, best, cur, prev = np.sign(f - 0.5), 0, 0, 0
                for x in side:
                    cur = cur + 1 if (x == prev and x != 0) else 1
                    prev = x
                    best = max(best, cur)
                spells.append(best)
            print(f"    longest spell (generations 50..299) with the hosts' mean relative fitness "
                  f"on one side of 0.5: median {np.median(spells):.1f}, range {min(spells)} to "
                  f"{max(spells)}; seed 0 range of host relative fitness over generations "
                  f"50..299: {F[0, 50:].min():.2f} to {F[0, 50:].max():.2f}; largest gap between "
                  f"the population means in seed 0 after generation 50: "
                  f"{np.abs(H[0, 50:] - P[0, 50:]).max():.3f}")
        print(f"    runs engaged at generation 299: {int(E[:, -1].sum())}/30; "
              f"share of generations engaged, median {np.median(E.mean(axis=1)):.3f}")
        if cond == "disengaged":
            first = [int(np.argmax(e)) for e in E if e.any()]
            print(f"    runs that ever made contact: {len(first)}/30"
                  + (f", median first generation {np.median(first):.0f}" if first else ""))
            gap = P - H
            print(f"    gap parasite mean - host mean: gen 0 {q(gap[:, 0])}, gen 299 {q(gap[:, -1])}")
        out[cond] = {k: {"median": np.median(A, axis=0).round(4).tolist(),
                         "q1": np.percentile(A, 25, axis=0).round(4).tolist(),
                         "q3": np.percentile(A, 75, axis=0).round(4).tolist()}
                     for k, A in (("host_mean", H), ("para_mean", P), ("host_fit", F))}
    DATA.mkdir(exist_ok=True)
    (DATA / "red_queen_two_pop.json").write_text(json.dumps(out))
    print()


LEARNERS = ["L1", "L2", "L3", "L4"]
TESTS = ["T1", "T2", "T3", "T4", "T5"]
OUTCOME = np.array([
    [1, 1, 0, 0, 1],   # L1
    [1, 1, 1, 0, 1],   # L2
    [0, 0, 0, 1, 1],   # L3
    [1, 0, 1, 0, 1],   # L4
])


def part2():
    print("Part 2. Pareto coevolution example (rows learners, columns tests, 1 = pass)")
    for name, row in zip(LEARNERS, OUTCOME):
        dom = [LEARNERS[j] for j in range(len(LEARNERS))
               if np.all(OUTCOME[j] >= row) and np.any(OUTCOME[j] > row)]
        print(f"  {name}: {row.tolist()} total {row.sum()}, dominated by {dom or 'none'}")
    for t, name in enumerate(TESTS):
        col = OUTCOME[:, t]
        pairs = [(LEARNERS[a], LEARNERS[b]) for a, b in combinations(range(len(LEARNERS)), 2)
                 if col[a] != col[b]]
        print(f"  {name}: failed by {int((col == 0).sum())} learners; distinguishes "
              f"{len(pairs)} pairs {pairs}")


if __name__ == "__main__":
    part1()
    part2()
