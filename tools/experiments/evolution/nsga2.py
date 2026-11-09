"""NSGA-II (Deb, Pratap, Agarwal and Meyarivan, 2002) on ZDT1, ZDT2 and ZDT3.

Article: nsga-ii.

Part 1 prints a worked example: fast non-dominated sorting and crowding distance on nine
points, and the survivor selection that fills a population of N = 7 from them.

Part 2 runs a real-coded NSGA-II with the paper's settings on three test problems of Zitzler,
Deb and Thiele (2000), each with n = 30 variables in [0, 1]:
    f1(x) = x1,   g(x) = 1 + 9 * sum(x2..xn) / (n - 1)
    ZDT1: f2 = g * (1 - sqrt(f1/g))
    ZDT2: f2 = g * (1 - (f1/g)^2)
    ZDT3: f2 = g * (1 - sqrt(f1/g) - (f1/g) * sin(10 pi f1))
The Pareto-optimal fronts have g = 1 (x2 = ... = xn = 0). For ZDT3 the front is the
non-dominated part of the g = 1 curve, five disconnected pieces.

Algorithm (as in the paper):
  - Population N = 100, 250 generations (100 + 250 * 100 = 25,100 evaluations).
  - P0 uniform in [0, 1]^n, ranked by fast non-dominated sorting, crowding distance per front.
  - Mating: N binary tournaments, the two contestants drawn uniformly with replacement; the
    crowded-comparison operator decides (lower rank, then larger crowding distance); a full tie
    is broken uniformly at random.
  - Variation: parents paired in order (1-2, 3-4, ...). With probability p_c = 0.9 a pair
    undergoes SBX with eta_c = 20; within a crossed pair each variable is crossed with
    probability 0.5. Each variable of each child then undergoes polynomial mutation
    (eta_m = 20) with probability p_m = 1/n. The paper does not give operator details beyond
    these parameters, so three operator sets are run:
      "reference": as in the KanGAL NSGA-II C code (v1.1.6, released after the paper):
          bounded SBX, whose spread distribution is adjusted so children stay in [0, 1], with
          each crossed variable's two values handed to the children in random order; bounded
          polynomial mutation.
      "basic": the textbook forms of SBX and polynomial mutation (as in the
          crossover-and-mutation-operators article), clipped to [0, 1]. In every crossed
          variable child 1 lands near parent 1 and child 2 near parent 2; nothing exchanges
          values between the children.
      "basic+exchange": the basic forms, except that each crossed variable's two values are
          handed to the children in random order, as in the reference code. This isolates
          the effect of the exchange.
  - Survivor selection: R = P + Q (2N), fast non-dominated sort; whole fronts are added while
    |P_next| + |F_i| <= N; the first front that does not fit is sorted by crowding distance
    (descending) and its first N - |P_next| members fill the population.
  - Crowding distance: per objective, sort the front, give the two boundary points infinite
    distance, and add (f[i+1] - f[i-1]) / (f_max - f_min) to each interior point, where f_max and
    f_min are taken over the front being measured.

Metrics on the non-dominated members of the final population (its first front):
  - HV: hypervolume dominated by the set and bounded by the reference point r = (1.1, 1.1);
    larger is better. Printed with the HV of the Pareto front itself for scale.
  - GD: mean Euclidean distance from each obtained point to the nearest of 10,000 points spaced
    evenly by arc length along the Pareto front.
  - IGD: mean distance from each of those 10,000 front points to the nearest obtained point.
  - Upsilon: the paper's convergence metric, the same as GD but measured against H = 500 front
    points spaced evenly by arc length (the paper says "uniformly spaced" without detail).
  - Delta: the paper's diversity metric (its equation 1), with the obtained points sorted by f1,
    d_f and d_l the distances from the two true extreme points of the front to the obtained
    boundary points, and d_i the distances between consecutive obtained points.
For scale, the script also prints these metrics for an ideal set: N points on the Pareto front
spaced evenly by arc length.
30 seeded runs per problem; reported as median and interquartile range (25th to 75th
percentile), plus mean and variance of Upsilon and Delta to compare with the paper's
Tables II and III (10 runs each).

Run: python tools/experiments/evolution/nsga2.py             (example, then all three operator sets)
     python tools/experiments/evolution/nsga2.py reference   (example, then one operator set;
                                                             also basic, basic+exchange)
     python tools/experiments/evolution/nsga2.py example   (example only)
"""
import sys

