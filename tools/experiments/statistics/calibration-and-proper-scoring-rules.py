"""Every number in the library article calibration-and-proper-scoring-rules (Calibration and Proper
Scoring Rules).

System Python (NumPy, SciPy). Data: HELM Classic's MMLU runs through evaldata.classic() (8 models,
514 questions, the probability each model gave to the answer letter it chose, first of the three runs, which use the same five
prompt examples in different orders), and the small model run of mmlu_small_model.py (Qwen2.5-0.5B on a seeded sample of
4,000 MMLU test questions; the saved file data/mmlu-qwen2.5-0.5b.npz, read with NumPy).
Seeds: 30 seeds per experiment, seed = BASE + s, BASE stated at each experiment. About one minute.
Writes data/calibration-and-proper-scoring-rules.json for the figure script.

    python tools/experiments/statistics/calibration-and-proper-scoring-rules.py [--draft]
"""
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import optimize, stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import evaldata                      # noqa: E402
import mmlu_small_model              # noqa: E402
from pagecheck import Page          # noqa: E402

page = Page('calibration-and-proper-scoring-rules', allow_missing='--draft' in sys.argv)
show, text = page.show, page.text
OUT = {}


def med_iqr(x):
    q = np.percentile(np.asarray(x, float), [25, 50, 75])
    return q[1], q[0], q[2]


def bins_equal_width(conf, M):
    b = np.minimum((conf * M).astype(int), M - 1)
    return [np.flatnonzero(b == k) for k in range(M)]


def bins_equal_mass(conf, M):
    o = np.argsort(conf, kind='stable')
    return np.array_split(o, M)


def ece(conf, y, bins):
    n = len(y)
    return math.fsum(len(i) / n * abs(y[i].mean() - conf[i].mean()) for i in bins if len(i))


def debiased_sq(conf, y, bins):
    """Kumar et al. (2019) Definition 5.2: sum over bins of (n_b/n)[(obar - cbar)^2 - obar(1-obar)/(n_b-1)]."""
    n = len(y)
    tot = []
    for i in bins:
        if not len(i):
            continue
        o, cb = y[i].mean(), conf[i].mean()
        # a one-question bin has no variance estimate (n_b - 1 = 0): its plug-in term is kept uncorrected
        corr = o * (1 - o) / (len(i) - 1) if len(i) >= 2 else 0.0
        tot.append(len(i) / n * ((o - cb) ** 2 - corr))
    return math.fsum(tot)


def plugin_sq(conf, y, bins):
    n = len(y)
    return math.fsum(len(i) / n * (y[i].mean() - conf[i].mean()) ** 2 for i in bins if len(i))


def poisson_binomial(q):
    """Exact distribution of a sum of independent Bernoulli(q_i)."""
    dist = np.zeros(len(q) + 1); dist[0] = 1.0
    for k, qi in enumerate(q):
        dist[1:k + 2] = dist[1:k + 2] * (1 - qi) + dist[0:k + 1] * qi
        dist[0] *= (1 - qi)
    return dist


def expected_ece_calibrated(conf, bins):
    """Exact E[ECE] when outcomes are independent Bernoulli(conf): a perfectly calibrated forecaster
    with these forecasts, binned by these bins."""
    n = len(conf)
    tot = []
    for i in bins:
        if not len(i):
            continue
        q = conf[i]; nb = len(i); cb = q.mean()
        dist = poisson_binomial(q)
        tot.append(nb / n * math.fsum(dist * np.abs(np.arange(nb + 1) / nb - cb)))
    return math.fsum(tot)


def approx_ece_calibrated(conf, bins):
    """Normal approximation: sum (n_b/n) sqrt(2/pi) sd(obar_b), sd from sum q(1-q)/n_b^2."""
    n = len(conf)
    return math.fsum(len(i) / n * math.sqrt(2 / math.pi) * math.sqrt(np.sum(conf[i] * (1 - conf[i]))) / len(i)
                     for i in bins if len(i))


def brier_bin(y, p):
    return np.mean((p - y) ** 2)


