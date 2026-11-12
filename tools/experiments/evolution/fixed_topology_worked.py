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


if __name__ == "__main__":
    part1()
    part2()
    part3()
    part4()