import numpy as np

N, GENS, NVAR, RUNS = 100, 250, 30, 30
PC, ETA_C, ETA_M = 0.9, 20.0, 20.0
PM = 1.0 / NVAR
REF = np.array([1.1, 1.1])


# ---------------------------------------------------------------- core NSGA-II procedures
def dominates_matrix(F):
    """D[p, q] is True when p dominates q (minimization)."""
    le = np.all(F[:, None, :] <= F[None, :, :], axis=2)
    lt = np.any(F[:, None, :] < F[None, :, :], axis=2)
    return le & lt


def fast_non_dominated_sort(F):
    """The paper's procedure: domination counts n_p and dominated sets S_p, then peel fronts."""
    D = dominates_matrix(F)
    S = [np.flatnonzero(D[p]) for p in range(len(F))]
    n = D.sum(axis=0).astype(int)  # number of solutions dominating each one
    fronts = [list(np.flatnonzero(n == 0))]
    while fronts[-1]:
        nxt = []
        for p in fronts[-1]:
            for q in S[p]:
                n[q] -= 1
                if n[q] == 0:
                    nxt.append(q)
        fronts.append(nxt)
    return fronts[:-1]


def crowding_distance(Ff):
    """Crowding distance of the points of one front (rows of Ff)."""
    l, M = Ff.shape
    dist = np.zeros(l)
    for m in range(M):
        order = np.argsort(Ff[:, m], kind="stable")
        fmin, fmax = Ff[order[0], m], Ff[order[-1], m]
        dist[order[0]] = dist[order[-1]] = np.inf
        if fmax == fmin:
            continue
        for k in range(1, l - 1):
            dist[order[k]] += (Ff[order[k + 1], m] - Ff[order[k - 1], m]) / (fmax - fmin)
    return dist


def rank_and_crowd(F):
    rank = np.empty(len(F), dtype=int)
    crowd = np.empty(len(F))
    fronts = fast_non_dominated_sort(F)
    for i, fr in enumerate(fronts):
        rank[fr] = i + 1
        crowd[fr] = crowding_distance(F[fr])
    return fronts, rank, crowd


def survivor_selection(F, Nsel):
    """Indices of the Nsel survivors of the combined population, by the paper's fill rule."""
    fronts = fast_non_dominated_sort(F)
    chosen = []
    for fr in fronts:
        if len(chosen) + len(fr) <= Nsel:
            chosen.extend(fr)
            if len(chosen) == Nsel:
                break
        else:
            cd = crowding_distance(F[fr])
            order = np.argsort(-cd, kind="stable")
            chosen.extend(np.asarray(fr)[order[: Nsel - len(chosen)]])
            break
    return np.array(chosen)


# ---------------------------------------------------------------- variation operators
# Variables lie in [0, 1], so x_L = 0, x_U = 1 throughout.
OPERATORS = "reference"  # or "basic" or "basic+exchange"; set in main()


def sbx_basic(p1, p2, rng, exchange=False):
    """SBX in its basic form: c1 stays near p1 and c2 near p2 in every crossed variable.
    With exchange=True, each crossed variable's two values go to the children in random order."""
    c1, c2 = p1.copy(), p2.copy()
    mask = rng.random(len(p1)) < 0.5
    u = rng.random(len(p1))
    beta = np.where(u <= 0.5, (2 * u) ** (1 / (ETA_C + 1)), (1 / (2 * (1 - u))) ** (1 / (ETA_C + 1)))
    a = 0.5 * ((1 + beta) * p1 + (1 - beta) * p2)
    b = 0.5 * ((1 - beta) * p1 + (1 + beta) * p2)
    if exchange:
        swap = rng.random(len(p1)) <= 0.5
        a, b = np.where(swap, b, a), np.where(swap, a, b)
    c1[mask], c2[mask] = a[mask], b[mask]
    return np.clip(c1, 0, 1), np.clip(c2, 0, 1)


