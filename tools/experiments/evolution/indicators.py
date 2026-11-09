"""Quality indicators for two-objective Pareto front approximations.

Computes hypervolume, generational distance (GD), inverted generational
distance (IGD), IGD+, the unary additive epsilon indicator, Schott's spacing,
and Deb's spread (Delta) on a few constructed fronts, then shows:

  1. how the indicators rank four constructed fronts, and where they disagree;
  2. the Pareto non-compliance of GD and IGD on the example of Zitzler et al.
     (2003) as extended by Ishibuchi et al. (2015), and how IGD+ and the
     hypervolume handle it;
  3. how the hypervolume ranking of two fronts flips with the reference point.

All objectives are minimized. Deterministic; no random numbers are used.
Used by the wiki article /wiki/hypervolume-and-generational-distance.

Run:  python tools/experiments/evolution/indicators.py
"""

import numpy as np


# ---------------------------------------------------------------------------
# Indicators (minimization)
# ---------------------------------------------------------------------------

def hypervolume_2d(points, ref):
    """Exact 2-D hypervolume: area weakly dominated by the set and bounded by ref.

    Points that do not strictly dominate the reference point contribute nothing.
    Sweep over the points sorted by f1: each point that improves on the best f2
    seen so far adds the horizontal strip between its f2 and that best f2.
    """
    pts = np.asarray(points, dtype=float)
    pts = pts[(pts[:, 0] < ref[0]) & (pts[:, 1] < ref[1])]
    if len(pts) == 0:
        return 0.0
    pts = pts[np.lexsort((pts[:, 1], pts[:, 0]))]  # by f1, then f2
    area, prev_f2 = 0.0, ref[1]
    for f1, f2 in pts:
        if f2 < prev_f2:
            area += (ref[0] - f1) * (prev_f2 - f2)
            prev_f2 = f2
    return area


def _min_dists(from_pts, to_pts):
    from_pts = np.asarray(from_pts, dtype=float)
    to_pts = np.asarray(to_pts, dtype=float)
    d = np.linalg.norm(from_pts[:, None, :] - to_pts[None, :, :], axis=2)
    return d.min(axis=1)


def gd(points, ref_set):
    """Generational distance with p = 1: mean distance from each point to the reference set."""
    return float(_min_dists(points, ref_set).mean())


def gd_vv(points, ref_set):
    """Van Veldhuizen's original form: sqrt(sum of squared distances) / n."""
    d = _min_dists(points, ref_set)
    return float(np.sqrt((d ** 2).sum()) / len(d))


def igd(points, ref_set):
    """Inverted generational distance with p = 1: mean distance from each reference point to the set."""
    return float(_min_dists(ref_set, points).mean())


def igd_plus(points, ref_set):
    """IGD+ (Ishibuchi et al. 2015): only the amounts by which a point is worse than z count."""
    a = np.asarray(points, dtype=float)
    z = np.asarray(ref_set, dtype=float)
    diff = np.maximum(a[None, :, :] - z[:, None, :], 0.0)  # (|Z|, |A|, m)
    d = np.sqrt((diff ** 2).sum(axis=2)).min(axis=1)
    return float(d.mean())


def eps_additive(points, ref_set):
    """Unary additive epsilon indicator: smallest e such that every z in the reference
    set is weakly dominated by some point of the set translated by -e."""
    a = np.asarray(points, dtype=float)
    z = np.asarray(ref_set, dtype=float)
    # for each z: min over a of max over objectives of (a_i - z_i)
    return float((a[None, :, :] - z[:, None, :]).max(axis=2).min(axis=1).max())


def spacing(points):
    """Schott's spacing: standard deviation of each point's L1 distance to its nearest neighbour."""
    a = np.asarray(points, dtype=float)
    d = np.abs(a[:, None, :] - a[None, :, :]).sum(axis=2)
    np.fill_diagonal(d, np.inf)
    di = d.min(axis=1)
    return float(np.sqrt(((di - di.mean()) ** 2).sum() / (len(di) - 1)))


def spread_delta(points, extremes):
    """Deb et al. (2002) spread Delta for two objectives.

    extremes: the two end points of the true front, ordered by f1.
    d_f, d_l: Euclidean distances from those end points to the set's boundary solutions;
    d_i: distances between consecutive solutions sorted by f1.
    """
    a = np.asarray(points, dtype=float)
    a = a[np.argsort(a[:, 0])]
    di = np.linalg.norm(np.diff(a, axis=0), axis=1)
    dbar = di.mean()
    df = np.linalg.norm(a[0] - np.asarray(extremes[0], dtype=float))
    dl = np.linalg.norm(a[-1] - np.asarray(extremes[1], dtype=float))
    return float((df + dl + np.abs(di - dbar).sum()) / (df + dl + len(di) * dbar))


# ---------------------------------------------------------------------------
# Constructed fronts on the linear front f1 + f2 = 1, 0 <= f1 <= 1
# ---------------------------------------------------------------------------

def on_front(xs):
    xs = np.asarray(xs, dtype=float)
    return np.column_stack([xs, 1.0 - xs])


REF_SET = on_front(np.linspace(0, 1, 101))   # reference set for GD, IGD, IGD+, epsilon
EXTREMES = [(0.0, 1.0), (1.0, 0.0)]
HV_REF = (1.1, 1.1)

FRONTS = {
    "A even":      on_front(np.linspace(0, 1, 6)),
    "B clustered": on_front(np.linspace(0.4, 0.6, 6)),
    "C shifted":   on_front(np.linspace(0, 1, 6)) + 0.1,
    "D uneven":    on_front([0.0, 0.05, 0.1, 0.15, 0.2, 1.0]),
}

