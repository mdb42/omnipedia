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
    def trap_ends(n):
        trap = lambda x: bin(x).count("1") + (n + 1) * (x == 0)
        ends = {}
        for x in range(2 ** n):
            cur = x
            while True:
                best = max((cur ^ (1 << i) for i in range(n)), key=trap)
                if trap(best) <= trap(cur):
                    break
                cur = best
            ends[x] = cur
        return ends
    ends = trap_ends(4)
    to_zero = sorted(format(x, "04b") for x, e in ends.items() if e == 0)
    assert to_zero == ["0000", "0001", "0010", "0100", "1000"], to_zero
    assert all(e == 15 for x, e in ends.items() if bin(x).count("1") >= 2)
    print(f"  4-bit Trap, steepest ascent: strings ending at 0000: {to_zero}")
    # The basin of the optimum has n + 1 points for every n tried, which gives 21 of 2^20 for n = 20.
    for n in range(3, 13):
        assert sum(e == 0 for e in trap_ends(n).values()) == n + 1, n
    assert f"{(20 + 1) / 2 ** 20:.1e}" == "2.0e-05"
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

    print('\n== Review (Nov 2026)')
    # The size of the finite-table correction (K+1)/(N(M-1)) for N = 16.
    corr = {K: (K + 1) / (16 * (2 ** (K + 1) - 1)) for K in range(16)}
    for K in range(16):
        assert abs((1 - (K + 1) / 16) - rho1(16, K) - corr[K]) < 1e-12
    assert round(corr[4], 3) == 0.010 and round(corr[8], 3) == 0.001
    assert corr[11] > 1e-4 and all(corr[K] < 1e-4 for K in range(12, 16))
    # At K = 4 the correction decides the comparison with the measured walk (0.675 at distance 1).
    walk4 = walk_rows(16)[4][0]
    assert round(walk4, 3) == 0.675
    assert abs(walk4 - rho1(16, 4)) < 0.005 < abs(walk4 - (1 - 5 / 16))
    print(f"  correction: K=4 {corr[4]:.4f}, K=8 {corr[8]:.4f}, K=11 {corr[11]:.6f}, K=12 {corr[12]:.6f}; "
          f"walk at K=4: {walk4:.3f} against corrected {rho1(16, 4):.3f} and uncorrected {1 - 5 / 16:.3f}")

    # Example (strict improvements only): the block function with ties rejected.
    # Each iteration is an independent mutation of the current string, so the mutations can be drawn
    # in chunks and the first improving one taken; iterations are counted up to and including it.
    def blocks_run_strict(seed, cap, n=32, k=4, chunk=50000):
        rng = np.random.default_rng(seed)
        x = rng.integers(0, 2, n).astype(bool)
        start_zero_blocks = int((x.reshape(-1, k).sum(1) == 0).sum())
        fx, it = int((x.reshape(-1, k).sum(1) == k).sum()), 0
        while fx < n // k and it < cap:
            m = min(chunk, cap - it)
            Y = x ^ (rng.random((m, n)) < 1 / n)
            fy = (Y.reshape(m, -1, k).sum(2) == k).sum(1)
            better = np.flatnonzero(fy > fx)
            if len(better):
                it += int(better[0]) + 1
                x, fx = Y[better[0]], int(fy[better[0]])
            else:
                it += m
        return it, fx == n // k, start_zero_blocks

    CAP = 10 ** 7
    strict = [blocks_run_strict(900 + r, CAP) for r in range(RUNS)]
    s_it = np.array([r[0] for r in strict])
    solved = sum(r[1] for r in strict)
    q1, med, q3 = np.percentile(s_it, [25, 50, 75])
    with_zero = [r for r in strict if r[2] > 0]
    without = [r for r in strict if r[2] == 0]
    neutral_med = float(np.median(its))
    print(f"  strict acceptance, {RUNS} runs (seeds 900 to {900 + RUNS - 1}), cap {CAP:,} iterations: "
          f"solved {solved}/{RUNS}; iterations median {med:,.0f} [{q1:,.0f}, {q3:,.0f}] "
          f"(unsolved runs counted at the cap); min {s_it.min():,}, max {s_it.max():,}")
    print(f"  runs starting with a block of four zeros: {len(with_zero)} "
          f"(median {np.median([r[0] for r in with_zero]):,.0f}, solved {sum(r[1] for r in with_zero)}); "
          f"without: {len(without)} (median {np.median([r[0] for r in without]):,.0f}, "
          f"solved {sum(r[1] for r in without)})")
    print(f"  ratio of medians, strict to neutral-accepting: {med / neutral_med:,.0f}; "
          f"P(a random start has a block of four zeros) = {1 - (15 / 16) ** 8:.3f}; "
          f"32^-4 = {32.0 ** -4:.2e}")
    assert neutral_med == 602 and med > 100 * neutral_med
    assert s_it.min() > np.max(its)                  # the fastest strict run is slower than the slowest neutral one
    assert solved == RUNS and int(med) == 634534 and (int(q1), int(q3)) == (115442, 3061148)
    assert (int(s_it.min()), int(s_it.max())) == (3999, 6073519)
    assert len(with_zero) == 20 and int(np.median([r[0] for r in with_zero])) == 1601179
    assert int(np.median([r[0] for r in without])) == 143054 and round(med / neutral_med) == 1054
    assert round(1 - (15 / 16) ** 8, 2) == 0.40 and f"{32.0 ** -4:.1e}" == "9.5e-07"
    # probability of flipping k given bits: (1/n)^k for n = 32
    assert [Fraction(1, 32) ** k for k in (1, 2, 3, 4)] == [Fraction(1, d) for d in (32, 1024, 32768, 1048576)]
    print("  all reference-pass assertions hold")
