"""Numbers for the library article selective-inference (Selective Inference and the Garden of Forking
Paths), unit Multiple Testing.

Run from the repository root with the system Python (NumPy, SciPy, pandas for the NHANES files):

    python tools/experiments/statistics/selective-inference.py

About 1 to 2 minutes. Data: HELM MMLU per-question results through evaldata.py (cached, hash-checked) and the
NHANES 2017-2018 adults of ../applied-statistics/probdata.nhanes_risk() (CDC files, hash-checked).

Parts
1. Exact: expected maximum of K standard normals, the sqrt(2 ln K) bound, equicorrelated case.
2. The file drawer (Fithian, Sun and Taylor's Example 1) and the significance filter worked exactly:
   the truncated-normal conditional p-value, interval and median-unbiased estimate for z = 2.2.
3. Conditional coverage of the naive and selective intervals under the significance filter (seeds 1..30).
4. The winner among six HELM models on a random 200-question benchmark (seeds 1..30, 1,000 benchmarks
   each): bias, and coverage and width of the naive, Bonferroni, split-sample and selective intervals;
   bias for other benchmark sizes.
5. Choosing the best of three prompt draws (HELM Classic, eight models, 514 questions; seeds 1..30).
6. The garden of forking paths on NHANES: random labels, 30 analysis paths (seeds 1..30, 1,000 studies).
Writes data/selective-inference.json and checks the article.
"""
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
from scipy import integrate, stats
from scipy.special import log_ndtr, ndtr

import evaldata

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
N01 = NormalDist()
Z975 = N01.inv_cdf(0.975)
R = {}


def med_iqr(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 25)), float(np.percentile(v, 75))


# ---------------------------------------------------------------- 1. expected maximum
def emax(K):
    """E max of K independent standard normals: integral of x K phi(x) Phi(x)^(K-1)."""
    return integrate.quad(lambda x: x * K * stats.norm.pdf(x) * stats.norm.cdf(x) ** (K - 1), -12, 12, limit=200)[0]


E = {K: emax(K) for K in range(1, 7)}
assert abs(E[2] - 1 / math.sqrt(math.pi)) < 1e-10
assert abs(E[3] - 1.5 / math.sqrt(math.pi)) < 1e-10
R['emax'] = {str(K): E[K] for K in E}
R['bound'] = {str(K): math.sqrt(2 * math.log(K)) for K in range(2, 7)}
for K in range(2, 7):
    assert E[K] <= R['bound'][str(K)]
R['emax_1000'] = emax(1000)
R['bound_1000'] = math.sqrt(2 * math.log(1000))


# ---------------------------------------------------------------- truncated normal tools
def logdiff(la, lb):
    """log(exp(la) - exp(lb)) for la >= lb."""
    return la + np.log1p(-np.exp(np.minimum(lb - la, 0.0)))


def tn_cdf(x, mu, sd, a, b):
    """CDF at x of N(mu, sd^2) truncated to [a, b] (b may be inf), stable in both tails."""
    x, mu, sd, a, b = np.broadcast_arrays(*map(lambda v: np.asarray(v, float), (x, mu, sd, a, b)))
    ua, ux, ub = (a - mu) / sd, (x - mu) / sd, (b - mu) / sd
    out = np.empty(ua.shape)
    up = ua > 0                         # work with upper tails: F = (S(a) - S(x)) / (S(a) - S(b))
    lsa, lsx, lsb = log_ndtr(-ua), log_ndtr(-ux), log_ndtr(-ub)
    num = logdiff(lsa, lsx)
    den = logdiff(lsa, lsb)
    out[up] = np.exp(num[up] - den[up])
    lca, lcx, lcb = log_ndtr(ua), log_ndtr(ux), log_ndtr(ub)
    num2 = logdiff(lcx, lca)
    den2 = logdiff(lcb, lca)
    lo = ~up
    out[lo] = np.exp(num2[lo] - den2[lo])
    return np.clip(out, 0.0, 1.0)


