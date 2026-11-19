"""Numbers for the library article standard-errors-for-benchmark-scores.

Data: evaldata.mmlu() (HELM MMLU, 28 models, 14,042 questions) and evaldata.classic() (HELM Classic,
8 models, 514 questions, three draws of the five in-context examples), and the per-query average
precision of BM25 on the 225 Cranfield queries in ../cranfield/data/compare.json.
Either Python (NumPy, SciPy). About 1 minute after evaldata's cache is filled (first load about 2 min).
Asserts every number and that the article shows it.
"""
import math
from fractions import Fraction

import numpy as np
from scipy import stats

import evaldata
from pagecheck import fmt
from moeval import Check, Z975, clopper_pearson, coverage, median_iqr, nice, se_mean, wald, wilson

import json
from pathlib import Path

page = Check('standard-errors-for-benchmark-scores')
r = evaldata.mmlu()
n = r.correct.shape[1]
assert n == 14042
page.show('questions', n, 0)
page.show('subjects', len(r.subjects), 0)

# ---- the running example: Llama 3 (70B) --------------------------------------------------------
L = 'meta_llama-3-70b'
x = int(r.score(L).sum())
page.show('llama3 70b correct', x, 0)
p = Fraction(x, n)
page.show('llama3 70b accuracy %', 100 * p, 2)
se_b = math.sqrt(float(p * (1 - p)) / n)
se_c = se_mean(r.score(L))
assert abs(se_c / se_b - math.sqrt(n / (n - 1))) < 1e-12
page.show('llama3 SE (points)', 100 * se_b, 2)
lo, hi = float(p) - Z975 * se_b, float(p) + Z975 * se_b
page.show('llama3 CI lo', 100 * lo, 2)
page.show('llama3 CI hi', 100 * hi, 2)
M = 'mistralai_mixtral-8x22b'
xm = int(r.score(M).sum())
pm = Fraction(xm, n)
page.show('mixtral 8x22b %', 100 * pm, 2)
se_m = math.sqrt(float(pm * (1 - pm)) / n)
page.show('mixtral SE', 100 * se_m, 2)
Q = 'qwen_qwen1.5-72b'
pq = Fraction(int(r.score(Q).sum()), n)
page.show('qwen 72b %', 100 * pq, 2)

se_q = math.sqrt(float(pq * (1 - pq)) / n)
page.show('qwen SE', 100 * se_q, 2)
for lab, pp, ss in (('mixtral', pm, se_m), ('qwen', pq, se_q)):
    page.show(f'{lab} CI lo', 100 * (float(pp) - Z975 * ss), 2)
    page.show(f'{lab} CI hi', 100 * (float(pp) + Z975 * ss), 2)
page.show('olmo %', 100 * Fraction(int(r.score('allenai_olmo-7b').sum()), n), 2)
page.show('opus %', 100 * Fraction(int(r.score('anthropic_claude-3-opus-20240229').sum()), n), 2)
page.show('sqrt(n/(n-1))', math.sqrt(n / (n - 1)), 5)
# clustered SE of Llama 3 (70B) by subject (derived in clustered-standard-errors)
from moeval import cr_var
sL = r.score(L).astype(float)
crL = math.sqrt(cr_var(sL - sL.mean(), r.cluster))
page.show('llama CR SE', 100 * crL, 2)
page.show('llama CR ratio', crL / se_c, 1)
page.show('professional law size', int((r.cluster == r.subjects.index('professional_law')).sum()), 0)
# Problem 5: 100 out of 100
page.show('wilson lower at 100/100', wilson(100, 100)[0], 3)
page.show('CP lower at 100/100', clopper_pearson(100, 100)[0], 3)
assert abs(clopper_pearson(100, 100)[0] - 0.025 ** (1 / 100)) < 1e-12
page.show('0.99^100', 0.99 ** 100, 3)
page.show('z^2', Z975 ** 2, 4)
page.show('sqrt(15/11)', math.sqrt(15 / 11), 2)

