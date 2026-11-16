"""Holland's schema theorem checked against a running simple genetic algorithm.

Article: schema-theorem.

The simple GA (SGA): N = 40 bitstrings of length L = 16, fitness f(x) = 1 + (number of ones),
initialized uniformly at random. Each generation:
  1. Selection: N parents drawn independently with replacement, each with probability
     proportional to fitness (roulette wheel).
  2. Crossover: parents are paired in draw order (1st with 2nd, 3rd with 4th, ...). With
     probability PC = 0.8 a pair is crossed at a cut point c drawn uniformly from 1..L-1,
     giving children a[:c] + b[c:] and b[:c] + a[c:]; otherwise the children are copies.
  3. Mutation: every bit of every child flips independently with probability PM = 1/16.
  4. The N children replace the whole population.

For each schema H and each generation t with m(H, t) > 0, the schema theorem's lower bound is
    B(H, t) = m(H, t) * f(H, t) / fbar(t) * (1 - PC * d(H) / (L - 1)) * (1 - PM)^o(H),
where m is the number of instances, f(H, t) their mean fitness, fbar(t) the population mean,
d the defining length and o the order. The theorem says E[m(H, t+1) | P(t)] >= B(H, t).

We compare B with (a) the realized count m(H, t+1) in the run, and (b) a Monte Carlo estimate of
the conditional expectation E[m(H, t+1) | P(t)]: R = 2000 independent one-generation transitions
from the same population P(t). 30 seeded runs of 30 generations each.

Run: python tools/experiments/evolution/schema_check.py
"""
import numpy as np

N, L, PC, PM, GENS, RUNS, R = 40, 16, 0.8, 1 / 16, 30, 30, 2000

# name, pattern (index 0 is the leftmost bit)
SCHEMATA = [
    ("H1", "1***************"),
    ("H2", "11**************"),
    ("H3", "****1111********"),
    ("H4", "1**************1"),
]


def parse(pattern):
    pos = np.array([i for i, ch in enumerate(pattern) if ch != "*"])
    val = np.array([int(pattern[i]) for i in pos])
    order = len(pos)
    dlen = int(pos.max() - pos.min())
    return pos, val, order, dlen


PARSED = {name: parse(p) for name, p in SCHEMATA}


def fitness(pop):
    return 1.0 + pop.sum(axis=-1)


def members(pop, name):
    pos, val, _, _ = PARSED[name]
    return np.all(pop[..., pos] == val, axis=-1)


