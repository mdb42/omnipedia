"""Every number in the library article estimating-rare-event-rates (Estimating Rare Event Rates).

System Python (NumPy, SciPy). Data: the small model run of mmlu_small_model.py (Qwen2.5-0.5B on a
seeded sample of 4,000 MMLU test questions): for each question the exact probability that the
model's next token after "Answer:" is " E", a letter that is not one of the four options, and the
probability that it is not one of the four valid letters at all. The 4,000 questions serve as the
population of prompts; simulated evaluations draw prompts from it with replacement and sample one
answer per prompt from the exact probabilities.
Seeds: 30 seeds per experiment, seed = BASE + s, BASE stated at each experiment. About two minutes.
Writes data/estimating-rare-event-rates.json for the figure script.

    python tools/experiments/statistics/estimating-rare-event-rates.py [--draft]
"""
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mmlu_small_model              # noqa: E402
from pagecheck import Page          # noqa: E402

page = Page('estimating-rare-event-rates', allow_missing='--draft' in sys.argv)
show, text = page.show, page.text
OUT = {}
ALPHA = 0.05


def med_iqr(x):
    q = np.percentile(np.asarray(x, float), [25, 50, 75])
    return q[1], q[0], q[2]


def binom_upper(x, n, a=ALPHA):
    """Exact one-sided 1 - a upper bound for a binomial proportion (Clopper-Pearson, one side)."""
    return 1.0 if x >= n else stats.beta.ppf(1 - a, x + 1, n - x)


def poisson_upper(x, a=ALPHA):
    """Exact one-sided 1 - a upper bound for a Poisson mean: the 1 - a quantile of Gamma(x + 1)."""
    return stats.gamma.ppf(1 - a, x + 1)


# ------------------------------------------------------------------------------------------------
print('== zero events: exact bounds ==')
for n in (100, 1000):
    show(f'binomial bound n={n}', binom_upper(0, n), 5)
    show(f'3/n n={n}', 3 / n, 4)
    assert abs(binom_upper(0, n) - (1 - ALPHA ** (1 / n))) < 1e-12
show('-ln 0.05', -math.log(ALPHA), 4)
# the ordering 1 - alpha^(1/n) < -ln(alpha)/n, from 1 - e^(-x) < x
for n in (1, 10, 100, 1000, 10 ** 6):
    assert 1 - ALPHA ** (1 / n) < -math.log(ALPHA) / n

print('== a few events: one-sided 95% factors ==')
fac = []
for x in range(6):
    lam = poisson_upper(x)
    b1000 = 1000 * binom_upper(x, 1000)
    fac.append((x, lam, b1000))
    show(f'poisson factor x={x}', lam, 2)
    show(f'binomial n=1000 x n-bound x={x}', b1000, 2)
    # check the gamma quantile against the Poisson tail directly
    assert abs(stats.poisson.cdf(x, lam) - ALPHA) < 1e-9
    assert b1000 < lam
OUT['factors'] = fac

print('== Bayes with a uniform prior ==')
for n in (100, 1000):
    show(f'uniform-prior bound n={n}', 1 - ALPHA ** (1 / (n + 1)), 5)
    assert abs(stats.beta.ppf(1 - ALPHA, 1, n + 1) - (1 - ALPHA ** (1 / (n + 1)))) < 1e-12
    show(f'posterior mean n={n}', Fraction(1, n + 2), 5)
# predictive probability of no events in N further trials
for n, N in ((1000, 1000), (1000, 100_000), (1000, 1_000_000)):
    pr = Fraction(n + 1, n + N + 1)
    show(f'pred no event n={n} N={N}', pr, 4)
    # check by numerical integration of (1-p)^N against the Beta(1, n+1) posterior
    val = stats.beta.expect(lambda p: (1 - p) ** N, args=(1, n + 1))
    assert abs(val - float(pr)) < 1e-6, (val, pr)

print('== planning a demonstration ==')
r = 0.001
n0 = math.ceil(math.log(ALPHA) / math.log(1 - r))
show('n zero-failure plan', n0, 0)
for frac in (1, 0.5, 0.1):
    show(f'pass prob p={frac}r', (1 - frac * r) ** n0, 3)
# allowing one failure: smallest n with P(X <= 1 | p = r) <= alpha
n1 = n0
while stats.binom.cdf(1, n1, r) > ALPHA:
    n1 += 1
show('n one-failure plan', n1, 0)
for frac in (1, 0.5, 0.1):
    show(f'pass prob one-failure p={frac}r', stats.binom.cdf(1, n1, frac * r), 3)
OUT['oc'] = [(fr, (1 - fr * r) ** n0, float(stats.binom.cdf(1, n1, fr * r))) for fr in np.linspace(0, 2, 81)]

