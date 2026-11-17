"""Scalarization on the cantilever beam front, and worked values for the scalarization article.

Article: weighted-sum-and-epsilon-constraint.

The beam of Deb (2001), set up in pareto_basics.py, has the Pareto front
    f2 = K / f1^2,  K = 4 pi P rho^2 l^5 / (3 E) with l = 200 mm,  f1 in [f1_min, f1_max]
(f1 = weight in kg, f2 = deflection in mm; derivation in the pareto-dominance article).

Part 1. Weighted sum w f1 + (1 - w) f2 in raw units, and the same after normalizing each
objective by the ideal and nadir points: (f_i - z_i^ideal) / (z_i^nad - z_i^ideal).
Setting the derivative to zero gives f1 = (2 (1 - w) K s / w)^(1/3), clipped to the front's
range, where s = 1 for raw units, s = R1 / R2 (ratio of the objectives' ranges) after
normalizing, and s = 1/1000 when weight is measured in grams instead of kilograms. A dense grid check confirms each closed-form answer.

Part 2. Epsilon-constraint: the lightest beam whose deflection is at most eps, for a few eps.
On the front f1 = sqrt(K / eps), and the diameter at l = 200 follows from the weight.

Part 3. Worked values for the figures on ZDT1 and ZDT2: the weighted-sum tangent point and
level value at w = 0.5, and the equal-weight Tchebycheff solutions (golden ratio).

Deterministic. Run:  python tools/experiments/evolution/scalarization_beam.py
"""
import math

import numpy as np

from pareto_basics import E, P, RHO, S_Y

L = 200.0
K = 4 * math.pi * P * RHO ** 2 * L ** 5 / (3 * E)
D_MIN = (32 * P * L / (math.pi * S_Y)) ** (1 / 3)
F1_MIN = RHO * math.pi * D_MIN ** 2 * L / 4
F1_MAX = RHO * math.pi * 50.0 ** 2 * L / 4
IDEAL = (F1_MIN, K / F1_MAX ** 2)
NADIR = (F1_MAX, K / F1_MIN ** 2)
R1, R2 = NADIR[0] - IDEAL[0], NADIR[1] - IDEAL[1]


def diameter(f1):
    return math.sqrt(4 * f1 / (RHO * math.pi * L))


def ws_closed(w, s):
    if w == 0:
        return F1_MAX
    return min(max((2 * (1 - w) * K * s / w) ** (1 / 3), F1_MIN), F1_MAX)


def ws_grid(w, normalized):
    f1 = np.linspace(F1_MIN, F1_MAX, 2_000_001)
    f2 = K / f1 ** 2
    if normalized:
        v = w * (f1 - IDEAL[0]) / R1 + (1 - w) * (f2 - IDEAL[1]) / R2
    else:
        v = w * f1 + (1 - w) * f2
    return f1[np.argmin(v)]


