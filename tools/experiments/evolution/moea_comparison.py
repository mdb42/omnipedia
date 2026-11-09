"""How different MOEAs turn objective vectors into selection decisions, computed.

Article: multi-objective-evolutionary-algorithms.

Part 1. Fitness assignment on the nine-point example of the nsga-ii article (both objectives
        minimized): MOGA's rank 1 + (number of dominators) (Fonseca and Fleming, 1993), NSGA's
        front index (Srinivas and Deb, 1994), and SPEA2's strength S, raw fitness R, density D
        and fitness F = R + D (Zitzler, Laumanns and Thiele, 2001), with k = sqrt(9) = 3 and
        Euclidean distance in objective space.
Part 2. Decomposition: Tchebycheff values g = max_i lambda_i |f_i - z_i| of the nine points
        for five weight vectors, with z* = (1, 1), the best value of each objective among the
        nine; and the weighted sum for comparison.
Part 3. One of the five points of the first front {A, B, C, D, E} must be removed. Which one
        does each philosophy pick? NSGA-II: smallest crowding distance. Hypervolume (as in
        SMS-EMOA): smallest exclusive hypervolume contribution, reference point (10, 9).
        IBEA: smallest fitness under the adaptive additive-epsilon scheme of Zitzler and
        Kuenzli (2004), objectives scaled to [0, 1] over the five points, kappa = 0.05.
Part 4. NSGA-II, MOEA/D (Tchebycheff) and IBEA (adaptive, additive epsilon) on ZDT1 and ZDT2
        with n = 30, population N = 20 and 1,000 generations (20,020 evaluations each, enough
        for all three to converge; at 250 generations none had), 30 seeds each. All three use the reference SBX and polynomial
        mutation of nsga2.py with eta_c = eta_m = 20 and p_m = 1/n.
          NSGA-II: as in nsga2.py, p_c = 0.9.
          MOEA/D: weight vectors (i/19, 1 - i/19), i = 0..19; neighbourhood T = 5 closest weight
            vectors (including its own); z* initialised from P0; for each subproblem in turn, two
            parents drawn at random from its neighbourhood, SBX with probability 1 producing one
            child, polynomial mutation, update z*, replace each neighbour whose Tchebycheff value
            the child does not exceed (Zhang and Li, 2007, Section III and V-E; they used T = 20
            with N = 100, a fifth of the population; T = 5 is a quarter of it here). No external
            archive.
          IBEA: population 20, 20 offspring per generation by binary tournament on fitness,
            p_c = 0.9; environmental selection removes the lowest-fitness member of the 40 and
            updates the rest until 20 remain (Zitzler and Kuenzli, 2004, Algorithms 1 and 2),
            kappa = 0.05.
        Measured on the non-dominated members of the final population: HV with reference
        (1.1, 1.1), IGD against 10,000 front points, Schott's spacing, and the number of
        distinct non-dominated points. Median and IQR over the 30 runs. Also counts, per run, the
        members that are dominated or duplicate another member, and whether they all lie within
        0.001 of an end of the front in f1. The run with the median
        HV of each algorithm on each problem is saved for the figure.

Writes tools/experiments/evolution/data/moea_comparison.json for
tools/figures/multi-objective-evolutionary-algorithms.py.

Run: python tools/experiments/evolution/moea_comparison.py         (all parts, about 10 minutes)
     python tools/experiments/evolution/moea_comparison.py quick   (parts 1 to 3)
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nsga2 as ng  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "moea_comparison.json")
NAMES = list("ABCDEFGHI")
PTS = np.array([[1, 8], [2, 5], [4, 4], [6, 2], [9, 1], [3, 7], [5, 5], [7, 3], [8, 6]], float)


# ---------------------------------------------------------------- part 1
def spea2_fitness(F, k):
    D = ng.dominates_matrix(F)
    S = D.sum(axis=1)                         # how many each one dominates
    R = np.array([S[D[:, j]].sum() for j in range(len(F))])   # sum of strengths of dominators
    dist = np.sqrt(((F[:, None, :] - F[None, :, :]) ** 2).sum(axis=2))
    sig = np.sort(dist, axis=1)[:, k]         # column 0 is the point itself
    Dn = 1 / (sig + 2)
    return S, R, sig, Dn, R + Dn


def part1():
    print("Part 1. Fitness assignment on the nine-point example")
    D = ng.dominates_matrix(PTS)
    dominators = D.sum(axis=0)
    fronts = ng.fast_non_dominated_sort(PTS)
    front = {int(q): i + 1 for i, fr in enumerate(fronts) for q in fr}
    k = int(np.sqrt(len(PTS)))
    S, R, sig, Dn, Fs = spea2_fitness(PTS, k)
    print(f"  SPEA2 k = {k}")
    print("  pt  f        MOGA rank  NSGA front  SPEA2 S  R   sigma_k  D       F")
    for i, nm in enumerate(NAMES):
        print(f"  {nm}   {tuple(int(v) for v in PTS[i])!s:8} {1 + dominators[i]:>5d} {front[i]:>10d} "
              f"{S[i]:>8d} {R[i]:>3d} {sig[i]:>8.3f} {Dn[i]:.4f} {Fs[i]:.4f}")
    print()


# ---------------------------------------------------------------- part 2
def part2():
    z = PTS.min(axis=0)
    W = [(0.1, 0.9), (0.3, 0.7), (0.5, 0.5), (0.7, 0.3), (0.9, 0.1)]
    print(f"Part 2. Tchebycheff values max_i w_i |f_i - z_i| with z* = {z.tolist()}")
    print("  weights     " + "".join(f"{n:>7}" for n in NAMES) + "   best (Tch.)   best (weighted sum)")
    for w in W:
        w = np.array(w)
        g = np.max(w * np.abs(PTS - z), axis=1)
        ws = PTS @ w
        best = [NAMES[i] for i in np.flatnonzero(np.isclose(g, g.min()))]
        bws = [NAMES[i] for i in np.flatnonzero(np.isclose(ws, ws.min()))]
        print(f"  {w.tolist()!s:11} " + "".join(f"{v:>7.2f}" for v in g)
              + f"   {','.join(best):>10}   {','.join(bws)} ({ws.min():.2f})")
    print()


# ---------------------------------------------------------------- part 3
def hv_contributions(F, ref):
    order = np.argsort(F[:, 0])
    P = F[order]
    c = np.empty(len(P))
    for k in range(len(P)):
        right = P[k + 1, 0] if k + 1 < len(P) else ref[0]
        up = P[k - 1, 1] if k > 0 else ref[1]
        c[k] = (right - P[k, 0]) * (up - P[k, 1])
    out = np.empty(len(P))
    out[order] = c
    return out


def eps_indicator(F):
    """I[a, b] = I_eps+({a}, {b}) = max_i (f_i(a) - f_i(b)): the shift a needs to weakly dominate b."""
    return np.max(F[:, None, :] - F[None, :, :], axis=2)


def ibea_fitness(F, kappa=0.05):
    lo, hi = F.min(axis=0), F.max(axis=0)
    span = np.where(hi > lo, hi - lo, 1.0)
    Fs = (F - lo) / span
    I = eps_indicator(Fs)
    c = np.abs(I).max()
    c = c if c > 0 else 1.0
    E = np.exp(-I / (c * kappa))          # E[a, b] = exp(-I(a, b) / (c kappa))
    np.fill_diagonal(E, 0.0)
    fit = -E.sum(axis=0)                   # F(b) = sum over a != b of -exp(-I(a, b)/(c kappa))
    return fit, E


def part3():
    F = PTS[:5]
    nm = NAMES[:5]
    cd = ng.crowding_distance(F)
    hv = hv_contributions(F, (10.0, 9.0))
    fit, _ = ibea_fitness(F)
    I = eps_indicator((F - F.min(axis=0)) / (F.max(axis=0) - F.min(axis=0)))
    print("Part 3. One of A-E must go")
    print("  scaled objectives:", {n: tuple(np.round(v, 4).tolist()) for n, v in
                                    zip(nm, (F - F.min(axis=0)) / (F.max(axis=0) - F.min(axis=0)))})
    print("  epsilon+ I(row, col) on scaled objectives:")
    for i in range(5):
        print("   ", nm[i], " ".join(f"{v:7.4f}" for v in I[i]))
    print(f"  c = max |I| = {np.abs(I).max():.4f}")
    print("  pt  crowding   HV contribution (ref (10, 9))   IBEA fitness")
    for i in range(5):
        print(f"  {nm[i]}   {cd[i]:>8.4f}   {hv[i]:>6.2f}   {fit[i]:.6f}")
    finite = np.where(np.isinf(cd), np.inf, cd)
    print(f"  NSGA-II removes {nm[int(np.argmin(finite))]}; hypervolume removes "
          f"{','.join(nm[i] for i in np.flatnonzero(np.isclose(hv, hv.min())))}; IBEA removes {nm[int(np.argmin(fit))]}")
    for ref in [(10.0, 9.0), (11.0, 10.0), (12.0, 11.0)]:
        h = hv_contributions(F, ref)
        print(f"    HV contributions with reference {ref}: " + ", ".join(f"{n} {v:g}" for n, v in zip(nm, h)))
    print()


# ---------------------------------------------------------------- part 4
N4, GENS4, T4, KAPPA = 20, 1000, 5, 0.05


def nsga2_run(name, seed):
    rng = np.random.default_rng(seed)
    X = rng.random((N4, ng.NVAR))
    F = ng.zdt(name, X)
    _, rank, crowd = ng.rank_and_crowd(F)
    for _ in range(GENS4):
        Q = ng.make_offspring(X, rank, crowd, rng)
        RX, RF = np.vstack([X, Q]), np.vstack([F, ng.zdt(name, Q)])
        keep = ng.survivor_selection(RF, N4)
        X, F = RX[keep], RF[keep]
        _, rank, crowd = ng.rank_and_crowd(F)
    return F


def moead_run(name, seed):
    rng = np.random.default_rng(seed)
    W = np.column_stack([np.arange(N4) / (N4 - 1), 1 - np.arange(N4) / (N4 - 1)])
    dW = np.sqrt(((W[:, None, :] - W[None, :, :]) ** 2).sum(axis=2))
    B = np.argsort(dW, axis=1, kind="stable")[:, :T4]
    X = rng.random((N4, ng.NVAR))
    F = ng.zdt(name, X)
    z = F.min(axis=0)
    for _ in range(GENS4):
        for i in range(N4):
            k, l = rng.choice(B[i], size=2, replace=False)
            y, _ = ng.sbx_reference(X[k], X[l], rng)
            y = ng.pm_reference(y, rng)
            fy = ng.zdt(name, y[None, :])[0]
            z = np.minimum(z, fy)
            for j in B[i]:
                if np.max(W[j] * np.abs(fy - z)) <= np.max(W[j] * np.abs(F[j] - z)):
                    X[j], F[j] = y, fy
    return F


def ibea_run(name, seed):
    rng = np.random.default_rng(seed)
    X = rng.random((N4, ng.NVAR))
    F = ng.zdt(name, X)
    for gen in range(GENS4 + 1):
        fit, E = ibea_fitness(F, KAPPA)
        alive = list(range(len(F)))
        while len(alive) > N4:
            worst = alive[int(np.argmin(fit[alive]))]
            alive.remove(worst)
            fit[alive] += E[worst, alive]
        X, F, fit = X[alive], F[alive], fit[alive]
        if gen == GENS4:
            break
        pool = []
        for _ in range(N4):
            a, b = rng.integers(len(F), size=2)
            pool.append(a if fit[a] >= fit[b] else b)
        kids = []
        for k in range(0, N4, 2):
            p1, p2 = X[pool[k]], X[pool[k + 1]]
            c1, c2 = ng.sbx_reference(p1, p2, rng) if rng.random() < ng.PC else (p1.copy(), p2.copy())
            kids += [ng.pm_reference(c1, rng), ng.pm_reference(c2, rng)]
        Q = np.array(kids)
        X, F = np.vstack([X, Q]), np.vstack([F, ng.zdt(name, Q)])
    return F


def nondominated_unique(F):
    F = np.unique(F, axis=0)
    D = ng.dominates_matrix(F)
    return F[~D.any(axis=0)]


def spacing(P):
    if len(P) < 2:
        return float("nan")
    d = np.abs(P[:, None, :] - P[None, :, :]).sum(axis=2)
    np.fill_diagonal(d, np.inf)
    di = d.min(axis=1)
    return float(np.sqrt(((di - di.mean()) ** 2).sum() / (len(di) - 1)))


def part4():
    ng.OPERATORS = "reference"
    algs = [("NSGA-II", nsga2_run), ("MOEA/D", moead_run), ("IBEA", ibea_run)]
    out = {}
    print(f"Part 4. N = {N4}, {GENS4} generations, n = {ng.NVAR}, 30 runs; median (IQR)")
    for prob in ["ZDT1", "ZDT2"]:
        PF = ng.pareto_front(prob, 10_000)
        print(f"  {prob}: HV of the front {ng.hypervolume_2d(PF, ng.REF):.4f}; "
              f"{N4} evenly spaced front points: HV {ng.hypervolume_2d(ng.pareto_front(prob, N4), ng.REF):.4f}, "
              f"IGD {ng.mean_min_dist(PF, ng.pareto_front(prob, N4)):.4f}, "
              f"spacing {spacing(ng.pareto_front(prob, N4)):.4f}")
        out[prob] = {}
        for an, fn in algs:
            rows, finals, lost, at_ends = [], [], [], 0
            for seed in range(ng.RUNS):
                Fpop = fn(prob, seed)
                A = nondominated_unique(Fpop)
                finals.append(A)
                # members that are dominated or copies of another member, and whether all of
                # them sit within 0.001 of an end of the front (f1 = 0 or f1 = 1)
                unused = {tuple(a) for a in A.tolist()}
                extra = []
                for f in Fpop.tolist():
                    if tuple(f) in unused:
                        unused.discard(tuple(f))
                    else:
                        extra.append(f)
                lost.append(len(extra))
                if extra and all(f[0] < 0.001 or f[0] > 0.999 for f in extra):
                    at_ends += 1
                rows.append([ng.hypervolume_2d(A, ng.REF), ng.mean_min_dist(PF, A), spacing(A), len(A),
                             ng.mean_min_dist(A, PF)])
            R = np.array(rows)
            med_run = int(np.argsort(R[:, 0])[len(R) // 2])
            out[prob][an] = {"median_run_seed": med_run, "front": finals[med_run].tolist(),
                             "stats": {}}
            line = []
            for k, lab in enumerate(["HV", "IGD", "spacing", "points", "GD"]):
                q1, med, q3 = np.percentile(R[:, k], [25, 50, 75])
                out[prob][an]["stats"][lab] = [q1, med, q3]
                line.append(f"{lab} {med:.4g} ({q1:.4g} to {q3:.4g})")
            print(f"    {an:8} " + "; ".join(line) + f"; median-HV run: seed {med_run}")
            print(f"             dominated or duplicate members: per run {sorted(lost)}; runs in which "
                  f"all of them lie within 0.001 of f1 = 0 or f1 = 1: {at_ends}")
    out["weights"] = np.column_stack([np.arange(N4) / (N4 - 1), 1 - np.arange(N4) / (N4 - 1)]).tolist()
    return out


def main():
    part1()
    part2()
    part3()
    if len(sys.argv) > 1 and sys.argv[1] == "quick":
        return
    data = part4()
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w") as fh:
        json.dump(data, fh, separators=(",", ":"))
    print("wrote", DATA)


if __name__ == "__main__":
    main()
