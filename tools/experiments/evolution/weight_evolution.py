"""Evolving the weights of a fixed 2-2-1 network on XOR, and the competing conventions problem.

Article: fixed-topology-neuroevolution.

Network. Two inputs x1, x2, two hidden units, one output, every unit with a bias. Every unit
uses the steepened sigmoid s(z) = 1 / (1 + exp(-4.9 z)) of Stanley and Miikkulainen (2002), so
the task matches the NEAT experiment in neat.py. The genome is a vector of 9 real numbers,
grouped by hidden unit:
    [a1, b1, c1,  a2, b2, c2,  v1, v2, d]
    h1 = s(a1 x1 + b1 x2 + c1),  h2 = s(a2 x1 + b2 x2 + c2),  y = s(v1 h1 + v2 h2 + d).
Fitness is NEAT's XOR fitness, (4 - sum |y - target|)^2, maximum 16. A network solves XOR when
every output is on the correct side of 0.5.

Genetic algorithm (all randomness from numpy.random.default_rng(seed)):
    population 150; initial weights uniform in [-2, 2];
    generational replacement with elitism: the best genome is copied unchanged, and the other
    149 are children;
    each child: two parents by binary tournament (two genomes drawn uniformly with replacement,
    the fitter wins, ties to the first drawn); with probability 0.75 one-point crossover at a
    cut k drawn uniformly from 1..8 (the child takes genes 0..k-1 from the first parent and
    k..8 from the second), else a copy of the first parent; then each gene independently, with
    probability 0.2, gets Gaussian noise with standard deviation 0.5 added;
    a run stops at the first genome that solves XOR (evaluations are counted up to and
    including it) or after 300 generations (45,000 evaluations); for a failed run the fitness
    and outputs of the best genome of its last generation are reported.
Variants: the GA above ("crossover"), and the same GA with crossover probability 0
("mutation only"). 30 seeds each (0..29).

Part 2, competing conventions:
    (a) A hand-built solution A (h1 acts as OR, h2 as NAND, y as AND of the two) and its
        permuted copy B (hidden units swapped). Both compute the same outputs. Every one-point child of
        A x B (cuts 1..8, both children) is evaluated.
    (b) For every pair of distinct solutions evolved by the crossover GA, all 16 one-point
        children (cuts 1..8, both orders) are evaluated twice: with the second parent as
        evolved, and with its hidden units first put in the order that best matches the first
        parent (the permutation with the smaller sum of squared differences of the hidden
        units' incoming weights, biases and outgoing weights). Reported: the share of children
        that solve XOR in each case.
    (c) For every evolved solution W, all 16 one-point children of W and its own permuted copy.
Part 3, random search baseline: draw genomes uniformly from [-2, 2]^9 (the GA's initial
distribution) until one solves XOR; 30 seeds, cap 45,000 draws. Also reported: the number of GA
runs whose initial population already contained a solution.

Run: python tools/experiments/evolution/weight_evolution.py
"""
import itertools

import numpy as np

X = np.array([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]])
Y = np.array([0.0, 1.0, 1.0, 0.0])
SLOPE = 4.9
N_GENES = 9


def sig(z):
    return 1.0 / (1.0 + np.exp(-SLOPE * z))


def forward(w):
    h1 = sig(w[0] * X[:, 0] + w[1] * X[:, 1] + w[2])
    h2 = sig(w[3] * X[:, 0] + w[4] * X[:, 1] + w[5])
    return sig(w[6] * h1 + w[7] * h2 + w[8])


def evaluate(w):
    y = forward(w)
    fit = (4.0 - float(np.sum(np.abs(y - Y)))) ** 2
    return fit, bool(np.all((y >= 0.5) == (Y == 1.0)))


def permute(w):
    """Swap the two hidden units: same function, different genome."""
    return np.array([w[3], w[4], w[5], w[0], w[1], w[2], w[7], w[6], w[8]])


def one_point(p, q, k):
    return np.concatenate([p[:k], q[k:]])


def run_ga(seed, p_cross, pop_size=150, max_gen=300, p_mut=0.2, sigma=0.5):
    rng = np.random.default_rng(seed)
    pop = rng.uniform(-2.0, 2.0, size=(pop_size, N_GENES))
    evals = 0
    for gen in range(1, max_gen + 1):
        fits = np.empty(pop_size)
        for i in range(pop_size):
            fits[i], solved = evaluate(pop[i])
            evals += 1
            if solved:
                return True, gen, evals, pop[i].copy()
        if gen == max_gen:
            return False, gen, evals, pop[int(np.argmax(fits))].copy()
        new = [pop[int(np.argmax(fits))].copy()]
        while len(new) < pop_size:
            parents = []
            for _ in range(2):
                a, b = rng.integers(pop_size), rng.integers(pop_size)
                parents.append(pop[a] if fits[a] >= fits[b] else pop[b])
            if rng.random() < p_cross:
                child = one_point(parents[0], parents[1], int(rng.integers(1, N_GENES)))
            else:
                child = parents[0].copy()
            mask = rng.random(N_GENES) < p_mut
            child = child + mask * rng.normal(0.0, sigma, N_GENES)
            new.append(child)
        pop = np.array(new)


