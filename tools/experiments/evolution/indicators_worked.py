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


if __name__ == "__main__":
    main()