# Worked problem: the uniform-difficulty example (Miller 2024, Section 3.1) with K = 3, exact
var_x, e_s2, K = Fraction(1, 12), Fraction(1, 6), 3
true_nV = var_x + e_s2 / K
pool_nV = (var_x + e_s2) / K
assert true_nV == Fraction(5, 36) and pool_nV == Fraction(1, 12)
ratio = true_nV / pool_nV
assert ratio == Fraction(5, 3)
page.show('pooled SE understatement', math.sqrt(1 / ratio), 3)
# a three-valued score: P(0) = 1/4, P(1/2) = 1/4, P(1) = 1/2
pr = {Fraction(0): Fraction(1, 4), Fraction(1, 2): Fraction(1, 4), Fraction(1): Fraction(1, 2)}
mu3 = sum(v * q for v, q in pr.items())
var3 = sum(v * v * q for v, q in pr.items()) - mu3 ** 2
assert (mu3, var3, mu3 * (1 - mu3)) == (Fraction(5, 8), Fraction(11, 64), Fraction(15, 64))

# largest possible SE for a 0/1 score at n = 14,042: p = 1/2
page.show('max SE at n', 100 * math.sqrt(0.25 / n), 2)

# ---- finite population: a 1,000-question subset of the 14,042 ----------------------------------
N, m = n, 1000
fpc = math.sqrt((N - m) / (N - 1))
page.show('fpc factor', fpc, 4)
se1000 = math.sqrt(float(p * (1 - p)) / m)
page.show('SE 1000 (points)', 100 * se1000, 2)
page.show('SE 1000 with fpc', 100 * se1000 * fpc, 2)

# ---- graded scores: BM25 average precision on Cranfield -----------------------------------------
cmp = json.loads((Path(__file__).resolve().parents[1] / 'cranfield' / 'data' / 'compare.json').read_text())
ap = np.array(cmp['ap']['BM25'], dtype=float)
assert len(ap) == 225
mu_ap = math.fsum(ap) / len(ap)
page.show('BM25 MAP', mu_ap, 4)
sd_ap = math.sqrt(math.fsum((ap - mu_ap) ** 2) / (len(ap) - 1))
se_ap = sd_ap / math.sqrt(len(ap))
se_ap_bern = math.sqrt(mu_ap * (1 - mu_ap) / len(ap))
page.show('AP sd', sd_ap, 4)
page.show('AP SE', se_ap, 4)
page.show('AP Bernoulli SE', se_ap_bern, 4)
page.show('AP ratio', se_ap_bern / se_ap, 2)
page.show('AP bound sd', math.sqrt(mu_ap * (1 - mu_ap)), 4)
n_zero = int((ap == 0).sum())
n_one = int((ap == 1).sum())
page.show('AP zeros', n_zero, 0)
page.show('AP ones', n_one, 0)

# ---- two sources of randomness: three draws of in-context examples ------------------------------
c = evaldata.classic()
nq = c.correct.shape[2]
assert nq == 514
page.show('classic questions', nq, 0)
rows = []
for k, mdl in enumerate(c.models):
    s = c.correct[k].astype(float)                 # 3 x nq
    xbar = s.mean(axis=0)                          # per-question mean over the three draws
    within = s.var(axis=0, ddof=1)                 # per-question variance over the draws
    e_sig2 = math.fsum(within) / nq                # estimate of E[sigma_i^2] (unbiased)
    v_xbar = xbar.var(ddof=1)                      # estimates Var(x) + E[sigma^2]/3
    v_x = v_xbar - e_sig2 / 3
    v_single = s[0].var(ddof=1)                    # estimates Var(x) + E[sigma^2]
    acc = [s[t].mean() for t in range(3)]
    flips = int(((s.max(axis=0) - s.min(axis=0)) > 0).sum())
    pooled = s.reshape(-1)
    se_pooled = math.sqrt(pooled.var(ddof=1) / len(pooled))
    se_k3 = math.sqrt(v_xbar / nq)
    rows.append(dict(model=mdl, acc=acc, e_sig2=e_sig2, v_x=v_x, v_single=v_single, v_xbar=v_xbar,
                     flips=flips, se_pooled=se_pooled, se_k3=se_k3, se_k1=math.sqrt(v_single / nq)))
    print(f'{nice(mdl):18s} acc {acc[0]:.4f} {acc[1]:.4f} {acc[2]:.4f} flips {flips:3d} '
          f'E[s2] {e_sig2:.4f} Var(x) {v_x:.4f} share {e_sig2 / (v_x + e_sig2):.3f} '
          f'SE1 {math.sqrt(v_single / nq):.4f} SE3 {se_k3:.4f} pooled {se_pooled:.4f}')

