"""Numbers for the library article paired-comparisons-of-models.

Data: evaldata.mmlu() (HELM MMLU, 28 models, 14,042 questions in 57 subjects), evaldata.classic()
(three draws of in-context examples) and the per-query average precision of four Cranfield runs in
../cranfield/data/compare.json. Either Python (NumPy, SciPy). About 1 minute after evaldata's cache
is filled. Asserts every number and that the article shows it.
"""
import itertools
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import stats

import evaldata
from moeval import Check, Z975, cr_var, median_iqr, nice, se_mean
from pagecheck import fmt

page = Check('paired-comparisons-of-models')
r = evaldata.mmlu()
C = r.correct.astype(float)
g = r.cluster
n = C.shape[1]
G = len(r.subjects)
idx = {m: k for k, m in enumerate(r.models)}


def pair_stats(a, b):
    sa, sb = C[idx[a]], C[idx[b]]
    d = sa - sb
    n12 = int(((sa == 1) & (sb == 0)).sum())
    n21 = int(((sa == 0) & (sb == 1)).sum())
    n11 = int(((sa == 1) & (sb == 1)).sum())
    dbar = Fraction(n12 - n21, n)
    se_p = se_mean(d)
    se_u = math.sqrt(se_mean(sa) ** 2 + se_mean(sb) ** 2)
    corr = float(np.corrcoef(sa, sb)[0, 1])
    m = n12 + n21
    k = min(n12, n21)
    p_exact = min(1.0, 2 * stats.binom.cdf(k, m, 0.5))
    z_mcn = (n12 - n21) / math.sqrt(m)
    se_cr = math.sqrt(cr_var(d - d.mean(), g))
    se_cr_u = math.sqrt(cr_var(sa - sa.mean(), g) + cr_var(sb - sb.mean(), g))
    return dict(n12=n12, n21=n21, n11=n11, m=m, dbar=dbar, se_p=se_p, se_u=se_u, corr=corr, p=p_exact,
                z=z_mcn, se_cr=se_cr, se_cr_u=se_cr_u, d=d)


# ---- the running pair and three others -----------------------------------------------------------
pairs = [('meta_llama-3-70b', 'qwen_qwen1.5-72b'), ('qwen_qwen1.5-72b', 'mistralai_mixtral-8x22b'),
         ('anthropic_claude-3-sonnet-20240229', '01-ai_yi-34b'), ('openai_gpt-4-0613', 'openai_gpt-4-1106-preview')]
P = {}
for a, b in pairs:
    st = pair_stats(a, b)
    P[(a, b)] = st
    print(f'{nice(a)} - {nice(b)}: d {100*float(st["dbar"]):.2f} n12 {st["n12"]} n21 {st["n21"]} '
          f'SEp {100*st["se_p"]:.3f} SEu {100*st["se_u"]:.3f} r {st["corr"]:.3f} z {st["z"]:.2f} p {st["p"]:.4g} '
          f'CRp {100*st["se_cr"]:.3f} CRu {100*st["se_cr_u"]:.3f}')

A, B = pairs[0]
L = P[(A, B)]
page.show('L acc', 100 * Fraction(int(C[idx[A]].sum()), n), 2)
page.show('Q acc', 100 * Fraction(int(C[idx[B]].sum()), n), 2)
page.show('L-Q diff', 100 * L['dbar'], 2)
page.show('n11', L['n11'], 0)
page.show('n12', L['n12'], 0)
page.show('n21', L['n21'], 0)
page.show('n22', n - L['n11'] - L['n12'] - L['n21'], 0)
page.ctx('discordant', f"m = n_{{12}} + n_{{21}} = {L['m']:,}".replace(',', '{,}'))
page.show('L-Q paired SE', 100 * L['se_p'], 2)
page.show('L-Q unpaired SE', 100 * L['se_u'], 2)
page.show('L-Q corr', L['corr'], 3)
page.show('L-Q z', float(L['dbar']) / L['se_p'], 2)
page.show('L-Q z unpaired', float(L['dbar']) / L['se_u'], 2)
page.show('L-Q McNemar z', L['z'], 2)
page.show('L-Q CI lo', 100 * (float(L['dbar']) - Z975 * L['se_p']), 2)
page.show('L-Q CI hi', 100 * (float(L['dbar']) + Z975 * L['se_p']), 2)
page.show('L-Q var ratio', (L['se_p'] / L['se_u']) ** 2, 3)
page.show('L-Q CR paired', 100 * L['se_cr'], 2)
page.show('L-Q CR unpaired', 100 * L['se_cr_u'], 2)
page.show('L-Q CR paired ratio', L['se_cr'] / L['se_p'], 2)
page.show('L-Q CR z', float(L['dbar']) / L['se_cr'], 2)
tq = stats.t.ppf(0.975, G - 1)
se_cr1 = L['se_cr'] * math.sqrt(G / (G - 1))
page.show('L-Q CR1 t lo', 100 * (float(L['dbar']) - tq * se_cr1), 2)
page.show('L-Q CR1 t hi', 100 * (float(L['dbar']) + tq * se_cr1), 2)
page.show('L-Q exact p', L['p'], 5)
print('exact McNemar p', L['p'])

