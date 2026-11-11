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
