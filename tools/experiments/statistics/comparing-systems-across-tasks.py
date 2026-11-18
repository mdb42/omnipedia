"""Numbers for the library article `comparing-systems-across-tasks` (unit Statistics of Model Evaluation):
Friedman's test, the Iman-Davenport F, Nemenyi's critical difference, Holm-corrected Wilcoxon tests and
the dependence of mean ranks on the pool of systems, worked on the per-subject MMLU accuracies of the
HELM models in evaludata.py and on the twelve Cranfield runs of ../cranfield/evalruns.py; exact and
simulated null distributions; Demsar's (2006) Table 6 and Benavoli, Corani and Mangili's (2016)
Examples 1 and 2 recomputed.

The Cranfield runs need ir_datasets and NLTK (the repository .venv). Their per-query average precision
is cached in data/cranfield-twelve-runs-ap.json (small, committed); with that file present the script runs
under either Python (NumPy, SciPy), from the repository root:

    python tools/experiments/statistics/comparing-systems-across-tasks.py

To rebuild the cache, delete it and run once with c:/Dropbox/omniverse-web/.venv/Scripts/python.exe.

About half a minute under the system Python once the HELM files are cached (the cache of Cranfield runs takes about 15 seconds to build with the .venv when it is not slowed down). Seeds: 7,510,000 + s (Friedman
permutation p-value), 7,520,000 + s (sizes at k = 4, N = 14), 7,530,000 + s (Nemenyi's family-wise
error), 7,540,000 + s (Benavoli's Example 2), for s = 1, ..., 30; medians and interquartile ranges over
the 30 runs. Writes data/comparing-systems-across-tasks.json for tools/figures/comparing-systems-across-tasks.py.
"""
import itertools
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'cranfield'))
import evaldata  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('comparing-systems-across-tasks')
SEEDS = range(1, 31)
OUT = {}


def med_iqr(xs):
    q = np.percentile(np.asarray(xs, float), [50, 25, 75])
    return float(q[0]), float(q[1]), float(q[2])


def ranks_best_first(scores):
    """Midranks within each column (task) of a k x N score matrix, rank 1 = highest score."""
    return np.column_stack([stats.rankdata(-scores[:, j]) for j in range(scores.shape[1])])


def friedman(rk):
    """Uncorrected and tie-corrected Friedman statistics from a k x N matrix of within-task midranks."""
    k, N = rk.shape
    R = rk.mean(1)
    chi_u = 12 * N / (k * (k + 1)) * float(np.sum((R - (k + 1) / 2) ** 2))
    T = rk.sum(1)
    den = float(np.sum((rk - (k + 1) / 2) ** 2))
    chi_c = (k - 1) * float(np.sum((T - N * (k + 1) / 2) ** 2)) / den
    return R, chi_u, chi_c


def iman_davenport(chi, k, N):
    return (N - 1) * chi / (N * (k - 1) - chi)


def anova_on_ranks(rk):
    """Two-way ANOVA F for 'system' on the ranks (blocks = tasks, no interaction)."""
    k, N = rk.shape
    g = rk.mean()
    ss_sys = N * float(np.sum((rk.mean(1) - g) ** 2))
    ss_blk = k * float(np.sum((rk.mean(0) - g) ** 2))
    ss_tot = float(np.sum((rk - g) ** 2))
    ss_err = ss_tot - ss_sys - ss_blk
    return (ss_sys / (k - 1)) / (ss_err / ((k - 1) * (N - 1))), ss_blk


def cranfield_ap():
    """Average precision of the twelve runs of ../cranfield/evalruns.py on the 225 Cranfield queries.
    Needs ir_datasets and NLTK (the .venv); the result is cached in data/cranfield-twelve-runs-ap.json,
    so later runs under either Python read the same numbers."""
    import evalruns  # noqa: E402
    runs = evalruns.all_runs()
    names = [nm for nm, _, _ in evalruns.SYSTEMS]
    return {'runs': names, 'queries': list(evalruns.QIDS),
            'ap': [[evalruns.ap(runs[nm][q], evalruns.REL[q]) for q in evalruns.QIDS] for nm in names]}


def q_nemenyi(k, alpha):
    return float(stats.studentized_range.ppf(1 - alpha, k, np.inf) / math.sqrt(2))


def cd(k, N, q):
    return q * math.sqrt(k * (k + 1) / (6 * N))


# ---------------------------------------------------------------- Demsar's tables, checked first
# Table 5(a): two-tailed Nemenyi critical values q_0.05 and q_0.10 for k = 2..10
T5A = {0.05: [1.960, 2.343, 2.569, 2.728, 2.850, 2.949, 3.031, 3.102, 3.164],
       0.10: [1.645, 2.052, 2.291, 2.459, 2.589, 2.693, 2.780, 2.855, 2.920]}
