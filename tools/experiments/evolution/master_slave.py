"""Master-slave parallel evaluation: measured speedup against Cantu-Paz's model.

Article: master-slave-parallel-evaluation.

The GA (identical in every configuration; all randomness from one random.Random(seed)):
- OneMax on L = 64 bits, population n = 64, generational, binary tournament selection
  (two individuals drawn uniformly with replacement, the fitter wins, ties to the first),
  uniform crossover on consecutive pairs of the mating pool, bit-flip mutation 1/L, no
  elitism, G = 10 generations after the initial evaluation.
- The fitness function counts ones and then performs k iterations of a pure-Python linear
  congruential loop, a CPU-bound cost that is the same for every individual. k is
  calibrated at start-up so that one evaluation costs Tf on one core of this machine.

Part 1. Communication cost. With k = 0 (Tf ~ 0) the generation time is measured serially
(in the master process, no pool) and with S = 1, 2, 4, 8, 12, 16 worker processes
(multiprocessing.Pool, created and warmed up before timing; pool.map with chunksize
ceil(n/S), so each worker receives one batch per generation). A least-squares line
T(S) = T0 + S * Tc gives the per-worker communication cost Tc.

Part 2. Speedup. For Tf = 0.2 ms, 2 ms and 20 ms: the serial generation time Ts and the
parallel generation time Tp(S) for the same S values, each the fastest of 5 repetitions of
G generations (G = 10, or 4 for Tf = 20 ms); the fastest repetition is the one least
disturbed by other load on the machine. The model prediction uses Cantu-Paz's (2000, ch. 3) per-generation time
with the measured constants, plus the measured fixed overhead T0 of a parallel generation:
    Tp_model(S) = T0 + n * Tf_meas / S + S * Tc,
where Tf_meas is the serial time per evaluation measured in Part 2 (Ts / n). In Cantu-Paz's
analysis the master also evaluates a share, so P = S + 1 processors; here the master only
waits, so S plays the role of P. The optimum is S* = sqrt(n * Tf / Tc).
The final best fitness of every configuration is checked to be identical to the serial
run's: parallel evaluation does not change what the GA does.
Two diagnostics explain the gap between model and measurement: the mean time of one
evaluation measured inside the worker processes ("Tf in worker"), and, per generation,
the total evaluation time of the busiest worker ("busiest worker"), which bounds the
generation time from below.

Part 3. Heterogeneous evaluation times. Each evaluation costs Tf_mean * m with m drawn
uniformly from [0.1, 1.9] by the master's RNG. S = 8 workers, population n = 16, 640
evaluations in total (40 generations):
  synchronous: generational, every generation's 16 evaluations submitted together
               (chunksize 1, so idle workers take the next task), the master waits for all;
  asynchronous: steady-state; 8 evaluations kept in flight; whenever one finishes, the
               result replaces the worst member of the population if it is better, and a
               new child (binary tournament, uniform crossover, mutation) is submitted.
Both modes use the same seed and run 5 times, alternating. Reported: median wall time,
utilization = (sum of the evaluation costs) / (S * wall time), and the median of the
paired ratios of asynchronous to synchronous wall time.

Timings depend on the machine and on its load; the script prints the CPU count. Runtime
is about four minutes.

Run: python tools/experiments/evolution/master_slave.py
"""
import math
import os
import platform
import random
import statistics
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing import Pool

L = 64
N = 64
G = 10
S_VALUES = (1, 2, 4, 8, 12, 16)
REPS = 5


def burn(k):
    x = 12345
    for _ in range(k):
        x = (x * 1103515245 + 12345) & 0x7FFFFFFF
    return x


def evaluate(task):
    genome, k = task
    t = time.perf_counter()
    burn(k)
    return sum(genome), time.perf_counter() - t, os.getpid()


def fitness_only(task):
    return evaluate(task)[0]


def calibrate():
    """Iterations of burn() per millisecond on one core (median of 5 timings)."""
    k = 200_000
    times = []
    for _ in range(5):
        t = time.perf_counter()
        burn(k)
        times.append(time.perf_counter() - t)
    return k / (statistics.median(times) * 1000)


