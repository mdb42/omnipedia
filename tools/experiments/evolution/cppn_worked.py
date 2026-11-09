"""Worked queries for the article cppns-and-hyperneat, using cppn_patterns.py (same directory).

Part 1. The first hand-built CPPN, sigmoid(3 gauss(2.5 x) + 2 y - 1), queried node by node at
three points: (0.5, 0.5), its mirror image (-0.5, 0.5), and the centre (0, 0).

Part 2. The connective CPPN w(x1, x2) = 1.4 gauss(2.5 (x1 - x2)) - 0.4 queried for three
connections into the output at x2 = 0, with the HyperNEAT threshold (0.2) and rescaling to a
maximum weight of 3: raw value, whether it is expressed, and the expressed weight.

Run: python tools/experiments/evolution/cppn_worked.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cppn_patterns import connective_cppn, express, gauss, sigmoid  # noqa: E402


def part1():
    print("Part 1. sigmoid(3 gauss(2.5 x) + 2 y - 1), node by node")
    for x, y in [(0.5, 0.5), (-0.5, 0.5), (0.0, 0.0)]:
        g = gauss(2.5 * x)
        z = 3 * g + 2 * y - 1
        print(f"  (x, y) = ({x:4.1f}, {y:4.1f}): 2.5x = {2.5 * x:5.2f}, gauss = {g:.4f}, "
              f"sum 3g + 2y - 1 = {z:.4f}, output = {sigmoid(z):.4f}")


def part2():
    print()
    print("Part 2. Connective CPPN, connections into the output at x2 = 0")
    for x1 in (0.0, -0.5, -1.0):
        raw = float(connective_cppn(x1, 0.0))
        w = float(express(np.array(raw)))
        print(f"  x1 = {x1:4.1f}: x1 - x2 = {x1:4.1f}, gauss(2.5 (x1 - x2)) = {gauss(2.5 * x1):.4f}, "
              f"raw = {raw:.4f}, expressed: {abs(raw) > 0.2}, weight = {w:.4f}")


if __name__ == "__main__":
    part1()
    part2()
