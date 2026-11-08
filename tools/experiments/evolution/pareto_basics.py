"""Dominance, the non-dominated set, ideal and nadir points, and local Pareto optimality.

Article: pareto-dominance.

Part 1: the cantilever design problem used by Deb (2001). A solid circular beam of diameter d
and length l (both in mm) is clamped at one end and carries a load P at the other.
    minimize  f1 = weight     = rho * pi * d^2 * l / 4                     (kg)
    minimize  f2 = deflection = 64 * P * l^3 / (3 * E * pi * d^4)          (mm)
    subject to  max stress  = 32 * P * l / (pi * d^3) <= S_y                (MPa)
                deflection <= delta_max                                    (mm)
                10 <= d <= 50,  200 <= l <= 1000
with rho = 7800 kg/m^3 = 7.8e-6 kg/mm^3, P = 1 kN = 1000 N, E = 207 GPa = 207000 N/mm^2,
S_y = 300 MPa, delta_max = 5 mm. Units are N and mm throughout, so stress is in N/mm^2 = MPa.
The deflection and stress are the standard formulas for an end-loaded cantilever,
delta = P l^3 / (3 E I) and sigma = M c / I with I = pi d^4 / 64, c = d / 2, M = P l.

The script samples 10,000 points uniformly from the box (seed 1), keeps the feasible ones,
extracts the non-dominated set by sorting on f1 and scanning f2, and compares it with the
exact Pareto-optimal set, which is l = 200 and d from d_min to 50 (see the article).

Part 2: local versus global Pareto optimality on Deb's (1999) bimodal problem
    minimize f1 = x1,  f2 = g(x2) / x1,  0.1 <= x1 <= 1,  0 <= x2 <= 1,
    g(x2) = 2 - exp(-((x2 - 0.2) / 0.004)^2) - 0.8 * exp(-((x2 - 0.6) / 0.4)^2).
"""
import math

import numpy as np

RHO = 7.8e-6      # kg/mm^3
P = 1000.0        # N
E = 207000.0      # N/mm^2
S_Y = 300.0       # N/mm^2
DELTA_MAX = 5.0   # mm
D_LO, D_HI = 10.0, 50.0
L_LO, L_HI = 200.0, 1000.0


def weight(d, l):
    return RHO * math.pi * d ** 2 * l / 4.0


def deflection(d, l):
    return 64.0 * P * l ** 3 / (3.0 * E * math.pi * d ** 4)


def stress(d, l):
    return 32.0 * P * l / (math.pi * d ** 3)


def weakly_dominates(a, b):
    return all(x <= y for x, y in zip(a, b))


def dominates(a, b):
    return weakly_dominates(a, b) and any(x < y for x, y in zip(a, b))


def strictly_dominates(a, b):
    return all(x < y for x, y in zip(a, b))


def nondominated_2d(F):
    """Indices of the non-dominated rows of an (n, 2) array, for minimization.

    Sort by f1 (ties by f2); a point is non-dominated exactly when its f2 is strictly below
    every f2 seen so far. Exact duplicates are kept once.
    """
    order = np.lexsort((F[:, 1], F[:, 0]))
    keep, best_f2 = [], math.inf
    for i in order:
        if F[i, 1] < best_f2:
            keep.append(i)
            best_f2 = F[i, 1]
    return np.array(keep)


