"""Numbers for the library article q-values (q-Values and the Share of True Nulls), unit Multiple Testing.

Run from the repository root with the system Python (NumPy, SciPy and NLTK's Reuters corpus):

    python tools/experiments/statistics/q-values.py

About 3 minutes (loading and stemming Reuters, 31 x 878 Fisher tests, the simulations). NLTK_DATA_DIR names the folder holding
corpora/reuters.zip (default <system temp>/nltk_data), as for ../reuters/reuters_nb.py.

Parts
1. The two-groups model worked exactly: pi_0 = 0.9, one-sided z tests, alternative z ~ N(3, 1).
2. Ten p-values worked by hand (worked problem).
3. Reuters-21578 ModApte training set, category grain: one two-sided Fisher exact test per stemmed
   term whose four expected counts are all >= 5 (and Pearson's chi-square for comparison and the z-values); Storey's pi_0-hat, estimated FDR, q-values,
   Benjamini-Hochberg, the adaptive procedure; the same tests stratified by story length (Mantel-Haenszel).
4. Label permutations of the same tests (seeds 1..30): every null true.
5. Simulations of the two-groups model, independent and equicorrelated (seeds 1..30, 200 sets each).
Writes data/q-values.json (for the figure script tools/figures/q-values.py) and checks the article.
"""
import collections
import json
import math
from fractions import Fraction
from pathlib import Path
from statistics import NormalDist

import numpy as np
from scipy import stats

import infotheory
from pagecheck import Page

HERE = Path(__file__).resolve().parent
N01 = NormalDist()
ALPHA = 0.05
LAM = 0.5


def med_iqr(v):
    v = np.asarray(v, float)
    return float(np.median(v)), float(np.percentile(v, 25)), float(np.percentile(v, 75))


def pi0_hat(p, lam=LAM):
    return int((p > lam).sum()) / ((1 - lam) * len(p))


def qvalues(p, pi0):
    """q-hat_(i) = min over k >= i of pi0 m p_(k) / k, capped at 1, returned in the input order."""
    m = len(p)
    o = np.argsort(p, kind='mergesort')
    raw = pi0 * m * p[o] / np.arange(1, m + 1)
    q = np.minimum.accumulate(raw[::-1])[::-1]
    q = np.minimum(q, 1.0)
    out = np.empty(m)
    out[o] = q
    return out


def bh_count(p, alpha=ALPHA, m_eff=None):
    m = len(p)
    m_eff = m if m_eff is None else m_eff
    s = np.sort(p)
    ok = np.nonzero(s <= np.arange(1, m + 1) * alpha / m_eff)[0]
    return int(ok[-1] + 1) if len(ok) else 0


def adaptive_count(p, alpha=ALPHA, lam=LAM):
    """Storey, Taylor and Siegmund (2004): BH with m replaced by pi0*(lam) m, pi0* = (W(lam) + 1)/((1 - lam) m),
    and no p-value above lam rejected."""
    m = len(p)
    pi0s = (int((p > lam).sum()) + 1) / ((1 - lam) * m)
    s = np.sort(p)
    ok = np.nonzero((s <= np.arange(1, m + 1) * alpha / (pi0s * m)) & (s <= lam))[0]
    return int(ok[-1] + 1) if len(ok) else 0


R = {}

