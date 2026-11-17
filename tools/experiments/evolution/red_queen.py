"""Red Queen dynamics: a Lotka-Volterra analogy and a coevolving rock-paper-scissors game.

Article: red-queen-dynamics.

Part 1. Lotka-Volterra predator-prey equations (Lotka 1925, Volterra 1926), integrated with
the classical fourth-order Runge-Kutta method, step dt = 0.001, for 50 time units:

    dx/dt = alpha x - beta x y      (prey x)
    dy/dt = delta x y - gamma y     (predator y)

with alpha = 1.0, beta = 0.1, gamma = 1.5, delta = 0.075. The interior equilibrium is
(x*, y*) = (gamma/delta, alpha/beta) = (20, 10), and the quantity
    V(x, y) = delta x - gamma ln x + beta y - alpha ln y
is conserved along every orbit, so orbits are closed curves around the equilibrium
(neutral cycles: they neither spiral in nor out). For four starting points the script
prints the range of x and y, the period measured between successive prey maxima, the lag
from the first prey maximum to the next predator maximum, and the largest relative drift
of V (a check on the integrator). The small-oscillation period 2 pi / sqrt(alpha gamma) is
printed for comparison.

Part 2. One-population competitive coevolution on two zero-sum games. Payoffs are
antisymmetric, u(q, p) = -u(p, q), so u(p, p) = 0.

  rps   An individual is a mixed strategy p (a probability vector over rock, paper,
        scissors). u(p, q) = p^T A q with A = [[0, -1, 1], [1, 0, -1], [-1, 1, 0]]:
        paper beats rock, scissors beat paper, rock beats scissors. Intransitive. Unique
        Nash equilibrium (1/3, 1/3, 1/3).
  arms  A transitive control, a one-dimensional numbers game: an individual is a real
        number x, and u(x, y) = sign(x - y) (1 for a win, -1 for a loss, 0 for a tie).
        Larger is always better, so there is an open-ended arms race and no equilibrium.

Algorithm (both games; one population of N = 50, G = 300 generations):
  - initialization: rps, each individual drawn from Dirichlet(1, 1, 1);
    arms, each individual drawn uniformly from [0, 1);
  - evaluation: every individual plays every member of the population (itself included,
    which adds u(p, p) = 0); its subjective fitness is the mean payoff;
  - champion: the individual with the highest subjective fitness (lowest index on ties);
  - selection: binary tournament, N tournaments, two indices drawn uniformly with
    replacement, the fitter wins (the first drawn on ties);
  - mutation: Gaussian, sigma = 0.05, added to every component. rps: negative
    components are set to 0 and p is renormalized (if all three are 0, p is kept).
    No crossover, no elitism.

Measures, per generation g:
  - best subjective fitness: the champion's fitness against its own population (what a
    coevolutionary algorithm sees). The population's mean subjective fitness is exactly 0
    in both games, since the payoffs are antisymmetric;
  - an external measure the algorithm never sees. rps: the exploitability of the mean
    strategy m, max_q u(q, m) = max_j (A m)_j, the most a best-responding opponent could
    win against m; it is 0 exactly at the Nash equilibrium. arms: the mean genome value;
  - rps rotation: the angle of m - (1/3, 1/3, 1/3) in the plane of the simplex,
    unwrapped; the total change over the run divided by 2 pi is the number of turns the
    mean strategy makes around (1/3, 1/3, 1/3) (positive = rock -> paper -> scissors);
  - CIAO matrix (Cliff and Miller 1995): C[g, h] = u(champion at g, champion at h) for
    h <= g ("current individual vs ancestral opponents"). Positive = the current
    champion beats the ancestral one;
  - CIAO lag profile: the mean of C[g, g - k] over g = 100..299, for k = 1..40;
  - master tournament (Floreano and Nolfi 1997): master fitness of the champion at g is
    the mean of u(champion at g, champion at h) over all h = 0..G-1;
  - dominance tournament (Stanley and Miikkulainen 2004): the first champion is the first
    dominant strategy; a later champion becomes the next dominant strategy if it beats
    every earlier dominant strategy by more than 0.01.

Seed 0 is printed in detail. Then 30 seeded runs (seeds 0..29, one
numpy.random.default_rng(seed) per run and game) are summarized as median [Q1, Q3] of:
  - best subjective fitness, averaged over generations 100..299, 100..199 and 200..299;
  - the external measure (rps: exploitability averaged over generations 100..299;
    arms: mean genome value at generations 0 and 299);
  - rps: turns of the mean strategy around (1/3, 1/3, 1/3);
  - mean CIAO entry over all pairs h < g;
  - number of dominant strategies found, and the generation of the last one;
  - master fitness of the final champion minus that of the generation-0 champion.

Run:  python tools/experiments/evolution/red_queen.py
Optional:  --png  saves the seed-0 CIAO matrices to tools/experiments/evolution/out/
(requires matplotlib; the article does not use the images).
"""