def cantilever():
    print("== Cantilever design (Deb, 2001) ==")
    # Exact bounds on d along l = 200.
    d_stress = (32.0 * P * L_LO / (math.pi * S_Y)) ** (1 / 3)
    d_defl = (64.0 * P * L_LO ** 3 / (3.0 * E * math.pi * DELTA_MAX)) ** 0.25
    d_min = max(d_stress, d_defl)
    print(f"l = 200 mm: stress limit needs d >= {d_stress:.3f} mm, "
          f"deflection limit needs d >= {d_defl:.3f} mm")
    print(f"exact Pareto-optimal set: l = 200 mm, {d_min:.3f} <= d <= 50 mm")
    ideal = (weight(d_min, L_LO), deflection(D_HI, L_LO))
    nadir = (weight(D_HI, L_LO), deflection(d_min, L_LO))
    print(f"ideal point  (weight kg, deflection mm) = ({ideal[0]:.4f}, {ideal[1]:.4f})")
    print(f"nadir point  (weight kg, deflection mm) = ({nadir[0]:.4f}, {nadir[1]:.4f})")
    k = deflection(d_min, L_LO) * weight(d_min, L_LO) ** 2
    print(f"front: deflection = {k:.4f} / weight^2  (kg^2 mm)")

    rng = np.random.default_rng(1)
    n = 10_000
    d = rng.uniform(D_LO, D_HI, n)
    l = rng.uniform(L_LO, L_HI, n)
    f1 = RHO * np.pi * d ** 2 * l / 4.0
    f2 = 64.0 * P * l ** 3 / (3.0 * E * np.pi * d ** 4)
    sig = 32.0 * P * l / (np.pi * d ** 3)
    feas = (sig <= S_Y) & (f2 <= DELTA_MAX)
    print(f"\nsampled {n} points (seed 1): {feas.sum()} feasible "
          f"({100 * feas.mean():.1f}%)")
    print(f"  satisfying the stress limit: {(sig <= S_Y).sum()}, "
          f"the deflection limit: {(f2 <= DELTA_MAX).sum()}")
    F = np.column_stack([f1[feas], f2[feas]])
    dv, lv = d[feas], l[feas]
    nd = nondominated_2d(F)
    nd = nd[np.argsort(F[nd, 0])]
    print(f"non-dominated among feasible samples: {len(nd)}")
    print(f"  their l ranges from {lv[nd].min():.1f} to {lv[nd].max():.1f} mm, "
          f"d from {dv[nd].min():.2f} to {dv[nd].max():.2f} mm")
    print(f"  sampled ideal = ({F[:, 0].min():.4f}, {F[:, 1].min():.4f}), "
          f"sampled nadir (of the non-dominated set) = "
          f"({F[nd, 0].max():.4f}, {F[nd, 1].max():.4f})")
    # Gap to the exact front: for each sampled non-dominated point, the exact front
    # point with the same weight has deflection k / weight^2 (when weight is in range).
    ratio = F[nd, 1] / (k / F[nd, 0] ** 2)
    print(f"  deflection / exact-front deflection at equal weight: "
          f"median {np.median(ratio):.3f}, max {ratio.max():.3f}")
    print("\n   d (mm)   l (mm)  weight (kg)  deflection (mm)")
    step = max(1, len(nd) // 8)
    for i in list(nd[::step]) + ([nd[-1]] if (len(nd) - 1) % step else []):
        print(f"  {dv[i]:7.2f}  {lv[i]:7.1f}  {F[i, 0]:11.4f}  {F[i, 1]:15.4f}")

    # Dominance relations between three hand-picked feasible designs.
    designs = {"A": (20.0, 200.0), "B": (25.0, 300.0), "C": (30.0, 200.0)}
    print("\nthree designs: " +", ".join(f"{k} = (d {v[0]:.0f}, l {v[1]:.0f})"
                                          for k, v in designs.items()))
    f = {}
    for name, (dd, ll) in designs.items():
        f[name] = (weight(dd, ll), deflection(dd, ll))
        print(f"  {name}: weight {f[name][0]:.4f} kg, deflection {f[name][1]:.4f} mm, "
              f"stress {stress(dd, ll):.1f} MPa")
    print(f"  A dominates B: {dominates(f['A'], f['B'])};  A strictly dominates B: "
          f"{strictly_dominates(f['A'], f['B'])}")
    print(f"  A dominates C: {dominates(f['A'], f['C'])};  C dominates A: "
          f"{dominates(f['C'], f['A'])}  (incomparable)")


def g(x2):
    return (2.0 - math.exp(-((x2 - 0.2) / 0.004) ** 2)
            - 0.8 * math.exp(-((x2 - 0.6) / 0.4) ** 2))


def bimodal():
    print("\n== Local and global Pareto optimality (Deb, 1999) ==")
    xs = np.linspace(0, 1, 1_000_001)
    gs = 2.0 - np.exp(-((xs - 0.2) / 0.004) ** 2) - 0.8 * np.exp(-((xs - 0.6) / 0.4) ** 2)
    i_glob = int(np.argmin(gs))
    right = xs > 0.3
    i_loc = int(np.argmin(np.where(right, gs, np.inf)))
    print(f"global minimum of g: x2 = {xs[i_glob]:.4f}, g = {gs[i_glob]:.4f}")
    print(f"local minimum of g:  x2 = {xs[i_loc]:.4f}, g = {gs[i_loc]:.4f}")
    # Is (x1, x2) = (0.5, x2_loc) locally Pareto optimal? Check all perturbations on a fine grid
    # within distance 0.05 in each variable.
    x1, x2 = 0.5, xs[i_loc]
    fa = (x1, gs[i_loc] / x1)
    hits = 0
    for d1 in np.linspace(-0.05, 0.05, 201):
        for d2 in np.linspace(-0.05, 0.05, 201):
            y1, y2 = x1 + d1, x2 + d2
            if (d1, d2) == (0.0, 0.0) or not (0.1 <= y1 <= 1 and 0 <= y2 <= 1):
                continue
            if dominates((y1, g(y2) / y1), fa):
                hits += 1
    print(f"point (0.5, {x2:.4f}) has f = ({fa[0]:.4f}, {fa[1]:.4f}); "
          f"neighbours within 0.05 that dominate it: {hits}")
    fb = (0.5, gs[i_glob] / 0.5)
    print(f"point (0.5, {xs[i_glob]:.4f}) has f = ({fb[0]:.4f}, {fb[1]:.4f}); "
          f"dominates the first: {dominates(fb, fa)}")
    width = xs[gs < gs[i_loc]]
    print(f"x2 values with g below the local minimum's value: "
          f"{width.min():.4f} to {width.max():.4f} "
          f"(width {width.max() - width.min():.4f} of the unit interval)")


if __name__ == "__main__":
    cantilever()
    bimodal()
