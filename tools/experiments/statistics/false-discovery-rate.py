"""Numbers for the library article false-discovery-rate (Multiple Testing unit).

System Python (NumPy, SciPy for the hypergeometric tail and sparse matrices, pandas through
../applied-statistics/statdata.py, NLTK for the Reuters corpus). About 2 minutes (most of it the
Reuters text processing and the 6,000 permutations).

Part 1  exact small cases: Benjamini and Hochberg's (1995) fifteen p-values (BH, BY, Bonferroni, Holm,
        Hochberg; BH-adjusted p-values); the six pairwise p-values of the NHANES age groups (the worked
        sample of the course page one-way-anova, recomputed from ../applied-statistics/data/one-way-anova.json);
        the two-hypothesis construction whose BH false discovery rate is 1.5 alpha, in exact arithmetic;
        two independent uniform nulls (Simes, exactly alpha).
Part 2  simulations with known truth (30 seeds x 2,000 replications; 40,000 for the construction):
        m = 100 one-sided z tests, false nulls with mean 3, pi_0 in {1, 0.9, 0.5}: independent (seeds
        100 + 10,000 pi_0 + s) and equicorrelated with rho = 0.5 (seeds 200 + 10,000 pi_0 + s); BH and Holm; the
        two-hypothesis construction simulated (40,000 draws per seed, seeds 300 + s).
Part 3  all pairwise comparisons of eight NHANES groups of 20 adults (four groups drawn from adults aged
        18-29, four from adults aged 45-59, without replacement), Welch t tests, 28 pairs, 12 true nulls;
        30 seeds x 1,000 samples (seeds 400 + s): FDR, FWER and discoveries of BH, BY, Holm.
Part 4  Reuters-21578 (ModApte training stories, NLTK, the analysis of ../reuters/reuters_nb.py): one-sided
        Fisher exact test of each term against the category grain; rejections by method; filtering by
        document frequency; 30 seeds x 200 label permutations (seeds 500 + s); replication on the test
        stories. Writes data/false-discovery-rate.json for tools/figures/false-discovery-rate.py.

Run from the repository root: python tools/experiments/statistics/false-discovery-rate.py
NLTK_DATA_DIR defaults to <system temp>/nltk_data (where reuters.zip lives).
"""
import json
import math
import os
import sys
import tempfile
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.stats import hypergeom, norm
from scipy.stats import t as tdist

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

T0 = time.time()
SLUG = 'false-discovery-rate'
page = Page(SLUG, allow_missing='--draft' in sys.argv)
ALPHA = Fraction(1, 20)
OUT = {}


def show(label, value, places, **kw):
    page.show(label, value, places, **kw)


# ---------------------------------------------------------------- procedures (exact on Fractions or floats)

def bh_count(p, level):
    """Number rejected by the step-up procedure with constants i * level / m."""
    m = len(p)
    s = sorted(p)
    k = 0
    for i in range(1, m + 1):
        if s[i - 1] <= i * level / m:
            k = i
    return k


def holm_count(p, level):
    m = len(p)
    s = sorted(p)
    k = 0
    for i in range(1, m + 1):
        if s[i - 1] <= level / (m - i + 1):
            k = i
        else:
            break
    return k


def hochberg_count(p, level):
    m = len(p)
    s = sorted(p)
    k = 0
    for i in range(1, m + 1):
        if s[i - 1] <= level / (m - i + 1):
            k = i
    return k


def bh_adjusted(p):
    """BH-adjusted p-values: min over j >= i of min(1, m p_(j) / j), returned in the input order."""
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    adj = [None] * m
    running = Fraction(1) if isinstance(p[0], Fraction) else 1.0
    for rank in range(m, 0, -1):
        i = order[rank - 1]
        running = min(running, min(1, m * p[i] / rank))
        adj[i] = running
    return adj


def harmonic(m):
    return sum(Fraction(1, j) for j in range(1, m + 1))