def tn_solve(x, sd, a, b, target, width=40.0, it=80):
    """mu with tn_cdf(x, mu, sd, a, b) = target; the CDF decreases in mu (Lemma 2 of the article)."""
    x, sd, a, b = np.broadcast_arrays(*map(lambda v: np.asarray(v, float), (x, sd, a, b)))
    lo = x - width * sd
    hi = x + width * sd
    for _ in range(it):
        mid = (lo + hi) / 2
        f = tn_cdf(x, mid, sd, a, b)
        lo = np.where(f > target, mid, lo)
        hi = np.where(f > target, hi, mid)
    return (lo + hi) / 2


# ---------------------------------------------------------------- 2. file drawer and significance filter
FD = {}
FD['p_cond'] = 2 * N01.cdf(-Z975) / (2 * N01.cdf(-1.0))
FD['c'] = -N01.inv_cdf(0.05 * N01.cdf(-1.0))
FD['P_sel'] = 2 * N01.cdf(-1.0)
zobs = 2.2
c = Z975
FD['naive'] = (zobs - Z975, zobs + Z975)
FD['p_naive'] = 2 * N01.cdf(-zobs)
FD['p_sel_one'] = N01.cdf(-zobs) / N01.cdf(-c)            # P(Z >= 2.2 | Z > 1.96), theta = 0
FD['L'] = float(tn_solve(zobs, 1.0, c, np.inf, 0.975))
FD['U'] = float(tn_solve(zobs, 1.0, c, np.inf, 0.025))
FD['med'] = float(tn_solve(zobs, 1.0, c, np.inf, 0.5))
for th, tgt in ((FD['L'], 0.975), (FD['U'], 0.025), (FD['med'], 0.5)):
    assert abs(float(tn_cdf(zobs, th, 1.0, c, np.inf)) - tgt) < 1e-9
# a larger observed value: z = 4
FD['L4'] = float(tn_solve(4.0, 1.0, c, np.inf, 0.975))
FD['U4'] = float(tn_solve(4.0, 1.0, c, np.inf, 0.025))
FD['med4'] = float(tn_solve(4.0, 1.0, c, np.inf, 0.5))
FD['p_sel_4'] = N01.cdf(-4.0) / N01.cdf(-c)
FD['sf4'] = N01.cdf(-4.0)
FD['sf22'] = N01.cdf(-zobs)
FD['sfc'] = N01.cdf(-c)
FD['sf1'] = N01.cdf(-1.0)
# conditional mean of Z given Z > c, theta = 0 and theta = 1 (the bias of the published estimate)
FD['cond_mean_0'] = stats.norm.pdf(c) / stats.norm.sf(c)
FD['cond_mean_1'] = 1 + stats.norm.pdf(c - 1) / stats.norm.sf(c - 1)
FD['power_1'] = stats.norm.sf(c - 1)
R['filter'] = FD

# ---------------------------------------------------------------- 3. conditional coverage, significance filter
cov = {}
for th in (0.0, 1.0, 2.0, 3.0):
    naive, sel = [], []
    for seed in range(1, 31):
        rng = np.random.default_rng(seed)
        zz = th + rng.standard_normal(200_000)
        zz = zz[zz > c][:2000]
        assert len(zz) == 2000
        Lz = tn_solve(zz, 1.0, c, np.inf, 0.975)
        Uz = tn_solve(zz, 1.0, c, np.inf, 0.025)
        naive.append(float(np.mean(np.abs(zz - th) <= Z975)))
        sel.append(float(np.mean((Lz <= th) & (th <= Uz))))
    cov[str(th)] = {'naive': med_iqr(naive), 'sel': med_iqr(sel), 'P_sel': float(stats.norm.sf(c - th))}
R['filter_cov'] = cov