# ---------------------------------------------------------------- 1. two-groups model, exact
pi0, mu1 = 0.9, 3.0
z05 = N01.inv_cdf(0.95)
F1 = lambda t: N01.cdf(mu1 - N01.inv_cdf(1 - t))          # alternative p-value distribution (one-sided)
F = lambda t: pi0 * t + (1 - pi0) * F1(t)
pFDR = lambda t: pi0 * t / F(t)
phi = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
fdr_z = lambda z: pi0 * phi(z) / (pi0 * phi(z) + (1 - pi0) * phi(z - mu1))
R['toy'] = {
    'z05': z05, 'F1_05': F1(0.05), 'F_05': F(0.05), 'pFDR_05': pFDR(0.05),
    'fdr_at_z05': fdr_z(z05), 'F1_001': F1(0.001), 'pFDR_001': pFDR(0.001),
    'z001': N01.inv_cdf(0.999), 'fdr_at_z001': fdr_z(N01.inv_cdf(0.999)),
    'F1_half': F1(0.5), 'Epi0_half': pi0 + (1 - pi0) * (1 - F1(0.5)) / 0.5,
    'F1_half_mu1': N01.cdf(1.0 - N01.inv_cdf(0.5)),
}
R['toy']['Epi0_half_mu1'] = pi0 + (1 - pi0) * (1 - R['toy']['F1_half_mu1']) / 0.5
R['toy']['F_half_mu1'] = pi0 * 0.5 + (1 - pi0) * R['toy']['F1_half_mu1']
R['toy']['sd_half_mu1'] = math.sqrt(R['toy']['F_half_mu1'] * (1 - R['toy']['F_half_mu1']) / 1000) / 0.5
R['toy']['ER_05'] = 1000 * F(0.05)
R['toy']['EV_05'] = 1000 * pi0 * 0.05
# q-value at p = 0.001 equals pFDR(0.001) because pFDR increases (F1 concave)
R['toy']['F_001'] = F(0.001)
# pFDR(t) increasing (F1 concave): check on a grid
grid = [i / 1000 for i in range(1, 1000)]
vals = [pFDR(t) for t in grid]
assert all(b >= a for a, b in zip(vals, vals[1:]))
# Theorem 3 (average of fdr over the region): pFDR(t) = E[fdr(Z) | Z >= z_t] for the one-sided test
zt = z05
num = stats.norm.sf(zt) * pi0                                 # integral of pi0 f0 over z >= zt
den = pi0 * stats.norm.sf(zt) + (1 - pi0) * stats.norm.sf(zt - mu1)
from scipy import integrate
avg = integrate.quad(lambda z: fdr_z(z) * (pi0 * phi(z) + (1 - pi0) * phi(z - mu1)), zt, 40)[0] / den
assert abs(avg - num / den) < 1e-9 and abs(num / den - pFDR(0.05)) < 1e-9

# ---------------------------------------------------------------- 2. ten p-values by hand
P10 = [Fraction(x) for x in ['0.001', '0.008', '0.009', '0.03', '0.035', '0.04', '0.27', '0.62', '0.74', '0.93']]
m10 = len(P10)
W10 = sum(1 for x in P10 if x > Fraction(1, 2))
pi0_10 = Fraction(W10) / (Fraction(1, 2) * m10)
raw10 = [pi0_10 * m10 * P10[k] / (k + 1) for k in range(m10)]
q10 = raw10[:]
for k in range(m10 - 2, -1, -1):
    q10[k] = min(q10[k], q10[k + 1])
q10 = [min(x, Fraction(1)) for x in q10]
bh10 = [min(m10 * P10[k] / (k + 1), Fraction(1)) for k in range(m10)]
for k in range(m10 - 2, -1, -1):
    bh10[k] = min(bh10[k], bh10[k + 1])
R['ten'] = {'W': W10, 'pi0': pi0_10, 'raw': raw10, 'q': q10, 'bh': bh10,
            'n_q05': sum(1 for x in q10 if x <= Fraction(1, 20)), 'n_bh05': sum(1 for x in bh10 if x <= Fraction(1, 20))}

# ---------------------------------------------------------------- 3. Reuters grain
ids, tokens, labels = infotheory.reuters_train()
N = len(ids)
y = np.array(['grain' in labels[f] for f in ids])
Nc = int(y.sum())
df = collections.Counter(t for f in ids for t in set(tokens[f]))
terms = sorted(t for t, nt in df.items()
               if min(nt * Nc, nt * (N - Nc), (N - nt) * Nc, (N - nt) * (N - Nc)) >= 5 * N)
m = len(terms)
idx = {t: i for i, t in enumerate(terms)}
B = np.zeros((N, m), bool)
for r_, f in enumerate(ids):
    for t in set(tokens[f]):
        if t in idx:
            B[r_, idx[t]] = True
nt = B.sum(0).astype(np.int64)


