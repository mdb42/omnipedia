"""Every number of the library article query-performance-prediction (collection Queries and Conversations).

Needs the repository environment (Python 3.11 with NumPy, SciPy, NLTK and ir_datasets: the .venv, or the
rag-venv named in the writers' brief). Run from anywhere:

    python query_performance_prediction.py            # compute, print, check every shown number on the page
    QPP_DRAFT=1 python query_performance_prediction.py  # report mismatches instead of failing

It reuses tools/experiments/cranfield/cranexp.py (analyzer, postings, BM25 with k1 = 1.2 and b = 0.75,
average precision, the development/test split drawn with random.Random(7)) and prf_detail.prf (BM25
pseudo-relevance feedback: top 10 documents, 10 expansion terms, weight 0.5), so that the rankings are those
of the library's Cranfield articles.

What it computes
----------------
1. Pre-retrieval predictors for all 225 queries: number of distinct query terms, AvIDF and MaxIDF with
   idf = ln(N / df), AvSCQ and MaxSCQ with SCQ(t) = (1 + ln cf) ln(1 + N / df), and query scope
   QS = -ln(N_q / N), N_q the number of abstracts holding at least one query term (definitions as stated by
   Hauff 2010, Section 2.6).
2. Post-retrieval predictors: the clarity score in bits with the query model of Cronen-Townsend, Zhou and
   Croft (2002, Eqs. 1-4): Jelinek-Mercer smoothing with document weight 0.6, document weights P(d | q)
   proportional to P(q | d) over every abstract holding a query term (Cranfield is small enough to use all
   of them; the paper sampled up to 500); variants over the top 10 and top 50 of BM25. WIG (Zhou and Croft
   2007, Eq. 8, single-term features only, so the weight is 1 / sqrt(n)) over BM25's top K, K = 5 (and 1,
   10, 20), with the same smoothed document model. NQC: the standard deviation of BM25's top k = 100 scores,
   divided by the sum of the query terms' BM25 idf (this article's choice of the corpus-level normalizer for
   BM25; k = 10 and 50 as variants), and the unnormalized standard deviation.
3. Pearson, Spearman and Kendall (tau-b) correlations of each predictor with BM25's AP; 95% percentile
   bootstrap intervals from 10,000 resamples of the 225 queries (seed 20261123), and paired bootstrap
   intervals for two differences of Kendall coefficients.
4. Selective expansion: AP of BM25 and of BM25 + PRF per query; correlation of each predictor with the
   change; a rule "expand when the predictor is at least theta", theta chosen on the development queries
   to maximize their MAP, applied to the test queries; on cranexp's split and on 30 further random splits
   (seeds 1 to 30) with median and interquartile range of the test-MAP difference from always expanding.
5. The worked examples and worked problems (exact fractions where possible).

Writes data/query-performance-prediction.json (per-query values, for the figure script
tools/figures/query-performance-prediction.py). Run time: about two minutes.
"""
import collections
import json
import math
import os
import random
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CRAN = ROOT / 'tools' / 'experiments' / 'cranfield'
PAGE = ROOT / 'app' / 'content' / 'library' / 'query-performance-prediction.md'
sys.path.insert(0, str(CRAN))
cwd = os.getcwd()
os.chdir(CRAN)
import cranexp as C  # noqa: E402
import prf_detail  # noqa: E402
os.chdir(cwd)

DRAFT = bool(os.environ.get('QPP_DRAFT'))


# ---- checks ------------------------------------------------------------------------------------------------
def half_up(x, places):
    """x rounded half up at the given decimals, from its exact value (a float at its exact binary value)."""
    q = Fr(x) * 10 ** places
    n = math.floor(q + Fr(1, 2)) if q >= 0 else -math.floor(-q + Fr(1, 2))
    s = f'{abs(n):0{places + 1}d}'
    out = (s[:-places] + '.' + s[-places:]) if places else s
    whole, _, frac = out.partition('.')
    out = f'{int(whole):,}' + ('.' + frac if frac else '')
    return ('-' if n < 0 else '') + out


SHOWN = []


def chk(value, shown, what=''):
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = half_up(value, places)
    if got != shown.replace('−', '-'):
        if DRAFT:
            print(f'   [draft] {what}: computed {got}, script says {shown}')
            return got
        raise AssertionError((what, got, shown))
    SHOWN.append((shown, what))
    return shown


def on_page():
    if not PAGE.exists():
        print(f'(page not written yet; {len(SHOWN)} values computed)')
        return
    text = PAGE.read_text(encoding='utf-8').replace('−', '-')
    missing = [(s, w) for s, w in SHOWN if s.replace('−', '-') not in text]
    if missing:
        msg = f'not on the page: {missing}'
        if DRAFT:
            print(msg)
            return
        raise AssertionError(msg)
    print(f'all {len(SHOWN)} checked values are on the page')