# ---------------------------------------------------------------- 4. the winner among six HELM models
r = evaldata.mmlu()
SIX = ['meta_llama-3-70b', 'google_text-unicorn@001', 'qwen_qwen1.5-72b', 'mistralai_mixtral-8x22b',
       'anthropic_claude-3-sonnet-20240229', '01-ai_yi-34b']
ix = [list(r.models).index(nm) for nm in SIX]
Cm = r.correct[ix].astype(float)
NQ = Cm.shape[1]
mu = Cm.mean(1)
K = len(SIX)
corr = np.corrcoef(Cm)
off = corr[~np.eye(K, dtype=bool)]
R['helm'] = {'NQ': NQ, 'models': SIX, 'acc': mu.tolist(), 'corr_min': float(off.min()), 'corr_max': float(off.max()),
             'corr_mean': float(off.mean())}
assert np.argmax(mu) == 0


def winner_draws(n, rng, draws, cc=0.5):
    out = {k: [] for k in ('ties', 'bias', 'win_best', 'naive', 'bonf', 'split', 'sel', 'w_naive', 'w_bonf', 'w_split',
                           'w_sel', 'med_bias', 'win')}
    zb = N01.inv_cdf(1 - 0.05 / (2 * K))
    S = np.stack([rng.choice(NQ, n, replace=False) for _ in range(draws)])        # draws x n
    X = Cm[:, S]                                                                # K x draws x n
    xbar = X.mean(2)                                                            # K x draws
    w = np.argmax(xbar, 0)
    d = np.arange(draws)
    xw = xbar[w, d]
    mw = mu[w]
    out['bias'] = xw - mw
    out['win'] = w
    out['win_best'] = (w == 0).astype(float)
    se = np.sqrt(xw * (1 - xw) / n)
    out['naive'] = (np.abs(xw - mw) <= Z975 * se).astype(float)
    out['w_naive'] = 2 * Z975 * se
    out['bonf'] = (np.abs(xw - mw) <= zb * se).astype(float)
    out['w_bonf'] = 2 * zb * se
    # split: choose on the first half, interval from the second half
    h = n // 2
    w1 = np.argmax(X[:, :, :h].mean(2), 0)
    x2 = X[w1, d, h:].mean(1)
    se2 = np.sqrt(x2 * (1 - x2) / (n - h))
    out['split'] = (np.abs(x2 - mu[w1]) <= Z975 * se2).astype(float)
    out['w_split'] = 2 * Z975 * se2
    # selective (polyhedral) interval: Sigma estimated from the sample, divisor n, then / n
    Xc = X - xbar[:, :, None]
    Sig = np.einsum('idq,jdq->dij', Xc, Xc) / n / n                            # draws x K x K
    sww = Sig[d, w, w]
    cvec = Sig[d, :, w] / sww[:, None]                                          # draws x K
    zres = xbar.T - cvec * xw[:, None]
    lo = np.full(draws, -np.inf)
    hi = np.full(draws, np.inf)
    h = cc / n                          # continuity correction: scores lie on a lattice of step 1/n
    for j in range(K):
        cj = cvec[:, j]
        zj = zres[:, j] - h
        mask = (j != w)
        with np.errstate(divide='ignore', invalid='ignore'):
            bound = zj / (1 - cj)
        lo = np.where(mask & (cj < 1), np.maximum(lo, bound), lo)
        hi = np.where(mask & (cj > 1), np.minimum(hi, bound), hi)
    assert np.all(lo <= xw + 1e-12) and np.all(xw <= hi + 1e-12)
    out['ties'] = (xw - lo <= h + 1e-12).astype(float) if cc else (xw - lo <= 1e-12).astype(float)
    sd = np.sqrt(sww)
    L = tn_solve(xw, sd, lo, hi, 0.975)
    U = tn_solve(xw, sd, lo, hi, 0.025)
    M = tn_solve(xw, sd, lo, hi, 0.5)
    out['sel'] = ((L <= mw) & (mw <= U)).astype(float)
    out['w_sel'] = U - L
    out['med_bias'] = M - mw
    return out


