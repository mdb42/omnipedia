"""Worked examples for the pareto-dominance article: eight beam designs scanned by hand,
and a random sample of Deb's (1999) bimodal problem.

Article: pareto-dominance. Uses the cantilever model in pareto_basics.py (Deb, 2001).

Part 1. Eight feasible beam designs, labelled A to H (A, B and C are the three designs in the
article's opening). The script prints each design's weight, deflection and stress, then runs the
two-objective scan: sort by weight, keep a design exactly when its deflection is lower than the
lowest deflection seen so far. It also lists, for every design, which designs dominate it
(pairwise check), and for the non-dominated designs whether they lie on the exact
Pareto-optimal set (l = 200 mm).

Part 2. 2,000 points drawn uniformly from Deb's (1999) bimodal problem (seed 3): how many fall
in the narrow valley of g around x2 = 0.2 that leads to the global front, and how many a
uniform sample is expected to put there.

Part 3. The beam front in closed form, f2 = K / f1^2: its trade-off rate, a check of the closed
form on the four designs with l = 200 mm, and the front point that weighs 1 kg.

Deterministic. Run:  python tools/experiments/evolution/pareto_scan.py
"""
import math

import numpy as np

from pareto_basics import S_Y, DELTA_MAX, deflection, dominates, stress, weight

DESIGNS = {  # name: (d mm, l mm)
    "A": (20, 200), "B": (25, 300), "C": (30, 200), "D": (25, 200),
    "E": (35, 250), "F": (40, 250), "G": (45, 200), "H": (35, 400),
}


def objectives():
    return {k: (weight(d, l), deflection(d, l)) for k, (d, l) in DESIGNS.items()}


def scan(F):
    """Return rows (name, weight, deflection, best deflection before, kept) in weight order."""
    rows, best = [], math.inf
    for k in sorted(F, key=lambda k: F[k]):
        w, f = F[k]
        kept = f < best
        rows.append((k, w, f, best, kept))
        if kept:
            best = f
    return rows


def g_vec(x2):
    return 2.0 - np.exp(-((x2 - 0.2) / 0.004) ** 2) - 0.8 * np.exp(-((x2 - 0.6) / 0.4) ** 2)


def bimodal_sample(n=2000, seed=3):
    rng = np.random.default_rng(seed)
    x1 = rng.uniform(0.1, 1.0, n)
    x2 = rng.uniform(0.0, 1.0, n)
    return x1, x2, g_vec(x2)


def main():
    F = objectives()
    print("Part 1. Eight beam designs")
    print("name  d   l    weight kg  deflection mm  stress MPa  feasible")
    for k, (d, l) in DESIGNS.items():
        s = stress(d, l)
        ok = s <= S_Y and F[k][1] <= DELTA_MAX
        print(f"  {k}  {d:>3} {l:>4}  {F[k][0]:9.4f}  {F[k][1]:13.4f}  {s:10.1f}  {ok}")
    print("\nScan in order of weight (best = lowest deflection among the designs before it):")
    for k, w, f, best, kept in scan(F):
        b = "inf" if best == math.inf else f"{best:.4f}"
        print(f"  {k}  weight {w:.4f}  deflection {f:.4f}  best before {b:>7}  "
              f"{'non-dominated' if kept else 'dominated'}")
    print("\nPairwise check: designs that dominate each design")
    for k in F:
        by = [j for j in F if j != k and dominates(F[j], F[k])]
        print(f"  {k}: {', '.join(by) if by else '(none)'}")
    print("\nNon-dominated designs with l > 200 are not Pareto optimal; the same diameter at "
          "l = 200 dominates them:")
    for k, (d, l) in DESIGNS.items():
        if l > 200 and not any(dominates(F[j], F[k]) for j in F if j != k):
            w2, f2 = weight(d, 200), deflection(d, 200)
            print(f"  {k} (d {d}, l {l}): ({F[k][0]:.4f}, {F[k][1]:.4f}) is dominated by "
                  f"(d {d}, l 200): ({w2:.4f}, {f2:.4f})")

    print("\nPart 2. Deb's (1999) bimodal problem, 2,000 uniform samples (seed 3)")
    x1, x2, g = bimodal_sample()
    print(f"  samples with g < 1.2 (inside the narrow valley): {(g < 1.2).sum()}")
    print(f"  samples with |x2 - 0.6| < 0.1: {(np.abs(x2 - 0.6) < 0.1).sum()}")
    f = np.column_stack([x1, g / x1])
    order = np.lexsort((f[:, 1], f[:, 0]))
    keep, best = [], math.inf
    for i in order:
        if f[i, 1] < best:
            keep.append(i)
            best = f[i, 1]
    keep = np.array(keep)
    print(f"  non-dominated samples: {len(keep)}; of these with g < 1.2: {(g[keep] < 1.2).sum()}")
    print(f"  smallest g among samples: {g.min():.4f} at x2 = {x2[np.argmin(g)]:.4f}")
    grid = np.linspace(0.0, 1.0, 1_000_001)
    width = (g_vec(grid) < 1.2).mean()
    print(f"  share of x2 in [0, 1] with g < 1.2: {width:.5f}; expected samples in the valley: "
          f"{2000 * width:.1f} of 2,000")

    print("\nPart 3. The beam front in closed form and its trade-off rate")
    from pareto_basics import RHO, P, E
    l = 200.0
    K = 4 * math.pi * P * RHO ** 2 * l ** 5 / (3 * E)
    print(f"  K = 4 pi P rho^2 l^5 / (3 E) = {K:.5f} kg^2 mm  (front: f2 = K / f1^2)")
    for f1 in (0.5, 1.0, 2.0, 3.0):
        print(f"  f1 = {f1:.1f} kg: f2 = {K / f1 ** 2:.4f} mm, df2/df1 = {-2 * K / f1 ** 3:.4f} mm/kg")
    a = K / 1.0 ** 2 - K / 1.1 ** 2
    b = K / 2.0 ** 2 - K / 2.1 ** 2
    print(f"  1.0 -> 1.1 kg saves {a:.4f} mm; 2.0 -> 2.1 kg saves {b:.4f} mm; ratio {a / b:.2f}")
    print("  closed form checked on the designs with l = 200 mm:")
    for k, (d, ll) in DESIGNS.items():
        if ll == 200:
            w = weight(d, ll)
            print(f"    {k}: weight {w:.4f} kg, K / weight^2 = {K / w ** 2:.4f} mm, "
                  f"deflection {deflection(d, ll):.4f} mm")
    d1 = math.sqrt(4 * 1.0 / (RHO * math.pi * l))
    print(f"  the front point at 1 kg: d = {d1:.2f} mm, l = 200 mm, deflection {K:.4f} mm")


if __name__ == "__main__":
    main()