def _betaq(beta, u):
    alpha = 2.0 - beta ** -(ETA_C + 1)
    return np.where(u <= 1 / alpha, (u * alpha) ** (1 / (ETA_C + 1)),
                    (1 / (2 - u * alpha)) ** (1 / (ETA_C + 1)))


def sbx_reference(p1, p2, rng):
    """SBX as in the KanGAL NSGA-II code (realcross, v1.1.6): bounded spread distribution, and
    each crossed variable's two values are assigned to the children in random order."""
    c1, c2 = p1.copy(), p2.copy()
    mask = (rng.random(len(p1)) <= 0.5) & (np.abs(p1 - p2) > 1e-14)
    u = rng.random(len(p1))
    swap = rng.random(len(p1)) <= 0.5
    y1, y2 = np.minimum(p1, p2)[mask], np.maximum(p1, p2)[mask]
    u, swap = u[mask], swap[mask]
    lo = 0.5 * ((y1 + y2) - _betaq(1 + 2 * (y1 - 0.0) / (y2 - y1), u) * (y2 - y1))
    hi = 0.5 * ((y1 + y2) + _betaq(1 + 2 * (1.0 - y2) / (y2 - y1), u) * (y2 - y1))
    lo, hi = np.clip(lo, 0, 1), np.clip(hi, 0, 1)
    c1[mask] = np.where(swap, hi, lo)
    c2[mask] = np.where(swap, lo, hi)
    return c1, c2


def pm_basic(x, rng):
    """Polynomial mutation in its basic form, clipped to the bounds."""
    mask = rng.random(len(x)) < PM
    u = rng.random(len(x))
    delta = np.where(u < 0.5, (2 * u) ** (1 / (ETA_M + 1)) - 1, 1 - (2 * (1 - u)) ** (1 / (ETA_M + 1)))
    y = x.copy()
    y[mask] = x[mask] + delta[mask]
    return np.clip(y, 0, 1)


def pm_reference(x, rng):
    """Bounded polynomial mutation as in the KanGAL NSGA-II code (real_mutate_ind)."""
    mask = rng.random(len(x)) <= PM
    u = rng.random(len(x))
    d1, d2 = x, 1 - x
    p = 1 / (ETA_M + 1)
    low = (2 * u + (1 - 2 * u) * (1 - d1) ** (ETA_M + 1)) ** p - 1
    high = 1 - (2 * (1 - u) + 2 * (u - 0.5) * (1 - d2) ** (ETA_M + 1)) ** p
    y = x.copy()
    y[mask] = (x + np.where(u <= 0.5, low, high))[mask]
    return np.clip(y, 0, 1)


def sbx_pair(p1, p2, rng):
    if OPERATORS == "reference":
        return sbx_reference(p1, p2, rng)
    return sbx_basic(p1, p2, rng, exchange=(OPERATORS == "basic+exchange"))


def polynomial_mutation(x, rng):
    return pm_reference(x, rng) if OPERATORS == "reference" else pm_basic(x, rng)


def tournament(rank, crowd, rng):
    i, j = rng.integers(len(rank), size=2)
    if rank[i] != rank[j]:
        return i if rank[i] < rank[j] else j
    if crowd[i] != crowd[j]:
        return i if crowd[i] > crowd[j] else j
    return i if rng.random() < 0.5 else j