H = {}
DRAWS = 1000
runs = []
for seed in range(1, 31):
    runs.append(winner_draws(200, np.random.default_rng(seed), DRAWS))
for k in ('bias', 'win_best', 'naive', 'bonf', 'split', 'sel', 'med_bias'):
    H[k] = med_iqr([float(np.mean(o[k])) for o in runs])
# without the continuity correction: the boundary ties and the interval fails
runs0 = [winner_draws(200, np.random.default_rng(seed), DRAWS, cc=0.0) for seed in range(1, 31)]
H['sel_nocc'] = med_iqr([float(np.mean(o['sel'])) for o in runs0])
H['ties_nocc'] = med_iqr([float(np.mean(o['ties'])) for o in runs0])
H['med_bias_nocc'] = med_iqr([float(np.mean(o['med_bias'])) for o in runs0])
for k in ('w_naive', 'w_bonf', 'w_split', 'w_sel'):
    H[k] = med_iqr([float(np.median(o[k])) for o in runs])
# conditional on which model won (pooled over all 30,000 benchmarks)
allw = np.concatenate([o['win'] for o in runs])
for k in ('naive', 'bonf', 'split', 'sel'):
    allv = np.concatenate([o[k] for o in runs])
    H[k + '_by_winner'] = [(int((allw == j).sum()), float(allv[allw == j].mean()) if (allw == j).any() else None) for j in range(K)]
allb = np.concatenate([o['bias'] for o in runs])
H['bias_by_winner'] = [float(allb[allw == j].mean()) if (allw == j).any() else None for j in range(K)]
R['helm']['n200'] = H
# benchmark size: bias of the winner's score (seeds 1..30, 200 benchmarks each)
SZ, WB = {}, {}
for n in (100, 200, 500, 1000, 2000):
    b_, wb_ = [], []
    for seed in range(1, 31):
        rng = np.random.default_rng(1000 + seed)
        S = np.stack([rng.choice(NQ, n, replace=False) for _ in range(200)])
        xb = Cm[:, S].mean(2)
        w = np.argmax(xb, 0)
        b_.append(float(np.mean(xb[w, np.arange(200)] - mu[w])))
        wb_.append(float(np.mean(w == 0)))
    SZ[str(n)] = med_iqr(b_)
    WB[str(n)] = med_iqr(wb_)
R['helm']['by_n'] = SZ
R['helm']['win_best_by_n'] = WB
# standard error of a mean drawn without replacement from NQ: sqrt((NQ - n)/(NQ - 1)) / sqrt(n)
fpc_se = lambda n: math.sqrt((NQ - n) / (NQ - 1) / n)
R['helm']['se_ratio'] = fpc_se(100) / fpc_se(2000)
# equal-means prediction: sd of one accuracy at n = 200 times the equicorrelated factor
p_bar = float(mu.mean())
R['helm']['pred_equal'] = math.sqrt(p_bar * (1 - p_bar) / 200) * math.sqrt(1 - float(off.mean())) * E[6]
R['helm']['p_bar'] = p_bar
R['helm']['sd200'] = math.sqrt(p_bar * (1 - p_bar) / 200)
R['helm']['shrink'] = math.sqrt(1 - float(off.mean()))
R['helm']['two_bias'] = R['helm']['sd200'] * R['helm']['shrink'] * E[2]