# stratified (subjects fixed) standard error of the paired difference
dL = L['d']
sizes = np.bincount(g)
var_g = np.array([dL[g == j].var(ddof=1) for j in range(G)])
se_strat = math.sqrt(math.fsum((sizes / n) ** 2 * var_g / sizes))
page.show('L-Q stratified', 100 * se_strat, 2)
# Worked problem 2: the paired SE from the table
D_, m_ = L['n12'] - L['n21'], L['m']
page.show('D', D_, 0)
page.show('D^2/n', Fraction(D_ * D_, n), 3)
sd2 = (m_ - Fraction(D_ * D_, n)) / (n - 1)
page.show('S_d^2', sd2, 5)
page.show('SE from table', 100 * math.sqrt(sd2 / n), 2)
assert abs(math.sqrt(sd2 / n) - L['se_p']) < 1e-12
zM2 = Fraction(D_ * D_, m_)
assert abs(float((n - 1) * zM2 / (n - zM2)) - (float(L['dbar']) / L['se_p']) ** 2) < 1e-9

Mq = P[pairs[1]]
page.show('Q-M CI lo', 100 * (float(Mq['dbar']) - Z975 * Mq['se_p']), 2)
page.show('Q-M CI hi', 100 * (float(Mq['dbar']) + Z975 * Mq['se_p']), 2)
page.show('Q-M diff', 100 * Mq['dbar'], 2)
page.show('Q-M n12', Mq['n12'], 0)
page.show('Q-M n21', Mq['n21'], 0)
page.show('Q-M paired SE', 100 * Mq['se_p'], 2)
page.show('Q-M McNemar p', Mq['p'], 2)
page.show('Q-M z', Mq['z'], 2)
S = P[pairs[2]]
page.show('S-Y diff', 100 * S['dbar'], 2)
page.show('S-Y n12', S['n12'], 0)
page.show('S-Y n21', S['n21'], 0)
page.show('S-Y p', S['p'], 2)
page.show('S-Y corr', S['corr'], 3)
page.show('S-Y discordant', S['m'], 0)
page.show('sqrt Q-M discordant', math.sqrt(Mq['m']), 2)
page.ctx('Q-M discordant', r'\sqrt{' + f"{Mq['m']:,}".replace(',', '{,}') + '}')
page.show('L CI lo', 100 * (float(Fraction(int(C[idx[A]].sum()), n)) - Z975 * se_mean(C[idx[A]])), 2)
page.show('Q CI lo', 100 * (float(Fraction(int(C[idx[B]].sum()), n)) - Z975 * se_mean(C[idx[B]])), 2)
page.ctx('D^2', f'{D_ * D_:,}'.replace(',', '{,}'))
Gp = P[pairs[3]]
page.show('G4-G4T diff', 100 * Gp['dbar'], 2)
page.show('G4-G4T n12', Gp['n12'], 0)
page.show('G4-G4T n21', Gp['n21'], 0)
page.show('G4-G4T paired SE', 100 * Gp['se_p'], 2)
page.show('G4-G4T CR', 100 * Gp['se_cr'], 2)
page.show('G4-G4T CR z', float(Gp['dbar']) / Gp['se_cr'], 2)
page.show('G4-G4T z', float(Gp['dbar']) / Gp['se_p'], 1)

# ---- all 378 pairs -------------------------------------------------------------------------------
corrs, vr, crr, crr_single, sig_p, sig_u, sig_bonf, sig_cr = [], [], [], [], 0, 0, 0, 0
K = len(r.models)
for k in range(K):
    s = C[k]
    crr_single.append(math.sqrt(cr_var(s - s.mean(), g)) / se_mean(s))
for a, b in itertools.combinations(r.models, 2):
    sa, sb = C[idx[a]], C[idx[b]]
    d = sa - sb
    corrs.append(float(np.corrcoef(sa, sb)[0, 1]))
    sp, su = se_mean(d), math.sqrt(se_mean(sa) ** 2 + se_mean(sb) ** 2)
    vr.append((sp / su) ** 2)
    scr = math.sqrt(cr_var(d - d.mean(), g))
    crr.append(scr / sp)
    z = abs(d.mean()) / sp
    sig_p += z > Z975
    sig_u += abs(d.mean()) / su > Z975
    sig_bonf += z > stats.norm.ppf(1 - 0.025 / 378)
    sig_cr += abs(d.mean()) / scr > Z975
