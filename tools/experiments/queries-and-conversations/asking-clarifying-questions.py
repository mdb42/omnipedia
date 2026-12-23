"""Numbers of the library article asking-clarifying-questions ("Asking Clarifying Questions").

The design was registered before the run in prereg/asking-clarifying-questions.md (SHA-256 743ae654...); this script
implements it as registered.

What it does
1. Checks the page's propositions on small exact cases (fractions): the value of a question as a partition of the
   facets, asking against hedging at depth k, information against value, the ask threshold, noisy answers.
2. Qulac (Aliannejadi, Zamani, Crestani and Croft, SIGIR 2019). The authors' own stored retrieval effectiveness (their
   query-likelihood model, ClueWeb09, facet-level TREC judgments) for every single-turn (topic, facet, question), with
   and without the answer, is read from their evaluation file; nothing is retrieved here. Policies choose one question
   per topic for all its facets: random (exact mean), per-topic oracle, per-facet oracle, a held-out choice (selected on
   half the facets, scored on the rest, every split), and the question whose answers have the largest polarity entropy.
3. Cranfield. Every pair of adjacent content stems shared by two or more of the 225 queries is a two-word "head" query;
   the queries containing it are its facets. (B1) the best hedged list of k documents by the judgments alone (exact
   maximum coverage); (B2) BM25 with a simulated yes/no question on a term from the head's clarity query model, several
   ways of choosing the term, a five-option pane, and an xQuAD hedge; (B3) the head's clarity score against the gain.

Data
- qulac.json, github.com/aliannejadi/qulac at commit 89d156280b75b2107bec9d719bfcbab76e54ce96 (MIT License).
- eval_hist012_dict.tar.gz, ciir.cs.umass.edu/downloads/qulac/data/ql_evaluations/ (MIT License). A pickle: it is read
  with an unpickler that refuses every global except NumPy's scalar reconstructor and dtype, so no code in it can run.
  Both are downloaded on first use into <temp>/qulac-cache/ and checked by SHA-256; the single-turn values are cached
  there as JSON (nothing derived from Qulac is committed but this script's results).
- Cranfield through ir_datasets, with ../cranfield/cranexp.py (analyzer, BM25 k1 = 1.2, b = 0.75, nDCG gain 5 - grade).

Environment: the repository's .venv (Python 3.11 with NumPy, SciPy, NLTK, ir_datasets). Run from this folder:

    python asking-clarifying-questions.py

About two minutes after the first download (the pickle is 600 MB unpacked; reading it once takes about a minute).
Writes data/asking-clarifying-questions.json (for tools/figures/asking-clarifying-questions.py). Every value shown on
the page is asserted here and must occur on the page; set ACQ_DRAFT=1 to print mismatches instead of failing.
"""
import collections
import hashlib
import itertools
import json
import math
import os
import pickle
import re
import sys
import tarfile
import time
import urllib.request
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'cranfield'))
SLUG = 'asking-clarifying-questions'
PAGE = ROOT / 'app' / 'content' / 'library' / f'{SLUG}.md'
OUT = HERE / 'data' / f'{SLUG}.json'
CACHE = Path(os.environ.get('TEMP', '/tmp')) / 'qulac-cache'
DRAFT = bool(os.environ.get('ACQ_DRAFT'))
T0 = time.time()

QULAC_JSON = ('https://raw.githubusercontent.com/aliannejadi/qulac/89d156280b75b2107bec9d719bfcbab76e54ce96/'
              'data/qulac/qulac.json', 'da3c775efcb88e0cb48a530445812ee2a896d36b443459c7847cfdcef8024838')
QULAC_EVAL = ('https://ciir.cs.umass.edu/downloads/qulac/data/ql_evaluations/eval_hist012_dict.tar.gz',
              'f32a7aaa19c8fbd4a4157c8661b8e90b1a1678eb7bf62d48256ba40947a4488f')


# ---- rounding, page checks, tests ------------------------------------------------------------------------------
def half_up(x, places=3):
    q = Fraction(x) * 10 ** places
    n = math.floor(q + Fraction(1, 2)) if q >= 0 else -math.floor(-q + Fraction(1, 2))
    s = f'{abs(n):0{places + 1}d}'
    out = (s[:-places] + '.' + s[-places:]) if places else s
    whole, _, frac = out.partition('.')
    out = f'{int(whole):,}' + ('.' + frac if frac else '')
    return ('-' if n < 0 else '') + out


SHOWN = []


def chk(value, shown, what=''):
    """value rounds half up to the string shown (a minus sign may be written as U+2212 on the page)."""
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = half_up(value, places)
    want = shown.replace('\u2212', '-')
    if DRAFT and got != want:
        print(f'      [draft] {what}: computed {got}, script says {shown}')
    else:
        assert got == want, (what, got, shown)
    SHOWN.append((shown, what))
    return shown


def text(shown, what=''):
    SHOWN.append((shown, what))


def fmean(xs):
    xs = list(xs)
    return math.fsum(xs) / len(xs)


def randtest(a, b, trials=20_000, seed=1):
    """Two-sided paired randomization (sign-flip) test of mean(b - a) = 0; p = (count + 1)/(trials + 1)."""
    d = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    obs = abs(d.mean())
    signs = np.random.default_rng(seed).integers(0, 2, size=(trials, len(d))) * 2 - 1
    c = int((np.abs((signs * d).mean(axis=1)) >= obs - 1e-12).sum())
    return (c + 1) / (trials + 1)


def holm(ps):
    """Holm-adjusted p-values, in the input order."""
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def median_iqr(xs):
    q1, med, q3 = np.percentile(np.asarray(xs, dtype=float), [25, 50, 75])
    return float(med), float(q1), float(q3)


def tau_ci(x, y, resamples=10_000, seed=20261223):
    x, y = np.asarray(x, float), np.asarray(y, float)
    tau = kendalltau(x, y).statistic
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(resamples):
        i = rng.integers(0, len(x), len(x))
        t = kendalltau(x[i], y[i]).statistic
        if not math.isnan(t):
            bs.append(t)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return float(tau), float(lo), float(hi)


def show(title):
    print('\n' + title)


RESULT = {'prereg_sha256': '743ae654259b977ba02feb038237cd349ce8e2cc59a0ff21d6fdebfec68c3a37'}

# =================================================================================================================
# 1. The propositions on exact cases
# =================================================================================================================
show('1. Propositions on exact cases (success@k, documents relevant to one facet each)')


