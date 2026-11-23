"""Every number in the library article pass-at-k (Pass@k and Repeated Sampling).

NumPy and SciPy; runs under either Python (system 3.13 or the repository's 3.11) with the same output.
Data: monkeydata.load() (Brown et al. 2024, "Monkey Business": Llama-3-8B-Instruct and -70B-Instruct on
127 GSM8K problems, Llama-3-8B-Instruct on 128 MATH problems, 10,000 samples per problem), read from the
committed counts file data/gsm8k-monkey-counts.json. Runs in about two minutes. Writes data/pass-at-k.json
for the figure script.

The 10,000 samples of a problem stand in for the model's distribution on that problem: in the simulated
evaluations, p_j = c_j / 10,000 is the true success probability of problem j, and simulated samples are
drawn from it (binomially for pass@k; without replacement from the 10,000 for majority votes).
Seeds: 30 seeds per experiment, numpy.random.default_rng([BASE, s]) for s = 0..29, BASE stated at each
experiment. Results are the median and interquartile range (NumPy's default percentiles) over the seeds.

    python tools/experiments/statistics/pass-at-k.py [--draft]
"""
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import optimize, special, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import monkeydata                   # noqa: E402
from pagecheck import Page          # noqa: E402

page = Page('pass-at-k', allow_missing='--draft' in sys.argv)
OUT = {}


def med_iqr(v):
    q1, m, q3 = np.percentile(np.asarray(v, dtype=float), [25, 50, 75])
    return float(m), float(q1), float(q3)


# ---------------------------------------------------------------- estimators
def q_hat(n, c, k):
    """C(n-c, k) / C(n, k), the unbiased estimate of the failure probability (1-p)^k, by the product
    form of Chen et al. (2021, Figure 3): prod_{i=n-c+1}^{n} (1 - k/i); 0 when n - c < k."""
    if n - c < k:
        return 0.0
    i = np.arange(n - c + 1, n + 1, dtype=float)
    return float(np.prod(1.0 - k / i))


def q_exact(n, c, k):
    return Fraction(math.comb(n - c, k), math.comb(n, k)) if n - c >= k else Fraction(0)


def pass_at_k(n, c, k):
    return 1.0 - q_hat(n, c, k)


data = monkeydata.load()
MODELS = {'8B': 'GSM8K, Llama-3-8B-Instruct', '70B': 'GSM8K, Llama-3-70B-Instruct',
          'MATH-8B': 'MATH, Llama-3-8B-Instruct'}
C = {m: np.array([p['c'] for p in data[m]]) for m in MODELS}
N = 10000
P = {m: C[m] / N for m in MODELS}

print('== The data')
for m in MODELS:
    cs = C[m]
    OUT[m] = {'pass1': float(cs.mean() / N), 'problems': len(cs), 'unsolved': int((cs == 0).sum())}
    print(m, MODELS[m], 'problems', len(cs), 'pass@1', cs.mean() / N, 'unsolved', (cs == 0).sum())
page.show('8B pass@1 %', Fraction(int(C['8B'].sum()), N * 127) * 100, 2, near='Llama-3-8B-Instruct')
page.show('70B pass@1 %', Fraction(int(C['70B'].sum()), N * 127) * 100, 2, near='70B')
page.show('MATH pass@1 %', Fraction(int(C['MATH-8B'].sum()), N * 128) * 100, 2, near='MATH')
page.show('8B hardest c', int(C['8B'].min()), 0, near='hardest')

# coverage table from all 10,000 samples
KS = [1, 2, 5, 10, 100, 1000, 10000]
cov = {m: {k: float(np.mean([pass_at_k(N, int(c), k) for c in C[m]])) for k in KS} for m in MODELS}
OUT['coverage_table'] = cov
print('coverage (unbiased estimator, n = 10,000):')
for m in MODELS:
    print(' ', m, {k: round(v, 4) for k, v in cov[m].items()})
for m in MODELS:
    for k in KS:
        page.show(f'cov {m} k={k} %', cov[m][k] * 100, 1, section='The data and what is estimated')
