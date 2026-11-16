"""A reality gap in miniature: evolving a crawler gait in a nominal simulator and in a noisy one.

Article: evolutionary-robotics.

Robot. Three point masses on a line (a 1-D crawler), joined by two actuated springs. Spring j
(j = 1, 2) joins masses j and j+1 and pulls toward the rest length
    L_j(t) = L0 * (1 + A_j * sin(2 pi f t + phi_j)),   phi_1 = 0,
with force k * (x_{j+1} - x_j - L_j(t)) + c * (v_{j+1} - v_j).

Ground friction is anisotropic, as under a crawler with backward-pointing bristles or scales:
a mass sliding forward (+x) feels kinetic friction mu_f * m * g, a mass sliding backward feels
mu_b * m * g with mu_b = 4 mu_f. The law is smoothed Coulomb friction,
    F_i = -mu_i(v_i) * m_i * g * tanh(v_i / eps),  mu_i(v) = mu_f if v > 0 else mu_b,
with eps = 0.01 m/s. Because sliding backward costs four times as much as sliding forward, a
mass pushed back by a spring tends to stay put while its neighbour slides forward, and the
oscillation is rectified into net forward motion. (With symmetric friction, as in an earlier
version of this script, the chain only shifts in the first second and then oscillates in place.)

Integration is semi-implicit Euler with dt = 0.001 s for T = 10 s. Fitness is steady progress:
the mean velocity of the centre of mass to the right between t = 2 s and t = 10 s, in cm/s,
which excludes the start-up transient.

Nominal parameters: m = 0.1 kg per mass, k = 50 N/m, c = 0.5 N s/m, L0 = 0.1 m,
mu_f = 0.2 and mu_b = 0.8 per mass, g = 9.81 m/s^2.

Genome: 4 genes in [0, 1], mapped to f = 0.5 + 4.5 u1 Hz, A_1 = 0.3 u2, A_2 = 0.3 u3,
phi_2 = 2 pi u4.

"Reality". A fixed test set of 100 robots (numpy seed 12345). Each has every mass, each mass's
friction (both directions scaled by the same factor) and the stiffness k scaled by its own factor
drawn uniformly from [0.75, 1.25], [0.6, 1.4] and [0.75, 1.25] respectively, and each has an
unmodelled actuator lag: the commanded rest length passes through a first-order filter with
time constant 30 ms before it reaches the spring. The first two simulators below do not model
the lag.

Three evolutionary conditions (30 seeds each, numpy.random.default_rng(seed), seeds 0..29):
    nominal : each genome is evaluated once in the nominal simulator.
    noisy   : each genome's fitness is its mean velocity over K = 5 robots drawn fresh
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

For each run's genome we report: its velocity in the nominal simulator, its mean velocity over
the 100 "real" robots, and the 10th percentile over those robots.
Usage: python reality_gap.py
"""
import numpy as np

