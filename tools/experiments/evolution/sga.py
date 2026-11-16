"""The simple genetic algorithm (SGA): one generation by hand, a seeded run, and three weaknesses.

Article: simple-genetic-algorithm.

The SGA, as specified in the article (all randomness from one random.Random(seed)):
- population of N bit strings of length L (N even), bits drawn uniformly;
- every generation: evaluate f (maximized, f >= 0); build a mating pool of N strings by N
  independent roulette spins (r = U[0, 1) * sum f; pick the first string whose cumulative
  fitness exceeds r); pair pool[0] with pool[1], pool[2] with pool[3], and so on; each pair
  crosses with probability pc at a site k drawn uniformly from 1..L-1 (the tails after bit k
  are swapped), else both are copied; each bit of each child flips with probability pm; the
  N children replace the whole population;
- the elitist variant (Part 3 only) adds one rule: if the best child is worse than the best
  parent, the best parent replaces the worst child.

Part 1. Goldberg's (1989, ch. 1) example, f(x) = x^2 on 5-bit strings, one generation with
the selection outcomes and crossover sites fixed as in the article. Pure arithmetic.

Part 2. A seeded run on the same problem: N = 4, pc = 1.0, pm = 0.001, seed 1, until the
optimum 11111 appears or 20 generations pass. Then 30 seeds (0..29) for N = 4 and N = 20.

Part 3. OneMax (f = number of ones), L = 100, N = 50, pc = 0.6, 200 generations, 30 seeds
(0..29), for pm = 0.001 and pm = 0.01, with and without elitism, and with the fitness
translated by +100 (f' = ones + 100, which leaves every comparison between strings
unchanged). Reported: median [Q1, Q3] and maximum of the best string ever evaluated, the median [Q1, Q3] of the best
string in the final population, the number of runs in which the final population had
lost a string better than any it contains, and the median ratio of the best to the mean
fitness (as selection sees it, including the +100) in the final population, which is the
expected number of copies roulette selection gives the best string.

Run: python tools/experiments/evolution/sga.py
"""
import random

import numpy as np


def roulette(fits, rng):
    total = sum(fits)
    if total == 0:
        return rng.randrange(len(fits))
    r, c = rng.random() * total, 0.0
    for i, f in enumerate(fits):
        c += f
        if c > r:
            return i
    return len(fits) - 1


def sga(fitness, L, N, pc, pm, gens, seed, elitism=False, stop=None, trace=None):
    """Run the SGA; return (best ever, best in final population, history of (best, mean))."""
    rng = random.Random(seed)
    pop = [[rng.randint(0, 1) for _ in range(L)] for _ in range(N)]
    fits = [fitness(s) for s in pop]
    best_ever = max(fits)
    hist = [(max(fits), sum(fits) / N)]
    if trace:
        trace(0, pop, fits, None)
    for g in range(1, gens + 1):
        if stop is not None and best_ever >= stop:
            break
        picks = [roulette(fits, rng) for _ in range(N)]
        children, sites = [], []
        for j in range(0, N, 2):
            a, b = pop[picks[j]][:], pop[picks[j + 1]][:]
            if rng.random() < pc:
                k = rng.randint(1, L - 1)
                a, b = a[:k] + b[k:], b[:k] + a[k:]
                sites.append(k)
            else:
                sites.append(None)
            children += [a, b]
        for c in children:
            for i in range(L):
                if rng.random() < pm:
                    c[i] = 1 - c[i]
        cfits = [fitness(c) for c in children]
        if elitism and max(cfits) < max(fits):
            bi = max(range(N), key=lambda i: fits[i])
            wi = min(range(N), key=lambda i: cfits[i])
            children[wi], cfits[wi] = pop[bi][:], fits[bi]
        if trace:
            trace(g, children, cfits, (picks, sites))
        pop, fits = children, cfits
        best_ever = max(best_ever, max(fits))
        hist.append((max(fits), sum(fits) / N))
    return best_ever, max(fits), hist


def to_int(s):
    return int("".join(map(str, s)), 2)


def square(s):
    return to_int(s) ** 2


def part1():
    print("Part 1. One generation by hand, f(x) = x^2, 5 bits")
    pop = ["01101", "11000", "01000", "10011"]
    xs = [int(s, 2) for s in pop]
    fs = [x * x for x in xs]
    total = sum(fs)
    mean = total / len(fs)
    print(f"  sum f = {total}, mean = {mean}, max = {max(fs)}")
    for i, (s, x, f) in enumerate(zip(pop, xs, fs), 1):
        print(f"  {i}: {s} x = {x:>2} f = {f:>3}  p = f/sum = {f / total:.4f}  "
              f"expected copies N*p = {4 * f / total:.4f}")
    pool = [pop[0], pop[1], pop[1], pop[3]]       # spins select strings 1, 2, 2, 4
    pairs = [((0, 1), 4), ((2, 3), 2)]            # (pool positions), crossover site
    kids = []
    for (i, j), k in pairs:
        a, b = pool[i], pool[j]
        kids += [a[:k] + b[k:], b[:k] + a[k:]]
    kx = [int(s, 2) for s in kids]
    kf = [x * x for x in kx]
    for s, x, f in zip(kids, kx, kf):
        print(f"  child {s} x = {x:>2} f = {f:>3}")
    print(f"  next generation: sum f = {sum(kf)}, mean = {sum(kf) / 4}, max = {max(kf)}")
    print(f"  probability that pm = 0.001 flips no bit among 20: {(1 - 0.001) ** 20:.4f}")


