"""Numbers for the library article clustered-standard-errors.

Data: evaldata.mmlu() (HELM MMLU, 28 models, 14,042 questions in 57 subjects). Either Python (NumPy,
SciPy). About 2 seconds after evaldata's cache is filled. Writes data/clustered-standard-errors.json
(the standard errors of all 28 models; the article's table shows six). Asserts every number and that the
article shows it.
"""
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import stats

import evaldata
from moeval import Check, Z975, cr_var, median_iqr, nice, se_mean
from pagecheck import fmt

page = Check('clustered-standard-errors')
r = evaldata.mmlu()
C = r.correct.astype(float)
g = r.cluster
n = C.shape[1]
G = len(r.subjects)
sizes = np.bincount(g, minlength=G)
page.show('n', n, 0)
page.show('G', G, 0)
page.show('smallest subject', int(sizes.min()), 0)
page.show('largest subject', int(sizes.max()), 0)
page.show('mean size', Fraction(n, G), 1)
m_star = Fraction(int((sizes ** 2).sum()), n)
page.show('m* = sum n_g^2 / n', m_star, 1)
mean_size = Fraction(n, G)
var_size = Fraction(int((sizes ** 2).sum()), G) - mean_size ** 2
assert m_star == mean_size + var_size / mean_size          # Lemma: m* = mbar + V/mbar
page.show('sd of sizes', math.sqrt(var_size), 1)
for subj in ('professional_law', 'high_school_psychology', 'moral_scenarios'):
    print(subj, int(sizes[r.subjects.index(subj)]))
page.show('law size', int(sizes[r.subjects.index('professional_law')]), 0)

# ---- per-model standard errors -------------------------------------------------------------------
rows = {}
for k, mdl in enumerate(r.models):
    s = C[k]
    sb = s.mean()
    e = s - sb
    se_naive = se_mean(s)
    v_cr = cr_var(e, g)
    se_cr = math.sqrt(v_cr)
    se_cr1 = math.sqrt(v_cr * G / (G - 1))
    # Miller (2024), Equation 4: SE_CLT^2 + (1/n^2) sum_c sum_{i != j} e_i e_j
    tot = np.bincount(g, weights=e)
    within_sq = np.bincount(g, weights=e * e)
    cross = math.fsum(tot ** 2 - within_sq)
    se_miller = math.sqrt(se_naive ** 2 + cross / n ** 2)
    # stratified (subjects fixed): sum_g w_g^2 S_g^2 / n_g, S_g^2 with divisor n_g - 1
    acc_g = np.bincount(g, weights=s) / sizes
    var_g = np.array([s[g == j].var(ddof=1) for j in range(G)])
    se_strat = math.sqrt(math.fsum((sizes / n) ** 2 * var_g / sizes))
    deff = v_cr / se_naive ** 2
    rho = (deff - 1) / (float(m_star) - 1)
    # macro average (equal subject weights)
    macro = acc_g.mean()
    se_macro_clu = acc_g.std(ddof=1) / math.sqrt(G)
    se_macro_strat = math.sqrt(math.fsum(var_g / sizes)) / G
    rows[mdl] = dict(acc=sb, se_naive=se_naive, se_cr=se_cr, se_cr1=se_cr1, se_miller=se_miller,
                     se_strat=se_strat, deff=deff, rho=rho, macro=macro, se_macro_clu=se_macro_clu,
                     se_macro_strat=se_macro_strat, sd_subject=acc_g.std(ddof=1),
                     min_subject=acc_g.min(), max_subject=acc_g.max())
    print(f'{nice(mdl):28s} {sb:.4f} naive {100*se_naive:.2f} CR {100*se_cr:.2f} CR1 {100*se_cr1:.2f} '
          f'Miller {100*se_miller:.2f} strat {100*se_strat:.2f} deff {deff:.1f} rho {rho:.3f} '
          f'macro {macro:.4f} ({100*se_macro_clu:.2f}/{100*se_macro_strat:.2f}) subj {acc_g.min():.2f}-{acc_g.max():.2f}')

