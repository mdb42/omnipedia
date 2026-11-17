"""Worked examples for the article constraint-handling-in-evolutionary-algorithms.

1. A one-variable problem, minimize f(x) = (x - 2)^2 subject to g(x) = x - 1 <= 0, whose
   optimum x* = 1 has Lagrange multiplier 2. The minimizer of the quadratic penalty
   F = f + R max(0, g)^2 is (2 + R) / (1 + R) for every R > 0, never feasible; the minimizer of
   the linear penalty F = f + R max(0, g) is max(1, 2 - R/2), feasible exactly when R >= 2.
   Both are computed in closed form and checked by a fine grid search.
2. The minimizer of the penalized g06 objective for a range of weights R, for the quadratic
   penalty (L-BFGS-B from five starts) and the linear penalty (refined grid search), with the normalized
   constraints of tools/experiments/evolution/constraints.py. For the quadratic penalty, the
   prediction g_j ~ lambda_j / (2R) from the stationarity condition is printed alongside.
3. Deb's feasibility rules on six hand-picked points of g06: objective, normalized
   violations, CV, the fitness F of Deb (2000) with f_worst, and the winners of several binary
   tournaments.
4. Stochastic ranking (Runarsson and Yao, 2000) of the same six points, with P_f = 0.45 and
   the quadratic-loss penalty, traced sweep by sweep for seed 1, and the distribution of the
   final ranking over seeds 0..999.

Run: python tools/experiments/evolution/constraint_examples.py
"""
import numpy as np
from scipy.optimize import minimize  # noqa: E402

from constraints import objective, violations, optimum, LB, UB


# ------------------------------------------------------------------ 1. one variable

def one_d(Rs=(0.5, 1, 2, 4, 10, 100)):
    xs = np.linspace(-1, 4, 5_000_001)
    f = (xs - 2) ** 2
    g = np.maximum(0, xs - 1)
    rows = []
    for R in Rs:
        xq = (2 + R) / (1 + R)
        xl = max(1.0, 2 - R / 2)
        xq_grid = xs[np.argmin(f + R * g ** 2)]
        xl_grid = xs[np.argmin(f + R * g)]
        assert abs(xq - xq_grid) < 2e-6 and abs(xl - xl_grid) < 2e-6
        rows.append((R, xq, xq - 1, (xq - 2) ** 2, xl, max(0, xl - 1)))
    return rows


# ------------------------------------------------------------------ 2. g06 penalized minimizers

def penalized_min(R, power, starts):
    best = None
    for x0 in starts:
        if power == 2:
            fun = lambda x: float(objective(x) + R * (violations(x) ** 2).sum())
            r = minimize(fun, x0, method='L-BFGS-B', bounds=list(zip(LB, UB)),
                         options=dict(ftol=1e-15, gtol=1e-12, maxiter=10000))
            x = r.x
        else:
            x = linear_min(R)
        F = float(objective(x) + R * (violations(x) ** power).sum())
        if best is None or F < best[0]:
            best = (F, x)
    return best[1]


def linear_min(R):
    """Minimizer of f + R CV over the part of the box near the crescent (x1 <= 15.2,
    x2 <= 10, which contains x*, the corner (13, 0) and every minimizer found), by a grid
    search refined five times around the best grid point. The linear penalty is not
    differentiable on the constraint boundaries, so a gradient method can stop early."""
    X1, X2 = np.meshgrid(np.linspace(13, 15.2, 441), np.linspace(0, 10, 2001))
    P = np.stack([X1, X2], -1)
    F = objective(P) + R * violations(P).sum(-1)
    c = P[np.unravel_index(np.argmin(F), F.shape)]
    for h in (1e-2, 1e-3, 1e-4, 1e-5, 1e-6):
        A, B = np.meshgrid(np.linspace(max(13, c[0] - 5 * h), c[0] + 5 * h, 201),
                           np.linspace(max(0, c[1] - 5 * h), c[1] + 5 * h, 201))
        P = np.stack([A, B], -1)
        F = objective(P) + R * violations(P).sum(-1)
        c = P[np.unravel_index(np.argmin(F), F.shape)]
    xs, _ = optimum()
    if objective(xs) + R * violations(xs).sum() <= objective(c) + R * violations(c).sum():
        c = xs  # the grid does not contain x* exactly
    return c


