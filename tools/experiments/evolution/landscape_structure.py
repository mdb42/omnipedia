"""Structure of fitness landscapes: NK ruggedness swept over K, a deceptive trap drawn in full,
fitness-distance correlation for several functions, and neutral drift on a block function.

Article: fitness-landscapes. (The (1+1)-EA runs of the article's tables are in landscapes.py;
this script reuses its NK construction.)

1. NK landscapes, N = 16, K = 0..15, 30 random instances per K (seeds 7000 + 100 K + r).
   For each instance, the whole space of 65,536 points is enumerated: the number of local
   optima under one-bit flips, and the correlation of fitness between the two ends of each of
   the 16 * 2^16 / 2 edges of the hypercube (the one-step autocorrelation of a random walk,
   computed exactly over all steps rather than sampled). Theory for the second: a one-bit
   flip changes exactly the K + 1 contributions that read that bit, out of N, and the others
   are unchanged. If the changed ones took fresh independent values, rho(1) would be
   1 - (K + 1) / N. Within one instance a changed contribution moves to another entry of its
   own table of M = 2^(K+1) values, and two different entries of one table are negatively
   correlated, -1/(M - 1) in expectation, which gives rho(1) = 1 - (K + 1)/N * M/(M - 1). For K = N - 1 the expected number of local
   optima of an uncorrelated landscape is 2^N / (N + 1).
   Also the correlation at distance d along a random walk of 100,000 steps on one instance per
   K, against rho(1)^d.
2. Trap on n = 4 bits: every point, its fitness, and whether it is a local optimum.
3. Exact fitness-distance correlation (Hamming distance to the global optimum, all points)
   for OneMax, LeadingOnes, a block function, Trap (n = 16) and the NK instances of
   landscapes.py (seeds 300 + K).
4. Block function (n = 32, eight blocks of four bits; fitness = number of blocks that are all
   ones): 30 seeded runs of the (1+1)-EA; total iterations, and the fraction of accepted
   moves that were neutral (equal fitness, different string).
Run: python tools/experiments/evolution/landscape_structure.py
"""
import math

import numpy as np

from landscapes import nk_table

RUNS = 30


def local_optima(table, N):
    is_local = np.ones(2 ** N, dtype=bool)
    for i in range(N):
        is_local &= table >= table[np.arange(2 ** N) ^ (1 << i)]
    return is_local


def edge_correlation(table, N):
    xs = np.arange(2 ** N)
    a, b = [], []
    for i in range(N):
        lo = xs[(xs >> i) & 1 == 0]
        a.append(table[lo])
        b.append(table[lo | (1 << i)])
    a, b = np.concatenate(a), np.concatenate(b)
    # symmetric: each edge counted in both directions
    return np.corrcoef(np.concatenate([a, b]), np.concatenate([b, a]))[0, 1]


def walk_correlation(table, N, steps, dmax, rng):
    x, seq = int(rng.integers(0, 2 ** N)), np.empty(steps)
    flips = rng.integers(0, N, steps)
    for t in range(steps):
        seq[t] = table[x]
        x ^= 1 << int(flips[t])
    return [np.corrcoef(seq[:-d], seq[d:])[0, 1] for d in range(1, dmax + 1)]


def nk_sweep(N=16):
    rows = []
    for K in range(N):
        counts, rhos = [], []
        for r in range(RUNS):
            table, _ = nk_table(N, K, np.random.default_rng(7000 + 100 * K + r))
            counts.append(int(local_optima(table, N).sum()))
            rhos.append(edge_correlation(table, N))
        rows.append((K, np.percentile(counts, [50, 25, 75]), np.percentile(rhos, [50, 25, 75])))
    return rows


def walk_rows(N=16, Ks=(0, 2, 4, 8, 15), dmax=10):
    out = {}
    for K in Ks:
        table, _ = nk_table(N, K, np.random.default_rng(300 + K))
        out[K] = walk_correlation(table, N, 100_000, dmax, np.random.default_rng(40 + K))
    return out


def rho1(N, K):
    M = 2 ** (K + 1)
    return 1 - (K + 1) / N * M / (M - 1)


def fdc(values, dist):
    return np.corrcoef(values, dist)[0, 1]