# ======================================================================== Part 1: exact small cases
print('=== Part 1: exact small cases ===')
BH15 = [Fraction(x) for x in ['0.0001', '0.0004', '0.0019', '0.0095', '0.0201', '0.0278', '0.0298', '0.0344',
                              '0.0459', '0.3240', '0.4262', '0.5719', '0.6528', '0.7590', '1.000']]
m = 15
k_bh = bh_count(BH15, ALPHA)
k_by = bh_count(BH15, ALPHA / harmonic(m))
k_holm = holm_count(BH15, ALPHA)
k_hoch = hochberg_count(BH15, ALPHA)
k_bonf = sum(1 for x in BH15 if x <= ALPHA / m)
print('15 p-values: BH', k_bh, 'BY', k_by, 'Holm', k_holm, 'Hochberg', k_hoch, 'Bonferroni', k_bonf)
assert (k_bh, k_by, k_holm, k_hoch, k_bonf) == (4, 3, 3, 3, 3)
H15 = harmonic(15)
show('H_15', H15, 3, near='L_{15}')
show('BH threshold rank 4', 4 * ALPHA / 15, 4, near='p_{(4)}')
show('BY threshold rank 3', 3 * ALPHA / 15 / H15, 5, near='Benjamini–Yekutieli')
show('BY threshold rank 4', 4 * ALPHA / 15 / H15, 5, near='Benjamini–Yekutieli')
show('BH threshold rank 5', 5 * ALPHA / 15, 4, section='Worked problems')
show('BH threshold rank 9', 9 * ALPHA / 15, 3, section='Worked problems')
adj15 = bh_adjusted(BH15)
for r in range(9):
    print('  adj', r + 1, float(adj15[r]))
show('BH adj p(4)', adj15[3], 4, section='Worked problems')
show('BH adj p(5)', adj15[4], 4, section='Worked problems')
show('BH adj p(9)', adj15[8], 4, section='Worked problems')
show('BH adj p(1)', adj15[0], 4, section='Worked problems')
show('BH adj p(3)', adj15[2], 4, section='Worked problems')
show('Holm threshold rank 4', ALPHA / 12, 5, section='Worked problems')
# BH at 0.10 on the fifteen
k_bh10 = bh_count(BH15, Fraction(1, 10))
print('BH at 0.10 rejects', k_bh10)
assert k_bh10 == 9

# --- the six pairwise comparisons of the course's age groups
W = json.load(open(HERE.parent / 'applied-statistics' / 'data' / 'one-way-anova.json', encoding='utf-8'))
S = [np.array(x) for x in W['worked']]
ssw = math.fsum(float(((g - g.mean()) ** 2).sum()) for g in S)
sw2 = ssw / 36
se = math.sqrt(sw2 * 0.2)
pairs = [(3, 0), (3, 1), (3, 2), (2, 0), (2, 1), (1, 0)]
NAMES = ['18–29', '30–44', '45–59', '60+']
p6 = []
for a, b in pairs:
    tt = (S[a].mean() - S[b].mean()) / se
    p6.append(2 * (1 - sd.t_cdf(abs(tt), 36)))
print('six p-values', [round(x, 4) for x in p6])
show('six p (1)', p6[0], 4, near='60+ vs 18–29')
show('six p (3)', p6[2], 4, near='60+ vs 45–59')
k6_bh = bh_count(p6, 0.05)
k6_holm = holm_count(p6, 0.05)
assert (k6_bh, k6_holm) == (3, 2)
adj6 = bh_adjusted(p6)
print('BH-adjusted six', [round(x, 4) for x in adj6])
show('six BH adj (1)', adj6[0], 4, section='Worked problems')
show('six BH adj (2)', adj6[1], 4, section='Worked problems')
show('six BH adj (3)', adj6[2], 4, section='Worked problems')
show('six BH adj (4)', adj6[3], 4, section='Worked problems')
show('six BH thr 3', 3 * ALPHA / 6, 3, section='Worked problems')
show('six BH thr 4', 4 * ALPHA / 6, 4, section='Worked problems')