for a, row in T5A.items():
    for kk, val in zip(range(2, 11), row):
        # Demsar's three-decimal values agree with the studentized range to within one unit in the
        # third decimal (2.343 for 2.3437, 2.949 for 2.9483, 2.459 for 2.4595 are off by one)
        assert abs(q_nemenyi(kk, a) - val) < 0.0011, (kk, a, q_nemenyi(kk, a), val)
# Table 5(b): Bonferroni-Dunn, alpha / (k - 1) two-sided normal quantiles
T5B = {0.05: [1.960, 2.241, 2.394, 2.498, 2.576, 2.638, 2.690, 2.724, 2.773],
       0.10: [1.645, 1.960, 2.128, 2.241, 2.326, 2.394, 2.450, 2.498, 2.539]}
for a, row in T5B.items():
    for kk, val in zip(range(2, 11), row):
        z_ = stats.norm.isf(a / (2 * (kk - 1)))
        if (kk, a) == (9, 0.05):
            # the one misprint: the table reads 2.724 where the quantile is 2.734
            assert abs(z_ - 2.734) < 0.0006 and val == 2.724
            page.show('Bonferroni-Dunn k=9 quantile', z_, 3)
            continue
        assert abs(z_ - val) < 0.0006, (kk, a, z_, val)
print("Demsar's Table 5 reproduced from the studentized range and the normal distribution")

# ---------------------------------------------------------------- MMLU: per-subject accuracies
r = evaldata.mmlu()
MODELS, SUBJ = r.models, r.subjects
K28, N = len(MODELS), len(SUBJ)
size = np.bincount(r.cluster, minlength=N)
corr = np.zeros((K28, N), dtype=np.int64)
for j in range(N):
    corr[:, j] = r.correct[:, r.cluster == j].sum(1)
acc = corr / size                      # k x N
macro = acc.mean(1)
micro = corr.sum(1) / size.sum()
page.show('subjects', N, 0, near='subjects')
page.show('questions', int(size.sum()), 0, near='questions')
page.show('smallest subject', int(size.min()), 0, near='runs from')
page.show('largest subject', int(size.max()), 0, near='runs from')
big = SUBJ[int(np.argmax(size))]
print('largest subject', big)
page.show('largest subject share of questions', Fraction(int(size.max()), int(size.sum())), 3)

SHORT = {
    'mistralai_mixtral-8x7b-32kseqlen': 'Mixtral 8x7B', 'google_gemini-1.0-pro-001': 'Gemini 1.0 Pro',
    'meta_llama-2-70b': 'Llama 2 70B', 'openai_gpt-3.5-turbo-0613': 'GPT-3.5 Turbo',
    'anthropic_claude-instant-1.2': 'Claude Instant 1.2', 'google_text-bison@001': 'text-bison',
    'qwen_qwen1.5-14b': 'Qwen1.5 14B', 'openai_gpt-4-1106-preview': 'GPT-4 1106-preview', 'meta_llama-3-70b': 'Llama 3 70B',
}
SEL = ['mistralai_mixtral-8x7b-32kseqlen', 'google_gemini-1.0-pro-001', 'meta_llama-2-70b',
       'openai_gpt-3.5-turbo-0613', 'anthropic_claude-instant-1.2', 'google_text-bison@001', 'qwen_qwen1.5-14b']
idx = [MODELS.index(m) for m in SEL]
A7 = acc[idx]
k7 = len(SEL)
rk7 = ranks_best_first(A7)
R7, chi_u7, chi_c7 = friedman(rk7)
sc = stats.friedmanchisquare(*A7)
assert abs(sc.statistic - chi_c7) < 1e-9, (sc.statistic, chi_c7)
F7 = iman_davenport(chi_c7, k7, N)
Fa, ssb = anova_on_ranks(rk7)
assert abs(Fa - F7) < 1e-9 and abs(ssb) < 1e-9
ties7 = sum(len(set(A7[:, j])) < k7 for j in range(N))
print('seven models')
for i in np.argsort(R7):
    m = SEL[i]
    page.show(f'R {m}', R7[i], 2)
    page.show(f'macro {m}', macro[idx[i]], 3)
    page.show(f'micro {m}', micro[idx[i]], 3)
    page.show(f'firsts {m}', int(np.sum(rk7[i] == 1)), 0)