DT, T, T0 = 0.001, 10.0, 2.0
STEPS = int(round(T / DT))
STEP0 = int(round(T0 / DT))
M0, K0, C0, L00, G, EPS = 0.1, 50.0, 0.5, 0.1, 9.81, 0.01
MUF0, MUB0 = 0.2, 0.8  # kinetic friction sliding forward, backward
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
    Returns the mean velocity of the centre of mass between T0 and T in cm/s, shape (R,).
    If trace is a list, the mass positions (R, 3) are appended to it every 10 ms (figures)."""
    f, a1, a2, p2 = decode(u)
    R = f.shape[0]
    m = M0 * mscale
    k = K0 * kscale
    fric_f = MUF0 * muscale * m * G
    fric_b = MUB0 * muscale * m * G
    x = np.tile(np.array([0.0, L00, 2 * L00]), (R, 1))
    v = np.zeros((R, 3))
    Lf = np.full((R, 2), L00)  # lagged rest lengths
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
        F -= np.where(v > 0, fric_f, fric_b) * np.tanh(v / EPS)
        v += DT * F / m
        x += DT * v
        if s + 1 == STEP0:
            x0 = (m * x).sum(1) / m.sum(1)
        if trace is not None and (s + 1) % 10 == 0:
            trace.append(x.copy())
    xc = (m * x).sum(1) / m.sum(1)
    return 100.0 * (xc - x0) / (T - T0)


def draw_robots(rng, n, mlo, mhi, ulo, uhi, klo, khi, tlo=0.0, thi=0.0):
    ms = rng.uniform(mlo, mhi, (n, 3))
    mus = rng.uniform(ulo, uhi, (n, 3))
    ks = rng.uniform(klo, khi, n)
    taus = rng.uniform(tlo, thi, n) if thi > 0 else np.zeros(n)
    return (ms, mus, ks, taus)


def evaluate_batch(pop_all, robots_all):
    """pop_all: list over runs of (P, 4) arrays; robots_all: list over runs of robot tuples
    (each with K robots). Returns list over runs of (P,) mean velocities."""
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
        print("%s: slowest of the 30 x 100 gait-robot pairs in reality: %.1f cm/s"
              % (cond, d.min()))

    def q(a, d=1):
        m, lo, hi = np.median(a), np.percentile(a, 25), np.percentile(a, 75)
        return "%.*f [%.*f, %.*f]" % (d, m, d, lo, d, hi)

    print("Mean velocity from 2 s to 10 s in cm/s; median [Q1, Q3] over 30 runs")
    print("(velocities rounded to 0.1 cm/s)")
    for cond in CONDS:
        G, sim, rm, rp, rnl, lo = results[cond]
        f, a1, a2, p2 = decode(G)
        print(f"\n{cond}:")
        print("  nominal simulator      :", q(sim))
        print("  reality, mean          :", q(rm))
        print("  reality, 10th pct      :", q(rp))
        print("  reality mean / sim     :", q(rm / sim, 2))
        print("  variation only, no lag :", q(rnl))
        print("  nominal plus lag only  :", q(lo))
        print("  gait frequency (Hz)    :", q(f, 2))
        print("  amplitudes A1, A2      :", q(a1, 2), q(a2, 2))
        dphi = np.degrees(np.minimum(p2, 2 * np.pi - p2))
        print("  all 30 runs: smallest amplitude %.3f; phase within %.1f degrees of in phase;"
              " frequency %.2f to %.2f Hz"
              % (min(a1.min(), a2.min()), dphi.max(), f.min(), f.max()))
    # runs of different conditions are independent, so compare all 30 x 30 cross-pairs
    rn = results["nominal"][2]
    for cond in CONDS[1:]:
        rr = results[cond][2]
        print("\nreality mean, %s minus nominal, median over the 900 cross-pairs of runs: %.2f"
              % (cond, np.median(rr[:, None] - rn[None, :])))
        print("share of cross-pairs in which the %s gait does better in reality: %.3f"
              % (cond, np.mean(rr[:, None] > rn[None, :])))

    # Checks on the nominal winners (module globals are changed temporarily).
    global T, STEPS, T0, STEP0, MUF0, MUB0
    G = results["nominal"][0]
    T, STEPS, T0, STEP0 = 20.0, 20000, 10.0, 10000     # window 10 s to 20 s
    later = per_robot(G, NOMINAL)[:, 0]
    T, STEPS, T0, STEP0 = 10.0, 10000, 2.0, 2000       # back to the fitness window
    print("\nnominal winners, nominal simulator, mean velocity 10 s to 20 s:", q(later))
    MUF0 = MUB0 = 0.4
    sym = per_robot(G, NOMINAL)[:, 0]
    MUF0, MUB0 = 0.2, 0.8
    print("nominal winners with symmetric friction mu = 0.4 both ways (2 s to 10 s):", q(sym, 3))
    # lowest elastic mode of the free 3-mass chain: eigenvalues of (k/m) [[1,-1,0],[-1,2,-1],[0,-1,1]]
    w = np.sqrt(np.linalg.eigvalsh(K0 / M0 * np.array([[1, -1, 0], [-1, 2, -1], [0, -1, 1.0]])))
    print("undamped natural frequencies of the nominal chain (Hz):",
          ", ".join("%.2f" % x for x in w / (2 * np.pi)))
    tr = []
    simulate(G, np.ones((30, 3)), np.ones((30, 3)), np.ones(30), np.zeros(30), trace=tr)
    seg = 100 * np.diff(np.array(tr)[200:], axis=2)    # spring lengths in cm, t > 2 s
    print("nominal winners, spring lengths after 2 s: median min %.1f cm, median max %.1f cm"
          " (rest length %.0f cm, commanded range %.0f to %.0f cm)"
          % (np.median(seg.min(axis=(0, 2))), np.median(seg.max(axis=(0, 2))), 100 * L00,
             100 * L00 * 0.7, 100 * L00 * 1.3))
    # regime: elastic force against friction, and peak speeds of the masses (t > 2 s)
    g_acc = globals()["G"]                                # main's local G holds genomes
    pos = np.array(tr)[200:]                              # (time, run, mass) in m
    stretch = np.abs(np.diff(pos, axis=2) - L00).max(axis=(0, 2))
    speed = (np.abs(np.diff(pos, axis=0)) / 0.01).max(axis=(0, 2))
    print("nominal winners after 2 s: median peak |spring length - L0| %.1f cm, i.e. a spring"
          " force of about %.1f N against friction of %.2f N (forward) and %.2f N (backward)"
          " on one mass; median peak mass speed %.1f m/s"
          % (100 * np.median(stretch), K0 * np.median(stretch), MUF0 * M0 * g_acc, MUB0 * M0 * g_acc,
             np.median(speed)))
    fmed = np.median(decode(G)[0])
    wt = 2 * np.pi * fmed * TAU_LAG
    print("30 ms lag at %.2f Hz: amplitude gain %.3f, phase delay %.1f degrees, period %.0f ms"
          % (fmed, 1 / np.sqrt(1 + wt ** 2), np.degrees(np.arctan(wt)), 1000 / fmed))
    return decode(G)[0]


def reference_pass(nominal_freqs=None):
    """Checks for the article's derivations. nominal_freqs: the gait frequencies evolved by
    the 30 nominal runs (returned by main); without them (--reference-only) the comparison
    of the mode with the runs is skipped."""
    print('\n== Reference pass (Nov 2026)')
    # 1. Modes of three equal masses joined by two equal springs: m x'' = -K x.
    Kmat = K0 * np.array([[1.0, -1.0, 0.0], [-1.0, 2.0, -1.0], [0.0, -1.0, 1.0]])
    for shape, w2 in (((1, 1, 1), 0.0), ((1, 0, -1), K0 / M0), ((1, -2, 1), 3 * K0 / M0)):
        v = np.array(shape, dtype=float)
        assert np.allclose(Kmat @ v / M0, w2 * v)
    w1, w2 = np.sqrt(K0 / M0), np.sqrt(3 * K0 / M0)
    assert abs(w1 - 22.36) < 0.005 and abs(w2 - 38.73) < 0.005
    f1, f2 = w1 / (2 * np.pi), w2 / (2 * np.pi)
    assert round(f1, 2) == 3.56 and round(f2, 2) == 6.16
    assert np.allclose(sorted(np.linalg.eigvalsh(Kmat / M0)), [0.0, w1 ** 2, w2 ** 2], atol=1e-9)
    if nominal_freqs is None:
        print("(run without --reference-only to compare the mode with the evolved frequencies)")
    else:
        # the frequencies the 30 nominal runs evolved bracket the slower mode
        lo, hi = float(np.min(nominal_freqs)), float(np.max(nominal_freqs))
        assert lo < f1 < hi and hi - lo < 0.2, (lo, f1, hi)
        assert abs(float(np.median(nominal_freqs)) - f1) < 0.02
        print("evolved frequencies of the nominal runs: %.2f to %.2f Hz, median %.2f; mode %.2f Hz"
              % (lo, hi, np.median(nominal_freqs), f1))
    print("modes (1,1,1), (1,0,-1), (1,-2,1): 0, %.2f and %.2f rad/s = 0, %.2f and %.2f Hz"
          % (w1, w2, f1, f2))
    # 2. First-order lag of 30 ms at 3.55 Hz.
    wt = 2 * np.pi * 3.55 * TAU_LAG
    gain, phase = 1 / np.sqrt(1 + wt ** 2), np.degrees(np.arctan(wt))
    assert round(wt, 3) == 0.669 and round(100 * gain) == 83 and round(phase) == 34
    print("lag: 2 pi f tau = %.3f, gain %.3f, phase %.1f degrees" % (wt, gain, phase))
    # The part counts of the Sims-style body (21, and 29 with the leg limit raised) are
    # computed from the genotype by tools/figures/evolutionary-robotics.py (limit_variants).


if __name__ == "__main__":
    import sys
    reference_pass(None if "--reference-only" in sys.argv else main())
