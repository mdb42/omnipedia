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


if __name__ == "__main__":
    effort_table()
    linear_scaling()
    simplify()
    seed28()