best_alone = [int(np.sum(rk7[i] == 1)) for i in range(k7)]
best_tied = [int(np.sum(A7[i] == A7.max(0))) for i in range(k7)]
tie_first = int(np.sum([np.sum(A7[:, j] == A7[:, j].max()) > 1 for j in range(N)]))
assert sum(best_alone) + tie_first == N
print('best alone', best_alone, sum(best_alone), 'best or tied', best_tied, sum(best_tied))
page.show('sum best alone', sum(best_alone), 0, near='adds up to')
page.show('subjects with a tie for first', tie_first, 0, near='tie for first')
page.show('subjects with a tie among the seven', ties7, 0, near='tie')
page.show('chi2 uncorrected', chi_u7, 2)
page.show('chi2 corrected', chi_c7, 2)
assert stats.chi2.sf(chi_c7, k7 - 1) < 1e-4
page.show('chi2 6 df 5% point', stats.chi2.isf(0.05, k7 - 1), 2)
page.show('F', F7, 2)
page.show('F df2', (k7 - 1) * (N - 1), 0, near='degrees of freedom')
assert stats.f.sf(F7, k7 - 1, (k7 - 1) * (N - 1)) < 1e-4
# permutation p-value (shuffle within subjects), 30 seeds x 10,000
Bp = 10000
pp = []
den7 = float(np.sum((rk7 - (k7 + 1) / 2) ** 2))          # unchanged by permutations within subjects
for s in SEEDS:
    rng = np.random.default_rng(7_510_000 + s)
    idx_ = rng.random((Bp, N, k7)).argsort(axis=2)
    P_ = np.take_along_axis(np.broadcast_to(rk7.T, (Bp, N, k7)), idx_, axis=2)
    T_ = P_.sum(1)
    Q_ = (k7 - 1) * np.sum((T_ - N * (k7 + 1) / 2) ** 2, axis=1) / den7
    ge = int(np.sum(Q_ >= chi_c7 - 1e-9))
    pp.append(Fraction(ge + 1, Bp + 1))
print('permutations at least as large, per seed:', sorted(int(x * (Bp + 1)) - 1 for x in pp))
assert all(x == Fraction(1, Bp + 1) for x in pp)       # no permutation reached the observed statistic
page.show('permutations per run', Bp, 0, near='random within-subject')
page.show('Monte Carlo p denominator', Bp + 1, 0, near='Monte Carlo p-value')

# Nemenyi for the seven
q05 = q_nemenyi(k7, 0.05)
q10 = q_nemenyi(k7, 0.10)
cd05, cd10 = cd(k7, N, q05), cd(k7, N, q10)
se_r = math.sqrt(k7 * (k7 + 1) / (6 * N))
page.show('q05 k=7', q05, 3)
page.show('CD 0.05', cd05, 2)
page.show('CD 0.10', cd10, 2)
page.show('SE of a mean-rank difference', se_r, 3)
sig_pairs = [(SEL[a], SEL[b], R7[a] - R7[b]) for a in range(k7) for b in range(k7)
             if R7[b] - R7[a] >= cd05 and a != b]
print('Nemenyi significant at 0.05:', [(SHORT[a], SHORT[b], round(d, 3)) for a, b, d in sig_pairs])
page.show('Nemenyi significant pairs at 0.05', len(sig_pairs), 0, near='Nemenyi')
spread7 = R7.max() - R7.min()
page.show('range of mean ranks', spread7, 2)
OUT['seven'] = {'names': [SHORT[m] for m in SEL], 'R': R7.tolist(), 'cd05': cd05, 'cd10': cd10, 'N': N}

# pairwise Wilcoxon signed-rank tests with Holm (Benavoli et al.'s recommendation), and sign tests
pairs = list(itertools.combinations(range(k7), 2))
pw = []
for a, b in pairs:
    d = A7[a] - A7[b]
    pw.append(stats.wilcoxon(A7[a], A7[b], zero_method='wilcox', correction=False, method='approx').pvalue)
order = np.argsort(pw)
m_tests = len(pairs)
holm_reject = [False] * m_tests
for step, t_ in enumerate(order):
    if pw[t_] <= 0.05 / (m_tests - step):
        holm_reject[t_] = True
    else:
        break
rej = [(SHORT[SEL[pairs[t_][0]]], SHORT[SEL[pairs[t_][1]]], round(pw[t_], 5)) for t_ in range(m_tests) if holm_reject[t_]]
print('Wilcoxon + Holm rejections:', rej)
page.show('pairs among seven', m_tests, 0, near='pairs')
page.show('Wilcoxon-Holm rejections', len(rej), 0, near='Holm')
page.show('smallest Wilcoxon p', min(pw), 6)
page.show('Holm threshold for the smallest', Fraction(5, 100 * m_tests), 4)
OUT['seven']['wilcoxon_p'] = {f'{SHORT[SEL[a]]}|{SHORT[SEL[b]]}': p for (a, b), p in zip(pairs, pw)}
OUT['seven']['holm'] = rej

