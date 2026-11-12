"""A (1+1)-EA on easy, deceptive, and rugged fitness landscapes.

Article: fitness-landscapes.

The (1+1)-EA keeps one bitstring x, creates y by flipping each bit independently with
probability 1/n, and replaces x by y if f(y) >= f(x). Evaluations are counted including the
evaluation of the random starting point.

1. OneMax, f(x) = number of ones, for n = 25, 50, 100, 200, and n = 20 for the opening. Runs stop at the optimum. The
   median number of iterations is compared with e n ln n and with the expansion of Hwang,
   Panholzer, Rolin, Tsai and Chen (2018): e n ln n - 1.89254 n + (e/2) ln n + 0.59790.
2. Trap (Droste, Jansen and Wegener 2002, after Ackley 1987), n = 20:
   f(x) = |x| + (n + 1) [x = 0...0]. The optimum is all zeros; every other point is improved
   by adding ones, so the EA climbs to the local optimum 1...1. Budget 100,000 evaluations.
3. NK landscapes (Kauffman), N = 16, K = 0, 2, 4, 8, 15. Locus i interacts with loci
   i+1, ..., i+K (mod N); each of its 2^(K+1) contributions is uniform on [0, 1]; f is their
   mean. One landscape per K. The whole space (65,536 points) is enumerated to find the global
   optimum and count local optima under one-bit flips. Budget 20,000 evaluations.

Fitness-distance correlation (Jones and Forrest 1995) is computed exactly over the whole
space: the correlation between f(x) and the Hamming distance from x to the global optimum.
30 seeded runs per problem; we report median and interquartile range.
Run: python tools/experiments/evolution/landscapes.py
"""
import math
import numpy as np

RUNS = 30


def quartiles(xs):
    q1, med, q3 = np.percentile(xs, [25, 50, 75])
    return med, q1, q3


def one_plus_one(f, n, optimum_value, budget, seed, on_accept=None):
    """Return (evaluations used, reached optimum?, final point as int).

    on_accept, if given, is called with every point the EA holds (it uses no randomness)."""
    rng = np.random.default_rng(seed)
    weights = 1 << np.arange(n, dtype=object)
    x = int(np.dot(rng.integers(0, 2, n).astype(object), weights))
    fx, evals = f(x), 1
    if on_accept:
        on_accept(x)
    while fx < optimum_value and evals < budget:
        flips = np.flatnonzero(rng.random(n) < 1.0 / n)
        y = x
        for i in flips:
            y ^= 1 << int(i)
        fy = f(y)
        evals += 1
        if fy >= fx:
            x, fx = y, fy
            if on_accept:
                on_accept(x)
    return evals, fx >= optimum_value, x


def fdc_by_weight(n, f_of_weight, opt_weight):
    """Exact FDC for a function of the number of ones only, weighting each class by C(n, w)."""
    w = np.arange(n + 1)
    p = np.array([math.comb(n, k) for k in w], dtype=float) / 2.0 ** n
    fv = np.array([f_of_weight(k) for k in w], dtype=float)
    dv = np.abs(w - opt_weight).astype(float)
    mf, md = (p * fv).sum(), (p * dv).sum()
    cov = (p * (fv - mf) * (dv - md)).sum()
    return cov / math.sqrt((p * (fv - mf) ** 2).sum() * (p * (dv - md) ** 2).sum())