def main():
    print(f"K = {K:.5f}; front from ({F1_MIN:.4f}, {K / F1_MIN**2:.4f}) "
          f"to ({F1_MAX:.4f}, {K / F1_MAX**2:.4f})")
    print(f"ranges: R1 = {R1:.4f} kg, R2 = {R2:.4f} mm, R1/R2 = {R1 / R2:.4f}")
    print("\nPart 1. Weighted sum: weight f1 (kg) and deflection f2 (mm) of the minimizer")
    print("   w     raw f1   raw f2   (grid)   norm f1  norm f2  (grid)   grams f1")
    for w in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9):
        a = ws_closed(w, 1.0)
        b = ws_closed(w, R1 / R2)
        ga, gb = ws_grid(w, False), ws_grid(w, True)
        print(f"  {w:.1f}  {a:8.4f} {K / a**2:8.4f}  {ga:7.4f}  {b:8.4f} {K / b**2:8.4f}  {gb:7.4f}   {ws_closed(w, 1e-3):8.4f}")
    w_cut = 1 / (1 + F1_MIN ** 3 * 1000 / (2 * K))
    print(f"  with weight in grams, every w >= {w_cut:.5f} returns the lightest beam")

    print("\nPart 2. Epsilon-constraint: minimize weight subject to deflection <= eps")
    for eps in (2.0, 1.0, 0.5, 0.25, 0.1, 0.05):
        f1 = max(math.sqrt(K / eps), F1_MIN)
        print(f"  eps = {eps:5.2f} mm: weight {f1:.4f} kg, d = {diameter(f1):.2f} mm, "
              f"deflection {K / f1**2:.4f} mm")
    # eps above the nadir deflection has no effect; below the ideal it is infeasible
    print(f"  eps >= {NADIR[1]:.4f} returns the lightest beam; eps < {IDEAL[1]:.4f} is infeasible")

    print("\nPart 3. Worked values on ZDT1 and ZDT2")
    w = 0.5
    f1 = ((1 - w) / (2 * w)) ** 2
    f2 = 1 - math.sqrt(f1)
    print(f"  ZDT1, w = 0.5: tangent point ({f1:.4f}, {f2:.4f}), level value "
          f"{w * f1 + (1 - w) * f2:.4f}")
    print(f"  ZDT2, w = 0.5: both ends give {0.5 * 1 + 0.5 * 0:.4f}; midpoint f1 = 0.5 gives "
          f"{0.5 * 0.5 + 0.5 * (1 - 0.25):.4f}")
    t = (math.sqrt(5) - 1) / 2
    print(f"  Tchebycheff, equal weights: ZDT1 f1 = f2 = {t ** 2:.4f}; ZDT2 f1 = f2 = {t:.4f}")
    # ZDT2 weighted sum: f = w x + (1 - w)(1 - x^2) is concave in x, so the minimum is at an end
    for w in (0.3, 0.5, 0.7):
        ends = (w * 0 + (1 - w) * 1, w * 1 + (1 - w) * 0)
        print(f"  ZDT2 weighted sum w = {w}: value at f1 = 0 is {ends[0]:.2f}, at f1 = 1 is {ends[1]:.2f}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # Stationary points with weight in grams and with normalized objectives, against a grid.
    f1 = np.linspace(F1_MIN, F1_MAX, 2_000_001)
    f2 = K / f1 ** 2
    for w in (0.001, 0.005, 0.3, 0.7):
        grams = f1[np.argmin(1000 * w * f1 + (1 - w) * f2)]
        assert abs(grams - ws_closed(w, 1e-3)) < 1e-5
        norm = f1[np.argmin(w * f1 / R1 + (1 - w) * f2 / R2)]
        assert abs(norm - ws_closed(w, R1 / R2)) < 1e-5
    # Threshold for the lightest beam with weight in grams.
    cube = F1_MIN ** 3
    ratio = cube * 1000 / (2 * K)
    print(f"  0.4394^3 = {cube:.4f}; (1 - w)/w <= {ratio:.1f}; w >= 1/{1 + ratio:.1f} = {1 / (1 + ratio):.4f}")
    assert f"{cube:.4f}" == "0.0848" and f"{ratio:.1f}" == "107.6"
    assert f"{1 + ratio:.1f}" == "108.6" and f"{1 / (1 + ratio):.4f}" == "0.0092"
    assert ws_closed(0.0093, 1e-3) == F1_MIN and ws_closed(0.0091, 1e-3) > F1_MIN
    assert f"{R1:.4f}" == "2.6237" and f"{R2:.4f}" == "1.9989" and f"{R1 / R2:.4f}" == "1.3126"
    # Epsilon-constraint: the bound is active, and halving eps multiplies the weight by sqrt 2.
    for eps in (2.0, 1.0, 0.5, 0.25):
        feasible = f1[f2 <= eps]
        assert abs(feasible.min() - math.sqrt(K / eps)) < 1e-5
    a, b = round(math.sqrt(K / 2.0), 4), round(math.sqrt(K / 1.0), 4)
    print(f"  weights at eps = 2 and 1 mm: {a}, {b}; ratio {b / a:.3f}; sqrt 2 = {math.sqrt(2):.3f}")
    assert (a, b) == (0.4438, 0.6277) and f"{b / a:.3f}" == "1.414" == f"{math.sqrt(2):.3f}"
    print("  all reference-pass assertions passed")


if __name__ == "__main__":
    main()
    reference_pass()