L = rows['meta_llama-3-70b']
page.show('L acc %', 100 * L['acc'], 2)
page.show('L naive', 100 * L['se_naive'], 2)
page.show('L CR', 100 * L['se_cr'], 2)
page.show('L CR1', 100 * L['se_cr1'], 2)
page.show('L Miller', 100 * L['se_miller'], 2)
page.show('L strat', 100 * L['se_strat'], 2)
page.show('L ratio', L['se_cr'] / L['se_naive'], 2)
page.show('L deff', L['deff'], 1)
page.show('L rho', L['rho'], 3)
page.show('L subject min %', 100 * L['min_subject'], 1)
page.show('L subject max %', 100 * L['max_subject'], 1)
page.show('L subject sd', 100 * L['sd_subject'], 1)
page.show('L macro %', 100 * L['macro'], 2)
page.show('L macro clu', 100 * L['se_macro_clu'], 2)
page.show('L macro strat', 100 * L['se_macro_strat'], 2)
page.show('L CR lo', 100 * (L['acc'] - Z975 * L['se_cr']), 1)
page.show('L CR hi', 100 * (L['acc'] - (-Z975) * L['se_cr']), 1)
tq56 = stats.t.ppf(0.975, G - 1)
page.show('t_56', tq56, 3)
page.show('L CR1 t lo', 100 * (L['acc'] - tq56 * L['se_cr1']), 1)
page.show('L CR1 t hi', 100 * (L['acc'] + tq56 * L['se_cr1']), 1)
assert abs(L['se_miller'] ** 2 - (L['se_naive'] ** 2 - L['se_naive'] ** 2 * (n - 1) / n) - L['se_cr'] ** 2) < 1e-15

ratios = [v['se_cr'] / v['se_naive'] for v in rows.values()]
page.show('ratio min', min(ratios), 1)
page.show('ratio max', max(ratios), 1)
page.show('ratio median', float(np.median(ratios)), 1)
rhos = [v['rho'] for v in rows.values()]
page.show('rho min', min(rhos), 3)
page.show('rho max', max(rhos), 3)
O = rows['allenai_olmo-7b']
page.show('olmo acc %', 100 * O['acc'], 2)
page.show('olmo ratio', O['se_cr'] / O['se_naive'], 1)
page.show('olmo rho', O['rho'], 3)
# OLMo: how much of the spread of its subject accuracies would sampling alone give? Binomial counts
# with OLMo's overall accuracy in subjects of MMLU's sizes; median SD over 2,000 draws (seed 33,000,000).
so = r.score('allenai_olmo-7b').astype(float)
acc_o = np.bincount(g, weights=so) / sizes
sd_o = float(acc_o.std(ddof=1))
rng = np.random.default_rng(33_000_000)
sim = rng.binomial(sizes, so.mean(), size=(2000, G)) / sizes
sd_noise = float(np.median(sim.std(axis=1, ddof=1)))
page.show('olmo subject sd', 100 * sd_o, 1)
page.show('olmo noise sd', 100 * sd_noise, 1)
page.ctx('olmo subject range', f"range only from {fmt(100 * O['min_subject'], 0)}% to {fmt(100 * O['max_subject'], 0)}%")
# Miller (2024) Table 3 (illustrative): questions / clusters for DROP, RACE-H, MGSM
msizes = [Fraction(9622, 588), Fraction(3498, 1045), Fraction(2500, 250)]
assert fmt(min(msizes), 0) == '3' and fmt(max(msizes), 0) == '16'
page.ctx('Miller cluster sizes', 'about 3 to 16 questions per cluster')
B = rows['google_text-bison@001']
page.show('bison ratio', B['se_cr'] / B['se_naive'], 1)
page.show('bison rho', B['rho'], 3)

# table of six models
for mdl in ('anthropic_claude-3-opus-20240229', 'openai_gpt-4-0613', 'meta_llama-3-70b', 'mistralai_mixtral-8x22b',
            'meta_llama-2-7b', 'allenai_olmo-7b'):
    v = rows[mdl]
    page.ctx(f'row {mdl}', f'| {nice(mdl)} | {fmt(100 * v["acc"], 2)} | {fmt(100 * v["se_strat"], 2)} | '
             f'{fmt(100 * v["se_naive"], 2)} | {fmt(100 * v["se_cr"], 2)} | {fmt(v["rho"], 3)} |')

