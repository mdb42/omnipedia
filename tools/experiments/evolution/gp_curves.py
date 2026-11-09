"""Per-generation records of the genetic programming runs, for the figures of the GP articles.

Articles: symbolic-regression, bloat-in-genetic-programming (figures drawn by
tools/figures/symbolic-regression.py and tools/figures/bloat-in-genetic-programming.py).

The runs are exactly those of symbolic_regression.py and bloat.py (same GP system, same seeds,
same fitness cases): the functions passed as `track` only read the population after each
generation and draw any random numbers they need from their own generators, so the runs'
own random streams are untouched. This script records what those scripts summarize:

1. Symbolic regression, Parts 1 and 2 (stop on success): for every seed and generation, the
   best error in the population and, for the quartic, the best program (prefix, 17
   significant digits; see slim() for how the file stores it).
2. Symbolic regression, Part 4 (noisy quadratic, 50 generations): training MAE, test MAE and
   size of each generation's best training program, every generation.
3. Bloat, every condition of bloat.py: per generation, best error, mean size, maximum size,
   and whether some program scores all 20 hits.
4. Neutral crossover, "no limit" and "depth 17" conditions: each generation, 200 crossovers
   between tournament winners (tournaments of 7 on the generation's errors, 90/10 node
   selection, the condition's depth limit), drawn from random.Random(10_000 * seed + gen).
   Recorded: the fraction of children whose error equals their first parent's exactly, and
   the fraction that are also a different program from the first parent (a change of code
   that selection cannot see).

Output: tools/experiments/evolution/data/gp_curves.json, and a short printed summary:
solved-run counts (to check against the articles), and the neutral-crossover fractions,
median [Q1, Q3] over 30 runs, at generations 0, 10, ..., 50.

Run: python tools/experiments/evolution/gp_curves.py   (about 10 minutes on 16 cores)
"""
import json
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp  # noqa: E402
import symbolic_regression as sr  # noqa: E402
import bloat  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "gp_curves.json")
N_XO = 200


def _best_track(gen, pop, errs):
    i = min(range(len(pop)), key=errs.__getitem__)
    e = errs[i]
    return (e if math.isfinite(e) else None), gp.to_prefix(pop[i], 17)


def job_sr(args):
    problem, seed = args
    if problem == "quadratic":
        r = sr.run_gp(sr.quadratic_pset(), sr.QUAD_X, sr.QUAD_Y, seed, track=_best_track)
    else:
        r = sr.run_gp(sr.koza_pset(), sr.QUART_X, sr.QUART_Y, seed, track=_best_track)
    return problem, seed, r["solved_at"], gp.to_prefix(r["best"], 17), r["track"]


def job_overfit(seed):
    return sr.job_overfit(seed)


class _Tracker:
    def __init__(self, seed, max_depth, neutral):
        self.seed, self.max_depth, self.neutral = seed, max_depth, neutral

    def __call__(self, gen, pop, errs):
        solved = bloat._solved_track(gen, pop, errs)
        if not self.neutral:
            return solved, None, None
        rng = random.Random(10_000 * self.seed + gen)
        same_fit = same_fit_new_code = 0
        for _ in range(N_XO):
            a = gp.tournament(errs, sr.TOURN, rng)
            b = gp.tournament(errs, sr.TOURN, rng)
            child = gp.crossover(pop[a], pop[b], rng, 0.9, self.max_depth)
            e = sr.raw_fitness(child, sr.QUART_X, sr.QUART_Y)
            if e == errs[a] or (math.isinf(e) and math.isinf(errs[a])):
                same_fit += 1
                if gp.to_prefix(child, 17) != gp.to_prefix(pop[a], 17):
                    same_fit_new_code += 1
        return solved, same_fit / N_XO, same_fit_new_code / N_XO


def job_bloat(args):
    name, seed = args
    sys.setrecursionlimit(100000)
    kw = dict(bloat.CONDITIONS)[name]
    neutral = name in ("no limit", "depth 17")
    r = sr.run_gp(sr.koza_pset(), sr.QUART_X, sr.QUART_Y, seed, stop_on_success=False,
                  track=_Tracker(seed, kw.get("max_depth"), neutral), **kw)
    return name, seed, r["history"], r["track"]