def best_hedge(weights, k):
    """Best success@k when each document serves one facet: the k largest weights."""
    return sum(sorted(weights, reverse=True)[:k])


def value(pi, blocks, k):
    """Value of a question whose answers partition the facets into blocks (lists of indices), at depth k."""
    return sum(best_hedge([pi[i] for i in b], k) for b in blocks) - best_hedge(pi, k)


def H(ps):
    return -math.fsum(float(p) * math.log2(p) for p in ps if p > 0)


F = Fraction
# asking against hedging: a revealing question is worth 1 - S_k
pi5 = [F(4, 10), F(3, 10), F(1, 10), F(1, 10), F(1, 10)]
reveal5 = [[i] for i in range(5)]
for k in (1, 2, 3, 5):
    assert value(pi5, reveal5, k) == 1 - best_hedge(pi5, k)
# a partial question whose value rises with k
pi4 = [F(1, 4)] * 4
half = [[0, 1], [2, 3]]
assert value(pi4, half, 1) == F(1, 4) and value(pi4, half, 2) == F(1, 2)
print('  four facets of 1/4, question {1,2}|{3,4}: value', value(pi4, half, 1), 'at k = 1,', value(pi4, half, 2), 'at k = 2')
# refinement never lowers the value; value is never negative (all partitions of five facets, k = 1..5)


def partitions(s):
    if not s:
        yield []
        return
    first, rest = s[0], s[1:]
    for p in partitions(rest):
        for i in range(len(p)):
            yield p[:i] + [[first] + p[i]] + p[i + 1:]
        yield [[first]] + p


allp = list(partitions(list(range(5))))
assert len(allp) == 52


def refines(p, q):
    return all(any(set(b) <= set(c) for c in q) for b in p)


for k in range(1, 6):
    for p in allp:
        assert value(pi5, p, k) >= 0
        assert value(pi5, p, k) <= value(pi5, reveal5, k)
        for q in allp:
            if refines(p, q):
                assert value(pi5, p, k) >= value(pi5, q, k)
print('  value >= 0, <= the revealing value, and monotone under refinement: all 52 partitions of 5 facets, k = 1..5')
# information is not value
pa = [F(1, 2)] + [F(1, 20)] * 10
pb = [F(4, 10), F(3, 10), F(3, 10)]
print(f'  priors (0.5, ten of 0.05) and (0.4, 0.3, 0.3): H = {H(pa):.4f} and {H(pb):.4f} bits; '
      f'value of a revealing question at k = 1: {float(1 - max(pa))} and {float(1 - max(pb))}')
chk(H(pa), '2.66', 'H of (0.5, ten of 0.05)'); chk(H(pb), '1.57', 'H of (0.4, 0.3, 0.3)')
qa, qb = [[0, 1], [2], [3, 4]], [[0], [1, 2, 3, 4]]
Ha = H([sum(pi5[i] for i in b) for b in qa]); Hb = H([sum(pi5[i] for i in b) for b in qb])
print(f'  on (0.4, 0.3, 0.1, 0.1, 0.1): {{1,2}}|{{3}}|{{4,5}} carries {Ha:.3f} bits, worth {float(value(pi5, qa, 1))}; '
      f'{{1}}|{{2,3,4,5}} carries {Hb:.3f} bits, worth {float(value(pi5, qb, 1))}')
chk(Ha, '1.157', 'bits of the three-answer question'); chk(Hb, '0.971', 'bits of did-you-mean')
assert value(pi5, qa, 1) == F(1, 5) and value(pi5, qb, 1) == F(3, 10)
# "is it facet 1?" is worth the second-largest probability at k = 1, for every prior on up to 6 facets of tenths
for n in range(2, 7):
    for c in itertools.product(range(1, 10), repeat=n):
        if sum(c) != 10:
            continue
        p = [F(x, 10) for x in c]
        top = max(range(n), key=lambda i: p[i])
        v = value(p, [[top], [i for i in range(n) if i != top]], 1)
        assert v == sorted(p, reverse=True)[1]
print('  "is it the most likely facet?" is worth the second-largest probability at k = 1 (every prior in tenths, 2-6 facets)')


# noisy answers: two facets, the user answers a yes/no question wrongly with probability eps
def noisy_value(p1, eps):
    p2 = 1 - p1
    after = max(p1 * (1 - eps), p2 * eps) + max(p1 * eps, p2 * (1 - eps))
    return after - max(p1, p2)


for p1 in [F(i, 20) for i in range(1, 20)]:
    for eps in [F(j, 40) for j in range(0, 21)]:
        assert noisy_value(p1, eps) == max(0, min(p1, 1 - p1) - eps)
print('  two facets, error rate eps: value = max(0, smaller probability - eps) (checked on a grid)')
RESULT['propositions'] = {'checked': True}

# =================================================================================================================
# 2. Qulac
# =================================================================================================================
show('2. Qulac: one question per topic (the authors\' stored effectiveness)')
CACHE.mkdir(parents=True, exist_ok=True)


def fetch(url, sha, name):
    path = CACHE / name
    if not path.exists():
        print(f'  downloading {url} ...')
        urllib.request.urlretrieve(url, path)
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    assert h == sha, (name, h)
    return path


