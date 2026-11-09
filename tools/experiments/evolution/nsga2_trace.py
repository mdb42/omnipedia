"""NSGA-II traced: one generation in detail, convergence by generation, and SBX's exchange.

Article: nsga-ii. Uses the NSGA-II implementation in nsga2.py unchanged.

Part 1. One generation, small enough to follow by hand. ZDT1 (n = 30), N = 10, reference
        operators, seed 0. The random parents P_0 and their offspring Q_0 are merged into R_0
        (20 members), sorted into fronts, and truncated to P_1. The script prints every
        member's objectives, front and crowding distance, and which members survive.
Part 2. Convergence by generation. ZDT1, the paper's settings (N = 100, 250 generations), the
        three operator sets of nsga2.py, seeds 0 to 29 (the same runs as nsga2.py). After every
        generation it records GD of the population's first front against 10,000 front points;
        prints the median and IQR at selected generations and checks that the final values
        equal those of nsga2.run. Also stores the seed-0 population at generations 0, 10, 50
        and 250 for the reference and basic operators.
Part 3. Where SBX puts a child. Parents p1 = (0.2, 0.7) and p2 = (0.7, 0.2) in two variables,
        eta_c = 20, each variable crossed with probability 0.5 (as in nsga2.py), 4,000 crossings,
        seed 7. Counts in which quadrant around the parents the first child lands, for the basic
        operator and for the basic operator with exchange.

Writes tools/experiments/evolution/data/nsga2_trace.json for tools/figures/nsga-ii.py.

Run: python tools/experiments/evolution/nsga2_trace.py          (all parts, about 12 minutes)
     python tools/experiments/evolution/nsga2_trace.py quick    (parts 1 and 3 only)
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsga2 as ng  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "nsga2_trace.json")
NAMES = [chr(ord("a") + k) for k in range(20)]


# ---------------------------------------------------------------- part 1
def one_generation(seed=0, N=10, t_show=0):
    ng.OPERATORS = "reference"
    rng = np.random.default_rng(seed)
    X = rng.random((N, ng.NVAR))
    F = ng.zdt("ZDT1", X)
    _, rank, crowd = ng.rank_and_crowd(F)
    for t in range(t_show + 1):
        Q = ng.make_offspring(X, rank, crowd, rng)
        RX = np.vstack([X, Q])
        RF = np.vstack([F, ng.zdt("ZDT1", Q)])
        if t == t_show:
            break
        keep = ng.survivor_selection(RF, N)
        X, F = RX[keep], RF[keep]
        _, rank, crowd = ng.rank_and_crowd(F)
    fronts = ng.fast_non_dominated_sort(RF)
    keep = ng.survivor_selection(RF, N)
    out = {"N": N, "seed": seed, "t": t_show, "points": []}
    print(f"Part 1. One generation of NSGA-II on ZDT1: N = {N}, seed {seed}, R_{t_show} = P_{t_show} + Q_{t_show}")
    print("  members a-j are the parents P_t, k-t the offspring Q_t")
    front_of = {}
    cd_all = {}
    for i, fr in enumerate(fronts):
        cd = ng.crowding_distance(RF[fr])
        for q, c in zip(fr, cd):
            front_of[int(q)] = i + 1
            cd_all[int(q)] = float(c)
    for i, fr in enumerate(fronts):
        members = sorted(fr, key=lambda q: RF[q, 0])
        print(f"  Front {i + 1} ({len(fr)} members), sorted by f1:")
        for q in members:
            c = cd_all[q]
            print(f"    {NAMES[q]} ({'parent' if q < N else 'child '}) f = ({RF[q, 0]:.3f}, {RF[q, 1]:.3f})  "
                  f"crowding {'inf' if np.isinf(c) else f'{c:.3f}'}  {'kept' if q in keep else 'rejected'}")
    for q in range(2 * N):
        out["points"].append({"name": NAMES[q], "parent": bool(q < N), "f": [float(v) for v in RF[q]],
                              "front": front_of[q], "crowd": None if np.isinf(cd_all[q]) else cd_all[q],
                              "kept": bool(q in keep)})
    sizes = [len(fr) for fr in fronts]
    print(f"  Front sizes {sizes}; survivors: {', '.join(NAMES[q] for q in sorted(keep))}")
    print(f"  Parents surviving: {sum(1 for q in keep if q < N)}, offspring surviving: {sum(1 for q in keep if q >= N)}")
    print()
    return out


# ---------------------------------------------------------------- part 2
def run_trace(name, seed, PF, snaps=()):
    """nsga2.run with a GD record after every generation (identical random stream)."""
    rng = np.random.default_rng(seed)
    X = rng.random((ng.N, ng.NVAR))
    F = ng.zdt(name, X)
    fronts, rank, crowd = ng.rank_and_crowd(F)
    gd = [ng.mean_min_dist(F[rank == 1], PF)]
    snap = {0: F.tolist()} if 0 in snaps else {}
    for g in range(1, ng.GENS + 1):
        Q = ng.make_offspring(X, rank, crowd, rng)
        RX = np.vstack([X, Q])
        RF = np.vstack([F, ng.zdt(name, Q)])
        keep = ng.survivor_selection(RF, ng.N)
        X, F = RX[keep], RF[keep]
        _, rank, crowd = ng.rank_and_crowd(F)
        gd.append(ng.mean_min_dist(F[rank == 1], PF))
        if g in snaps:
            snap[g] = F.tolist()
    return np.array(gd), snap, F[rank == 1]


def convergence():
    PF = ng.pareto_front("ZDT1", 10_000)
    out = {"gens": list(range(ng.GENS + 1)), "variants": {}, "snapshots": {}}
    print("Part 2. GD of the first front by generation, ZDT1, N = 100, 30 runs: median (IQR)")
    for ops in ["reference", "basic", "basic+exchange"]:
        ng.OPERATORS = ops
        G = []
        for seed in range(ng.RUNS):
            snaps = (0, 10, 50, 250) if seed == 0 and ops in ("reference", "basic") else ()
            gd, snap, final = run_trace("ZDT1", seed, PF, snaps)
            if seed == 0:
                check = ng.run("ZDT1", 0)
                assert np.allclose(np.sort(check, axis=0), np.sort(final, axis=0)), "trace differs from nsga2.run"
                if snap:
                    out["snapshots"][ops] = {str(k): v for k, v in snap.items()}
            G.append(gd)
        G = np.array(G)
        q1, med, q3 = np.percentile(G, [25, 50, 75], axis=0)
        out["variants"][ops] = {"q1": q1.tolist(), "median": med.tolist(), "q3": q3.tolist()}
        print(f"  {ops}:")
        for g in [0, 10, 25, 50, 100, 150, 250]:
            print(f"    generation {g:3d}: {med[g]:.5f} ({q1[g]:.5f} to {q3[g]:.5f})")
        below = [int(np.argmax(G[r] < 0.01)) if (G[r] < 0.01).any() else None for r in range(len(G))]
        reached = [b for b in below if b is not None]
        print(f"    runs reaching GD < 0.01: {len(reached)} of {len(G)}"
              + (f", median first generation {np.median(reached):.0f}" if reached else ""))
    print("  (seed 0 final fronts checked equal to nsga2.run)\n")
    return out


# ---------------------------------------------------------------- part 3
def sbx_children(n=4000, seed=7):
    p1, p2 = np.array([0.2, 0.7]), np.array([0.7, 0.2])
    out = {"p1": p1.tolist(), "p2": p2.tolist()}
    print("Part 3. First child of SBX (eta_c = 20, each variable crossed with probability 0.5),"
          f" parents p1 = {p1.tolist()}, p2 = {p2.tolist()}, {n} crossings, seed {seed}")
    for label, exch in [("basic", False), ("basic+exchange", True)]:
        rng = np.random.default_rng(seed)
        C = np.array([ng.sbx_basic(p1, p2, rng, exchange=exch)[0] for _ in range(n)])
        near1 = np.abs(C - p1) < np.abs(C - p2)        # per variable: nearer p1's value
        quad = {"near p1 in both": float(np.mean(near1[:, 0] & near1[:, 1])),
                "near p2 in x1 only": float(np.mean(~near1[:, 0] & near1[:, 1])),
                "near p2 in x2 only": float(np.mean(near1[:, 0] & ~near1[:, 1])),
                "near p2 in both": float(np.mean(~near1[:, 0] & ~near1[:, 1]))}
        same = float(np.mean(np.all(C == p1, axis=1)))
        print(f"  {label}: " + ", ".join(f"{k} {v:.3f}" for k, v in quad.items())
              + f"; identical to p1 {same:.3f}")
        out[label] = {"children": C[:600].round(5).tolist(), "quadrants": quad}
    print()
    return out


def main():
    quick = len(sys.argv) > 1 and sys.argv[1] == "quick"
    data = {"one_generation": one_generation(), "sbx": sbx_children()}
    if quick:
        return
    data["convergence"] = convergence()
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print("wrote", DATA)


if __name__ == "__main__":
    main()