print('== repeated samples per prompt: the heterogeneity trap ==')
m, K, f = 50, 10, 0.02
show('P(no events)', (1 - f) ** m, 3)
naive = binom_upper(0, m * K); valid = binom_upper(0, m)
show('naive bound', naive, 5); show('valid bound', valid, 4)
# exact coverage of the naive bound under this model: X = K * Bin(m, f)
cov_naive = math.fsum(stats.binom.pmf(j, m, f) for j in range(m + 1) if binom_upper(K * j, m * K) >= f)
cov_valid = math.fsum(stats.binom.pmf(j, m, f) for j in range(m + 1) if binom_upper(j, m) >= f)
show('naive coverage', cov_naive, 3); show('valid coverage', cov_valid, 3)

print('== the small model: probability of answering with a letter that is not an option ==')
q = mmlu_small_model.load()
N = q.n
show('prompts', N, 0, near='4,000')
pe = q.p_e
pbad = q.p_bad
show('mean P(E)', pe.mean(), 7)
OUT['pe'] = np.sort(pe).tolist()
print('  quantiles of P(E):', np.percentile(pe, [0, 50, 90, 99, 100]))
print('  quantiles of P(bad):', np.percentile(pbad, [0, 50, 90, 99, 100]))
pbar = pe.mean()
show('median P(E)', np.median(pe), 8)
show('max P(E)', pe.max(), 5)
show('mean P(bad)', pbad.mean(), 4)
show('sd P(E)', pe.std(), 7)
top1 = np.sort(pe)[::-1]
show('share of mean from top 1%', top1[:N // 100].sum() / pe.sum(), 2)
show('share of mean from top 10 prompts', top1[:10].sum() / pe.sum(), 2)
show('expected events 1000 one-sample', 1000 * pbar, 3)
show('1/pbar', 1 / pbar, 0)
for Nd in (1000, 10_000, 100_000):
    show(f'aggregate risk N={Nd}', 1 - (1 - pbar) ** Nd, 3)

print('== counting: one sampled answer per prompt ==')
BASE_C = 51_000_000
R = 1000
cnt_rows = {}
for m in (1000, 4000):
    zero, cover = [], []
    for s in range(30):
        rng = np.random.default_rng(BASE_C + s)
        idx = rng.integers(0, N, size=(R, m))
        ev = rng.random((R, m)) < pe[idx]
        x = ev.sum(axis=1)
        zero.append((x == 0).mean())
        ub = np.array([binom_upper(int(k), m) for k in x])
        cover.append((ub >= pbar).mean())
    cnt_rows[m] = (med_iqr(zero), med_iqr(cover))
    show(f'count m={m} share zero', cnt_rows[m][0][0], 3)
    show(f'count m={m} coverage', cnt_rows[m][1][0], 3)
    show(f'exact P(zero) m={m}', (1 - pbar) ** m, 3)

print('== averaging the computed probabilities ==')
var_p = pe.var()
var_count = pbar * (1 - pbar)
show('variance ratio count/prob', var_count / var_p, 0)
show('relative SE count m=1000', math.sqrt(var_count / 1000) / pbar, 2)
show('relative SE prob m=1000', math.sqrt(var_p / 1000) / pbar, 2)
BASE_P = 52_000_000
prob_rows = {}
for m in (100, 1000):
    cover, rel_err = [], []
    for s in range(30):
        rng = np.random.default_rng(BASE_P + s)
        idx = rng.integers(0, N, size=(R, m))
        v = pe[idx]
        mean = v.mean(axis=1)
        sd = v.std(axis=1, ddof=1)
        ub = mean + stats.t.ppf(0.95, m - 1) * sd / math.sqrt(m)
        cover.append((ub >= pbar).mean())
        rel_err.append(np.median(np.abs(np.log10(mean / pbar))))
    prob_rows[m] = (med_iqr(cover), med_iqr(rel_err))
    show(f'prob m={m} t-bound coverage', prob_rows[m][0][0], 3)
    show(f'prob m={m} coverage q1', prob_rows[m][0][1], 3)
    show(f'prob m={m} coverage q3', prob_rows[m][0][2], 3)
    show(f'prob m={m} median abs log10 error', prob_rows[m][1][0], 2)

print('== the worst prompt: Gumbel-tail extrapolation ==')
score = -np.log(-np.log(pe))
desc = np.sort(score)[::-1]


def gumbel_forecast(top, m, n_dep, kfit=10):
    """OLS of ln(k/m) on the k-th highest score, k = 1..kfit; solve ln(1/n_dep) = a s + b."""
    k = np.arange(1, kfit + 1)
    a, b = np.polyfit(top[:kfit], np.log(k / m), 1)
    s_star = (np.log(1 / n_dep) - b) / a
    return math.exp(-math.exp(-s_star)), a, b


truth = {}
for nd in (1000, 4000):
    kth = N // nd
    truth[nd] = np.sort(pe)[::-1][kth - 1]
    show(f'true Q n={nd}', truth[nd], 5)
BASE_G = 53_000_000
gt_rows = {}
for m in (100, 400):
    for nd in (1000, 4000):
        e_g, e_n, under = [], [], []
        for s in range(30):
            rng = np.random.default_rng(BASE_G + s)
            eg, en, un = [], [], []
            for rep in range(100):
                idx = rng.choice(N, size=m, replace=False)
                top = np.sort(score[idx])[::-1]
                f, _, _ = gumbel_forecast(top, m, nd)
                eg.append(abs(math.log10(f / truth[nd])))
                en.append(abs(math.log10(pe[idx].max() / truth[nd])))
                un.append(f < truth[nd])
            e_g.append(np.median(eg)); e_n.append(np.median(en)); under.append(np.mean(un))
        gt_rows[(m, nd)] = (med_iqr(e_g), med_iqr(e_n), med_iqr(under))
        show(f'gumbel err m={m} n={nd}', gt_rows[(m, nd)][0][0], 2)
        show(f'naive err m={m} n={nd}', gt_rows[(m, nd)][1][0], 2)
        show(f'gumbel under m={m} n={nd}', gt_rows[(m, nd)][2][0], 2)
# one illustrative fit for the figure (seed BASE_G)
rng = np.random.default_rng(BASE_G)
idx = rng.choice(N, size=400, replace=False)
top = np.sort(score[idx])[::-1]
f, a_, b_ = gumbel_forecast(top, 400, 4000)
OUT['tail'] = dict(scores_sorted_desc=desc.tolist(), eval_top=top[:10].tolist(), m=400, a=a_, b=b_,
                   label_all=f'all {N:,} prompts', label_eval='10 highest of 400 evaluation prompts, with the fitted line')
show('fig forecast n=4000', f, 4)
show('fig eval max', pe[idx].max(), 4)

print('== successors of three ==')
show('increment 0 to 1', poisson_upper(1) - poisson_upper(0), 2)
incs = [poisson_upper(x + 1) - poisson_upper(x) for x in range(1, 5)]
show('smallest increment', min(incs), 2); show('largest increment', max(incs), 2)

print('== worked problems ==')
n = 500
show('P1 exact', binom_upper(0, n), 5, section='Worked problems')
show('P1 3/n', 3 / n, 3, section='Worked problems')
show('P1 poisson', -math.log(ALPHA) / n, 5, section='Worked problems')
show('P1 uniform prior', 1 - ALPHA ** (1 / (n + 1)), 5, section='Worked problems')
show('P1 posterior mean', Fraction(1, n + 2), 5, section='Worked problems')
show('P1 1/502 percent', 100 * Fraction(1, n + 2), 2, section='Worked problems')
n, x = 2000, 2
show('P2 estimate', Fraction(x, n), 3, section='Worked problems')
show('P2 binomial', binom_upper(x, n), 5, section='Worked problems')
show('P2 poisson', poisson_upper(x) / n, 5, section='Worked problems')
show('P2 two-sided upper', stats.beta.ppf(0.975, x + 1, n - x), 5, section='Worked problems')
r3 = 0.0005
n3 = math.ceil(math.log(ALPHA) / math.log(1 - r3))
show('P3 n', n3, 0, section='Worked problems')
show('P3 pass prob at pbar', (1 - pbar) ** n3, 3, section='Worked problems')
show('P3 n*pbar', n3 * pbar, 2, section='Worked problems')
show('P3 pbar/r', pbar / r3, 2, section='Worked problems')
n3b = n3
while stats.binom.cdf(1, n3b, r3) > ALPHA:
    n3b += 1
show('P3 one-failure n', n3b, 0, section='Worked problems')
show('P3 one-failure pass prob', stats.binom.cdf(1, n3b, pbar), 2, section='Worked problems')
assert stats.binom.cdf(1, n3b, pbar) < 0.5

print('== tokens beginning with E in the pinned vocabulary ==')
import urllib.request  # noqa: E402
vocab_path = mmlu_small_model.CACHE / 'vocab-060db649.json'
if not vocab_path.exists():
    url = (f'https://huggingface.co/{mmlu_small_model.MODEL}/resolve/{mmlu_small_model.REVISION}/vocab.json')
    req = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
    with urllib.request.urlopen(req, timeout=120) as resp:
        vocab_path.write_bytes(resp.read())
vocab = json.loads(vocab_path.read_text(encoding='utf-8'))
e_tokens = [t for t in vocab if t.replace('Ġ', ' ').strip().startswith('E')]
assert 'E' in vocab and 'ĠE' in vocab
show('tokens beginning with E', len(e_tokens), 0)
N4 = 10_000
show('P4 true risk', 1 - (1 - pbar) ** N4, 3, section='Worked problems')
show('P4 predictive clean', Fraction(1001, 1001 + N4), 4, section='Worked problems')
show('P4 predictive risk', 1 - Fraction(1001, 1001 + N4), 3, section='Worked problems')
show('P4 expected events', N4 * pbar, 2, section='Worked problems')
show('P4 risk at 0.00002', 1 - (1 - 0.00002) ** N4, 2, section='Worked problems')
show('zero-event bound / truth', binom_upper(0, 1000) / pbar, 1)

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'estimating-rare-event-rates.json').write_text(json.dumps(OUT, indent=0, default=float))
page.done()