# --- two hypotheses: the construction (p1 = U; p2 = 1 - U if U <= a or U >= 1 - a, else U), a = alpha / 2
a = ALPHA / 2
# BH rejects something iff min <= a or max <= 2a. Lengths of U-sets, exactly:
reject_len = a + a + a       # U in [0, a]; U in [1 - a, 1]; U in (a, 2a]
assert reject_len == Fraction(3, 2) * ALPHA
show('construction FDR', reject_len, 3, near='1.5')
# independent uniform pair, both null: P(min <= a) + P(a < both <= 2a)
indep = 1 - (1 - a) ** 2 + a ** 2
assert indep == ALPHA
print('construction', reject_len, 'independent', indep)
OUT['part1'] = dict(p6=p6, adj6=[float(x) for x in adj6])

# ======================================================================== Part 2: simulations with known truth
print('\n=== Part 2: simulations with known truth ===')
M = 100
REPS = 2000
SEEDS = range(30)


def fdr_and_counts(P, false_mask, level, proc):
    """For a reps x m array of p-values, the exact mean FDP (Fraction), share with V >= 1, mean R."""
    reps, m = P.shape
    Ps = np.sort(P, axis=1)
    idx = np.arange(1, m + 1)
    if proc == 'bh':
        ok = Ps <= idx * level / m
        R = np.where(ok.any(axis=1), m - np.argmax(ok[:, ::-1], axis=1), 0)
    elif proc == 'holm':
        ok = Ps <= level / (m - idx + 1)
        R = np.where(ok.all(axis=1), m, np.argmin(ok, axis=1))
    thr = np.where(R > 0, Ps[np.arange(reps), np.maximum(R - 1, 0)], -1.0)
    rej = P <= thr[:, None]
    assert (rej.sum(axis=1) == R).all()
    V = (rej & ~false_mask[None, :]).sum(axis=1)
    cnt = Counter(zip(V.tolist(), R.tolist()))
    fdr = sum((Fraction(v, r) * c for (v, r), c in cnt.items() if r > 0), Fraction(0)) / reps
    return fdr, Fraction(int((V > 0).sum()), reps), Fraction(int(R.sum()), reps)


def run_setting(pi0, rho, seed_base, mu=3.0):
    m0 = round(pi0 * M)
    false_mask = np.zeros(M, bool)
    false_mask[m0:] = True
    rows = {'bh': [], 'holm': []}
    for s in SEEDS:
        rng = np.random.default_rng(seed_base + s)
        Z = rng.standard_normal((REPS, M))
        if rho > 0:
            Z = math.sqrt(1 - rho) * Z + math.sqrt(rho) * rng.standard_normal((REPS, 1))
        Z = Z + mu * false_mask[None, :]
        P = norm.sf(Z)
        for proc in rows:
            rows[proc].append(fdr_and_counts(P, false_mask, 0.05, proc))
    res = {}
    for proc, rr in rows.items():
        res[proc] = [sd.median_iqr([sd.Share(x[j]) for x in rr]) for j in range(3)]
    return res


SIM = {}
for rho, base in ((0.0, 100), (0.5, 200)):
    for pi0 in (1.0, 0.9, 0.5):
        r = run_setting(pi0, rho, base + int(pi0 * 10) * 1000)
        SIM[(rho, pi0)] = r
        for proc in ('bh', 'holm'):
            (f, q1, q3), (fw, _, _), (rr, _, _) = r[proc]
            print(f'rho {rho} pi0 {pi0} {proc}: FDR {float(f):.4f} ({float(q1):.4f}-{float(q3):.4f}) '
                  f'FWER {float(fw):.4f} mean R {float(rr):.2f}')
print(f'  ({time.time() - T0:.0f} s)')

# the two-hypothesis construction, simulated
cons = []
for s in SEEDS:
    rng = np.random.default_rng(300 + s)
    U = rng.random(20 * REPS)
    aa = 0.025
    p2 = np.where((U <= aa) | (U >= 1 - aa), 1 - U, U)
    P = np.column_stack([U, p2])
    f, fw, _ = fdr_and_counts(P, np.zeros(2, bool), 0.05, 'bh')
    cons.append(sd.Share(f))
