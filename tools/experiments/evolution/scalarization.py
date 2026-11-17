"""Which Pareto-optimal points do weighted sums, epsilon-constraints and Tchebycheff reach?

Article: weighted-sum-and-epsilon-constraint.

Test problems T1 and T2 of Zitzler, Deb and Thiele (2000), now called ZDT1 and ZDT2, with
m = 30 variables in [0, 1]:
    f1 = x1,  g = 1 + 9 * sum(x2..xm) / (m - 1),
    ZDT1: f2 = g * (1 - sqrt(f1 / g))     (convex front)
    ZDT2: f2 = g * (1 - (f1 / g)^2)       (nonconvex front)
The Pareto-optimal set is x2 = ... = xm = 0, where g = 1. For every fixed x1, f2 is increasing
in g (its derivative is 1 - sqrt(f1/g)/2 > 0 for ZDT1 and 1 + (f1/g)^2 > 0 for ZDT2), and g >= 1,
so each scalarized problem below has its minimum on g = 1. The script checks this numerically,
then solves each scalarized problem exactly enough by evaluating it on a grid of 1,000,001
values of x1 in [0, 1] with g = 1 and taking the minimizer.

Methods, each with 11 evenly spaced parameter values k / 10, k = 0..10:
  weighted sum:            minimize w f1 + (1 - w) f2,           w = k / 10
  epsilon-constraint:      minimize f2 subject to f1 <= eps,     eps = k / 10
  augmented Tchebycheff:   minimize max(w f1, (1 - w) f2) + 1e-4 (f1 + f2),  w = k / 10,
                           with reference point z = (0, 0), the ideal point of both problems.
Ties (two or more grid points within 1e-12 of the minimum and far apart) are reported.
Then a denser sweep of 101 weights shows how unevenly the weighted sum spreads its solutions.
"""
import numpy as np

M = 30
X1 = np.linspace(0.0, 1.0, 1_000_001)
FRONTS = {
    "ZDT1": lambda f1: 1.0 - np.sqrt(f1),
    "ZDT2": lambda f1: 1.0 - f1 ** 2,
}


def zdt(name, x):
    f1 = x[..., 0]
    g = 1.0 + 9.0 * x[..., 1:].sum(axis=-1) / (M - 1)
    if name == "ZDT1":
        f2 = g * (1.0 - np.sqrt(f1 / g))
    else:
        f2 = g * (1.0 - (f1 / g) ** 2)
    return f1, f2


def check_reduction(name):
    rng = np.random.default_rng(7)
    x = rng.uniform(0, 1, (100_000, M))
    f1, f2 = zdt(name, x)
    gap = f2 - FRONTS[name](f1)
    print(f"{name}: 100,000 random points (seed 7): min of f2 - front(f1) = {gap.min():.4f} "
          f"(positive: every random point is dominated by the front point with the same x1)")


def argmin_report(values):
    i = int(np.argmin(values))
    near = np.flatnonzero(values <= values[i] + 1e-12)
    tie = near.max() - near.min() > 10   # minimizers far apart on the grid
    return i, (X1[near.min()], X1[near.max()]) if tie else None


def solve(name, method, p):
    f1 = X1
    f2 = FRONTS[name](f1)
    if method == "weighted sum":
        v = p * f1 + (1 - p) * f2
    elif method == "eps-constraint":
        v = np.where(f1 <= p + 1e-12, f2, np.inf)
    else:
        v = np.maximum(p * f1, (1 - p) * f2) + 1e-4 * (f1 + f2)
    i, tie = argmin_report(v)
    return f1[i], f2[i], tie


def arc_gaps(points, name):
    """Largest gap along the front between consecutive distinct solutions, as a fraction of the
    front's arc length (both ends of the front count as reached only if a solution is there)."""
    f1s = np.unique(np.round([p[0] for p in points], 6))
    grid = X1
    f2 = FRONTS[name](grid)
    seg = np.hypot(np.diff(grid), np.diff(f2))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    total = s[-1]
    pos = np.interp(f1s, grid, s)
    edges = np.concatenate([[0.0], pos, [total]])
    return len(f1s), np.diff(edges).max() / total, total