# ---------------------------------------------------------------- averaging: macro, micro, wins
iT, iL3 = MODELS.index('openai_gpt-4-1106-preview'), MODELS.index('meta_llama-3-70b')
rk28 = ranks_best_first(acc)
R28, chi_u28, chi_c28 = friedman(rk28)
assert abs(stats.friedmanchisquare(*acc).statistic - chi_c28) < 1e-6
wT = int(np.sum(acc[iT] > acc[iL3]))
lT = int(np.sum(acc[iT] < acc[iL3]))
tT = N - wT - lT
page.show('GPT-4 1106-preview wins', wT, 0)
page.show('GPT-4 1106-preview losses', lT, 0)
page.show('ties T-L3', tT, 0, near='tied')
page.show('R28 GPT-4 1106-preview', R28[iT], 2)
page.show('R28 Llama 3 70B', R28[iL3], 2)
page.show('macro GPT-4 1106-preview', macro[iT], 4)
page.show('macro Llama 3 70B', macro[iL3], 4)
p_sign = stats.binomtest(wT, wT + lT, 0.5).pvalue
page.show('sign test p T vs L3', p_sign, 3)
pw_TL = stats.wilcoxon(acc[iT], acc[iL3], zero_method='wilcox', correction=False, method='approx').pvalue
page.show('Wilcoxon p T vs L3', pw_TL, 3)
z28 = (R28[iL3] - R28[iT]) / math.sqrt(K28 * (K28 + 1) / (6 * N))
page.show('mean-rank z in pool of 28', z28, 2)
# rank of each in the pool: how many other models sit between them, subject by subject
between = []
for j in range(N):
    lo_, hi_ = sorted([rk28[iT, j], rk28[iL3, j]])
    between.append(int(np.sum((rk28[:, j] > lo_) & (rk28[:, j] < hi_))))
# subjects where T beats L3 and where it loses: average rank gap
gap_w = np.mean([rk28[iL3, j] - rk28[iT, j] for j in range(N) if acc[iT, j] > acc[iL3, j]])
gap_l = np.mean([rk28[iT, j] - rk28[iL3, j] for j in range(N) if acc[iT, j] < acc[iL3, j]])
page.show('mean rank gap when GPT-4 1106-preview wins', gap_w, 2)
page.show('mean rank gap when it loses', gap_l, 2)
# the subjects where it loses: by how much in accuracy
dl = [acc[iL3, j] - acc[iT, j] for j in range(N) if acc[iT, j] < acc[iL3, j]]
dw = [acc[iT, j] - acc[iL3, j] for j in range(N) if acc[iT, j] > acc[iL3, j]]
page.show('median accuracy margin when T wins', float(np.median(dw)), 3)
page.show('median accuracy margin when T loses', float(np.median(dl)), 3)
# macro and micro orderings disagree
mm_dis = [(MODELS[a], MODELS[b]) for a in range(K28) for b in range(K28) if micro[a] > micro[b] and macro[a] < macro[b]]
page.show('pairs ordered differently by macro and micro', len(mm_dis), 0)
# Friedman over all 28
OUT['pool28'] = {'names': MODELS, 'R': R28.tolist(), 'macro': macro.tolist()}

# k = 2: Friedman's statistic is the square of the sign test's z
rk2 = ranks_best_first(acc[[iT, iL3]])
_, chi_u2, chi_c2 = friedman(rk2)
assert abs(chi_c2 - (wT - lT) ** 2 / (wT + lT)) < 1e-9
assert abs(chi_u2 - (wT - lT) ** 2 / N) < 1e-9
page.show('k=2 Friedman (corrected)', chi_c2, 2)
page.show('k=2 Friedman (uncorrected)', chi_u2, 2)

# ---------------------------------------------------------------- the pool decides: mean-rank z for a pair across pools
pa, pb = MODELS.index('mistralai_mixtral-8x7b-32kseqlen'), MODELS.index('google_text-bison@001')
others = [i for i in range(K28) if i not in (pa, pb)]


def behind(x, m):
    """Per subject: 1 if model m beats model x, 1/2 if tied, 0 if behind (the share of a rank m adds to x)."""
    return (acc[m] > acc[x]) + 0.5 * (acc[m] == acc[x])


