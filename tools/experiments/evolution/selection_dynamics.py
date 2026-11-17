"""Selection, drift and heritability in numbers.

Article: natural-selection-for-computer-scientists.

1. Deterministic haploid selection. Two types, A with fitness 1 + s and a with fitness 1.
   With A at frequency p, mean fitness is wbar = 1 + s p, and the next generation has
   p' = p (1 + s) / wbar. The odds p / (1 - p) grow by the factor 1 + s per generation, so
   p_t / (1 - p_t) = (1 + s)^t p_0 / (1 - p_0). Worked for s = 0.1 and p_0 = 0.01.
2. The same question inside an EA population of N = 50 holding one copy of a string with one
   extra 1 (fitness 51 against 50, so s = 0.02): generations to go from 1/50 to 49/50 in
   expectation under fitness-proportional selection (p' = 51 p / (50 + p)) and under binary
   tournament selection (p' = 1 - (1 - p)^2, since A wins unless both entrants are a).
3. Wright-Fisher model with selection: N haploid individuals; each generation the number of
   A is Binomial(N, p (1 + s) / (1 + s p)). Starting from one copy of A, we estimate the
   probability that A is fixed, for N = 10, 50, 200 and s from -0.04 to 0.1, in 30 seeded
   batches of 2,000 populations (median and IQR over batches), and compare with the diffusion
   approximation u = (1 - exp(-2 N s p0)) / (1 - exp(-2 N s)), p0 = 1/N (u = p0 when s = 0).
4. Trajectories for a figure: 20 populations each at N = 20 and N = 500, s = 0.05, p0 = 0.1.
5. The breeder's equation R = h^2 S on a noisy OneMax. A genotype is 100 bits; its genetic
   value g is the number of ones; the measured fitness is z = g + e, with e ~ Normal(0, sigma^2)
   drawn independently at each evaluation. Population 1,000, initialized uniformly, so the
   variance of g is 100/4 = 25, and h^2 = 25 / (25 + sigma^2). Truncation selection keeps the
   better half by z; 1,000 children are made by uniform crossover of random pairs of selected
   parents (no mutation) and measured again. S = mean z of the selected - mean z of the
   population; R = mean z of the children - mean z of the population. 30 seeded runs per sigma.

Run: python tools/experiments/evolution/selection_dynamics.py
"""
import math

import numpy as np

RUNS = 30


def haploid_step(p, s):
    return p * (1 + s) / (1 + s * p)


def deterministic_table(s=0.1, p0=0.01, ts=(0, 1, 2, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100)):
    rows, p = [], p0
    for t in range(max(ts) + 1):
        if t in ts:
            odds = (1 + s) ** t * p0 / (1 - p0)
            rows.append((t, p, 1 + s * p, odds / (1 + odds)))
        p = haploid_step(p, s)
    return rows


def generations_between(step, p0, p1):
    t, p = 0, p0
    while p < p1:
        p, t = step(p), t + 1
    return t


def wf_fixation(N, s, reps, rng):
    """Fraction of `reps` Wright-Fisher populations, each started with one A, in which A fixes."""
    k = np.ones(reps, dtype=np.int64)
    active = np.ones(reps, dtype=bool)
    while active.any():
        p = k[active] / N
        k[active] = rng.binomial(N, p * (1 + s) / (1 + s * p))
        active = (k > 0) & (k < N)
    return np.mean(k == N)


def kimura_u(N, s, p0=None):
    p0 = 1 / N if p0 is None else p0
    if s == 0:
        return p0
    return -math.expm1(-2 * N * s * p0) / -math.expm1(-2 * N * s)


S_GRID = (-0.04, -0.02, -0.01, 0.0, 0.01, 0.02, 0.04, 0.06, 0.08, 0.1)
N_GRID = (10, 50, 200)


def fixation_table(batch=2000):
    out = {}
    for N in N_GRID:
        for j, s in enumerate(S_GRID):
            est = [wf_fixation(N, s, batch, np.random.default_rng(10_000 * N + 100 * j + r))
                   for r in range(RUNS)]
            q1, med, q3 = np.percentile(est, [25, 50, 75])
            out[(N, s)] = (med, q1, q3, kimura_u(N, s))
    return out


def trajectories(N, s=0.05, p0=0.1, reps=20, gens=200, seed=7):
    rng = np.random.default_rng(seed + N)
    P = np.empty((reps, gens + 1))
    P[:, 0] = p0
    k = np.full(reps, round(p0 * N))
    for t in range(1, gens + 1):
        p = k / N
        k = rng.binomial(N, p * (1 + s) / (1 + s * p))
        P[:, t] = k / N
    det = [p0]
    for _ in range(gens):
        det.append(haploid_step(det[-1], s))
    return P, np.array(det)