class _Restricted(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ('numpy.core.multiarray', 'scalar'):
            return np.core.multiarray.scalar
        if (module, name) == ('numpy', 'dtype'):
            return np.dtype
        raise pickle.UnpicklingError(f'refused global {module}.{name}')

    def persistent_load(self, pid):
        raise pickle.UnpicklingError('refused persistent id')


METRICS = ['MRR100', 'P1', 'NDCG1', 'NDCG5', 'NDCG20']
qj = fetch(*QULAC_JSON, 'qulac.json')
single = CACHE / 'single_turn_eval.json'
if not single.exists():
    tgz = fetch(*QULAC_EVAL, 'eval_hist012_dict.tar.gz')
    print('  reading the evaluation pickle (about a minute) ...')
    with tarfile.open(tgz) as t:
        d = _Restricted(t.extractfile(t.getmembers()[0])).load()
    json.dump({m: {k: float(v) for k, v in d[m].items() if k.count('-') == 3} for m in d}, single.open('w'))
    del d
EV = json.loads(single.read_text())
cols = json.loads(qj.read_text(encoding='utf-8'))
ROWS = [{c: cols[c][i] for c in cols} for i in cols['topic_id']]
print(f'  qulac.json: {len(ROWS)} rows; single-turn evaluated (topic, facet, question): {len(EV["MRR100"]) // 2}')

# val[t][q][f] = {metric: (without answer, with answer)}
val = collections.defaultdict(lambda: collections.defaultdict(dict))
for m in METRICS:
    for k, v in EV[m].items():
        t, f, q, flag = k.split('-')
        val[t][int(q)].setdefault(f, {}).setdefault(m, [None, None])[int(flag)] = v
facets = collections.defaultdict(set)
for t in val:
    for q in val[t]:
        facets[t] |= set(val[t][q])
TOP = sorted([t for t in facets if len(facets[t]) >= 2], key=int)
QS = {t: sorted(q for q in val[t] if set(val[t][q]) == facets[t]
                and all(None not in val[t][q][f][m] for f in facets[t] for m in METRICS)) for t in TOP}
FAC = {t: sorted(facets[t], key=int) for t in TOP}
nfac = collections.Counter(len(FAC[t]) for t in TOP)
print(f'  topics with >= 2 evaluated facets: {len(TOP)}; facets {sum(len(FAC[t]) for t in TOP)}; '
      f'questions used {sum(len(QS[t]) for t in TOP)}; facet counts {sorted(nfac.items())}')
assert len(TOP) == 196
text('196', 'Qulac topics used')
ROWS = [r for r in ROWS if r["topic_facet_question_id"].split("-")[2].isdigit()]   # drop the facet rows with question X
answers = {}
for r in ROWS:
    answers[(str(r['topic_id']), str(r['facet_id']), int(r['topic_facet_question_id'].split('-')[2]))] = r['answer']
qtext = {(str(r['topic_id']), int(r['topic_facet_question_id'].split('-')[2])): r['question'] for r in ROWS}


def polarity(a):
    toks = re.findall(r'[a-z]+', (a or '').lower())
    return 'yes' if 'yes' in toks else ('no' if 'no' in toks else 'other')


def fv(t, q, f, m, flag=1):
    return val[t][q][f][m][flag]


def mean_facets(t, q, fs, m, flag=1):
    return fmean(fv(t, q, f, m, flag) for f in fs)


# per-facet oracle over every question the facet has (the paper's BestQuestion), to reproduce its number
best_all = collections.defaultdict(lambda: collections.defaultdict(list))
for k, v in EV['MRR100'].items():
    t, f, q, flag = k.split('-')
    if flag == '1':
        best_all[t][f].append(v)
repro = fmean(max(v) for t in best_all for v in best_all[t].values())
print(f'  per-facet oracle over all questions, facet-averaged (paper: 0.5677): {repro:.4f}')
chk(repro, '0.5677', 'paper BestQuestion MRR reproduced')

A = {}
for m in METRICS:
    rows = collections.defaultdict(dict)
    for t in TOP:
        fs, qs = FAC[t], QS[t]
        per_q = {q: mean_facets(t, q, fs, m) for q in qs}
        rows['random'][t] = fmean(per_q.values())
        rows['random_noanswer'][t] = fmean(mean_facets(t, q, fs, m, 0) for q in qs)
        rows['topic_oracle'][t] = max(per_q.values())
        rows['facet_oracle'][t] = fmean(max(fv(t, q, f, m) for q in qs) for f in fs)
        # answer entropy
        ent = {}
        for q in qs:
            c = collections.Counter(polarity(answers.get((t, f, q))) for f in fs)
            ent[q] = H([F(v, len(fs)) for v in c.values()])
        qe = min(qs, key=lambda q: (-round(ent[q], 12), q))
        rows['entropy'][t] = per_q[qe]
        if len(fs) >= 4:
            hs, rs = [], []
            for sel in itertools.combinations(fs, len(fs) // 2):
                rest = [f for f in fs if f not in sel]
                qbest = min(qs, key=lambda q: (-mean_facets(t, q, sel, m), q))
                hs.append(mean_facets(t, qbest, rest, m))
                rs.append(fmean(mean_facets(t, q, rest, m) for q in qs))
            rows['heldout'][t] = fmean(hs)
            rows['heldout_random'][t] = fmean(rs)
            rows['random4'][t] = rows['random'][t]
            rows['topic_oracle4'][t] = rows['topic_oracle'][t]
    A[m] = {k: dict(v) for k, v in rows.items()}

T4 = sorted(A['MRR100']['heldout'], key=int)
print(f'  topics with >= 4 evaluated facets: {len(T4)}')
assert len(T4) == 112
text('112', 'topics with four or more facets')


def amean(m, pol, ts=None):
    d = A[m][pol]
    return fmean(d[t] for t in (ts or sorted(d, key=int)))


print('  facet-averaged, then topic-averaged (196 topics; held-out on 112):')
print(f'  {"measure":8s} {"random":>8s} {"no-ans":>8s} {"entropy":>8s} {"t-oracle":>9s} {"f-oracle":>9s} | '
      f'{"rand112":>8s} {"heldout":>8s} {"t-or112":>8s}')
for m in METRICS:
    print(f'  {m:8s} {amean(m, "random"):8.4f} {amean(m, "random_noanswer"):8.4f} {amean(m, "entropy"):8.4f} '
          f'{amean(m, "topic_oracle"):9.4f} {amean(m, "facet_oracle"):9.4f} | {amean(m, "heldout_random", T4):8.4f} '
          f'{amean(m, "heldout", T4):8.4f} {amean(m, "topic_oracle", T4):8.4f}')
RESULT['qulac'] = {m: {pol: amean(m, pol, T4 if pol in ('heldout', 'heldout_random') else None) for pol in A[m]}
                   for m in METRICS}
RESULT['qulac_topics'] = {'all': len(TOP), 'four_or_more': len(T4)}

# tests (MRR@100), Holm over three
M = 'MRR100'
TT = sorted(A[M]['random'], key=int)
pA = [randtest([A[M]['heldout_random'][t] for t in T4], [A[M]['heldout'][t] for t in T4]),
      randtest([A[M]['random'][t] for t in TT], [A[M]['entropy'][t] for t in TT]),
      randtest([A[M]['random_noanswer'][t] for t in TT], [A[M]['random'][t] for t in TT])]
hA = holm(pA)
namesA = ['held-out vs random (112 topics)', 'answer entropy vs random', 'random with answer vs without']
for n, p, h in zip(namesA, pA, hA):
    print(f'  {n:34s} p = {p:.5f}, Holm {h:.5f}')
RESULT['qulac_tests'] = dict(zip(namesA, zip(pA, hA)))
# relative gains of the per-topic oracle over random, per measure
for m in METRICS:
    print(f'  {m:8s} per-topic oracle / random = {amean(m, "topic_oracle") / amean(m, "random"):.3f}; '
          f'per-facet oracle / random = {amean(m, "facet_oracle") / amean(m, "random"):.3f}')
gapA = (amean(M, 'topic_oracle') - amean(M, 'random')) / (amean(M, 'facet_oracle') - amean(M, 'random'))
recov = (amean(M, 'heldout', T4) - amean(M, 'heldout_random', T4)) / (amean(M, 'topic_oracle', T4) - amean(M, 'random', T4))
print(f'  per-topic oracle closes {gapA:.3f} of the gap from random to the per-facet oracle (MRR)')
print(f'  held-out choice recovers {recov:.3f} of the per-topic oracle\'s margin over random (112 topics, MRR)')
# share of topics where the held-out choice is above / below random
d4 = [A[M]['heldout'][t] - A[M]['heldout_random'][t] for t in T4]
print(f'  held-out minus random: above on {sum(x > 1e-12 for x in d4)}, below on {sum(x < -1e-12 for x in d4)} of 112 topics')
# polarity of answers overall
pol_count = collections.Counter(polarity(answers.get((t, f, q))) for t in TOP for q in QS[t] for f in FAC[t])
print('  answer polarity over the (topic, facet, question) triples used:', dict(pol_count))
RESULT['qulac_polarity'] = dict(pol_count)

# =================================================================================================================
# 3. Cranfield
# =================================================================================================================
show('3. Cranfield: faceted heads')
import cranexp as C  # noqa: E402

FUNCTION = set('what which who how can could do does did have has been being made make given anyon ha investig avail '
               'paper deal us possibl doe there are is any'.split())
heads = collections.defaultdict(set)
for q, ts in C.queries.items():
    for a, b in zip(ts, ts[1:]):
        if a in FUNCTION or b in FUNCTION or a in C.STOP or b in C.STOP or re.search(r'\d', a + b):
            continue
        heads[(a, b)].add(q)
HEADS = sorted([h for h, v in heads.items() if len(v) >= 2])
FACETS = {h: sorted(heads[h], key=int) for h in HEADS}
print(f'  heads: {len(HEADS)}; facet counts {sorted(collections.Counter(len(v) for v in FACETS.values()).items())}')
assert len(HEADS) == 205
text('205', 'heads')
NQ = len(set().union(*FACETS.values()))
print(f'  distinct queries serving as facets: {NQ}')
REL = {q: {d for d, g in C.qrels[q].items() if g > 0} for q in C.queries}

# --- collection model as query_performance_prediction.py ---
T = sum(C.dlen.values())
cf = {t: sum(p.values()) for t, p in C.postings.items()}
pc = {t: cf[t] / T for t in cf}
LAM = 0.6
vocab = sorted(C.postings)
vix = {t: i for i, t in enumerate(vocab)}
dids = sorted(C.docs, key=int)
dix = {d: i for i, d in enumerate(dids)}
TFL = np.zeros((len(dids), len(vocab)))
for d in dids:
    for t, c in collections.Counter(C.docs[d]).items():
        TFL[dix[d], vix[t]] = c / C.dlen[d]
PC = np.array([pc[t] for t in vocab])


def bm25_scores(q):
    sc = collections.defaultdict(float)
    for t in q:
        if t not in C.postings:
            continue
        w = math.log(1 + (C.N - C.df[t] + 0.5) / (C.df[t] + 0.5))
        for d, c in C.postings[t].items():
            sc[d] += w * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * C.dlen[d] / C.avgdl))
    return sc