# R_B - R_A in any pool = (h_AB + sum of h_m over the added models) / N, with
# h_m = sum over subjects of [behind(B, m) - behind(A, m)]: a model's rank is 1 plus the models ahead of it
h_ab = float(np.sum(behind(pb, pa) - behind(pa, pb)))
h = {m: float(np.sum(behind(pb, m) - behind(pa, m))) for m in others}
res_pool, pool_detail = {}, {}
for extra in [1, 2, 3, 5]:
    kk = extra + 2
    thr = q_nemenyi(kk, 0.05)
    zs = np.array([math.fsum([h_ab] + [h[m] for m in c]) / N / math.sqrt(kk * (kk + 1) / (6 * N))
                   for c in itertools.combinations(others, extra)])
    sig_ = int(np.sum(np.abs(zs) >= thr))
    res_pool[extra] = (len(zs), sig_, float(zs.min()), float(zs.max()))
    keep = zs if len(zs) <= 3000 else np.random.default_rng(7_550_000).choice(zs, 3000, replace=False)
    pool_detail[str(kk)] = {'z': keep.tolist(), 'threshold': thr}
    print('pool size', kk, 'pools', len(zs), 'Nemenyi significant', sig_, 'z range', zs.min(), zs.max())
# the shortcut agrees with ranking the pool directly, for a few pools
for c in [(others[0],), (others[3], others[7]), tuple(others[:5])]:
    ids = [pa, pb, *c]
    Rr = ranks_best_first(acc[ids]).mean(1)
    assert abs((Rr[1] - Rr[0]) - math.fsum([h_ab] + [h[m] for m in c]) / N) < 1e-12
OUT['pool_pair'] = {str(e): v for e, v in res_pool.items()}
OUT['pool_detail'] = pool_detail
wa = int(np.sum(acc[pa] > acc[pb]))
la = int(np.sum(acc[pa] < acc[pb]))
page.show('Mixtral wins over Bison', wa, 0)
page.show('Mixtral losses to Bison', la, 0)
page.show('Wilcoxon p Mixtral vs Bison', stats.wilcoxon(acc[pa], acc[pb], zero_method='wilcox', correction=False, method='approx').pvalue, 4)
for e in [1, 2, 3, 5]:
    tot, sg, zmin, zmax = res_pool[e]
    page.show(f'pools of {e + 2}', tot, 0)
    page.show(f'Nemenyi significant in pools of {e + 2}', sg, 0)
    page.show(f'z min pools of {e + 2}', zmin, 2)
    page.show(f'z max pools of {e + 2}', zmax, 2)
# in the seven and in the 28
z7 = (R7[SEL.index('google_text-bison@001')] - R7[SEL.index('mistralai_mixtral-8x7b-32kseqlen')]) / se_r
assert z7 < q05
page.show('z Mixtral vs Bison in seven', z7, 4, near='hair below')
page.show('Nemenyi threshold k=7, four places', q05, 4, near='hair below')
page.show('z Mixtral vs Bison in 28', (R28[pb] - R28[pa]) / math.sqrt(K28 * (K28 + 1) / (6 * N)), 2)

# ---------------------------------------------------------------- the sizes of the chi-squared and F approximations
def exact_null(k, N):
    """Exact null distribution of the uncorrected Friedman statistic by enumeration (no ties)."""
    perms = np.array(list(itertools.permutations(range(1, k + 1))), float)
    # distribution of the rank-sum vector: convolve block by block
    dist = {tuple([0] * k): Fraction(1)}
    for _ in range(N):
        new = {}
        for s_, pr in dist.items():
            for p_ in perms:
                key = tuple(int(a + b) for a, b in zip(s_, p_))
                new[key] = new.get(key, 0) + pr / len(perms)
        dist = new
    out = {}
    for s_, pr in dist.items():
        T = np.array(s_, float)
        chi = 12 / (N * k * (k + 1)) * float(np.sum((T - N * (k + 1) / 2) ** 2))
        key = round(chi, 9)
        out[key] = out.get(key, 0) + pr
    return out


for (kk, NN) in [(3, 5), (3, 10), (4, 5)]:
    dist = exact_null(kk, NN)
    c_chi = stats.chi2.isf(0.05, kk - 1)
    size_chi = sum(p_ for x, p_ in dist.items() if x >= c_chi - 1e-12)
    c_F = stats.f.isf(0.05, kk - 1, (kk - 1) * (NN - 1))
    size_F = sum(p_ for x, p_ in dist.items() if NN * (kk - 1) - x > 1e-12 and iman_davenport(x, kk, NN) >= c_F - 1e-12)
    size_F += sum(p_ for x, p_ in dist.items() if abs(NN * (kk - 1) - x) <= 1e-12)   # perfect agreement: F infinite
    print(f'exact sizes k={kk} N={NN}: chi2 {float(size_chi):.4f}  F {float(size_F):.4f}')
    page.show(f'exact size chi2 k={kk} N={NN}', size_chi, 4)
    page.show(f'exact size F k={kk} N={NN}', size_F, 4)
    OUT[f'exact_{kk}_{NN}'] = [float(size_chi), float(size_F)]