def breeder(sigma, seed, L=100, pop=1000):
    rng = np.random.default_rng(seed)
    G = rng.integers(0, 2, size=(pop, L))
    g = G.sum(1)
    z = g + rng.normal(0, sigma, pop)
    keep = np.argsort(-z, kind="stable")[: pop // 2]
    S = z[keep].mean() - z.mean()
    a = keep[rng.integers(0, len(keep), pop)]
    b = keep[rng.integers(0, len(keep), pop)]
    mask = rng.integers(0, 2, size=(pop, L)).astype(bool)
    child = np.where(mask, G[a], G[b])
    zc = child.sum(1) + rng.normal(0, sigma, pop)
    R = zc.mean() - z.mean()
    h2_pred = g.var() / z.var() if sigma > 0 else 1.0
    return S, R, h2_pred


if __name__ == "__main__":
    print("1. Haploid selection, s = 0.1, p0 = 0.01  (t, p_t, wbar_t, closed form)")
    for t, p, w, closed in deterministic_table():
        print(f"  t={t:3d}  p={p:.4f}  wbar={w:.4f}  closed form {closed:.4f}")
    t50 = generations_between(lambda p: haploid_step(p, 0.1), 0.01, 0.5)
    t99 = generations_between(lambda p: haploid_step(p, 0.1), 0.01, 0.99)
    print(f"  generations to pass 0.5: {t50}; to pass 0.99: {t99}; "
          f"formula ln(99*99)/ln(1.1) = {math.log(99 * 99) / math.log(1.1):.1f}")

    print("\n2. One extra 1 in a population of 50, from p = 1/50 to 49/50")
    prop = generations_between(lambda p: 51 * p / (50 + p), 1 / 50, 49 / 50)
    tour = generations_between(lambda p: 1 - (1 - p) ** 2, 1 / 50, 49 / 50)
    print(f"  fitness-proportional (s = 1/50): {prop} generations; "
          f"formula ln(49*49)/ln(1.02) = {math.log(49 * 49) / math.log(1.02):.1f}")
    print(f"  binary tournament: {tour} generations")
    p = 1 / 50
    seq = [p]
    for _ in range(tour):
        p = 1 - (1 - p) ** 2
        seq.append(p)
    print("  tournament sequence: " + ", ".join(f"{x:.3f}" for x in seq))
    print(f"  per-generation factor at small p: proportional 1.02, tournament 2 - p")

    print("\n3. Wright-Fisher fixation probability of one new copy (median [IQR] of 30 batches of"
          " 2,000) vs diffusion approximation")
    tab = fixation_table()
    for N in N_GRID:
        print(f"  N = {N}")
        for s in S_GRID:
            med, q1, q3, u = tab[(N, s)]
            print(f"    s={s:+.2f}  Ns={N * s:+6.1f}  sim {med:.4f} [{q1:.4f}, {q3:.4f}]  "
                  f"diffusion {u:.4f}  1/N {1 / N:.4f}  2s {2 * s:+.3f}")

    print("\n4. Trajectories (s = 0.05, p0 = 0.1, 20 populations, 200 generations)")
    for N in (20, 500):
        P, det = trajectories(N)
        fixed = int((P[:, -1] == 1).sum())
        lost = int((P[:, -1] == 0).sum())
        print(f"  N={N}: fixed {fixed}, lost {lost}, still segregating {20 - fixed - lost}; "
              f"deterministic p at t=50: {det[50]:.3f}; mean simulated p at t=50: {P[:, 50].mean():.3f}; "
              f"diffusion fixation probability from p0 = 0.1: {kimura_u(N, 0.05, 0.1):.3f}")

    print("\n5. Breeder's equation on noisy OneMax (median [IQR] over 30 runs)")
    for sigma in (0.0, 5.0, 10.0):
        res = [breeder(sigma, 500 + r) for r in range(RUNS)]
        S = np.array([x[0] for x in res])
        R = np.array([x[1] for x in res])
        h2 = np.array([x[2] for x in res])
        ratio = R / S
        q = lambda v: "{:.3f} [{:.3f}, {:.3f}]".format(*np.percentile(v, [50, 25, 75]))
        print(f"  sigma={sigma:4.1f}: h2 = 25/(25+sigma^2) = {25 / (25 + sigma ** 2):.3f}; sample h2 {q(h2)}; "
              f"S {q(S)}; R {q(R)}; R/S {q(ratio)}")
    print(f"  truncation to the better half: S = i sigma_z with i = phi(0)/0.5 = "
          f"{math.exp(0) / math.sqrt(2 * math.pi) / 0.5:.4f}")

    print('\n== Reference pass (Nov 2026)')
    # Closed form: 1 - p' = (1 - p)/(1 + sp), and the odds are multiplied by 1 + s.
    for p in (0.01, 0.2, 0.5, 0.9):
        for s in (0.02, 0.05, 0.1, 0.2):
            p1 = haploid_step(p, s)
            assert abs((1 - p1) - (1 - p) / (1 + s * p)) < 1e-14
            assert abs(p1 / (1 - p1) - (1 + s) * p / (1 - p)) < 1e-12
    # Example (half the advantage): ln 9801 / ln(1 + s) for s = 0.05 against s = 0.1.
    t10 = math.log(9801) / math.log(1.1)
    t05 = math.log(9801) / math.log(1.05)
    assert round(t10, 1) == 96.4 and round(t05, 1) == 188.4 and round(t05 / t10, 2) == 1.95
    print(f"  takeover 1% -> 99%: s = 0.1: {t10:.1f} generations; s = 0.05: {t05:.1f}; ratio {t05 / t10:.2f}")
    # Mean fitness: wbar' - wbar = Var(w)/wbar with Var(w) = sum p_i w_i^2 - wbar^2 (three types).
    ps, ws = [0.2, 0.5, 0.3], [1.0, 1.1, 1.3]
    wbar = sum(a * b for a, b in zip(ps, ws))
    nxt = [a * b / wbar for a, b in zip(ps, ws)]
    var = sum(a * b * b for a, b in zip(ps, ws)) - wbar ** 2
    assert abs(sum(a * b for a, b in zip(nxt, ws)) - wbar - var / wbar) < 1e-14
    # Truncation to the better half: S = sqrt(2/pi) sigma_z, sigma_z = sqrt(25 + sigma_e^2).
    i_half = math.sqrt(2 / math.pi)
    assert round(i_half, 3) == 0.798
    xs = np.linspace(0, 12, 1200001)
    phi = np.exp(-xs ** 2 / 2) / math.sqrt(2 * math.pi)
    integral = float(np.sum((xs[1:] * phi[1:] + xs[:-1] * phi[:-1]) / 2 * np.diff(xs)))
    assert abs(2 * integral - i_half) < 1e-8, integral
    pred = [round(i_half * math.sqrt(25 + se ** 2), 2) for se in (0, 5, 10)]
    assert pred == [3.99, 5.64, 8.92], pred
    print(f"  mean of the upper half of a standard normal: {i_half:.4f}; predicted S for sigma_e = 0, 5, 10: {pred}")
    # Diffusion: mean change, the solution of s u' + u''/(2N) = 0, and its three limits.
    for p in (0.1, 0.5, 0.9):
        for s in (0.01, 0.05):
            assert abs(haploid_step(p, s) - p - s * p * (1 - p) / (1 + s * p)) < 1e-15
    N, s, h = 50, 0.02, 1e-4
    for p in (0.1, 0.3, 0.7):
        u1 = (kimura_u(N, s, p + h) - kimura_u(N, s, p - h)) / (2 * h)
        u2 = (kimura_u(N, s, p + h) - 2 * kimura_u(N, s, p) + kimura_u(N, s, p - h)) / h ** 2
        assert abs(s * u1 + u2 / (2 * N)) < 1e-6, (p, u1, u2)
    assert kimura_u(N, s, 0.0) == 0 and abs(kimura_u(N, s, 1.0) - 1) < 1e-15
    assert abs(kimura_u(1000, 1e-9, 0.3) - 0.3) < 1e-6                 # neutral limit: u(p) -> p
    u_new = kimura_u(10 ** 6, 0.05)                                    # one copy, strong selection
    assert abs(u_new - (1 - math.exp(-0.1))) < 1e-12 and round(u_new, 1) == 0.1
    N, s = 200, -0.04                                                  # harmful, N|s| = 8
    exact = kimura_u(N, s)
    assert abs(exact / (2 * abs(s) * math.exp(-2 * N * abs(s))) - 1) < 0.05
    print(f"  one new copy with s = 0.05, N = 10^6: u = {u_new:.4f} (lost with probability {1 - u_new:.3f}); "
          f"harmful s = -0.04, N = 200: u = {exact:.3e} against 2|s|exp(-2N|s|) = "
          f"{2 * abs(s) * math.exp(-2 * N * abs(s)):.3e}")

    print('\n== Review (Nov 2026)')
    # The recursion against the closed form at every generation 0..100, not only the tabulated ones.
    p, worst = 0.01, 0.0
    for t in range(101):
        odds = 1.1 ** t * (0.01 / 0.99)
        worst = max(worst, abs(p - odds / (1 + odds)))
        p = haploid_step(p, 0.1)
    assert worst < 1e-12, worst
    print(f"  recursion against closed form, t = 0..100: largest difference {worst:.1e}")

    # The diffusion formula against the exact Wright-Fisher chain. The chain has states 0..N copies;
    # from i copies the next count is Binomial(N, q_i), q_i = p(1+s)/(1+sp), p = i/N. The fixation
    # probabilities solve u = T u with u(0) = 0, u(N) = 1.
    def exact_fixation(N, s):
        lg = [math.lgamma(k + 1) for k in range(N + 1)]
        T = np.zeros((N + 1, N + 1))
        for i in range(1, N):
            p = i / N
            q = p * (1 + s) / (1 + s * p)
            j = np.arange(N + 1)
            logc = lg[N] - np.array(lg)[j] - np.array(lg)[N - j]
            T[i] = np.exp(logc + j * math.log(q) + (N - j) * math.log(1 - q))
            assert abs(T[i].sum() - 1) < 1e-10
        A = np.eye(N - 1) - T[1:N, 1:N]
        return np.concatenate([[0.0], np.linalg.solve(A, T[1:N, N]), [1.0]])

    tab = fixation_table()
    gaps = {}
    for N, s in ((50, 0.02), (200, 0.02), (200, 0.1), (10, 0.1)):
        ex = exact_fixation(N, s)[1]
        dif = kimura_u(N, s)
        gaps[(N, s)] = dif - ex
        sim = tab[(N, s)][0]
        print(f"  N={N:3d} s={s:.2f}: N s^2 = {N * s * s:.2f}; exact chain {ex:.4f}; diffusion {dif:.4f} "
              f"(excess {dif - ex:+.4f}); simulation median {sim:.4f}")
        assert abs(sim - ex) < 0.006, (N, s, sim, ex)          # the simulation estimates the exact value
    ex = exact_fixation(200, 0.1)[1]
    assert round(ex, 3) == 0.176 and round(kimura_u(200, 0.1), 3) == 0.181
    assert round(ex, 4) == 0.1760 and round(gaps[(200, 0.1)], 4) == 0.0053
    assert round(100 * gaps[(200, 0.1)] / ex) == 3                            # the formula is 3% too high
    assert round(exact_fixation(50, 0.02)[1], 4) == 0.0451 and 0 < gaps[(50, 0.02)] < 0.0004
    assert abs(gaps[(200, 0.02)]) < 0.001                                     # N s^2 = 0.08
    # N = 20, s = 0.05, p0 = 0.1 (2 copies) and N = 500 (50 copies): the trajectory figure's cases.
    for N, shown in ((20, 0.210), (500, 0.993)):
        ex = exact_fixation(N, 0.05)[N // 10]
        print(f"  N={N}, s=0.05, p0=0.1: exact chain {ex:.4f}; diffusion {kimura_u(N, 0.05, 0.1):.4f}")
        assert round(kimura_u(N, 0.05, 0.1), 3) == shown
        assert round(ex, 3) == {20: 0.207, 500: 0.993}[N]

    # Noise slows the response without stopping it: R > 0 in every run, even at h^2 = 0.2.
    Rs = [breeder(10.0, 500 + r)[1] for r in range(RUNS)]
    assert min(Rs) > 0, min(Rs)
    print(f"  sigma_e = 10 (h^2 = 0.2): smallest response in {RUNS} runs = {min(Rs):.3f}")

    # Selection intensity for the best 500 of a finite sample of 1,000 standard normal values.
    rng = np.random.default_rng(2026)
    z = rng.standard_normal((40000, 1000))
    top = -np.partition(-z, 499, axis=1)[:, :500]
    inten = top.mean(axis=1) - z.mean(axis=1)
    se = inten.std() / math.sqrt(len(inten))
    print(f"  best 500 of 1,000: mean intensity {inten.mean():.4f} (standard error {se:.5f}); "
          f"infinite population {i_half:.4f}")
    assert se < 0.0003 and inten.mean() < i_half and round(float(inten.mean()), 3) == 0.797
    print("  all reference-pass assertions hold")