def term_tests(yy):
    """Per term: grain-and-term count a, signed root of Pearson's X^2 (z), its chi-square p-value, and the
    two-sided p-value of Fisher's exact test (scipy's: tables no more probable than the observed one)."""
    a = B[yy].sum(0).astype(np.int64)
    b = nt - a
    c = int(yy.sum()) - a
    d = N - nt - c
    num_ = (a * d - b * c).astype(float)
    x2 = N * num_ ** 2 / ((a + b) * (c + d) * (a + c) * (b + d)).astype(float)
    pf = np.array([stats.fisher_exact([[int(a[j]), int(b[j])], [int(c[j]), int(d[j])]])[1] for j in range(m)])
    return a, np.sign(num_) * np.sqrt(x2), stats.chi2.sf(x2, 1), pf


a, z, p_chi, p = term_tests(y)
# check one table against scipy
i_w = idx['wheat']
chk = stats.chi2_contingency([[a[i_w], nt[i_w] - a[i_w]], [Nc - a[i_w], N - nt[i_w] - Nc + a[i_w]]], correction=False)
assert abs(chk[0] - z[i_w] ** 2) < 1e-6 * chk[0]

lam_grid = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
G = {
    'N': N, 'Nc': Nc, 'm': m, 'vocab': len(df),
    'W_half': int((p > LAM).sum()), 'pi0_grid': {str(l): pi0_hat(p, l) for l in lam_grid},
    'n_pos': int((z > 0).sum()), 'n_neg': int((z < 0).sum()),
    'z_iqr': float(np.percentile(z, 75) - np.percentile(z, 25)),
    'hist_counts': np.histogram(p, bins=np.linspace(0, 1, 21))[0].tolist(),
}
pi0g = G['pi0_grid']['0.5']
q_st = qvalues(p, pi0g)
q_bh = qvalues(p, 1.0)
for t in (0.05, 0.01, 0.001):
    Rt = int((p <= t).sum())
    G[f'R_{t}'] = Rt
    G[f'FDRhat_{t}'] = pi0g * m * t / max(Rt, 1)
    G[f'FDRhat1_{t}'] = m * t / max(Rt, 1)
G['n_q05_storey'] = int((q_st <= ALPHA).sum())
G['n_q05_bh'] = int((q_bh <= ALPHA).sum())
G['n_bh_chi'] = bh_count(p_chi)
G['pi0_chi'] = pi0_hat(p_chi)
assert G['n_q05_bh'] == bh_count(p)
G['n_q01_storey'] = int((q_st <= 0.01).sum())
G['n_q01_bh'] = int((q_bh <= 0.01).sum())
G['n_adaptive'] = adaptive_count(p)
G['pi0_star'] = (G['W_half'] + 1) / ((1 - LAM) * m)
G['n_bh_oracle_m'] = bh_count(p, m_eff=pi0g * m)
assert G['n_bh_oracle_m'] == G['n_q05_storey']          # Storey's q <= alpha = BH with m replaced by pi0-hat m
# last term rejected by Storey's q-values, the first one not
o = np.argsort(p, kind='mergesort')
k_last = G['n_q05_storey'] - 1
G['border'] = [(terms[o[j]], int(a[o[j]]), int(nt[o[j]]), float(z[o[j]]), float(p[o[j]]), float(q_st[o[j]]), float(q_bh[o[j]]))
               for j in (k_last, k_last + 1)]
raw_last = pi0g * m * p[o[k_last]] / (k_last + 1)
assert abs(raw_last - q_st[o[k_last]]) < 1e-15            # the last rejected term's q-value is its own ratio
G['rank_last'] = k_last + 1
G['pi0m'] = pi0g * m
G['bh_border'] = [(terms[o[j]], int(a[o[j]]), int(nt[o[j]]), float(p[o[j]]), float(q_st[o[j]]), float(q_bh[o[j]]))
                  for j in (G['n_q05_bh'] - 1, G['n_q05_bh'])]
