"""Cooperative coevolution against a standard GA, and relative overgeneralization.

Article: cooperative-coevolution.

Part 1. A standard GA against two cooperative coevolutionary GAs in the style of Potter
and De Jong (1994), minimizing three functions with a budget of 100,000 evaluations:
  rastrigin   f(x) = 10 n + sum (x_i^2 - 10 cos(2 pi x_i)), n = 20, x_i in [-5.12, 5.12]
              (separable; Potter and De Jong used the constant 3.0 in place of 10)
  rotated     rastrigin(R x) on the same box, R a random orthogonal matrix (QR of a
              standard normal matrix, sign-corrected; one R per seed, shared by the three
              algorithms); same optimum value 0 at x = 0, but the variables now interact
  rosenbrock  f(x) = sum_{i<n} 100 (x_{i+1} - x_i^2)^2 + (1 - x_i)^2, n = 10,
              x_i in [-2.048, 2.048] (non-separable; optimum 0 at x = (1, ..., 1))
All three algorithms share these settings, taken from Potter and De Jong except where
noted: 16 bits per variable, plain binary decoding x = lo + (hi - lo) k / (2^16 - 1);
population 100 (per species for the coevolutionary versions); binary tournament selection
on the objective (theirs was fitness-proportional with a scaling window); two-point
crossover with probability 0.6 on consecutive pairs of the selected parents; bit-flip
mutation with probability 1/(chromosome length), so 1/(16 n) for the GA and 1/16 per
species; one elite copy of the best individual kept unchanged in place of the first child.
  GA       one population of full-length chromosomes; the elite keeps its fitness, the
           other 99 children are evaluated (99 evaluations per generation).
  CCGA-1   one species per variable. Initially every individual is evaluated with a random
           member of every other species. Then species are evolved in turn (round robin);
           each of the 100 new individuals of the current species, elite included, is
           evaluated in the context of the current best individual of every other species.
  CCGA-2   as CCGA-1, but each new individual is evaluated twice, with the best members of
           the other species and with a random member of each, and gets the better value
           (200 evaluations per species step).
A run stops before the step that would exceed 100,000 evaluations. Reported: the best
objective value among all evaluated vectors, at 10,000 and at the end, median [Q1, Q3] over
30 seeds (numpy.random.default_rng(seed), seeds 0..29), and the number of
runs in which each coevolutionary version ended below the GA.

Part 2. Relative overgeneralization in the climbing game (Claus and Boutilier, 1998), payoff
to both agents for joint action (a, b):
        b=0   b=1   b=2
  a=0    11   -30     0
  a=1   -30     7     6
  a=2     0     0     5
Two populations of 20 agents; an individual is one action. Each generation both
populations are evaluated against the previous generation of the other, then replaced by
binary tournament selection on that fitness (ties to the first drawn) and mutation (with
probability 0.05 the action is replaced by a uniformly random one). 50 generations,
30 seeds. Collaboration schemes for the fitness of an individual:
  best        payoff with the other population's best individual of the previous
              generation (a random member in generation 0)
  random      payoff with one random member
  average     mean payoff over all members (a complete sample, mean credit)
  best+rand   max of the payoffs with the best and with one random member (CCGA-2 style)
  optimistic  max payoff over 5 random members
Reported: for each scheme, how many runs end with each joint action as the majority action
of both populations ("mixed" if either population has no strict majority), and the
same counts for the average and optimistic schemes as the penalty -30 is replaced by k.

Run: python tools/experiments/evolution/cooperative_coevolution.py
"""
import numpy as np

BITS = 16
POP = 100
BUDGET = 100_000
CHECK = 10_000
P_CROSS = 0.6
SEEDS = range(30)
SCALE = (1 << BITS) - 1


# ---------------------------------------------------------------- Part 1: functions

def rastrigin(x):
    return 10 * x.shape[-1] + (x ** 2 - 10 * np.cos(2 * np.pi * x)).sum(axis=-1)


def rosenbrock(x):
    return (100 * (x[..., 1:] - x[..., :-1] ** 2) ** 2 + (1 - x[..., :-1]) ** 2).sum(axis=-1)


def rotation(rng, n):
    q, r = np.linalg.qr(rng.standard_normal((n, n)))
    return q * np.sign(np.diag(r))