# Brown et al.'s figures for MATH: 82.9% at 100 samples and 98.44% at 10,000
assert f'{cov["MATH-8B"][100] * 100:.1f}' == '82.9' and f'{cov["MATH-8B"][10000] * 100:.2f}' == '98.44'
page.text('Brown MATH 98.44', '98.44')

# ---------------------------------------------------------------- unbiasedness, exactly
print('\n== The estimator is unbiased: exact check on small cases')
for n, k in [(5, 2), (10, 3), (20, 5), (20, 20)]:
    for p in [Fraction(1, 3), Fraction(1, 10), Fraction(7, 8)]:
        e = sum(Fraction(math.comb(n, c)) * p ** c * (1 - p) ** (n - c) * q_exact(n, c, k) for c in range(n + 1))
        assert e == (1 - p) ** k, (n, k, p)
        if 2 * k <= n:   # the variance estimate q_k^2 - q_2k is unbiased for Var(q_hat_k)
            ev = sum(Fraction(math.comb(n, c)) * p ** c * (1 - p) ** (n - c) * (q_exact(n, c, k) ** 2 - q_exact(n, c, 2 * k))
                     for c in range(n + 1))
            var = sum(Fraction(math.comb(n, c)) * p ** c * (1 - p) ** (n - c) * q_exact(n, c, k) ** 2
                      for c in range(n + 1)) - (1 - p) ** (2 * k)
            assert ev == var, (n, k, p)
        # nonnegativity of the variance estimate
        if 2 * k <= n:
            assert all(q_exact(n, c, k) ** 2 >= q_exact(n, c, 2 * k) for c in range(n + 1))
print('  E[q_hat] = (1-p)^k and E[q_k^2 - q_2k] = Var(q_hat) exactly, in 36 cases; the estimate is never negative')
# the product form against exact arithmetic, including a case too large for floating-point binomials
for (n, c, k) in [(200, 37, 100), (10000, 65, 1000), (10000, 9935, 50), (10000, 1, 9999)]:
    exact = q_exact(n, c, k)
    approx = q_hat(n, c, k)
    rel = abs(float(exact) - approx) / float(exact) if exact else abs(approx)
    assert rel < 1e-10, (n, c, k, rel)
try:
    float(math.comb(10000, 1000))
    raise AssertionError('expected overflow')
except OverflowError:
    pass
digits = len(str(math.comb(10000, 1000)))
page.show('digits of C(10000,1000)', digits, 0, near='digits')
hard = int(C['8B'].min())
page.show('pass@1000 hardest 8B', 1 - q_exact(N, hard, 1000), 4, near='hardest')
page.show('pass@100 hardest 8B', 1 - q_exact(N, hard, 100), 4, near='hardest')
page.show('pass@1 hardest 8B %', Fraction(hard, N) * 100, 2, near='hardest')

# ---------------------------------------------------------------- bias of the plug-in estimate
print('\n== Bias of the plug-in estimate 1 - (1 - c/n)^k, exactly (truth p_j = c_j / 10,000)')


def expect_plugin(p, n, k):
    c = np.arange(n + 1)
    w = stats.binom.pmf(c, n, p)
    return float(np.dot(w, 1 - (1 - c / n) ** k))


def truth(m, k):
    return float(np.mean(1 - (1 - P[m]) ** k))


bias_rows = []
for m in ('8B', 'MATH-8B'):
    for n, k in [(20, 5), (20, 10), (20, 20), (200, 10), (200, 100)]:
        t = truth(m, k)
        e = float(np.mean([expect_plugin(p, n, k) for p in P[m]]))
        bias_rows.append((m, n, k, t, e))
        print(f'  {m} n={n} k={k}: true pass@k {t:.4f}, expected plug-in {e:.4f}, bias {100 * (e - t):.2f} points')
OUT['bias'] = bias_rows
for (m, n, k, t, e) in bias_rows:
    if m == 'MATH-8B':
        page.show(f'MATH truth k={k}', t * 100, 1, section='The plug-in estimate is biased')
        page.show(f'MATH plug-in n={n} k={k}', e * 100, 1, section='The plug-in estimate is biased')
    else:
        page.show(f'8B plug-in bias n={n} k={k}', (t - e) * 100, 1, section='The plug-in estimate is biased')