G['top'] = [(terms[o[j]], int(a[o[j]]), int(nt[o[j]]), float(z[o[j]])) for j in range(10)]
G['lt'] = (int(a[idx['lt']]), int(nt[idx['lt']]), float(z[idx['lt']]))
# story length: distinct stemmed terms per story
L = np.array([len(set(tokens[f])) for f in ids])
G['len_grain'] = float(np.median(L[y]))
G['len_other'] = float(np.median(L[~y]))
G['share_pos_among_rejected'] = float((z[q_bh <= ALPHA] > 0).mean())
# Mantel-Haenszel (conditional) test within five strata of story length (quintiles)
cuts = np.quantile(L, [0.2, 0.4, 0.6, 0.8])
s = np.searchsorted(cuts, L, side='right')
num_mh = np.zeros(m)
var_mh = np.zeros(m)
for k in range(5):
    mk = s == k
    n_k = int(mk.sum())
    n1 = int(y[mk].sum())
    Bt = B[mk]
    tk = Bt.sum(0).astype(float)
    ak = Bt[y[mk]].sum(0).astype(float)
    num_mh += ak - tk * n1 / n_k
    var_mh += tk * (n_k - tk) * n1 * (n_k - n1) / (n_k * n_k * (n_k - 1))
z_mh = num_mh / np.sqrt(var_mh)
p_mh = 2 * stats.norm.sf(np.abs(z_mh))
G['strata_sizes'] = np.bincount(s).tolist()
G['pi0_mh'] = pi0_hat(p_mh)
G['n_bh_mh'] = bh_count(p_mh)
G['n_q05_mh'] = int((qvalues(p_mh, G['pi0_mh']) <= ALPHA).sum())
R['grain'] = G

# ---------------------------------------------------------------- 4. permutations: every null true
perm = {'bh_chi': [], 'share05_chi': [], 'pi0': [], 'bh': [], 'storey': [], 'adaptive': [], 'share05': [], 'z_iqr': [], 'any_bh': []}
p_perm1 = None
for seed in range(1, 31):
    rng = np.random.default_rng(seed)
    yy = rng.permutation(y)
    _, zz, pc, pp = term_tests(yy)
    perm['bh_chi'].append(bh_count(pc))
    perm['share05_chi'].append(float((pc <= 0.05).mean()))
    if seed == 21:
        j = int(np.argmin(pc))
        P_ex = (terms[j], float(pc[j]), float(pp[j]))
    if seed == 1:
        p_perm1 = pp
    perm['pi0'].append(pi0_hat(pp))
    perm['bh'].append(bh_count(pp))
    perm['storey'].append(int((qvalues(pp, min(pi0_hat(pp), 1.0)) <= ALPHA).sum()))
    perm['adaptive'].append(adaptive_count(pp))
    perm['share05'].append(float((pp <= 0.05).mean()))
    perm['z_iqr'].append(float(np.percentile(zz, 75) - np.percentile(zz, 25)))
    perm['any_bh'].append(int(bh_count(pp) > 0))
P = {k: med_iqr(v) for k, v in perm.items() if k != 'any_bh'}
P['seeds_any_bh'] = sum(perm['any_bh'])
P['seeds_any_bh_chi'] = sum(1 for v in perm['bh_chi'] if v > 0)
P['max_bh_chi'] = max(perm['bh_chi'])
P['example_seed21'] = P_ex
P['seeds_any_storey'] = sum(1 for v in perm['storey'] if v > 0)
P['max_storey'] = max(perm['storey'])
P['max_bh'] = max(perm['bh'])
P['n_pi0_above1'] = sum(1 for v in perm['pi0'] if v > 1)
P['sd_indep'] = math.sqrt(m * 0.5 * 0.5) / (0.5 * m)          # SD of pi0-hat(1/2) if all null and independent
P['iqr_indep'] = 2 * N01.inv_cdf(0.75) * P['sd_indep']
P['iqr_perm'] = P['pi0'][2] - P['pi0'][1]
P['hist_counts_perm1'] = np.histogram(p_perm1, bins=np.linspace(0, 1, 21))[0].tolist()
P['n_one_perm1'] = int((p_perm1 >= 1 - 1e-12).sum())
G['p_sorted'] = np.sort(p).tolist()
R['perm'] = P
R['normal_iqr'] = 2 * N01.inv_cdf(0.75)

