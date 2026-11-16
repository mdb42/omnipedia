"""Master-slave parallel evaluation: the models behind the article's worked examples.

Article: master-slave-parallel-evaluation. Nothing here is timed on real hardware (that is
master_slave.py); everything is computed from formulas or simulated in virtual time.

Part 1. Cantu-Paz's (2000, ch. 3) per-generation time T_p(P) = P T_c + n T_f / P for the
worked example n = 64, T_c = 0.04 ms and T_f = 20 ms (and 2 ms, 0.2 ms): the table of T_p and
speedup T_s / T_p for P = 1, 2, 4, ..., the optimum P* = sqrt(n T_f / T_c), the speedup
P*/2 there, and the break-even condition gamma = T_f / T_c > 4 / n checked numerically.
(At P = 1 the formula charges one T_c although no message is sent; the table reports it as
the formula gives it.)

Part 2. Amdahl's law, speedup(P) = 1 / (s + (1 - s) / P), for s = 0.01, 0.05, 0.10, 0.25.

Part 3. Synchronous against asynchronous master-slave evaluation in virtual time, with no
communication cost, so that only the generation barrier separates the two. S workers;
evaluation costs c = T x m, with m uniform on [1 - a, 1 + a] (a = 0.9 is the U[0.1, 1.9] of
master_slave.py), drawn in the order the master creates individuals.
  synchronous   n evaluations per generation, handed out in order, each to the first
                idle worker (list scheduling); the next generation starts when the last
                one finishes.
  asynchronous  S evaluations in flight; whenever one finishes, the next is handed to
                that worker at once.
Both run E = 640 evaluations with the same sequence of costs. Utilization = (sum of the
costs) / (S x makespan). 30 seeds (numpy.random.default_rng(seed)); median [Q1, Q3].
Configurations: S = 8, n = 16 (as in master_slave.py) for a = 0, 0.3, 0.6, 0.9, and S = 8,
n = 8, 32, 64 for a = 0.9.

Part 4. The small timeline drawn in the article's figure: S = 4 workers, n = 8 individuals
per generation, 3 generations (24 evaluations), T = 5 ms, a = 0.9, seed 3. Prints every
evaluation's worker, start and end in both schemes, and the utilizations.

Run: python tools/experiments/evolution/master_slave_model.py
"""
import heapq
import math

import numpy as np

N, TC = 64, 0.04


def tp(P, n, tf, tc):
    return P * tc + n * tf / P


def part1():
    print("Part 1. Cantu-Paz's model, n = 64, Tc = 0.04 ms")
    for tf in (20.0, 2.0, 0.2):
        ts = N * tf
        pstar = math.sqrt(N * tf / TC)
        print(f"  Tf = {tf} ms: Ts = {ts:.1f} ms, gamma = Tf/Tc = {tf / TC:.0f}, "
              f"P* = sqrt(n Tf / Tc) = {pstar:.2f}, Tp(P*) = 2 sqrt(n Tf Tc) = "
              f"{2 * math.sqrt(N * tf * TC):.3f} ms, best speedup P*/2 = {pstar / 2:.2f}")
        if tf == 20.0:
            print("     P     Tp (ms)   comm  compute   speedup  efficiency")
            for P in (1, 2, 4, 8, 16, 32, 64, 128, 179, 256, 512, 1024):
                t = tp(P, N, tf, TC)
                print(f"  {P:5d} {t:10.2f} {P * TC:6.2f} {N * tf / P:8.2f} {ts / t:9.2f} {ts / t / P:10.3f}")
            best = min(range(1, 2000), key=lambda P: tp(P, N, tf, TC))
            print(f"  integer optimum by search: P = {best}, Tp = {tp(best, N, tf, TC):.3f} ms")
    print("  break-even: Tp(2) < Ts  <=>  2 Tc + n Tf / 2 < n Tf  <=>  Tf / Tc > 4 / n")
    for gamma in (4 / N * 0.9, 4 / N * 1.1):
        tf = gamma * TC
        print(f"    gamma = {gamma:.4f}: Tp(2) = {tp(2, N, tf, TC):.5f}, Ts = {N * tf:.5f}")
    print()