# seeded: one evaluation of n = 20 samples per problem, 30 seeds (BASE 41,000,000)
print('\n  seeded evaluations, MATH, n = 20 per problem, k = 10 (BASE 41000000)')
est_u, est_p = [], []
for s in range(30):
    rng = np.random.default_rng([41000000, s])
    cs = rng.binomial(20, P['MATH-8B'])
    est_u.append(np.mean([pass_at_k(20, int(c), 10) for c in cs]))
    est_p.append(np.mean(1 - (1 - cs / 20) ** 10))
mu, mp = med_iqr(est_u), med_iqr(est_p)
print('   unbiased', mu, 'plug-in', mp, 'truth', truth('MATH-8B', 10))
OUT['seeded_bias'] = {'unbiased': mu, 'plugin': mp}
for lab, v in (('u', mu), ('p', mp)):
    for j, x in enumerate(v):
        page.show(f'seeded {lab}{j}', x * 100, 1, section='The plug-in estimate is biased')
page.show('seeded below truth count', sum(e < truth('MATH-8B', 10) for e in est_p), 0, near='of the 30')

# ---------------------------------------------------------------- variance
print('\n== Variance with the problems fixed (MATH, truth p_j = c_j / 10,000)')


def var_qhat(p, n, k):
    c = np.arange(n + 1)
    w = stats.binom.pmf(c, n, p)
    q = np.array([q_hat(n, int(cc), k) for cc in c])
    return float(np.dot(w, q * q) - (1 - p) ** (2 * k))


var_rows = {}
for n, k in [(5, 5), (10, 5), (20, 5), (50, 5), (200, 5), (10000, 5)]:
    v = float(np.sum([var_qhat(p, n, k) for p in P['MATH-8B']])) / 128 ** 2
    var_rows[(n, k)] = v
    print(f'  n={n} k={k}: SE of benchmark pass@5 = {math.sqrt(v) * 100:.2f} points')
OUT['var_rows'] = {f'{n},{k}': v for (n, k), v in var_rows.items()}
for (n, k), v in var_rows.items():
    if n <= 200:
        page.show(f'SE n={n}', math.sqrt(v) * 100, 2, section='The variance of the estimate')
# question sampling: total variance when the problems are a sample from a population of problems
th5 = 1 - (1 - P['MATH-8B']) ** 5
s2_between = float(np.var(th5, ddof=1))
page.show('SE problems sampled n=20', math.sqrt((s2_between + 128 * var_rows[(20, 5)]) / 128) * 100, 2,
          section='The variance of the estimate')
page.show('SE problems only', math.sqrt(s2_between / 128) * 100, 2, section='The variance of the estimate')
page.show('MATH pass@5 truth', float(th5.mean()) * 100, 1, section='The variance of the estimate')

# coverage of the Wald interval with the unbiased variance estimate (BASE 42,000,000)
print('\n  coverage of truth by estimate +- 1.96 SE, problems fixed, MATH, k = 5 (BASE 42000000)')
cov_rows = {}
for n in (10, 20, 50):
    t = float(th5.mean())
    shares = []
    for s in range(30):
        rng = np.random.default_rng([42000000, n, s])
        cs = rng.binomial(n, P['MATH-8B'], size=(1000, 128))
        hit = 0
        for row in cs:
            qk = np.array([q_hat(n, int(c), 5) for c in row])
            q2k = np.array([q_hat(n, int(c), 10) for c in row])
            est = 1 - qk.mean()
            se = math.sqrt(float(np.sum(qk * qk - q2k))) / 128
            hit += abs(est - t) <= 1.96 * se
        shares.append(hit / 1000)
    cov_rows[n] = med_iqr(shares)
    print(f'   n={n}: coverage median {cov_rows[n]}')
OUT['wald_coverage'] = cov_rows
for n, v in cov_rows.items():
    for j, x in enumerate(v):
        page.show(f'cov n={n} {j}', x, 3, section='The variance of the estimate')