def step(pop, rng, reps=None):
    """One SGA generation. With reps=R, performs R independent transitions from pop at once."""
    shape = (reps,) if reps else ()
    f = fitness(pop)
    idx = rng.choice(N, size=shape + (N,), p=f / f.sum())
    parents = pop[idx]                                   # (..., N, L)
    a, b = parents[..., 0::2, :], parents[..., 1::2, :]
    cross = rng.random(shape + (N // 2,)) < PC
    cut = rng.integers(1, L, size=shape + (N // 2,))
    left = np.arange(L) < cut[..., None]                 # True where the child keeps its own bits
    swap = cross[..., None] & ~left
    c1 = np.where(swap, b, a)
    c2 = np.where(swap, a, b)
    children = np.concatenate([c1, c2], axis=-2)
    flips = rng.random(children.shape) < PM
    return children ^ flips


def bound(pop, name):
    _, _, order, dlen = PARSED[name]
    inst = members(pop, name)
    m = int(inst.sum())
    if m == 0:
        return 0, None, None
    f = fitness(pop)
    ratio = f[inst].mean() / f.mean()
    b = m * ratio * (1 - PC * dlen / (L - 1)) * (1 - PM) ** order
    return m, ratio, b


def run(seed):
    rng = np.random.default_rng(seed)
    mc_rng = np.random.default_rng(10_000 + seed)
    pop = rng.integers(0, 2, size=(N, L)).astype(bool)
    rows = []
    for t in range(GENS):
        info = {name: bound(pop, name) for name, _ in SCHEMATA}
        sims = step(pop, mc_rng, reps=R)
        new = step(pop, rng)
        for name, _ in SCHEMATA:
            m, ratio, b = info[name]
            if m == 0:
                continue
            counts = members(sims, name).sum(axis=-1)
            mc_mean = counts.mean()
            mc_se = counts.std(ddof=1) / np.sqrt(R)
            realized = int(members(new, name).sum())
            rows.append((name, t, m, ratio, b, mc_mean, mc_se, realized))
        pop = new
    return rows


def q(xs):
    q1, med, q3 = np.percentile(xs, [25, 50, 75])
    return f"median {med:.2f} (IQR {q1:.2f} to {q3:.2f})"


def main():
    print(f"SGA: N={N}, L={L}, pc={PC}, pm={PM:.4f}, {GENS} generations, {RUNS} runs, "
          f"{R} Monte Carlo transitions per generation\n")
    for name, pat in SCHEMATA:
        _, _, o, d = PARSED[name]
        factor = (1 - PC * d / (L - 1)) * (1 - PM) ** o
        print(f"{name} = {pat}  order {o}, defining length {d:2d}, "
              f"survival factor (1 - pc d/(L-1)) (1 - pm)^o = {factor:.4f}")
    print()

    per_run = [run(seed) for seed in range(RUNS)]
    all_rows = [r for rows in per_run for r in rows]

    print("Trace of run 0 (first 10 generations): t, m(t), f(H)/fbar, bound, "
          "Monte Carlo E[m(t+1)], realized m(t+1)")
    rows0 = per_run[0]
    for name in ("H1", "H4"):
        print(f"  {name}:")
        for (n_, t, m, ratio, b, mc, se, real) in rows0:
            if n_ == name and t < 10:
                flag = "  below bound" if real < b else ""
                print(f"    t={t:2d}  m={m:2d}  ratio={ratio:.3f}  bound={b:6.2f}  "
                      f"E={mc:6.2f}  realized={real:2d}{flag}")
    print()

    print("Over all runs and generations with m(H,t) > 0:")
    print(f"{'schema':6} {'cases':>5} {'realized<bound':>15} {'E<bound-3SE':>12}  "
          f"E/bound                        realized/bound")
    for name, _ in SCHEMATA:
        rs = [r for r in all_rows if r[0] == name]
        b = np.array([r[4] for r in rs])
        mc = np.array([r[5] for r in rs])
        se = np.array([r[6] for r in rs])
        real = np.array([r[7] for r in rs])
        below = int((real < b).sum())
        mc_below = int((mc < b - 3 * se).sum())
        print(f"{name:6} {len(rs):5d} {below:6d} ({100 * below / len(rs):4.1f}%) "
              f"{mc_below:12d}  {q(mc / b):30} {q(real / b)}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    rng = np.random.default_rng(2026)
    # Counting schemata: 3^l in all, and a string matches 2^l of them (l = 5).
    patterns = [''.join(p) for p in __import__('itertools').product('01*', repeat=5)]
    matches = [p for p in patterns if all(c in ('*', b) for c, b in zip(p, '11000'))]
    assert len(patterns) == 243 and len(matches) == 32
    # "Combining the steps": in a pair of parents under one-point crossover, the number of
    # children that are instances is at least the number of instance parents whose fixed
    # positions all lie on one side of the cut (or whose pair is not crossed).
    trials, tight = 20_000, 0
    for _ in range(trials):
        l = int(rng.integers(3, 13))
        k = int(rng.integers(1, l + 1))
        pos = np.sort(rng.choice(l, size=k, replace=False))
        val = rng.integers(0, 2, size=k)
        parents = rng.integers(0, 2, size=(2, l))
        for p in parents:                       # make instances common
            if rng.random() < 0.6:
                p[pos] = val
        inst = lambda s: bool(np.all(s[pos] == val))
        crossed = rng.random() < 0.8
        cut = int(rng.integers(1, l))           # children keep their own bits at indices < cut
        if crossed:
            kids = [np.concatenate([parents[0][:cut], parents[1][cut:]]),
                    np.concatenate([parents[1][:cut], parents[0][cut:]])]
            spared_cut = cut <= pos.min() or cut > pos.max()
        else:
            kids, spared_cut = [parents[0], parents[1]], True
        spared = sum(inst(p) for p in parents) if spared_cut else 0
        got = sum(inst(c) for c in kids)
        assert got >= spared
        tight += got == spared
    print(f"  instance children >= instance parents spared by the cut in all {trials} random pairs "
          f"(equal in {tight})")
    # Bernoulli's inequality and the weaker form: (1 - a)(1 - pm)^o >= 1 - a - o pm for 0 <= a <= 1.
    for a in np.linspace(0, 1, 21):
        for pm in np.linspace(0, 1, 21):
            for o in range(1, 17):
                assert (1 - pm) ** o >= 1 - o * pm - 1e-12
                assert (1 - a) * (1 - pm) ** o >= 1 - a - o * pm - 1e-12
    print("  (1 - a)(1 - pm)^o >= 1 - a - o pm on a grid of a, pm in [0, 1] and o = 1..16")


if __name__ == "__main__":
    main()
    reference_pass()