def logloss_bin(y, p):
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


# ------------------------------------------------------------------------------------------------
print('== HELM Classic: confidence in the chosen letter ==')
c = evaldata.classic()
NAMES = {'openai_davinci': 'davinci', 'openai_curie': 'curie', 'openai_text-davinci-002': 'text-davinci-002',
         'openai_text-davinci-003': 'text-davinci-003', 'together_gpt-j-6b': 'GPT-J (6B)',
         'together_gpt-neox-20b': 'GPT-NeoX (20B)', 'together_opt-175b': 'OPT (175B)', 'together_bloom': 'BLOOM (176B)'}
nq = c.correct.shape[2]
show('questions', nq, 0, near='514')
table = {}
for m, key in enumerate(c.models):
    y = c.correct[m, 0].astype(float)
    p = c.confidence[m, 0].astype(float)
    nm = NAMES[key]
    acc, conf = y.mean(), p.mean()
    e10 = ece(p, y, bins_equal_width(p, 10))
    e15 = ece(p, y, bins_equal_width(p, 15))
    em = ece(p, y, bins_equal_mass(p, 10))
    bs = brier_bin(y, p); ll = logloss_bin(y, p)
    exp_cal = expected_ece_calibrated(p, bins_equal_width(p, 10))
    table[nm] = dict(acc=acc, conf=conf, e10=e10, e15=e15, em=em, bs=bs, ll=ll, exp=exp_cal, y=y, p=p)
    show(f'{nm} acc', acc, 3); show(f'{nm} mean conf', conf, 3)
    show(f'{nm} ECE10', e10, 3)
    if nm in ('GPT-NeoX (20B)', 'OPT (175B)', 'text-davinci-003'):
        show(f'{nm} ECE15', e15, 3); show(f'{nm} ECEmass', em, 3)
    show(f'{nm} Brier', bs, 3); show(f'{nm} log loss', ll, 3)
    if nm in ('davinci', 'GPT-NeoX (20B)', 'OPT (175B)', 'BLOOM (176B)'):
        show(f'{nm} E[ECE10] if calibrated', exp_cal, 3)

print('== the decomposition on binned forecasts ==')


def murphy(y, f):
    """Exact empirical decomposition for forecasts f taking finitely many values: (REL, RES, UNC, BS)."""
    n = len(y); obar = y.mean()
    rel = res = 0.0
    parts = []
    for v in np.unique(f):
        i = f == v
        ok = y[i].mean()
        parts.append((len(y[i]) / n * (v - ok) ** 2, len(y[i]) / n * (ok - obar) ** 2))
    rel = math.fsum(a for a, _ in parts); res = math.fsum(b for _, b in parts)
    unc = obar * (1 - obar)
    bs = np.mean((f - y) ** 2)
    assert abs(bs - (rel - res + unc)) < 1e-12
    return rel, res, unc, bs


decomp = {}
for nm in ('davinci', 'curie', 'text-davinci-002', 'text-davinci-003'):
    y, p = table[nm]['y'], table[nm]['p']
    bins = bins_equal_width(p, 10)
    f = p.copy()
    for i in bins:
        if len(i):
            f[i] = p[i].mean()
    rel, res, unc, bs = murphy(y, f)
    decomp[nm] = (rel, res, unc, bs)
    show(f'{nm} REL', rel, 4); show(f'{nm} RES', res, 4); show(f'{nm} UNC', unc, 4); show(f'{nm} BS binned', bs, 4)
    show(f'{nm} BS raw', brier_bin(y, p), 4)

print('== is davinci calibrated? Monte Carlo test with the ECE ==')
BASE_T = 41_000_000
y, p = table['davinci']['y'], table['davinci']['p']
bins = bins_equal_width(p, 10)
obs = table['davinci']['e10']
B = 9999
rng = np.random.default_rng(BASE_T)
sims = np.empty(B)
for b in range(B):
    ys = (rng.random(nq) < p).astype(float)
    sims[b] = ece(p, ys, bins)