# name, function, True if larger is better
INDICATORS = [
    ("HV", lambda p: hypervolume_2d(p, HV_REF), True),
    ("GD", lambda p: gd(p, REF_SET), False),
    ("IGD", lambda p: igd(p, REF_SET), False),
    ("IGD+", lambda p: igd_plus(p, REF_SET), False),
    ("eps+", lambda p: eps_additive(p, REF_SET), False),
    ("SP", spacing, False),
    ("Delta", lambda p: spread_delta(p, EXTREMES), False),
]


def ranks(values, larger_better):
    """Rank 1 = best; tied values share the smallest rank."""
    v = np.asarray(values, dtype=float)
    key = -v if larger_better else v
    key = np.round(key, 12)
    return [int(1 + (key < k).sum()) for k in key]


def part1():
    print("Part 1. Seven indicators on four constructed fronts")
    print("True front: f1 + f2 = 1. Reference set: 101 evenly spaced points on it.")
    print(f"Hypervolume reference point: {HV_REF}. GD, IGD and IGD+ use p = 1.\n")
    names = list(FRONTS)
    table = {}
    for ind, fn, _ in INDICATORS:
        table[ind] = [fn(FRONTS[n]) for n in names]
    header = f"{'front':<13}" + "".join(f"{ind:>8}" for ind, _, _ in INDICATORS)
    print(header)
    for j, n in enumerate(names):
        print(f"{n:<13}" + "".join(f"{table[ind][j]:>8.3f}" for ind, _, _ in INDICATORS))
    print("\nRank of each front under each indicator (1 = best):")
    print(header)
    rk = {ind: ranks(table[ind], lb) for ind, _, lb in INDICATORS}
    for j, n in enumerate(names):
        print(f"{n:<13}" + "".join(f"{rk[ind][j]:>8d}" for ind, _, _ in INDICATORS))
    print(f"\nVan Veldhuizen's original GD (sqrt of sum of squares / n): "
          + ", ".join(f"{n.split()[0]} {gd_vv(FRONTS[n], REF_SET):.3f}" for n in names))
    b, c = FRONTS["B clustered"], FRONTS["C shifted"]
    print("\nDisagreement: B (on the front, narrow) against C (off the front, wide)")
    for ind, fn, lb in INDICATORS:
        vb, vc = round(fn(b), 12), round(fn(c), 12)
        better = "B" if (vb > vc if lb else vb < vc) else ("C" if vb != vc else None)
        verdict = f"prefers {better}" if better else "tie"
        print(f"  {ind:<6} B {vb:.3f}  C {vc:.3f}  {verdict}")
    print("  C is dominated by A, B is not dominated by A; B and C are incomparable.")


def part2():
    print("\nPart 2. Pareto non-compliance (Zitzler et al. 2003; Ishibuchi et al. 2015)")
    Z = np.array([[1.0, 0.0], [0.0, 10.0]])
    sets = {"A": [[2.0, 5.0]], "B": [[3.0, 9.0]], "D": [[2.0, 1.0]]}
    ref = (11.0, 11.0)
    print("Pareto-optimal set Z = {(1, 0), (0, 10)}; A = {(2, 5)}, B = {(3, 9)}, D = {(2, 1)}.")
    print("D dominates A, and A dominates B. Hypervolume reference point (11, 11).\n")
    print(f"{'set':<5}{'GD':>8}{'IGD':>8}{'IGD+':>8}{'HV':>8}")
    for k, s in sets.items():
        print(f"{k:<5}{gd(s, Z):>8.3f}{igd(s, Z):>8.3f}{igd_plus(s, Z):>8.3f}"
              f"{hypervolume_2d(s, ref):>8.1f}")
    print("GD prefers B to A although A dominates B.")
    print("IGD prefers A to D although D dominates A.")
    print("IGD+ and HV order the three sets D, A, B, as dominance requires.")


def part3():
    print("\nPart 3. The hypervolume ranking depends on the reference point")
    P = on_front([0.0, 1 / 3, 2 / 3, 1.0])
    Q = on_front([0.125, 0.375, 0.625, 0.875])
    print("P = four points on f1 + f2 = 1 including both end points (f1 = 0, 1/3, 2/3, 1)")
    print("Q = four points on the same front, none at the ends (f1 = 0.125, 0.375, 0.625, 0.875)")
    print("Neither set dominates any point of the other.\n")
    print(f"{'reference point':<17}{'HV(P)':>9}{'HV(Q)':>9}  larger")
    for r in [1.0, 1.1, 1.2, 1.3, 1.5, 2.0]:
        hp, hq = hypervolume_2d(P, (r, r)), hypervolume_2d(Q, (r, r))
        print(f"({r:.1f}, {r:.1f}){'':<7}{hp:>9.4f}{hq:>9.4f}  {'P' if hp > hq else 'Q'}")
    lo, hi = 1.0, 2.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if hypervolume_2d(P, (mid, mid)) > hypervolume_2d(Q, (mid, mid)):
            hi = mid
        else:
            lo = mid
    print(f"\nThe two hypervolumes are equal at reference point ({lo:.4f}, {lo:.4f}).")
    print(f"IGD for comparison: P {igd(P, REF_SET):.4f}, Q {igd(Q, REF_SET):.4f}")


if __name__ == "__main__":
    part1()
    part2()
    part3()