def fmean(xs):
    xs = list(xs)
    return math.fsum(xs) / len(xs)


# ---- the collection ----------------------------------------------------------------------------------------
N = C.N
qids = sorted(C.queries, key=int)
T = sum(C.dlen.values())
cf = {t: sum(p.values()) for t, p in C.postings.items()}
pc = {t: cf[t] / T for t in cf}
LAM = 0.6                                  # Jelinek-Mercer document weight (Cronen-Townsend et al. 2002)
for q in qids:
    assert any(g > 0 for g in C.qrels[q].values()), q   # every query has a relevant abstract

vocab = sorted(C.postings)
vix = {t: i for i, t in enumerate(vocab)}
dids = sorted(C.docs, key=int)
dix = {d: i for i, d in enumerate(dids)}
TFL = np.zeros((len(dids), len(vocab)))    # relative frequency tf / L of each term in each abstract
for d in dids:
    L = C.dlen[d]
    for t, c in collections.Counter(C.docs[d]).items():
        TFL[dix[d], vix[t]] = c / L
PC = np.array([pc[t] for t in vocab])


def terms(q):
    """Distinct query terms that occur in the collection, in first-occurrence order."""
    seen = []
    for t in C.queries[q]:
        if t in C.postings and t not in seen:
            seen.append(t)
    return seen


def tokens(q):
    return [t for t in C.queries[q] if t in C.postings]


def idf_bm25(t):
    return math.log(1 + (N - C.df[t] + 0.5) / (C.df[t] + 0.5))


def bm25_scores(q):
    """{doc: BM25 score}, exactly cranexp.bm25's sum (repeated query terms count again)."""
    sc = collections.defaultdict(float)
    for t in C.queries[q]:
        if t not in C.postings:
            continue
        w = idf_bm25(t)
        for d, c in C.postings[t].items():
            sc[d] += w * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * C.dlen[d] / C.avgdl))
    return sc


def ranked(sc):
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


# ---- predictors ------------------------------------------------------------------------------------------
def pre_retrieval(q):
    ts = terms(q)
    idf = [math.log(N / C.df[t]) for t in ts]
    scq = [(1 + math.log(cf[t])) * math.log(1 + N / C.df[t]) for t in ts]
    nq = len(set().union(*(set(C.postings[t]) for t in ts)))
    return {'n': len(ts), 'AvIDF': fmean(idf), 'MaxIDF': max(idf), 'AvSCQ': fmean(scq), 'MaxSCQ': max(scq),
            'QS': -math.log(nq / N), 'Nq': nq}


def log_ql_jm(q, docs_):
    """ln P(q | d) under Jelinek-Mercer smoothing (document weight 0.6), summed over the query's tokens."""
    out = np.zeros(len(docs_))
    rows = [dix[d] for d in docs_]
    for t in tokens(q):
        out += np.log(LAM * TFL[rows, vix[t]] + (1 - LAM) * pc[t])
    return out


def query_model(q, docs_):
    """P(w | q) = sum_d P(w | d) P(d | q), P(d | q) proportional to P(q | d) over docs_ (uniform prior)."""
    lq = log_ql_jm(q, docs_)
    w = np.exp(lq - lq.max())
    w /= w.sum()
    rows = [dix[d] for d in docs_]
    return LAM * (w @ TFL[rows]) + (1 - LAM) * PC, w


def clarity_bits(pq):
    m = pq > 0
    return float(np.sum(pq[m] * np.log2(pq[m] / PC[m])))


def wig(q, top, K):
    ts = terms(q)
    rows = [dix[d] for d in top[:K]]
    s = 0.0
    for t in ts:
        s += float(np.sum(np.log((LAM * TFL[rows, vix[t]] + (1 - LAM) * pc[t]) / pc[t])))
    return s / (K * math.sqrt(len(ts)))


def nqc(q, sc, top, k, normalize=True):
    v = np.array([sc[d] for d in top[:k]])
    sd = float(np.sqrt(np.mean((v - v.mean()) ** 2)))
    if not normalize:
        return sd
    return sd / math.fsum(idf_bm25(t) for t in C.queries[q] if t in C.postings)


def list_model(top, k=100):
    """Ranked-list language model: equal weight on each of the top k documents (Cronen-Townsend, Zhou and
    Croft 2004, Eq. 1, with their 100 documents), each document model smoothed as above."""
    rows = [dix[d] for d in top[:k]]
    return LAM * TFL[rows].mean(axis=0) + (1 - LAM) * PC