cmed, cq1, cq3 = sd.median_iqr(cons)
print('construction simulated FDR', float(cmed), float(cq1), float(cq3))
OUT['sim'] = {f'{k[0]}_{k[1]}': {p: [[float(x) for x in t] for t in v] for p, v in r.items()} for k, r in SIM.items()}

# ======================================================================== Part 3: NHANES pairwise comparisons
print('\n=== Part 3: all pairwise comparisons of eight NHANES groups ===')
sbp, age = sd.nhanes_sbp()
young = sbp[(age >= 18) & (age <= 29)]
mid = sbp[(age >= 45) & (age <= 59)]
print('population sizes', len(young), len(mid), 'means', young.mean(), mid.mean())
show('pop mean young', young.mean(), 2, near='18 to 29')
show('pop mean mid', mid.mean(), 2, near='45 to 59')
NG, NPER, PREPS = 8, 20, 1000
PAIRS8 = [(i, j) for i in range(NG) for j in range(i + 1, NG)]
cluster = np.array([0, 0, 0, 0, 1, 1, 1, 1])
false8 = np.array([cluster[i] != cluster[j] for i, j in PAIRS8])
assert false8.sum() == 16 and (~false8).sum() == 12


def welch_p(x, y):
    """Two-sided Welch p-values along the last axis (x, y: reps x n)."""
    mx, my = x.mean(axis=1), y.mean(axis=1)
    vx, vy = x.var(axis=1, ddof=1) / x.shape[1], y.var(axis=1, ddof=1) / y.shape[1]
    t = (mx - my) / np.sqrt(vx + vy)
    df = (vx + vy) ** 2 / (vx ** 2 / (x.shape[1] - 1) + vy ** 2 / (y.shape[1] - 1))
    return 2 * tdist.sf(np.abs(t), df)


def by_count_rows(P, level):
    m = P.shape[1]
    return fdr_and_counts(P, false8, level / float(harmonic(m)), 'bh')


rows8 = {'bh': [], 'by': [], 'holm': [], 'none': []}
for s in SEEDS:
    rng = np.random.default_rng(400 + s)
    G = np.empty((PREPS, NG, NPER))
    for r_ in range(PREPS):
        iy = rng.choice(len(young), 4 * NPER, replace=False)
        im = rng.choice(len(mid), 4 * NPER, replace=False)
        G[r_, :4] = young[iy].reshape(4, NPER)
        G[r_, 4:] = mid[im].reshape(4, NPER)
    P = np.column_stack([welch_p(G[:, i], G[:, j]) for i, j in PAIRS8])
    rows8['bh'].append(fdr_and_counts(P, false8, 0.05, 'bh'))
    rows8['by'].append(by_count_rows(P, 0.05))
    rows8['holm'].append(fdr_and_counts(P, false8, 0.05, 'holm'))
    rej = P <= 0.05
    V = (rej & ~false8).sum(axis=1)
    R = rej.sum(axis=1)
    cnt = Counter(zip(V.tolist(), R.tolist()))
    fdr = sum((Fraction(v, r) * c for (v, r), c in cnt.items() if r > 0), Fraction(0)) / PREPS
    rows8['none'].append((fdr, Fraction(int((V > 0).sum()), PREPS), Fraction(int(R.sum()), PREPS)))
NH = {}
for proc, rr in rows8.items():
    NH[proc] = [sd.median_iqr([sd.Share(x[j]) for x in rr]) for j in range(3)]
    (f, q1, q3), (fw, w1, w3), (rr_, r1, r3) = NH[proc]
    print(f'{proc}: FDR {float(f):.4f} ({float(q1):.4f}-{float(q3):.4f}) FWER {float(fw):.4f} '
          f'({float(w1):.4f}-{float(w3):.4f}) mean R {float(rr_):.2f} ({float(r1):.2f}-{float(r3):.2f})')