# Monte Carlo at Demsar's k = 4, N = 14 and at the running example's k = 7, N = 57
for (kk, NN, seed0) in [(4, 14, 7_520_000), (7, 57, 7_525_000)]:
    c_chi = stats.chi2.isf(0.05, kk - 1)
    c_F = stats.f.isf(0.05, kk - 1, (kk - 1) * (NN - 1))
    sc_, sf_ = [], []
    for s in SEEDS:
        rng = np.random.default_rng(seed0 + s)
        X = rng.random((20000, NN, kk)).argsort(axis=2).argsort(axis=2) + 1.0   # random rankings
        R = X.mean(1)
        chi = 12 * NN / (kk * (kk + 1)) * np.sum((R - (kk + 1) / 2) ** 2, axis=1)
        sc_.append(Fraction(int(np.sum(chi >= c_chi)), 20000))
        with np.errstate(divide='ignore'):
            Fv = np.where(NN * (kk - 1) - chi > 1e-12, (NN - 1) * chi / (NN * (kk - 1) - chi), np.inf)
        sf_.append(Fraction(int(np.sum(Fv >= c_F)), 20000))
    for nm, v in [('chi2', sc_), ('F', sf_)]:
        m_, lo, hi = med_iqr([float(x) for x in v])
        page.show(f'MC size {nm} k={kk} N={NN}', m_, 4)
        if kk == 7:
            page.show(f'MC size {nm} k={kk} N={NN} q1', lo, 4)
            page.show(f'MC size {nm} k={kk} N={NN} q3', hi, 4)

# Nemenyi's family-wise error under the null, k = 7, N = 57 and k = 4, N = 14
for (kk, NN) in [(7, 57), (4, 14)]:
    c_ = cd(kk, NN, q_nemenyi(kk, 0.05))
    fw = []
    for s in SEEDS:
        rng = np.random.default_rng(7_530_000 + 100 * kk + s)
        X = rng.random((20000, NN, kk)).argsort(axis=2).argsort(axis=2) + 1.0
        R = X.mean(1)
        rngR = R.max(1) - R.min(1)
        fw.append(Fraction(int(np.sum(rngR >= c_ - 1e-12)), 20000))
    m_, lo, hi = med_iqr([float(x) for x in fw])
    page.show(f'Nemenyi FWER k={kk} N={NN}', m_, 4)
    page.show(f'Nemenyi FWER k={kk} N={NN} q1', lo, 4)
    page.show(f'Nemenyi FWER k={kk} N={NN} q3', hi, 4)

# ---------------------------------------------------------------- Benavoli et al.'s Example 2 by simulation
pow_sign, pow_mr, pow_sign_n, cross = [], [], [], []
for s in SEEDS:
    rng = np.random.default_rng(7_540_000 + s)
    reps = 10000
    X = rng.normal(size=(reps, 20, 5)) + np.array([0, 1.5, 5, 6, 7])
    wins_b = np.sum(X[:, :, 1] > X[:, :, 0], axis=1)
    # exact two-sided sign test at 0.05: reject when wins <= 5 or >= 15 (P = 0.0414)
    pow_sign.append(Fraction(int(np.sum((wins_b >= 15) | (wins_b <= 5))), reps))
    zsign = np.abs(2 * wins_b - 20) / math.sqrt(20)
    pow_sign_n.append(Fraction(int(np.sum(zsign >= 1.959963984540054)), reps))
    rr = (-X).argsort(axis=2).argsort(axis=2) + 1.0
    R = rr.mean(1)
    zmr = np.abs(R[:, 0] - R[:, 1]) / math.sqrt(5 * 6 / (6 * 20))
    pow_mr.append(Fraction(int(np.sum(zmr >= 1.959963984540054)), reps))
    lo_ab, hi_ab = np.minimum(X[:, :, 0], X[:, :, 1]), np.maximum(X[:, :, 0], X[:, :, 1])
    between = ((X[:, :, 2:] > lo_ab[:, :, None]) & (X[:, :, 2:] < hi_ab[:, :, None])).any(axis=(1, 2))
    cross.append(Fraction(int(np.sum(between)), reps))