def main():
    for name in FRONTS:
        check_reduction(name)
    for name in FRONTS:
        print(f"\n== {name} ==")
        for method in ("weighted sum", "eps-constraint", "Tchebycheff"):
            pts = []
            print(f"  {method}:")
            for k in range(11):
                p = k / 10
                a, b, tie = solve(name, method, p)
                pts.append((a, b))
                note = f"   tie: f1 = {tie[0]:.3f} and {tie[1]:.3f}" if tie else ""
                print(f"    param {p:.1f}: f1 = {a:.4f}, f2 = {b:.4f}{note}")
            n, gap, total = arc_gaps(pts, name)
            print(f"    distinct points: {n}; largest gap along the front: "
                  f"{100 * gap:.1f}% of its length ({total:.4f})")

    print("\n== Weighted sum on ZDT1, 101 weights w = 0.00 .. 1.00 ==")
    f1s = np.array([solve("ZDT1", "weighted sum", k / 100)[0] for k in range(101)])
    print(f"  weights giving the endpoint f1 = 1: {(f1s > 1 - 1e-9).sum()}")
    print(f"  weights giving f1 in [0.5, 1):      {((f1s >= 0.5) & (f1s < 1 - 1e-9)).sum()}")
    print(f"  weights giving f1 in [0.1, 0.5):    {((f1s >= 0.1) & (f1s < 0.5)).sum()}")
    print(f"  weights giving f1 in [0, 0.1):      {(f1s < 0.1).sum()}")
    w = np.array([0.4, 0.5, 0.6, 0.7, 0.8, 0.9])
    print("  closed form x1 = ((1 - w) / (2 w))^2 for w = 0.4..0.9: "
          + ", ".join(f"{v:.4f}" for v in ((1 - w) / (2 * w)) ** 2))


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # Convex front: the point with sqrt(f1) = t is the weighted-sum minimizer for w = 1/(1 + 2t).
    for t in (0.1, 0.25, 0.5, 0.75, 1.0):
        w = 1 / (1 + 2 * t)
        f1, _, tie = solve("ZDT1", "weighted sum", w)
        assert tie is None and abs(f1 - t * t) < 2e-6, (t, f1)
    assert solve("ZDT1", "weighted sum", 1.0)[0] == 0.0
    assert abs(solve("ZDT1", "weighted sum", 0.5)[0] - 0.25) < 2e-6      # t = 0.5 <-> w = 1/2
    # 101 weights: the endpoint gets w < 1/3 (34 weights), the first tenth gets w > 0.6126 (39).
    cut = 1 / (1 + 2 * np.sqrt(0.1))
    ws = np.arange(101) / 100
    f1s = np.array([solve("ZDT1", "weighted sum", w)[0] for w in ws])
    print(f"  1/(1 + 2 sqrt 0.1) = {cut:.4f}; weights below 1/3: {(ws < 1 / 3).sum()}; "
          f"weights above the cut: {(ws > cut).sum()}")
    assert f"{cut:.4f}" == "0.6126"
    assert (ws < 1 / 3).sum() == 34 == (f1s > 1 - 1e-9).sum()
    assert (ws > cut).sum() == 39 == (f1s < 0.1).sum() and ws[ws > cut].min() == 0.62
    assert ((f1s >= 0.5) & (f1s < 1 - 1e-9)).sum() == 8 and ((f1s >= 0.1) & (f1s < 0.5)).sum() == 20
    # Nonconvex front: every interior point (t, 1 - t^2) has a chord point strictly below-left.
    for t in np.linspace(0.001, 0.999, 999):
        d = t * (1 - t) / 2
        q = (t - d, 1 - t + d)
        lam = 1 - t + d
        assert 0 < lam < 1 and q[0] < t and q[1] < 1 - t * t
        for w in np.linspace(0, 1, 101):
            assert min(w * 0 + (1 - w) * 1, w * 1 + (1 - w) * 0) < w * t + (1 - w) * (1 - t * t)
    f1, f2, tie = solve("ZDT2", "weighted sum", 0.7)     # w = 0.7 selects the end (0, 1)
    assert (f1, f2, tie) == (0.0, 1.0, None)
    # The same chord argument with a mixture of three attainable points.
    rng = np.random.default_rng(11)
    for _ in range(2000):
        pts = np.column_stack([u := rng.uniform(0, 1, 3), 1 - u ** 2 + rng.uniform(0, 0.5, 3)])
        lam = rng.dirichlet([1, 1, 1])
        q = lam @ pts
        t = rng.uniform(0.001, 0.999)
        p = np.array([t, 1 - t * t])
        if q[0] < p[0] and q[1] < p[1]:
            for w in np.linspace(0, 1, 21):
                wv = np.array([w, 1 - w])
                assert (pts @ wv).min() < wv @ p
    # Achievement scalarizing function: with rho = 0 an attainable reference point q is not
    # beaten in any objective; with rho > 0 the minimizer can be worse than q in one objective.
    def asf(f, q, w, rho):
        dev = np.asarray(w) * (np.asarray(f) - np.asarray(q))
        return dev.max() + rho * dev.sum()
    q0, other = (0.0, 0.0), (0.05, -1.0)
    s_q, s_o = asf(q0, q0, (1, 1), 0.1), asf(other, q0, (1, 1), 0.1)
    print(f"  ASF, w = (1, 1), rho = 0.1, q = (0, 0): s(q) = {s_q:.3f}, s(0.05, -1) = {s_o:.3f}")
    assert s_q == 0 and f"{s_o:.3f}" == "-0.045" and other[0] > q0[0]
    assert asf(other, q0, (1, 1), 0.0) > 0                 # rho = 0: the same point loses to q
    cand = rng.uniform(-1, 1, (20000, 2))
    for wv in ((1, 1), (0.3, 0.7), (2, 0.5)):
        best = cand[np.argmin([asf(c, q0, wv, 0.0) for c in cand])]
        assert asf(best, q0, wv, 0.0) <= 0 and (best <= 1e-12).all()
    # The reflection (f1, f2) -> (1 - f2, 1 - f1) maps the ZDT1 front onto the ZDT2 front.
    a = np.linspace(0, 1, 1001)
    r1, r2 = 1 - FRONTS["ZDT1"](a), 1 - a
    assert np.allclose(r2, FRONTS["ZDT2"](r1))
    t = (np.sqrt(5) - 1) / 2
    phi = (1 + np.sqrt(5)) / 2
    assert abs(t - 1 / phi) < 1e-15 and abs(t * t - 1 / phi ** 2) < 1e-15
    assert f"{1 - t * t:.4f}" == "0.6180" and f"{t * t:.4f}" == "0.3820"
    # f2 increases with g for fixed x1 (both problems), so scalarized minimizers have g = 1.
    g = np.linspace(1.0, 10.0, 901)
    for x1 in np.linspace(0, 1, 101):
        assert (np.diff(g * (1 - np.sqrt(x1 / g))) > 0).all()
        assert (np.diff(g * (1 - (x1 / g) ** 2)) > 0).all()
    # Tchebycheff with positive weights: the minimizer is where w f1 = (1 - w) f2 on the front.
    for name in FRONTS:
        f2 = FRONTS[name](X1)
        for w in (0.2, 0.5, 0.8):
            i = int(np.argmin(np.maximum(w * X1, (1 - w) * f2)))
            assert abs(w * X1[i] - (1 - w) * f2[i]) < 1e-5
    print("  all reference-pass assertions passed")


if __name__ == "__main__":
    main()
    reference_pass()