print(f'  ({time.time() - T0:.0f} s)')
OUT['nhanes8'] = {p: [[float(x) for x in t] for t in v] for p, v in NH.items()}

# ======================================================================== Part 4: Reuters term-class tests
print('\n=== Part 4: Reuters ===')
os.environ.setdefault('NLTK_DATA_DIR', str(Path(tempfile.gettempdir()) / 'nltk_data'))
sys.path.insert(0, str(HERE.parent / 'reuters'))
import reuters_nb as rn  # noqa: E402

CLS = 'grain'


def doc_term(ids, vocab_index):
    rows, cols = [], []
    for r_, f in enumerate(ids):
        for t in set(rn.tokens[f]):
            j = vocab_index.get(t)
            if j is not None:
                rows.append(r_)
                cols.append(j)
    return sparse.csr_matrix((np.ones(len(rows), np.int32), (rows, cols)), shape=(len(ids), len(vocab_index)))


train = rn.train_ids
test = rn.test_ids
vocab = sorted({t for f in train for t in rn.tokens[f]})
vidx = {t: j for j, t in enumerate(vocab)}
Xtr = doc_term(train, vidx)
ytr = np.array([CLS in rn.labels[f] for f in train], np.int32)
N, Nc = Xtr.shape[0], int(ytr.sum())
df = np.asarray(Xtr.sum(axis=0)).ravel()
n11 = Xtr.T @ ytr
mterms = len(vocab)
print('training stories', N, 'grain', Nc, 'terms', mterms)
show('N train', N, 0, near='training stories')
show('Nc grain', Nc, 0, near='grain')
show('m terms', mterms, 0, near='terms')


def fisher_upper(n11_, df_, N_=N, Nc_=Nc):
    """One-sided Fisher exact p-value P(N11 >= n11 | margins): hypergeometric upper tail."""
    return hypergeom.sf(n11_ - 1, N_, Nc_, df_)


P = fisher_upper(n11, df)
order = np.argsort(P, kind='stable')


def counts(Pv, level=0.05):
    m_ = len(Pv)
    s = np.sort(Pv)
    i = np.arange(1, m_ + 1)
    ok = s <= i * level / m_
    k_bh = int(m_ - np.argmax(ok[::-1])) if ok.any() else 0
    okb = s <= i * level / m_ / float(harmonic_float(m_))
    k_by = int(m_ - np.argmax(okb[::-1])) if okb.any() else 0
    okh = s <= level / (m_ - i + 1)
    k_holm = int(m_ if okh.all() else np.argmin(okh))
    return dict(none=int((Pv <= level).sum()), bonf=int((Pv <= level / m_).sum()), holm=k_holm, bh=k_bh, by=k_by)


def harmonic_float(m_):
    return math.fsum(1.0 / j for j in range(1, m_ + 1))


C_all = counts(P)
print('all terms:', C_all)
show('R none', C_all['none'], 0, near='0.05 level')
show('R bonf', C_all['bonf'], 0, near='Bonferroni')
show('R holm', C_all['holm'], 0, near='Holm')
show('R bh', C_all['bh'], 0, near='Benjamini–Hochberg')
show('R by', C_all['by'], 0, near='Benjamini–Yekutieli')
show('expected false at 0.05', 0.05 * mterms, 0, near='uniform p-values would give')
C10 = counts(P, 0.10)
print('at 0.10:', C10)
show('R bh 0.10', C10['bh'], 0, near='0.10')
# BH cut-off on the p-value scale and the Bonferroni cut-off
kbh = C_all['bh']
bh_cut = kbh * 0.05 / mterms
print('BH cut-off', bh_cut, 'largest rejected p', np.sort(P)[kbh - 1], 'Bonferroni cut-off', 0.05 / mterms)
show('BH cutoff', bh_cut, 5, near='cut-off')
OUT['reuters'] = dict(p_sorted=[float(f'{x:.4g}') for x in np.sort(P)],  # 4 digits: for the figure only
                       m=mterms, k_bh=kbh, k_holm=C_all['holm'])