def main():
    data = {}
    res = sorted(sr.pool_map(job_sr, [(p, s) for p in ("quadratic", "quartic") for s in sr.SEEDS]))
    for problem in ("quadratic", "quartic"):
        rows = [r for r in res if r[0] == problem]
        data[problem] = [{"seed": s, "solved_at": g, "best": b,
                          "best_error": [t[0] for t in trk], "best_program": [t[1] for t in trk]}
                         for _, s, g, b, trk in rows]
        print(f"{problem}: {sum(1 for r in rows if r[2] is not None)} of 30 runs solved")

    over = sorted(sr.pool_map(job_overfit, sr.SEEDS))
    data["overfit"] = [{"seed": s, "train": [t[0] for t in trk], "test": [t[1] for t in trk],
                        "size": [t[2] for t in trk]} for s, trk in over]
    data["overfit_true_train_mae"] = float(np.mean(np.abs(sr.NOISY_X ** 2 + sr.NOISY_X + 1 - sr.NOISY_Y)))

    jobs = [(name, s) for name, _ in bloat.CONDITIONS for s in sr.SEEDS]
    bl = sr.pool_map(job_bloat, jobs)
    data["bloat"] = {}
    for name, _ in bloat.CONDITIONS:
        rows = sorted([r for r in bl if r[0] == name], key=lambda r: r[1])
        data["bloat"][name] = [{
            "seed": s,
            "best_error": [h[0] if math.isfinite(h[0]) else None for h in hist],
            "mean_size": [h[1] for h in hist],
            "max_size": [h[2] for h in hist],
            "solved": [t[0] for t in trk],
            "neutral": [t[1] for t in trk],
            "neutral_new_code": [t[2] for t in trk],
        } for _, s, hist, trk in rows]
        print(f"bloat {name}: {sum(1 for r in rows if any(t[0] for t in r[3]))} of 30 runs with 20 hits; "
              f"median mean size at gen 50 "
              f"{np.median([r[2][-1][1] for r in rows]):.1f}")
    for name in ("no limit", "depth 17"):
        runs = data["bloat"][name]
        print(f"neutral crossover, {name}: gen | same error | same error, different code")
        for g in range(0, 51, 10):
            a = [r["neutral"][g] for r in runs]
            b = [r["neutral_new_code"][g] for r in runs]
            print(f"   {g:2d} | {sr.fmt_q(a, 3)} | {sr.fmt_q(b, 3)}")
    with open(OUT, "w") as f:
        json.dump(slim(data), f, separators=(",", ":"))
    print("wrote", OUT)


def slim(data):
    """Shrink the file without losing anything the articles use.

    - floats rounded to 6 significant digits;
    - the quadratic runs' per-generation best programs are not stored (only the final `best`);
    - in the quartic runs, `best_program[g]` is null when it equals `best_program[g - 1]`
      (readers forward-fill it);
    - `solved` is stored as 0/1, and the neutral-crossover lists only for the two conditions
      that measure them.
    """
    def rnd(x):
        if isinstance(x, bool):
            return int(x)
        if isinstance(x, float):
            return float(f"{x:.6g}")
        if isinstance(x, list):
            return [rnd(v) for v in x]
        if isinstance(x, dict):
            return {k: rnd(v) for k, v in x.items()}
        return x
    out = rnd(data)
    for run in out["quadratic"]:
        run.pop("best_program", None)
    for run in out["quartic"]:
        bp = run["best_program"]
        run["best_program"] = [p if i == 0 or p != bp[i - 1] else None for i, p in enumerate(bp)]
    for name, runs in out["bloat"].items():
        for run in runs:
            if all(v is None for v in run.get("neutral", [])):
                run.pop("neutral", None)
                run.pop("neutral_new_code", None)
    return out


def forward_fill(programs):
    """Undo the deduplication of `best_program` done by slim()."""
    out = []
    for p in programs:
        out.append(out[-1] if p is None else p)
    return out


if __name__ == "__main__":
    main()