def make_offspring(X, rank, crowd, rng):
    parents = [tournament(rank, crowd, rng) for _ in range(len(X))]
    kids = []
    for k in range(0, len(X), 2):
        p1, p2 = X[parents[k]], X[parents[k + 1]]
        if rng.random() < PC:
            c1, c2 = sbx_pair(p1, p2, rng)
        else:
            c1, c2 = p1.copy(), p2.copy()
        kids += [polynomial_mutation(c1, rng), polynomial_mutation(c2, rng)]
    return np.array(kids)


# ---------------------------------------------------------------- test problems
def zdt(name, X):
    f1 = X[:, 0]
    g = 1 + 9 * X[:, 1:].sum(axis=1) / (X.shape[1] - 1)
    h = f1 / g
    if name == "ZDT1":
        f2 = g * (1 - np.sqrt(h))
    elif name == "ZDT2":
        f2 = g * (1 - h ** 2)
    else:
        f2 = g * (1 - np.sqrt(h) - h * np.sin(10 * np.pi * f1))
    return np.column_stack([f1, f2])


def front_curve(name, f1):
    if name == "ZDT1":
        return 1 - np.sqrt(f1)
    if name == "ZDT2":
        return 1 - f1 ** 2
    return 1 - np.sqrt(f1) - f1 * np.sin(10 * np.pi * f1)


def pareto_front(name, npts):
    """npts points spaced evenly by arc length along the Pareto front (pieces joined, gaps skipped)."""
    f1 = np.linspace(0, 1, 2_000_001)
    f2 = front_curve(name, f1)
    keep = f2 < np.minimum.accumulate(np.concatenate([[np.inf], f2[:-1]]))  # non-dominated: below all earlier
    keep[0] = True
    f1, f2 = f1[keep], f2[keep]
    step = np.hypot(np.diff(f1), np.diff(f2))
    step[np.diff(f1) > 1e-5] = 0.0  # do not count the jumps between disconnected pieces
    s = np.concatenate([[0], np.cumsum(step)])
    idx = np.searchsorted(s, np.linspace(0, s[-1], npts))
    idx = np.minimum(idx, len(s) - 1)
    return np.column_stack([f1[idx], f2[idx]])


# ---------------------------------------------------------------- metrics
def hypervolume_2d(F, ref):
    P = F[np.all(F < ref, axis=1)]
    if len(P) == 0:
        return 0.0
    P = P[np.argsort(P[:, 0])]
    hv, best_f2 = 0.0, ref[1]
    for k in range(len(P)):
        if P[k, 1] < best_f2:
            hv += (ref[0] - P[k, 0]) * (best_f2 - P[k, 1])
            best_f2 = P[k, 1]
    return hv


def mean_min_dist(A, B):
    """Mean over points of A of the distance to the nearest point of B."""
    out = np.empty(len(A))
    for s in range(0, len(A), 500):
        d = np.sqrt(((A[s:s + 500, None, :] - B[None, :, :]) ** 2).sum(axis=2))
        out[s:s + 500] = d.min(axis=1)
    return out.mean()


def delta_metric(F, extremes):
    P = F[np.argsort(F[:, 0])]
    d = np.hypot(np.diff(P[:, 0]), np.diff(P[:, 1]))
    dbar = d.mean()
    df = np.hypot(*(P[0] - extremes[0]))
    dl = np.hypot(*(P[-1] - extremes[1]))
    return (df + dl + np.abs(d - dbar).sum()) / (df + dl + (len(P) - 1) * dbar)


# ---------------------------------------------------------------- driver
def run(name, seed):
    rng = np.random.default_rng(seed)
    X = rng.random((N, NVAR))
    F = zdt(name, X)
    _, rank, crowd = rank_and_crowd(F)
    for _ in range(GENS):
        Q = make_offspring(X, rank, crowd, rng)
        RX = np.vstack([X, Q])
        RF = np.vstack([F, zdt(name, Q)])
        keep = survivor_selection(RF, N)
        X, F = RX[keep], RF[keep]
        _, rank, crowd = rank_and_crowd(F)
    return F[rank == 1]


