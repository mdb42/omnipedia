"""Step-by-step values behind the indicators in the hypervolume-and-generational-distance article.

Article: hypervolume-and-generational-distance. Uses the fronts and indicator functions of
indicators.py (fronts A to D on f1 + f2 = 1, reference set of 101 points, reference point
(1.1, 1.1)).

Part 1. The hypervolume of front A as a sum of horizontal strips, and each point's exclusive
        contribution (the area it dominates that no other point of A dominates).
Part 2. The same for P and Q at reference points (1.0, 1.0) and (1.3, 1.3).
Part 3. GD of front C point by point, and IGD of front B split by where the reference point lies.
Part 4. The unary additive epsilon indicator of A and C: the reference point that needs the
        largest shift.

Deterministic. Run:  python tools/experiments/evolution/indicators_worked.py
"""
import numpy as np

from indicators import (FRONTS, HV_REF, REF_SET, eps_additive, gd, hypervolume_2d, igd,
                        on_front)


def strips(points, ref):
    """Rows (f1, f2, width, height, area) of the horizontal-strip sum, points sorted by f1."""
    pts = sorted(map(tuple, np.asarray(points, dtype=float)))
    rows, prev = [], ref[1]
    for f1, f2 in pts:
        if f1 < ref[0] and f2 < prev:
            w, h = ref[0] - f1, prev - f2
            rows.append((f1, f2, w, h, w * h))
            prev = f2
    return rows


def exclusive(points, ref):
    """Exclusive hypervolume contribution of each point (2-D, mutually non-dominated)."""
    pts = sorted(map(tuple, np.asarray(points, dtype=float)))
    out = []
    for i, (f1, f2) in enumerate(pts):
        right = pts[i + 1][0] if i + 1 < len(pts) else ref[0]
        up = pts[i - 1][1] if i > 0 else ref[1]
        out.append((f1, f2, max(right - f1, 0) * max(up - f2, 0)))
    return out