def drift(top_a, top_b, T_=10):
    """Weighted relative entropy D(A || B; U) in bits (their Eq. 2), U = 1 on the T_ terms with the largest
    clarity contributions a log2(a / P_c) in the unexpanded model A (their Eq. 3; T = 10 as in their
    Figure 1), 0 elsewhere. High when the expanded list uses A's most distinctive terms much less."""
    a, b = list_model(top_a), list_model(top_b)
    con = a * np.log2(a / PC)
    sel = np.argsort(-con, kind='stable')[:T_]
    return float(np.sum(a[sel] * np.log2(a[sel] / b[sel])) / np.sum(a[sel]))


print('computing BM25, PRF and predictors for 225 queries ...')
base_ap, prf_ap, P, rel_docs = {}, {}, collections.defaultdict(dict), {}
for q in qids:
    sc = bm25_scores(q)
    top = ranked(sc)
    assert top[:1000] == C.bm25(C.queries[q])[:1000]
    base_ap[q] = C.ap(top[:1000], C.qrels[q])
    prf_rank = prf_detail.prf(C.queries[q])[0]
    prf_ap[q] = C.ap(prf_rank[:1000], C.qrels[q])
    P['Drift'][q] = drift(top, prf_rank)
    for k, v in pre_retrieval(q).items():
        P[k][q] = v
    R = sorted(set().union(*(set(C.postings[t]) for t in terms(q))), key=int)
    pq, _ = query_model(q, R)
    P['Clarity'][q] = clarity_bits(pq)
    for kk in (10, 50):
        P[f'Clarity@{kk}'][q] = clarity_bits(query_model(q, top[:kk])[0])
        rows = [dix[d] for d in top[:kk]]
        P[f'ClarityU@{kk}'][q] = clarity_bits(LAM * TFL[rows].mean(axis=0) + (1 - LAM) * PC)
    for K in (1, 5, 10, 20):
        P[f'WIG@{K}'][q] = wig(q, top, K)
    for k in (10, 50, 100):
        P[f'NQC@{k}'][q] = nqc(q, sc, top, k)
    P['SD@100'][q] = nqc(q, sc, top, 100, normalize=False)
    rel_docs[q] = sum(1 for g in C.qrels[q].values() if g > 0)

MAIN = ['n', 'AvIDF', 'MaxIDF', 'AvSCQ', 'MaxSCQ', 'QS', 'Clarity', 'WIG@5', 'NQC@100']
VARIANTS = ['Clarity@10', 'Clarity@50', 'ClarityU@10', 'ClarityU@50', 'WIG@1', 'WIG@10', 'WIG@20', 'NQC@10', 'NQC@50', 'SD@100']
A = np.array([base_ap[q] for q in qids])
X = {k: np.array([P[k][q] for q in qids]) for k in MAIN + VARIANTS}


def corr3(x, y):
    return (stats.pearsonr(x, y)[0], stats.spearmanr(x, y)[0], stats.kendalltau(x, y)[0])


print(f'\nBM25 MAP {fmean(A):.4f}; PRF MAP {fmean(prf_ap.values()):.4f}')
print('predictor     mean     Pearson  Spearman  Kendall')
COR = {}
for k in MAIN + VARIANTS:
    COR[k] = corr3(X[k], A)
    print(f'{k:11s} {fmean(X[k]):8.3f}  {COR[k][0]:7.3f}  {COR[k][1]:7.3f}  {COR[k][2]:7.3f}')

# query lengths, and how concentrated the clarity score's document weights are
LEN = np.array([len(tokens(q)) for q in qids])
EFF = {}
for q in qids:
    R = sorted(set().union(*(set(C.postings[t]) for t in terms(q))), key=int)
    _, w = query_model(q, R)
    EFF[q] = 1 / float(np.sum(w ** 2))        # effective number of documents in the query model
EFFV = np.array([EFF[q] for q in qids])
print(f'query tokens: mean {LEN.mean():.2f}, median {np.median(LEN)}; distinct terms mean {X["n"].mean():.2f},'
      f' min {X["n"].min()}, max {X["n"].max()}')
print(f'effective documents: median {np.median(EFFV):.2f}, quartiles {np.percentile(EFFV, 25):.2f} '
      f'{np.percentile(EFFV, 75):.2f}; share below 2: {np.mean(EFFV < 2):.3f}')
print(f'Kendall: clarity vs n {stats.kendalltau(X["Clarity"], X["n"])[0]:.3f}; clarity vs effective docs '
      f'{stats.kendalltau(X["Clarity"], EFFV)[0]:.3f}; AP vs n {stats.kendalltau(X["n"], A)[0]:.3f}')
SHORT = X['n'] <= 5
print(f'queries with at most 5 distinct terms: {SHORT.sum()}; Kendall of clarity with AP among them '
      f'{stats.kendalltau(X["Clarity"][SHORT], A[SHORT])[0]:.3f}, among the rest '
      f'{stats.kendalltau(X["Clarity"][~SHORT], A[~SHORT])[0]:.3f}')