# ---------------------------------------------------------------- pass@k against pass@1
print('\n== Bounds on pass@k from pass@1')
for m in MODELS:
    p1 = float(P[m].mean())
    for k in (5, 30):
        pk = truth(m, k)
        ub = 1 - (1 - p1) ** k
        print(f'  {m} k={k}: pass@1 {p1:.4f}, pass@k {pk:.4f}, bound 1-(1-pass@1)^k {ub:.4f}, k*pass@1 {k * p1:.3f}')
        if m == 'MATH-8B':
            page.show(f'MATH pass@{k}', pk * 100, 1, section='What pass@1 says about pass@k')
            page.show(f'MATH bound {k}', ub * 100, 1, section='What pass@1 says about pass@k')
        OUT.setdefault('bounds', {})[f'{m},{k}'] = (p1, pk, ub)

# reading a reported pass@30 backwards: pass@1 >= 1 - (1 - pass@30)^(1/30)
for pk in (0.5, 0.9, 0.99):
    lb = 1 - (1 - pk) ** (1 / 30)
    print(f'  pass@30 = {pk}: pass@1 at least {lb:.4f}')
    page.show(f'lb pass1 from pass30={pk}', lb * 100, 1, section='Worked problems')
    if pk == 0.99:
        page.show('lb pass1 rounded', lb * 100, 0, near='allows any pass@1')

# never solved in 10,000 samples: the largest p with P(c = 0) >= 0.05, and what it allows at k = 1,000
p_up = 1 - 0.05 ** (1 / 10000)
print(f'  never solved in 10,000: p <= {p_up:.3e} at 95%; pass@1000 at most {1 - (1 - p_up) ** 1000:.4f}')
page.show('p upper e4', p_up * 1e4, 2, section='Worked problems')
page.show('pass1000 upper', 1 - (1 - p_up) ** 1000, 3, section='Worked problems')
page.show('pass10000 upper', 1 - (1 - p_up) ** 10000, 2, section='Worked problems')
page.text('once in', f'{round(1 / p_up, -2):,.0f}', section='Worked problems')

# ---------------------------------------------------------------- majority voting
print('\n== Majority voting (votes drawn without replacement from the 10,000; BASE 43,000,000)')
KV = [1, 3, 5, 10, 30, 100, 300, 1000]
R = 100


def vote_credit(counts_correct, counts_wrong):
    """Expected credit of a plurality vote with ties broken uniformly at random: 1/t if the correct
    answer is among t answers sharing the largest count (and that count is positive), else 0."""
    top_w = counts_wrong.max(axis=1) if counts_wrong.shape[1] else np.zeros(len(counts_correct))
    nties = (counts_wrong == counts_correct[:, None]).sum(axis=1) if counts_wrong.shape[1] else 0
    win = counts_correct > top_w
    tie = (counts_correct == top_w) & (counts_correct > 0)
    return np.where(win, 1.0, np.where(tie, 1.0 / (1 + nties), 0.0))


maj = {}
limit = {}
for m in ('8B', '70B'):
    probs = data[m]
    lim = 0.0
    for p in probs:
        top = p['wrong'][0] if p['wrong'] else 0
        lim += 1.0 if p['c'] > top else (0.5 if p['c'] == top else 0.0)
    limit[m] = lim / len(probs)
    res = {k: [] for k in KV}
    for s in range(30):
        rng = np.random.default_rng([43000000, s])
        for k in KV:
            tot = 0.0
            for p in probs:
                colors = np.array([p['c'], p['none']] + p['wrong'], dtype=np.int64)
                draws = rng.multivariate_hypergeometric(colors, k, size=R)
                tot += vote_credit(draws[:, 0], draws[:, 2:]).mean()
            res[k].append(tot / len(probs))
    maj[m] = {k: med_iqr(v) for k, v in res.items()}
    print(f'  {m}: limit (share of problems whose most frequent answer is correct) {limit[m]:.4f}')
    for k in KV:
        print(f'    k={k}: majority {maj[m][k]}, coverage {truth(m, k):.4f}')