# smallest attainable p-value by document frequency (all stories containing the term in grain)
for d in (1, 2, 3, 5):
    pmin = hypergeom.sf(d - 1, N, Nc, d)
    print('df', d, 'smallest p', pmin)
show('smallest p df1', hypergeom.sf(0, N, Nc, 1), 4, near='one story')
show('smallest p df2', hypergeom.sf(1, N, Nc, 2), 4, near='two stories')
n_df1 = int((df == 1).sum())
show('terms in one story', n_df1, 0, near='one story')
# filtering by document frequency (a margin)
for dmin in (3, 5):
    keep = df >= dmin
    Cf = counts(P[keep])
    print('df >=', dmin, 'm', int(keep.sum()), Cf)
keep5 = df >= 5
C5 = counts(P[keep5])
show('m df>=5', int(keep5.sum()), 0, near='at least five')
show('R bh df>=5', C5['bh'], 0, near='at least five')
show('R holm df>=5', C5['holm'], 0, near='at least five')
OUT['reuters']['filtered'] = dict(m=int(keep5.sum()), **C5)

# the top terms and the BH-only boundary terms
top = [(vocab[j], int(n11[j]), int(df[j]), float(P[j])) for j in order[:10]]
print('top ten', top)
bnd = [(vocab[j], int(n11[j]), int(df[j]), float(P[j])) for j in order[kbh - 5:kbh + 3]]
print('around the BH boundary', bnd)

# label permutations: a world in which every null is true. The margins (document frequencies and the
# number of grain stories) do not change under permutation, so each term's upper-tail probabilities are
# tabulated once and looked up.
HD = 1.0 / harmonic_float(mterms)
dvals = np.unique(df)
offset = {}
flat = []
pos = 0
for d in dvals:
    kmax = int(min(d, Nc))
    tail = hypergeom.sf(np.arange(-1, kmax + 1), N, Nc, int(d))      # P(N11 >= k), k = 0..kmax+1
    offset[int(d)] = pos
    flat.append(tail)
    pos += len(tail)
flat = np.concatenate(flat)
off = np.array([offset[int(d)] for d in df])
assert np.allclose(flat[off + n11], P, rtol=1e-12, atol=0)
pr = {'bh': [], 'holm': [], 'none_mean': []}
PERMS = 200
pooled = Counter()
max_bh = 0
one_perm = None
for s in SEEDS:
    rng = np.random.default_rng(500 + s)
    any_bh = any_holm = tot_none = 0
    for _ in range(PERMS):
        yp = rng.permutation(ytr)
        Pp = flat[off + (Xtr.T @ yp)]
        if one_perm is None:
            one_perm = np.sort(Pp).tolist()
        c = counts(Pp)
        any_bh += c['bh'] > 0
        any_holm += c['holm'] > 0
        tot_none += c['none']
        max_bh = max(max_bh, c['bh'])
        pooled['perms'] += 1
        pooled['any_bh'] += c['bh'] > 0
        pooled['any_holm'] += c['holm'] > 0
        pooled['any_by'] += c['by'] > 0
    pr['bh'].append(sd.share(any_bh, PERMS))
    pr['holm'].append(sd.share(any_holm, PERMS))
    pr['none_mean'].append(sd.Share(Fraction(tot_none, PERMS)))
PERM = {k: sd.median_iqr(v) for k, v in pr.items()}
for k, (md, q1, q3) in PERM.items():
    print(f'permutations {k}: {float(md):.4f} ({float(q1):.4f}-{float(q3):.4f})')
print('pooled', dict(pooled), 'largest BH count in a permutation', max_bh)
print(f'  ({time.time() - T0:.0f} s)')
OUT['reuters']['one_perm_sorted'] = [float(f'{x:.4g}') for x in one_perm]