# ---- the variance of the cluster-robust estimator with equal sizes: exact small case ------------
# Worked problem: G = 4 clusters of 2 questions with scores (1,1), (1,0), (0,0), (1,1)
sc = [[1, 1], [1, 0], [0, 0], [1, 1]]
flat = [x for c in sc for x in c]
nn = len(flat)
sbar = Fraction(sum(flat), nn)
assert sbar == Fraction(5, 8)
naive_var = sum((x - sbar) ** 2 for x in flat) / (nn - 1) / nn
cr = sum(sum(x - sbar for x in c) ** 2 for c in sc) / nn ** 2
assert naive_var == Fraction(15, 448) and cr == Fraction(11, 256)
assert cr * Fraction(4, 3) == Fraction(11, 192)
print('worked problem: naive', naive_var, float(naive_var), 'CR', cr, float(cr), 'CR1', cr * Fraction(4, 3))
page.show('wp naive SE', math.sqrt(naive_var), 3)
page.show('wp CR SE', math.sqrt(cr), 3)
page.show('wp CR1 SE', math.sqrt(cr * Fraction(4, 3)), 3)

# ---- experiment: coverage when subjects are sampled ---------------------------------------------
# Population: the 57 subjects with Llama 3 (70B)'s results. A benchmark = G subjects drawn with
# replacement, all questions of each. Target: the population accuracy sum T / sum n = 0.7868.
s = r.score('meta_llama-3-70b').astype(float)
T = np.bincount(g, weights=s)
mu = T.sum() / n
assert abs(mu - L['acc']) < 1e-15
REPS = 2000
table = {}
BIG = [r.subjects.index('professional_law'), r.subjects.index('moral_scenarios')]
split = {}
for Gs in (5, 10, 20, 40):
    tq = stats.t.ppf(0.975, Gs - 1)
    res = {'naive': [], 'cr': [], 'cr1t': []}
    cnt = {k: [0, 0] for k in (0, 1, 2)}          # draws and covering draws, by how many of BIG are drawn
    high = low = 0
    for seed in range(30):
        rng = np.random.default_rng(31_000_000 + 100 * Gs + seed)
        pick = rng.integers(0, G, size=(REPS, Gs))
        Tg, ng = T[pick], sizes[pick].astype(float)
        N = ng.sum(axis=1)
        mean = Tg.sum(axis=1) / N
        Eg = Tg - ng * mean[:, None]
        v_cr = (Eg ** 2).sum(axis=1) / N ** 2
        v_naive = mean * (1 - mean) / (N - 1)          # S^2/N for 0/1 scores: N/(N-1) p(1-p)/N
        for name, half in (('naive', Z975 * np.sqrt(v_naive)), ('cr', Z975 * np.sqrt(v_cr)),
                           ('cr1t', tq * np.sqrt(v_cr * Gs / (Gs - 1)))):
            res[name].append(Fraction(int((np.abs(mean - mu) <= half).sum()), REPS))
        nbig = sum((pick == j).any(axis=1).astype(int) for j in BIG)
        hw = tq * np.sqrt(v_cr * Gs / (Gs - 1))
        hit = np.abs(mean - mu) <= hw
        high += int((mean - hw > mu).sum())
        low += int((mean + hw < mu).sum())
        for k in (0, 1, 2):
            cnt[k][0] += int((nbig == k).sum())
            cnt[k][1] += int((hit & (nbig == k)).sum())
    split[Gs] = (cnt, Fraction(high, 30 * REPS), Fraction(low, 30 * REPS))
    print(f'  G={Gs} split: neither {cnt[0][1]}/{cnt[0][0]}, one {cnt[1][1]}/{cnt[1][0]}, both {cnt[2][1]}/{cnt[2][0]}; '
          f'above {float(split[Gs][1]):.3f} below {float(split[Gs][2]):.3f}')
    table[Gs] = {k: median_iqr(v) for k, v in res.items()}
    cells = ' | '.join(f'{fmt(m, 3)} ({fmt(a, 3)} to {fmt(b, 3)})' for m, a, b in table[Gs].values())
    print(f'G={Gs}: {cells}')
    page.ctx(f'coverage G={Gs}', f'| {Gs} | {cells} |')