def worked_example():
    names = list("ABCDEFGHI")
    F = np.array([[1, 8], [2, 5], [4, 4], [6, 2], [9, 1], [3, 7], [5, 5], [7, 3], [8, 6]], float)
    print("Worked example: nine points, both objectives minimized")
    for nm, f in zip(names, F):
        print(f"  {nm} = ({f[0]:g}, {f[1]:g})")
    D = dominates_matrix(F)
    print("\nDomination count n_p and dominated set S_p:")
    for p, nm in enumerate(names):
        S = "".join(names[q] for q in np.flatnonzero(D[p])) or "-"
        print(f"  {nm}: n = {D[:, p].sum()}, S = {{{','.join(S)}}}")
    fronts = fast_non_dominated_sort(F)
    for i, fr in enumerate(fronts):
        print(f"Front {i + 1}: {{{', '.join(names[q] for q in fr)}}}")
    print("\nCrowding distance within each front:")
    for i, fr in enumerate(fronts):
        cd = crowding_distance(F[fr])
        rng_txt = ", ".join(f"f{m + 1} range {F[fr, m].max() - F[fr, m].min():g}" for m in range(2))
        print(f"  Front {i + 1} ({rng_txt}): "
              + ", ".join(f"{names[q]} = {c:.4f}" for q, c in zip(fr, cd)))
    keep = survivor_selection(F, 7)
    print("\nSurvivors for N = 7:", ", ".join(names[q] for q in sorted(keep)))
    print()


def main():
    global OPERATORS
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    worked_example()
    if arg == "example":
        return
    for ops in ["reference", "basic", "basic+exchange"]:
        if arg in ("reference", "basic", "basic+exchange") and arg != ops:
            continue
        OPERATORS = ops
        print(f"=== Operators: {ops}")
        experiment()


def experiment():
    print(f"NSGA-II: N = {N}, {GENS} generations, n = {NVAR}, p_c = {PC}, eta_c = {ETA_C:g}, "
          f"p_m = 1/n, eta_m = {ETA_M:g}, {RUNS} runs, HV reference point {tuple(REF.tolist())}")
    for name in ["ZDT1", "ZDT2", "ZDT3"]:
        PF = pareto_front(name, 10_000)
        PF500 = pareto_front(name, 500)
        extremes = (PF[np.argmin(PF[:, 0])], PF[np.argmax(PF[:, 0])])
        hv_pf = hypervolume_2d(PF, REF)
        rows = []
        for seed in range(RUNS):
            A = run(name, seed)
            rows.append([hypervolume_2d(A, REF), mean_min_dist(A, PF), mean_min_dist(PF, A),
                         mean_min_dist(A, PF500), delta_metric(A, extremes), len(A)])
        R = np.array(rows)
        print(f"\n{name}: HV of the Pareto front (10,000 points) = {hv_pf:.4f}; "
              f"front extremes {np.round(extremes[0], 4)} and {np.round(extremes[1], 4)}")
        ideal = pareto_front(name, N)
        print(f"  Ideal set of {N} front points spaced evenly by arc length: "
              f"HV {hypervolume_2d(ideal, REF):.5f}, IGD {mean_min_dist(PF, ideal):.5f}, "
              f"Upsilon {mean_min_dist(ideal, PF500):.6f}, Delta {delta_metric(ideal, extremes):.4f}")
        for k, lab in enumerate(["HV", "GD", "IGD", "Upsilon", "Delta", "non-dominated size"]):
            q1, med, q3 = np.percentile(R[:, k], [25, 50, 75])
            print(f"  {lab:>18}: median {med:.5g}  IQR [{q1:.5g}, {q3:.5g}]  "
                  f"mean {R[:, k].mean():.5g}  var {R[:, k].var(ddof=1):.3g}  "
                  f"min {R[:, k].min():.4g}  max {R[:, k].max():.4g}")
        print(f"  HV ratio to front: median {np.median(R[:, 0]) / hv_pf:.4f}")


if __name__ == "__main__":
    main()
