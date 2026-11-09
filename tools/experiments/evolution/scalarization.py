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


if __name__ == "__main__":
    main()