def part2():
    print("\nPart 2. Seeded run, f(x) = x^2, 5 bits, N = 4, pc = 1.0, pm = 0.001, seed 1")

    def trace(g, pop, fits, ops):
        strs = " ".join(f"{''.join(map(str, s))}({f})" for s, f in zip(pop, fits))
        extra = ""
        if ops:
            picks, sites = ops
            extra = f"  pool {[p + 1 for p in picks]} sites {sites}"
        print(f"  gen {g:>2}: {strs}  mean {sum(fits) / len(fits):.1f}{extra}")

    sga(square, 5, 4, 1.0, 0.001, 20, 1, stop=961, trace=trace)
    for N in (4, 20):
        gens_needed, lost = [], 0
        for seed in range(30):
            _, _, hist = sga(square, 5, N, 1.0, 0.001, 50, seed, stop=961)
            if hist[-1][0] == 961:
                gens_needed.append(len(hist) - 1)
            else:
                lost += 1
        q1, med, q3 = np.percentile(gens_needed, [25, 50, 75]) if gens_needed else (0, 0, 0)
        print(f"  N = {N:>2}, 30 seeds, 50 generations max: optimum found in {30 - lost} runs; "
              f"generations needed median {med:g} [{q1:g}, {q3:g}]")
        # where the failures end up
        if lost:
            finals = []
            for seed in range(30):
                _, _, hist = sga(square, 5, N, 1.0, 0.001, 50, seed, stop=961)
                if hist[-1][0] != 961:
                    finals.append(hist[-1][0])
            print(f"    best f in the final population of the failed runs: {sorted(finals)}")


def part3():
    L, N, PC, GENS = 100, 50, 0.6, 200
    print(f"\nPart 3. OneMax, L = {L}, N = {N}, pc = {PC}, {GENS} generations, 30 seeds (0..29)")
    for pm in (0.001, 0.01):
        for shift in (0, 100):
            for elit in (False, True):
                fit = (lambda s: sum(s)) if shift == 0 else (lambda s: sum(s) + 100)
                ever, final, lost, ratio = [], [], 0, []
                for seed in range(30):
                    be, bf, hist = sga(fit, L, N, PC, pm, GENS, seed, elitism=elit)
                    ever.append(be - shift)
                    final.append(bf - shift)
                    lost += bf < be
                    ratio.append(hist[-1][0] / hist[-1][1])
                e = np.percentile(ever, [25, 50, 75])
                f = np.percentile(final, [25, 50, 75])
                print(f"  pm {pm:<5} f+{shift:<3} elitism {'yes' if elit else 'no ':<3}: "
                      f"best ever {e[1]:g} [{e[0]:g}, {e[2]:g}] (max {max(ever)}); final best {f[1]:g} "
                      f"[{f[0]:g}, {f[2]:g}]; runs that lost their best: {lost}; "
                      f"final max/mean of selected fitness, median {np.median(ratio):.3f}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    from math import comb
    # Copies of the best string 11000 (p = 576/1170) in four independent spins.
    p2 = 576 / 1170
    dist = [comb(4, c) * p2 ** c * (1 - p2) ** (4 - c) for c in range(5)]
    assert abs(sum(dist) - 1) < 1e-12
    assert round(dist[0], 3) == 0.066 and round((1 - p2) ** 4, 3) == 0.066
    assert max(range(5), key=lambda c: dist[c]) == 2          # two copies is the most likely count
    print(f"  best string, copies 0..4: {[round(d, 3) for d in dist]}; most likely count 2")
    # A given bit position flipped in at least one of four strings, pm = 0.001.
    assert round(1 - 0.999 ** 4, 3) == 0.004
    # A random population of 20 five-bit strings contains 11111.
    p = 1 - (31 / 32) ** 20
    assert round(p, 3) == 0.470
    print(f"  P(a random population of 20 contains 11111) = 1 - (31/32)^20 = {p:.4f}")
    # 1/L for L = 100 and 200 against Schaffer et al.'s range 0.005 to 0.01.
    assert 1 / 100 == 0.01 and 1 / 200 == 0.005
    # N = 4: runs out of 30 that reach 11111 within 50 generations (quoted in the opening).
    found = sum(sga(square, 5, 4, 1.0, 0.001, 50, seed, stop=961)[2][-1][0] == 961 for seed in range(30))
    assert found == 9
    print(f"  N = 4: optimum found in {found} of 30 runs")


if __name__ == "__main__":
    part1()
    part2()
    part3()
    reference_pass()