npairs = len(corrs)
assert npairs == 378
page.show('pairs', npairs, 0)
q = np.percentile(corrs, [0, 25, 50, 75, 100])
page.show('corr min', q[0], 2)
page.show('corr q1', q[1], 2)
page.show('corr median', q[2], 2)
page.show('corr q3', q[3], 2)
page.show('corr max', q[4], 2)
page.show('var ratio median', float(np.median(vr)), 2)
page.show('var ratio min', min(vr), 2)
page.show('CR ratio paired median', float(np.median(crr)), 2)
page.show('CR ratio paired max', max(crr), 2)
page.show('CR ratio single median', float(np.median(crr_single)), 1)
page.show('sig paired', sig_p, 0)
page.show('sig unpaired', sig_u, 0)
page.show('sig bonferroni', sig_bonf, 0)
page.show('sig CR', sig_cr, 0)
page.show('bonferroni z', stats.norm.ppf(1 - 0.025 / 378), 2)
# corr of OLMo with others
olmo = [float(np.corrcoef(C[idx['allenai_olmo-7b']], C[k])[0, 1]) for k in range(K) if r.models[k] != 'allenai_olmo-7b']
page.show('olmo corr max', max(olmo), 2)
non_olmo = [c for (a, b), c in zip(itertools.combinations(r.models, 2), corrs) if 'allenai_olmo-7b' not in (a, b)]
page.show('corr min without olmo', min(non_olmo), 2)

# ---- paired bootstrap for the running pair -------------------------------------------------------
d = L['d']
Bn = 10_000
rng = np.random.default_rng(20261118)
reps = np.empty(Bn)
reps_u = np.empty(Bn)
sa, sb = C[idx[A]], C[idx[B]]
for b0 in range(0, Bn, 500):
    ii = rng.integers(0, n, size=(500, n))
    reps[b0:b0 + 500] = d[ii].mean(axis=1)
    jj = rng.integers(0, n, size=(500, n))
    reps_u[b0:b0 + 500] = sa[ii].mean(axis=1) - sb[jj].mean(axis=1)
se_boot = reps.std(ddof=1)
se_boot_u = reps_u.std(ddof=1)
theory = math.sqrt((n - 1) / n) * L['se_p']
page.show('boot SE', 100 * se_boot, 3)
page.show('theory SE', 100 * theory, 3)
page.show('boot SE unpaired', 100 * se_boot_u, 3)
lo, hi = np.quantile(reps, [0.025, 0.975])
page.show('boot lo', 100 * lo, 2)
page.show('boot hi', 100 * hi, 2)
share0 = int((reps <= 0).sum())
page.show('boot share <= 0', share0, 0)

# ---- experiment: paired and unpaired intervals on samples of questions -------------------------
# Population: the 14,042 questions with both models' results. Samples of n questions with
# replacement. (a) Real difference (Llama 3 70B minus Qwen1.5 72B): coverage of the true difference
# and rejection of "no difference". (b) A null population: each sampled question's two scores are
# swapped with probability 1/2, so the expected difference is exactly 0.
true_d = float(d.mean())
REPS = 2000
for nn in (200, 1000, 5000):
    cov_p, cov_u, rej_p, rej_u, nrej_p, nrej_u = [], [], [], [], [], []
    for seed in range(30):
        rng = np.random.default_rng(41_000_000 + nn + seed)
        ii = rng.integers(0, n, size=(REPS, nn))
        xa, xb = sa[ii], sb[ii]
        dd = xa - xb
        m_ = dd.mean(axis=1)
        sp = dd.std(axis=1, ddof=1) / math.sqrt(nn)
        su = np.sqrt(xa.var(axis=1, ddof=1) / nn + xb.var(axis=1, ddof=1) / nn)
        cov_p.append(Fraction(int((np.abs(m_ - true_d) <= Z975 * sp).sum()), REPS))
        cov_u.append(Fraction(int((np.abs(m_ - true_d) <= Z975 * su).sum()), REPS))
        rej_p.append(Fraction(int((np.abs(m_) > Z975 * sp).sum()), REPS))
        rej_u.append(Fraction(int((np.abs(m_) > Z975 * su).sum()), REPS))
        flip = rng.integers(0, 2, size=(REPS, nn)).astype(bool)
        ya, yb = np.where(flip, xb, xa), np.where(flip, xa, xb)
        de = ya - yb
        m0 = de.mean(axis=1)
        sp0 = de.std(axis=1, ddof=1) / math.sqrt(nn)
        su0 = np.sqrt(ya.var(axis=1, ddof=1) / nn + yb.var(axis=1, ddof=1) / nn)
        with np.errstate(divide='ignore', invalid='ignore'):
            nrej_p.append(Fraction(int((np.abs(m0) > Z975 * sp0).sum()), REPS))
        nrej_u.append(Fraction(int((np.abs(m0) > Z975 * su0).sum()), REPS))
    cells = [median_iqr(v) for v in (cov_p, cov_u, rej_p, rej_u, nrej_p, nrej_u)]
    txt = ' | '.join(f'{fmt(m, 3)} ({fmt(a, 3)} to {fmt(b, 3)})' for m, a, b in cells)
    print(f'n={nn}: {txt}')
    page.ctx(f'sim a n={nn}', f'| {nn:,} | ' + ' | '.join(f'{fmt(m, 3)} ({fmt(a, 3)} to {fmt(b, 3)})' for m, a, b in cells[:4]) + ' |')
    page.ctx(f'sim b n={nn}', f'| {nn:,} | ' + ' | '.join(f'{fmt(m, 3)} ({fmt(a, 3)} to {fmt(b, 3)})' for m, a, b in cells[4:]) + ' |')