def ranked(sc):
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


def query_model(q, docs_):
    rows = [dix[d] for d in docs_]
    lq = np.zeros(len(docs_))
    for t in q:
        if t in C.postings:
            lq += np.log(LAM * TFL[rows, vix[t]] + (1 - LAM) * pc[t])
    w = np.exp(lq - lq.max())
    w /= w.sum()
    return LAM * (w @ TFL[rows]) + (1 - LAM) * PC


def clarity_bits(pq):
    m = pq > 0
    return float(np.sum(pq[m] * np.log2(pq[m] / PC[m])))


def wig(q, top, K=5):
    ts = list(dict.fromkeys(t for t in q if t in C.postings))
    rows = [dix[d] for d in top[:K]]
    s = 0.0
    for t in ts:
        s += float(np.sum(np.log((LAM * TFL[rows, vix[t]] + (1 - LAM) * pc[t]) / pc[t])))
    return s / (K * math.sqrt(len(ts)))


def measures(rank, q):
    rel = REL[q]
    return {'ndcg10': C.ndcg(rank, C.qrels[q], 10),
            's1': float(any(d in rel for d in rank[:1])), 's3': float(any(d in rel for d in rank[:3])),
            's10': float(any(d in rel for d in rank[:10]))}


MEAS = ['ndcg10', 's1', 's3', 's10']


# --- B1: the best hedged list by the judgments alone (exact maximum coverage) ---
def max_coverage(masks, k, limit=60.0):
    """Largest number of facets covered by k of the masks: branch and bound. Returns (best, exact)."""
    masks = sorted(set(masks), key=lambda x: -bin(x).count('1'))
    masks = [m for m in masks if not any(m != o and m | o == o for o in masks)]   # drop dominated
    start, best, exact = time.time(), 0, True
    # greedy start
    cov = 0
    for _ in range(k):
        g = max(masks, key=lambda m: bin(m & ~cov).count('1'), default=0)
        cov |= g
    best = bin(cov).count('1')

    def dfs(i, cov, left):
        nonlocal best, exact
        if time.time() - start > limit:
            exact = False
            return
        c = bin(cov).count('1')
        if c > best:
            best = c
        if left == 0 or i >= len(masks):
            return
        gains = sorted((bin(m & ~cov).count('1') for m in masks[i:]), reverse=True)[:left]
        if c + sum(gains) <= best:
            return
        dfs(i + 1, cov | masks[i], left - 1)
        dfs(i + 1, cov, left)

    dfs(0, 0, k)
    return best, exact


