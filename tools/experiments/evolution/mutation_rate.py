"""How the bit-flip mutation rate changes a generational GA on OneMax.

Article: crossover-and-mutation-operators (figure mutation-rate.svg).

Problem: OneMax, maximize the number of ones in a string of L = 100 bits.
GA: population 50, initial bits uniform; 50 binary tournaments (two individuals drawn
uniformly with replacement, the fitter wins, ties to the first drawn) choose the parents;
parents are paired in order and each pair undergoes two-point crossover with probability 0.9
(two distinct cut points drawn from 1..L-1); every bit of every child is then flipped with
probability p_m. The children replace the population completely: no elitism, so the best
individual can be lost, which is what makes the effect of a high rate visible.
Rates: p_m = 0, 0.5/L, 1/L, 2/L, 5/L, 10/L. 300 generations. 30 runs per rate, seeds 0..29
(numpy default_rng(seed)); each seed gives the same initial population for every rate.

Printed per rate: median [Q1, Q3] of the best fitness in the final population, of the
best fitness ever seen, of the generation at which the population first contains the optimum
(runs that never reach it are counted as not reached), and the number of runs that reach it;
and, for p_m = 0, the median number of positions at which the final population has no 1 left.
The function `history` returns, per generation, the best fitness in the current population
for every run; the figure script plots its median and IQR.

Run: python tools/experiments/evolution/mutation_rate.py
"""
import numpy as np

L, N, G, PC, RUNS = 100, 50, 300, 0.9, 30
RATES = [("0", 0.0), ("0.5/L", 0.5 / L), ("1/L", 1.0 / L), ("2/L", 2.0 / L),
         ("5/L", 5.0 / L), ("10/L", 10.0 / L)]


def run(pm, seed):
    """Return (best fitness in the population at generations 0..G, final population)."""
    rng = np.random.default_rng(seed)
    pop = rng.integers(0, 2, size=(N, L), dtype=np.int8)
    trace = []
    for _ in range(G):
        fit = pop.sum(axis=1)
        trace.append(int(fit.max()))
        a = rng.integers(0, N, size=N)
        b = rng.integers(0, N, size=N)
        win = np.where(fit[b] > fit[a], b, a)
        parents = pop[win]
        p1, p2 = parents[0::2].copy(), parents[1::2].copy()
        cuts = np.sort(np.array([rng.choice(np.arange(1, L), 2, replace=False)
                                 for _ in range(N // 2)]), axis=1)
        cross = rng.random(N // 2) < PC
        idx = np.arange(L)
        seg = (idx[None, :] >= cuts[:, :1]) & (idx[None, :] < cuts[:, 1:]) & cross[:, None]
        c1 = np.where(seg, p2, p1)
        c2 = np.where(seg, p1, p2)
        children = np.concatenate([c1, c2])
        flip = rng.random(children.shape) < pm
        pop = np.where(flip, 1 - children, children).astype(np.int8)
    trace.append(int(pop.sum(axis=1).max()))
    return np.array(trace), pop


def history():
    """{label: array of shape (RUNS, G + 1)} of the best fitness per generation."""
    return {lab: np.array([run(pm, s)[0] for s in range(RUNS)]) for lab, pm in RATES}


def q(xs):
    q1, med, q3 = np.percentile(xs, [25, 50, 75])
    return f"{med:g} [{q1:g}, {q3:g}]"


def main():
    print(f"OneMax L={L}, pop {N}, {G} generations, binary tournament, two-point pc={PC}, "
          f"no elitism, {RUNS} seeds")
    for lab, pm in RATES:
        finals, evers, firsts, lost = [], [], [], []
        for s in range(RUNS):
            tr, pop = run(pm, s)
            finals.append(tr[-1])
            evers.append(tr.max())
            hit = np.flatnonzero(tr == L)
            firsts.append(int(hit[0]) if hit.size else None)
            lost.append(int((pop.sum(axis=0) == 0).sum()))
        reached = [f for f in firsts if f is not None]
        line = (f"  p_m = {lab:>5}: final best {q(finals)}; best ever {q(evers)}; "
                f"runs reaching {L}: {len(reached)}/{RUNS}; "
                f"runs with {L} in the final population: {sum(f == L for f in finals)}/{RUNS}")
        if reached:
            line += f"; first generation with the optimum (reaching runs) {q(reached)}"
        if pm == 0:
            line += f"; positions with no 1 left in the final population {q(lost)}"
        print(line)
        if pm > 0:
            f = float(np.median(finals))
            # A child with f ones gains p_m (L - f) ones and loses p_m f on average.
            print(f"           expected change of a child's fitness from mutation alone at f = {f:g}: "
                  f"{pm * (L - 2 * f):+.2f}; expected flips per child p_m L = {pm * L:g}")


if __name__ == "__main__":
    main()