def part2():
    print("Part 2. Amdahl's law")
    for s in (0.01, 0.05, 0.10, 0.25):
        row = ", ".join(f"P={P}: {1 / (s + (1 - s) / P):.2f}" for P in (2, 8, 16, 64, 1024))
        print(f"  s = {s:.2f}: {row}; limit 1/s = {1 / s:.0f}; P for half the limit "
              f"= {(1 - s) / s:.0f}")
    print()


def costs(rng, count, T, a):
    return T * rng.uniform(1 - a, 1 + a, size=count)


def synchronous(c, S, n):
    """Returns makespan and a list of (task, worker, start, end)."""
    t0, log = 0.0, []
    for g in range(0, len(c), n):
        free = [(t0, w) for w in range(S)]
        heapq.heapify(free)
        end = t0
        for i in range(g, min(g + n, len(c))):
            t, w = heapq.heappop(free)
            log.append((i, w, t, t + c[i]))
            heapq.heappush(free, (t + c[i], w))
            end = max(end, t + c[i])
        t0 = end
    return t0, log


def asynchronous(c, S):
    free = [(0.0, w) for w in range(S)]
    heapq.heapify(free)
    log, end = [], 0.0
    for i in range(len(c)):
        t, w = heapq.heappop(free)
        log.append((i, w, t, t + c[i]))
        heapq.heappush(free, (t + c[i], w))
        end = max(end, t + c[i])
    return end, log


def q(x):
    return np.percentile(x, [50, 25, 75])


def part3():
    print("Part 3. Utilization in virtual time, no communication cost, 640 evaluations, 30 seeds")
    E, S = 640, 8
    for n, a in [(16, 0.0), (16, 0.3), (16, 0.6), (16, 0.9), (8, 0.9), (32, 0.9), (64, 0.9)]:
        us, ua, ratio = [], [], []
        for seed in range(30):
            c = costs(np.random.default_rng(seed), E, 5.0, a)
            ms, _ = synchronous(c, S, n)
            ma, _ = asynchronous(c, S)
            us.append(c.sum() / (S * ms))
            ua.append(c.sum() / (S * ma))
            ratio.append(ma / ms)
        m, q1, q3 = q(us)
        am, aq1, aq3 = q(ua)
        r = q(ratio)
        print(f"  S = {S}, n = {n:2d}, a = {a:.1f}: synchronous {m:.3f} [{q1:.3f}, {q3:.3f}], "
              f"asynchronous {am:.3f} [{aq1:.3f}, {aq3:.3f}], async/sync time {r[0]:.3f} "
              f"[{r[1]:.3f}, {r[2]:.3f}]")
    print()


TL_S, TL_N, TL_G, TL_SEED = 4, 8, 3, 3


def timeline():
    c = costs(np.random.default_rng(TL_SEED), TL_N * TL_G, 5.0, 0.9)
    return c, synchronous(c, TL_S, TL_N), asynchronous(c, TL_S)


