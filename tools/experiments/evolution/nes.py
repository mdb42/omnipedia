"""Separable NES and an OpenAI-style evolution strategy, on benchmark functions and cart-pole.

Article: natural-evolution-strategies.

SNES (Wierstra et al. 2014, Algorithm 6, defaults from their Table 1), minimizing f in d dims:
  lambda = 4 + floor(3 ln d), eta_mu = 1, eta_sigma = (3 + ln d) / (5 sqrt d),
  utilities u_k = max(0, ln(lambda/2 + 1) - ln k) / sum_j max(0, ln(lambda/2 + 1) - ln j) - 1/lambda
  for the k-th best sample (they sum to zero);
  each generation: s_k ~ N(0, I), z_k = mu + sigma * s_k (elementwise sigma), sort by f,
  grad_mu = sum u_k s_k, grad_sigma = sum u_k (s_k^2 - 1),
  mu <- mu + eta_mu * sigma * grad_mu,  sigma <- sigma * exp(eta_sigma / 2 * grad_sigma).
OpenAI-style ES (Salimans et al. 2017, Algorithm 1 with antithetic sampling and a rank
transformation), maximizing a fitness F (F = -f for the benchmark functions):
  each iteration: P noise vectors eps_p ~ N(0, I); evaluate F(theta + sigma eps_p) and
  F(theta - sigma eps_p); replace the 2P values by centered ranks (rank r = 0..2P-1 mapped to
  r / (2P - 1) - 0.5, ties broken by order of evaluation); g = sum_p (c+_p - c-_p) eps_p / (2 P sigma);
  theta <- theta + alpha g.  sigma and alpha are fixed (no Adam, no weight decay).
All randomness comes from one np.random.default_rng(seed) per run; seeds 0..29.

Part A. Benchmarks in d = 10, start mu0 ~ U[-2, 2]^d, budget 100,000 evaluations, target
f <= 1e-8 (an evaluation counts at its position in the generation that first meets the target):
  sphere, axis-parallel ellipsoid sum 10^(6 (i-1)/(d-1)) x_i^2, and the same ellipsoid rotated by
  a fixed random rotation (seed 12345, as in cmaes.py). SNES starts with sigma = 1.2 in every
  coordinate. The OpenAI-style ES uses P = 5 pairs (10 evaluations per iteration) and
  (sigma, alpha) = (0.1, 0.01) and (0.01, 0.001) on the sphere; it is reported by f(theta)
  after 1,000, 10,000, 50,000 and 100,000 evaluations, since with fixed sigma and alpha it
  does not reach the target.
Part B. Cart-pole: a cart on a track with a hinged pole, Euler integration with time step
  0.02 s, gravity 9.8, cart mass 1.0, pole mass 0.1, pole half-length 0.5, force +-10 N; an
  episode fails when |x| > 2.4 or |angle| > 12 degrees, and is capped at 500 steps; the start
  state is uniform in [-0.05, 0.05]^4. Policy: push right if w . s + b > 0, else left (5
  parameters). Fitness = steps survived in one episode from a fresh random start (so it is
  noisy). Solved = the policy survives 500 steps from each of 20 fixed test starts (drawn once
  from seed 999); test episodes are not counted in the budget.
  OpenAI-style ES: theta0 = 0, P = 10 pairs, sigma = 0.1, alpha = 0.05, checked after every
  iteration. SNES: mu0 = 0, sigma0 = 0.1, default lambda = 8 for d = 5, checked after every
  generation. Random search: theta ~ N(0, I); any sample that survives 500 steps in its
  training episode is then tested. Budget 20,000 training episodes for each.

Run: python tools/experiments/evolution/nes.py   (a few minutes)
"""
import math

import numpy as np

SEEDS = range(30)
TARGET = 1e-8


def sphere(x):
    return float(x @ x)


def ellipsoid(x):
    d = len(x)
    return float(np.sum(10 ** (6 * np.arange(d) / (d - 1)) * x * x))