D = rows[c.models.index('openai_text-davinci-002')]
for t in range(3):
    page.show(f'davinci-002 trial {t} acc %', 100 * Fraction(int(c.correct[c.models.index("openai_text-davinci-002")][t].sum()), nq), 2)
page.show('davinci-002 flips', D['flips'], 0)
page.show('davinci-002 E sigma2', D['e_sig2'], 4)
page.show('davinci-002 Var x', D['v_x'], 4)
page.show('davinci-002 share noise', 100 * D['e_sig2'] / (D['v_x'] + D['e_sig2']), 1)
page.show('davinci-002 SE K=1', 100 * D['se_k1'], 2)
page.show('davinci-002 SE K=3', 100 * D['se_k3'], 2)
page.show('davinci-002 SE pooled', 100 * D['se_pooled'], 2)
page.show('answers', 3 * nq, 0)
assert 0.37 < 1 - D['se_pooled'] / D['se_k3'] < 0.43     # "about two fifths"
red = 1 - (D['v_x'] + D['e_sig2'] / 3) / (D['v_x'] + D['e_sig2'])
page.show('davinci-002 variance reduction K=3 %', 100 * red, 1)
red_lim = 1 - D['v_x'] / (D['v_x'] + D['e_sig2'])
page.show('davinci-002 variance reduction limit %', 100 * red_lim, 1)
shares = [100 * row['e_sig2'] / (row['v_x'] + row['e_sig2']) for row in rows]
page.show('noise share min', min(shares), 1)
page.show('noise share max', max(shares), 1)
# ---- what differs between the three trials: the published prompts ---------------------------------
# HELM's scenario_state.json holds every prompt. Pinned here (GCS generation, SHA-256 of stored bytes).
PROMPT_PINS = {
    ('openai_text-davinci-002', 'abstract_algebra'): '1775006238523347 4d4619a881d73443c0e6b317dcfcb72d9896e22abf9c07fc107840dfbd0e68f2',
    ('openai_text-davinci-002', 'college_chemistry'): '1775057343502569 0e278d7837ea51b7bb21d15e83a44fa75d36995a5838f902318e8d8c7809f17d',
    ('openai_text-davinci-002', 'computer_security'): '1775067765763567 3ae8361c4d65ef2a58389211e8f5f0e360b4ed686eb93b568691c3b837055b8a',
    ('openai_text-davinci-002', 'econometrics'): '1774923145200082 27a99bb8351c0b8fcbe51d2385fcaf801af4e29a35f8e69474ae2e0f1004b3f1',
    ('openai_text-davinci-002', 'us_foreign_policy'): '1775077578746866 56200caef1a1504907efaa394635aca7c159c48d9dbec95fbb998396e96b582f',
    ('openai_davinci', 'abstract_algebra'): '1774954365740379 a4bffb63e16368b7f19c40ca68eac5b363b8251303f2792212669870e2abf347',
    ('openai_davinci', 'college_chemistry'): '1775014179531044 4dc62f08f0534faf4e253682928bd5174c8b183da694786c04ed97543d951e9c',
    ('openai_davinci', 'computer_security'): '1774954360696720 6717985cecd118b85a6faf5ea5a433da6c27cd53af70ea1e0c4eb30f5cdb539f',
    ('openai_davinci', 'econometrics'): '1775027824965854 ecf2e8a070ce4e8f584542d8bcd2fce41e7dbb5bdfc1917f1a3990d2a2ddbf2e',
    ('openai_davinci', 'us_foreign_policy'): '1775002025732322 fc2fe31e6b9d526ac45e894369fc135be1d286afe8722eff73150f9c064a722a',
}
orders = {}
for (mdl, subj), pin in PROMPT_PINS.items():
    path = evaldata._classic_path(mdl, subj).replace('per_instance_stats.json', 'scenario_state.json')
    st = evaldata._fetch(path, pin)
    per_trial = {}
    for rs in st['request_states']:
        if rs['instance'].get('perturbation'):
            continue
        blocks = rs['request']['prompt'].split('\n\nQuestion: ')
        examples = tuple(b.split('\n')[0] for b in blocks[1:-1])
        per_trial.setdefault(rs['train_trial_index'], set()).add(examples)
    assert sorted(per_trial) == [0, 1, 2]
    for t, ex in per_trial.items():
        assert len(ex) == 1, (mdl, subj, t)              # one order per trial, shared by all questions
    seq = [next(iter(per_trial[t])) for t in range(3)]
    assert all(len(x) == 5 for x in seq)
    assert len({frozenset(x) for x in seq}) == 1          # the same five examples in every trial
    assert len(set(seq)) == 3                             # in three different orders
    orders[(mdl, subj)] = seq
