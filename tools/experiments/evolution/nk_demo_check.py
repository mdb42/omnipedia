"""Python port of the NK landscape demo (app/static/wiki/demos/nk-landscape.js).

Article: fitness-landscapes.

Builds the same landscapes as the demo (mulberry32 generator; for locus i, the 2^(K+1)
contributions are drawn in order; locus i reads loci i, i+1, ..., i+K around a ring, with
locus j stored as bit j of the integer) and prints, for N = 10, landscape 1 and every K:
local optima, FDC, exact one-step correlation over all edges, its formula, and the share of
starting points from which steepest ascent (ties to the lowest bit) reaches the global optimum.
Run: python tools/experiments/evolution/nk_demo_check.py
"""
import numpy as np

MASK = 0xFFFFFFFF


def imul(a, b):
    return ((a & MASK) * (b & MASK)) & MASK


def mulberry32(a):
    state = [a & MASK]

    def rnd():
        state[0] = (state[0] + 0x6D2B79F5) & MASK
        a = state[0]
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & MASK) ^ t
        return ((t ^ (t >> 14)) & MASK) / 4294967296
    return rnd


def make_nk(N, K, seed):
    rnd = mulberry32(seed)
    M = 1 << (K + 1)
    contrib = [[rnd() for _ in range(M)] for _ in range(N)]
    f = np.empty(1 << N)
    for x in range(1 << N):
        tot = 0.0
        for i in range(N):
            idx = 0
            for j in range(K + 1):
                idx |= ((x >> ((i + j) % N)) & 1) << j
            tot += contrib[i][idx]
        f[x] = tot / N
    return f


def climb(f, N, x):
    while True:
        nb, fb = -1, f[x]
        for i in range(N):
            y = x ^ (1 << i)
            if f[y] > fb:
                fb, nb = f[y], y
        if nb < 0:
            return x
        x = nb


def analyse(f, N):
    size = len(f)
    best = int(np.argmax(f))
    local = sum(all(f[x] >= f[x ^ (1 << i)] for i in range(N)) for x in range(size))
    dist = np.array([bin(x ^ best).count("1") for x in range(size)], dtype=float)
    fdc = np.corrcoef(f, dist)[0, 1]
    a = np.repeat(f, N)
    b = np.array([f[x ^ (1 << i)] for x in range(size) for i in range(N)])
    rho = np.corrcoef(a, b)[0, 1]
    reach = sum(climb(f, N, x) == best for x in range(size)) / size
    return local, fdc, rho, reach


if __name__ == "__main__":
    N, seed = 10, 1
    print(f"N = {N}, landscape {seed}")
    for K in range(N):
        f = make_nk(N, K, seed)
        local, fdc, rho, reach = analyse(f, N)
        M = 2 ** (K + 1)
        print(f"  K={K}: local optima {local:4d}  FDC {fdc:+.3f}  rho(1) {rho:.3f} "
              f"(formula {1 - (K + 1) / N * M / (M - 1):.3f})  steepest ascent reaches optimum "
              f"{100 * reach:.1f}%")