for Gs in (5, 40):
    cnt, hi_, lo_ = split[Gs]
    page.show(f'G={Gs} coverage when neither', Fraction(cnt[0][1], cnt[0][0]), 2)
    page.show(f'G={Gs} share of draws with neither %', 100 * Fraction(cnt[0][0], 30 * REPS), 0)
    page.show(f'G={Gs} above %', 100 * hi_, 1)
    page.show(f'G={Gs} below %', 100 * lo_, 1)
cnt40 = split[40][0]
page.show('G=40 coverage when exactly one', Fraction(cnt40[1][1], cnt40[1][0]), 2)
for Gs in (5, 10, 20, 40):
    assert split[Gs][1] > split[Gs][2]                      # misses mostly on the high side
    c0 = Fraction(split[Gs][0][0][1], split[Gs][0][0][0])
    c1 = Fraction(split[Gs][0][1][1], split[Gs][0][1][0])
    assert c0 < c1                                          # draws with neither cover worst

# Balanced variant: each subject cut to its first 100 questions (HELM instance-id order), so that
# every cluster has 100 questions; target = the mean over the 57 x 100 questions.
acc100 = np.array([s[g == j][:100].mean() for j in range(G)])
mu100 = acc100.mean()
page.show('balanced target %', 100 * mu100, 2)
T100 = acc100 * 100
for Gs in (5, 10, 20, 40):
    tq = stats.t.ppf(0.975, Gs - 1)
    res = {'naive': [], 'cr': [], 'cr1t': []}
    for seed in range(30):
        rng = np.random.default_rng(32_000_000 + 100 * Gs + seed)
        pick = rng.integers(0, G, size=(REPS, Gs))
        Tg = T100[pick]
        N = 100.0 * Gs
        mean = Tg.sum(axis=1) / N
        Eg = Tg - 100.0 * mean[:, None]
        v_cr = (Eg ** 2).sum(axis=1) / N ** 2
        v_naive = mean * (1 - mean) / (N - 1)
        for name, half in (('naive', Z975 * np.sqrt(v_naive)), ('cr', Z975 * np.sqrt(v_cr)),
                           ('cr1t', tq * np.sqrt(v_cr * Gs / (Gs - 1)))):
            res[name].append(Fraction(int((np.abs(mean - mu100) <= half).sum()), REPS))
    cells = ' | '.join(f'{fmt(m, 3)} ({fmt(a, 3)} to {fmt(b, 3)})' for m, a, b in
                       (median_iqr(v) for v in res.values()))
    print(f'balanced G={Gs}: {cells}')
    page.ctx(f'balanced coverage G={Gs}', f'| {Gs} | {cells} |')
ms = r.subjects.index('moral_scenarios')
page.show('moral scenarios size', int(sizes[ms]), 0)
page.show('moral scenarios accuracy %', 100 * T[ms] / sizes[ms], 1)
page.show('two largest share %', 100 * Fraction(int(sizes[ms] + sizes[r.subjects.index('professional_law')]), n), 1)
# Worked problem: the design effect at rho = 0.01 with MMLU's sizes
deff01 = 1 + (m_star - 1) * Fraction(1, 100)
page.show('deff at rho .01', deff01, 2)
page.show('effective n at rho .01', n / deff01, 0)
assert 1 - 1 / deff01 > Fraction(4, 5)          # 'more than four fifths'
page.show('m* - 1', m_star - 1, 1)
assert 1 / n < 0.0001                             # 'less than 0.01%'
# Worked problem: Miller (2024) Table 4, DROP: 9,622 questions, 588 clusters, ratio 3.05
mbar = Fraction(9622, 588)
deff_drop = Fraction(305, 100) ** 2
rho_drop = (deff_drop - 1) / (mbar - 1)
page.show('DROP mean cluster size', mbar, 1)
page.show('DROP deff', deff_drop, 2)
page.show('DROP rho bound', rho_drop, 2)
law = r.subjects.index('professional_law')
page.show('law accuracy %', 100 * T[law] / sizes[law], 1)
page.show('law share of questions %', 100 * Fraction(int(sizes[law]), n), 1)

out = Path(__file__).resolve().parent / 'data' / 'clustered-standard-errors.json'
out.write_text(json.dumps({nice(m): {k: round(float(v), 6) for k, v in row.items()} for m, row in rows.items()},
                          indent=1) + '\n')
page.done()