for subj in evaldata.CLASSIC_SUBJECTS:                    # the same orders for both models
    assert orders[('openai_text-davinci-002', subj)] == orders[('openai_davinci', subj)]
print('prompts: every trial shows the same five examples, in three different orders, shared across models')

for mdl in ('openai_curie', 'together_gpt-j-6b', 'openai_davinci', 'together_opt-175b'):
    page.show(f'share {mdl}', shares[c.models.index(mdl)], 1)
# Shared examples: each trial uses one draw of examples for all questions of a subject. Compare the
# spread of the three trial accuracies with what independent per-question noise alone would give.
acc3 = [Fraction(int(c.correct[c.models.index('openai_text-davinci-002')][t].sum()), nq) for t in range(3)]
sd_trials = float(np.std([float(a) for a in acc3], ddof=1))
ratios_tv = []
for k, mdl in enumerate(c.models):
    accs = c.correct[k].astype(float).mean(axis=1)               # three trial accuracies
    ratios_tv.append(float(accs.var(ddof=1)) / (rows[k]['e_sig2'] / nq))
    print(f'  trial-variance ratio {nice(mdl)}: {ratios_tv[-1]:.2f}')
mean_ratio = math.fsum(ratios_tv) / len(ratios_tv)
page.show('mean trial-variance ratio', mean_ratio, 2)
page.show('min trial-variance ratio', min(ratios_tv), 2)
assert min(ratios_tv) == ratios_tv[c.models.index('openai_text-davinci-002')]
page.show('max trial-variance ratio', max(ratios_tv), 1)
assert max(ratios_tv) == ratios_tv[c.models.index('together_gpt-j-6b')]
# pooled: mean of eight chi2_2/2 variables ~ chi2_16/16 under no shared effect; one-sided 95% upper limit
upper = mean_ratio * 16 / stats.chi2.ppf(0.05, 16)
page.show('upper limit of ratio', upper, 1)
shared = (upper - 1) * D['e_sig2'] / nq                          # shared variance per trial at that limit
k3 = D['se_k3'] ** 2
page.show('share added to K=3 variance %', 100 * (shared / 3) / k3, 0)

