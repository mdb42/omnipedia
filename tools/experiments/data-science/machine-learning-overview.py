"""Numbers for the Library article machine-learning-overview.

A reinforcement learning example: the 10-armed bandit testbed of Sutton and Barto (2018, Section
2.3), rerun here at a smaller scale. Each bandit problem has ten actions whose true values q(a)
are drawn from N(0, 1); choosing action a returns a reward drawn from N(q(a), 1). An agent keeps
sample-average estimates Q(a) (initially 0) and acts epsilon-greedily: with probability epsilon a
uniformly random action, otherwise the action with the largest Q (ties broken at random).
Epsilon in {0, 0.01, 0.1}; 1,000 steps per problem.

30 runs (seeds 0-29). Each run averages 100 independent problems (3,000 problems in all), so
every per-run curve is an average over 100 problems; the article reports the median and IQR
over the 30 runs of
- the average reward over steps 901-1,000;
- the share of steps 901-1,000 on which the optimal action was chosen;
- the share of problems on which, at step 1,000, the greedy choice is the optimal action.
The same problems are used for every epsilon within a run (common random numbers for q).
Also the expected best possible reward, E[max of 10 N(0,1)], by simulation (1,000,000 draws,
seed 99), for comparison with Sutton and Barto's "about 1.54".
Writes data/machine-learning-overview.json for tools/figures/machine-learning-overview.py.

Run: python tools/experiments/data-science/machine-learning-overview.py   (about a minute)
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsdata import jsonable, save  # noqa: E402

K, STEPS, PROBLEMS, RUNS = 10, 1000, 100, 30
EPS = [0.0, 0.01, 0.1]


def run_problems(q, eps, rng):
    """q: (P, K) true values. Vectorized over problems. Returns per-step mean reward, optimal share, final greedy-optimal share."""
    P = q.shape[0]
    Q = np.zeros((P, K))
    N = np.zeros((P, K))
    best = q.argmax(1)
    rew = np.zeros(STEPS)
    opt = np.zeros(STEPS)
    rows = np.arange(P)
    for t in range(STEPS):
        noise = rng.random((P, K)) * 1e-9          # random tie-breaking among equal estimates
        greedy = (Q + noise).argmax(1)
        explore = rng.random(P) < eps
        a = np.where(explore, rng.integers(0, K, P), greedy)
        r = rng.normal(q[rows, a], 1.0)
        N[rows, a] += 1
        Q[rows, a] += (r - Q[rows, a]) / N[rows, a]
        rew[t] = r.mean()
        opt[t] = np.mean(a == best)
    final_greedy_opt = np.mean(Q.argmax(1) == best)
    return rew, opt, final_greedy_opt


res = {e: {'last_reward': [], 'last_opt': [], 'final_greedy_opt': [], 'reward_curve': [], 'opt_curve': []} for e in EPS}
for run in range(RUNS):
    qrng = np.random.default_rng(run)
    q = qrng.normal(0, 1, (PROBLEMS, K))
    for e in EPS:
        rng = np.random.default_rng(1000 * run + int(e * 1000) + 7)
        rew, opt, fg = run_problems(q, e, rng)
        res[e]['last_reward'].append(rew[900:].mean())
        res[e]['last_opt'].append(opt[900:].mean())
        res[e]['final_greedy_opt'].append(fg)
        res[e]['reward_curve'].append(rew)
        res[e]['opt_curve'].append(opt)


def mi(v):
    q1, q2, q3 = np.percentile(np.asarray(v), [25, 50, 75])
    return dict(median=q2, q1=q1, q3=q3, iqr=q3 - q1)


out = {'eps': EPS, 'summary': {}, 'curves': {}}
for e in EPS:
    s = {k: mi(res[e][k]) for k in ('last_reward', 'last_opt', 'final_greedy_opt')}
    out['summary'][str(e)] = s
    rc = np.array(res[e]['reward_curve'])
    oc = np.array(res[e]['opt_curve'])
    # 10-step blocks to make the curves readable
    rb = rc.reshape(RUNS, 100, 10).mean(2)
    ob = oc.reshape(RUNS, 100, 10).mean(2)
    out['curves'][str(e)] = {
        'reward_median': np.median(rb, 0), 'reward_q1': np.percentile(rb, 25, 0), 'reward_q3': np.percentile(rb, 75, 0),
        'opt_median': np.median(ob, 0), 'opt_q1': np.percentile(ob, 25, 0), 'opt_q3': np.percentile(ob, 75, 0)}
    print(f"eps={e:<5} reward(901-1000) median {s['last_reward']['median']:.3f} IQR {s['last_reward']['iqr']:.3f} "
          f"[{s['last_reward']['q1']:.3f}, {s['last_reward']['q3']:.3f}]   optimal-action share {s['last_opt']['median']:.3f} "
          f"IQR {s['last_opt']['iqr']:.3f}   greedy=optimal at end {s['final_greedy_opt']['median']:.3f}")

best_mean = np.random.default_rng(99).normal(0, 1, (1_000_000, K)).max(1).mean()
print('E[max of 10 N(0,1)] by simulation:', round(best_mean, 4))
out['best_possible'] = best_mean
# the mean of the true best value over the problems actually used
qs = np.vstack([np.random.default_rng(run).normal(0, 1, (PROBLEMS, K)) for run in range(RUNS)])
out['best_in_sample'] = qs.max(1).mean()
print('mean best true value over the 3,000 problems used:', round(out['best_in_sample'], 4))
save('machine-learning-overview', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from scipy import integrate, stats  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


S_ = out['summary']
# Numbers already on the page, re-asserted.
assert [rnd(S_[str(e)]['last_reward']['median'], 3) for e in EPS] == [1.007, 1.285, 1.355]
assert [rnd(S_[str(e)]['last_reward']['iqr'], 3) for e in EPS] == [0.086, 0.052, 0.091]
assert [rnd(100 * S_[str(e)]['last_opt']['median'], 1) for e in EPS] == [36.0, 58.6, 79.2]
assert [rnd(100 * S_[str(e)]['last_opt']['iqr'], 1) for e in EPS] == [7.0, 6.1, 2.9]
assert rnd(out['best_in_sample'], 3) == 1.517

# Worked problem 1: the expected best of ten arms, E[max of 10 N(0,1)], by integration.
# The maximum M has P(M <= x) = Phi(x)^10, density 10 phi(x) Phi(x)^9.
emax, err = integrate.quad(lambda x: x * 10 * stats.norm.pdf(x) * stats.norm.cdf(x) ** 9, -np.inf, np.inf)
print(f'Problem 1: E[max of 10 N(0,1)] = {emax:.5f} (quadrature error {err:.1e}); simulation {best_mean:.4f}')
assert rnd(emax, 4) == 1.5388 and abs(best_mean - emax) < 0.005
qs_max = qs.max(1)
se_in = qs_max.std(ddof=1) / math.sqrt(len(qs_max))
print(f'  3,000 problems: mean best {qs_max.mean():.4f}, SD {qs_max.std(ddof=1):.4f}, SE {se_in:.4f}, '
      f'z = {(qs_max.mean() - emax) / se_in:.2f}')

# Worked problem 2: the ceiling for a fixed epsilon once every estimate is right.
print('Problem 2: long-run reward and optimal share of epsilon-greedy with exact estimates')
qmean_in = qs.mean(1).mean()
ceil_ = {}
for e in (0.01, 0.1):
    r_lim = (1 - e) * emax + e * 0.0
    r_in = np.mean((1 - e) * qs_max + e * qs.mean(1))
    o_lim = 1 - e + e / K
    ceil_[e] = (r_lim, r_in, o_lim)
    print(f'  eps={e}: reward limit {r_lim:.4f} (on the 3,000 problems {r_in:.4f}); optimal share limit {o_lim:.3f}')

# Worked problem 3: run the two exploring agents to 10,000 steps and find where they cross.
print('Problem 3: epsilon = 0.01 against 0.1 over 10,000 steps (30 runs x 100 problems)')
LONG = 10_000


def run_long(q, eps, rng):
    P = q.shape[0]
    Q = np.zeros((P, K))
    N = np.zeros((P, K))
    rows = np.arange(P)
    rew = np.zeros(LONG)
    for t in range(LONG):
        greedy = (Q + rng.random((P, K)) * 1e-9).argmax(1)
        a = np.where(rng.random(P) < eps, rng.integers(0, K, P), greedy)
        r = rng.normal(q[rows, a], 1.0)
        N[rows, a] += 1
        Q[rows, a] += (r - Q[rows, a]) / N[rows, a]
        rew[t] = r.mean()
    return rew


blocks = {e: [] for e in (0.01, 0.1)}
for run in range(RUNS):
    q = np.random.default_rng(run).normal(0, 1, (PROBLEMS, K))
    for e in (0.01, 0.1):
        rng = np.random.default_rng(50_000 + 1000 * run + int(e * 1000))
        blocks[e].append(run_long(q, e, rng).reshape(100, 100).mean(1))   # 100 blocks of 100 steps
med = {e: np.median(np.array(blocks[e]), 0) for e in blocks}
diff = np.median(np.array(blocks[0.01]) - np.array(blocks[0.1]), 0)
ahead = np.flatnonzero(diff > 0)
first = int(ahead[0]) if len(ahead) else None
stay = next(i for i in range(100) if np.all(diff[i:] > 0))
print('  median reward by 1,000-step stretch (eps 0.01 / 0.1):',
      [(round(float(np.mean(med[0.01][i:i + 10])), 3), round(float(np.mean(med[0.1][i:i + 10])), 3)) for i in range(0, 100, 10)])
print(f'  median paired difference first positive in block {first} (steps {100 * first + 1}-{100 * first + 100}); '
      f'positive from block {stay} on (steps from {100 * stay + 1})')
last = {e: float(np.median(np.array(blocks[e])[:, -10:].mean(1))) for e in blocks}
print('  median reward, steps 9,001-10,000:', {e: round(v, 3) for e, v in last.items()})

assert rnd(qs_max.mean(), 4) == 1.5168 and rnd(se_in, 4) == 0.0107
assert [rnd(ceil_[e][0], 3) for e in (0.01, 0.1)] == [1.523, 1.385]
assert [rnd(ceil_[e][1], 4) for e in (0.01, 0.1)] == [1.5015, 1.3640]
assert [rnd(ceil_[e][2], 3) for e in (0.01, 0.1)] == [0.991, 0.910]
assert first == 13 and stay == 15
assert rnd(last[0.01], 3) == 1.495 and rnd(last[0.1], 3) == 1.372
print('Review pass checks passed.')

# Page strings: the numbers above as they appear on the page.
_page = (Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / 'machine-learning-overview.md').read_text(encoding='utf-8')
for _s in ['= 1.53875', '1.5381', '1.5168', '0.5848', '= 0.0107', '2.06 standard errors', '0.910 for', '0.991 for', '1.385 for', '1.523 for', '1.364 and 1.5015', 'steps 1,301 to 1,400', 'from step 1,501 on', '1.495 for', '1.372 for', '| greedy ($\\varepsilon = 0$) | 1.007 (IQR 0.086) | 36.0% (IQR 7.0) |']:
    assert _s in _page, _s
print('Page strings checked.')
