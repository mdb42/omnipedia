"""Pareto-optimal ranking of optimizers (Ibrahim, Bidgoli, Rahnamayan and Deb, 2024).

Each run of each algorithm is scored on M quality indicators, giving one
M-dimensional vector per run. Non-dominated sorting of all the vectors puts
them into Pareto levels; each algorithm is then ranked from the number of its
runs on each level, by one of four rules: Olympic, linear, exponential, adaptive.

  1. The paper's two-algorithm example (Section IV).
  2. A recomputation of the paper's Table V from the level counts in its
     Table IV, and of the 15-objective Olympic and linear ranks of HHcMOEA
     from the counts in its Fig. 2.
  3. A small worked example: five hypothetical algorithms, ten seeded runs
     each on the linear front f1 + f2 = 1, scored on five indicators from
     indicators.py, ranked by the method and by each indicator alone.

Used by the wiki article /wiki/pareto-optimal-ranking-of-optimizers.

Run:  python tools/experiments/evolution/pareto_ranking.py
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from indicators import (EXTREMES, REF_SET, gd, hypervolume_2d, igd,  # noqa: E402
                        spacing, spread_delta)


# ---------------------------------------------------------------------------
# Non-dominated sorting and the four ranking rules
# ---------------------------------------------------------------------------

def dominates(u, v):
    """u dominates v (minimization): no worse everywhere, strictly better somewhere."""
    return bool(np.all(u <= v) and np.any(u < v))


def nondominated_levels(vectors):
    """Level index (0-based) of every vector, by repeatedly peeling off the non-dominated set."""
    vectors = np.asarray(vectors, dtype=float)
    remaining = set(range(len(vectors)))
    level = np.full(len(vectors), -1)
    k = 0
    while remaining:
        front = [i for i in remaining
                 if not any(dominates(vectors[j], vectors[i]) for j in remaining if j != i)]
        for i in front:
            level[i] = k
        remaining -= set(front)
        k += 1
    return level


def level_counts(level, owner, n_alg):
    """counts[a, l] = number of algorithm a's vectors on level l."""
    L = level.max() + 1
    counts = np.zeros((n_alg, L), dtype=int)
    for lv, a in zip(level, owner):
        counts[a, lv] += 1
    return counts


def olympic_scores(counts):
    """A sortable key: compare level-1 counts, then level 2, and so on."""
    return [tuple(row) for row in counts]


def linear_scores(counts):
    L = counts.shape[1]
    w = np.arange(L, 0, -1)          # L, L-1, ..., 1
    return counts @ w


def exponential_scores(counts):
    L = counts.shape[1]
    w = 2.0 ** -np.arange(L)         # 1, 1/2, 1/4, ...
    return counts @ w


def adaptive_scores(counts):
    cw = np.cumsum(counts, axis=1)   # CW(a, l): points of a on levels 1..l
    total = cw.sum(axis=0)           # Total_CW(l)
    return (cw / total).sum(axis=1)


def rank_desc(keys):
    """Rank 1 = largest key; equal keys share the smallest rank."""
    return [1 + sum(1 for other in keys if other > k) for k in keys]


def rank_asc(values):
    return [1 + sum(1 for other in values if other < v) for v in values]


def all_ranks(counts):
    r = {
        "Olympic": rank_desc(olympic_scores(counts)),
        "Linear": rank_desc([round(float(x), 9) for x in linear_scores(counts)]),
        "Expo": rank_desc([round(float(x), 9) for x in exponential_scores(counts)]),
        "Adaptive": rank_desc([round(float(x), 9) for x in adaptive_scores(counts)]),
    }
    mean_rank = np.mean([r[k] for k in ("Olympic", "Linear", "Expo", "Adaptive")], axis=0)
    r["Average"] = rank_asc([round(float(x), 9) for x in mean_rank])
    return r


def print_ranks(names, r, width=10):
    print(f"{'':<10}" + "".join(f"{n:>{width}}" for n in names))
    for k, v in r.items():
        print(f"{k:<10}" + "".join(f"{x:>{width}d}" for x in v))