def fdc_functions(n=16):
    xs = np.arange(2 ** n)
    bits = (xs[:, None] >> np.arange(n)) & 1          # bit i = locus i
    ones = bits.sum(1)
    lead = np.zeros(2 ** n, dtype=int)                  # LeadingOnes: ones before the first 0
    alive = np.ones(2 ** n, dtype=bool)
    for i in range(n):
        alive &= bits[:, i] == 1
        lead += alive
    blocks = sum((bits[:, 4 * j:4 * j + 4].sum(1) == 4).astype(int) for j in range(n // 4))
    trap = ones + (n + 1) * (ones == 0)
    funcs = {"OneMax": (ones, ones), "LeadingOnes": (lead, ones), "Blocks of 4": (blocks, ones),
             "Trap": (trap, n - ones)}
    out = {}
    for name, (f, ones_to_opt) in funcs.items():
        dist = n - ones_to_opt                           # distance to the optimum
        out[name] = fdc(f.astype(float), dist.astype(float))
    for K in (0, 2, 4, 8, 15):
        table, b = nk_table(16, K, np.random.default_rng(300 + K))
        best = int(np.argmax(table))
        dist = (b ^ ((best >> np.arange(16)) & 1)).sum(1)
        out[f"NK, K = {K}"] = fdc(table, dist.astype(float))
    return out


def blocks_run(seed, n=32, k=4, budget=10 ** 6, trace=False):
    rng = np.random.default_rng(seed)
    x = rng.integers(0, 2, n)
    f = lambda v: int((v.reshape(-1, k).sum(1) == k).sum())
    fx, it, neutral, accepted = f(x), 0, 0, 0
    hist = [(0, fx)] if trace else None
    while fx < n // k and it < budget:
        y = x ^ (rng.random(n) < 1 / n)
        it += 1
        fy = f(y)
        if fy >= fx:
            if (y != x).any():
                accepted += 1
                neutral += fy == fx
            if trace and fy > fx:
                hist.append((it, fy))
            x, fx = y, fy
    return it, neutral, accepted, hist


def trap4():
    n = 4
    rows = []
    for x in range(2 ** n):
        ones = bin(x).count("1")
        f = ones + (n + 1) * (x == 0)
        nb = [x ^ (1 << i) for i in range(n)]
        fn = [bin(y).count("1") + (n + 1) * (y == 0) for y in nb]
        rows.append((format(x, "04b"), f, all(f >= g for g in fn)))
    return rows


if __name__ == "__main__":
    N = 16
    print(f"1. NK, N={N}, 30 instances per K: local optima and one-step correlation "
          f"(median [IQR]); random-landscape count 2^N/(N+1) = {2 ** N / (N + 1):.1f}")
    for K, c, rho in nk_sweep(N):
        print(f"  K={K:2d}  local optima {c[0]:7.1f} [{c[1]:.0f}, {c[2]:.0f}]   rho(1) {rho[0]:.4f} "
              f"[{rho[1]:.4f}, {rho[2]:.4f}]  fresh values {1 - (K + 1) / N:.4f}  "
              f"within an instance {rho1(N, K):.4f}")
    print("  random-walk correlation at distance d = 1..5 (one instance per K) vs rho(1)^d")
    for K, r in walk_rows(N).items():
        th = [rho1(N, K) ** d for d in range(1, 11)]
        print(f"  K={K:2d}  " + " ".join(f"{v:.3f}" for v in r[:5]) + "  theory "
              + " ".join(f"{v:.3f}" for v in th[:5]))

    print("\n2. Trap on 4 bits (string, fitness, local optimum?)")
    for s, f, loc in trap4():
        print(f"  {s} {f} {'LOCAL OPT' if loc else ''}")

    print("\n3. Exact FDC, n = 16")
    for name, r in fdc_functions().items():
        print(f"  {name:12s} {r:+.3f}")

    print("\n4. Block function n=32, 8 blocks of 4, (1+1)-EA, 30 runs")
    res = [blocks_run(900 + r) for r in range(RUNS)]
    its = [r[0] for r in res]
    frac = [r[1] / r[2] for r in res]
    q = lambda v: "{:.0f} [{:.0f}, {:.0f}]".format(*np.percentile(v, [50, 25, 75]))
    print(f"  iterations to optimum {q(its)}; neutral share of accepted moves "
          "{:.3f} [{:.3f}, {:.3f}]".format(*np.percentile(frac, [50, 25, 75])))
    it, neu, acc, hist = blocks_run(900, trace=True)
    print(f"  run with seed 900: {it} iterations, {acc} accepted moves of which {neu} neutral; "
          f"improvements at {hist}")

    print('\n== Reference pass (Nov 2026)')
    from fractions import Fraction
    # Expected local optima of an uncorrelated landscape: 2^N/(N+1). By simulation, the chance that
    # the first of N+1 independent uniform values is the largest is 1/(N+1).
    assert round(2 ** 16 / 17) == 3855
    rng = np.random.default_rng(2026)
    draws = rng.random((400000, 17))
    share = float((draws.argmax(axis=1) == 0).mean())
    assert abs(share - 1 / 17) < 0.002, share
    print(f"  P(a point beats its 16 neighbors) = {share:.4f} (1/17 = {1 / 17:.4f})")
    # Entries of one table of M independent values, as deviations from the table mean:
    # Var(d_a) = sigma^2 (M-1)/M, cov(d_a, d_b) = -sigma^2/M, ratio -1/(M-1).
    for M in (2, 8, 32):
        t = rng.random((400000, M))
        d = t - t.mean(axis=1, keepdims=True)
        var, cov = float((d[:, 0] ** 2).mean()), float((d[:, 0] * d[:, 1]).mean())
        sigma2 = 1 / 12
        assert abs(var - sigma2 * (M - 1) / M) < 5e-4 and abs(cov + sigma2 / M) < 5e-4, (M, var, cov)
        assert abs(cov / var + 1 / (M - 1)) < 0.01, (M, cov / var)
        print(f"  M = {M:2d}: cov/var of two entries about their table mean = {cov / var:+.4f} "
              f"(-1/(M-1) = {-1 / (M - 1):+.4f})")
    # The algebra of the corrected formula, exactly, and the values quoted in the article.
    for K in range(16):
        M = 2 ** (K + 1)
        lhs = (Fraction(16 - K - 1) - Fraction(K + 1, M - 1)) / 16
        assert lhs == 1 - Fraction(K + 1, 16) * Fraction(M, M - 1)
        assert abs(float(lhs) - rho1(16, K)) < 1e-12
    assert [round(rho1(16, K), 3) for K in (0, 2, 8)] == [0.875, 0.786, 0.436]
    assert abs(rho1(16, 15)) < 2e-5 and round(2 ** 16 / (2 ** 16 - 1), 4) == 1.0
    assert rho1(16, 0) == 1 - 2 / 16
    # Example (the basin of 0000): steepest ascent on 4-bit Trap.
    def trap(x, n=4):
        return bin(x).count("1") + (n + 1) * (x == 0)
    ends = {}
    for x in range(16):
        cur = x
        while True:
            best = max((cur ^ (1 << i) for i in range(4)), key=trap)
            if trap(best) <= trap(cur):
                break
            cur = best
        ends[x] = cur
    to_zero = sorted(format(x, "04b") for x, e in ends.items() if e == 0)
    assert to_zero == ["0000", "0001", "0010", "0100", "1000"], to_zero
    assert all(e == 15 for x, e in ends.items() if bin(x).count("1") >= 2)
    assert 20 + 1 == 21 and abs(21 / 2 ** 20 - 2e-5) < 1e-7
    print(f"  4-bit Trap, steepest ascent: strings ending at 0000: {to_zero}")
    # Example (strict improvements only): probability of flipping k given bits at rate 1/32.
    assert 32 ** 2 == 1024 and 32 ** 3 == 32768
    # The OneMax bound: (1 - 1/n)^(n-1) >= 1/e and ln n < H_n <= ln n + 1.
    H = 0.0
    for n in range(1, 2001):
        H += 1 / n
        if n > 1:
            assert (1 - 1 / n) ** (n - 1) >= 1 / math.e
            assert math.log(n) < H <= math.log(n) + 1
    for n in (25, 50, 100, 200):
        Hn = sum(1 / i for i in range(1, n + 1))
        assert math.e * n * math.log(n) < math.e * n * Hn <= math.e * n * math.log(n) + math.e * n
    print("  all reference-pass assertions hold")