pval = (1 + int((sims >= obs).sum())) / (B + 1)
show('davinci MC p-value', pval, 2)
show('davinci sim mean ECE', sims.mean(), 3)
for nm in [k for k in table if k != 'davinci']:
    yy, pp = table[nm]['y'], table[nm]['p']
    bb = bins_equal_width(pp, 10)
    rng = np.random.default_rng(BASE_T + 1)
    s2 = np.array([ece(pp, (rng.random(nq) < pp).astype(float), bb) for _ in range(B)])
    pv = (1 + int((s2 >= table[nm]['e10']).sum())) / (B + 1)
    table[nm]['pv'] = pv
    show(f'{nm} MC p-value', pv, 2 if pv > 0.01 else 4)

table['davinci']['pv'] = pval
from pagecheck import fmt  # noqa: E402
for nm in table:
    pv = table[nm]['pv']
    text(f'{nm} table row tail', f"| {fmt(table[nm]['ll'], 3)} | {fmt(pv, 2 if pv > 0.01 else 4)} |")

print('== the bias of the ECE for a calibrated forecaster: simulation over n ==')
BASE_B = 42_000_000
p003 = table['text-davinci-003']['p']
pdav = table['davinci']['p']
bias_rows = []
for n in (100, 300, 1000, 3000, 10000):
    for nm, pool in (('davinci', pdav), ('text-davinci-003', p003)):
        vals = []
        for s in range(30):
            rng = np.random.default_rng(BASE_B + s)
            reps = []
            for rep in range(100):
                conf = pool[rng.integers(0, len(pool), n)]
                yy = (rng.random(n) < conf).astype(float)
                reps.append(ece(conf, yy, bins_equal_width(conf, 15)))
            vals.append(np.mean(reps))
        m_, lo, hi = med_iqr(vals)
        bias_rows.append((nm, n, m_, lo, hi))
        if n in (100, 1000, 10000):
            show(f'calibrated ECE15 {nm} n={n}', m_, 3)
OUT['bias'] = bias_rows

print('== plug-in and debiased root squared calibration error (10 equal-width bins) ==')
for nm in table:
    y, p = table[nm]['y'], table[nm]['p']
    bb = bins_equal_width(p, 10)
    pl, db = plugin_sq(p, y, bb), debiased_sq(p, y, bb)
    table[nm]['rms_plugin'] = math.sqrt(pl)
    table[nm]['rms_debiased'] = math.sqrt(max(db, 0.0))
    table[nm]['sq_debiased'] = db
    show(f'{nm} RMS plugin', math.sqrt(pl), 3)
    if db > 0:
        show(f'{nm} RMS debiased', math.sqrt(db), 3)
    else:
        print(f'  {nm} debiased squared error negative: {db:.6f}')
    if nm in ('davinci', 'GPT-NeoX (20B)', 'OPT (175B)', 'BLOOM (176B)'):
        show(f'{nm} approx E[ECE] calibrated', approx_ece_calibrated(p, bb), 3)
# one-question bins: only BLOOM has one; its plug-in term is most of BLOOM's debiased squared error
single = {nm: [i for i in bins_equal_width(table[nm]['p'], 10) if len(i) == 1] for nm in table}
assert [nm for nm in single if single[nm]] == ['BLOOM (176B)'], single
ib = single['BLOOM (176B)'][0][0]
show('BLOOM singleton confidence', table['BLOOM (176B)']['p'][ib], 3)
assert table['BLOOM (176B)']['y'][ib] == 1.0
term = (1 / nq) * (1 - table['BLOOM (176B)']['p'][ib]) ** 2
assert term / table['BLOOM (176B)']['sq_debiased'] > 0.9, term / table['BLOOM (176B)']['sq_debiased']
assert abs(table['BLOOM (176B)']['rms_debiased'] - 0.021) < 0.0005
text('BLOOM debiased row', '| BLOOM (176B) | 0.042 | 0.021 |')
cb_ = table['BLOOM (176B)']['p'][ib]
show('BLOOM singleton 1-c', 1 - cb_, 3)
show('BLOOM singleton expected term', cb_ * (1 - cb_) / nq, 5)
show('BLOOM debiased squared', table['BLOOM (176B)']['sq_debiased'], 5)
for nm in ('davinci', 'GPT-NeoX (20B)', 'OPT (175B)'):
    assert table[nm]['sq_debiased'] < 0