# bootstrap
B = 10_000
rng = np.random.default_rng(20261123)
idx = rng.integers(0, len(qids), size=(B, len(qids)))
BOOT = {}
for k in MAIN + ['ClarityU@10']:
    pr, ke = np.empty(B), np.empty(B)
    for b in range(B):
        i = idx[b]
        x, y = X[k][i], A[i]
        pr[b] = np.corrcoef(x, y)[0, 1]
        ke[b] = stats.kendalltau(x, y)[0]
    BOOT[k] = (pr, ke)
    print(f'{k:11s} Pearson 95% [{np.percentile(pr, 2.5):.3f}, {np.percentile(pr, 97.5):.3f}]  '
          f'Kendall 95% [{np.percentile(ke, 2.5):.3f}, {np.percentile(ke, 97.5):.3f}]')
DIFFS = [('ClarityU@10', 'Clarity'), ('NQC@100', 'AvIDF'), ('Clarity', 'AvIDF'), ('NQC@100', 'Clarity'), ('WIG@5', 'NQC@100'),
         ('NQC@100', 'MaxSCQ'), ('WIG@5', 'MaxSCQ'), ('WIG@5', 'Clarity'), ('ClarityU@10', 'WIG@5'), ('ClarityU@10', 'NQC@100')]
for a, b in DIFFS:
    d = BOOT[a][1] - BOOT[b][1]
    print(f'Kendall {a} - {b}: {COR[a][2] - COR[b][2]:.3f}, 95% [{np.percentile(d, 2.5):.3f}, {np.percentile(d, 97.5):.3f}],'
          f' share of resamples <= 0: {np.mean(d <= 0):.4f}')

# ---- selective expansion -------------------------------------------------------------------------------------
D = {q: prf_ap[q] - base_ap[q] for q in qids}
DV = np.array([D[q] for q in qids])
print('\nPRF change: improved', sum(1 for v in DV if v > 1e-9), 'harmed', sum(1 for v in DV if v < -1e-9))
print('Kendall tau with the change in AP from expansion:')
TAU_D = {}
P['NegDrift'] = {q: -v for q, v in P['Drift'].items()}
X['NegDrift'] = np.array([P['NegDrift'][q] for q in qids])
for k in MAIN + ['ClarityU@10', 'NegDrift', 'BM25 AP']:
    x = A if k == 'BM25 AP' else X[k]
    TAU_D[k] = stats.kendalltau(x, DV)[0]
    bt = np.array([stats.kendalltau(x[i], DV[i])[0] for i in idx[:2000]])
    TAU_D[k] = (TAU_D[k], np.percentile(bt, 2.5), np.percentile(bt, 97.5))
    print(f'  {k:11s} {TAU_D[k][0]:.3f}  95% [{TAU_D[k][1]:.3f}, {TAU_D[k][2]:.3f}] (first 2,000 resamples)')


def map_of(qs, expand):
    return fmean(prf_ap[q] if expand(q) else base_ap[q] for q in qs)


def fit_threshold(k, dev):
    """theta maximizing development MAP of 'expand iff value >= theta'; candidates: every development value
    and +infinity (never expand); ties broken toward the lower theta (more expansion)."""
    val = (lambda q: base_ap[q]) if k == 'BM25 AP' else (lambda q: P[k][q])
    cands = sorted({val(q) for q in dev}) + [math.inf]
    best = None
    for th in cands:
        m = map_of(dev, lambda q: val(q) >= th)
        if best is None or m > best[0] + 1e-12:
            best = (m, th)
    return best[1], val


def split(seed):
    r = random.Random(seed)
    sh = qids[:]
    r.shuffle(sh)
    return sorted(sh[:112], key=int), sorted(sh[112:], key=int)


GATES = MAIN + ['ClarityU@10', 'NegDrift', 'BM25 AP']
dev7, test7 = split(7)
print('\ncranexp split (seed 7): test MAP never %.4f always %.4f oracle %.4f' % (
    map_of(test7, lambda q: False), map_of(test7, lambda q: True), map_of(test7, lambda q: D[q] > 0)))
SEL7 = {}
for k in GATES:
    th, val = fit_threshold(k, dev7)
    m = map_of(test7, lambda q: val(q) >= th)
    nexp = sum(1 for q in test7 if val(q) >= th)
    SEL7[k] = (th, m, nexp)
    print(f'  {k:11s} theta {th:.4f}  expands {nexp:3d} of 113  test MAP {m:.4f}  vs always {m - map_of(test7, lambda q: True):+.4f}')