def g06_paths():
    xs, fs = optimum()
    starts = [xs, np.array([13.0, 0.0]), np.array([14.0, 1.0]), np.array([13.5, 0.5]),
              np.array([15.0, 5.0])]
    lam = multipliers()
    quad = []
    for e in range(2, 13):
        R = 10.0 ** e
        x = penalized_min(R, 2, starts)
        v = violations(x)
        quad.append((e, x, float(objective(x)), v, lam / (2 * R)))
    lin = []
    for R in (1e4, 3e4, 1e5, 1.05e5, 1.1e5, 3e5, 1e6):
        e = R
        x = penalized_min(R, 1, starts)
        lin.append((e, x, float(objective(x)), violations(x)))
    return quad, lin


def multipliers():
    xstar, _ = optimum()
    grad_f = np.array([3 * (xstar[0] - 10) ** 2, 3 * (xstar[1] - 20) ** 2])
    jac = np.array([[-2 * (xstar[0] - 5) / 100, -2 * (xstar[1] - 5) / 100],
                    [2 * (xstar[0] - 6) / 82.81, 2 * (xstar[1] - 5) / 82.81]])
    return np.linalg.solve(jac.T, -grad_f)


# ------------------------------------------------------------------ 3. Deb's rules

POINTS = {  # label: (x1, x2)
    'A': (14.2, 1.07),
    'B': (15.0, 5.0),
    'C': (14.5, 1.8),
    'D': (13.0, 0.0),
    'E': (14.0, 0.0),
    'F': (14.095, 0.85),
}


def deb_table():
    lab = list(POINTS)
    X = np.array([POINTS[k] for k in lab])
    f = objective(X)
    v = violations(X)
    cv = v.sum(axis=1)
    feas = cv == 0
    fworst = f[feas].max() if feas.any() else 0.0
    F = np.where(feas, f, fworst + cv)
    return lab, X, f, v, cv, feas, fworst, F


def deb_winner(i, j, f, cv):
    if cv[i] == 0 and cv[j] == 0:
        return (i if f[i] <= f[j] else j), 'both feasible: lower f'
    if cv[i] == 0 or cv[j] == 0:
        return (i if cv[i] == 0 else j), 'feasible beats infeasible'
    return (i if cv[i] <= cv[j] else j), 'both infeasible: lower CV'


# ------------------------------------------------------------------ 4. stochastic ranking sweep

def sr_sweep(order, f, phi, u, pf=0.45):
    """One bubble-sort sweep of stochastic ranking. order: list of indices (rank 1 first).
    For adjacent pair (order[k], order[k+1]): if both feasible (phi = 0) or u[k] < pf, compare
    by f; otherwise by phi. Swap if the lower one is better. Returns new order and a log."""
    order = list(order)
    log = []
    for k in range(len(order) - 1):
        a, b = order[k], order[k + 1]
        if (phi[a] == 0 and phi[b] == 0) or u[k] < pf:
            by = 'f'
            swap = f[a] > f[b]
        else:
            by = 'phi'
            swap = phi[a] > phi[b]
        if swap:
            order[k], order[k + 1] = b, a
        log.append((k, a, b, u[k], by, swap, list(order)))
    return order, log


def stochastic_ranking(f, phi, pf=0.45, seed=1):
    """Full procedure: start from a random order (as Runarsson and Yao do), sweep up to
    len(f) times, stop after a sweep with no swap. Draws come from default_rng(seed).
    Returns the list of sweeps, each a (log, order) pair."""
    rng = np.random.default_rng(seed)
    order = [int(i) for i in rng.permutation(len(f))]
    sweeps = []
    for _ in range(len(f)):
        u = rng.random(len(f) - 1)
        new, log = sr_sweep(order, f, phi, u, pf)
        sweeps.append((log, new))
        if new == order:
            break
        order = new
    return sweeps