# ---------------------------------------------------------------- 5. simulations of the two-groups model
def simulate(rho, seed, reps=200, msim=1000, pi0=0.9, mu=3.0):
    rng = np.random.default_rng(seed)
    out = {'pi0': [], 'fdp_bh': [], 'fdp_ad': [], 'fdp_or': [], 'pow_bh': [], 'pow_ad': []}
    for _ in range(reps):
        h = rng.random(msim) >= pi0                      # True = non-null (Bernoulli, as in Storey's Theorem 1)
        e = rng.standard_normal(msim)
        if rho > 0:
            e = math.sqrt(rho) * rng.standard_normal() + math.sqrt(1 - rho) * e
        zz = e + mu * h
        pp = stats.norm.sf(zz)
        out['pi0'].append(pi0_hat(pp))
        for name, k in (('bh', bh_count(pp)), ('ad', adaptive_count(pp)), ('or', bh_count(pp, m_eff=max(1, int((~h).sum()))))):
            rej = np.zeros(msim, bool)
            rej[np.argsort(pp, kind='mergesort')[:k]] = True
            out['fdp_' + name].append((rej & ~h).sum() / max(k, 1))
            if name in ('bh', 'ad'):
                out['pow_' + name].append((rej & h).sum() / max(h.sum(), 1))
    return {k: float(np.mean(v)) for k, v in out.items()} | {'pi0_sd': float(np.std(out['pi0']))}


S = {}
for rho in (0.0, 0.5):
    runs = [simulate(rho, seed) for seed in range(1, 31)]
    S[str(rho)] = {k: med_iqr([r_[k] for r_ in runs]) for k in runs[0]}
R['sim'] = S
R['sim_Epi0'] = 0.9 + 0.1 * (1 - N01.cdf(3.0)) / 0.5

(HERE / 'data').mkdir(exist_ok=True)