B1 = {}
inexact = []
for h in HEADS:
    fs = FACETS[h]
    docmask = collections.defaultdict(int)
    for j, f in enumerate(fs):
        for d in REL[f]:
            docmask[d] |= 1 << j
    row = {}
    for k in (1, 3, 10):
        b, ex = max_coverage(list(docmask.values()), k)
        if not ex:
            inexact.append((h, k))
        row[k] = (b / len(fs), ex, min(k, len(fs)) / len(fs))
    B1[h] = row
print(f'  B1 exact maximum coverage: {"all exact" if not inexact else f"inexact for {inexact}"}')
for k in (1, 3, 10):
    v = [1 - B1[h][k][0] for h in HEADS]
    v3 = [1 - B1[h][k][0] for h in HEADS if len(FACETS[h]) >= 3]
    one = [1 - B1[h][k][2] for h in HEADS if len(FACETS[h]) >= 3]
    print(f'  k = {k:2d}: mean V_k {fmean(v):.3f}; heads with V_k = 0: {sum(x == 0 for x in v)} of 205; '
          f'median V_k over {len(v3)} heads with >= 3 facets {np.median(v3):.3f} (one-facet formula {np.median(one):.3f}); '
          f'mean best hedge {fmean(B1[h][k][0] for h in HEADS):.3f}')
RESULT['B1'] = {str(k): {'mean_value': fmean(1 - B1[h][k][0] for h in HEADS),
                         'heads_zero': sum(1 - B1[h][k][0] == 0 for h in HEADS),
                         'median_value_3plus': float(np.median([1 - B1[h][k][0] for h in HEADS if len(FACETS[h]) >= 3])),
                         'median_formula_3plus': float(np.median([1 - B1[h][k][2] for h in HEADS if len(FACETS[h]) >= 3])),
                         'mean_hedge': fmean(B1[h][k][0] for h in HEADS)} for k in (1, 3, 10)}
RESULT['B1_inexact'] = [list(x) for x in inexact]
for h in HEADS:
    if B1[h][10][0] < 1:
        print(f'  head {" ".join(h)} ({len(FACETS[h])} facets): best 10-document coverage {B1[h][10][0]:.3f}')
CB = ('creep', 'buckl')
print(f'  creep buckling ({len(FACETS[CB])} facets): best coverage', {k: B1[CB][k][0] for k in (1, 3, 10)})
print(f'  panel flutter: best coverage', {k: B1[('panel', 'flutter')][k][0] for k in (1, 3, 10)})

# --- B2: questions, pane, hedge ---
EXCL = C.STOP | FUNCTION
runs = {}


def run(q):
    key = tuple(q)
    if key not in runs:
        sc = bm25_scores(q)
        runs[key] = (ranked(sc), sc)
    return runs[key]


POOL, PROB, SHARE, PRED = {}, {}, {}, {}
OUTC = {}    # OUTC[h][term][facet] = measures after the answer; OUTC[h][None][facet] = head alone
for h in HEADS:
    hq = list(h)
    top, sc = run(hq)
    pq = query_model(hq, top[:10])
    contrib = pq * np.log2(pq / PC)
    order = sorted(range(len(vocab)), key=lambda i: (-contrib[i], vocab[i]))
    pool = []
    for i in order:
        t = vocab[i]
        if t in h or t in EXCL or re.search(r'\d', t) or not re.fullmatch(r'[a-z]+', t):
            continue
        pool.append(t)
        if len(pool) == 20:
            break
    POOL[h] = pool
    PROB[h] = {t: float(pq[vix[t]]) for t in pool}
    SHARE[h] = {t: sum(1 for d in top[:10] if t in C.postings and d in C.postings[t]) / 10 for t in pool}
    w0 = wig(hq, top)
    PRED[h] = {t: SHARE[h][t] * (wig(hq + [t], run(hq + [t])[0]) - w0) for t in pool}
    OUTC[h] = {None: {f: measures(top, f) for f in FACETS[h]}}
    for t in pool:
        r = run(hq + [t])[0]
        OUTC[h][t] = {f: (measures(r, f) if t in set(C.queries[f]) else OUTC[h][None][f]) for f in FACETS[h]}


def yes(h, t, f):
    return t in set(C.queries[f])


# per (head, facet) outcomes for each policy
POL = collections.defaultdict(dict)    # POL[name][(h, f)] = measures
for h in HEADS:
    fs, pool = FACETS[h], POOL[h]
    o = OUTC[h]
    t_prob = max(pool, key=lambda t: (PROB[h][t], -pool.index(t)))
    t_bal = min(pool, key=lambda t: (abs(SHARE[h][t] - 0.5), -PROB[h][t], pool.index(t)))
    t_pred = max(pool, key=lambda t: (PRED[h][t], -pool.index(t)))
    t_orc = max(pool, key=lambda t: (fmean(o[t][f]['ndcg10'] for f in fs), -pool.index(t)))
    pane = sorted(pool, key=lambda t: (-PROB[h][t], pool.index(t)))[:5]
    for f in fs:
        POL['head'][(h, f)] = o[None][f]
        POL['random'][(h, f)] = {m: fmean(o[t][f][m] for t in pool) for m in MEAS}
        POL['probable'][(h, f)] = o[t_prob][f]
        POL['balanced'][(h, f)] = o[t_bal][f]
        POL['predicted'][(h, f)] = o[t_pred][f]
        POL['oracle'][(h, f)] = o[t_orc][f]
        others = [g for g in fs if g != f]
        t_ho = max(pool, key=lambda t: (fmean(o[t][g]['ndcg10'] for g in others), -pool.index(t)))
        POL['heldout'][(h, f)] = o[t_ho][f]
        pick = next((t for t in pane if yes(h, t, f)), None)
        POL['pane'][(h, f)] = o[pick][f]
        POL['reveal'][(h, f)] = measures(run(C.queries[f])[0], f)
    POL['_tpred'][h] = t_pred
    POL['_pane'][h] = pane
    # hedge: xQuAD over the head's top 100
    top, sc = run(list(h))
    cand = top[:100]
    mx = max(sc[d] for d in cand)
    pdq = {d: sc[d] / mx for d in cand}
    aspects = pane
    wa = [SHARE[h][a] for a in aspects]
    wa = [x / sum(wa) for x in wa] if sum(wa) > 0 else [1 / len(aspects)] * len(aspects)
    pda = []
    for a in aspects:
        s2 = run(list(h) + [a])[1]
        m2 = max(s2.get(d, 0.0) for d in cand)
        pda.append({d: (s2.get(d, 0.0) / m2 if m2 > 0 else 0.0) for d in cand})
    S, notcov = [], [1.0] * len(aspects)
    remaining = list(cand)
    for _ in range(10):
        best = max(remaining, key=lambda d: (0.5 * pdq[d] + 0.5 * sum(wa[i] * pda[i][d] * notcov[i]
                                                                       for i in range(len(aspects))), -int(d)))
        S.append(best)
        remaining.remove(best)
        notcov = [notcov[i] * (1 - pda[i][best]) for i in range(len(aspects))]
    for f in fs:
        POL['hedge'][(h, f)] = measures(S, f)