def main():
    print('1. minimize (x-2)^2 subject to x <= 1 (x* = 1, multiplier 2)')
    print('   R      quadratic: x_R   violation  f(x_R)     linear: x_R  violation')
    for R, xq, vq, fq, xl, vl in one_d():
        print(f'   {R:<6g} {xq:16.4f} {vq:10.4f} {fq:9.4f} {xl:14.4f} {vl:10.4f}')

    xs, fs = optimum()
    lam = multipliers()
    print(f'\n2. g06: x* = ({xs[0]:.4f}, {xs[1]:.4f}), f* = {fs:.3f}, multipliers {lam[0]:.4g}, {lam[1]:.4g}')
    quad, lin = g06_paths()
    print('   quadratic penalty minimizer x_R, f, normalized violations (g1, g2), CV; '
          'prediction lambda/(2R)')
    for e, x, f, v, pred in quad:
        print(f'   R=1e{e:<3} x=({x[0]:.4f}, {x[1]:.4f}) f={f:10.2f} g=({v[0]:.3g}, {v[1]:.3g}) '
              f'CV={v.sum():.3g}  pred=({pred[0]:.3g}, {pred[1]:.3g})')
    print('   linear penalty minimizer')
    for e, x, f, v in lin:
        print(f'   R={e:<8g} x=({x[0]:.4f}, {x[1]:.4f}) f={f:10.2f} CV={v.sum():.3g}')

    lab, X, f, v, cv, feas, fworst, F = deb_table()
    print(f"\n3. Deb's rules on six points (f_worst among feasible = {fworst:.2f})")
    print('   pt  x1      x2      f          g1/100   g2/82.81  CV       feasible  F (Deb)')
    for k in range(len(lab)):
        print(f'   {lab[k]}  {X[k, 0]:<7g} {X[k, 1]:<7g} {f[k]:10.2f} {v[k, 0]:8.4f} {v[k, 1]:8.4f} '
              f'{cv[k]:8.4f} {str(bool(feas[k])):9} {F[k]:11.4f}')
    for a, b in (('A', 'C'), ('B', 'F'), ('D', 'E'), ('E', 'F'), ('C', 'D')):
        i, j = lab.index(a), lab.index(b)
        w, why = deb_winner(i, j, f, cv)
        print(f'   tournament {a} vs {b}: {lab[w]} wins ({why})')
    order_by_F = sorted(range(len(lab)), key=lambda k: F[k])
    print('   ranking by F:', ' '.join(lab[k] for k in order_by_F))
    for R in (1e2, 1e6, 1e10):
        Fq = f + R * (v ** 2).sum(axis=1)
        print(f'   quadratic penalty R={R:g}: F =', ', '.join(f'{lab[k]} {Fq[k]:.1f}' for k in range(len(lab))),
              '; ranking', ' '.join(lab[k] for k in np.argsort(Fq)))

    phi = (v ** 2).sum(axis=1)
    print('\n4. Stochastic ranking, P_f = 0.45, random initial order')
    print('   penalty phi (quadratic loss):', ', '.join(f'{lab[k]} {phi[k]:.3g}' for k in range(len(lab))))
    sweeps = stochastic_ranking(f, phi)
    for n, (log, order) in enumerate(sweeps, 1):
        print(f'   sweep {n}:')
        for k, a, b, u, by, swap, now in log:
            print(f'     compare {lab[a]},{lab[b]} (positions {k + 1},{k + 2}): u={u:.2f} -> by {by}; '
                  f'{"swap" if swap else "keep"}; order {" ".join(lab[i] for i in now)}')
    print('   final ranking:', ' '.join(lab[i] for i in sweeps[-1][1]))
    finals = {}
    for seed in range(1000):
        r = ' '.join(lab[i] for i in stochastic_ranking(f, phi, seed=seed)[-1][1])
        finals[r] = finals.get(r, 0) + 1
    print('   final rankings over seeds 0..999:',
          '; '.join(f'{r} x{c}' for r, c in sorted(finals.items(), key=lambda t: -t[1])[:6]))
    top = {}
    for seed in range(1000):
        t = lab[stochastic_ranking(f, phi, seed=seed)[-1][1][0]]
        top[t] = top.get(t, 0) + 1
    print('   ranked first over seeds 0..999:', top)
    pos = np.zeros(len(lab))
    top3 = np.zeros(len(lab))
    for seed in range(1000):
        r = stochastic_ranking(f, phi, seed=seed)[-1][1]
        for p_, i in enumerate(r):
            pos[i] += p_ + 1
            top3[i] += p_ < 3
    print('   mean rank over seeds 0..999:', ', '.join(f'{lab[k]} {pos[k] / 1000:.2f}' for k in range(len(lab))))
    print('   share of seeds ranking it in the top three:', ', '.join(f'{lab[k]} {top3[k] / 1000:.3f}' for k in range(len(lab))))


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # One variable, both sides of the boundary. On x <= 1 the penalized objective is (x - 2)^2,
    # decreasing up to x = 1 with slope -2 there, for both penalties.
    left = np.linspace(-1, 1, 2001)
    assert np.all(np.diff((left - 2) ** 2) < 0) and 2 * (1 - 2) == -2
    right = np.linspace(1, 4, 300_001)[1:]
    for R in (0.5, 1, 1.5, 1.99):       # linear, R < 2: minimizer 2 - R/2 > 1, violation 1 - R/2
        F = (right - 2) ** 2 + R * (right - 1)
        assert abs(right[np.argmin(F)] - (2 - R / 2)) < 2e-5 and 2 - R / 2 > 1
        assert abs((2 - R / 2 - 1) - (1 - R / 2)) < 1e-12
    for R in (2, 2.5, 4, 10, 100):      # linear, R >= 2: F' = 2(x - 1) + (R - 2) > 0 on x > 1
        assert np.all(2 * (right - 2) + R > 0)
        assert np.allclose(2 * (right - 2) + R, 2 * (right - 1) + (R - 2))
    for R in (0.5, 1, 2, 4, 10, 100):   # quadratic: the stationary point (2 + R)/(1 + R) is always > 1
        xq = (2 + R) / (1 + R)
        assert xq > 1 and abs(2 * (xq - 2) + 2 * R * (xq - 1)) < 1e-12 and abs(xq - 1 - 1 / (1 + R)) < 1e-12
    # The prediction lambda/(2R) = 1/R against the exact violation 1/(1 + R): within 1% from R = 100.
    for R in (100, 1e3, 1e6):
        assert (1 / R) / (1 / (1 + R)) - 1 <= 0.01 + 1e-12
    assert (1 / 10) / (1 / 11) - 1 > 0.01
    print('  one variable: linear minimizer 2 - R/2 for R < 2 and exactly 1 for R >= 2; '
          'quadratic violation 1/(1 + R), predicted 1/R')
    # g06: x* has the smallest x1 and the smallest x2 of any feasible point, and f increases
    # with each variable there, so x* is the constrained optimum.
    xs, fs = optimum()
    assert abs(xs[0] - 14.095) < 1e-12 and abs(xs[1] - 0.8429608) < 5e-8
    assert abs((82.81 - 8.095 ** 2) - (100 - 9.095 ** 2)) < 1e-9 and round(82.81 - 8.095 ** 2, 3) == 17.281
    assert abs(5 - np.sqrt(82.81 - 8.095 ** 2) - xs[1]) < 1e-9
    assert violations(xs).sum() < 1e-12
    rng = np.random.default_rng(7)
    pts = np.array([14.0, 0.0]) + rng.random((4_000_000, 2)) * np.array([1.2, 10.0])   # contains the crescent
    feas = pts[violations(pts).sum(-1) == 0]
    assert len(feas) > 100_000
    assert feas[:, 0].min() >= xs[0] and feas[:, 1].min() >= xs[1] and objective(feas).min() >= fs
    # Every feasible sample has x2 below 20 (the second constraint caps it at 5 + 9.1), so the
    # objective's partial derivative 3 (x2 - 20)^2 is positive on the feasible region.
    assert feas[:, 1].max() < 5 + 9.1 < 20 and (3 * (feas[:, 1] - 20) ** 2).min() > 0
    box = LB + rng.random((4_000_000, 2)) * (UB - LB)
    fb = box[violations(box).sum(-1) == 0]
    assert np.all((fb[:, 0] >= 14.0) & (fb[:, 0] <= 15.2) & (fb[:, 1] <= 10.0))
    print(f'  g06: {len(feas)} feasible sample points, min x1 {feas[:, 0].min():.4f} >= {xs[0]:.4f}, '
          f'min x2 {feas[:, 1].min():.4f} >= {xs[1]:.4f}, min f {objective(feas).min():.2f} >= {fs:.2f}')


if __name__ == '__main__':
    main()
    reference_pass()