assert stats.binom.cdf(5, 20, 0.5) * 2 < 0.05 < stats.binom.cdf(6, 20, 0.5) * 2
m_, lo, hi = med_iqr([float(x) for x in cross])
page.show('Benavoli Ex2 share of tables with a crossing', 100 * m_, 0, near='of the simulated tables')
pB = stats.norm.cdf(1.5 / math.sqrt(2))                       # P(B beats A) on one task
page.show('P(B beats A) per task', pB, 3, near='per task')
page.show('closed-form sign power', stats.binom.sf(14, 20, pB) + stats.binom.cdf(5, 20, pB), 3, near='closed form')
page.show('closed-form mean-rank power without crossings', pB ** 20 + (1 - pB) ** 20, 3, near='closed form')
page.show('CD for k=5, N=20 at z=1.96', 1.959963984540054 * math.sqrt(30 / 120), 2, near='closed form')
page.show('weakest strong system below B per task', stats.norm.cdf(-3.5 / math.sqrt(2)), 4, near='per task')
for nm, v in [('sign exact', pow_sign), ('sign normal', pow_sign_n), ('mean ranks', pow_mr)]:
    m_, lo, hi = med_iqr([float(x) for x in v])
    print(f'  Benavoli Ex2 power {nm}: median {m_:.4f} IQR {lo:.4f}-{hi:.4f}')
    if nm != 'sign normal':
        page.show(f'Benavoli Ex2 power {nm}', m_, 3, near='finds')

# ---------------------------------------------------------------- Cranfield: twelve runs, 225 queries
APFILE = HERE / 'data' / 'cranfield-twelve-runs-ap.json'
if not APFILE.exists():
    APFILE.write_text(json.dumps(cranfield_ap()))
_cr = json.loads(APFILE.read_text())
names = _cr['runs']
APm = np.array(_cr['ap'])
kc, Nc = APm.shape
page.show('Cranfield queries', Nc, 0, near='queries')
page.show('Cranfield runs', kc, 0, near='runs')
rkc = ranks_best_first(APm)
Rc, chi_uc, chi_cc = friedman(rkc)
assert abs(stats.friedmanchisquare(*APm).statistic - chi_cc) < 1e-6
tied_q = sum(len(set(APm[:, j])) < kc for j in range(Nc))
all_tied = sum(len(set(APm[:, j])) == 1 for j in range(Nc))
page.show('Cranfield queries with ties', tied_q, 0, near='tie')
groups = [v for j in range(Nc) for v, c in zip(*np.unique(APm[:, j], return_counts=True)) if c > 1]
page.show('tied groups', len(groups), 0, near='groups of tied runs')
page.show('tied groups at AP 1', sum(v == 1 for v in groups), 0, near='groups of tied runs')
page.show('tied groups at AP 0', sum(v == 0 for v in groups), 0, near='groups of tied runs')
page.show('Cranfield chi2 uncorrected', chi_uc, 1)
page.show('Cranfield chi2 corrected', chi_cc, 1)
Fc = iman_davenport(chi_cc, kc, Nc)
page.show('Cranfield F', Fc, 1)
qc = q_nemenyi(kc, 0.05)
cdc = cd(kc, Nc, qc)
page.show('q05 k=12', qc, 3)
page.show('Cranfield CD', cdc, 2)
mapc = APm.mean(1)
print('Cranfield runs by mean rank')
for i in np.argsort(Rc):
    page.show(f'Cranfield R {names[i]}', Rc[i], 2)
    page.show(f'Cranfield MAP {names[i]}', mapc[i], 3)
dis_c = [(names[a], names[b]) for a in range(kc) for b in range(kc) if mapc[a] > mapc[b] and Rc[a] > Rc[b]]
print('MAP and mean rank disagree:', dis_c)
page.show('Cranfield MAP-rank disagreements', len(dis_c), 0)
ib, ik = names.index('BM25'), names.index('BM25 k1=3')
d_bk = Rc[ib] - Rc[ik]
page.show('BM25 minus BM25 k1=3 mean rank', abs(d_bk), 2)
pw_bk = stats.wilcoxon(APm[ik], APm[ib], zero_method='wilcox', correction=False, method='approx').pvalue
page.show('Wilcoxon p BM25 k1=3 vs BM25', pw_bk, 4)
OUT['cranfield'] = {'names': names, 'R': Rc.tolist(), 'map': mapc.tolist(), 'cd': cdc}