def problem(name, seed):
    if name == "rastrigin":
        return rastrigin, 20, -5.12, 5.12
    if name == "rotated":
        R = rotation(np.random.default_rng(10_000 + seed), 20)
        return (lambda x: rastrigin(x @ R.T)), 20, -5.12, 5.12
    return rosenbrock, 10, -2.048, 2.048


def decode(bits, lo, hi):
    """bits (..., m*BITS) -> (..., m) values."""
    shape = bits.shape[:-1] + (bits.shape[-1] // BITS, BITS)
    weights = 1 << np.arange(BITS - 1, -1, -1)
    k = (bits.reshape(shape) * weights).sum(axis=-1)
    return lo + (hi - lo) * k / SCALE


def next_generation(rng, pop, fit):
    """Tournament, two-point crossover, bit-flip mutation; elite in slot 0."""
    n, length = pop.shape
    a, b = rng.integers(0, n, size=n), rng.integers(0, n, size=n)
    parents = pop[np.where(fit[a] <= fit[b], a, b)].copy()
    for i in range(0, n - 1, 2):
        if rng.random() < P_CROSS:
            c1, c2 = sorted(rng.choice(np.arange(1, length), size=2, replace=False))
            tmp = parents[i, c1:c2].copy()
            parents[i, c1:c2] = parents[i + 1, c1:c2]
            parents[i + 1, c1:c2] = tmp
    flip = rng.random(parents.shape) < 1.0 / length
    kids = parents ^ flip
    kids[0] = pop[int(np.argmin(fit))]
    return kids


def run_ga(f, n, lo, hi, rng):
    pop = rng.integers(0, 2, size=(POP, n * BITS), dtype=np.int64)
    fit = f(decode(pop, lo, hi))
    used, best = POP, fit.min()
    at_check = best
    while used + POP - 1 <= BUDGET:
        elite_fit = fit.min()
        pop = next_generation(rng, pop, fit)
        fit = np.empty(POP)
        fit[0] = elite_fit
        fit[1:] = f(decode(pop[1:], lo, hi))
        if used < CHECK <= used + POP - 1:
            at_check = min(best, fit[1:1 + CHECK - used].min())
        used += POP - 1
        best = min(best, fit.min())
    return at_check, best


def run_cc(f, n, lo, hi, rng, version):
    pops = [rng.integers(0, 2, size=(POP, BITS), dtype=np.int64) for _ in range(n)]
    vals = [decode(p, lo, hi)[:, 0] for p in pops]
    # initial evaluation: each individual with random members of the other species
    fits = []
    used, best, at_check = 0, np.inf, None
    for s in range(n):
        X = np.stack([vals[t][rng.integers(0, POP, size=POP)] for t in range(n)], axis=1)
        X[:, s] = vals[s]
        fs = f(X)
        fits.append(fs)
        used += POP
        best = min(best, fs.min())
    per_step = POP * (2 if version == 2 else 1)
    s = 0
    while used + per_step <= BUDGET:
        context = np.array([vals[t][int(np.argmin(fits[t]))] for t in range(n)])
        pops[s] = next_generation(rng, pops[s], fits[s])
        vals[s] = decode(pops[s], lo, hi)[:, 0]
        X = np.tile(context, (POP, 1))
        X[:, s] = vals[s]
        fs = f(X)
        if version == 2:
            Xr = np.stack([vals[t][rng.integers(0, POP, size=POP)] for t in range(n)], axis=1)
            Xr[:, s] = vals[s]
            fr = f(Xr)
            evals = np.column_stack([fs, fr]).ravel()
            fs = np.minimum(fs, fr)
        else:
            evals = fs
        if at_check is None and used + per_step >= CHECK:
            at_check = min(best, evals[:CHECK - used].min())
        used += per_step
        best = min(best, evals.min())
        fits[s] = fs
        s = (s + 1) % n
    return at_check, best


def part1():
    print("Part 1: best objective value found (minimization), median [Q1, Q3] over 30 runs")
    for name in ("rastrigin", "rotated", "rosenbrock"):
        res = {}
        for alg in ("GA", "CCGA-1", "CCGA-2"):
            out = []
            for seed in SEEDS:
                f, n, lo, hi = problem(name, seed)
                rng = np.random.default_rng(seed)
                if alg == "GA":
                    out.append(run_ga(f, n, lo, hi, rng))
                else:
                    out.append(run_cc(f, n, lo, hi, rng, 1 if alg == "CCGA-1" else 2))
            res[alg] = np.array(out)
        print(f"\n{name}")
        for alg, r in res.items():
            c = np.percentile(r[:, 0], [50, 25, 75])
            e = np.percentile(r[:, 1], [50, 25, 75])
            print(f"  {alg:7s} at {CHECK:,}: {c[0]:.4g} [{c[1]:.4g}, {c[2]:.4g}]   "
                  f"at end: {e[0]:.4g} [{e[1]:.4g}, {e[2]:.4g}]")
        for alg in ("CCGA-1", "CCGA-2"):
            wins = int((res[alg][:, 1] < res["GA"][:, 1]).sum())
            print(f"  {alg} ended below the GA in {wins}/30 runs")


# ---------------------------------------------------------------- Part 2: climbing game

def climb(k=-30):
    return np.array([[11, k, 0], [k, 7, 6], [0, 0, 5]], dtype=float)


def fitness(rng, mine, other, best_other, payoff, scheme, row):
    """Fitness of each action in `mine` given the other population."""
    pay = payoff if row else payoff.T          # pay[my action, other action]
    m = len(mine)
    if scheme == "best":
        return pay[mine, best_other]
    if scheme == "random":
        return pay[mine, other[rng.integers(0, len(other), size=m)]]
    if scheme == "average":
        return pay[mine][:, other].mean(axis=1)
    if scheme == "best+rand":
        r = other[rng.integers(0, len(other), size=m)]
        return np.maximum(pay[mine, best_other], pay[mine, r])
    if scheme == "optimistic":
        r = other[rng.integers(0, len(other), size=(m, 5))]
        return pay[mine[:, None], r].max(axis=1)
    raise ValueError(scheme)


def run_game(scheme, seed, payoff, n=20, gens=50, pmut=0.05):
    rng = np.random.default_rng(seed)
    A = rng.integers(0, 3, size=n)
    B = rng.integers(0, 3, size=n)
    bestA, bestB = A[rng.integers(0, n)], B[rng.integers(0, n)]
    for _ in range(gens):
        fA = fitness(rng, A, B, bestB, payoff, scheme, True)
        fB = fitness(rng, B, A, bestA, payoff, scheme, False)
        bestA, bestB = A[int(np.argmax(fA))], B[int(np.argmax(fB))]
        newpops = []
        for pop, fit in ((A, fA), (B, fB)):
            a, b = rng.integers(0, n, size=n), rng.integers(0, n, size=n)
            kids = pop[np.where(fit[a] >= fit[b], a, b)].copy()
            mut = rng.random(n) < pmut
            kids[mut] = rng.integers(0, 3, size=int(mut.sum()))
            newpops.append(kids)
        A, B = newpops
    def majority(p):
        c = np.bincount(p, minlength=3)
        return int(np.argmax(c)) if c.max() > len(p) / 2 else None
    ma, mb = majority(A), majority(B)
    return "mixed" if ma is None or mb is None else f"({ma},{mb})"


def outcome_counts(scheme, payoff):
    counts = {}
    for seed in SEEDS:
        o = run_game(scheme, seed, payoff)
        counts[o] = counts.get(o, 0) + 1
    return counts


def part2():
    print("\nPart 2: climbing game, final majority joint action in 30 runs")
    P = climb()
    print("expected payoff of each action against a uniformly mixed partner:",
          ", ".join(f"{a}: {P[a].mean():.2f}" for a in range(3)))
    for scheme in ("best", "random", "average", "best+rand", "optimistic"):
        c = outcome_counts(scheme, P)
        print(f"  {scheme:10s} " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
    print("\nPenalty sweep (k replaces -30):")
    for k in (-30, -20, -10, -5, 0):
        for scheme in ("average", "optimistic"):
            c = outcome_counts(scheme, climb(k))
            print(f"  k = {k:4d} {scheme:10s} " + ", ".join(f"{a} {v}" for a, v in sorted(c.items())))


if __name__ == "__main__":
    part1()
    part2()