def tournament(pop, fits, rng):
    a = rng.randrange(len(pop))
    b = rng.randrange(len(pop))
    return pop[a] if fits[a] >= fits[b] else pop[b]


def make_child(p1, p2, rng):
    child = [p1[i] if rng.random() < 0.5 else p2[i] for i in range(L)]
    return [1 - g if rng.random() < 1.0 / L else g for g in child]


def next_generation(pop, fits, rng):
    pool = [tournament(pop, fits, rng) for _ in range(len(pop))]
    children = []
    for i in range(0, len(pool), 2):
        p1, p2 = pool[i], pool[i + 1]
        children.append(make_child(p1, p2, rng))
        children.append(make_child(p2, p1, rng))
    return children


def run_ga(k, evaluator, seed=1, n=N, gens=G):
    """Returns (seconds per generation, best final fitness, mean evaluation time inside
    the evaluating process, mean over generations of the busiest process's total
    evaluation time)."""
    rng = random.Random(seed)
    pop = [[rng.randrange(2) for _ in range(L)] for _ in range(n)]
    fits = [r[0] for r in evaluator([(g, k) for g in pop])]
    dts, busiest = [], []
    t = time.perf_counter()
    for _ in range(gens):
        pop = next_generation(pop, fits, rng)
        res = evaluator([(g, k) for g in pop])
        fits = [r[0] for r in res]
        busy = {}
        for _, dt, pid in res:
            dts.append(dt)
            busy[pid] = busy.get(pid, 0.0) + dt
        busiest.append(max(busy.values()))
    elapsed = (time.perf_counter() - t) / gens
    return elapsed, max(fits), statistics.mean(dts), statistics.mean(busiest)


def serial_eval(tasks):
    return [evaluate(t) for t in tasks]


def timed(k, evaluator, gens=G):
    """The repetition with the shortest elapsed time (the least disturbed by other load)."""
    runs = [run_ga(k, evaluator, gens=gens) for _ in range(REPS)]
    return min(runs), runs[0][1]


def part12(k_per_ms):
    print(f"Part 1. Communication cost, n = {N}, Tf ~ 0")
    pools = {s: Pool(s) for s in S_VALUES}
    evals = {}
    for s, p in pools.items():
        chunk = math.ceil(N / s)
        evals[s] = (lambda p, chunk: lambda tasks: p.map(evaluate, tasks, chunksize=chunk))(p, chunk)
        evals[s]([([0] * L, 0)] * N)  # warm-up
    ts0 = timed(0, serial_eval)[0][0]
    t0 = {s: timed(0, evals[s])[0][0] for s in S_VALUES}
    xs = list(S_VALUES)
    ys = [t0[s] for s in xs]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    tc = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    T0 = my - tc * mx
    print(f"  serial generation (selection, variation, evaluation without cost): {ts0 * 1e3:.3f} ms")
    for s in xs:
        print(f"  S = {s:2d}: {t0[s] * 1e3:.3f} ms per generation")
    print(f"  fit T(S) = T0 + S*Tc: T0 = {T0 * 1e3:.3f} ms, Tc = {tc * 1e3:.3f} ms")
    print()

    print(f"Part 2. Speedup, n = {N}, G = {G} (4 for Tf = 20 ms), fastest of {REPS} repetitions")
    for tf_ms in (0.2, 2.0, 20.0):
        k = round(tf_ms * k_per_ms)
        gens = G if tf_ms < 10 else 4
        (ts, _, tf_in, _), best_serial = timed(k, serial_eval, gens)
        tf = (ts - ts0) / N
        pstar = math.sqrt(N * tf / tc)
        print(f"  Tf target {tf_ms} ms (k = {k}): Ts = {ts * 1e3:.1f} ms per generation, "
              f"measured Tf = {tf * 1e3:.3f} ms, S* = sqrt(n Tf / Tc) = {pstar:.1f}, "
              f"model best speedup at S*: {ts / (T0 + 2 * math.sqrt(N * tf * tc)):.1f}")
        print("     S   Tp (ms)  speedup  model Tp  model speedup  efficiency  Tf in worker  busiest worker (ms)  same best")
        for s in xs:
            (tp, _, tf_w, busiest), best = timed(k, evals[s], gens)
            model = T0 + N * tf / s + s * tc
            print(f"    {s:2d} {tp * 1e3:9.2f} {ts / tp:8.2f} {model * 1e3:9.2f} {ts / model:14.2f}"
                  f" {ts / tp / s:11.2f} {tf_w * 1e3:13.3f} {busiest * 1e3:20.1f}  {best == best_serial}")
    for p in pools.values():
        p.close()
        p.join()
    print()