import math
import sys
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------- Part 1: Lotka-Volterra

ALPHA, BETA, GAMMA, DELTA = 1.0, 0.1, 1.5, 0.075


def lv_rhs(state):
    x, y = state
    return np.array([ALPHA * x - BETA * x * y, DELTA * x * y - GAMMA * y])


def lv_invariant(x, y):
    return DELTA * x - GAMMA * math.log(x) + BETA * y - ALPHA * math.log(y)


def rk4(state, dt, steps):
    out = np.empty((steps + 1, 2))
    out[0] = state
    s = np.array(state, dtype=float)
    for i in range(steps):
        k1 = lv_rhs(s)
        k2 = lv_rhs(s + 0.5 * dt * k1)
        k3 = lv_rhs(s + 0.5 * dt * k2)
        k4 = lv_rhs(s + dt * k3)
        s = s + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        out[i + 1] = s
    return out


def local_maxima(series):
    return [i for i in range(1, len(series) - 1) if series[i - 1] < series[i] >= series[i + 1]]


def part1():
    dt, T = 0.001, 50.0
    steps = int(round(T / dt))
    print("Part 1. Lotka-Volterra, alpha=%.3g beta=%.3g gamma=%.3g delta=%.3g, RK4 dt=%g, T=%g"
          % (ALPHA, BETA, GAMMA, DELTA, dt, T))
    print("equilibrium (x*, y*) = (%.1f, %.1f); small-oscillation period 2*pi/sqrt(alpha*gamma) = %.3f"
          % (GAMMA / DELTA, ALPHA / BETA, 2 * math.pi / math.sqrt(ALPHA * GAMMA)))
    print("%-10s %-15s %-15s %-8s %-10s %-12s" % ("start", "prey x range", "pred y range", "period",
                                                    "lag x->y", "V drift"))
    for x0, y0 in [(10.0, 5.0), (15.0, 8.0), (19.0, 10.0), (20.0, 10.0)]:
        traj = rk4((x0, y0), dt, steps)
        x, y = traj[:, 0], traj[:, 1]
        v0 = lv_invariant(x0, y0)
        vdrift = max(abs(lv_invariant(a, b) - v0) for a, b in traj[::100]) / abs(v0)
        mx = local_maxima(x)
        my = local_maxima(y)
        if len(mx) >= 2:
            period = "%.3f" % (np.mean(np.diff(mx)) * dt)
            later = [j for j in my if j > mx[0]]
            lag = "%.3f" % ((later[0] - mx[0]) * dt) if later else "-"
        else:
            period, lag = "none", "-"
        print("%-10s %-15s %-15s %-8s %-10s %-12.2e" % (
            "(%g,%g)" % (x0, y0), "%.2f-%.2f" % (x.min(), x.max()), "%.2f-%.2f" % (y.min(), y.max()),
            period, lag, vdrift))
    print()


# ------------------------------------------------------- Part 2: coevolving strategies