OUT['majority'] = {m: {str(k): v for k, v in maj[m].items()} for m in maj}
assert all(max(v[0] - v[1], v[2] - v[0]) <= 0.004 for mm in maj for v in maj[mm].values())   # 'within 0.4 points'
OUT['majority_limit'] = limit
n_mode = {m: sum(p['c'] > (p['wrong'][0] if p['wrong'] else 0) for p in data[m]) for m in ('8B', '70B')}
page.show('8B mode correct', n_mode['8B'], 0, near='of the 127')
page.show('70B mode correct', n_mode['70B'], 0, near='of the 127')
page.show('8B limit %', Fraction(n_mode['8B'], 127) * 100, 1, near='limit')
page.show('70B limit %', Fraction(n_mode['70B'], 127) * 100, 1, near='limit')
for k in (1, 5, 10, 100, 1000):
    page.show(f'8B maj k={k}', maj['8B'][k][0] * 100, 1, section='Majority voting')
    page.show(f'70B maj k={k}', maj['70B'][k][0] * 100, 1, section='Majority voting')
    page.show(f'8B cov k={k}', truth('8B', k) * 100, 1, section='Majority voting')
# problems where a single wrong answer beats the correct one
lose = [(p['c'], p['wrong'][0]) for p in data['8B'] if p['wrong'] and p['wrong'][0] > p['c']]
print('  8B problems with a wrong answer more frequent than the correct:', len(lose), sorted(lose)[:5])
page.show('8B losers', len(lose), 0, near='more often than the correct')
hard = min(data['8B'], key=lambda p: p['c'])
page.show('hardest top wrong', hard['wrong'][0], 0, near='single wrong answer occurs')
page.show('hardest c again', hard['c'], 0, near='single wrong answer occurs')
assert abs(limit['8B'] - maj['8B'][1000][0]) < 0.001 and abs(limit['70B'] - maj['70B'][100][0]) < 0.0005

# a worked problem: the vote on one problem, exact binomial and Hoeffding's bound
print('\n  Hoeffding bound against the exact vote, two answers (pi_c = 0.45, pi_w = 0.30, rest scattered)')
pc, pw = 0.45, 0.30
for k in (11, 51, 101, 501):
    # exact P(correct count > wrong count) for the trinomial (correct, the wrong answer, other)
    tot = 0.0
    for a in range(k + 1):
        for b in range(k - a + 1):
            if a > b:
                tot += stats.multinomial.pmf([a, b, k - a - b], k, [pc, pw, 1 - pc - pw])
    hb = math.exp(-k * (pc - pw) ** 2 / 2)
    print(f'   k={k}: P(correct strictly ahead) {tot:.4f}, Hoeffding bound on the failure {hb:.4f}')
    OUT.setdefault('hoeffding', {})[k] = (tot, hb)
    if k in (51, 501):
        page.show(f'exact ahead k={k}', tot, 3, section='Worked problems')
        page.show(f'hoeffding k={k}', hb, 3, section='Worked problems')
page.show('exact failure k=51', 1 - OUT['hoeffding'][51][0], 3, section='Worked problems')
page.show('term variance', Fraction(45 + 30, 100) - Fraction(15, 100) ** 2, 4, section='Worked problems')
kneed = math.ceil(2 * math.log(20) / (pc - pw) ** 2)
page.show('k needed hoeffding', kneed, 0, section='Worked problems')

# ---------------------------------------------------------------- coverage as k grows
print('\n== Coverage against k: Brown et al.\'s exponentiated power law, and a beta model (MATH)')
kgrid = np.unique(np.round(np.logspace(0, 4, 40)).astype(int))
covk = np.array([np.mean([pass_at_k(N, int(c), int(k)) for c in C['MATH-8B']]) for k in kgrid])


def epl(k, a, b):
    return np.exp(a * np.power(k, b))


