"""Worked examples for the article fixed-topology-neuroevolution.

Uses the network, fitness and hand-built solution A of weight_evolution.py (same directory).

Part 1. The forward pass of A on the four XOR patterns: every pre-activation z and every unit
output, the absolute errors, and the fitness (4 - sum |error|)^2.

Part 2. The eight genomes that compute exactly A's function: the 2! orderings of the hidden
units times the 2^2 sign flips (negate a hidden unit's incoming weights and bias, negate its
outgoing weight, add the old outgoing weight to the output bias). Checks that all eight give
identical outputs, and counts the one-point children (cuts 1..8, both orders) that solve XOR
when A is crossed with each of them.

Part 3. The fitness of the trap networks: outputs exactly right on three patterns and exactly
wrong on the fourth.

Part 4. How many genomes compute each function in a network with one hidden layer of n units
(n! orderings times 2^n sign flips), for n = 1..5.

Run: python tools/experiments/evolution/fixed_topology_worked.py
"""
import itertools
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from weight_evolution import X, Y, evaluate, forward, one_point, permute, sig  # noqa: E402

A = np.array([4.0, 4.0, -2.0, -3.0, -3.0, 5.0, 4.0, 6.0, -8.0])


def flip(w, unit):
    """Negate hidden unit `unit` (0 or 1): same function, since s(-z) = 1 - s(z)."""
    w = w.copy()
    i = 3 * unit
    w[i:i + 3] = -w[i:i + 3]
    v = w[6 + unit]
    w[6 + unit] = -v
    w[8] = w[8] + v
    return w


def equivalents(w):
    out = []
    for perm in (False, True):
        base = permute(w) if perm else w
        for f1, f2 in itertools.product((False, True), repeat=2):
            g = base
            if f1:
                g = flip(g, 0)
            if f2:
                g = flip(g, 1)
            out.append((perm, f1, f2, g))
    return out


def part1():
    print("Part 1. Forward pass of A =", A.tolist())
    print("  x1 x2 | z1 = 4x1+4x2-2   h1      | z2 = -3x1-3x2+5  h2      | z_out = 4h1+6h2-8  y       | |y-t|")
    errs = []
    for (x1, x2), t in zip(X, Y):
        z1 = A[0] * x1 + A[1] * x2 + A[2]
        z2 = A[3] * x1 + A[4] * x2 + A[5]
        h1, h2 = sig(z1), sig(z2)
        zo = A[6] * h1 + A[7] * h2 + A[8]
        y = sig(zo)
        errs.append(abs(y - t))
        print(f"  {x1:.0f}  {x2:.0f}  | {z1:5.1f}  {h1:.6f}        | {z2:5.1f}  {h2:.6f}        "
              f"| {zo:8.4f}  {y:.6f} | {abs(y - t):.6f}")
    s = sum(errs)
    print(f"  sum of errors {s:.6f}; fitness (4 - sum)^2 = {(4 - s) ** 2:.4f}; "
          f"evaluate() gives {evaluate(A)[0]:.4f}")
    print(f"  s(2) = {sig(2.0):.6f}, s(-2) = {sig(-2.0):.6f}, s(6) = {sig(6.0):.8f}, s(-1) = {sig(-1.0):.6f}")


def part2():
    print()
    print("Part 2. The eight genomes with A's function")
    ya = forward(A)
    for perm, f1, f2, g in equivalents(A):
        same = np.max(np.abs(forward(g) - ya))
        ok = sum(evaluate(one_point(a, b, k))[1]
                 for k in range(1, 9) for a, b in [(A, g), (g, A)])
        label = ("swap " if perm else "     ") + ("flip1 " if f1 else "      ") + ("flip2" if f2 else "     ")
        print(f"  {label} {str(g.tolist()):56s} max |output diff| {same:.1e}  "
              f"children of A x it solving XOR: {ok}/16")


def part3():
    print()
    print("Part 3. Trap fitness: one pattern fully wrong, three exactly right")
    print(f"  sum of errors 1 -> fitness (4 - 1)^2 = {(4 - 1) ** 2}")
    print(f"  OR outputs (0,1,1,1): fitness {(4 - np.sum(np.abs(np.array([0, 1, 1, 1]) - Y))) ** 2:.0f}")