N, G, SIGMA = 50, 300, 0.05
RPS = np.array([[0.0, -1.0, 1.0], [1.0, 0.0, -1.0], [-1.0, 1.0, 0.0]])
CENTRE = np.full(3, 1.0 / 3.0)
E1 = np.array([1.0, -1.0, 0.0]) / math.sqrt(2.0)     # orthonormal basis of the simplex plane
E2 = np.array([1.0, 1.0, -2.0]) / math.sqrt(6.0)


def payoff_matrix(game, P, Q):
    """u(P[i], Q[j]) for all i, j."""
    if game == "rps":
        return P @ RPS @ Q.T
    return np.sign(P[:, 0][:, None] - Q[:, 0][None, :])


def external(game, X):
    if game == "rps":
        return float(np.max(RPS @ X.mean(axis=0)))   # exploitability of the mean strategy
    return float(X[:, 0].mean())                       # mean genome value


def turns(means):
    d = means - CENTRE
    # pure rock is at +30 degrees, paper at +150, scissors at -90: rock -> paper -> scissors
    # is an increasing angle
    theta = np.unwrap(np.arctan2(d @ E2, d @ E1))
    return float((theta[-1] - theta[0]) / (2.0 * math.pi))


def tournament(rng, fit):
    idx = rng.integers(0, len(fit), size=(len(fit), 2))
    a, b = idx[:, 0], idx[:, 1]
    return np.where(fit[b] > fit[a], b, a)


def mutate(game, rng, P):
    Q = P + rng.normal(0.0, SIGMA, size=P.shape)
    if game != "rps":
        return Q
    Q = np.maximum(0.0, Q)
    s = Q.sum(axis=1)
    bad = s <= 0
    Q[bad] = P[bad]
    s[bad] = 1.0
    return Q / s[:, None]


def run(game, seed):
    rng = np.random.default_rng(seed)
    X = rng.dirichlet([1, 1, 1], size=N) if game == "rps" else rng.random((N, 1))
    champ, best, ext, means = [], [], [], []
    for g in range(G):
        f = payoff_matrix(game, X, X).mean(axis=1)
        c = int(np.argmax(f))
        champ.append(X[c].copy())
        best.append(float(f[c]))
        ext.append(external(game, X))
        means.append(X.mean(axis=0))
        X = mutate(game, rng, X[tournament(rng, f)])
    champ = np.array(champ)
    full = payoff_matrix(game, champ, champ)          # full[g, h] = u(champion g, champion h)
    master = full.mean(axis=1)
    lag = np.array([np.mean([full[g, g - k] for g in range(100, G)]) for k in range(1, 41)])
    dominant, dom_gens = [champ[0]], [0]
    for g in range(1, G):
        if np.all(payoff_matrix(game, champ[g][None, :], np.array(dominant))[0] > 0.01):
            dominant.append(champ[g])
            dom_gens.append(g)
    return dict(champ=champ, full=full, master=master, lag=lag, best=np.array(best),
                ext=np.array(ext), means=np.array(means), dom_gens=dom_gens)


def q(values):
    a = np.asarray(values, dtype=float)
    return "%.3f [%.3f, %.3f]" % (np.median(a), np.percentile(a, 25), np.percentile(a, 75))


def print_seed0(game, r):
    print("--- game: %s, seed 0 ---" % game)
    gens = list(range(240, 300, 4))
    print("CIAO matrix, C[g, h] = u(champion at g, champion at h), h <= g, generations %d..%d step 4"
          % (gens[0], gens[-1]))
    print("g\\h  " + "".join("%6d" % h for h in gens))
    for g in gens:
        print("%4d " % g + "".join("%6.2f" % r["full"][g, h] if h <= g else "%6s" % "." for h in gens))
    print("generation:            " + "".join("%6d" % g for g in gens))
    print("best subj. fitness:    " + "".join("%6.2f" % r["best"][g] for g in gens))
    label = "exploitability of m:  " if game == "rps" else "mean genome value:    "
    print(label + " " + "".join("%6.2f" % r["ext"][g] for g in gens))
    print("master fitness:        " + "".join("%6.2f" % r["master"][g] for g in gens))
    if game == "rps":
        print("mean strategy m (R, P, S) and champion (R, P, S):")
        for g in gens:
            m, c = r["means"][g], r["champ"][g]
            print("  g=%3d  %.2f %.2f %.2f   champion %.2f %.2f %.2f" % (g, m[0], m[1], m[2], c[0], c[1], c[2]))
        print("turns around (1/3, 1/3, 1/3) over the run: %.1f" % turns(r["means"]))
    print("CIAO lag profile, mean of C[g, g-k] over g=100..299, k=1..40:")
    for start in (0, 20):
        print("  k=%2d..%2d: " % (start + 1, start + 20)
              + " ".join("%5.2f" % x for x in r["lag"][start:start + 20]))
    d = r["dom_gens"]
    shown = d if len(d) <= 20 else d[:10] + ["..."] + d[-5:]
    print("dominant strategies: %d, found at generations %s" % (len(d), shown))
    print()