(a_hat, b_hat), _ = optimize.curve_fit(epl, kgrid.astype(float), covk, p0=(-1.0, -0.3), maxfev=20000)
fit = epl(kgrid.astype(float), a_hat, b_hat)
maxerr = float(np.max(np.abs(fit - covk)))
print(f'  points {len(kgrid)}; fit c = exp(a k^b): a = {a_hat:.4f}, b = {b_hat:.4f}; largest error {maxerr:.4f}')
OUT['epl'] = {'a': float(a_hat), 'b': float(b_hat), 'maxerr': maxerr, 'k': kgrid.tolist(), 'cov': covk.tolist()}
page.show('epl points', len(kgrid), 0, near='points')
page.show('epl a', a_hat, 3, section='Coverage as the number of samples grows')
page.show('epl b', b_hat, 3, section='Coverage as the number of samples grows')
page.show('epl maxerr', maxerr * 100, 2, section='Coverage as the number of samples grows')
assert maxerr < 0.01   # 'within 1 point'

# beta-binomial maximum likelihood for the per-problem probabilities
cs = C['MATH-8B']


def nll(theta):
    al, be = np.exp(theta)
    return -float(np.sum(special.betaln(cs + al, N - cs + be) - special.betaln(al, be)))


opt = optimize.minimize(nll, x0=np.log([0.5, 1.5]), method='Nelder-Mead',
                        options={'xatol': 1e-10, 'fatol': 1e-10, 'maxiter': 20000})
al, be = np.exp(opt.x)
print(f'  beta-binomial MLE: alpha = {al:.4f}, beta = {be:.4f}')
fail_beta = np.exp(special.betaln(al, be + kgrid) - special.betaln(al, be))
OUT['beta'] = {'alpha': float(al), 'beta': float(be), 'fail': fail_beta.tolist()}
page.show('alpha', al, 3, section='Coverage as the number of samples grows')
page.show('beta', be, 2, section='Coverage as the number of samples grows')
KEX = (10, 100, 1000, 10000)
obs_fail = {k: 1 - float(np.mean([pass_at_k(N, int(c), k) for c in cs])) for k in KEX}
beta_fail = {k: math.exp(special.betaln(al, be + k) - special.betaln(al, be)) for k in KEX}
epl_fail = {k: 1 - math.exp(a_hat * k ** b_hat) for k in KEX}
for k in KEX:
    print(f'   k={k}: observed 1-coverage {obs_fail[k]:.4f}, beta model {beta_fail[k]:.4f}, epl {epl_fail[k]:.4f}')
    page.show(f'obs fail {k}', obs_fail[k] * 100, 1, section='Coverage as the number of samples grows')
    page.show(f'beta fail {k}', beta_fail[k] * 100, 1, section='Coverage as the number of samples grows')
# local slope of log(1 - coverage) against log k
for k1, k2 in ((10, 100), (100, 1000), (1000, 10000)):
    sl = (math.log(obs_fail[k2]) - math.log(obs_fail[k1])) / (math.log(k2) - math.log(k1))
    print(f'   slope of log failure between k={k1} and {k2}: {sl:.3f}')
    page.show(f'slope {k1}-{k2}', sl, 2, section='Coverage as the number of samples grows')
# share of the failure at k = 1,000 owed to the hardest problems
f1000 = (1 - P['MATH-8B']) ** 1000
order = np.argsort(P['MATH-8B'])
share5 = float(f1000[order[:5]].sum() / f1000.sum())
page.show('share of failure 5 hardest', share5 * 100, 0, section='Coverage as the number of samples grows')
page.show('problems c<=10', int((cs <= 10).sum()), 0, near='at most 10')
# asymptotic constant check: E(1-p)^k * k^alpha -> Gamma(alpha+beta)/Gamma(beta)
for k in (10 ** 3, 10 ** 5, 10 ** 7):
    v = math.exp(special.betaln(al, be + k) - special.betaln(al, be)) * k ** al
    print(f'   k={k}: k^alpha E(1-p)^k = {v:.4f}; limit Gamma(a+b)/Gamma(b) = '
          f'{math.exp(special.gammaln(al + be) - special.gammaln(be)):.4f}')

with open(HERE / 'data' / 'pass-at-k.json', 'w', encoding='utf-8') as f:
    json.dump(OUT, f, indent=1, default=float)
page.done()