# replication on the test stories
Xte = doc_term(test, vidx)
yte = np.array([CLS in rn.labels[f] for f in test], np.int32)
Nte, Ncte = Xte.shape[0], int(yte.sum())
dfte = np.asarray(Xte.sum(axis=0)).ravel()
n11te = Xte.T @ yte
Pte = fisher_upper(n11te, dfte, Nte, Ncte)
print('test stories', Nte, 'grain', Ncte)
show('N test', Nte, 0, near='test stories')
holm_set = set(order[:C_all['holm']].tolist())
bh_set = set(order[:kbh].tolist())
bh_only = bh_set - holm_set


def rep_share(idxs):
    idxs = sorted(idxs)
    present = [j for j in idxs if dfte[j] > 0]
    ok = sum(1 for j in present if Pte[j] <= 0.05)
    return len(idxs), len(present), ok


for name, st in (('holm', holm_set), ('bh_only', bh_only)):
    print('replication', name, rep_share(st))
nonrej = [j for j in order[kbh:] if df[j] >= 5]
print('replication non-rejected with df >= 5', rep_share(nonrej))
OUT['replication'] = dict(holm=rep_share(holm_set), bh_only=rep_share(bh_only), nonrej=rep_share(nonrej))


# ======================================================================== page checks
print()
print('=== Page checks ===')


def ctx(label, snippet):
    page.count += 1
    print(f'  {label}: {snippet}')
    if page.body is not None and snippet not in page.body:
        page.missing.append((label, snippet, 'snippet not on the page'))


# simulation table (independent statistics)
for pi0, shown_pa in ((1.0, '0.050'), (0.9, '0.045'), (0.5, '0.025')):
    r = SIM[(0.0, pi0)]
    (f, q1, q3), _, (rb, _, _) = r['bh']
    (fh, _, _), _, (rh, _, _) = r['holm']
    lab = {1.0: '1', 0.9: '0.9', 0.5: '0.5'}[pi0]
    ctx(f'sim row {pi0}', f'| {lab} | {shown_pa} | {f:.4f} ({q1:.4f} to {q3:.4f}) | {rb:.2f} | {fh:.4f} | {rh:.2f} |')
show('BH FWER pi0 0.5', SIM[(0.0, 0.5)]['bh'][1][0], 4, near='at least one false discovery')
for pi0 in (1.0, 0.9, 0.5):
    show(f'rho 0.5 BH FDR {pi0}', SIM[(0.5, pi0)]['bh'][0][0], 4, near='correlated 0.5')
show('construction simulated median', cmed, 4, near='40,000 draws')
# harmonic numbers
show('L_15', H15, 3, near='L_{15}')
Lbig = harmonic_float(mterms)
print('L_m for the Reuters terms', Lbig)
show('L_18135', Lbig, 1, near='about')
# problem 3
show('P(min <= 0.025)', 1 - Fraction(39, 40) ** 2, 6, section='Worked problems')
show('square', Fraction(1, 40) ** 2, 6, section='Worked problems')
# NHANES table
show('pi0 alpha nhanes', Fraction(12, 28) * ALPHA, 4, near=r'\pi_0\alpha = ')
for proc, label in (('none', 'Unadjusted, each at 0.05'), ('holm', 'Holm'), ('by', 'Benjamini–Yekutieli'),
                    ('bh', 'Benjamini–Hochberg')):
    (f, q1, q3), (fw, _, _), (rr_, _, _) = NH[proc]
    if proc == 'bh':
        ctx('nh row bh', f'| {label} | {f:.4f} ({q1:.4f} to {q3:.4f}) | {fw:.4f} | {rr_:.2f} |')
    else:
        ctx('nh row ' + proc, f'| {label} | {f:.4f} | {fw:.4f} | {rr_:.2f} |')
# Reuters table and permutation world
for key, label in (('none', 'Unadjusted'), ('bonf', 'Bonferroni'), ('holm', 'Holm'), ('by', 'Benjamini–Yekutieli'),
                   ('bh', 'Benjamini–Hochberg')):
    ctx('reuters row ' + key, f'| {label} | {C_all[key]:,} |')