def quartiles(a):
    q1, med, q3 = np.percentile(a, [25, 50, 75])
    return f"{med:,.0f} [{q1:,.0f}, {q3:,.0f}]"


def random_search(seed, cap=45000):
    rng = np.random.default_rng(seed)
    for n in range(1, cap + 1):
        if evaluate(rng.uniform(-2.0, 2.0, N_GENES))[1]:
            return n
    return None


def part1():
    print("Part 1. Fixed 2-2-1 network on XOR, simple GA, 30 seeds, cap 300 generations")
    results = {}
    for name, pc in [("crossover", 0.75), ("mutation only", 0.0)]:
        runs = [run_ga(s, pc) for s in range(30)]
        ok = [r for r in runs if r[0]]
        evs = [r[2] for r in ok]
        gens = [r[1] for r in ok]
        print(f"  {name:14s} solved {len(ok)}/30; evaluations median [Q1, Q3] "
              f"{quartiles(evs)}; generations {quartiles(gens)}; "
              f"solved in generation 1: {sum(1 for g in gens if g == 1)}")
        for r in runs:
            if not r[0]:
                print(f"  {'':14s} failed run, best of last generation: fitness "
                      f"{evaluate(r[3])[0]:.4f}, outputs {np.round(forward(r[3]), 3).tolist()}")
        results[name] = runs
    return results


def part2(results):
    print()
    print("Part 2a. Competing conventions: a hand-built solution and its permutation")
    A = np.array([4.0, 4.0, -2.0, -3.0, -3.0, 5.0, 4.0, 6.0, -8.0])
    B = permute(A)
    print("  A =", A.tolist())
    print("  B =", B.tolist())
    print("  outputs A:", np.round(forward(A), 4).tolist(), " B:", np.round(forward(B), 4).tolist())
    print("  cut  child (A head + B tail)                         outputs                 fitness solved")
    n_ok = 0
    for k in range(1, N_GENES):
        for name, c in [("A|B", one_point(A, B, k)), ("B|A", one_point(B, A, k))]:
            f, s = evaluate(c)
            n_ok += s
            print(f"  {k}  {name}  {str(c.tolist()):44s} {str(np.round(forward(c), 3).tolist()):26s} "
                  f"{f:6.2f}  {s}")
    print(f"  children that solve XOR: {n_ok}/16")

    print()
    print("Part 2b. Crossing independently evolved solutions, as evolved and after alignment")
    sols = [r[3] for r in results["crossover"] if r[0]]
    raw_ok = aligned_ok = total = 0
    swapped = 0
    for i, j in itertools.combinations(range(len(sols)), 2):
        p, q = sols[i], sols[j]
        qp = permute(q)
        if np.sum((qp - p) ** 2) < np.sum((q - p) ** 2):
            aligned = qp
            swapped += 1
        else:
            aligned = q
        for k in range(1, N_GENES):
            for a, b in [(p, q), (q, p)]:
                raw_ok += evaluate(one_point(a, b, k))[1]
            for a, b in [(p, aligned), (aligned, p)]:
                aligned_ok += evaluate(one_point(a, b, k))[1]
            total += 2
    pairs = len(sols) * (len(sols) - 1) // 2
    print(f"  {len(sols)} solutions, {pairs} pairs, {total} children per condition")
    print(f"  pairs whose hidden units were swapped by alignment: {swapped}/{pairs}")
    print(f"  children solving XOR, as evolved:   {raw_ok}/{total} ({100 * raw_ok / total:.1f}%)")
    print(f"  children solving XOR, after aligning: {aligned_ok}/{total} "
          f"({100 * aligned_ok / total:.1f}%)")

    print()
    print("Part 2c. Each evolved solution crossed with its own permuted copy")
    self_ok = n = 0
    for w in sols:
        wp = permute(w)
        for k in range(1, N_GENES):
            for a, b in [(w, wp), (wp, w)]:
                self_ok += evaluate(one_point(a, b, k))[1]
                n += 1
    print(f"  children solving XOR: {self_ok}/{n} ({100 * self_ok / n:.1f}%)")


def part3():
    print()
    print("Part 3. Random search over [-2, 2]^9, 30 seeds, cap 45,000 draws")
    draws = [random_search(s) for s in range(30)]
    ok = [d for d in draws if d is not None]
    print(f"  solved {len(ok)}/30; draws median [Q1, Q3] {quartiles(ok)}")


if __name__ == "__main__":
    part2(part1())
    part3()
