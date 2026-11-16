"""Island model dynamics: topology, takeover curves, diversity over time, punctuated equilibria.

Article: island-model-genetic-algorithms. Builds on island_model.py (same GA, same problems,
same seeds 0..29) and records what that script only summarizes.

Part 1. Topologies of 8 islands: unidirectional ring, bidirectional ring, 2 x 4 torus (each
island linked to its four grid neighbours with wraparound; on a side of length 2 the two
vertical neighbours coincide, so the degree is 3), 3-dimensional hypercube, fully connected.
Prints the in-degree, the diameter (longest shortest path, by breadth-first search) and the
number of migrants an island receives per migration event when every source sends one.

Part 2. Takeover with migration on each topology, as in island_model.py part 2: 256
individuals in 8 islands of 32, selection only (binary tournament within the island, the
slot takes the winner if strictly fitter), one individual of fitness 1 in a random slot.
Every tau generations every island that holds the best sends one copy along each of its
outgoing links, replacing a member of fitness 0 if the destination has one. Records the
proportion of the best per generation. tau = 5 on every topology, and tau = 1, 5, 20 on
the unidirectional ring (the article's table); also the panmictic population and the
cellular L5 grids 16 x 16 and 4 x 64 of island_model.py. Median [Q1, Q3] takeover time over
30 seeds, and the median takeover curve (written to data/island_takeover.json).
For the ring with tau = 1, 5, 20 the takeover times equal island_model.py's (same RNG calls).

Part 3. Diversity and the best value over time on Rastrigin (island_model.py's encoding and
GA): panmictic, isolated, ring tau = 5, ring tau = 25 and fully connected tau = 1, 30 seeds.
Per generation: gene diversity H over all 240 individuals and the best value (lowest f).
Median curves are written to data/island_curves.json.

Part 4. Punctuated equilibria on Rastrigin, ring tau = 25 (migration after generations 25,
50, ..., 250). For each island and generation g = 26..250 the "search improvement" is the
event that the best value in the island after the generation's selection and variation is
better than before it (so improvements brought by arriving migrants are not counted; they
happen at the migration itself). Each improvement is binned by its phase, the number of
generations since the last migration (1..25). Reported per seed: the share of improvements
in phases 1 to 5 (5 of 25 phases, so 0.2 if migration had no effect), and the share of
migration events that improved the receiving island's best directly. As a control, the
same phase binning applied to isolated islands (no migration; the phases are only labels).
Median [Q1, Q3] over 30 seeds. Also seed 0's per-island best values for the figure.

Reference pass (Nov 2026). The takeover rule "diameter x tau + fill time" out of sample: every
topology at tau = 2, 3, 10, 20 (30 seeds, median and quartiles; nothing written to data/),
and hand checks with asserts, which read part 2's medians from data/island_takeover.json.

Run: python tools/experiments/evolution/island_dynamics.py  (about two minutes, all cores)
     python tools/experiments/evolution/island_dynamics.py --reference  (the reference pass only)
"""
import json
import os
from collections import deque
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import island_model as im

DATA = Path(__file__).resolve().parent / "data"
M = 8

TOPOLOGIES = {
    "unidirectional ring": [[(i - 1) % M] for i in range(M)],
    "bidirectional ring": [[(i - 1) % M, (i + 1) % M] for i in range(M)],
}


def torus_in(i, rows=2, cols=4):
    r, c = divmod(i, cols)
    nb = {((r - 1) % rows) * cols + c, ((r + 1) % rows) * cols + c,
          r * cols + (c - 1) % cols, r * cols + (c + 1) % cols}
    nb.discard(i)
    return sorted(nb)


TOPOLOGIES["2 x 4 torus"] = [torus_in(i) for i in range(M)]
TOPOLOGIES["hypercube"] = [[i ^ (1 << k) for k in range(3)] for i in range(M)]
TOPOLOGIES["fully connected"] = [[j for j in range(M) if j != i] for i in range(M)]