SPL = collections.defaultdict(list)
for s in range(1, 31):
    dev, test = split(s)
    alw = map_of(test, lambda q: True)
    SPL['always - never'].append(alw - map_of(test, lambda q: False))
    SPL['oracle'].append(map_of(test, lambda q: D[q] > 0) - alw)
    for k in GATES:
        th, val = fit_threshold(k, dev)
        SPL[k].append(map_of(test, lambda q: val(q) >= th) - alw)
print('30 splits, test MAP of the gate minus always expanding: median [Q1, Q3], wins/losses/ties')


def med_iqr(v):
    return np.percentile(v, 50), np.percentile(v, 25), np.percentile(v, 75)


for k, v in SPL.items():
    m, a, b = med_iqr(v)
    print(f'  {k:15s} {m:+.4f} [{a:+.4f}, {b:+.4f}]  {sum(x > 1e-12 for x in v)}/{sum(x < -1e-12 for x in v)}/'
          f'{sum(abs(x) <= 1e-12 for x in v)}')

# ---- running examples ----------------------------------------------------------------------------------------
print('\nrunning examples')
EX = {}
for q in ('185', '2', '134'):
    R = sorted(set().union(*(set(C.postings[t]) for t in terms(q))), key=int)
    pq, w = query_model(q, R)
    contrib = pq * np.log2(pq / PC)
    order = np.argsort(-contrib)[:8]
    print(f'query {q}: {" ".join(C.queries[q])} | AP {base_ap[q]:.3f} PRF {prf_ap[q]:.3f} |R| {len(R)}',
          {k: round(P[k][q], 3) for k in MAIN})
    print('   top contributions', [(vocab[i], round(float(contrib[i]), 3), round(float(pq[i]), 4), round(float(PC[i]), 5),
                                    vocab[i] in terms(q)) for i in order])
    print('   top documents by P(d|q):', [(R[i], round(float(w[i]), 3), C.qrels[q].get(R[i], 0)) for i in np.argsort(-w)[:5]])
    EX[q] = (pq, w, R, contrib)
ranks_ap = stats.rankdata(-A, method='min')
for q in ('185', '2', '134'):
    print(f'   query {q}: AP rank {ranks_ap[qids.index(q)]} of 225;',
          {k: int(stats.rankdata(-X[k], method='min')[qids.index(q)]) for k in MAIN})

# ---- worked-problem numbers ---------------------------------------------------------------------------------
print('\nworked problems')
# WP: why the weights collapse for query 2
q = '2'
l12, l746 = log_ql_jm(q, ['12', '746'])
print(f'query 2: tokens {len(tokens(q))}; ln P(q|12) {l12:.3f}, ln P(q|746) {l746:.3f}, difference {l12 - l746:.3f},'
      f' ratio e^{l12 - l746:.2f}; BM25 ranks of 12 and 746:', ranked(bm25_scores(q)).index('12') + 1,
      ranked(bm25_scores(q)).index('746') + 1)
per_tok = [(t, math.log((LAM * TFL[dix['12'], vix[t]] + (1 - LAM) * pc[t]) /
                        (LAM * TFL[dix['746'], vix[t]] + (1 - LAM) * pc[t]))) for t in tokens(q)]
print('   per-token log ratios 12 vs 746:', [(t, round(v, 3)) for t, v in per_tok])
print(f'   clarity over uniform top 10 for query 2: {P["ClarityU@10"]["2"]:.3f}; all-document clarity {P["Clarity"]["2"]:.3f};'
      f' clarity of document 12 alone {clarity_bits(LAM * TFL[dix["12"]] + (1 - LAM) * PC):.3f}')
# WP: WIG is a difference of log likelihoods
q = '185'
top = ranked(bm25_scores(q))
ts = terms(q)
llq = [math.fsum(math.log(LAM * TFL[dix[d], vix[t]] + (1 - LAM) * pc[t]) for t in ts) for d in top[:5]]
llc = math.fsum(math.log(pc[t]) for t in ts)
print(f'query 185 WIG: top-5 ln P(q|d) {[round(v, 3) for v in llq]}, mean {fmean(llq):.3f}; ln P(q|C) {llc:.3f};'
      f' (mean - corpus)/sqrt(4) {(fmean(llq) - llc) / 2:.3f}; WIG@5 {P["WIG@5"][q]:.3f}')
assert abs((fmean(llq) - llc) / 2 - P['WIG@5'][q]) < 1e-9
# WP: Pearson is not invariant under a monotone transform, Kendall is
lsd = np.log(X['SD@100'])
print(f'SD@100: Pearson {stats.pearsonr(X["SD@100"], A)[0]:.3f}, of ln SD {stats.pearsonr(lsd, A)[0]:.3f};'
      f' Kendall {stats.kendalltau(X["SD@100"], A)[0]:.3f} and {stats.kendalltau(lsd, A)[0]:.3f}')