# ---------------------------------------------------------------------------
# Part 1: the paper's two-algorithm example
# ---------------------------------------------------------------------------

def part1():
    print("Part 1. The paper's example: a1 has 20, 10, 1 points on levels 1-3; a2 has 15, 14, 2")
    c = np.array([[20, 10, 1], [15, 14, 2]])
    print(f"  linear      a1 {linear_scores(c)[0]:.2f}  a2 {linear_scores(c)[1]:.2f}")
    print(f"  exponential a1 {exponential_scores(c)[0]:.2f}  a2 {exponential_scores(c)[1]:.2f}")
    a = adaptive_scores(c)
    print(f"  adaptive    a1 {a[0]:.4f}  a2 {a[1]:.4f}")
    print("  cumulative counts:", np.cumsum(c, axis=1).tolist(),
          " totals:", np.cumsum(c, axis=1).sum(axis=0).tolist())


# ---------------------------------------------------------------------------
# Part 2: recompute the paper's Table V from Table IV
# ---------------------------------------------------------------------------

PAPER_ALGS = ["AGE-II", "AMPDEA", "BCE-IBEA", "CVEA3", "fastCAR",
              "HHcMOEA", "KnEA", "RPEA", "RSEA", "RVEA"]

TABLE_IV = np.array([
    [601, 127, 59, 35, 15, 34, 17, 2, 0, 0, 9, 1, 0, 0, 0, 0, 0, 0],
    [571, 166, 97, 40, 19, 6, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [618, 134, 89, 37, 14, 5, 2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [619, 136, 86, 33, 13, 4, 4, 3, 2, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    [747, 83, 31, 15, 4, 3, 0, 3, 0, 3, 7, 1, 0, 0, 3, 0, 0, 0],
    [747, 53, 30, 12, 8, 15, 13, 8, 1, 0, 10, 3, 0, 0, 0, 0, 0, 0],
    [595, 142, 86, 37, 13, 4, 4, 4, 4, 4, 3, 2, 1, 1, 0, 0, 0, 0],
    [467, 152, 102, 60, 43, 29, 13, 13, 9, 8, 3, 1, 0, 0, 0, 0, 0, 0],
    [517, 165, 99, 48, 28, 17, 11, 6, 8, 1, 0, 0, 0, 0, 0, 0, 0, 0],
    [513, 135, 125, 44, 29, 14, 5, 8, 4, 2, 1, 5, 2, 2, 4, 4, 2, 1],
])

TABLE_V = {
    "Olympic": [5, 7, 4, 3, 1, 2, 6, 10, 8, 9],
    "Linear": [7, 5, 2, 4, 1, 3, 6, 10, 8, 9],
    "Expo": [6, 7, 4, 3, 1, 2, 5, 10, 8, 9],
    "Adaptive": [7, 5, 3, 4, 1, 2, 6, 10, 8, 9],
    "Average": [7, 6, 3, 4, 1, 2, 5, 10, 8, 9],
}

FIG2_M15 = np.array([
    [165, 32, 17, 21, 4, 32, 17, 2, 0, 0, 9, 1],
    [190, 52, 29, 16, 10, 3, 0, 0, 0, 0, 0, 0],
    [194, 46, 31, 16, 10, 2, 1, 0, 0, 0, 0, 0],
    [207, 36, 30, 14, 10, 1, 1, 1, 0, 0, 0, 0],
    [238, 43, 17, 1, 0, 1, 0, 0, 0, 0, 0, 0],
    [232, 16, 8, 4, 0, 10, 12, 5, 0, 0, 10, 3],
    [217, 37, 25, 12, 7, 2, 0, 0, 0, 0, 0, 0],
    [151, 41, 28, 20, 10, 18, 8, 8, 7, 6, 2, 1],
    [164, 40, 38, 18, 12, 9, 6, 4, 8, 1, 0, 0],
    [144, 48, 45, 19, 15, 10, 4, 8, 4, 2, 1, 0],
])


def part2():
    print("\nPart 2. Recomputing the paper's Table V from the level counts in Table IV")
    assert (TABLE_IV.sum(axis=1) == 900).all()
    assert (FIG2_M15.sum(axis=1) == 300).all()
    short = [n[:8] for n in PAPER_ALGS]
    r = all_ranks(TABLE_IV)
    print_ranks(short, r)
    for k in r:
        diff = [PAPER_ALGS[i] for i in range(10) if r[k][i] != TABLE_V[k][i]]
        print(f"  {k:<9} matches Table V" if not diff else f"  {k:<9} differs from Table V for {diff}")
    print("  linear scores:", dict(zip(short, linear_scores(TABLE_IV).tolist())))
    r15 = all_ranks(FIG2_M15)
    h = PAPER_ALGS.index("HHcMOEA")
    print(f"\n  15 objectives (Fig. 2 counts): HHcMOEA is ranked {r15['Olympic'][h]} by the "
          f"Olympic rule and {r15['Linear'][h]} by the linear rule")


# ---------------------------------------------------------------------------
# Part 3: a worked example with five hypothetical algorithms
# ---------------------------------------------------------------------------

N_POINTS = 10
N_RUNS = 10
SEED = 2024
HV_REF = (1.1, 1.1)


def nondominated(points):
    keep = [i for i, p in enumerate(points)
            if not any(dominates(q, p) for j, q in enumerate(points) if j != i)]
    return points[keep]


def place(xs, offsets):
    """Points (x + o, 1 - x + o): on the front f1 + f2 = 1 when o = 0, behind it when o > 0."""
    xs = np.clip(np.asarray(xs, dtype=float), 0.0, 1.0)
    return nondominated(np.column_stack([xs + offsets, 1.0 - xs + offsets]))


def run_narrow(rng):
    """Converges tightly, but to a random stretch of the front 0.3 wide."""
    u = rng.uniform(0.0, 0.7)
    return place(rng.uniform(u, u + 0.3, N_POINTS), np.abs(rng.normal(0, 0.005, N_POINTS)))


def run_wide(rng):
    """Even coverage of the whole front, but stays about 0.06 behind it."""
    xs = np.linspace(0, 1, N_POINTS) + rng.normal(0, 0.02, N_POINTS)
    return place(xs, 0.06 + np.abs(rng.normal(0, 0.02, N_POINTS)))


def run_random(rng):
    """Close to the front, covering it, but unevenly spaced."""
    return place(rng.uniform(0, 1, N_POINTS), np.abs(rng.normal(0, 0.02, N_POINTS)))


def run_erratic(rng):
    """Even coverage; on half the runs very close to the front, on the others far behind it."""
    off = 0.005 if rng.uniform() < 0.5 else 0.12
    xs = np.linspace(0, 1, N_POINTS) + rng.normal(0, 0.01, N_POINTS)
    return place(xs, off + np.abs(rng.normal(0, 0.005, N_POINTS)))


def run_weak(rng):
    """Behind the front and covering only its middle."""
    return place(rng.uniform(0.2, 0.8, N_POINTS), 0.10 + np.abs(rng.normal(0, 0.02, N_POINTS)))


ALGORITHMS = [("Narrow", run_narrow), ("Wide", run_wide), ("Random", run_random),
              ("Erratic", run_erratic), ("Weak", run_weak)]

# name, function, True if larger is better
INDICATORS = [
    ("HV", lambda p: hypervolume_2d(p, HV_REF), True),
    ("GD", lambda p: gd(p, REF_SET), False),
    ("IGD", lambda p: igd(p, REF_SET), False),
    ("SP", spacing, False),
    ("Delta", lambda p: spread_delta(p, EXTREMES), False),
]


def simulate():
    """The fifty runs of part 3: their point sets, indicator scores and owning algorithm."""
    rng = np.random.default_rng(SEED)
    runs, scores, owner = [], [], []
    for a, (_, gen) in enumerate(ALGORITHMS):
        for _ in range(N_RUNS):
            pts = gen(rng)
            runs.append(pts)
            scores.append([fn(pts) for _, fn, _ in INDICATORS])
            owner.append(a)
    return runs, np.array(scores), np.array(owner)


def part3():
    print("\nPart 3. Five hypothetical algorithms, ten runs each, five indicators")
    print(f"Seed {SEED}; {N_POINTS} points per run before removing dominated ones; "
          f"HV reference point {HV_REF}.")
    names = [n for n, _ in ALGORITHMS]
    _, scores, owner = simulate()

    print("\nMedian indicator value over the ten runs (HV larger is better; others smaller):")
    print(f"{'':<10}" + "".join(f"{ind:>9}" for ind, _, _ in INDICATORS))
    for a, n in enumerate(names):
        med = np.median(scores[owner == a], axis=0)
        print(f"{n:<10}" + "".join(f"{v:>9.4f}" for v in med))

    # All indicators as minimization: negate HV.
    signs = np.array([-1.0 if lb else 1.0 for _, _, lb in INDICATORS])
    level = nondominated_levels(scores * signs)
    counts = level_counts(level, owner, len(names))
    print(f"\nRuns of each algorithm on each Pareto level ({counts.shape[1]} levels):")
    print(f"{'':<10}" + "".join(f"{'L' + str(l + 1):>5}" for l in range(counts.shape[1])))
    for a, n in enumerate(names):
        print(f"{n:<10}" + "".join(f"{x:>5d}" for x in counts[a]))

    print("\nScores:")
    for a, n in enumerate(names):
        print(f"  {n:<8} linear {linear_scores(counts)[a]:>4d}   exponential "
              f"{exponential_scores(counts)[a]:>8.4f}   adaptive {adaptive_scores(counts)[a]:.4f}")

    print("\nRanks by the Pareto-optimal method:")
    print_ranks(names, all_ranks(counts))

    print("\nRanks by each indicator alone (mean over the ten runs, as in CEC rankings):")
    print(f"{'':<10}" + "".join(f"{n:>10}" for n in names))
    for k, (ind, _, lb) in enumerate(INDICATORS):
        means = [scores[owner == a, k].mean() for a in range(len(names))]
        r = rank_desc([round(m, 12) for m in means]) if lb else rank_asc([round(m, 12) for m in means])
        print(f"{ind:<10}" + "".join(f"{x:>10d}" for x in r))

    mins = scores * signs
    print("\nRuns dominated by at least one run of another algorithm (all five indicators):")
    for a, n in enumerate(names):
        k, by = 0, {}
        for i in np.where(owner == a)[0]:
            doms = {names[owner[j]] for j in np.where(owner != a)[0] if dominates(mins[j], mins[i])}
            k += bool(doms)
            for d in doms:
                by[d] = by.get(d, 0) + 1
        detail = ", ".join(f"{d} dominates {c}" for d, c in sorted(by.items()))
        print(f"  {n:<8} {k} of {N_RUNS}" + (f"  ({detail})" if detail else ""))
    gd_col = [ind for ind, _, _ in INDICATORS].index("GD")
    narrow = owner == names.index("Narrow")
    print(f"  Narrow's largest GD, {scores[narrow, gd_col].max():.4f}, against the smallest GD "
          f"of any other run, {scores[~narrow, gd_col].min():.4f}")

    # The same runs with other indicator subsets.
    for label, cols in [("Without GD (HV, IGD, SP, Delta)", [0, 2, 3, 4]),
                        ("HV and IGD only, as in the CEC 2018 comparison", [0, 2])]:
        lv = nondominated_levels(mins[:, cols])
        c = level_counts(lv, owner, len(names))
        print(f"\n{label}: {c.shape[1]} levels; level-1 runs per algorithm "
              + ", ".join(f"{n} {c[a, 0]}" for a, n in enumerate(names)))
        print_ranks(names, all_ranks(c))


# ---------------------------------------------------------------------------
# Part 4: the smallest case, small enough to sort by hand
# ---------------------------------------------------------------------------

# Two algorithms, four runs each, scored on GD and IGD (both minimized). The values
# are chosen by hand, not simulated, so that the Olympic rule and the other three disagree.
SMALL_RUNS = [
    ("X", "x1", 0.02, 0.20), ("X", "x2", 0.20, 0.03), ("X", "x3", 0.30, 0.30), ("X", "x4", 0.40, 0.45),
    ("Y", "y1", 0.08, 0.08), ("Y", "y2", 0.10, 0.12), ("Y", "y3", 0.12, 0.10), ("Y", "y4", 0.09, 0.15),
]


def part4():
    print("\nPart 4. Two algorithms, four runs each, two indicators (GD, IGD), sorted by hand")
    V = np.array([[g, i] for _, _, g, i in SMALL_RUNS])
    owner = np.array([0 if a == "X" else 1 for a, _, _, _ in SMALL_RUNS])
    level = nondominated_levels(V)
    for (a, r, g, i), lv in zip(SMALL_RUNS, level):
        doms = [SMALL_RUNS[j][1] for j in range(len(V)) if dominates(V[j], V[[k for k in range(len(V)) if SMALL_RUNS[k][1] == r][0]])]
        print(f"  {r}: GD {g:.2f}, IGD {i:.2f}, level {lv + 1}, dominated by {', '.join(doms) or 'none'}")
    counts = level_counts(level, owner, 2)
    print("  counts:", {"X": counts[0].tolist(), "Y": counts[1].tolist()})
    cw = np.cumsum(counts, axis=1)
    print("  cumulative:", {"X": cw[0].tolist(), "Y": cw[1].tolist()}, " totals:", cw.sum(axis=0).tolist())
    lin, ex, ad = linear_scores(counts), exponential_scores(counts), adaptive_scores(counts)
    for k, n in enumerate("XY"):
        print(f"  {n}: linear {lin[k]}, exponential {ex[k]:.4f}, adaptive {ad[k]:.4f}")
    print_ranks(["X", "Y"], all_ranks(counts))


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # The overall scores behind Table V, as tabulated in the article.
    shown = {  # level-1 runs, linear, exponential (3 dp), adaptive (4 dp), mean rank
        "fastCAR": (747, 15808, "798.506", "1.8491", 1.00),
        "HHcMOEA": (747, 15669, "783.750", "1.8321", 2.25),
        "BCE-IBEA": (618, 15677, "712.945", "1.8253", 3.25),
        "CVEA3": (619, 15660, "713.656", "1.8235", 3.50),
        "KnEA": (595, 15506, "693.184", "1.8040", 5.75),
        "AMPDEA": (571, 15608, "684.641", "1.8145", 6.00),
        "AGE-II": (601, 15403, "685.916", "1.7918", 6.25),
        "RSEA": (517, 15315, "632.783", "1.7763", 8.00),
        "RVEA": (513, 15081, "619.665", "1.7487", 9.00),
        "RPEA": (467, 14993, "579.953", "1.7347", 10.00),
    }
    lin, ex, ad = linear_scores(TABLE_IV), exponential_scores(TABLE_IV), adaptive_scores(TABLE_IV)
    r = all_ranks(TABLE_IV)
    assert TABLE_IV.shape == (10, 18) and all(r[k] == TABLE_V[k] for k in TABLE_V)
    for i, n in enumerate(PAPER_ALGS):
        mean_rank = np.mean([r[k][i] for k in ("Olympic", "Linear", "Expo", "Adaptive")])
        got = (int(TABLE_IV[i, 0]), int(lin[i]), f"{ex[i]:.3f}", f"{ad[i]:.4f}", float(mean_rank))
        assert got == shown[n], (n, got)
        print(f"  {n:<9} level 1 {got[0]}, linear {got[1]}, exponential {got[2]}, adaptive {got[3]}, "
              f"mean rank {got[4]:.2f}")
    # Only one tie on level 1 (fastCAR and HHcMOEA), broken on level 2.
    lv1 = TABLE_IV[:, 0].tolist()
    assert sorted(lv1).count(747) == 2 and len(set(lv1)) == 9
    i3 = [PAPER_ALGS.index(n) for n in ("BCE-IBEA", "HHcMOEA", "CVEA3")]
    assert int(lin[i3].max() - lin[i3].min()) == 17
    age, knea, amp = (PAPER_ALGS.index(n) for n in ("AGE-II", "KnEA", "AMPDEA"))
    assert [int(TABLE_IV[i, 1:3].sum()) for i in (age, knea, amp)] == [186, 228, 263]
    assert [int(TABLE_IV[i, 6:].sum()) for i in (age, knea, amp)] == [29, 23, 1]
    # Why AGE-II scores below KnEA and AMPDEA: runs on level 6 or below, and cumulative counts.
    assert [900 - int(TABLE_IV[i, :5].sum()) for i in (age, knea, amp)] == [63, 27, 7]
    assert int(TABLE_IV[age, 5]) == 34
    cw = np.cumsum(TABLE_IV, axis=1)
    assert (cw.sum(axis=1) == lin).all()          # linear score = sum of cumulative counts
    dk, da = cw[age] - cw[knea], cw[age] - cw[amp]
    assert int(dk.sum()) == -103 == int(lin[age] - lin[knea])
    assert int(da.sum()) == -205 == int(lin[age] - lin[amp])
    assert (dk[1:6] < 0).all() and int(dk[1:6].min()) == -38 and int(np.abs(dk[6:]).max()) == 7
    assert int(dk[6:].sum()) > 0 and int(da[6:].sum()) == -43
    total = cw.sum(axis=0)
    parts = {}
    for name, d in (("KnEA", dk), ("AMPDEA", da)):
        parts[name] = (f"{(d / total)[:6].sum():+.4f}", f"{(d / total)[6:].sum():+.4f}", f"{(d / total).sum():+.4f}")
        print(f"  AGE-II minus {name}: cumulative differences {d[:13].tolist()}; adaptive, levels 1-6 "
              f"{parts[name][0]}, levels 7-18 {parts[name][1]}, total {parts[name][2]}")
    assert parts["KnEA"] == ("-0.0140", "+0.0018", "-0.0122")
    assert parts["AMPDEA"] == ("-0.0179", "-0.0048", "-0.0227")
    assert f"{ad[age] - ad[knea]:+.4f}" == "-0.0122" and f"{ad[age] - ad[amp]:+.4f}" == "-0.0227"
    r15 = all_ranks(FIG2_M15)
    h = PAPER_ALGS.index("HHcMOEA")
    assert r15["Olympic"][h] == 2 and r15["Linear"][h] == 6
    # The small example: y2, y3, y4 are mutually non-dominated and dominated only by y1.
    V = {name: (g, i) for _, name, g, i in SMALL_RUNS}
    for a in ("y2", "y3", "y4"):
        assert [b for b in V if b != a and dominates(np.array(V[b]), np.array(V[a]))] == ["y1"]
    # Part 3: no Narrow run is dominated by another algorithm's run; levels 4 and 6.
    _, scores, owner = simulate()
    signs = np.array([-1.0 if lb else 1.0 for _, _, lb in INDICATORS])
    mins = scores * signs
    narrow = np.where(owner == 0)[0]
    assert not any(dominates(mins[j], mins[i]) for i in narrow for j in np.where(owner != 0)[0])
    counts = level_counts(nondominated_levels(mins), owner, len(ALGORITHMS))
    assert counts[0].tolist() == [4, 6, 0, 0, 0, 0]
    print("  all reference-pass assertions passed")


if __name__ == "__main__":
    part1()
    part2()
    part3()
    part4()
    reference_pass()
