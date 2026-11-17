"""Worked examples for the article symbolic-regression (beyond symbolic_regression.py).

1. Koza's computational effort, step by step, for the quadratic: for each generation i, the
   number of the 30 runs solved by i, P(M, i), R(z) = ceil(ln(1 - z) / ln(1 - P)), and
   I = M (i + 1) R, from the generations of success in data/gp_curves.json (written by
   gp_curves.py; the same runs as symbolic_regression.py).
2. Linear scaling (Keijzer 2003) on the 21 fitness cases of the quadratic: for programs
   p(x) = x(x + 1), x^2 and x + 1, the least-squares slope b = cov(y, p) / var(p) and
   intercept a = mean(y) - b mean(p), and the sum of absolute errors before and after
   scaling. Checked against numpy.polyfit.
3. Seed 22's quadratic program simplified term by term; seed 11's quartic program of
   generation 16 (the plateau) expanded as a Taylor polynomial near 0 to compare with the
   quartic.
4. Seed 28's quartic program, |x^3 + x^2| at a few points, and the program against the quartic.

Run: python tools/experiments/evolution/sr_worked.py
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp  # noqa: E402
import symbolic_regression as sr  # noqa: E402
from gp_curves import forward_fill  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "gp_curves.json")


def effort_table():
    d = json.load(open(DATA))
    print("1. Computational effort, quadratic (M = 500, z = 0.99)")
    for prob in ("quadratic", "quartic"):
        solved = [r["solved_at"] for r in d[prob]]
        print(f"  {prob}: generations of success {sorted(g for g in solved if g is not None)}")
        best = None
        rows = []
        for i in range(51):
            k = sum(1 for g in solved if g is not None and g <= i)
            if k == 0:
                continue
            p = k / 30
            r = 1 if p >= 1 else math.ceil(math.log(0.01) / math.log(1 - p))
            e = 500 * (i + 1) * r
            rows.append((i, k, p, r, e))
            if best is None or e < best[4]:
                best = (i, k, p, r, e)
        for row in rows:
            if prob == "quadratic" and (row[0] <= 12 or row[0] in (20, 30, 50)):
                i, k, p, r, e = row
                print(f"    i = {i:2d}: solved {k:2d}, P = {p:.3f}, R = {r:3d}, I = {e:,}")
        print(f"    minimum: i = {best[0]}, solved {best[1]}, P = {best[2]:.3f}, R = {best[3]}, "
              f"I = {best[4]:,}")


def linear_scaling():
    print("2. Linear scaling on the quadratic's 21 fitness cases")
    x, y = sr.QUAD_X, sr.QUAD_Y
    for name, p in (("x(x + 1)", x * (x + 1)), ("x^2", x * x), ("x + 1", x + 1)):
        b = np.mean((y - y.mean()) * (p - p.mean())) / np.mean((p - p.mean()) ** 2)
        a = y.mean() - b * p.mean()
        bb, aa = np.polyfit(p, y, 1)
        assert abs(bb - b) < 1e-9 and abs(aa - a) < 1e-9
        before = np.sum(np.abs(p - y))
        after = np.sum(np.abs(a + b * p - y))
        print(f"  p = {name:9s}: mean p {p.mean():.4f}, mean y {y.mean():.4f}, b = {b:.4f}, "
              f"a = {a:.4f}; error {before:.4f} -> {after:.4f}")


def simplify():
    print("3. Simplifications")
    ps = sr.quadratic_pset()
    t = gp.parse("(+ (+ (% x x) (- (* x x) (% x -1.236))) (* (% x x) (+ x (% x -1.236))))", ps)
    xs = np.linspace(-2, 2, 9)
    print("  seed 22 (constants rounded): values", np.round(sr.evaluate_vec(t, xs), 12))
    print("  x^2 + x + 1:                ", xs ** 2 + xs + 1)
    d = json.load(open(DATA))
    best = d["quadratic"][22]["best"]
    print("  seed 22 exact program:", best)
    kp = sr.koza_pset()
    r = d["quartic"][11]
    r["best_program"] = forward_fill(r["best_program"])
    for g in (0, 1, 5, 16, 45):
        prog = gp.parse(r["best_program"][g], kp)
        xs = np.linspace(-1e-3, 1e-3, 9)
        c = np.polynomial.polynomial.polyfit(xs, sr.evaluate_vec(prog, xs), 4)
        print(f"  seed 11 quartic, generation {g}: error {r['best_error'][g]:.4f}, size {prog.size()}: "
              f"{r['best_program'][g]}")
        print(f"     Taylor coefficients near 0 (const..x^4): {np.round(c, 3)}")


def seed28():
    print("4. Seed 28's quartic program")
    d = json.load(open(DATA))
    prog = gp.parse(d["quartic"][28]["best"], sr.koza_pset())
    print("  program:", gp.to_prefix(prog, 6))
    for v in (-2.0, -1.5, -1.0, -0.991, 0.0, 0.5, 1.0, 2.0):
        x = np.array([v])
        print(f"   x = {v:6}: program {sr.evaluate_vec(prog, x)[0]:9.4f}, quartic {sr.quartic(v):9.4f}, "
              f"x^3 + x^2 = {v ** 3 + v ** 2:8.4f}")
    print("  smallest fitness case:", round(float(sr.QUART_X.min()), 4))
    prog5 = gp.parse(d["quartic"][5]["best"], sr.koza_pset())
    print("  seed 5:", gp.to_prefix(prog5, 6))
    for v in (-2.0, 2.0):
        print(f"   x = {v}: seed 5 {sr.evaluate_vec(prog5, np.array([v]))[0]:.4f}, quartic {sr.quartic(v)}")
    e5 = sr.errors(prog5, sr.QUART_X, sr.QUART_Y)
    print(f"  seed 5 largest error at a fitness case: {e5.max():.4f}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    P = np.polynomial.polynomial
    # 1. Error of x + 1 on the 21 cases, and R at generation 6.
    x, y = sr.QUAD_X, sr.QUAD_Y
    assert len(x) == 21 and abs(np.sum(np.abs(x + 1 - y)) - 7.7) < 1e-9
    ratio = math.log(0.01) / math.log(1 - 7 / 30)
    assert round(ratio, 2) == 17.33 and math.ceil(ratio) == 18 and 500 * 7 * 18 == 63000
    print(f"  ln 0.01 / ln(1 - 7/30) = {ratio:.4f}, R = 18")
    # 2. Linear scaling: with a = mean(y) - b mean(p), dS/db vanishes at the stated b.
    for p in (x * (x + 1), x * x, x + 1):
        yc, pc = y - y.mean(), p - p.mean()
        b = np.sum(yc * pc) / np.sum(pc ** 2)
        assert abs(-2 * np.sum(pc * (yc - b * pc))) < 1e-9
        S = lambda bb: np.sum((yc - bb * pc) ** 2)  # noqa: E731
        assert S(b) <= S(b + 1e-3) and S(b) <= S(b - 1e-3)
    # 3. Taylor coefficients of generations 0, 1 and 5 from the series of sin and exp
    #    (coefficients of 1, x, ..., x^4; products truncated at x^4).
    sin = np.array([0, 1, 0, -1 / 6, 0])
    exp = np.array([1, 1, 1 / 2, 1 / 6, 1 / 24])
    X = np.array([0, 1, 0, 0, 0])
    mul = lambda a, b: np.append(P.polymul(a, b), np.zeros(5))[:5]  # noqa: E731
    g0 = mul(X, X) + sin
    g1 = mul(X, exp)
    t2, t3 = mul(X, sin), mul(mul(X, X), mul(sin, exp))
    g5 = sin + t2 + t3
    assert np.allclose(g0, [0, 1, 1, -1 / 6, 0])
    assert np.allclose(g1, [0, 1, 1, 1 / 2, 1 / 6])
    assert np.allclose(t2, [0, 0, 1, 0, -1 / 6]) and np.allclose(t3, [0, 0, 0, 1, 1])
    assert np.allclose(g5, [0, 1, 1, 5 / 6, 5 / 6])
    # Generation 16: sin(sin x) + x^2 + x^2 sin x e^x, with sin(s) = s - s^3/6 to this order.
    sinsin = sin - mul(sin, mul(sin, sin)) / 6
    g16 = sinsin + mul(X, X) + t3
    assert np.allclose(sinsin, [0, 1, 0, -1 / 3, 0])
    assert np.allclose(g16, [0, 1, 1, 2 / 3, 1])
    d = json.load(open(DATA))
    r = d["quartic"][11]
    progs = forward_fill(r["best_program"])
    xs = np.linspace(-1e-3, 1e-3, 9)
    assert progs[16] == "(+ (+ (sin (sin x)) (* x x)) (* x (* (sin x) (* x (exp x)))))"
    for g, series in ((0, g0), (1, g1), (5, g5), (16, g16)):
        c = P.polyfit(xs, sr.evaluate_vec(gp.parse(progs[g], sr.koza_pset()), xs), 4)
        assert np.allclose(np.round(c, 3), np.round(series, 3), atol=1e-3)
    print("  series of generations 0, 1, 5, 16:", np.round(g0, 3), np.round(g1, 3), np.round(g5, 3),
          np.round(g16, 3))
    # 4. Seed 28: equal to the quartic for x > -1 (x = 0 included), different for x <= -1.
    prog = gp.parse(d["quartic"][28]["best"], sr.koza_pset())
    val = lambda v: float(sr.evaluate_vec(prog, np.array([v]))[0])  # noqa: E731
    for v in np.linspace(-0.999, 2.0, 301).tolist() + [0.0]:
        assert abs(val(v) - sr.quartic(v)) < 1e-9
    for v in np.linspace(-3.0, -1.0, 201):
        assert abs(val(v) - sr.quartic(v)) > 1e-3 or abs(v + 1) < 1e-12
        if abs(v + 1) > 1e-9:  # the difference is 2 x^3 (x + 1)
            assert abs((sr.quartic(v) - val(v)) - 2 * v ** 3 * (v + 1)) < 1e-9
    assert val(-2.0) == -6.0 and sr.quartic(-2.0) == 10.0
    assert val(-1.0) == -1.0 and sr.quartic(-1.0) == 0.0 and val(0.0) == 0.0
    print("  seed 28 = quartic on (-1, 2]; at -2: -6 against 10; at -1: -1 against 0")
    # 5. A constant drawn as random.uniform(-5, 5) = -5 + 10 r, with r a multiple of 2^-53:
    #    how many values of r give exactly 1.0, and the probability of drawing one.
    k0 = round(0.6 * 2 ** 53)
    exact = [k for k in range(k0 - 1000, k0 + 1001) if -5.0 + (5.0 - -5.0) * (k / 2 ** 53) == 1.0]
    prob = len(exact) / 2 ** 53
    print(f"  uniform(-5, 5) == 1.0 for {len(exact)} value(s) of r: probability {prob:.2e}")
    assert len(exact) == 1 and 0.5e-16 < prob < 2e-16


if __name__ == "__main__":
    effort_table()
    linear_scaling()
    simplify()
    seed28()
    reference_pass()