ROT = np.linalg.qr(np.random.default_rng(12345).standard_normal((10, 10)))[0]


def rot_ellipsoid(x):
    return ellipsoid(ROT @ x)


def snes_utilities(lam):
    k = np.arange(1, lam + 1)
    raw = np.maximum(0.0, math.log(lam / 2 + 1) - np.log(k))
    return raw / raw.sum() - 1.0 / lam


def snes(func, mu0, sigma0, rng, budget, lam=None, stop=None):
    """Minimize func. Returns evaluations to target (or None), the final mu and sigma."""
    d = len(mu0)
    lam = lam or 4 + int(math.floor(3 * math.log(d)))
    eta_mu, eta_sigma = 1.0, (3 + math.log(d)) / (5 * math.sqrt(d))
    u = snes_utilities(lam)
    mu, sigma = np.array(mu0, float), np.full(d, float(sigma0))
    used = 0
    while used < budget:
        s = rng.standard_normal((lam, d))
        z = mu + sigma * s
        f = np.array([func(x) for x in z])
        if stop is None:
            hit = np.nonzero(f <= TARGET)[0]
            if hit.size:
                return used + int(hit[0]) + 1, mu, sigma
        used += lam
        order = np.argsort(f, kind="stable")
        s = s[order]
        mu = mu + eta_mu * sigma * (u @ s)
        sigma = sigma * np.exp(eta_sigma / 2 * (u @ (s * s - 1)))
        if stop is not None and stop(mu):
            return used, mu, sigma
    return None, mu, sigma


def centered_ranks(x):
    r = np.empty(len(x))
    r[np.argsort(x, kind="stable")] = np.arange(len(x))
    return r / (len(x) - 1) - 0.5


def openai_es(fitness, theta0, sigma, alpha, pairs, rng, budget, stop=None):
    """Maximize fitness. Returns (evaluations used when stop() first held, or None), theta."""
    theta = np.array(theta0, float)
    used = 0
    while used + 2 * pairs <= budget:
        eps = rng.standard_normal((pairs, len(theta)))
        fp = np.array([fitness(theta + sigma * e) for e in eps])
        fm = np.array([fitness(theta - sigma * e) for e in eps])
        used += 2 * pairs
        c = centered_ranks(np.concatenate([fp, fm]))
        g = (c[:pairs] - c[pairs:]) @ eps / (2 * pairs * sigma)
        theta = theta + alpha * g
        if stop is not None and stop(theta):
            return used, theta
    return None, theta


def summary(vals, fmt="{:.0f}"):
    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    return (f"median {fmt.format(med)} [IQR {fmt.format(q1)}, {fmt.format(q3)}], "
            f"min {fmt.format(min(vals))}, max {fmt.format(max(vals))}")


def part_a():
    d, budget = 10, 100_000
    print(f"A. d = {d}, mu0 ~ U[-2, 2]^d, budget {budget}, target {TARGET:g}")
    print(f"   SNES: lambda = {4 + int(3 * math.log(d))}, eta_sigma = {(3 + math.log(d)) / (5 * math.sqrt(d)):.4f}, "
          f"utilities {np.round(snes_utilities(10), 4).tolist()}")
    for name, func in [("sphere", sphere), ("ellipsoid", ellipsoid), ("rotated ellipsoid", rot_ellipsoid)]:
        res = []
        for s in SEEDS:
            rng = np.random.default_rng(s)
            res.append(snes(func, rng.uniform(-2, 2, d), 1.2, rng, budget))
        ok = [r[0] for r in res if r[0] is not None]
        line = f"   SNES {name:<17} reached in {len(ok)}/30"
        if ok:
            line += f"; evaluations {summary(ok)}"
        fails = [func(r[1]) for r in res if r[0] is None]
        if fails:
            line += f"; f(mu) at budget for the others: median {np.median(fails):.3g}"
        print(line)
    checkpoints = [1_000, 10_000, 50_000, 100_000]
    for sig, alpha in [(0.1, 0.01), (0.01, 0.001)]:
        at = {c: [] for c in checkpoints}
        for s in SEEDS:
            rng = np.random.default_rng(s)
            theta, done = rng.uniform(-2, 2, d), 0
            for c in checkpoints:  # continuing the same run and generator in stages
                _, theta = openai_es(lambda x: -sphere(x), theta, sig, alpha, 5, rng, c - done)
                done = c
                at[c].append(sphere(theta))
        print(f"   OpenAI-style ES sphere, sigma {sig}, alpha {alpha}, f(theta) median [IQR] after "
              + "; ".join(f"{c}: {np.median(v):.3g} [{np.percentile(v, 25):.3g}, {np.percentile(v, 75):.3g}]"
                          for c, v in at.items()))