# ---- near 0 or 1: exact coverage ---------------------------------------------------------------
G4 = 'openai_gpt-4-0613'
pg = Fraction(int(r.score(G4).sum()), n)
page.show('gpt-4 accuracy', pg, 4)
cov_rows = []
for nn in (100, 164, 500, 1000):
    cw, cs, cc = (coverage(f, nn, float(pg)) for f in (wald, wilson, clopper_pearson))
    cov_rows.append((nn, cw, cs, cc))
    print(f'p={float(pg):.4f} n={nn}: Wald {cw:.4f} Wilson {cs:.4f} CP {cc:.4f}')
    page.ctx(f'coverage row n={nn}', f'| {nn:,} | {fmt(cw, 3)} | {fmt(cs, 3)} | {fmt(cc, 3)} |')
for pp in (0.95, 0.98, 0.99):
    cw, cs, cc = (coverage(f, 100, pp) for f in (wald, wilson, clopper_pearson))
    print(f'p={pp} n=100: Wald {cw:.4f} Wilson {cs:.4f} CP {cc:.4f}')
    page.ctx(f'coverage p={pp}', f'| {pp} | {fmt(cw, 3)} | {fmt(cs, 3)} | {fmt(cc, 3)} |')

# a strong model on a 100-question subject
sizes = np.bincount(r.cluster)
best = None
for g, subj in enumerate(r.subjects):
    if sizes[g] == 100:
        k = int(r.score(G4)[r.cluster == g].sum())
        if best is None or k > best[1]:
            best = (subj, k)
subj, k = best
print('best 100-question subject for GPT-4:', subj, k)
assert subj == 'us_foreign_policy'
page.ctx('subject', '100 questions in US foreign policy')
page.show('subject correct', k, 0)
for name, f in (('wald', wald), ('wilson', wilson), ('cp', clopper_pearson)):
    a, b = f(k, 100)
    page.show(f'{name} lo %', 100 * a, 1)
    page.show(f'{name} hi %', 100 * min(b, 1.0), 1)
    print(name, a, b)

# ---- experiment: t intervals for graded scores in small samples of topics -----------------------
# The 225 Cranfield queries as the population; samples of n queries with replacement; the 95%
# t interval mean +/- t_{n-1} sd/sqrt(n). Coverage of the population MAP, 30 seeds x 10,000 samples.
from scipy import stats
REPS = 10_000
for nn in (10, 25, 50):
    tq = stats.t.ppf(0.975, nn - 1)
    covs, covb, below, msd = [], [], [], []
    for seed in range(30):
        rng = np.random.default_rng(20261118 + seed)
        idx = rng.integers(0, len(ap), size=(REPS, nn))
        smp = ap[idx]
        mean = smp.mean(axis=1)
        sd = smp.std(axis=1, ddof=1)
        msd.append(float(np.corrcoef(mean, sd)[0, 1]))
        h = tq * sd / math.sqrt(nn)
        hit = int(((mean - h <= mu_ap) & (mu_ap <= mean + h)).sum())
        miss_low = int((mean + h < mu_ap).sum())     # interval entirely below the truth
        hb = Z975 * np.sqrt(mean * (1 - mean) / nn)
        hitb = int(((mean - hb <= mu_ap) & (mu_ap <= mean + hb)).sum())
        covs.append(Fraction(hit, REPS))
        covb.append(Fraction(hitb, REPS))
        below.append(Fraction(miss_low, REPS))
    med, q1, q3 = median_iqr(covs)
    mb, b1, b3 = median_iqr(covb)
    ml, l1, l3 = median_iqr(below)
    print(f'n={nn}: t coverage {float(med):.4f} ({float(q1):.4f}-{float(q3):.4f}); '
          f'below {float(ml):.4f}; Bernoulli-z coverage {float(mb):.4f} ({float(b1):.4f}-{float(b3):.4f})')
    page.ctx(f't coverage n={nn}', f'| {nn} | {fmt(med, 3)} ({fmt(q1, 3)} to {fmt(q3, 3)}) | '
             f'{fmt(ml, 3)} | {fmt(mb, 3)} ({fmt(b1, 3)} to {fmt(b3, 3)}) |')
    page.show(f'corr(mean, sd) n={nn}', float(np.median(msd)), 2)

page.done()
