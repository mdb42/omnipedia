"""Genetic drift in a small evolutionary-algorithm population.

Article: natural-selection-for-computer-scientists.

A population of N = 50 bitstrings of length L = 20, initialized uniformly at random.
Each generation draws N parents with replacement and copies them; there is no mutation.

1. Neutral, no crossover: every individual has the same fitness, so fitness-proportional
   selection is uniform sampling (a haploid Wright-Fisher model). We record the generation at
   which every individual descends from a single founder, and the generation at which every
   locus is fixed. Theory for the first: 2N(1 - 1/N) = 98 generations on average
   (Wright-Fisher coalescent theory).
2. Neutral, uniform crossover: each child takes each bit from one of two random parents.
   Loci now drift almost independently. We record when the population becomes uniform.
3. OneMax (fitness = number of ones) on longer strings, L3 = 100, with uniform crossover and
   still no mutation, under two parent-selection schemes: fitness-proportional (roulette wheel)
   and binary tournament. Once the population is uniform nothing can change, so we record how
   many of the 100 loci ended fixed at the wrong allele (0).

30 seeded runs per condition; we report median and interquartile range.
Run: python tools/experiments/evolution/neutral_drift.py
"""
import numpy as np

N, L, L3, RUNS = 50, 20, 100, 30


def quartiles(xs):
    q1, med, q3 = np.percentile(xs, [25, 50, 75])
    return f"median {med:g}, IQR {q1:g} to {q3:g}, min {min(xs)}, max {max(xs)}"


def neutral_no_crossover(seed):
    rng = np.random.default_rng(seed)
    pop = rng.integers(0, 2, size=(N, L))
    founder = np.arange(N)
    gen, t_founder, t_fixed = 0, None, None
    while t_founder is None or t_fixed is None:
        gen += 1
        idx = rng.integers(0, N, size=N)
        pop, founder = pop[idx], founder[idx]
        if t_founder is None and np.all(founder == founder[0]):
            t_founder = gen
        if t_fixed is None and np.all(pop == pop[0]):
            t_fixed = gen
    return t_founder, t_fixed


def neutral_crossover(seed):
    rng = np.random.default_rng(seed)
    pop = rng.integers(0, 2, size=(N, L))
    gen = 0
    while not np.all(pop == pop[0]):
        gen += 1
        a, b = rng.integers(0, N, size=N), rng.integers(0, N, size=N)
        mask = rng.integers(0, 2, size=(N, L)).astype(bool)
        pop = np.where(mask, pop[a], pop[b])
    return gen


def onemax(seed, scheme):
    rng = np.random.default_rng(seed)
    pop = rng.integers(0, 2, size=(N, L3))
    gen = 0
    while not np.all(pop == pop[0]):
        gen += 1
        fit = pop.sum(axis=1)

        def pick():
            if scheme == "proportional":
                return rng.choice(N, size=N, p=fit / fit.sum())
            i, j = rng.integers(0, N, size=N), rng.integers(0, N, size=N)
            # binary tournament, ties broken at random
            better_i = (fit[i] > fit[j]) | ((fit[i] == fit[j]) & (rng.random(N) < 0.5))
            return np.where(better_i, i, j)

        a, b = pick(), pick()
        mask = rng.integers(0, 2, size=(N, L3)).astype(bool)
        pop = np.where(mask, pop[a], pop[b])
    return gen, int(L3 - pop[0].sum())


