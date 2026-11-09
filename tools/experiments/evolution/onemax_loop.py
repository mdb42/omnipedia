"""The evolutionary algorithm loop on OneMax.

Part 1 prints a hand-traceable run: 8-bit strings, population of 4, binary
tournament parent selection, one-point crossover, bit-flip mutation at 1/8,
and (mu + lambda) survivor selection. Every random choice is printed.

Part 2 compares, over 30 seeded runs on 50-bit OneMax, the number of fitness
evaluations each method needs to reach the all-ones string:
  - pure random search (budget-limited),
  - the (1+1) EA (one parent, bit-flip mutation at 1/L, keep the child if not worse),
  - a population EA (mu = lambda = 20, tournament, one-point crossover,
    bit-flip mutation at 1/L, (mu + lambda) survivor selection),
  - a deterministic method that uses the problem's structure (flip each bit
    once, keep the flip if fitness rises).

Run:  python tools/experiments/evolution/onemax_loop.py
"""

import random
import statistics

# ---------------------------------------------------------------- utilities


def onemax(bits):
    return sum(bits)


def fmt(bits):
    return "".join(str(b) for b in bits)


def tournament(pop, fits, rng, k=2):
    idx = [rng.randrange(len(pop)) for _ in range(k)]
    best = max(idx, key=lambda i: fits[i])
    return best, idx


def one_point(a, b, rng):
    cut = rng.randint(1, len(a) - 1)
    return a[:cut] + b[cut:], b[:cut] + a[cut:], cut


def mutate(bits, p, rng):
    child = list(bits)
    flipped = []
    for i in range(len(child)):
        if rng.random() < p:
            child[i] = 1 - child[i]
            flipped.append(i + 1)  # 1-based positions for the article
    return child, flipped


# ---------------------------------------------------------- part 1: a trace


def trace(seed=4, L=8, mu=4, generations=6):
    rng = random.Random(seed)
    pop = [[rng.randint(0, 1) for _ in range(L)] for _ in range(mu)]
    fits = [onemax(x) for x in pop]
    names = ["A", "B", "C", "D"]
    print(f"Part 1: hand trace (seed {seed}, L={L}, mu=lambda={mu}, p_m=1/{L})")
    print("Generation 0")
    for n, x, f in zip(names, pop, fits):
        print(f"  {n}  {fmt(x)}  f={f}")
    for g in range(1, generations + 1):
        print(f"Generation {g}")
        children = []
        while len(children) < mu:
            i, pair1 = tournament(pop, fits, rng)
            j, pair2 = tournament(pop, fits, rng)
            c1, c2, cut = one_point(pop[i], pop[j], rng)
            m1, f1 = mutate(c1, 1 / L, rng)
            m2, f2 = mutate(c2, 1 / L, rng)
            print(f"  tournaments {pair1}->{i}  {pair2}->{j}  "
                  f"parents {fmt(pop[i])} x {fmt(pop[j])}  cut after bit {cut}")
            print(f"    children {fmt(c1)} {fmt(c2)}  "
                  f"mutated bits {f1} {f2}  ->  {fmt(m1)} (f={onemax(m1)}) "
                  f"{fmt(m2)} (f={onemax(m2)})")
            children += [m1, m2]
        pool = pop + children
        pool_f = [onemax(x) for x in pool]
        # (mu + lambda): keep the mu best; ties broken by position (parents first)
        order = sorted(range(len(pool)), key=lambda i: -pool_f[i])[:mu]
        pop = [pool[i] for i in order]
        fits = [pool_f[i] for i in order]
        print("  survivors " + "  ".join(f"{fmt(x)}({f})" for x, f in zip(pop, fits)),
              f" best={max(fits)} mean={statistics.mean(fits):.2f}")
        if max(fits) == L:
            print(f"  optimum reached in generation {g}, "
                  f"{mu + g * mu} evaluations")
            break
    print()


# ------------------------------------------------- part 2: 30 seeded runs


def random_search(L, rng, budget, hist=None):
    best = -1
    for e in range(1, budget + 1):
        f = onemax([rng.randint(0, 1) for _ in range(L)])
        best = max(best, f)
        if hist is not None:
            hist.append(best)
        if best == L:
            return e, best
    return None, best


def one_plus_one(L, rng, budget, hist=None):
    x = [rng.randint(0, 1) for _ in range(L)]
    fx = onemax(x)
    e = 1
    if hist is not None:
        hist.append(fx)
    while fx < L and e < budget:
        y, _ = mutate(x, 1 / L, rng)
        fy = onemax(y)
        e += 1
        if fy >= fx:
            x, fx = y, fy
        if hist is not None:
            hist.append(fx)
    return (e if fx == L else None), fx


def population_ea(L, rng, budget, mu=20, hist=None):
    pop = [[rng.randint(0, 1) for _ in range(L)] for _ in range(mu)]
    fits = [onemax(x) for x in pop]
    e = mu
    if hist is not None:  # best so far, recorded once per evaluation
        hist.extend(max(fits[:k + 1]) for k in range(mu))
    while max(fits) < L and e < budget:
        children = []
        while len(children) < mu:
            i, _ = tournament(pop, fits, rng)
            j, _ = tournament(pop, fits, rng)
            c1, c2, _ = one_point(pop[i], pop[j], rng)
            children.append(mutate(c1, 1 / L, rng)[0])
            children.append(mutate(c2, 1 / L, rng)[0])
        cf = [onemax(c) for c in children]
        e += mu
        if hist is not None:
            hist.extend(max(hist[-1], max(cf[:k + 1])) for k in range(mu))
        pool, pool_f = pop + children, fits + cf
        order = sorted(range(len(pool)), key=lambda i: -pool_f[i])[:mu]
        pop = [pool[i] for i in order]
        fits = [pool_f[i] for i in order]
    return (e if max(fits) == L else None), max(fits)


def bitwise(L, rng, budget, hist=None):
    x = [rng.randint(0, 1) for _ in range(L)]
    fx = onemax(x)
    e = 1
    if hist is not None:
        hist.append(fx)
    for i in range(L):
        x[i] = 1 - x[i]
        f = onemax(x)
        e += 1
        if f > fx:
            fx = f
        else:
            x[i] = 1 - x[i]
        if hist is not None:
            hist.append(fx)
    return (e if fx == L else None), fx


def quartiles(v):
    q = statistics.quantiles(v, n=4, method="inclusive")
    return q[0], statistics.median(v), q[2]


def compare(L=50, runs=30, budget=100_000):
    print(f"Part 2: evaluations to reach the optimum of {L}-bit OneMax, "
          f"{runs} seeded runs, budget {budget}")
    methods = [("random search", random_search), ("(1+1) EA", one_plus_one),
               ("population EA (mu=lambda=20)", population_ea),
               ("bit-by-bit (uses structure)", bitwise)]
    for name, fn in methods:
        evals, bests = [], []
        for s in range(runs):
            e, b = fn(L, random.Random(1000 + s), budget)
            bests.append(b)
            if e is not None:
                evals.append(e)
        line = f"  {name:30s} solved {len(evals):2d}/{runs}"
        if evals:
            q1, med, q3 = quartiles(evals)
            line += f"  evaluations median {med:.0f}  IQR {q1:.0f}-{q3:.0f}"
        else:
            q1, med, q3 = quartiles(bests)
            line += f"  best fitness median {med:.0f}  IQR {q1:.0f}-{q3:.0f}"
        print(line)


if __name__ == "__main__":
    trace()
    compare()