print('== Theorem 9 example: temperature reorders confidences ==')


def softmax(z, T):
    z = np.asarray(z, float) / T
    e = np.exp(z - z.max())
    return e / e.sum()


for T_ in (1.0, 0.5):
    c1 = softmax([1, 0, 0, 0], T_).max(); c2 = softmax([2, 2, -10, -10], T_).max()
    show(f'flip T={T_} q1', c1, 3); show(f'flip T={T_} q2', c2, 3)
assert softmax([1, 0, 0, 0], 1).max() < softmax([2, 2, -10, -10], 1).max()
assert softmax([1, 0, 0, 0], 0.5).max() > softmax([2, 2, -10, -10], 0.5).max()

print('== worked problems ==')
# P1: three-bin Brier decomposition for text-davinci-003
y, p = table['text-davinci-003']['y'], table['text-davinci-003']['p']
edges = [(0.0, 0.5), (0.5, 0.9), (0.9, 1.0001)]
f = np.empty_like(p)
for lo_, hi_ in edges:
    i = (p >= lo_) & (p < hi_)
    f[i] = p[i].mean()
    show(f'P1 n [{lo_},{hi_})', int(i.sum()), 0, section='Worked problems')
    show(f'P1 conf [{lo_},{hi_})', p[i].mean(), 3, section='Worked problems')
    show(f'P1 obs [{lo_},{hi_})', y[i].mean(), 3, section='Worked problems')
    show(f'P1 right [{lo_},{hi_})', int(y[i].sum()), 0, section='Worked problems')
rel, res_, unc, bs = murphy(y, f)
show('P1 REL', rel, 4, section='Worked problems'); show('P1 RES', res_, 4, section='Worked problems')
show('P1 UNC', unc, 4, section='Worked problems'); show('P1 BS', bs, 4, section='Worked problems')
show('P1 obar', y.mean(), 4, section='Worked problems')
show('P1 REL share of BS', rel / bs, 2, section='Worked problems')
assert 1 / 3 < rel / bs < 0.5
# P3: a calibrated forecaster with all forecasts 0.7, one bin
for n in (10, 100):
    pc = Fraction(7, 10)
    ex = sum(Fraction(math.comb(n, x)) * pc ** x * (1 - pc) ** (n - x) * abs(Fraction(x, n) - pc) for x in range(n + 1))
    show(f'P3 exact E|obar-0.7| n={n}', ex, 4, section='Worked problems')
    show(f'P3 approx n={n}', math.sqrt(2 / math.pi) * math.sqrt(0.21 / n), 4, section='Worked problems')
# P4: davinci's top bin
y, p = table['davinci']['y'], table['davinci']['p']
bb = bins_equal_width(p, 10)
top = [i for i in bb if len(i) >= 2][-1]
nb = len(top); ob = y[top].mean(); cb = p[top].mean()
show('P4 n_b', nb, 0, section='Worked problems'); show('P4 right', int(y[top].sum()), 0, section='Worked problems')
show('P4 obar', ob, 4, section='Worked problems'); show('P4 cbar', cb, 4, section='Worked problems')
show('P4 plugin', (ob - cb) ** 2, 4, section='Worked problems')
show('P4 correction', ob * (1 - ob) / (nb - 1), 4, section='Worked problems')
show('P4 debiased', (ob - cb) ** 2 - ob * (1 - ob) / (nb - 1), 4, section='Worked problems')
show('P4 bin lower edge', np.floor(cb * 10) / 10, 1, section='Worked problems')