page.show('binomial SE with 100 questions', math.sqrt(0.7 * 0.3 / 100), 3, near='binomial standard error')
page.show('Cranfield pairs', kc * (kc - 1) // 2, 0, near='simultaneous comparisons')
page.show('q05 k=4', q_nemenyi(4, 0.05), 3, section='Worked problems')
page.show('q10 k=4', q_nemenyi(4, 0.10), 3, section='Worked problems')

# ---------------------------------------------------------------- worked problems
print('worked problems')
# Problem 1: Demsar (2006), Table 6 ranks
T6 = np.array([
    [4, 3, 2, 1], [1, 2, 3, 4], [4, 1, 2, 3], [4, 1, 3, 2], [4, 2, 3, 1], [1, 2.5, 4, 2.5], [3, 2, 4, 1],
    [2.5, 2.5, 4, 1], [4, 3, 2, 1], [2.5, 2.5, 2.5, 2.5], [4, 2.5, 1, 2.5], [3, 2, 4, 1], [4, 1, 2, 3],
    [3, 1, 4, 2]]).T
Rd, chi_ud, chi_cd = friedman(T6)
for x, v in zip(['C4.5', 'C4.5+m', 'C4.5+cf', 'C4.5+m+cf'], Rd):
    page.show(f'Demsar R {x}', v, 3, section='Worked problems')
page.show('Demsar chi2', chi_ud, 2, section='Worked problems')
page.show('Demsar F', iman_davenport(chi_ud, 4, 14), 2, section='Worked problems')
page.show('Demsar chi2 corrected', chi_cd, 2, section='Worked problems')
page.show('Demsar F corrected', iman_davenport(chi_cd, 4, 14), 2, section='Worked problems')
page.show('Demsar F crit', stats.f.isf(0.05, 3, 39), 2, section='Worked problems')
page.show('Demsar p F', stats.f.sf(iman_davenport(chi_ud, 4, 14), 3, 39), 3, section='Worked problems')
page.show('Demsar CD 0.05', cd(4, 14, q_nemenyi(4, 0.05)), 2, section='Worked problems')
page.show('Demsar CD 0.10', cd(4, 14, q_nemenyi(4, 0.10)), 2, section='Worked problems')
page.show('Demsar SE', math.sqrt(4 * 5 / (6 * 14)), 3, section='Worked problems')
page.show('Demsar p from rounded z 0.512', 2 * stats.norm.sf(0.512), 3, near='rounded value')
page.show('unrounded z for C4.5+cf', (Rd[0] - Rd[2]) / math.sqrt(4 * 5 / (6 * 14)), 4, near='unrounded')
zz = [(Rd[0] - Rd[i]) / math.sqrt(4 * 5 / (6 * 14)) for i in (3, 1, 2)]
for i, z_ in zip((3, 1, 2), zz):
    page.show(f'Demsar z {i}', z_, 3, section='Worked problems')
    page.show(f'Demsar p {i}', 2 * stats.norm.sf(z_), 3, section='Worked problems')
# Problem 2: Benavoli et al. Example 1 (rank 1 = best here)
B1 = np.array([[50] * 10 + [80] * 10, [80] * 10 + [50] * 10, [55] * 10 + [45] * 10, [60] * 10 + [85] * 10,
               [65] * 10 + [90] * 10], float)
rb = ranks_best_first(B1)
Rb, chib, _ = friedman(rb)
for nm, v in zip('ABCDE', Rb):
    page.show(f'Benavoli R {nm}', v, 1, section='Worked problems')
page.show('Benavoli chi2', chib, 0, section='Worked problems')
page.show('Benavoli p', stats.chi2.sf(chib, 4), 10, section='Worked problems')
zstar = stats.norm.isf(0.05 / (5 * 4))
page.show('Benavoli z*', zstar, 3, section='Worked problems')
page.show('Benavoli CD', zstar * math.sqrt(5 * 6 / (6 * 20)), 2, section='Worked problems')
assert abs(Rb[0] - Rb[1]) == 1.5
# Problem 3: a tie correction by hand, three systems on four tasks
P3 = np.array([[0.9, 0.8, 0.7, 0.6], [0.9, 0.7, 0.8, 0.5], [0.5, 0.6, 0.6, 0.4]])
r3 = ranks_best_first(P3)
R3, chu3, chc3 = friedman(r3)
print(r3)
for i, v in enumerate(R3):
    page.show(f'P3 R {i}', v, 3, section='Worked problems')
page.show('P3 chi2 uncorrected', chu3, 3, section='Worked problems')
page.show('P3 chi2 corrected', chc3, 3, section='Worked problems')
page.show('P3 denominator', float(np.sum((r3 - 2) ** 2)), 2, section='Worked problems')

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'comparing-systems-across-tasks.json').write_text(json.dumps(OUT, default=float))
page.done()