show('Bonferroni cutoff e-6', 0.05 / mterms * 1e6, 1, near='10^{-6}')
show('perm none median', PERM['none_mean'][0], 2, near='per permutation')
show('perm none q1', PERM['none_mean'][1], 2, near='per permutation')
show('perm none q3', PERM['none_mean'][2], 2, near='per permutation')
assert pooled['perms'] == 6000
show('perm any bh', pooled['any_bh'], 0, near='6,000 permutations')
show('perm any bh share', Fraction(pooled['any_bh'], 6000), 4, near='6,000 permutations')
show('perm any holm', pooled['any_holm'], 0, near="Holm's procedure rejected something")
show('perm any by', pooled['any_by'], 0, near='Benjamini–Yekutieli procedure in')
show('perm max bh', max_bh, 0, near='never more than')
show('smallest p df1 as ratio', Fraction(Nc, N), 4, near='433/7')
# replication
rh, rb_, rn_ = OUT['replication']['holm'], OUT['replication']['bh_only'], OUT['replication']['nonrej']
for (a_, b_, c_) in (rh, rb_, rn_):
    show('rep total', a_, 0, near='test stories')
    show('rep present', b_, 0, near='occur in the test stories')
    show('rep ok', c_, 0, near='0.05')
show('N test grain', Ncte, 0, near='test stories')
# review: filtering by document frequency (which BH discoveries are lost), boundary terms, the figure's gray curve
bh_idx = order[:kbh]
low_df = [j for j in bh_idx if df[j] < 5]
assert len(low_df) == 54 and all(df[j] in (3, 4) for j in low_df)
show('BH discoveries in 3 or 4 stories', len(low_df), 0, near='three or four stories')
assert hypergeom.sf(1, N, Nc, 2) > bh_cut and hypergeom.sf(0, N, Nc, 1) > bh_cut
assert all(df[j] >= 5 for j in order[:C_all['holm']])
assert 0.05 / (mterms - C_all['holm'] + 1) < hypergeom.sf(3, N, Nc, 4)
show('smallest p df3', hypergeom.sf(2, N, Nc, 3), 6, near='three stories, all about grain')
show('threshold factor', Fraction(mterms, int(keep5.sum())), 1, near='rises by a factor')
show('BH cutoff (filter paragraph)', bh_cut, 5, near='above its cut-off')
for term in ('ireland', 'destroi'):
    j = vidx[term]
    assert int(n11[j]) == 5 and int(df[j]) == 16 and P[j] <= bh_cut
assert P[vidx['impact']] > bh_cut
ratios = [q_ / (i * 0.05 / mterms) for i, q_ in enumerate(np.sort(np.array(one_perm)), 1)]
ratio = min(ratios)
assert int(np.argmin(ratios)) == 0     # the minimum falls at rank 1
print('gray curve: smallest ratio to the BH line', ratio)
assert ratio > 1
show('gray curve ratio', ratio, 1, near='closest at rank 1')
show('perm per-seed median', PERM['bh'][0], 4, near='Per seed')
show('perm per-seed q3', PERM['bh'][2], 4, near='Per seed')
assert PERM['bh'][1] == 0
# Monte Carlo standard error of a median of 30 seeds of 2,000 replications at a rate of 0.05
se_med = 1.2533 * math.sqrt(0.05 * 0.95 / REPS) / math.sqrt(30)
print('SE of the median', se_med)
assert round(se_med, 3) == 0.001
show('SE of median', se_med, 3, near='simulation error')
show('Holm exact complete null', 1 - (1 - 0.05 / 100) ** 100, 4, near='exact rates')
show('p below 1e-12', int((P < 1e-12).sum()), 0, near='values below 1e-12')
for w, (term, n11_, df_, pv) in (('wheat', top[0]),):
    ctx('wheat', f'{n11_} of its {df_} stories')

json.dump(OUT, open(HERE / 'data' / f'{SLUG}.json', 'w', encoding='utf-8'))
print(f'total {time.time() - T0:.0f} s')
page.done()