def part4():
    print()
    print("Part 4. Genomes per function for one hidden layer of n units: n! orderings x 2^n sign flips")
    for n in range(1, 6):
        print(f"  n = {n}: {math.factorial(n)} x {2 ** n} = {math.factorial(n) * 2 ** n}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # s(-z) = 1 - s(z), the identity behind the sign-flip symmetry.
    z = np.linspace(-3, 3, 601)
    assert np.max(np.abs(sig(-z) - (1 - sig(z)))) < 1e-12
    print("  s(-z) = 1 - s(z) on 601 points in [-3, 3]")

    # No single threshold unit computes XOR: the proof in the article, confirmed on a grid.
    grid = np.arange(-6.0, 6.0001, 0.25)
    w1, w2, b = np.meshgrid(grid, grid, grid, indexing="ij")
    on = [(w1 * x1 + w2 * x2 + b) > 0 for x1, x2 in X]
    solves = np.ones_like(w1, dtype=bool)
    for o, t in zip(on, Y):
        solves &= (o == (t == 1.0))
    assert not solves.any()
    print(f"  single unit on a grid of {w1.size} weight settings: none computes XOR")

    # The two children of the cut after gene 7 (article: B|A solves, A|B does not).
    B = permute(A)

    def out_sums(w):
        h1 = sig(w[0] * X[:, 0] + w[1] * X[:, 1] + w[2])
        h2 = sig(w[3] * X[:, 0] + w[4] * X[:, 1] + w[5])
        return w[6] * h1 + w[7] * h2 + w[8]

    ba, ab = one_point(B, A, 7), one_point(A, B, 7)
    assert ba.tolist() == [-3, -3, 5, 4, 4, -2, 6, 6, -8] and ab.tolist() == [4, 4, -2, -3, -3, 5, 4, 4, -8]
    s_ba, s_ab = out_sums(ba), out_sums(ab)
    print("  cut 7, B|A output sums", np.round(s_ba, 4).tolist(), "solves", evaluate(ba)[1])
    print("  cut 7, A|B output sums", np.round(s_ab, 4).tolist(), "solves", evaluate(ab)[1],
          "outputs", np.round(forward(ab), 4).tolist())
    assert evaluate(ba)[1] and not evaluate(ab)[1]
    assert np.allclose(s_ba, [-2, 4, 4, -2], atol=0.05)
    i01 = [tuple(x) for x in X.tolist()].index((0.0, 1.0))
    assert -0.01 < s_ab[i01] < 0 and 0.49 < forward(ab)[i01] < 0.5

    # Every viable child of A and B keeps both hidden units of one parent (genes 1-6).
    viable = [(k, n) for k in range(1, 9) for n, c in (("A|B", one_point(A, B, k)), ("B|A", one_point(B, A, k)))
              if evaluate(c)[1]]
    assert len(viable) == 5 and all(k >= 6 for k, _ in viable)
    print("  viable children of A and B:", viable)

    # Orbit check for three hidden units: a random 2-3-1 genome, all 3! orderings x 2^3 sign
    # flips. The 48 versions must be 48 different genomes with identical outputs.
    rng = np.random.default_rng(0)
    n = 3
    W, c, v, d = rng.uniform(-2, 2, (n, 2)), rng.uniform(-2, 2, n), rng.uniform(-2, 2, n), rng.uniform(-2, 2)
    pts = rng.uniform(-1, 2, (200, 2))

    def net(W, c, v, d):
        return sig(sig(pts @ W.T + c) @ v + d)

    base, seen, worst = net(W, c, v, d), set(), 0.0
    for order in itertools.permutations(range(n)):
        for flips in itertools.product((1.0, -1.0), repeat=n):
            f = np.array(flips)
            Wp, cp, vp = W[list(order)] * f[:, None], c[list(order)] * f, v[list(order)] * f
            dp = d + float(np.sum(v[list(order)][f < 0]))   # a flipped unit adds its old v to the bias
            worst = max(worst, float(np.max(np.abs(net(Wp, cp, vp, dp) - base))))
            seen.add(tuple(np.round(np.concatenate([Wp.ravel(), cp, vp, [dp]]), 12)))
    assert len(seen) == math.factorial(n) * 2 ** n == 48 and worst < 1e-12
    print(f"  2-3-1 orbit: {len(seen)} distinct genomes, max output difference {worst:.1e}")


if __name__ == "__main__":
    part1()
    part2()
    part3()
    part4()
    reference_pass()