def jsonable(o):
    if isinstance(o, Fraction):
        return float(o)
    if isinstance(o, dict):
        return {k: jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


(HERE / 'data' / 'q-values.json').write_text(json.dumps(jsonable(R), indent=1), encoding='utf-8')

# ---------------------------------------------------------------- the article
pg = Page('q-values', allow_missing=True)
T, G, P, S = R['toy'], R['grain'], R['perm'], R['sim']
sh = pg.show
sh('stories', G['N'], 0, near='training')
sh('grain stories', G['Nc'], 0, near='grain')
sh('terms', G['m'], 0, near='terms')
sh('vocabulary', G['vocab'], 0, near='distinct terms')
sh('BH 0.05', G['n_q05_bh'], 0, near='Benjamini')
sh('tail point', 0.05 / G['m'], 6, near='far out in the tail')
sh('chi perm seeds', P['seeds_any_bh_chi'], 0, near='chi-square p-values it declared')
sh('chi perm max', P['max_bh_chi'], 0, near='with up to')
sh('fisher perm seeds', P['seeds_any_bh'], 0, near='on the Fisher p-values, in')
ex = P['example_seed21']
assert ex[0] == 'good'
pg.text('good chi', '4.2 \\times 10^{-6}', near='*good*')
pg.text('good fisher', '4.1 \\times 10^{-5}', near='*good*')
assert abs(ex[1] / 4.2e-6 - 1) < 0.02 and abs(ex[2] / 4.1e-5 - 1) < 0.02
sh('R 0.05', G['R_0.05'], 0, near='at most 0.05')
top = {t[0]: t for t in G['top']}
sh('wheat a', top['wheat'][1], 0, near='*wheat*')
sh('wheat n', top['wheat'][2], 0, near='*wheat*')
sh('pi0 caption', G['pi0_grid']['0.5'], 3, near="Storey's estimate")
# two-groups example
sh('z05', T['z05'], 3, near='1.645')
sh('F1 05', T['F1_05'], 3, near='power is')
sh('F 05', T['F_05'], 3, near='0.9(0.05)')
sh('pFDR 05', T['pFDR_05'], 3, near='mathrm{pFDR}(0.05)')
sh('q 001', T['pFDR_001'], 4, near='p = 0.001')
sh('F 001', T['F_001'], 4, near='p = 0.001')
sh('fdr z05', T['fdr_at_z05'], 3, near='fdr}(1.645)')
sh('z001', T['z001'], 3, near='z = 3.090')
sh('fdr z001', T['fdr_at_z001'], 3, near='two numbers are')
sh('F1 half', T['F1_half'], 5, near='Phi(3)')
sh('E pi0 half', T['Epi0_half'], 5, near='almost no bias')
sh('E pi0 mu1', T['Epi0_half_mu1'], 4, near='mu = 1')
# grain pi0
sh('W', G['W_half'], 0, near='W(0.5)')
for lam, v in G['pi0_grid'].items():
    sh(f'pi0 {lam}', v, 3, near='| $\\hat\\pi_0(\\lambda)$ |')
sh('len grain', G['len_grain'], 0, near='median of')
sh('len other', G['len_other'], 0, near='against')
sh('share pos', G['share_pos_among_rejected'] * 100, 0, near='occur more often in grain')
sh('pi0 MH', G['pi0_mh'], 3, near='Mantel')
# FDR hat and procedures
sh('pi0 m', G['pi0m'], 0, near='hat\\pi_0 m = ')
sh('FDRhat 05', G['FDRhat_0.05'], 4, near='widehat{\\mathrm{FDR}}_{0.5}(0.05)')
sh('FDRhat1 05', G['FDRhat1_0.05'], 4, near='with $\\hat\\pi_0 = 1$')
sh('R 0.01', G['R_0.01'], 0, near='t = 0.01')
sh('FDRhat 01', G['FDRhat_0.01'], 4, near='t = 0.01')
pg.text('table 0.05', f"| 0.05 | {G['n_q05_bh']} | {G['n_q05_storey']} | {G['n_adaptive']} |")
pg.text('table 0.01', f"| 0.01 | {G['n_q01_bh']} | {G['n_q01_storey']} | |")
sh('more terms', G['n_q05_storey'] - G['n_q05_bh'], 0, near='more terms')
b0, b1 = G['border']
assert b0[0] == 'japanes' and b1[0] == 'just'
sh('jap rank', G['rank_last'], 0, near='*japanese*')
sh('jap n', b0[2], 0, near='appears in')
sh('jap a', b0[1], 0, near='about grain, fewer')
sh('jap p', b0[4], 4, near='*japanese*')
sh('jap q', b0[5], 4, near='*japanese*')
sh('jap bh', b0[6], 3, near='adjusted p-value is')
sh('just p', b1[4], 4, near='*just*')
sh('just q', b1[5], 4, near='*just*')
tb0, tb1 = G['bh_border']
assert tb0[0] == 'told' and tb1[0] == 'unit'
sh('told p', tb0[3], 4, near='*told*')
sh('told bh', tb0[5], 4, near='*told*')
sh('unit p', tb1[3], 4, near='*unit*')
sh('unit bh', tb1[5], 4, near='*unit*')
# permutations
sh('perm pi0 med', P['pi0'][0], 3, near='had median')
sh('perm pi0 q1', P['pi0'][1], 3, near='interquartile range 1.0')
sh('perm pi0 q3', P['pi0'][2], 3, near='interquartile range 1.0')
sh('perm above 1', P['n_pi0_above1'], 0, near='exceeded 1 in')
sh('perm share05', P['share05'][0], 4, near='share of p-values at most 0.05')
sh('perm last bin', P['hist_counts_perm1'][-1], 0, near='last bin')
assert P['n_one_perm1'] > P['hist_counts_perm1'][-1] / 2
sh('perm storey seeds', P['seeds_any_storey'], 0, near='declared some term')
sh('perm storey max', P['max_storey'], 0, near='terms).')
sh('perm iqr', P['iqr_perm'], 3, near='over the permutations was')
sh('sd indep', P['sd_indep'], 4, near='sqrt{878}')
sh('iqr indep', P['iqr_indep'], 3, near='interquartile range of')
sh('perm z iqr', P['z_iqr'][0], 3, near='had median')
sh('normal iqr', R['normal_iqr'], 3, near='standard normal')
sh('real z iqr', G['z_iqr'], 2, near='real labels')
# simulations
s0, s5 = S['0.0'], S['0.5']
sh('bh fdr', s0['fdp_bh'][0], 4, near='Benjamini–Hochberg procedure (interquartile')
sh('bh fdr q1', s0['fdp_bh'][1], 4, near='interquartile range 0.04')
sh('bh fdr q3', s0['fdp_bh'][2], 4, near='interquartile range 0.04')
sh('ad fdr', s0['fdp_ad'][0], 4, near='adaptive procedure')
sh('ad fdr q1', s0['fdp_ad'][1], 4, near='adaptive procedure')
sh('ad fdr q3', s0['fdp_ad'][2], 4, near='adaptive procedure')
sh('oracle', s0['fdp_or'][0], 4, near='true $m_0$')
sh('pow ad', s0['pow_ad'][0] * 100, 1, near='alternatives against')
sh('pow bh', s0['pow_bh'][0] * 100, 1, near='alternatives against')
sh('sim pi0', s0['pi0'][0], 4, near='mean of $\\hat\\pi_0(0.5)$')
sh('sim pi0 q1', s0['pi0'][1], 4, near='mean of $\\hat\\pi_0(0.5)$')
sh('sim pi0 q3', s0['pi0'][2], 4, near='mean of $\\hat\\pi_0(0.5)$')
sh('E exact', R['sim_Epi0'], 5, near='exact expectation')
sh('rho pi0', s5['pi0'][0], 3, near='set means')
sh('sd 0', s0['pi0_sd'][0], 3, near='standard deviation within a seed')
sh('sd .5', s5['pi0_sd'][0], 3, near='standard deviation within a seed')
sh('ad rho', s5['fdp_ad'][0], 3, near='two and a half times')
sh('ad rho q1', s5['fdp_ad'][1], 3, near='two and a half times')
sh('ad rho q3', s5['fdp_ad'][2], 3, near='two and a half times')
sh('bh rho', s5['fdp_bh'][0], 3, near='stayed below the target')
assert 2.3 < s5['fdp_ad'][0] / 0.05 < 2.7
# worked problems
ten = R['ten']
sh('wp1 pi0', ten['pi0'], 1, section='Worked problems')
from pagecheck import fmt
P10_SHOWN = ['0.001', '0.008', '0.009', '0.030', '0.035', '0.040', '0.27', '0.62', '0.74', '0.93']
f34 = lambda v: fmt(v, 3) if (Fraction(v) * 1000).denominator == 1 else fmt(v, 4)
for k in range(10):
    assert Fraction(P10_SHOWN[k]) == P10[k]
    bh_raw = m10 * P10[k] / (k + 1)
    pg.text(f'wp1 row {k + 1}', f"| {k + 1} | {P10_SHOWN[k]} | {f34(ten['raw'][k])} | {f34(ten['q'][k])} | {f34(bh_raw)} | {f34(ten['bh'][k])} |")
assert ten['n_q05'] == 6 and ten['n_bh05'] == 3
sh('wp2 ER', T['ER_05'], 1, section='Worked problems')
sh('wp2 F', T['F_05'], 5, section='Worked problems')
sh('wp2 EV', T['EV_05'], 0, near='false ones is')
sh('wp2 F1 001', T['F1_001'], 4, section='Worked problems')
sh('wp3 F1', T['F1_half_mu1'], 4, section='Worked problems')
sh('wp3 bias', T['Epi0_half_mu1'] - 0.9, 4, section='Worked problems')
sh('wp3 F', T['F_half_mu1'], 4, section='Worked problems')
sh('wp3 sd', T['sd_half_mu1'], 4, section='Worked problems')
ps = G['p_sorted']
sh('wp4 p515', ps[514], 5, section='Worked problems')
sh('wp4 p516', ps[515], 5, section='Worked problems')
sh('wp4 q516', G['pi0m'] * ps[515] / 516, 4, section='Worked problems')
sh('wp4 bh', 878 * ps[514] / 515, 3, section='Worked problems')
pg.done()