# WP: the gate identity on the QS gate of the seed-7 split
th, val = fit_threshold('QS', dev7)
excl = [q for q in test7 if val(q) < th]
lhs = map_of(test7, lambda q: val(q) >= th) - map_of(test7, lambda q: True)
rhs = -math.fsum(D[q] for q in excl) / len(test7)
print(f'QS gate: excluded {len(excl)}, mean change among them {fmean(D[q] for q in excl):+.4f}, '
      f'among the expanded {fmean(D[q] for q in test7 if q not in excl):+.4f}; gate - always {lhs:+.4f} = {rhs:+.4f}')
assert abs(lhs - rhs) < 1e-12
dexcl = [q for q in dev7 if val(q) < th]
print(f'QS gate on the development queries: skipped {len(dexcl)}, mean change among them '
      f'{fmean(D[q] for q in dexcl):+.4f}')
print(f'all queries: mean change {fmean(DV):+.4f}; among the 20% lowest by WIG@5 '
      f'{fmean(DV[X["WIG@5"] <= np.percentile(X["WIG@5"], 20)]):+.4f}')
# the BM25 bound behind NQC's normalizer
mx = max(max(bm25_scores(q).values()) / math.fsum(idf_bm25(t) for t in C.queries[q] if t in C.postings) for q in qids)
print(f'largest normalized BM25 score {mx:.3f} (bound 2.2); largest NQC@100 {X["NQC@100"].max():.3f} (bound 1.1)')
assert mx < 2.2 and X['NQC@100'].max() < 1.1

# ---- save ---------------------------------------------------------------------------------------------------
out = {'qids': qids, 'ap': [base_ap[q] for q in qids], 'prf_ap': [prf_ap[q] for q in qids],
       'pred': {k: [P[k][q] for q in qids] for k in MAIN + VARIANTS},
       'cor': {k: list(COR[k]) for k in MAIN + VARIANTS}}
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'query-performance-prediction.json').write_text(json.dumps(out, indent=0), encoding='utf-8')

if os.environ.get('QPP_EXPLORE'):
    sys.exit(0)

# ---- every number shown on the page ---------------------------------------------------------------------------
print('\nchecking the page')


def pct(v, p):
    return float(np.percentile(v, p))


# opening and running examples
chk(base_ap['185'], '0.784', 'AP 185'); chk(base_ap['134'], '0.524', 'AP 134'); chk(prf_ap['134'], '0.088', 'PRF 134')
assert ranks_ap[qids.index('185')] == 10 and ranks_ap[qids.index('134')] == 45 and ranks_ap[qids.index('2')] == 123
rk = {k: stats.rankdata(-X[k], method='min') for k in MAIN}
assert rk['NQC@100'][qids.index('185')] == 1 and rk['WIG@5'][qids.index('185')] == 12
assert rk['Clarity'][qids.index('185')] == 139 and rk['NQC@100'][qids.index('134')] == 158
assert rk['WIG@5'][qids.index('134')] == 151 and rk['Clarity'][qids.index('2')] == 20
# Proposition 1 / Problem 3
chk(stats.pearsonr(X['SD@100'], A)[0], '0.316', 'Pearson SD'); chk(stats.pearsonr(np.log(X['SD@100']), A)[0], '0.344')
chk(stats.kendalltau(np.log(X['SD@100']), A)[0], '0.254'); chk(COR['SD@100'][2], '0.254')
# clarity of query 185
pq, w, R, contrib = EX['185']
assert len(R) == 542
chk(P['Clarity']['185'], '1.169', 'clarity 185')
for d, sh in (('856', '0.710'), ('857', '0.142'), ('1008', '0.034')):
    chk(w[R.index(d)], sh, f'weight {d}')
for t, a_, b_, c_ in (('panel', '0.0543', '0.00148', '0.283'), ('flutter', '0.0360', '0.00180', '0.155'),
                      ('were', '0.0277', '0.00373', '0.080'), ('clamp', '0.0119', '0.00046', '0.056'),
                      ('buckl', '0.0173', '0.00276', '0.046')):
    i = vix[t]
    chk(pq[i], a_, t); chk(PC[i], b_, t); chk(contrib[i], c_, t)
assert [vocab[i] for i in np.argsort(-contrib)[:5]] == ['panel', 'flutter', 'were', 'clamp', 'buckl']
# lengths and concentration
chk(LEN.mean(), '11.86'); chk(np.median(LEN), '11.0')
chk(np.median(EFFV), '1.53'); chk(pct(EFFV, 25), '1.02'); chk(pct(EFFV, 75), '3.29'); chk(100 * np.mean(EFFV < 2), '58.2')
chk(stats.kendalltau(X['Clarity'], EFFV)[0], '-0.622')
# Proposition 7
chk(mx, '1.837'); chk(X['NQC@100'].max(), '0.325')
# WIG on query 185 (Problem 5)
for v, sh in zip(llq, ('-14.294', '-15.901', '-17.795', '-17.643', '-17.914')):
    chk(v, sh)