def save_png(results):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed; no PNG written")
        return
    out = Path(__file__).resolve().parent / "out"
    out.mkdir(exist_ok=True)
    for game, r in results.items():
        ciao = np.where(np.tri(G, dtype=bool), r["full"], np.nan)
        fig, ax = plt.subplots(figsize=(5, 4.5))
        im = ax.imshow(ciao, origin="lower", cmap="RdBu", vmin=-1, vmax=1)
        ax.set_xlabel("ancestral opponent generation h")
        ax.set_ylabel("current generation g")
        ax.set_title("CIAO, %s, seed 0" % game)
        fig.colorbar(im, ax=ax, label="u(champion g, champion h)")
        fig.tight_layout()
        path = out / ("ciao_%s.png" % game)
        fig.savefig(path, dpi=120)
        print("wrote", path)


def part2(png):
    print("Part 2. One-population coevolution, N=%d, G=%d, binary tournament, Gaussian mutation sigma=%.2f"
          % (N, G, SIGMA))
    print()
    seed0 = {}
    for game in ("rps", "arms"):
        seed0[game] = run(game, 0)
        print_seed0(game, seed0[game])
    below = np.tri(G, k=-1, dtype=bool)                 # pairs h < g
    print("30 seeded runs (seeds 0..29), median [Q1, Q3]")
    for game in ("rps", "arms"):
        best, best1, best2, ext0, ext, trn, ciao, ndom, lastdom, mgain = ([] for _ in range(10))
        for seed in range(30):
            r = seed0[game] if seed == 0 else run(game, seed)
            best.append(r["best"][100:].mean())
            best1.append(r["best"][100:200].mean())
            best2.append(r["best"][200:].mean())
            ext0.append(r["ext"][0])
            ext.append(r["ext"][100:].mean() if game == "rps" else r["ext"][-1])
            trn.append(turns(r["means"]) if game == "rps" else float("nan"))
            ciao.append(r["full"][below].mean())
            ndom.append(len(r["dom_gens"]))
            lastdom.append(r["dom_gens"][-1])
            mgain.append(r["master"][-1] - r["master"][0])
        print("game: %s" % game)
        print("  best subjective fitness, mean over g=100..299:   %s" % q(best))
        print("    over g=100..199:                               %s" % q(best1))
        print("    over g=200..299:                               %s" % q(best2))
        if game == "rps":
            print("  exploitability of m, mean over g=100..299:       %s" % q(ext))
            print("  turns around (1/3, 1/3, 1/3) over the run:       %s" % q(trn))
        else:
            print("  mean genome value at g=0:                        %s" % q(ext0))
            print("  mean genome value at g=299:                      %s" % q(ext))
        print("  mean CIAO entry, all pairs h < g:                %s" % q(ciao))
        print("  dominant strategies found:                       %s" % q(ndom))
        print("  generation of the last dominant strategy:        %s" % q(lastdom))
        print("  master fitness, final minus initial champion:    %s" % q(mgain))
    if png:
        save_png(seed0)


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    a, b, c, d = ALPHA, BETA, GAMMA, DELTA
    xs, ys = c / d, a / b
    # equilibrium, and V convex with its minimum there
    assert np.allclose(lv_rhs((xs, ys)), 0) and (xs, ys) == (20.0, 10.0)
    v0 = lv_invariant(xs, ys)
    rng = np.random.default_rng(0)
    for x, y in rng.uniform(0.5, 80, size=(1000, 2)):
        assert lv_invariant(x, y) > v0 or (abs(x - xs) < 1e-9 and abs(y - ys) < 1e-9)
        # dV/dt = (delta - gamma/x) dx/dt + (beta - alpha/y) dy/dt = 0
        dx, dy = lv_rhs((x, y))
        assert abs((d - c / x) * dx + (b - a / y) * dy) < 1e-9
    # linearization: du/dt = -(beta gamma / delta) v, dv/dt = (alpha delta / beta) u,
    # so u'' = -alpha gamma u; compare with a finite-difference Jacobian
    h = 1e-6
    J = np.column_stack([(lv_rhs((xs + h, ys)) - lv_rhs((xs - h, ys))) / (2 * h),
                         (lv_rhs((xs, ys + h)) - lv_rhs((xs, ys - h))) / (2 * h)])
    assert np.allclose(J, [[0, -b * c / d], [a * d / b, 0]], atol=1e-6)
    assert abs((-b * c / d) * (a * d / b) + a * c) < 1e-12
    eig = np.linalg.eigvals(J)
    assert np.allclose(sorted(abs(eig.imag)), [math.sqrt(a * c)] * 2, atol=1e-6)
    period = 2 * math.pi / math.sqrt(a * c)
    assert round(period, 3) == 5.130 and round(period / 4, 2) == 1.28
    print(f"  linearization: frequency sqrt(alpha gamma) = {math.sqrt(a * c):.4f}, period {period:.3f}, "
          f"quarter period {period / 4:.2f}")
    # prey self-limitation, alpha x (1 - x/K): V falls at the rate (alpha delta / K)(x - x*)^2
    # and the orbit from (10, 5) ends at the new equilibrium
    K = 100.0
    yk = (a / b) * (1 - xs / K)
    assert (xs, round(yk, 12)) == (20.0, 8.0)

    def rhs(s):
        x, y = s
        return np.array([a * x * (1 - x / K) - b * x * y, d * x * y - c * y])

    def vk(x, y):
        return d * (x - xs * math.log(x)) + b * (y - yk * math.log(y))

    assert abs(d * (7.0 - xs * math.log(7.0)) + b * (3.0 - ys * math.log(3.0)) - lv_invariant(7.0, 3.0)) < 1e-12
    for x, y in rng.uniform(0.5, 80, size=(1000, 2)):
        dx, dy = rhs((x, y))
        dv = d * (1 - xs / x) * dx + b * (1 - yk / y) * dy
        assert abs(dv + (a * d / K) * (x - xs) ** 2) < 1e-9
    s, dt = np.array([10.0, 5.0]), 0.001
    v_prev = vk(*s)
    for i in range(int(round(200 / dt))):
        k1 = rhs(s)
        k2 = rhs(s + 0.5 * dt * k1)
        k3 = rhs(s + 0.5 * dt * k2)
        k4 = rhs(s + dt * k3)
        s = s + dt / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
        if i % 1000 == 999:
            v_now = vk(*s)
            assert v_now <= v_prev + 1e-12
            v_prev = v_now
    assert abs(s[0] - xs) < 0.001 and abs(s[1] - yk) < 0.001
    print(f"  self-limitation, K = {K:g}: equilibrium ({xs:g}, {yk:g}); orbit from (10, 5) at "
          f"t = 200 is ({s[0]:.6f}, {s[1]:.6f})")
    # LaSalle's hypotheses: V never increases along solutions from other starts either, the
    # solutions stay in the region V <= V(start), and they end at the equilibrium
    for start in ((60.0, 1.0), (2.0, 30.0), (20.0, 0.5)):
        s2 = np.array(start)
        v_start = v_last = vk(*s2)
        for i in range(int(round(300 / 0.002))):
            k1 = rhs(s2)
            k2 = rhs(s2 + 0.001 * k1)
            k3 = rhs(s2 + 0.001 * k2)
            k4 = rhs(s2 + 0.002 * k3)
            s2 = s2 + 0.002 / 6.0 * (k1 + 2 * k2 + 2 * k3 + k4)
            if i % 500 == 499:
                v_now = vk(*s2)
                assert v_now <= v_last + 1e-12 and v_now <= v_start and s2.min() > 0
                v_last = v_now
        assert abs(s2[0] - xs) < 1e-6 and abs(s2[1] - yk) < 1e-6, (start, s2)
    # on the line x = x* the prey derivative is -beta x* (y - y*), zero only at y = y*
    for y in (0.5, 4.0, 7.99, 8.01, 30.0):
        assert abs(rhs((xs, y))[0] + b * xs * (y - yk)) < 1e-12 and rhs((xs, y))[0] != 0
    assert abs(rhs((xs, yk))[0]) < 1e-12 and abs(rhs((xs, yk))[1]) < 1e-12
    print("  self-limitation: V non-increasing and convergence to (20, 8) from three more starts")
    # small cycles: u = cos(wt), v = (delta w / (beta gamma)) sin(wt) solves both linear equations
    w = math.sqrt(a * c)
    amp = d * w / (b * c)
    for t in np.linspace(0, 10, 41):
        u, v = math.cos(w * t), amp * math.sin(w * t)
        du, dv = -w * math.sin(w * t), amp * w * math.cos(w * t)
        assert abs(du + (b * c / d) * v) < 1e-12 and abs(dv - (a * d / b) * u) < 1e-12
    # periodicity without self-limitation: the orbit from (10, 5) returns to its start
    orbit = rk4((10.0, 5.0), 0.001, 6000)
    dist = np.hypot(orbit[1000:, 0] - 10.0, orbit[1000:, 1] - 5.0)
    k_ret = int(np.argmin(dist)) + 1000
    assert dist.min() < 0.005 and abs(k_ret * 0.001 - 5.480) < 0.001
    speed = np.hypot(*np.array([lv_rhs(p) for p in orbit[:k_ret:10]]).T)
    assert speed.min() > 0.5
    print(f"  orbit from (10, 5) returns to its start at t = {k_ret * 0.001:.3f}; "
          f"smallest speed on it {speed.min():.2f}")
    # exploitability of a mean strategy m: the largest of m_S - m_P, m_R - m_S, m_P - m_R
    A = np.array([[0, -1, 1], [1, 0, -1], [-1, 1, 0]], dtype=float)
    for m in rng.dirichlet(np.ones(3), size=200):
        assert abs((A @ m).max() - max(m[2] - m[1], m[0] - m[2], m[1] - m[0])) < 1e-12
    assert abs((A @ np.full(3, 1 / 3)).max()) < 1e-12 and (A @ np.array([1.0, 0, 0])).max() == 1
    # master fitness in a perfect arms race over G = 300 generations
    # (built from the win/tie/loss matrix: +1 against earlier champions, 0 against itself,
    # -1 against later ones; master fitness is the row mean)
    G = 300
    idx = np.arange(G)
    outcome = np.sign(idx[:, None] - idx[None, :]).astype(float)
    mf = outcome.mean(axis=1)
    assert all(abs(mf[g] - (2 * g - G + 1) / G) < 1e-12 for g in range(G))
    assert round(mf[0], 3) == -0.997 and round(mf[-1], 3) == 0.997
    assert abs((mf[-1] - mf[0]) - 598 / 300) < 1e-12 and round(598 / 300, 3) == 1.993
    print(f"  master fitness, perfect arms race: {mf[0]:.3f} to {mf[-1]:.3f}, difference {mf[-1] - mf[0]:.3f}")


if __name__ == "__main__":
    if "--reference" in sys.argv:        # the hand checks only, without the experiments
        reference_pass()
    else:
        part1()
        part2("--png" in sys.argv)
        reference_pass()