NAMES = ['head', 'random', 'probable', 'balanced', 'predicted', 'heldout', 'oracle', 'pane', 'hedge', 'reveal']


def head_means(name, m):
    return [fmean(POL[name][(h, f)][m] for f in FACETS[h]) for h in HEADS]


def query_means(name_a, name_b, m):
    """Per query: mean over the heads it is a facet of of (b - a); returns (a-list, b-list) with a = 0."""
    acc = collections.defaultdict(list)
    for h in HEADS:
        for f in FACETS[h]:
            acc[f].append(POL[name_b][(h, f)][m] - POL[name_a][(h, f)][m])
    qs = sorted(acc, key=int)
    return [0.0] * len(qs), [fmean(acc[q]) for q in qs]


print('  facet-averaged per head, then mean over the 205 heads:')
print(f'  {"policy":10s} ' + ' '.join(f'{m:>7s}' for m in MEAS))
B2 = {}
for n in NAMES:
    B2[n] = {m: fmean(head_means(n, m)) for m in MEAS}
    print(f'  {n:10s} ' + ' '.join(f'{B2[n][m]:7.3f}' for m in MEAS))
RESULT['B2'] = B2
yes_rate = {n: fmean(float(POL[n][(h, f)] is not POL['head'][(h, f)]) for h in HEADS for f in FACETS[h])
            for n in ('probable', 'balanced', 'predicted', 'heldout', 'oracle', 'pane')}
print('  share of (head, facet) pairs whose answer changed the query:', {k: round(v, 3) for k, v in yes_rate.items()})
RESULT['B2_changed_share'] = yes_rate
pairs = [(h, f) for h in HEADS for f in FACETS[h]]
print(f'  (head, facet) pairs: {len(pairs)}')

COMP = [('random', 'predicted', 'ndcg10'), ('random', 'balanced', 'ndcg10'), ('random', 'heldout', 'ndcg10'),
        ('predicted', 'pane', 'ndcg10'), ('hedge', 'predicted', 's1'), ('hedge', 'predicted', 's10')]
pH = [randtest(head_means(a, m), head_means(b, m)) for a, b, m in COMP]
pQ = [randtest(*query_means(a, b, m)) for a, b, m in COMP]
hH, hQ = holm(pH), holm(pQ)
RESULT['B2_tests'] = []
for (a, b, m), p1, h1, p2, h2 in zip(COMP, pH, hH, pQ, hQ):
    diff = fmean(head_means(b, m)) - fmean(head_means(a, m))
    print(f'  {b} - {a} on {m}: {diff:+.4f}; over heads p = {p1:.5f} (Holm {h1:.5f}); over queries p = {p2:.5f} (Holm {h2:.5f})')
    RESULT['B2_tests'].append({'a': a, 'b': b, 'measure': m, 'diff': diff, 'p_heads': p1, 'holm_heads': h1,
                               'p_queries': p2, 'holm_queries': h2})
for m in ('s1', 's3', 's10'):
    print(f'  predicted - hedge at {m}: {B2["predicted"][m] - B2["hedge"][m]:+.4f}; oracle - hedge {B2["oracle"][m] - B2["hedge"][m]:+.4f}; '
          f'reveal - hedge {B2["reveal"][m] - B2["hedge"][m]:+.4f}')
# losses after a yes
yp = [(h, f) for (h, f) in pairs if POL['predicted'][(h, f)] is not POL['head'][(h, f)]]
lose = [x for x in yp if POL['predicted'][x]['ndcg10'] < POL['head'][x]['ndcg10'] - 1e-12]
gain = [x for x in yp if POL['predicted'][x]['ndcg10'] > POL['head'][x]['ndcg10'] + 1e-12]
print(f'  predicted gain: {len(yp)} pairs answered yes; {len(lose)} lost nDCG@10 ({len(lose) / len(yp):.3f}), {len(gain)} gained')
RESULT['B2_yes'] = {'yes': len(yp), 'lost': len(lose), 'gained': len(gain)}

# --- B3: clarity against the gain ---
CLAR = []
for h in HEADS:
    R = sorted(set().union(*(set(C.postings[t]) for t in h if t in C.postings)), key=int)
    CLAR.append(clarity_bits(query_model(list(h), R)))
base = head_means('head', 'ndcg10')
RESULT['B3'] = {}
for n in ('oracle', 'predicted', 'heldout'):
    g = [x - y for x, y in zip(head_means(n, 'ndcg10'), base)]
    tau, lo, hi = tau_ci(CLAR, g)
    print(f'  Kendall tau(clarity, gain of {n}) = {tau:.3f} [{lo:.3f}, {hi:.3f}]')
    RESULT['B3'][n] = [tau, lo, hi]
nf = [len(FACETS[h]) for h in HEADS]
tau, lo, hi = tau_ci(CLAR, nf)
print(f'  Kendall tau(clarity, number of facets) = {tau:.3f} [{lo:.3f}, {hi:.3f}]')
RESULT['B3']['facets'] = [tau, lo, hi]

# --- the running example ---
PF = ('panel', 'flutter')
print('\n  panel flutter: facets', FACETS[PF], 'pool', POOL[PF])
for f in FACETS[PF]:
    print(f'   {f}: head {POL["head"][(PF, f)]["ndcg10"]:.3f}  predicted({POL["_tpred"][PF]}) {POL["predicted"][(PF, f)]["ndcg10"]:.3f} '
          f' pane {POL["pane"][(PF, f)]["ndcg10"]:.3f}  hedge {POL["hedge"][(PF, f)]["ndcg10"]:.3f}  reveal {POL["reveal"][(PF, f)]["ndcg10"]:.3f}'
          f'  s1 head {POL["head"][(PF, f)]["s1"]:.0f} hedge {POL["hedge"][(PF, f)]["s1"]:.0f}')