chk(fmean(llq), '-16.710'); assert abs(math.exp(fmean(llq) - llc) - 2640) < 5; chk(llc, '-24.588'); chk(fmean(llq) - llc, '7.879'); chk(P['WIG@5']['185'], '3.939')
# main table
chk(fmean(A), '0.3066', 'MAP')
for k in ['n', 'AvIDF', 'MaxIDF', 'AvSCQ', 'MaxSCQ', 'QS', 'Clarity', 'ClarityU@10', 'WIG@5', 'NQC@100']:
    pr, ke = BOOT[k]
    chk(COR[k][0], f'{half_up(COR[k][0], 3)}', k)
    for val_ in (COR[k][0], COR[k][2], pct(pr, 2.5), pct(pr, 97.5), pct(ke, 2.5), pct(ke, 97.5)):
        SHOWN.append((half_up(val_, 3), k))
for k, sh in (('AvIDF', '0.125'), ('Clarity', '0.211'), ('WIG@5', '0.399'), ('NQC@100', '0.372')):
    chk(COR[k][1], sh, 'Spearman ' + k)
for k, sh in (('Clarity@10', '0.129'), ('Clarity@50', '0.139'), ('ClarityU@50', '0.231'), ('WIG@1', '0.183'),
              ('WIG@10', '0.243'), ('WIG@20', '0.195'), ('NQC@10', '0.201'), ('NQC@50', '0.291')):
    chk(COR[k][2], sh, k)
chk(COR['Clarity'][2], '0.140'); chk(COR['ClarityU@10'][2], '0.276')
for (a, b), sh in zip(DIFFS, (('0.136', '0.042', '0.231'), ('0.171', '0.032', '0.310'), ('-0.047', None, '0.158'),
                              ('0.118', '0.004', '0.230'), ('0.012', '-0.029', '0.053'), ('0.073', '-0.044', '0.190'),
                              ('0.086', '-0.033', '0.207'), ('0.130', '0.023', '0.235'), ('0.005', '-0.085', '0.094'),
                              ('0.018', '-0.070', '0.105'))):
    d = BOOT[a][1] - BOOT[b][1]
    vals = (COR[a][2] - COR[b][2], pct(d, 2.5), pct(d, 97.5))
    if sh[1] is None:
        chk(vals[0], '0.053'); chk(vals[1], '-0.047'); chk(vals[2], '0.158')
    else:
        for v, s_ in zip(vals, sh):
            chk(v, s_, f'{a}-{b}')
# expansion
chk(fmean(prf_ap.values()), '0.3243'); chk(fmean(DV), '0.0177')
assert sum(1 for v in DV if v > 1e-9) == 127 and sum(1 for v in DV if v < -1e-9) == 91
for k in ['AvIDF', 'AvSCQ', 'MaxSCQ', 'QS', 'Clarity', 'ClarityU@10', 'WIG@5', 'NQC@100', 'BM25 AP', 'NegDrift']:
    t_, lo, hi = TAU_D[k]
    assert lo < 0 < hi and -0.17 < lo and hi < 0.17, k     # the page: every interval inside -0.17 to 0.17
    for v in (t_, lo, hi):
        SHOWN.append((half_up(v, 3), 'tau with change ' + k))
chk(fmean(DV[X['WIG@5'] <= np.percentile(X['WIG@5'], 20)]), '0.0296')
chk(map_of(test7, lambda q: False), '0.2974'); chk(map_of(test7, lambda q: True), '0.3055')
chk(map_of(test7, lambda q: D[q] > 0), '0.3344')
assert SEL7['Clarity'][2] == 112 and SEL7['WIG@5'][2] == 112 and SEL7['NQC@100'][2] == 106 and SEL7['QS'][2] == 66
alw7 = map_of(test7, lambda q: True)
for k, sh in (('Clarity', '0.0001'), ('WIG@5', '0.0000'), ('NQC@100', '-0.0013'), ('AvIDF', '0.0005'), ('QS', '-0.0075')):
    chk(SEL7[k][1] - alw7, sh, 'gate ' + k)
