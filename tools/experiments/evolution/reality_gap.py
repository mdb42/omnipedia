"""A reality gap in miniature: evolving a crawler gait in a nominal simulator and in a noisy one.

Article: evolutionary-robotics.

Robot. Three point masses on a line (a 1-D crawler), joined by two actuated springs. Spring j
(j = 1, 2) joins masses j and j+1 and pulls toward the rest length
    L_j(t) = L0 * (1 + A_j * sin(2 pi f t + phi_j)),   phi_1 = 0,
with force k * (x_{j+1} - x_j - L_j(t)) + c * (v_{j+1} - v_j). Each mass i feels ground
friction -mu_i * m_i * g * tanh(v_i / eps), a smoothed Coulomb law (eps = 0.01 m/s), so a
mass at rest grips the ground until the spring force exceeds its friction. Integration is
semi-implicit Euler with dt = 0.001 s for T = 4 s. Fitness is the displacement of the centre
of mass to the right, in centimetres.

Nominal parameters: m = 0.1 kg per mass, k = 50 N/m, c = 0.5 N s/m, L0 = 0.1 m,
mu = 0.4 per mass, g = 9.81 m/s^2.

Genome: 4 genes in [0, 1], mapped to f = 0.5 + 4.5 u1 Hz, A_1 = 0.3 u2, A_2 = 0.3 u3,
phi_2 = 2 pi u4.

"Reality". A fixed test set of 100 robots (numpy seed 12345). Each has every mass, each
friction coefficient and the stiffness k scaled by its own factor drawn uniformly from
[0.75, 1.25], [0.6, 1.4] and [0.75, 1.25] respectively, and each has an unmodelled actuator
lag: the commanded rest length passes through a first-order filter with time constant
30 ms before it reaches the spring. The first two simulators below do not model the lag.

Three evolutionary conditions (30 seeds each, numpy.random.default_rng(seed), seeds 0..29):
    nominal : each genome is evaluated once in the nominal simulator.
    noisy   : each genome's fitness is its mean displacement over K = 5 robots drawn fresh
              every generation (shared by the whole population in that generation) with
              mass, friction and stiffness factors drawn uniformly from [0.8, 1.2],
              [0.7, 1.3] and [0.8, 1.2]; no lag. This is the envelope-of-noise idea of
              Jakobi, Husbands and Harvey (1995) in its simplest form.
    noisy+lag : as noisy, and each drawn robot also gets an actuator lag with time constant
              drawn uniformly from [0, 0.06] s. The lag is now inside the envelope of noise.
GA: population 20, 40 generations; genomes uniform in [0, 1]^4 initially; elitism 1 (the
best genome is copied and re-evaluated with the new generation's robots); every other child is
a copy of a parent chosen by binary tournament (two drawn uniformly with replacement, fitter
wins, ties to the first), with Gaussian noise of SD 0.1 added to every gene, then clipped to
[0, 1]. No crossover. The reported genome is the best of the final generation.

For each run's genome we report: its displacement in the nominal simulator, its mean
displacement over the 100 "real" robots, and the 10th percentile over those robots.
Usage: python reality_gap.py
"""
import numpy as np

DT, T = 0.001, 4.0
STEPS = int(round(T / DT))
M0, K0, C0, L00, MU0, G, EPS = 0.1, 50.0, 0.5, 0.1, 0.4, 9.81, 0.01
TAU_LAG = 0.03


def decode(u):
    u = np.atleast_2d(u)
    f = 0.5 + 4.5 * u[:, 0]
    a1 = 0.3 * u[:, 1]
    a2 = 0.3 * u[:, 2]
    p2 = 2 * np.pi * u[:, 3]
    return f, a1, a2, p2


def simulate(u, mscale, muscale, kscale, tau, trace=None):
    """Vectorised over rows. u: (R, 4); mscale, muscale: (R, 3); kscale, tau: (R,).
    tau is the actuator lag time constant in seconds (0 means no lag).
    Returns centre-of-mass displacement in cm, shape (R,). If trace is a list, the mass
    positions (R, 3) are appended to it every 10 ms (for figures)."""
    f, a1, a2, p2 = decode(u)
    R = f.shape[0]
    m = M0 * mscale
    mu = MU0 * muscale
    k = K0 * kscale
    fric = mu * m * G
    x = np.tile(np.array([0.0, L00, 2 * L00]), (R, 1))
    v = np.zeros((R, 3))
    Lf = np.full((R, 2), L00)  # lagged rest lengths
    x0 = (m * x).sum(1) / m.sum(1)
    alpha = DT / (tau + DT)
    for s in range(STEPS):
        t = s * DT
        L1 = L00 * (1 + a1 * np.sin(2 * np.pi * f * t))
        L2 = L00 * (1 + a2 * np.sin(2 * np.pi * f * t + p2))
        Lf[:, 0] += alpha * (L1 - Lf[:, 0])
        Lf[:, 1] += alpha * (L2 - Lf[:, 1])
        L1, L2 = Lf[:, 0], Lf[:, 1]
        s1 = k * (x[:, 1] - x[:, 0] - L1) + C0 * (v[:, 1] - v[:, 0])
        s2 = k * (x[:, 2] - x[:, 1] - L2) + C0 * (v[:, 2] - v[:, 1])
        F = np.empty((R, 3))
        F[:, 0] = s1
        F[:, 1] = -s1 + s2
        F[:, 2] = -s2
        F -= fric * np.tanh(v / EPS)
        v += DT * F / m
        x += DT * v
        if trace is not None and (s + 1) % 10 == 0:
            trace.append(x.copy())
    xc = (m * x).sum(1) / m.sum(1)
    return 100.0 * (xc - x0)