if __name__ == "__main__":
    seeds = range(RUNS)
    r1 = [neutral_no_crossover(s) for s in seeds]
    print(f"N={N}, L={L}, {RUNS} runs")
    print("1. neutral, no crossover")
    print("   generations to a single founder lineage:", quartiles([a for a, _ in r1]),
          f"(theory mean {2 * N * (1 - 1 / N):g}; observed mean {np.mean([a for a, _ in r1]):.1f})")
    print("   generations to all loci fixed:          ", quartiles([b for _, b in r1]))
    print("   (the same: without crossover the population is uniform only once one founder's")
    print("    lineage remains, since the random founders are distinct strings)")
    r2 = [neutral_crossover(s) for s in seeds]
    print("2. neutral, uniform crossover")
    print("   generations to all loci fixed:          ", quartiles(r2))
    for scheme in ("proportional", "tournament"):
        r3 = [onemax(s, scheme) for s in seeds]
        wrong = [w for _, w in r3]
        print(f"3. OneMax, L={L3}, {scheme} selection, uniform crossover, no mutation")
        print("   generations to a uniform population:    ", quartiles([g for g, _ in r3]))
        print(f"   loci fixed at the wrong allele (of {L3}):", quartiles(wrong))
        print(f"   runs reaching the optimum: {sum(w == 0 for w in wrong)} of {RUNS}")

    print('\n== Reference pass (Nov 2026)')
    from fractions import Fraction
    from math import comb
    # Coalescent mean: with k lines of ancestry a pair merges with probability about C(k,2)/N per
    # generation, so the wait is N/C(k,2) = 2N(1/(k-1) - 1/k); the sum over k = N..2 telescopes.
    for k in range(2, N + 1):
        assert Fraction(N, comb(k, 2)) == 2 * N * (Fraction(1, k - 1) - Fraction(1, k))
    total = sum(Fraction(N, comb(k, 2)) for k in range(2, N + 1))
    assert total == 2 * N * (1 - Fraction(1, N)) == 98
    print(f"  sum of N/C(k,2) for k = 2..{N}: {total} generations")
    # Neutral fixation probability equals the starting frequency (the symmetry argument): the exact
    # Wright-Fisher chain for a small population, solved by iterating the absorption probabilities.
    n = 8
    T = np.array([[comb(n, j) * (i / n) ** j * (1 - i / n) ** (n - j) for j in range(n + 1)]
                  for i in range(n + 1)])
    u = np.arange(n + 1) / n
    assert np.allclose(T @ u, u)                       # u(i) = i/n is unchanged by one generation
    P = np.linalg.matrix_power(T, 4000)
    assert np.allclose(P[:, 1:n], 0, atol=1e-12)        # every start ends at frequency 0 or 1
    assert np.allclose(P[:, n], u, atol=1e-9)           # and is fixed with probability i/n
    print(f"  exact neutral Wright-Fisher chain, N = {n}: fixation probabilities {np.round(P[:, n], 4).tolist()}")

    print('\n== Review (Nov 2026)')
    # The exact mean time to a single founder lineage, without neglecting simultaneous mergers.
    # k lines of ancestry pick parents among N; they have j distinct parents with probability
    # S(k, j) N (N-1) ... (N-j+1) / N^k, S the Stirling numbers of the second kind (exact fractions).
    S2 = [[Fraction(0)] * (N + 1) for _ in range(N + 1)]
    S2[0][0] = Fraction(1)
    for k in range(1, N + 1):
        for j in range(1, k + 1):
            S2[k][j] = j * S2[k - 1][j] + S2[k - 1][j - 1]

    def falling(j):
        out = Fraction(1)
        for i in range(j):
            out *= N - i
        return out

    step = {k: [S2[k][j] * falling(j) / Fraction(N) ** k for j in range(k + 1)] for k in range(1, N + 1)}
    for k in step:
        assert sum(step[k]) == 1
    m1, m2 = {1: Fraction(0)}, {1: Fraction(0)}          # first and second moments of the time from k lines
    for k in range(2, N + 1):
        stay = step[k][k]
        a = sum(step[k][j] * m1[j] for j in range(1, k))
        m1[k] = (1 + a) / (1 - stay)
        b = sum(step[k][j] * (m2[j] + 2 * m1[j] + 1) for j in range(1, k))
        m2[k] = (b + stay * (2 * m1[k] + 1)) / (1 - stay)
    exact_mean = m1[N]
    exact_sd = float(m2[N] - m1[N] ** 2) ** 0.5
    obs = float(np.mean([a for a, _ in r1]))
    se = exact_sd / RUNS ** 0.5
    print(f"  exact mean {float(exact_mean):.2f} generations (approximation {float(total):.0f}); "
          f"standard deviation {exact_sd:.1f}; standard error of a {RUNS}-run mean {se:.1f}; "
          f"observed mean {obs:.1f} is {(obs - float(exact_mean)) / se:.1f} standard errors above")
    assert round(float(exact_mean), 2) == 96.97 and round(exact_sd, 1) == 53.2 and round(se) == 10
    assert round(float(total) - float(exact_mean)) == 1
    # the pairwise approximation is not a probability for many lines: C(50, 2)/50 = 24.5 > 1
    assert Fraction(comb(N, 2), N) == Fraction(49, 2)
    # with two lines the exact chain and the approximation agree: a wait of exactly N generations
    assert m1[2] == N
    assert abs(obs - float(exact_mean)) < 2 * se
    print("  all reference-pass assertions hold")