PART3_S, PART3_N, PART3_TOTAL, PART3_TF = 8, 16, 640, 5.0


def run_mode(ex, mode, k_per_ms):
    """One run of Part 3. Returns (wall seconds, evaluation work in seconds, best fitness)."""
    S, n, total, tf_mean = PART3_S, PART3_N, PART3_TOTAL, PART3_TF
    rng = random.Random(7)
    cost = 0
    pop = [[rng.randrange(2) for _ in range(L)] for _ in range(n)]
    t = time.perf_counter()
    if mode == "synchronous":
        done = 0
        fits = None
        while done < total:
            if fits is not None:
                pop = next_generation(pop, fits, rng)
            ks = [round(tf_mean * rng.uniform(0.1, 1.9) * k_per_ms) for _ in pop]
            cost += sum(ks)
            fits = list(ex.map(fitness_only, list(zip(pop, ks)), chunksize=1))
            done += n
    else:
        pending = {}
        submitted = 0

        def submit(genome):
            nonlocal cost, submitted
            k = round(tf_mean * rng.uniform(0.1, 1.9) * k_per_ms)
            cost += k
            submitted += 1
            pending[ex.submit(fitness_only, (genome, k))] = genome

        # the initial population is evaluated with S evaluations in flight
        queue = list(pop)
        pop, fits = [], []
        while queue and len(pending) < S:
            submit(queue.pop())
        finished = 0
        while finished < total:
            done_set, _ = wait(pending, return_when=FIRST_COMPLETED)
            for fut in done_set:
                genome = pending.pop(fut)
                f = fut.result()
                finished += 1
                if len(pop) < n:
                    pop.append(genome)
                    fits.append(f)
                else:
                    w = min(range(n), key=fits.__getitem__)
                    if f > fits[w]:
                        pop[w], fits[w] = genome, f
                if submitted < total:
                    if queue:
                        submit(queue.pop())
                    else:
                        p1 = tournament(pop, fits, rng)
                        p2 = tournament(pop, fits, rng)
                        submit(make_child(p1, p2, rng))
    return time.perf_counter() - t, cost / k_per_ms / 1000, max(fits)


def part3(k_per_ms):
    S = PART3_S
    print(f"Part 3. Heterogeneous costs: Tf = {PART3_TF} ms x U[0.1, 1.9], S = {S}, n = {PART3_N}, "
          f"{PART3_TOTAL} evaluations; median of 5 alternating repetitions")
    walls = {"synchronous": [], "asynchronous": []}
    with ProcessPoolExecutor(S) as ex:
        list(ex.map(fitness_only, [([0] * L, 0)] * (4 * S)))  # warm-up
        for _ in range(5):
            for mode in walls:
                wall, busy, best = run_mode(ex, mode, k_per_ms)
                walls[mode].append((wall, busy, best))
    for mode, runs in walls.items():
        wall = statistics.median(r[0] for r in runs)
        busy = runs[0][1]
        print(f"  {mode:12s}: wall {wall:.3f} s, evaluation work {busy:.2f} s, "
              f"utilization {busy / (S * wall):.2f}, best fitness {runs[0][2]}")
    ratio = statistics.median(walls["asynchronous"][i][0] / walls["synchronous"][i][0] for i in range(5))
    print(f"  asynchronous / synchronous wall time (median of paired ratios): {ratio:.2f}")


def main():
    print(f"{platform.processor()}; os.cpu_count() = {os.cpu_count()}; Python {platform.python_version()}")
    k_per_ms = calibrate()
    print(f"calibration: {k_per_ms:.0f} loop iterations per ms on one core")
    print()
    part12(k_per_ms)
    part3(k_per_ms)


if __name__ == "__main__":
    main()