page.show('true diff', 100 * true_d, 2)

# ---- repeated answers: text-davinci-002 vs text-davinci-003 on the 514 Classic questions ---------
c = evaldata.classic()
ka, kb = c.models.index('openai_text-davinci-002'), c.models.index('openai_text-davinci-003')
xa3, xb3 = c.correct[ka].astype(float), c.correct[kb].astype(float)
d1 = xa3[0] - xb3[0]
d3 = xa3.mean(axis=0) - xb3.mean(axis=0)
page.show('classic d trial0', 100 * d1.mean(), 2)
page.show('classic SE trial0', 100 * se_mean(d1), 2)
page.show('classic d mean3', 100 * d3.mean(), 2)
page.show('classic SE mean3', 100 * se_mean(d3), 2)
page.show('classic corr trial0', float(np.corrcoef(xa3[0], xb3[0])[0, 1]), 3)
page.show('classic corr mean3', float(np.corrcoef(xa3.mean(axis=0), xb3.mean(axis=0))[0, 1]), 3)


def dev_corr(ma, mb):
    """Correlation of two models' answer deviations: the mean over questions of the within-question
    covariance (divisor 2) of their scores across the three draws, divided by the square root of the
    product of the two mean within-question variances."""
    a = c.correct[c.models.index(ma)].astype(float)
    b = c.correct[c.models.index(mb)].astype(float)
    ea, eb = a - a.mean(axis=0), b - b.mean(axis=0)
    cov = math.fsum((ea * eb).sum(axis=0) / 2) / a.shape[1]
    va = math.fsum((ea * ea).sum(axis=0) / 2) / a.shape[1]
    vb = math.fsum((eb * eb).sum(axis=0) / 2) / a.shape[1]
    return cov / math.sqrt(va * vb)


dc_pairs = [('openai_text-davinci-002', 'openai_text-davinci-003'), ('openai_davinci', 'openai_curie'),
            ('together_gpt-neox-20b', 'together_gpt-j-6b'), ('openai_davinci', 'openai_text-davinci-002')]
dcs = [dev_corr(a, b) for a, b in dc_pairs]
print('deviation correlations', [round(x, 3) for x in dcs])
page.show('dev corr 002-003', dcs[0], 3)
page.show('dev corr davinci-002', dcs[3], 3)
allc = [dev_corr(a, b) for a, b in itertools.combinations(c.models, 2)]
page.show('dev corr min (28 pairs)', min(allc), 3)
page.show('dev corr max (28 pairs)', max(allc), 3)
page.ctx('dev corr median (28 pairs)', f'over the 28 pairs of the eight models (median {fmt(float(np.median(allc)), 3)})')
for t in range(3):
    dt = xa3[t] - xb3[t]
    print('trial', t, 100 * dt.mean(), 100 * se_mean(dt))
    page.show(f'classic d trial{t}', 100 * dt.mean(), 2)

# ---- Cranfield: BM25 and TF-IDF per-query average precision -------------------------------------
cmp = json.loads((Path(__file__).resolve().parents[1] / 'cranfield' / 'data' / 'compare.json').read_text())
bm, tf = np.array(cmp['ap']['BM25']), np.array(cmp['ap']['TF-IDF'])
dc = bm - tf
page.show('cran corr', float(np.corrcoef(bm, tf)[0, 1]), 3)
page.show('cran diff', math.fsum(dc) / len(dc), 4)
page.show('cran paired SE', se_mean(dc), 4)
page.show('cran unpaired SE', math.sqrt(se_mean(bm) ** 2 + se_mean(tf) ** 2), 4)
page.show('cran var ratio', se_mean(dc) ** 2 / (se_mean(bm) ** 2 + se_mean(tf) ** 2), 3)

# ---- worked problem: Miller's paired example (uniform scores, correlation 0.5) ------------------
vA = vB = Fraction(1, 12)
cov = Fraction(1, 2) * vA
assert vA + vB - 2 * cov == Fraction(1, 12) and (vA + vB) == Fraction(1, 6)
page.done()