def main():
    A = FRONTS["A even"]
    print("Part 1. Hypervolume of front A, reference point", HV_REF)
    print("   f1    f2   width  height   area   exclusive")
    ex = exclusive(A, HV_REF)
    for (f1, f2, w, h, a), (_, _, e) in zip(strips(A, HV_REF), ex):
        print(f"  {f1:.1f}  {f2:.1f}   {w:.1f}    {h:.1f}    {a:.3f}   {e:.3f}")
    print(f"  total {sum(r[4] for r in strips(A, HV_REF)):.3f} "
          f"(indicators.py: {hypervolume_2d(A, HV_REF):.3f}); "
          f"sum of exclusive contributions {sum(e for *_, e in ex):.3f}")

    print("\nPart 2. P and Q")
    P = on_front([0.0, 1 / 3, 2 / 3, 1.0])
    Q = on_front([0.125, 0.375, 0.625, 0.875])
    for r in (1.0, 1.3):
        for name, S in (("P", P), ("Q", Q)):
            rows = strips(S, (r, r))
            print(f"  r = {r}: {name} strips " + " + ".join(f"{w:.4f}*{h:.4f}" for _, _, w, h, _ in rows)
                  + f" = {sum(x[4] for x in rows):.4f}")
        exP = exclusive(P, (r, r))
        print(f"    P's end points contribute exclusively {exP[0][2]:.4f} and {exP[-1][2]:.4f}")
    print(f"  crossing point 59/48 = {59 / 48:.4f}; check HV(P) - HV(Q) there: "
          f"{hypervolume_2d(P, (59 / 48,) * 2) - hypervolume_2d(Q, (59 / 48,) * 2):.2e}")

    print("\nPart 3. GD of C and IGD of B (p = 1, 101-point reference set)")
    C = FRONTS["C shifted"]
    d = np.linalg.norm(C[:, None, :] - REF_SET[None, :, :], axis=2)
    for i, row in enumerate(d):
        j = row.argmin()
        print(f"  C point ({C[i, 0]:.1f}, {C[i, 1]:.1f}) -> nearest reference point "
              f"({REF_SET[j, 0]:.2f}, {REF_SET[j, 1]:.2f}), distance {row[j]:.4f}")
    print(f"  GD(C) = {gd(C, REF_SET):.4f}")
    B = FRONTS["B clustered"]
    dz = np.linalg.norm(REF_SET[:, None, :] - B[None, :, :], axis=2).min(axis=1)
    z1 = REF_SET[:, 0]
    left, mid, right = z1 < 0.4 - 1e-9, (z1 >= 0.4 - 1e-9) & (z1 <= 0.6 + 1e-9), z1 > 0.6 + 1e-9
    for name, m in (("left of B (f1 < 0.4)", left), ("within B", mid), ("right of B (f1 > 0.6)", right)):
        print(f"  {name:<22}: {m.sum():3d} reference points, distance sum {dz[m].sum():.4f}, "
              f"largest {dz[m].max():.4f}")
    print(f"  IGD(B) = {dz.sum():.4f} / 101 = {igd(B, REF_SET):.4f}")

    print("\nPart 4. Unary additive epsilon indicator")
    for name in ("A even", "C shifted"):
        S = FRONTS[name]
        per_z = (S[None, :, :] - REF_SET[:, None, :]).max(axis=2).min(axis=1)
        worst = per_z.max()
        zs = REF_SET[np.isclose(per_z, worst)]
        print(f"  {name}: eps = {eps_additive(S, REF_SET):.3f}; attained at reference points "
              + ", ".join(f"({z[0]:.1f}, {z[1]:.1f})" for z in zs))

    print("\nPart 5. Moving B's last point (0.6, 0.4) along the front (as suggested for the demo)")
    for x in (0.6, 0.7, 0.8, 0.9, 1.0):
        S = FRONTS["B clustered"].copy()
        S[-1] = [x, 1 - x]
        print(f"  last point at f1 = {x:.1f}: HV {hypervolume_2d(S, HV_REF):.3f}, IGD {igd(S, REF_SET):.3f}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    from indicators import EXTREMES, igd_plus, spacing, spread_delta
    A, B, C, D = (FRONTS[k] for k in ("A even", "B clustered", "C shifted", "D uneven"))

    def weakly_dominates(a, b):
        return bool(np.all(np.asarray(a) <= np.asarray(b) + 1e-12))

    # Closed forms HV(P) = r^2 - 2/3 and HV(Q) = r^2 - r/4 - 23/64 for r >= 1.
    P = on_front([0.0, 1 / 3, 2 / 3, 1.0])
    Q = on_front([0.125, 0.375, 0.625, 0.875])
    for r in (1.0, 1.1, 1.2, 59 / 48, 1.3, 1.5, 2.0):
        assert abs(hypervolume_2d(P, (r, r)) - (r * r - 2 / 3)) < 1e-12
        assert abs(hypervolume_2d(Q, (r, r)) - (r * r - r / 4 - 23 / 64)) < 1e-12
    # The difference is r/4 - 59/192 and changes sign at r = 59/48.
    for r in (1.0, 1.2, 1.3, 2.0):
        diff = hypervolume_2d(P, (r, r)) - hypervolume_2d(Q, (r, r))
        assert abs(diff - (r / 4 - 59 / 192)) < 1e-12 and (diff > 0) == (r > 59 / 48)
    # P and Q: no point of either set dominates a point of the other.
    assert not any(weakly_dominates(p, q) or weakly_dominates(q, p) for p in P for q in Q)
    # B and C are incomparable: (0.4, 0.6) of B and (0.1, 1.1) of C are not weakly dominated.
    assert any(np.allclose(b, (0.4, 0.6)) for b in B) and any(np.allclose(c, (0.1, 1.1)) for c in C)
    assert not any(weakly_dominates(c, (0.4, 0.6)) for c in C)
    assert not any(weakly_dominates(b, (0.1, 1.1)) for b in B)
    assert np.allclose(C.sum(axis=1), 1.2) and B[:, 0].min() >= 0.4 - 1e-12
    assert f"{hypervolume_2d(B, HV_REF):.3f}" == "0.466" and f"{hypervolume_2d(C, HV_REF):.3f}" == "0.400"
    # The compliance proof on an example: A is better than C. For the point a = (0, 1) of A,
    # which no point of C weakly dominates, build the proof's small box of side delta and
    # check that A dominates all of it, C none of it, and HV(A) >= HV(C) + delta^2.
    assert all(any(weakly_dominates(a, c) for a in A) for c in C)
    assert not all(any(weakly_dominates(c, a) for c in C) for a in A)
    a = A[0]
    assert np.allclose(a, (0.0, 1.0)) and not any(weakly_dominates(c, a) for c in C)
    gaps = [max(c[i] - a[i] for i in range(2)) for c in C]      # c exceeds a in objective i(c)
    delta = min(gaps + [HV_REF[i] - a[i] for i in range(2)])
    assert delta > 0
    ys = a + delta * np.random.default_rng(5).uniform(0, 1, (2000, 2)) * (1 - 1e-9)
    assert all(weakly_dominates(a, y) and y[0] < HV_REF[0] and y[1] < HV_REF[1] for y in ys)
    assert not any(weakly_dominates(c, y) for c in C for y in ys)
    hv_a, hv_c = hypervolume_2d(A, HV_REF), hypervolume_2d(C, HV_REF)
    print(f"  compliance example: delta = {delta:.3f}, HV(A) = {hv_a:.3f} >= HV(C) + delta^2 = {hv_c + delta ** 2:.3f}")
    assert hv_a >= hv_c + delta ** 2 - 1e-12
    # The hypothesis is needed: a point outside the reference box adds nothing.
    B1 = np.array([[0.5, 0.5]])
    A1 = np.vstack([B1, [0.0, 1.1]])
    assert abs(hypervolume_2d(A1, HV_REF) - hypervolume_2d(B1, HV_REF)) < 1e-12
    # A dominated seventh point leaves HV(A) unchanged.
    assert abs(hypervolume_2d(np.vstack([A, [0.5, 0.6]]), HV_REF) - hypervolume_2d(A, HV_REF)) < 1e-12
    # GD and IGD of the two-point example of Zitzler et al. (2003), and IGD+.
    Z2 = np.array([[1.0, 0.0], [0.0, 10.0]])
    Ap, Bp, Dp = np.array([[2.0, 5.0]]), np.array([[3.0, 9.0]]), np.array([[2.0, 1.0]])
    d = lambda u, v: float(np.hypot(u[0] - v[0], u[1] - v[1]))
    vals = {
        "d(B',(0,10))": (d((3, 9), (0, 10)), "3.162"), "d(A',(1,0))": (d((2, 5), (1, 0)), "5.099"),
        "d(A',(0,10))": (d((2, 5), (0, 10)), "5.385"), "GD(A')": (gd(Ap, Z2), "5.099"),
        "GD(B')": (gd(Bp, Z2), "3.162"), "IGD(A')": (igd(Ap, Z2), "5.242"),
        "IGD(D')": (igd(Dp, Z2), "5.317"), "IGD+(A')": (igd_plus(Ap, Z2), "3.550"),
        "IGD+(B')": (igd_plus(Bp, Z2), "6.110"), "IGD+(D')": (igd_plus(Dp, Z2), "1.707"),
        "sqrt 26": (26 ** 0.5, "5.099"), "sqrt 85": (85 ** 0.5, "9.220"),
    }
    for name, (v, shown) in vals.items():
        assert f"{v:.3f}" == shown, (name, v)
    print("  " + ", ".join(f"{k} = {s}" for k, (_, s) in vals.items()))
    # GD of B is zero because each point of B is one of the 101 reference points.
    assert gd(B, REF_SET) < 1e-12
    assert all(np.isclose(REF_SET, b).all(axis=1).any() for b in B)
    assert spacing(A) < 1e-12 and spacing(B) < 1e-12 and spacing(C) < 1e-12 and f"{spacing(D):.3f}" == "0.612"
    # Delta of D in units of sqrt 2: gaps 0.05 x 4 and 0.8, mean 0.2, deviations 1.2, denominator 1.
    gaps = [0.05, 0.05, 0.05, 0.05, 0.8]
    mean = sum(gaps) / 5
    dev = sum(abs(g - mean) for g in gaps)
    assert abs(mean - 0.2) < 1e-12 and abs(dev - 1.2) < 1e-12 and abs(dev / (5 * mean) - 1.2) < 1e-12
    assert abs(spread_delta(D, EXTREMES) - 1.2) < 1e-9
    # Epsilon indicator of A at the reference point (0.1, 0.9).
    z = np.array([0.1, 0.9])
    per_a = (A - z).max(axis=1)
    assert np.allclose(sorted(per_a)[:2], [0.1, 0.1]) and sorted(per_a)[2] > 0.1 + 1e-9
    assert abs(eps_additive(A, REF_SET) - 0.1) < 1e-12 and abs(eps_additive(C, REF_SET) - 0.2) < 1e-12
    print("  all reference-pass assertions passed")


if __name__ == "__main__":
    main()
    reference_pass()