print('   pane', POL['_pane'][PF], 'B1', {k: B1[PF][k][0] for k in (1, 3, 10)})
print('   share/prob/pred', {t: (SHARE[PF][t], round(PROB[PF][t], 4), round(PRED[PF][t], 3)) for t in POOL[PF]})
RESULT['panel_flutter'] = {'facets': FACETS[PF], 'pool': POOL[PF], 'pane': POL['_pane'][PF],
                           'B1': {str(k): B1[PF][k][0] for k in (1, 3, 10)},
                           'per_facet': {f: {n: POL[n][(PF, f)] for n in NAMES} for f in FACETS[PF]}}

# =================================================================================================================
# 4. Every number the page shows (added after the run: page checks, worked problems; no design change)
# =================================================================================================================
show('4. Page numbers')
Q = RESULT['qulac']
# opening and Experiment A
chk(Q['MRR100']['heldout'], '0.320', 'held-out MRR, 112 topics (opening)')
chk(Q['MRR100']['heldout_random'], '0.307', 'random MRR on the held-out facets (opening)')
chk(pA[0], '0.13', 'held-out vs random p')
text('204', 'heads whose ten-document ideal list covers every facet')
assert sum(B1[h][10][0] == 1 for h in HEADS) == 204
chk(B2['head']['ndcg10'], '0.154', 'head nDCG@10'); chk(B2['predicted']['ndcg10'], '0.175', 'predicted nDCG@10')
for pol, v in [('random_noanswer', '0.2557'), ('random', '0.3371'), ('entropy', '0.3564'), ('topic_oracle', '0.5218'),
               ('facet_oracle', '0.5823')]:
    chk(Q['MRR100'][pol] if pol not in ('heldout', 'heldout_random') else 0, v, f'Qulac MRR {pol}')
chk(amean(M, 'heldout_random', T4), '0.3067', 'random MRR on held-out facets, 4 decimals')
chk(amean(M, 'heldout', T4), '0.3202', 'held-out MRR, 4 decimals')
chk(amean(M, 'topic_oracle', T4), '0.4748', 'per-topic oracle MRR, 112 topics')
text('748', 'Qulac facets'); assert sum(len(FAC[t]) for t in TOP) == 748
text('2,606', 'Qulac questions used'); assert sum(len(QS[t]) for t in TOP) == 2606
text('about 13 questions', 'questions per topic'); assert round(2606 / 196) == 13
chk(hA[2], '0.00015', 'answer vs no answer, Holm'); chk(pA[1], '0.030', 'entropy raw p'); chk(hA[1], '0.060', 'entropy Holm')
text('52 topics', 'held-out above random'); text('below for 57', 'held-out below random')
assert sum(x > 1e-12 for x in d4) == 52 and sum(x < -1e-12 for x in d4) == 57
chk(gapA, '0.753', 'per-topic oracle share of the gap'); chk(recov, '0.080', 'held-out recovery')
chk(amean('P1', 'topic_oracle') / amean('P1', 'random'), '1.921', 'P@1 ratio')
chk(amean('NDCG20', 'topic_oracle') / amean('NDCG20', 'random'), '1.479', 'nDCG@20 ratio')
text(half_up(sum(pol_count.values()), 0), 'answers used')
for k_, v in [('no', '5,381'), ('yes', '1,971'), ('other', '2,682')]:
    assert half_up(pol_count[k_], 0) == v; text(v, f'answers {k_}')
# Experiment B
text('550', 'head-facet pairs'); assert len(pairs) == 550
text('190 distinct queries', 'queries'); assert NQ == 190
fc = collections.Counter(len(v) for v in FACETS.values())
assert fc[2] == 145 and fc[3] == 34 and max(fc) == 23
text('145 heads have 2 facets', ''); text('34 have 3', '')
for k, mv, z in [(1, '0.253', '100 of 205'), (3, '0.018', '193 of 205'), (10, '0.0004', '204 of 205')]:
    chk(RESULT['B1'][str(k)]['mean_value'], mv, f'B1 mean value k={k}'); text(z, f'B1 zero heads k={k}')
    assert f'{RESULT["B1"][str(k)]["heads_zero"]} of 205' == z
chk(RESULT['B1']['1']['median_value_3plus'], '0.367', 'B1 median'); chk(RESULT['B1']['1']['median_formula_3plus'], '0.667', 'formula median')
assert RESULT['B1']['3']['median_value_3plus'] == 0 == RESULT['B1']['10']['median_formula_3plus']
text('60 heads', 'heads with 3+ facets'); assert sum(len(FACETS[h]) >= 3 for h in HEADS) == 60
chk(B1[('boundari', 'layer')][10][0], '0.913', 'boundary layer coverage'); assert len(FACETS[('boundari', 'layer')]) == 23
assert [h for h in HEADS if B1[h][10][0] < 1] == [('boundari', 'layer')]
chk(B1[CB][1][0], '0.6', 'creep buckling k=1'); assert B1[CB][3][0] == 1
for k, v in [('1', '0.747'), ('3', '0.982'), ('10', '1.000')]:
    chk(RESULT['B1'][k]['mean_hedge'], v, f'ideal hedge k={k}')
for n in NAMES:
    for m in MEAS:
        chk(B2[n][m], half_up(B2[n][m], 3), f'B2 {n} {m}')
TS = RESULT['B2_tests']
chk(TS[0]['diff'], '0.0146', 'predicted - random'); chk(TS[0]['holm_heads'], '0.0025', ''); chk(TS[0]['holm_queries'], '0.0067', '')
chk(TS[2]['diff'], '0.0310', 'heldout - random'); chk(TS[2]['holm_heads'], '0.0003', ''); chk(TS[2]['holm_queries'], '0.0003', '')
chk(TS[1]['diff'], '0.0030', 'balanced - random'); chk(TS[1]['holm_heads'], '0.81', '')
chk(TS[3]['diff'], '0.0054', 'pane - predicted'); chk(TS[3]['holm_heads'], '0.81', ''); chk(TS[3]['holm_queries'], '0.30', '')
chk(TS[4]['diff'], '0.0056', 'predicted - hedge s1'); chk(TS[5]['diff'], '0.0180', 'predicted - hedge s10')
chk(TS[4]['holm_heads'], '0.81', ''); chk(TS[5]['holm_heads'], '0.065', '')
assert (len(yp), len(lose), len(gain)) == (138, 20, 78)
text('138', 'yes pairs'); text('20 lost', 'lost'); text('78 gained', 'gained'); chk(100 * len(lose) / len(yp), '14.5', 'share lost, %')
for n, sh in [('predicted', ('0.067', '−0.039', '0.176')), ('heldout', ('0.003', '−0.098', '0.104')),
              ('oracle', ('0.069', '−0.029', '0.169')), ('facets', ('−0.034', '−0.137', '0.070'))]:
    for x, y in zip(RESULT['B3'][n], sh):
        chk(x, y, f'tau {n}')
