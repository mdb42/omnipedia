"""Shared TSP helpers for the local search experiments (hill_climbing.py, local_search.py).

Instances are TSPLIB files in data/ (EUC_2D: the distance between two cities is the Euclidean
distance rounded to the nearest integer, as TSPLIB specifies).

A tour is a permutation of 0..n-1. The 2-opt move (i, j), with 0 <= i < j <= n-1 and
(i, j) != (0, n-1), removes the edges (t[i], t[i+1]) and (t[j], t[j+1]) (indices mod n) and
reconnects the tour with (t[i], t[j]) and (t[i+1], t[j+1]) by reversing t[i+1..j]. There are
n(n-3)/2 such moves. Computing the length change of one move counts as one evaluation.
"""
import math
import os

import numpy as np

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
OPTIMA = {"kroA100": 21282}  # TSPLIB published optimal tour lengths


def load(name):
    coords, on = [], False
    with open(os.path.join(DATA, name + ".tsp")) as fh:
        for line in fh:
            line = line.strip()
            if line.startswith("NODE_COORD_SECTION"):
                on = True
            elif line == "EOF" or not line:
                on = False
            elif on:
                _, x, y = line.split()
                coords.append((float(x), float(y)))
    n = len(coords)
    D = np.array([[int(math.dist(coords[a], coords[b]) + 0.5) for b in range(n)]
                  for a in range(n)], dtype=np.int64)
    return D


def moves(n):
    """All 2-opt moves (i, j) in a fixed order: i ascending, then j ascending."""
    I, J = [], []
    for i in range(n - 1):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            I.append(i)
            J.append(j)
    return np.array(I), np.array(J)


def length(D, t):
    t = np.asarray(t)
    return int(D[t, np.roll(t, -1)].sum())


def all_deltas(D, t, I, J):
    """Length change of every 2-opt move, vectorized. Costs len(I) evaluations."""
    t = np.asarray(t)
    n = len(t)
    a, b = t[I], t[(I + 1) % n]
    c, d = t[J], t[(J + 1) % n]
    return D[a, c] + D[b, d] - D[a, b] - D[c, d]


def delta(D, t, i, j):
    n = len(t)
    a, b, c, d = t[i], t[(i + 1) % n], t[j], t[(j + 1) % n]
    return D[a][c] + D[b][d] - D[a][b] - D[c][d]


def apply(t, i, j):
    """Apply 2-opt move (i, j) in place to a Python list."""
    t[i + 1:j + 1] = t[i + 1:j + 1][::-1]


def quartiles(xs):
    q1, med, q3 = np.percentile(xs, [25, 50, 75])
    return med, q1, q3