print('== Qwen2.5-0.5B on 4,000 MMLU questions: four-way probabilities ==')
q = mmlu_small_model.load()
show('qwen questions', q.n, 0, near='4,000')
pred = q.p.argmax(1)
corr = (pred == q.answer).astype(float)
show('qwen acc', corr.mean(), 3)
show('qwen mass outside letters median', np.median(q.p_bad), 3)
conf = q.p.max(1)
show('qwen mean conf', conf.mean(), 3)
rng = np.random.default_rng(43_000_000)
perm = rng.permutation(q.n)
fit, ev = perm[: q.n // 2], perm[q.n // 2:]
logit = np.log(q.p)                                    # log-probabilities of the four letters


def probs(T, idx):
    z = logit[idx] / T
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def nll(T, idx):
    pr = probs(T, idx)
    return -np.mean(np.log(pr[np.arange(len(idx)), q.answer[idx]]))


res = optimize.minimize_scalar(lambda T: nll(T, fit), bounds=(0.05, 20), method='bounded',
                               options={'xatol': 1e-10})
T = res.x
show('temperature', T, 3)


def metrics(pr, idx):
    y = (pr.argmax(1) == q.answer[idx]).astype(float)
    cf = pr.max(1)
    onehot = np.eye(4)[q.answer[idx]]
    return dict(acc=y.mean(), conf=cf.mean(), ece=ece(cf, y, bins_equal_width(cf, 10)),
                ecem=ece(cf, y, bins_equal_mass(cf, 10)),
                brier=np.mean(np.sum((pr - onehot) ** 2, axis=1)),
                ll=-np.mean(np.log(pr[np.arange(len(idx)), q.answer[idx]])))


before, after = metrics(probs(1.0, ev), ev), metrics(probs(T, ev), ev)
for k in ('acc', 'conf', 'ece', 'ecem', 'brier', 'll'):
    show(f'qwen {k} before', before[k], 3); show(f'qwen {k} after', after[k], 3)
assert before['acc'] == after['acc']
show('qwen eval acc', before['acc'], 3)
assert round(100 * (1 - after['ece'] / before['ece'])) == 39, after['ece'] / before['ece']
text('qwen ECE reduction', 'by 39%')
show('P3 sqrt(2/pi)', math.sqrt(2 / math.pi), 4, section='Worked problems')
show('P3 sqrt(.21/10)', math.sqrt(0.21 / 10), 4, section='Worked problems')
show('P3 sqrt(.21/100)', math.sqrt(0.21 / 100), 5, section='Worked problems')
for tag, TT in (('before', 1.0), ('after', T)):
    pr = probs(TT, ev)
    cf = pr.max(1); yy = (pr.argmax(1) == q.answer[ev]).astype(float)
    bb = bins_equal_width(cf, 10)
    e_cal = expected_ece_calibrated(cf, bb)
    show(f'qwen E[ECE] calibrated {tag}', e_cal, 3)
    obs_e = ece(cf, yy, bb)
    rng = np.random.default_rng(BASE_T + 2)
    s3 = np.array([ece(cf, (rng.random(len(cf)) < cf).astype(float), bb) for _ in range(B)])
    pv = (1 + int((s3 >= obs_e).sum())) / (B + 1)
    show(f'qwen MC p-value {tag}', pv, 2 if pv > 0.01 else 4)
OUT['qwen'] = dict(T=T)
# reliability data for the figure
for tag, pr in (('before', probs(1.0, ev)), ('after', probs(T, ev))):
    y = (pr.argmax(1) == q.answer[ev]).astype(float); cf = pr.max(1)
    OUT['qwen_' + tag] = [(float(cf[i].mean()), float(y[i].mean()), int(len(i))) for i in bins_equal_width(cf, 10) if len(i)]
for nm in ('davinci', 'text-davinci-002', 'text-davinci-003'):
    yy, pp = table[nm]['y'], table[nm]['p']
    OUT['helm_' + nm] = [(float(pp[i].mean()), float(yy[i].mean()), int(len(i))) for i in bins_equal_width(pp, 10) if len(i)]

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'calibration-and-proper-scoring-rules.json').write_text(json.dumps(OUT, indent=0, default=float))
page.done()