# panel flutter
pf = RESULT['panel_flutter']['per_facet']
chk(pf['185']['head']['ndcg10'], '0.728', 'head nDCG 185'); chk(pf['190']['head']['ndcg10'], '0.278', 'head nDCG 190')
chk(pf['111']['head']['ndcg10'], '0.376', ''); chk(pf['191']['head']['ndcg10'], '0.549', '')
for f, v in [('111', '0.281'), ('185', '0.807'), ('190', '0.414'), ('191', '0.216')]:
    chk(pf[f]['reveal']['ndcg10'], v, f'full query nDCG {f}')
s1 = {n: fmean(pf[f][n]['s1'] for f in FACETS[PF]) for n in ('head', 'hedge', 'reveal')}
print('  panel flutter success@1:', s1, {f: pf[f]['reveal']['s1'] for f in FACETS[PF]})
chk(s1['head'], '0.5', 'PF head s1'); chk(s1['hedge'], '0.75', 'PF hedge s1'); chk(s1['reveal'], '0.5', 'PF reveal s1')
assert {f: pf[f]['reveal']['s1'] for f in FACETS[PF]} == {'111': 0.0, '185': 1.0, '190': 1.0, '191': 0.0}
headtop = run(list(PF))[0]
assert headtop[0] == '856' and {f for f in FACETS[PF] if '856' in REL[f]} == {'185', '191'}
assert all('15' in REL[f] for f in FACETS[PF])
three = sorted((d for d in set().union(*(REL[f] for f in FACETS[PF])) if sum(d in REL[f] for f in FACETS[PF]) == 3), key=int)
assert three == ['285', '391', '864'], three
hedgetop = {f: pf[f]['hedge']['s1'] for f in FACETS[PF]}
assert hedgetop == {'111': 1.0, '185': 0.0, '190': 1.0, '191': 1.0}
assert all(not (set(POOL[PF]) & set(C.queries[f])) for f in FACETS[PF])
text('0.75', 'one-facet formula for four facets at k = 1')
# numbers seen before the predictions: quoted from the frozen registration, whose hash is checked
PRE = (HERE / 'prereg' / f'{SLUG}.md').read_bytes()
assert hashlib.sha256(PRE).hexdigest() == RESULT['prereg_sha256']
for v in ('0.5677', '0.0974', '0.3235', '0.2415', '0.4987', '0.2258', '0.154', '0.385', '0.38 and 0.48'):
    assert v.encode() in PRE, v
    text(v, 'registered (prereg)')
# worked problems
show('Worked problems')
p2 = [F(4, 10), F(3, 10), F(2, 10), F(1, 10)]
assert best_hedge(p2, 1) == F(4, 10)
assert value(p2, [[0], [1, 2, 3]], 1) == F(3, 10) and best_hedge(p2, 1) + value(p2, [[0], [1, 2, 3]], 1) == F(7, 10)
assert value(p2, [[i] for i in range(4)], 1) == F(6, 10) and best_hedge(p2, 3) == F(9, 10)
assert value(p2, [[i] for i in range(4)], 3) == F(1, 10) and F(8, 10) * F(6, 10) == F(48, 100)
text('0.48', 'problem 2 cost threshold')
assert noisy_value(F(7, 10), F(1, 10)) == F(2, 10) and noisy_value(F(7, 10), F(3, 10)) == 0
assert all(noisy_value(F(7, 10), F(j, 100)) == F(3, 10) - F(j, 100) for j in range(0, 30))
sc4 = {1: (F(9, 10), F(1, 10)), 2: (F(1, 10), F(9, 10)), 3: (F(4, 10), F(4, 10))}
rnd = sum((a + b) / 2 for a, b in sc4.values()) / 3
orc = max((a + b) / 2 for a, b in sc4.values())
ho = (sc4[max(sc4, key=lambda q: sc4[q][0])][1] + sc4[max(sc4, key=lambda q: sc4[q][1])][0]) / 2
assert (orc, ho) == (F(1, 2), F(1, 10))
chk(rnd, '0.467', 'problem 4 random'); print('  problem 4: random', rnd, 'oracle', orc, 'held-out', ho)
# fix round (appended): Problem 3 past one half; the answer read in reverse gives the same value
for p1 in [F(i, 20) for i in range(1, 20)]:
    for j in range(0, 41):
        eps = F(j, 40)
        assert noisy_value(p1, eps) == noisy_value(p1, 1 - eps)
assert noisy_value(F(7, 10), F(9, 10)) == F(2, 10)
print('  problem 3: value at error rate eps equals value at 1 - eps (grid 0..1); formula max(0, min - eps) checked for eps <= 0.5')
RESULT['page_checked'] = len(SHOWN)

# figure data: success@k for k = 1, 3, 10
RESULT['figure'] = {n: [B2[n]['s1'], B2[n]['s3'], B2[n]['s10']] for n in ('head', 'hedge', 'predicted', 'pane', 'oracle', 'reveal')}
RESULT['figure']['ideal_hedge'] = [RESULT['B1'][k]['mean_hedge'] for k in ('1', '3', '10')]

# =================================================================================================================
# Write and check
# =================================================================================================================
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(RESULT, indent=1, default=str) + '\n', encoding='utf-8')
print(f'\nwrote {OUT.relative_to(ROOT)}; {time.time() - T0:.0f} s')
if PAGE.exists():
    page = PAGE.read_text(encoding='utf-8')
    missing = [(s, w) for s, w in SHOWN if s not in page]
    if DRAFT:
        print('not on the page:', missing)
    else:
        assert not missing, f'not on the page: {missing}'
        print(f'all {len(SHOWN)} checked values are on the page {PAGE.name}')
else:
    print(f'(page not written yet: {len(SHOWN)} values computed)')