def diameter(sources):
    out = [[] for _ in range(M)]
    for i, src in enumerate(sources):
        for j in src:
            out[j].append(i)
    worst = 0
    for s in range(M):
        dist = {s: 0}
        dq = deque([s])
        while dq:
            u = dq.popleft()
            for v in out[u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    dq.append(v)
        worst = max(worst, max(dist.values()))
    return worst


def part1():
    print("Part 1. Topologies of 8 islands")
    for name, src in TOPOLOGIES.items():
        print(f"  {name:20s} in-degree {len(src[0])}, diameter {diameter(src)}")
    print("  Deterministic takeover within one deme (infinite-population recursion of the rule"
          " in part 2): the unfilled share q becomes q^3 each generation")
    for n in (32, 256):
        qv, t, trace = 1 - 1 / n, 0, []
        while qv >= 1 / (2 * n):
            qv = qv ** 3
            t += 1
            trace.append(1 - qv)
        print(f"    n = {n}: share of the best " + ", ".join(f"{x:.3f}" for x in trace)
              + f"; below half an individual missing after {t} generations")
    print()


# ------------------------------------------------------------ takeover with curves

def takeover_curve(args):
    kind, param, seed = args
    rng = np.random.default_rng(seed)
    n = 256
    fit = np.zeros(n, dtype=np.int8)
    fit[rng.integers(n)] = 1
    size = n // M
    if kind == "island":
        topo, tau = param
        sources = TOPOLOGIES[topo]
        isl = np.arange(n) // size
    elif kind == "cellular":
        rows, cols = param
        r, c = np.divmod(np.arange(n), cols)
        neigh = np.stack([r * cols + c, ((r - 1) % rows) * cols + c, ((r + 1) % rows) * cols + c,
                          r * cols + (c - 1) % cols, r * cols + (c + 1) % cols], axis=1)
    curve = [fit.mean()]
    g = 0
    while fit.min() == 0:
        g += 1
        if kind == "panmictic":
            a, b = rng.integers(0, n, n), rng.integers(0, n, n)
        elif kind == "island":
            base = isl * size
            a, b = base + rng.integers(0, size, n), base + rng.integers(0, size, n)
        else:
            a = neigh[np.arange(n), rng.integers(0, 5, n)]
            b = neigh[np.arange(n), rng.integers(0, 5, n)]
        fit = np.maximum(fit, np.maximum(fit[a], fit[b]))
        if kind == "island" and g % tau == 0:
            f = fit.reshape(M, size)
            has_best = f.max(axis=1) == 1
            new = f.copy()
            for i in range(M):           # island i receives from each of its sources
                for j in sources[i]:
                    if has_best[j] and new[i].min() == 0:
                        new[i, np.argmin(new[i])] = 1
            fit = new.reshape(-1)
        curve.append(fit.mean())
    return curve


TAKEOVER_CASES = [("panmictic", None, "panmictic"),
                  ("cellular", (16, 16), "cellular 16 x 16"),
                  ("cellular", (4, 64), "cellular 4 x 64")]
TAKEOVER_CASES += [("island", ("unidirectional ring", t), f"ring, tau = {t}") for t in (1, 5, 20)]
TAKEOVER_CASES += [("island", (topo, 5), f"{topo}, tau = 5") for topo in TOPOLOGIES
                   if topo != "unidirectional ring"]


def part2(pool):
    print("Part 2. Takeover time, 256 individuals, selection only, 30 seeds")
    out = {}
    for kind, param, label in TAKEOVER_CASES:
        curves = pool.map(takeover_curve, [(kind, param, s) for s in im.SEEDS])
        t = np.array([len(c) - 1 for c in curves])
        L = max(len(c) for c in curves)
        arr = np.array([c + [1.0] * (L - len(c)) for c in curves])
        q1, med, q3 = np.percentile(t, [25, 50, 75])
        extra = ""
        if kind == "island":
            d = diameter(TOPOLOGIES[param[0]])
            extra = f"   diameter {d}: diameter x tau = {d * param[1]}"
        print(f"  {label:32s} median {med:6.1f}  [{q1:.1f}, {q3:.1f}]{extra}")
        out[label] = {"median_curve": np.median(arr, axis=0).round(5).tolist(),
                      "times": t.tolist()}
    DATA.mkdir(exist_ok=True)
    (DATA / "island_takeover.json").write_text(json.dumps(out))
    print()


# ------------------------------------------------------------ GA with recording

def run_recorded(args):
    config, tau, seed = args
    length, fitness, _ = im.PROBLEMS["rastrigin"]
    rng = np.random.default_rng(seed)
    m = 1 if config == "panmictic" else M
    pop = rng.integers(0, 2, (m, im.TOTAL // m, length), dtype=np.uint8)
    fit = fitness(pop)
    H, best = [], []
    island_best = [fit.max(axis=1).copy()]
    improve = np.zeros((im.GENS + 1, m), dtype=bool)     # search improvement at generation g
    mig_gain = []
    for g in range(1, im.GENS + 1):
        before = fit.max(axis=1)
        pop, fit = im.generation(pop, fit, rng, fitness)
        after = fit.max(axis=1)
        improve[g] = after > before
        if config not in ("panmictic", "isolated") and g % tau == 0:
            im.migrate(pop, fit, rng, config)
            mig_gain.append(fit.max(axis=1) > after)
        island_best.append(fit.max(axis=1).copy())
        flat = pop.reshape(-1, length)
        p = flat.mean(axis=0)
        H.append(float(np.mean(2 * p * (1 - p))))
        best.append(float(-fit.max()))
    return dict(H=H, best=best, improve=improve, mig_gain=np.array(mig_gain),
                island_best=-np.array(island_best))


CURVE_CASES = [("panmictic", 0, "panmictic"), ("isolated", 0, "isolated"),
               ("ring", 5, "ring, tau = 5"), ("ring", 25, "ring, tau = 25"),
               ("complete", 1, "fully connected, tau = 1")]


def q(x):
    m, a, b = np.percentile(x, [50, 25, 75])
    return f"{m:.3f} [{a:.3f}, {b:.3f}]"


def part3_4(pool):
    print("Part 3. Rastrigin, median over 30 seeds of H and best value at selected generations")
    curves, runs = {}, {}
    for config, tau, label in CURVE_CASES:
        res = pool.map(run_recorded, [(config, tau, s) for s in im.SEEDS])
        runs[label] = res
        H = np.array([r["H"] for r in res])
        B = np.array([r["best"] for r in res])
        curves[label] = {"H": np.median(H, axis=0).round(5).tolist(),
                         "H_q1": np.percentile(H, 25, axis=0).round(5).tolist(),
                         "H_q3": np.percentile(H, 75, axis=0).round(5).tolist(),
                         "best": np.median(B, axis=0).round(5).tolist()}
        row = ", ".join(f"g{g}: H {np.median(H[:, g - 1]):.3f} best {np.median(B[:, g - 1]):.2f}"
                        for g in (10, 50, 100, 250))
        print(f"  {label:26s} {row}")
    print()
    print("Part 4. Punctuated equilibria, ring tau = 25 (control: isolated islands)")
    for label in ("ring, tau = 25", "isolated"):
        share = []
        for r in runs[label]:
            imp = r["improve"][26:]                      # generations 26..250
            phase = (np.arange(26, im.GENS + 1) - 1) % 25 + 1
            counts = np.array([imp[phase == k].sum() for k in range(1, 26)])
            share.append(counts[:5].sum() / counts.sum())
        print(f"  {label:16s} share of search improvements in the 5 generations after a "
              f"migration (0.2 if none): {q(share)}")
        if label.startswith("ring"):
            gain = [r["mig_gain"].mean() for r in runs[label]]
            print(f"  {'':16s} share of migration events that improved the receiving island's "
                  f"best directly: {q(gain)}")
            tot = [r["improve"][26:].sum() for r in runs[label]]
            print(f"  {'':16s} search improvements per run (8 islands, generations 26..250): "
                  f"{q(tot)}")
            seed0 = runs[label][0]["island_best"]
            curves["seed0_island_best_ring25"] = seed0.round(4).tolist()
            # by phase, pooled over seeds, for the figure
            allc = np.zeros(25)
            for r in runs[label]:
                imp = r["improve"][26:]
                phase = (np.arange(26, im.GENS + 1) - 1) % 25 + 1
                allc += np.array([imp[phase == k].sum() for k in range(1, 26)])
            curves["phase_counts_ring25"] = allc.tolist()
            print(f"  {'':16s} improvements by phase, pooled over seeds: {allc.astype(int).tolist()}")
        else:
            allc = np.zeros(25)
            for r in runs[label]:
                imp = r["improve"][26:]
                phase = (np.arange(26, im.GENS + 1) - 1) % 25 + 1
                allc += np.array([imp[phase == k].sum() for k in range(1, 26)])
            curves["phase_counts_isolated"] = allc.tolist()
            print(f"  {'':16s} improvements by phase, pooled over seeds: {allc.astype(int).tolist()}")
    (DATA / "island_curves.json").write_text(json.dumps(curves))


def fill_time(n, copies):
    """Generations of the recursion q -> q^3 until less than half an individual is unfilled."""
    qv, t = 1 - copies / n, 0
    while qv >= 1 / (2 * n):
        qv = qv ** 3
        t += 1
    return t


def graph_diameter(nodes, neighbours):
    worst = 0
    for s in nodes:
        dist = {s: 0}
        dq = deque([s])
        while dq:
            u = dq.popleft()
            for v in neighbours(u):
                if v not in dist:
                    dist[v] = dist[u] + 1
                    dq.append(v)
        worst = max(worst, max(dist.values()))
    return worst


def takeover_rule(name, tau):
    """The article's approximate rule: diameter x tau, plus the recursion's fill time for the
    number of copies the farthest island receives when the best individual first reaches it."""
    src = TOPOLOGIES[name]
    out = [[i for i in range(M) if j in src[i]] for j in range(M)]
    dist = {0: 0}
    dq = deque([0])
    while dq:
        u = dq.popleft()
        for v in out[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                dq.append(v)
    d = max(dist.values())
    copies = min(sum(1 for j in src[i] if dist[j] == d - 1) for i in range(M) if dist[i] == d)
    return d * tau + fill_time(32, copies)


EXTRA_TAUS = (2, 3, 10, 20)


def takeover_extra(pool):
    """The rule out of sample: every topology at tau = 2, 3, 10, 20 (30 seeds, median and
    quartiles of the takeover time). Nothing is written to data/."""
    print("Reference pass, takeover rule out of sample: 256 individuals, 8 islands of 32, 30 seeds")
    worst, meds = 0.0, {}
    for tau in EXTRA_TAUS:
        for name in TOPOLOGIES:
            curves = pool.map(takeover_curve, [("island", (name, tau), s) for s in im.SEEDS])
            t = np.array([len(c) - 1 for c in curves])
            q1, med, q3 = np.percentile(t, [25, 50, 75])
            pred = takeover_rule(name, tau)
            worst = max(worst, abs(med - pred))
            meds[(name, tau)] = (float(med), pred)
            print(f"  tau = {tau:2d}  {name:20s} median {med:6.1f}  [{q1:.2f}, {q3:.2f}]   rule {pred}")
    assert worst <= 1, worst
    assert sum(1 for m, p in meds.values() if m == p) == 14 and len(meds) == 20
    assert meds[("fully connected", 10)] == (16.0, 15) and meds[("fully connected", 20)] == (26.0, 25)
    assert meds[("fully connected", 2)] == (6.0, 7)
    assert meds[("2 x 4 torus", 3)] == (12.0, 13) and meds[("hypercube", 3)] == (12.0, 13)
    assert meds[("unidirectional ring", 2)] == (18.5, 19)
    print(f"  largest difference between a median and the rule: {worst:g} generations")
    print()


def reference_pass():
    import math
    print('\n== Reference pass (Nov 2026)')
    # takeover time of the recursion against the bound t > log_3(N ln(2N))
    for n, want, arg, bound in ((256, 7, 1597, 6.71), (32, 5, 133, 4.45)):
        x = n * math.log(2 * n)
        b = math.log(x, 3)
        assert round(x) == arg and round(b, 2) == bound
        assert abs(b - (math.log(n, 3) + math.log(math.log(2 * n), 3))) < 1e-12
        assert math.ceil(b) == want == fill_time(n, 1)
        print(f"  N = {n}: N ln(2N) = {x:.1f}, log_3 = {b:.2f}, recursion fills in {fill_time(n, 1)}")
    # one, two or three copies arriving in an island of 32
    fills = [fill_time(32, c) for c in (1, 2, 3)]
    assert fills == [5, 4, 4]
    print(f"  island of 32, 1/2/3 copies: filled after {fills} generations")
    # copies the farthest island receives when the best first reaches it (one per source
    # that already holds it), and diameter * tau + fill time against the measured medians
    out = {name: [[i for i in range(M) if j in src[i]] for j in range(M)]
           for name, src in TOPOLOGIES.items()}
    # the measured medians come from part 2's output, data/island_takeover.json
    taken = json.loads((DATA / "island_takeover.json").read_text())
    label = lambda name: "ring, tau = 5" if name == "unidirectional ring" else f"{name}, tau = 5"
    measured = {name: float(np.median(taken[label(name)]["times"])) for name in TOPOLOGIES}
    assert all(len(taken[label(name)]["times"]) == 30 for name in TOPOLOGIES)
    for name, src in TOPOLOGIES.items():
        dist = {0: 0}
        dq = deque([0])
        while dq:
            u = dq.popleft()
            for v in out[name][u]:
                if v not in dist:
                    dist[v] = dist[u] + 1
                    dq.append(v)
        d = max(dist.values())
        assert d == diameter(src)
        far = [i for i in range(M) if dist[i] == d]
        copies = min(sum(1 for j in src[i] if dist[j] == d - 1) for i in far)
        pred = takeover_rule(name, 5)
        assert pred == d * 5 + fill_time(32, copies)
        assert pred == measured[name], (name, pred, measured[name])
        print(f"  {name:20s} diameter {d}, copies at the farthest island {copies}, "
              f"predicted takeover {pred} (measured median {measured[name]:g})")
    # diameters: k x k torus 2 floor(k/2); hypercube of 2^d islands d
    for k in range(2, 8):
        nodes = [(r, c) for r in range(k) for c in range(k)]
        nb = lambda u, k=k: [((u[0] + 1) % k, u[1]), ((u[0] - 1) % k, u[1]),
                             (u[0], (u[1] + 1) % k), (u[0], (u[1] - 1) % k)]
        assert graph_diameter(nodes, nb) == 2 * (k // 2)
    for d in range(1, 8):
        assert graph_diameter(range(2 ** d), lambda u, d=d: [u ^ (1 << b) for b in range(d)]) == d
    print("  torus k x k (k = 2..7) and hypercube (d = 1..7) diameters agree with the formulas")
    # the deceptive example: nine subfunctions at 0000 (28) and one at 1111 (30)
    assert 9 * 28 + 30 == 282 and 10 * 28 == 280 and 10 * 30 == 300


def main():
    import sys
    if "--reference" in sys.argv:        # the hand checks and the short takeover runs only
        with Pool(os.cpu_count()) as pool:
            takeover_extra(pool)
        reference_pass()
        return
    part1()
    with Pool(os.cpu_count()) as pool:
        part2(pool)
        part3_4(pool)
        takeover_extra(pool)
    reference_pass()


if __name__ == "__main__":
    main()