def draw_robots(rng, n, mlo, mhi, ulo, uhi, klo, khi, tlo=0.0, thi=0.0):
    ms = rng.uniform(mlo, mhi, (n, 3))
    mus = rng.uniform(ulo, uhi, (n, 3))
    ks = rng.uniform(klo, khi, n)
    taus = rng.uniform(tlo, thi, n) if thi > 0 else np.zeros(n)
    return (ms, mus, ks, taus)


def evaluate_batch(pop_all, robots_all):
    """pop_all: list over runs of (P, 4) arrays; robots_all: list over runs of robot tuples
    (each with K robots). Returns list over runs of (P,) mean displacements."""
    rows_u, rows_m, rows_mu, rows_k, rows_t, shapes = [], [], [], [], [], []
    for pop, (ms, mus, ks, ts) in zip(pop_all, robots_all):
        P, K = pop.shape[0], ks.shape[0]
        rows_u.append(np.repeat(pop, K, axis=0))
        rows_m.append(np.tile(ms, (P, 1)))
        rows_mu.append(np.tile(mus, (P, 1)))
        rows_k.append(np.tile(ks, P))
        rows_t.append(np.tile(ts, P))
        shapes.append((P, K))
    d = simulate(np.vstack(rows_u), np.vstack(rows_m), np.vstack(rows_mu),
                 np.concatenate(rows_k), np.concatenate(rows_t))
    out, i = [], 0
    for P, K in shapes:
        out.append(d[i:i + P * K].reshape(P, K).mean(1))
        i += P * K
    return out


NOMINAL = (np.ones((1, 3)), np.ones((1, 3)), np.ones(1), np.zeros(1))


def run_condition(cond, seeds, pop_size=20, gens=40, K=5, sd=0.1):
    rngs = [np.random.default_rng(s) for s in seeds]
    pops = [r.uniform(0, 1, (pop_size, 4)) for r in rngs]

    def robots_for(r):
        if cond == "nominal":
            return NOMINAL
        if cond == "noisy":
            return draw_robots(r, K, 0.8, 1.2, 0.7, 1.3, 0.8, 1.2)
        return draw_robots(r, K, 0.8, 1.2, 0.7, 1.3, 0.8, 1.2, 0.0, 0.06)

    robots = [robots_for(r) for r in rngs]
    fits = evaluate_batch(pops, robots)
    for g in range(gens):
        new_pops = []
        for r, pop, fit in zip(rngs, pops, fits):
            best = pop[int(np.argmax(fit))].copy()
            children = [best]
            for _ in range(pop_size - 1):
                i, j = r.integers(0, pop_size, 2)
                parent = pop[i] if fit[i] >= fit[j] else pop[j]
                children.append(np.clip(parent + r.normal(0, sd, 4), 0, 1))
            new_pops.append(np.array(children))
        pops = new_pops
        robots = [robots_for(r) for r in rngs]
        fits = evaluate_batch(pops, robots)
    return [pop[int(np.argmax(fit))] for pop, fit in zip(pops, fits)]


CONDS = ("nominal", "noisy", "noisy+lag")


def main():
    seeds = list(range(30))
    ms, mus, ks, _ = draw_robots(np.random.default_rng(12345), 100,
                                 0.75, 1.25, 0.6, 1.4, 0.75, 1.25)
    real = (ms, mus, ks, np.full(100, TAU_LAG))
    real_nolag = (ms, mus, ks, np.zeros(100))
    lag_only = (np.ones((1, 3)), np.ones((1, 3)), np.ones(1), np.full(1, TAU_LAG))

    def per_robot(G, robots):
        ms_, mus_, ks_, ts_ = robots
        P, Kt = G.shape[0], ks_.shape[0]
        return simulate(np.repeat(G, Kt, axis=0), np.tile(ms_, (P, 1)), np.tile(mus_, (P, 1)),
                        np.tile(ks_, P), np.tile(ts_, P)).reshape(P, Kt)

    results = {}
    for cond in CONDS:
        G = np.array(run_condition(cond, seeds))
        sim = per_robot(G, NOMINAL)[:, 0]
        d = per_robot(G, real)
        results[cond] = (G, sim, d.mean(1), np.percentile(d, 10, axis=1),
                         per_robot(G, real_nolag).mean(1), per_robot(G, lag_only)[:, 0])

    def q(a):
        return "%.2f [%.2f, %.2f]" % (np.median(a), np.percentile(a, 25), np.percentile(a, 75))

    print("Displacement in cm over 4 s; median [Q1, Q3] over 30 runs")
    for cond in CONDS:
        G, sim, rm, rp, rnl, lo = results[cond]
        f, a1, a2, p2 = decode(G)
        print(f"\n{cond}:")
        print("  nominal simulator      :", q(sim))
        print("  reality, mean          :", q(rm))
        print("  reality, 10th pct      :", q(rp))
        print("  reality mean / sim     :", q(rm / sim))
        print("  variation only, no lag :", q(rnl))
        print("  nominal plus lag only  :", q(lo))
        print("  gait frequency (Hz)    :", q(f))
        print("  amplitudes A1, A2      :", q(a1), q(a2))
    # runs of different conditions are independent, so compare all 30 x 30 cross-pairs
    rn = results["nominal"][2]
    for cond in CONDS[1:]:
        rr = results[cond][2]
        print("\nreality mean, %s minus nominal, median over the 900 cross-pairs of runs: %.2f"
              % (cond, np.median(rr[:, None] - rn[None, :])))
        print("share of cross-pairs in which the %s gait does better in reality: %.3f"
              % (cond, np.mean(rr[:, None] > rn[None, :])))


if __name__ == "__main__":
    main()