def onemax_section():
    print("OneMax: iterations to optimum (evaluations minus 1)")
    for n in (25, 50, 100, 200):
        its = [one_plus_one(lambda x: x.bit_count(), n, n, 10 ** 9, 1000 + r)[0] - 1
               for r in range(RUNS)]
        med, q1, q3 = quartiles(its)
        enl = math.e * n * math.log(n)
        hwang = enl - 1.89254 * n + math.e / 2 * math.log(n) + 0.59790
        se = np.std(its, ddof=1) / math.sqrt(RUNS)
        print(f"  n={n:3d}: median {med:7.0f}  IQR {q1:.0f} to {q3:.0f}  mean {np.mean(its):7.0f}"
              f" (SE {se:4.0f})  | e n ln n {enl:7.0f}  Hwang et al. {hwang:7.0f}"
              f"  (mean - Hwang)/SE {(np.mean(its) - hwang) / se:+.2f}")
    print(f"  FDC (n=100): {fdc_by_weight(100, lambda k: k, 100):+.3f}")
    # The article's opening example: 20-bit OneMax beside 20-bit Trap.
    n = 20
    its = [one_plus_one(lambda x: x.bit_count(), n, n, 10 ** 9, 1000 + r)[0] - 1
           for r in range(RUNS)]
    med, q1, q3 = quartiles(its)
    hwang = math.e * n * math.log(n) - 1.89254 * n + math.e / 2 * math.log(n) + 0.59790
    print(f"  n= 20 (opening example): median {med:.0f}  IQR {q1:.0f} to {q3:.0f}"
          f"  mean {np.mean(its):.1f}  | Hwang et al. expected {hwang:.1f}")


def trap_section():
    n, budget = 20, 100_000
    f = lambda x: x.bit_count() + (n + 1) * (x == 0)
    results = [one_plus_one(f, n, n + 1, budget, 2000 + r) for r in range(RUNS)]
    found = sum(ok for _, ok, _ in results)
    at_ones = sum(x == (1 << n) - 1 for _, _, x in results)
    print(f"\nTrap, n={n}, budget {budget:,}")
    print(f"  reached optimum 0...0: {found}/{RUNS}; ended at local optimum 1...1: {at_ones}/{RUNS}")
    print(f"  probability per iteration of jumping from 1...1 to 0...0: n^-n = {n ** -n:.2e}")
    print(f"  FDC: {fdc_by_weight(n, lambda k: k + (n + 1) * (k == 0), 0):+.3f}")


def nk_table(N, K, rng):
    contrib = rng.random((N, 2 ** (K + 1)))
    xs = np.arange(2 ** N)
    bits = (xs[:, None] >> np.arange(N)) & 1
    total = np.zeros(2 ** N)
    for i in range(N):
        idx = np.zeros(2 ** N, dtype=np.int64)
        for j in range(K + 1):
            idx |= bits[:, (i + j) % N] << j
        total += contrib[i, idx]
    return total / N, bits


def nk_section():
    N, budget = 16, 20_000
    print(f"\nNK landscapes, N={N}, budget {budget:,}; expected local optima for a random "
          f"landscape 2^N/(N+1) = {2 ** N / (N + 1):.0f}")
    for K in (0, 2, 4, 8, 15):
        table, bits = nk_table(N, K, np.random.default_rng(300 + K))
        best = int(np.argmax(table))
        is_local = np.ones(2 ** N, dtype=bool)
        for i in range(N):
            is_local &= table >= table[np.arange(2 ** N) ^ (1 << i)]
        dist = ((bits ^ ((best >> np.arange(N)) & 1)).sum(axis=1)).astype(float)
        fdc = np.corrcoef(table, dist)[0, 1]
        f = lambda x: table[x]
        res, escaped = [], 0
        for r in range(RUNS):
            held = set()
            out = one_plus_one(f, N, table[best], budget, 3000 + 100 * K + r, held.add)
            res.append(out)
            if out[1] and any(is_local[x] and x != best for x in held):
                escaped += 1
        hits = [e for e, ok, _ in res if ok]
        line = f"  K={K:2d}: local optima {int(is_local.sum()):5d}  FDC {fdc:+.3f}  found {len(hits):2d}/{RUNS}"
        if hits:
            med, q1, q3 = quartiles(hits)
            line += f"  evals when found: median {med:.0f}, IQR {q1:.0f} to {q3:.0f}"
            line += f"  successful runs that passed a local optimum: {escaped}/{len(hits)}"
        print(line)


if __name__ == "__main__":
    onemax_section()
    trap_section()
    nk_section()