# ---------------------------------------------------------------- 5. best of three prompt draws (HELM Classic)
cl = evaldata.classic()
nm8 = list(cl.models)
CC = cl.correct.astype(float)                     # 8 x 3 x 514
nq = CC.shape[2]
gain_best, gain_fixed = [], []
for seed in range(1, 31):
    rng = np.random.default_rng(seed)
    perm = rng.permutation(nq)
    A, Bh = perm[: nq // 2], perm[nq // 2:]
    accA = CC[:, :, A].mean(2)                    # 8 x 3
    accB = CC[:, :, Bh].mean(2)
    t = np.argmax(accA, 1)
    gain_best.append(float(np.mean(accA[np.arange(8), t] - accB[np.arange(8), t])))
    gain_fixed.append(float(np.mean(accA[:, 0] - accB[:, 0])))
full = CC.mean(2)
R['prompts'] = {'nq': nq, 'models': nm8, 'gain_best': med_iqr(gain_best), 'gain_fixed': med_iqr(gain_fixed),
                'spread_full': float(np.mean(full.max(1) - full.min(1))), 'acc_full': full.tolist()}

# ---------------------------------------------------------------- 6. the garden of forking paths (NHANES)
import probdata  # noqa: E402  (registers BMX_J, DIQ_J, SMQ_J with statdata)
import statdata as sd  # noqa: E402


def nhanes_three():
    """The adults of probdata.nhanes_risk() (5,107) with their mean systolic and diastolic pressures
    (diastolic zeros treated as missing, as there) and BMI, joined by respondent number."""
    risk = probdata.nhanes_risk()
    bpx = sd.read_xpt('BPX_J.xpt')
    bp = bpx[['SEQN']].copy()
    bp['sbp'] = bpx[['BPXSY1', 'BPXSY2', 'BPXSY3']].mean(axis=1, skipna=True)
    bp['dbp'] = bpx[['BPXDI1', 'BPXDI2', 'BPXDI3']].replace(0, np.nan).mean(axis=1, skipna=True)
    out = risk.merge(bp, on='SEQN', how='left')
    assert len(out) == len(risk) and out.sbp.notna().all() and out.dbp.notna().all()
    return out


nh = nhanes_three()
POP = {'sbp': nh.sbp.to_numpy(float), 'dbp': nh.dbp.to_numpy(float), 'bmi': nh.bmi.to_numpy(float)}
SEX = nh.sex.to_numpy()
AGE = nh.age.to_numpy()
NPOP = len(nh)
R['nhanes'] = {'N': NPOP}
OUT = ['sbp', 'dbp', 'bmi']
SUB = ['all', 'men', 'women', 'under 50', '50 and over']
TRANS = ['raw', 'log']
OUTL = ['keep', 'trim']
NS = 100


def welch_p(x, g, keep):
    """Two-sided Welch t-test p-values, one per row; x, g (bool group), keep (bool) are studies x n."""
    k1 = keep & g
    k0 = keep & ~g
    n1 = k1.sum(1).astype(float)
    n0 = k0.sum(1).astype(float)
    s1 = np.where(k1, x, 0).sum(1)
    s0 = np.where(k0, x, 0).sum(1)
    m1, m0 = s1 / n1, s0 / n0
    v1 = np.where(k1, (x - m1[:, None]) ** 2, 0).sum(1) / (n1 - 1)
    v0 = np.where(k0, (x - m0[:, None]) ** 2, 0).sum(1) / (n0 - 1)
    se2 = v1 / n1 + v0 / n0
    t = (m1 - m0) / np.sqrt(se2)
    dfw = se2 ** 2 / ((v1 / n1) ** 2 / (n1 - 1) + (v0 / n0) ** 2 / (n0 - 1))
    return 2 * stats.t.sf(np.abs(t), dfw)


def garden(seed, studies=1000):
    rng = np.random.default_rng(seed)
    rows = np.stack([rng.choice(NPOP, NS, replace=False) for _ in range(studies)])
    g = np.zeros((studies, NS), bool)
    for s_ in range(studies):
        g[s_, rng.choice(NS, NS // 2, replace=False)] = True
    sub = {'all': np.ones((studies, NS), bool), 'men': SEX[rows] == 1, 'women': SEX[rows] == 2,
           'under 50': AGE[rows] < 50, '50 and over': AGE[rows] >= 50}
    P = {}
    for o in OUT:
        for tr in TRANS:
            x = POP[o][rows]
            if tr == 'log':
                x = np.log(x)
            for sb in SUB:
                for ol in OUTL:
                    keep = sub[sb].copy()
                    if ol == 'trim':
                        n_ = keep.sum(1)
                        mm = np.where(keep, x, 0).sum(1) / n_
                        sd_ = np.sqrt(np.where(keep, (x - mm[:, None]) ** 2, 0).sum(1) / (n_ - 1))
                        keep &= np.abs(x - mm[:, None]) <= 3 * sd_[:, None]
                    P[(o, tr, sb, ol)] = welch_p(x, g, keep)
    return P


levels = [
    ('one prespecified analysis', lambda k: k == ('sbp', 'raw', 'all', 'keep')),
    ('choice of outcome (3)', lambda k: k[1] == 'raw' and k[2] == 'all' and k[3] == 'keep'),
    ('and subgroup (15)', lambda k: k[1] == 'raw' and k[3] == 'keep'),
    ('and outlier rule (30)', lambda k: k[1] == 'raw'),
    ('and log scale (60)', lambda k: True),
]
GD = {name: [] for name, _ in levels}
GD_each = []
GD_bonf = []
GD_npaths = []
for seed in range(1, 31):
    P = garden(seed)
    keys = list(P)
    for name, f in levels:
        sel = [P[k] for k in keys if f(k)]
        GD[name].append(float(np.mean(np.min(np.stack(sel), 0) <= 0.05)))
    allp = np.stack([P[k] for k in keys])
    GD_each.append(float(np.mean(allp <= 0.05)))
    GD_bonf.append(float(np.mean(np.min(allp, 0) <= 0.05 / len(keys))))
    GD_npaths.append(float(np.mean((allp <= 0.05).sum(0))))
R['garden'] = {'levels': {name: med_iqr(v) for name, v in GD.items()}, 'each': med_iqr(GD_each),
               'bonf': med_iqr(GD_bonf), 'n_sig_paths': med_iqr(GD_npaths), 'n_paths': 60,
               'indep_60': 1 - 0.95 ** 60, 'indep_3': 1 - 0.95 ** 3}

(HERE / 'data').mkdir(exist_ok=True)


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


(HERE / 'data' / 'selective-inference.json').write_text(json.dumps(jsonable(R), indent=1), encoding='utf-8')
print(json.dumps(jsonable({k: v for k, v in R.items() if k != 'prompts'}), indent=1))
print(json.dumps(jsonable(R['prompts']), indent=1)[:3000])

# ---------------------------------------------------------------- the article
from pagecheck import Page, fmt  # noqa: E402

pg = Page('selective-inference', allow_missing=True)
sh = pg.show
H, Hm, FDc, G = R['helm']['n200'], R['helm'], R['filter'], R['garden']
acc = Hm['acc']
sh('acc top', acc[0] * 100, 2, near='Llama 3 (70B)')
sh('acc bottom', acc[-1] * 100, 2, near='Yi (34B)')
assert (acc[0] - acc[-1]) * 100 < 2.6
sh('NQ', Hm['NQ'], 0, near='questions')
sh('bias', H['bias'][0] * 100, 2, near='2.24 points')
sh('naive cov pct', H['naive'][0] * 100, 0, near='covered that accuracy')
for K in range(2, 7):
    sh(f'emax {K}', R['emax'][str(K)], 3, near='| $E[\\max_i Z_i]$ |')
    sh(f'bound {K}', R['bound'][str(K)], 3, near='| $\\sqrt{2\\ln K}$ |')
sh('emax 1000', R['emax_1000'], 3, near='K = 1{,}000')
sh('bound 1000', R['bound_1000'], 3, near='the bound')
for i, a_ in enumerate(acc):
    sh(f'acc {i}', a_ * 100, 2, near='full benchmark the six accuracies')
sh('corr min', Hm['corr_min'], 2, near='between')
sh('corr max', Hm['corr_max'], 2, near='between')
sh('corr mean', Hm['corr_mean'], 3, near='mean')
sh('p bar', Hm['p_bar'] * 100, 1, near="six models' mean")
sh('sd200', Hm['sd200'] * 100, 2, near='standard deviation')
sh('shrink', Hm['shrink'], 3, section='Worked problems')
sh('pred', Hm['pred_equal'] * 100, 2, near='bias at')
sh('bias q1', H['bias'][1] * 100, 2, near='interquartile range 2.')
sh('bias q3', H['bias'][2] * 100, 2, near='interquartile range 2.')
sh('win best', H['win_best'][0] * 100, 1, near='benchmarks (')
sh('win best q1', H['win_best'][1] * 100, 1, near='benchmarks (')
sh('win best q3', H['win_best'][2] * 100, 1, near='benchmarks (')
bw = H['bias_by_winner']
sh('bias llama', bw[0] * 100, 2, near='when Llama 3 (70B) won')
sh('bias yi', bw[-1] * 100, 2, near='the sixth model, won')
for n_, v in Hm['by_n'].items():
    sh(f'by n {n_}', v[0] * 100, 2, near='| Winner\'s bias (points) |')
ratio = Hm['by_n']['100'][0] / Hm['by_n']['2000'][0]
assert ratio > Hm['se_ratio'] > math.sqrt(20), ratio   # the bias falls faster than the standard error
assert round(ratio) == 11, ratio
sh('se ratio', Hm['se_ratio'], 2, near='standard error falls by a factor')
sh('sqrt 20', math.sqrt(20), 1, near='standard error falls by a factor')
wbn = Hm['win_best_by_n']
assert wbn['2000'][0] > wbn['100'][0]
sh('win best 100', wbn['100'][0] * 100, 1, near='benchmarks of 100 questions')
sh('win best 2000', wbn['2000'][0] * 100, 1, near='benchmarks of 100 questions')
sh('one-sided naive p', FDc['sf22'], 4, near='one-sided p-value is')
assert c == Z975
sh('z975 cut', Z975, 5, near='z_{0.975} = ')
pr_ = R['prompts']
sh('prompt n', pr_['nq'], 0, near='MMLU questions')
sh('spread', pr_['spread_full'] * 100, 2, near='best and worst orderings')
sh('gain', pr_['gain_best'][0] * 100, 2, near='median of')
sh('gain q1', pr_['gain_best'][1] * 100, 2, near='interquartile range 0.')
sh('gain q3', pr_['gain_best'][2] * 100, 2, near='interquartile range 0.')
sh('fixed', pr_['gain_fixed'][0] * 100, 2, near='fixed ordering')
sh('fixed q1', pr_['gain_fixed'][1] * 100, 2, near='fixed ordering')
sh('fixed q3', pr_['gain_fixed'][2] * 100, 2, near='fixed ordering')
# file drawer
sh('p cond', FDc['p_cond'], 3, near='three times the nominal')
sh('P sel', FDc['P_sel'], 3, near='2\\Phi(-1)}')
sh('c', FDc['c'], 2, near='c = 2.41')
# garden
sh('N nhanes', R['nhanes']['N'], 0, near='NHANES')
sh('each', G['each'][0] * 100, 2, near='of the tests were significant')
for name, v in G['levels'].items():
    sh(f'garden {name}', v[0], 3, near='Paths open to the analyst')
sh('indep 60', G['indep_60'], 3, near='0.95^{60}')
sh('bonf', G['bonf'][0], 3, near='held the rate to')
sh('bonf q1', G['bonf'][1], 3, near='held the rate to')
sh('bonf q3', G['bonf'][2], 3, near='held the rate to')
sh('npaths', G['n_sig_paths'][0], 2, near='script measured')
# filter
sh('naive L', FDc['naive'][0], 2, near='2.2 \\pm 1.96')
sh('naive U', FDc['naive'][1], 2, near='2.2 \\pm 1.96')
sh('p naive', FDc['p_naive'], 3, near='(two-sided')
sh('sf22', FDc['sf22'], 4, near='bar\\Phi(2.2)')
sh('p sel', FDc['p_sel_one'], 3, near='bar\\Phi(2.2)')
sh('L', FDc['L'], 2, near='Solving')
sh('U', FDc['U'], 2, near='Solving')
sh('med', FDc['med'], 2, near='median-unbiased estimate of')
sh('share 44', (1 - FDc['p_sel_one']) * 100, 0, near='cases that pass the filter')
sh('L4', FDc['L4'], 2, near='X = 4')
sh('U4', FDc['U4'], 2, near='X = 4')
sh('med4', FDc['med4'], 2, near='X = 4')
sh('power 1', FDc['power_1'] * 100, 1, near='filter passes')
sh('cond mean 1', FDc['cond_mean_1'], 2, near='passed values average')
sh('cond mean 0', FDc['cond_mean_0'], 2, near='they average')
for th, v in R['filter_cov'].items():
    row = f"| {int(float(th))} | {fmt(v['P_sel'], 3)} | {fmt(v['naive'][0], 3)} | {fmt(v['sel'][0], 3)} |"
    pg.text(f'filter row {th}', row)
# polyhedral application
sh('ties', H['ties_nocc'][0] * 100, 1, near='on the boundary')
sh('sel nocc', H['sel_nocc'][0] * 100, 1, near='covered only')
sh('med nocc', -H['med_bias_nocc'][0] * 100, 1, near='below the truth')
sh('sel cov', H['sel'][0] * 100, 1, near='With it the coverage was')
sh('med bias', H['med_bias'][0] * 100, 2, near='median bias')
# the comparison table
for key, lab in (('naive', 'Naive, $X_S \\pm 1.96$ SE'), ('bonf', 'Bonferroni over 6'),
                 ('split', 'Split, 100 + 100 questions'), ('sel', 'Selective')):
    v, w_ = H[key], H['w_' + key]
    pg.text(f'cmp {key}', f"| {lab} | {fmt(v[0], 3)} | {fmt(v[1], 3)} to {fmt(v[2], 3)} | {fmt(w_[0] * 100, 2)} |")
names = ['Llama 3 (70B)', 'text-unicorn', 'Qwen1.5 (72B)', 'Mixtral (8x22B)', 'Claude 3 Sonnet', 'Yi (34B)']
for j, nm in enumerate(names):
    cnt = H['naive_by_winner'][j][0]
    pg.text(f'by winner {j}', f"| {nm} | {cnt:,} | {fmt(bw[j] * 100, 2)} | {fmt(H['naive_by_winner'][j][1], 3)} | "
            f"{fmt(H['bonf_by_winner'][j][1], 3)} | {fmt(H['sel_by_winner'][j][1], 3)} |")
assert sum(v[0] for v in H['naive_by_winner']) == 30 * DRAWS
# worked problems
sh('wp1 sd', Hm['sd200'], 4, section='Worked problems')
sh('wp1 bias', Hm['two_bias'], 4, section='Worked problems')
sh('wp1 pts', Hm['two_bias'] * 100, 2, section='Worked problems')
sh('wp1 indep', Hm['sd200'] * E[2] * 100, 2, section='Worked problems')
sh('wp2 p', FDc['p_sel_4'], 5, section='Worked problems')
sh('wp2 sf4', FDc['sf4'], 7, section='Worked problems')
sh('wp3 sf1', FDc['sf1'], 4, section='Worked problems')
sh('wp3 prod', 0.05 * FDc['sf1'], 5, section='Worked problems')
pg.done()