# ---- cart-pole -------------------------------------------------------------------------
G, MC, MP, HL, FORCE, TAU = 9.8, 1.0, 0.1, 0.5, 10.0, 0.02
X_LIM, A_LIM, MAX_STEPS = 2.4, 12 * 2 * math.pi / 360, 500


def episode(params, state):
    w, b = params[:4], params[4]
    x, xd, a, ad = state
    total_m, pm_l = MC + MP, MP * HL
    for t in range(MAX_STEPS):
        force = FORCE if w @ np.array((x, xd, a, ad)) + b > 0 else -FORCE
        cos, sin = math.cos(a), math.sin(a)
        temp = (force + pm_l * ad * ad * sin) / total_m
        a_acc = (G * sin - cos * temp) / (HL * (4.0 / 3.0 - MP * cos * cos / total_m))
        x_acc = temp - pm_l * a_acc * cos / total_m
        x, xd = x + TAU * xd, xd + TAU * x_acc
        a, ad = a + TAU * ad, ad + TAU * a_acc
        if abs(x) > X_LIM or abs(a) > A_LIM:
            return t + 1
    return MAX_STEPS


TEST_STARTS = np.random.default_rng(999).uniform(-0.05, 0.05, (20, 4))


def solved(params):
    return all(episode(params, s) == MAX_STEPS for s in TEST_STARTS)


def part_b():
    budget = 20_000
    print(f"\nB. Cart-pole, linear threshold policy (5 parameters), budget {budget} training episodes")
    rows = {"OpenAI-style ES (P = 10, sigma 0.1, alpha 0.05)": [], "SNES (lambda 8, sigma0 0.1)": [],
            "random search, theta ~ N(0, I)": []}
    for s in SEEDS:
        rng = np.random.default_rng(s)
        fit = lambda p: episode(p, rng.uniform(-0.05, 0.05, 4))
        used, _ = openai_es(fit, np.zeros(5), 0.1, 0.05, 10, rng, budget, stop=solved)
        rows["OpenAI-style ES (P = 10, sigma 0.1, alpha 0.05)"].append(used)

        rng = np.random.default_rng(s)
        fit = lambda p: -episode(p, rng.uniform(-0.05, 0.05, 4))
        used, _, _ = snes(fit, np.zeros(5), 0.1, rng, budget, stop=solved)
        rows["SNES (lambda 8, sigma0 0.1)"].append(used)

        rng = np.random.default_rng(s)
        used = None
        for k in range(1, budget + 1):
            p = rng.standard_normal(5)
            if episode(p, rng.uniform(-0.05, 0.05, 4)) == MAX_STEPS and solved(p):
                used = k
                break
        rows["random search, theta ~ N(0, I)"].append(used)
    for name, vals in rows.items():
        ok = [v for v in vals if v is not None]
        print(f"   {name:<48} solved {len(ok)}/30; training episodes {summary(ok) if ok else '-'}")


if __name__ == "__main__":
    part_a()
    part_b()