def part4():
    c, (ms, ls), (ma, la) = timeline()
    print(f"Part 4. Timeline: S = {TL_S}, n = {TL_N}, {TL_G} generations, seed {TL_SEED}")
    print("  costs (ms): " + " ".join(f"{x:.2f}" for x in c))
    for name, mk, log in (("synchronous", ms, ls), ("asynchronous", ma, la)):
        print(f"  {name}: makespan {mk:.2f} ms, utilization {c.sum() / (TL_S * mk):.3f}")
        for i, w, s, e in log:
            print(f"    eval {i:2d} (gen {i // TL_N}) worker {w}: {s:6.2f} -> {e:6.2f}")
    print(f"  total work {c.sum():.2f} ms; lower bound total/S = {c.sum() / TL_S:.2f} ms")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # efficiency E(P) = 1 / (1 + (P / P*)^2), checked against T_s / (P T_p)
    n, tf, tc = 64, 20.0, 0.04
    pstar = math.sqrt(n * tf / tc)
    for frac, want in ((0.1, 1 / 1.01), (0.5, 0.8), (1.0, 0.5)):
        P = frac * pstar
        eff = n * tf / (P * tp(P, n, tf, tc))
        assert abs(eff - want) < 1e-12 and abs(eff - 1 / (1 + frac ** 2)) < 1e-12
    eff10 = n * tf / (0.1 * pstar * tp(0.1 * pstar, n, tf, tc))    # from the model, not the formula
    assert round(eff10, 2) == 0.99 and round(100 * eff10) == 99
    print(f"  efficiency at P*/10, P*/2, P*: {1 / 1.01:.4f}, 0.8, 0.5")
    # a tenfold cheaper evaluation: P* and the best speedup fall by sqrt(10)
    for t, p_want, s_want in ((2.0, 57, 28), (0.2, 18, 9)):
        ps = math.sqrt(n * t / tc)
        assert round(ps) == p_want and round(ps / 2) == s_want
        assert abs(pstar / ps - math.sqrt(20.0 / t)) < 1e-9
    # Amdahl: half the limit 1/s is reached at P = (1 - s) / s
    s = 0.05
    P = (1 - s) / s
    assert abs(P - 19) < 1e-9 and abs(1 / (s + (1 - s) / P) - 10) < 1e-9
    assert round(1 / (s + (1 - s) / 16), 1) == 9.1
    print("  Amdahl, s = 0.05: speedup 10 at P = 19")
    # measured constants: T_0 + n T_f / S + S T_c is lowest at S* = sqrt(n T_f / T_c)
    t0, tf_m, tc_m, ts = 1.14, 20.2, 0.045, 1293.0
    sstar = math.sqrt(n * tf_m / tc_m)
    model = lambda S: t0 + n * tf_m / S + S * tc_m
    best = min(range(1, 1000), key=model)
    # with the constants as rounded in the article S* is 169.5; master_slave.py, which keeps
    # the unrounded constants, reports 170
    assert round(sstar, 1) == 169.5 and abs(best - sstar) < 1
    t_best = t0 + 2 * math.sqrt(n * tf_m * tc_m)
    assert abs(t_best - model(sstar)) < 1e-9
    assert round(2 * math.sqrt(n * tf_m * tc_m), 2) == 15.25 and round(t_best, 2) == 16.39
    assert round(ts / t_best) == 79
    print(f"  measured constants: S* = {sstar:.1f}, T_p = {t_best:.2f} ms, speedup {ts / t_best:.1f}")
    # one evaluation per worker per generation, m uniform on [0.1, 1.9], 8 workers:
    # E[max of 8] = 0.1 + 1.8 * 8/9 = 1.7, so utilization is about 1 / 1.7
    emax = 0.1 + 1.8 * 8 / 9
    assert abs(emax - 1.7) < 1e-12 and round(1 / emax, 2) == 0.59
    rng = np.random.default_rng(0)
    sim = rng.uniform(0.1, 1.9, size=(200000, 8)).max(axis=1).mean()
    assert abs(sim - emax) < 0.005
    utils = []
    for seed in range(30):
        c = costs(np.random.default_rng(seed), 640, 5.0, 0.9)
        mk, _ = synchronous(c, 8, 8)
        utils.append(c.sum() / (8 * mk))
    med = float(np.median(utils))
    assert abs(med - 1 / emax) < 0.02
    print(f"  barrier, 8 evaluations on 8 workers: E[max m] = {emax:.2f}, 1/1.7 = {1 / emax:.3f}, "
          f"simulated utilization (median of 30) {med:.3f}")


if __name__ == "__main__":
    part1()
    part2()
    part3()
    part4()
    reference_pass()