chk(fmean(D[q] for q in excl), '0.0181'); chk(fmean(D[q] for q in test7 if q not in excl), '0.0011')
assert len(excl) == 47 and len(dexcl) == 41
chk(fmean(D[q] for q in dexcl), '-0.0005')
assert fmean(D[q] for q in test7) < fmean(D[q] for q in excl)
for k, sh in (('AvIDF', ('-0.0024', '-0.0060', '-0.0008')), ('MaxSCQ', ('-0.0002', '-0.0013', '0.0007')),
              ('QS', ('-0.0007', '-0.0085', '0.0004')), ('Clarity', ('-0.0024', '-0.0045', '-0.0009')),
              ('ClarityU@10', ('-0.0011', '-0.0053', '0.0001')), ('WIG@5', ('-0.0013', '-0.0025', '0.0000')),
              ('NQC@100', ('0.0000', '-0.0013', '0.0000')), ('NegDrift', ('0.0000', '-0.0005', '0.0000')),
              ('BM25 AP', ('0.0000', '-0.0001', '0.0000')), ('oracle', ('0.0265', '0.0246', '0.0283')),
              ('always - never', ('0.0166', '0.0119', '0.0213'))):
    for v, s_ in zip(med_iqr(SPL[k]), sh):
        chk(v, s_, 'splits ' + k)
WLT = {k: (sum(x > 1e-12 for x in v), sum(x < -1e-12 for x in v), sum(abs(x) <= 1e-12 for x in v)) for k, v in SPL.items()}
assert WLT['AvIDF'] == (4, 25, 1) and WLT['MaxSCQ'] == (14, 16, 0) and WLT['QS'] == (11, 17, 2)
assert WLT['Clarity'] == (4, 24, 2) and WLT['ClarityU@10'] == (10, 20, 0) and WLT['WIG@5'] == (7, 21, 2)
assert WLT['NQC@100'] == (11, 15, 4) and WLT['NegDrift'] == (0, 13, 17) and WLT['BM25 AP'] == (0, 10, 20)
assert WLT['oracle'] == (30, 0, 0)
assert all(WLT[k][0] < 15 for k in GATES)   # no gate better than always expanding in a majority of splits
# query 134 read through BM25's list
top134 = ranked(bm25_scores('134'))
assert top134[0] == '1028' and C.qrels['134'].get('1028', 0) > 0
chk(P['WIG@5']['134'], '1.673'); chk(fmean(X['WIG@5']), '2.221'); chk(P['NQC@100']['134'], '0.085')
chk(fmean(X['NQC@100']), '0.111')
# improvements over the full ranking, as the pseudo-relevance-feedback page counts them
full_up = sum(1 for q in qids if C.ap(prf_detail.prf(C.queries[q])[0], C.qrels[q])
              > C.ap(ranked(bm25_scores(q)), C.qrels[q]) + 1e-9)
assert full_up == 128, full_up
assert int(np.sum(X['WIG@5'] <= np.percentile(X['WIG@5'], 20))) == 45
# Problem 2
chk(P['Clarity']['2'], '2.101'); chk(base_ap['2'], '0.223')
for t, sh in (('structur', '4.290'), ('aircraft', '3.587'), ('high', '0.949'), ('speed', '0.923'), ('flight', '0.746'),
              ('aeroelast', '-0.611'), ('problem', '-1.371')):
    chk(dict(per_tok)[t], sh, t)
assert dict(per_tok)['what'] == 0 and dict(per_tok)['associ'] == 0
chk(l12, '-44.935'); chk(l746, '-53.447'); chk(l12 - l746, '8.512')
assert abs(math.exp(8.512) - 4974) < 1
w2 = EX['2'][1]
chk(w2.max(), '1.000'); assert EX['2'][2][int(np.argmax(w2))] == '12'
chk(clarity_bits(LAM * TFL[dix['12']] + (1 - LAM) * PC), '2.102'); chk(P['ClarityU@10']['2'], '0.719')
# Problem 1, exact
from fractions import Fraction as F
pc_, pq_ = [F(1, 2), F(1, 4), F(1, 8), F(1, 8)], [F(1, 8), F(1, 8), F(1, 4), F(1, 2)]
lg = {F(1, 4): -2, F(1, 2): -1, F(2): 1, F(4): 2, F(1, 8): -3, F(1): 0}
assert sum(p * lg[p / c] for p, c in zip(pq_, pc_)) == F(7, 8)
assert sum(-p * lg[c] for p, c in zip(pq_, pc_)) == F(21, 8) and sum(-p * lg[p] for p in pq_) == F(14, 8)
mix = [F(3, 8), F(3, 8), F(1, 8), F(1, 8)]
cl = math.fsum(float(p) * math.log2(float(p) / 0.25) for p in mix)
js = 0.75 * math.fsum(0.5 * math.log2(0.5 / float(m_)) for m_ in mix[:2]) + 0.25 * math.fsum(0.5 * math.log2(0.5 / float(m_)) for m_ in mix[2:])
chk(cl, '0.18872'); chk(js, '0.81128'); assert abs(1 - js - cl) < 1e-12
on_page()
