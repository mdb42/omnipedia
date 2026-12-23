"""Retrieval from an agent's memory on LongMemEval_S: the experiment and every number of the library article
`memory-for-language-model-agents` (app/content/library/memory-for-language-model-agents.md).

A memory is a session; each question's candidates are its own haystack sessions (38 to 62); the gold set is its
`answer_session_ids`. The 30 abstention questions (ids ending `_abs`) have no evidence and are left out: 470
questions. The query is the question text alone. Nothing is generated and no judge is used: every measure is
whether the evidence sessions come back.

Data, features and encoder: agentmem.py (LongMemEval_S cleaned at a pinned revision, checked by size and SHA-256;
the site's MiniLM).

Scorers
  relevance   exact (distinct query words present, grep-like), bm25 (k1 = 1.2, b = 0.75), dense-mean (cosine with the
              mean of the session's turn vectors), dense-max (the best turn's cosine); a turn's vector is the mean
              of its 254-piece windows
  ages        days (minute resolution) from the session's timestamp to question_date; the 1,305 sessions dated
              later on the question's own day (up to 0.99 days after its timestamp) get age 0; power law uses
              t = age + 1 day (no log 0)
  recency     exp: 0.5 ** (age / h); pow1: ACT-R base level B = ln t^-d (creation only); powM: B = ln sum_j t_j^-d
              over the creation and every later session (strictly later timestamp) of the same haystack that shares
              a kept entity with it
  combiner    mm: minmax(rel) + w * minmax(rec), per question (a constant vector becomes 0); rrf:
              1/(60 + rank(rel)) + w/(60 + rank(rec)), average ranks for ties
  grids       h in {1, 7, 30, 90, 365} days, d in {0.3, 0.5, 0.7}, w in {0, 0.1, 0.25, 0.5, 1} (w = 0 is
              relevance alone)
Link-following in advance (personalized PageRank over a question's sessions)
  graphs      entity: W_ij = sum of idf over kept entities shared by i and j, idf = ln(N / df) within the question;
              knn: each session's 5 nearest by cosine of session mean vectors (weight = cosine, clipped at 0),
              symmetrized by the larger weight
  walk        fan-normalized: rows of W divided by their sums (a session with no edge keeps its activation by a
              self-loop); unnormalized: W / (largest row sum); r = (1 - c) p + c X r, damping c = probability of
              following an edge, in {0.15, 0.5, 0.85}; p over the top m in {3, 5} of the seed ranking,
              proportional to their min-max seed scores (ties for the m-th place by haystack position)
  score       minmax(seed) + beta * minmax(r), beta in {0.1, 0.25, 0.5, 1}
Link-following at query time
  rm3         BM25 first pass; feedback sessions fb in {5, 10} weighted by their BM25 scores (normalized to sum 1);
              P(w|R) = sum_d weight_d tf(w, d) / |d|; the top T in {10, 20} stems (ties by stem), renormalized;
              query model lambda * qtf/|q| + (1 - lambda) * P(w|R), lambda in {0.3, 0.5, 0.7}; rescored by BM25 with
              these term weights
  second hop  BM25 with the question plus the kept entities of the top 1 or 3 first-pass sessions (their words
              analyzed like the question's), ranked by the second search alone
Measures (tie-aware: the expectation over a random order of tied sessions): Recall@5 (primary), Recall@10, MRR of the
first gold session, all gold in the top 5 and 10. Supersession (knowledge-update questions, two gold sessions each):
P(the newer gold session above the older), ties at random.
Tuning and tests: 30 seeded splits (seeds 0-29) of the 470 questions, 30% dev (rounded half up per type) and 70% test,
stratified by question type. Every arm picks its setting on dev by mean Recall@5 (then MRR, then grid order) and is
scored on test; medians and interquartile ranges (linear interpolation) over the 30 splits. A question's value in an
arm is its mean over the splits where it was a test question; paired two-sided sign-flip randomization tests over
the 470 questions (10,000 flips, numpy default_rng(0)), p = (b + 1) / 10,001; Holm's correction over the ten
preregistered tests (M/PREREG.md, fixed before the full run) and separately over the five per-type tests.

Python: the repository .venv (3.11; NumPy, onnxruntime), PYTHONIOENCODING=utf-8. Run from anywhere:
    python tools/experiments/knowledge-stores/memory-for-language-model-agents.py            # compute, write data/, check
    python tools/experiments/knowledge-stores/memory-for-language-model-agents.py --check    # page check from data/
    python tools/experiments/knowledge-stores/memory-for-language-model-agents.py --smoke 20 # 20 questions, types in turn
First run about an hour (encoding about 276,000 turn windows on four threads); later runs read the caches in
<system temp>/agent-memory-cache/.
"""
import json
import math
import os
import random
import sys
import time
from collections import Counter, defaultdict
from fractions import Fraction as Fr
from pathlib import Path

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import agentmem as A  # noqa: E402

OUT = HERE / 'data' / 'memory-for-language-model-agents.json'
PAGE = ROOT / 'app' / 'content' / 'library' / 'memory-for-language-model-agents.md'
SEEDS = range(30)
DEV_SHARE = Fr(3, 10)
K1, B = 1.2, 0.75
HALF_LIVES = (1, 7, 30, 90, 365)
DECAYS = (0.3, 0.5, 0.7)
WEIGHTS = (0.1, 0.25, 0.5, 1)          # with w = 0, relevance alone, as its own row
RRF_K = 60
GRAPHS = ('entity', 'knn')
KNN = 5
PPR_M = (3, 5)
DAMPING = (0.15, 0.5, 0.85)
FANS = ('fan', 'nofan')
BETAS = (0.1, 0.25, 0.5, 1)
RM3_FB = (5, 10)
RM3_TERMS = (10, 20)
RM3_LAMBDA = (0.3, 0.5, 0.7)
HOP_TOP = (1, 3)
PERMUTATIONS = 10000
PERM_SEED = 0
TYPES = ('single-session-user', 'single-session-assistant', 'single-session-preference', 'multi-session',
         'knowledge-update', 'temporal-reasoning')
SHORT = {'single-session-user': 'ssu', 'single-session-assistant': 'ssa', 'single-session-preference': 'ssp',
         'multi-session': 'ms', 'knowledge-update': 'ku', 'temporal-reasoning': 'tr'}
MEASURES = ('r@5', 'r@10', 'mrr', 'all@5', 'all@10')
RELS = ('exact', 'bm25', 'dense-mean', 'dense-max')
FAMILY = {'exact': 'exact', 'bm25': 'bm25', 'dense-mean': 'dense', 'dense-max': 'dense'}
PARAPHRASE_BELOW = Fr(1, 2)
log = A.log


# ---- configurations -------------------------------------------------------------------------------------------
def q1_configs():
    """(rel, rec, param, w, comb); relevance-alone rows have rec 'none'. Then the recency-only references."""
    out = []
    for rel in RELS:
        out.append((rel, 'none', None, 0, 'none'))
        for comb in ('mm', 'rrf'):
            for rec, params in (('exp', HALF_LIVES), ('pow1', DECAYS), ('powM', DECAYS)):
                for p in params:
                    for w in WEIGHTS:
                        out.append((rel, rec, p, w, comb))
    out.append(('recency', 'age', None, 0, 'none'))
    for d in DECAYS:
        out.append(('recency', 'powM', d, 0, 'none'))
    return out


Q1 = q1_configs()
Q1_INDEX = {c: i for i, c in enumerate(Q1)}
PPR = [(g, m, c, fan, beta) for fan in FANS for g in GRAPHS for m in PPR_M for c in DAMPING for beta in BETAS]
QT = [('rm3', fb, t, lam) for fb in RM3_FB for t in RM3_TERMS for lam in RM3_LAMBDA] + \
     [('hop', k, None, None) for k in HOP_TOP]


# ---- per-question pieces ----------------------------------------------------------------------------------------
def minmax(x):
    x = np.asarray(x, dtype=np.float64)
    lo, hi = x.min(), x.max()
    return (x - lo) / (hi - lo) if hi > lo else np.zeros_like(x)


def avg_rank(x):
    """Ranks, 1 = largest, ties sharing their average rank."""
    x = np.asarray(x, dtype=np.float64)
    order = np.argsort(-x, kind='stable')
    sv = x[order]
    r = np.empty(len(x))
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and sv[j + 1] == sv[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r


def bm25_terms(terms, tfs, lens):
    """(len(terms), N): each term's BM25 contribution in each session, statistics over these sessions."""
    N = len(tfs)
    avg = sum(lens) / N
    norm = np.array([K1 * (1 - B + B * L / avg) for L in lens])
    out = np.zeros((len(terms), N))
    for i, t in enumerate(terms):
        tf = np.array([d.get(t, 0) for d in tfs], dtype=np.float64)
        df = int((tf > 0).sum())
        if df == 0:
            continue
        idf = math.log(1 + (N - df + 0.5) / (df + 0.5))
        out[i] = idf * tf * (K1 + 1) / (tf + norm)
    return out


def bm25(qweights, tfs, lens):
    terms = sorted(qweights)
    if not terms:
        return np.zeros(len(tfs))
    w = np.array([qweights[t] for t in terms])
    return w @ bm25_terms(terms, tfs, lens)


def top_order(scores):
    """Indices best first; ties by haystack position."""
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))


class Question:
    def __init__(self, q, feats, keep, sess_vec, turn_best, qvec):
        self.id, self.type, self.text = q['id'], q['type'], q['question']
        self.keys = q['keys']
        n = self.n = len(self.keys)
        gold = set(q['gold_ids'])
        self.gold = np.array([i for i, s in enumerate(q['session_ids']) if s in gold])
        qd = A.parse_date(q['date'])
        self.stamps = [A.parse_date(s) for s in q['dates']]
        raw_age = np.array([(qd - t).total_seconds() / 86400 for t in self.stamps])
        self.clipped = int((raw_age < 0).sum())
        self.age = np.maximum(raw_age, 0.0)
        self.raw_age = raw_age
        F = [feats[k] for k in self.keys]
        tfs, lens = [f['tf'] for f in F], [f['len'] for f in F]
        self.tfs, self.lens = tfs, lens
        # relevance
        qwords = A.words(self.text)
        self.qwords = sorted(set(qwords))
        wsets = [set(f['words']) for f in F]
        self.wsets = wsets
        self.rel = {'exact': np.array([sum(w in ws for w in self.qwords) for ws in wsets], dtype=np.float64)}
        self.qtf = Counter(A.stem(w) for w in qwords)
        self.rel['bm25'] = bm25(self.qtf, tfs, lens)
        V = np.stack([sess_vec[k] for k in self.keys])
        self.V = V
        self.rel['dense-mean'] = (V @ qvec).astype(np.float64)
        self.rel['dense-max'] = np.array([float((turn_best[k] @ qvec).max()) for k in self.keys])
        # entities
        self.ents = [sorted(e for e in f['ents'] if e in keep) for f in F]
        # recency
        t = self.age + 1.0
        self.rec = {('age', None): -self.age}
        for h in HALF_LIVES:
            self.rec[('exp', h)] = 0.5 ** (self.age / h)
        later_sharing = []
        esets = [set(e) for e in self.ents]
        for i in range(n):
            later_sharing.append([j for j in range(n) if self.stamps[j] > self.stamps[i] and esets[i] & esets[j]])
        self.accesses = [1 + len(x) for x in later_sharing]
        for d in DECAYS:
            self.rec[('pow1', d)] = -d * np.log(t)
            self.rec[('powM', d)] = np.array([math.log(t[i] ** -d + sum(t[j] ** -d for j in later_sharing[i]))
                                              for i in range(n)])
        # graphs
        df = Counter(e for es in esets for e in es)
        idf = {e: math.log(n / c) for e, c in df.items()}
        We = np.zeros((n, n))
        for i in range(n):
            for j in range(i + 1, n):
                sh = esets[i] & esets[j]
                if sh:
                    We[i, j] = We[j, i] = math.fsum(idf[e] for e in sorted(sh))
        C = V @ V.T
        Wk = np.zeros((n, n))
        for i in range(n):
            sims = C[i].copy()
            sims[i] = -np.inf
            for j in sorted(range(n), key=lambda j: (-sims[j], j))[:KNN]:
                w = max(float(C[i, j]), 0.0)
                Wk[i, j] = max(Wk[i, j], w)
                Wk[j, i] = max(Wk[j, i], w)
        self.W = {'entity': We, 'knn': Wk}
        self._ppr = {}

    # scorers
    def q1_score(self, cfg):
        rel, rec, p, w, comb = cfg
        if rel == 'recency':
            return self.rec[(rec, p)]
        r = self.rel[rel]
        if rec == 'none':
            return r
        c = self.rec[(rec, p)]
        if comb == 'mm':
            return minmax(r) + w * minmax(c)
        return 1.0 / (RRF_K + avg_rank(r)) + w / (RRF_K + avg_rank(c))

    def propagator(self, graph, c, fan):
        key = (graph, c, fan)
        if key not in self._ppr:
            W = self.W[graph]
            n = self.n
            if fan == 'fan':
                rs = W.sum(1)
                P = np.where(rs[:, None] > 0, W / np.where(rs > 0, rs, 1)[:, None], np.eye(n))
                X = P.T
            else:
                lam = W.sum(1).max()
                X = W / lam if lam > 0 else np.zeros_like(W)
            self._ppr[key] = (1 - c) * np.linalg.inv(np.eye(n) - c * X)
        return self._ppr[key]

    def ppr_scores(self, seed, cfgs):
        s = minmax(seed)
        order = top_order(s)
        out = []
        for g, m, c, fan, beta in cfgs:
            p = np.zeros(self.n)
            top = order[:m]
            p[top] = s[top]
            if p.sum() <= 0:
                p[top] = 1.0
            p /= p.sum()
            r = self.propagator(g, c, fan) @ p
            out.append(s + beta * minmax(r))
        return np.array(out)

    def qt_scores(self):
        first = self.rel['bm25']
        order = top_order(first)
        out = []
        qlen = sum(self.qtf.values())
        for kind, a, b, lam in QT:
            if kind == 'rm3':
                fb = order[:a]
                wts = np.array([first[i] for i in fb])
                wts = wts / wts.sum() if wts.sum() > 0 else np.full(len(fb), 1 / len(fb))
                rm = defaultdict(float)
                for wt, i in zip(wts, fb):
                    L = self.lens[i]
                    if L == 0:
                        continue
                    for t, f in self.tfs[i].items():
                        rm[t] += wt * f / L
                top = sorted(rm.items(), key=lambda x: (-x[1], x[0]))[:b]
                z = sum(v for _, v in top)
                qm = defaultdict(float)
                if qlen:
                    for t, f in self.qtf.items():
                        qm[t] += lam * f / qlen
                for t, v in top:
                    qm[t] += (1 - lam) * v / z if z > 0 else 0.0
                out.append(bm25(qm, self.tfs, self.lens))
            else:
                ents = sorted({e for i in order[:a] for e in self.ents[i]})
                q2 = Counter(self.qtf)
                for e in ents:
                    q2.update(A.stem(w) for w in A.words(e))
                out.append(bm25(q2, self.tfs, self.lens))
        return np.array(out)


# ---- splits, selection, aggregation ----------------------------------------------------------------------------
def make_splits(types):
    """For each seed: a boolean dev mask, stratified by type (dev = 30% of each type, rounded half up)."""
    by = defaultdict(list)
    for i, t in enumerate(types):
        by[t].append(i)
    out = []
    for seed in SEEDS:
        rng = random.Random(seed)
        dev = np.zeros(len(types), dtype=bool)
        for t in sorted(by):
            idx = list(by[t])
            rng.shuffle(idx)
            k = math.floor(len(idx) * DEV_SHARE + Fr(1, 2))
            dev[idx[:k]] = True
        out.append(dev)
    return out


def choose(M, cands, dev):
    """The candidate row of M (rows, questions, measures) with the best dev mean Recall@5, then MRR, then order."""
    best, key = None, None
    for c in cands:
        r5 = round(float(M[c, dev, 0].mean()), 12)
        mrr = round(float(M[c, dev, 2].mean()), 12)
        if key is None or (r5, mrr) > key:
            best, key = c, (r5, mrr)
    return best


class Arm:
    """An arm: for each split, a matrix and the candidate rows; chosen on dev, scored on test."""

    def __init__(self, name, pick, splits, types, extra=None):
        self.name = name
        nq = len(types)
        self.chosen = []
        self.split_means = []                 # per split: {measure: overall test mean, type: {...}}
        sums = np.zeros((nq, len(MEASURES)))
        cnt = np.zeros(nq)
        na_sum, na_cnt = np.zeros(nq), np.zeros(nq)
        types = np.array(types)
        for s, dev in enumerate(splits):
            M, cands, NA, label = pick(s)
            c = choose(M, cands, dev)
            self.chosen.append(label(c))
            test = ~dev
            row = M[c]
            res = {m: float(row[test, k].mean()) for k, m in enumerate(MEASURES)}
            for t in TYPES:
                sel = test & (types == t)
                res[t] = {m: float(row[sel, k].mean()) for k, m in enumerate(MEASURES)} if sel.any() else None
            if NA is not None:
                ku = test & ~np.isnan(NA[c])
                res['newer_above'] = float(NA[c][ku].mean()) if ku.any() else None
                na_sum[ku] += NA[c][ku]
                na_cnt[ku] += 1
            self.split_means.append(res)
            sums[test] += row[test]
            cnt[test] += 1
        self.per_q = sums / np.maximum(cnt, 1)[:, None]
        self.tested = cnt
        self.per_q_na = np.where(na_cnt > 0, na_sum / np.maximum(na_cnt, 1), np.nan)

    def summary(self):
        out = {'chosen': {str(k): v for k, v in Counter(self.chosen).most_common()}}
        for m in MEASURES:
            out[m] = quart([r[m] for r in self.split_means])
        out['by_type'] = {t: {m: quart([r[t][m] for r in self.split_means if r[t] is not None]) for m in MEASURES}
                          for t in TYPES}
        na = [r.get('newer_above') for r in self.split_means if r.get('newer_above') is not None]
        if na:
            out['newer_above'] = quart(na)
        return out


def quart(vals):
    if not vals:
        return None
    v = np.array(vals, dtype=np.float64)
    return {'median': float(np.percentile(v, 50)), 'q1': float(np.percentile(v, 25)),
            'q3': float(np.percentile(v, 75))}


def randomization(d):
    d = np.asarray(d, dtype=np.float64)
    obs = abs(d.mean())
    rng = np.random.default_rng(PERM_SEED)
    b = 0
    for chunk in range(0, PERMUTATIONS, 2000):
        k = min(2000, PERMUTATIONS - chunk)
        signs = rng.choice([-1.0, 1.0], size=(k, len(d)))
        b += int(np.sum(np.abs((signs * d).mean(axis=1)) >= obs - 1e-12))
    return (b + 1) / (PERMUTATIONS + 1)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj = [0.0] * len(ps)
    run = 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def compare(a, b, mask=None):
    d = a.per_q[:, 0] - b.per_q[:, 0]
    if mask is not None:
        d = d[mask]
    return {'a': a.name, 'b': b.name, 'n': int(len(d)), 'mean_diff': float(d.mean()), 'p': randomization(d),
            'better': int((d > 1e-12).sum()), 'worse': int((d < -1e-12).sum()), 'same': int((abs(d) <= 1e-12).sum())}


# ---- main -------------------------------------------------------------------------------------------------------
def source(session_id):
    """The dataset's source of a session, read from its id (used only to define the control pool, never by a scorer):
    answer_* evidence, sharegpt_* and ultrachat_* public chats, anything else a simulated session of the same user."""
    for p in ('answer', 'sharegpt', 'ultrachat'):
        if session_id.startswith(p + '_'):
            return p
    return 'simulated'


def restrict(q):
    """The question with its haystack cut to the simulated-user sessions (evidence and simulated filler)."""
    keep = [i for i, s in enumerate(q['session_ids']) if source(s) not in ('sharegpt', 'ultrachat')]
    out = dict(q)
    for f in ('keys', 'session_ids', 'dates', 'has_answer_turns'):
        out[f] = [q[f][i] for i in keep]
    return out


def main(smoke=None, pool='all'):
    import psutil
    t_start = time.perf_counter()
    times = {}
    index, feats, vec = A.prepare()
    questions = index['questions']
    if smoke:   # the first questions of each type in turn, in file order, until `smoke`
        queues = {t: [q for q in questions if q['type'] == t] for t in TYPES}
        picked = []
        while len(picked) < smoke and any(queues.values()):
            for t in TYPES:
                if queues[t] and len(picked) < smoke:
                    picked.append(queues[t].pop(0))
        questions = picked
    src_share = {k: float(np.mean([sum(source(x) == k for x in q['session_ids']) / len(q['session_ids'])
                                   for q in questions])) for k in ('answer', 'simulated', 'sharegpt', 'ultrachat')}
    if pool == 'simulated':
        questions = [restrict(q) for q in questions]
    times['load'] = time.perf_counter() - t_start
    keep, edf = A.entity_filter(feats)
    # turn vectors (mean of windows, unit length) and session mean vectors (unit length)
    off, W = vec['offsets'], vec['vectors']
    need = sorted({k for q in questions for k in q['keys']})
    turn_unit = {}
    sess_vec, turn_best = {}, {}
    for k in need:
        rows = []
        for ti in index['session_turns'][k]:
            if ti not in turn_unit:
                v = W[off[ti]:off[ti + 1]].mean(0)
                turn_unit[ti] = v / max(np.linalg.norm(v), 1e-12)
            rows.append(turn_unit[ti])
        T = np.stack(rows)
        turn_best[k] = T
        m = T.mean(0)
        sess_vec[k] = m / max(np.linalg.norm(m), 1e-12)
    qvecs = A.encode_queries([q['question'] for q in questions])
    times['vectors'] = time.perf_counter() - t_start
    log('building questions')
    Qs = [Question(q, feats, keep, sess_vec, turn_best, qv) for q, qv in zip(questions, qvecs)]
    types = [q.type for q in Qs]
    nq = len(Qs)
    times['questions'] = time.perf_counter() - t_start

    # check of the proof: with one access per memory, exp (any h) and pow1 (any d) strictly decrease in age, so
    # they rank the sessions in the same order (equal ages tie under both)
    for q in Qs:
        order = np.argsort(q.age, kind='stable')
        a = q.age[order]
        for key, v in q.rec.items():
            if key[0] in ('exp', 'pow1', 'age'):
                vv = v[order]
                for k in range(len(a) - 1):
                    assert (vv[k + 1] < vv[k]) if a[k + 1] > a[k] else (vv[k + 1] == vv[k]), (q.id, key)
    n_rec = sum(1 for key in Qs[0].rec if key[0] in ('exp', 'pow1', 'age'))
    print(f'check passed: recency alone (age, exp at {len(HALF_LIVES)} half-lives, pow1 at {len(DECAYS)} decays: '
          f'{n_rec} scorers) strictly decreases in age, equal ages tie, so one order, in all {len(Qs)} questions')

    # Q1 measures
    log('Q1 measures')
    M1 = np.zeros((len(Q1), nq, len(MEASURES)))
    NA1 = np.full((len(Q1), nq), np.nan)
    ku_info = []
    for j, q in enumerate(Qs):
        S = np.array([q.q1_score(c) for c in Q1])
        m = A.measures(S, q.gold)
        for k, name in enumerate(MEASURES):
            M1[:, j, k] = m[name]
        if q.type == 'knowledge-update':
            g = sorted(q.gold, key=lambda i: q.stamps[i])
            NA1[:, j] = A.newer_above(S, g[-1], g[:-1])
            ku_info.append({'id': q.id, 'gold_ages': [float(q.age[i]) for i in g],
                            'gap_days': float(q.age[g[0]] - q.age[g[-1]])})
    times['q1'] = time.perf_counter() - t_start
    # consequence: fused by rank (rrf), exp and pow1 give identical rankings for every h, d and w
    for rel in RELS:
        for w in WEIGHTS:
            ref = M1[Q1_INDEX[(rel, 'exp', HALF_LIVES[0], w, 'rrf')]]
            for c in [(rel, 'exp', h, w, 'rrf') for h in HALF_LIVES] + [(rel, 'pow1', d, w, 'rrf') for d in DECAYS]:
                assert np.array_equal(M1[Q1_INDEX[c]], ref), c
    n_rrf = len(RELS) * len(WEIGHTS) * (len(HALF_LIVES) + len(DECAYS))
    print(f'check passed: rank fusion gives identical measures for every exp h and pow1 d ({n_rrf} rows, '
          f'{len(RELS)} relevance scorers x {len(WEIGHTS)} weights x {len(HALF_LIVES) + len(DECAYS)} settings) '
          f'on all {nq} questions')
    # and min-max normalization removes d from pow1: -d ln t -> (ln t_max - ln t) / (ln t_max - ln t_min)
    for rel in RELS:
        for w in WEIGHTS:
            ref = M1[Q1_INDEX[(rel, 'pow1', DECAYS[0], w, 'mm')]]
            for d in DECAYS[1:]:
                assert np.allclose(M1[Q1_INDEX[(rel, 'pow1', d, w, 'mm')]], ref, atol=1e-12), (rel, d, w)
    print(f'check passed: pow1 under min-max is the same for every d ({len(RELS) * len(WEIGHTS) * len(DECAYS)} rows, '
          f'{len(RELS)} relevance scorers x {len(WEIGHTS)} weights x {len(DECAYS)} decays) on all {nq} questions')

    splits = make_splits(types)
    def q1_arm(name, cands_fn):
        return Arm(name, lambda s: (M1, cands_fn(s), NA1, lambda c: Q1[c]), splits, types)

    def rel_rows(fam, recs):
        return [i for i, c in enumerate(Q1) if c[0] != 'recency' and FAMILY[c[0]] == fam and c[1] in recs]

    arms = {}
    for fam in ('exact', 'bm25', 'dense'):
        arms[f'{fam}'] = q1_arm(fam, lambda s, f=fam: rel_rows(f, ('none',)))
        for rec in ('exp', 'pow1', 'powM'):
            arms[f'{fam}+{rec}'] = q1_arm(f'{fam}+{rec}', lambda s, f=fam, r=rec: rel_rows(f, ('none', r)))
        arms[f'{fam}+any'] = q1_arm(f'{fam}+any', lambda s, f=fam: rel_rows(f, ('none', 'exp', 'pow1', 'powM')))
    arms['recency'] = q1_arm('recency', lambda s: [Q1_INDEX[('recency', 'age', None, 0, 'none')]])
    arms['recency-powM'] = q1_arm('recency-powM', lambda s: [Q1_INDEX[('recency', 'powM', d, 0, 'none')]
                                                             for d in DECAYS])
    # the dev-best relevance family of each split (relevance alone), and the arms built on it
    alone = [i for i, c in enumerate(Q1) if c[1] == 'none' and c[0] != 'recency']
    best_fam = [FAMILY[Q1[choose(M1, alone, dev)][0]] for dev in splits]
    for rec in ('none', 'exp', 'pow1', 'powM'):
        name = 'best-rel' if rec == 'none' else f'best-rel+{rec}'
        recs = ('none',) if rec == 'none' else ('none', rec)
        arms[name] = q1_arm(name, lambda s, r=recs: rel_rows(best_fam[s], r))
    allq1 = [i for i, c in enumerate(Q1) if c[0] != 'recency']
    arms['best-q1'] = q1_arm('best-q1', lambda s: allq1)
    best_q1 = [choose(M1, allq1, dev) for dev in splits]
    times['q1_arms'] = time.perf_counter() - t_start

    # Q2: PPR from each split's best Q1 configuration and from BM25 alone
    seeds = sorted(set(best_q1) | {Q1_INDEX[('bm25', 'none', None, 0, 'none')]})
    log(f'Q2 PPR over {len(seeds)} seed configurations')
    M2 = {c: np.zeros((len(PPR), nq, len(MEASURES))) for c in seeds}
    NA2 = {c: np.full((len(PPR), nq), np.nan) for c in seeds}
    MQ = np.zeros((len(QT), nq, len(MEASURES)))
    NAQ = np.full((len(QT), nq), np.nan)
    for j, q in enumerate(Qs):
        g = sorted(q.gold, key=lambda i: q.stamps[i])
        for c in seeds:
            S = q.ppr_scores(q.q1_score(Q1[c]), PPR)
            m = A.measures(S, q.gold)
            for k, name in enumerate(MEASURES):
                M2[c][:, j, k] = m[name]
            if q.type == 'knowledge-update':
                NA2[c][:, j] = A.newer_above(S, g[-1], g[:-1])
        S = q.qt_scores()
        m = A.measures(S, q.gold)
        for k, name in enumerate(MEASURES):
            MQ[:, j, k] = m[name]
        if q.type == 'knowledge-update':
            NAQ[:, j] = A.newer_above(S, g[-1], g[:-1])
        q._ppr.clear()
    times['q2'] = time.perf_counter() - t_start
    fan_rows = {f: [i for i, p in enumerate(PPR) if p[3] == f] for f in FANS}
    bm = Q1_INDEX[('bm25', 'none', None, 0, 'none')]

    def ppr_label(c0):
        return lambda c: (Q1[c0], PPR[c])

    arms['ppr-fan'] = Arm('ppr-fan', lambda s: (M2[best_q1[s]], fan_rows['fan'], NA2[best_q1[s]],
                                                 ppr_label(best_q1[s])), splits, types)
    arms['ppr-nofan'] = Arm('ppr-nofan', lambda s: (M2[best_q1[s]], fan_rows['nofan'], NA2[best_q1[s]],
                                                     ppr_label(best_q1[s])), splits, types)
    arms['ppr-any'] = Arm('ppr-any', lambda s: (M2[best_q1[s]], list(range(len(PPR))), NA2[best_q1[s]],
                                                 ppr_label(best_q1[s])), splits, types)
    arms['bm25-ppr-fan'] = Arm('bm25-ppr-fan', lambda s: (M2[bm], fan_rows['fan'], NA2[bm], ppr_label(bm)),
                               splits, types)
    arms['bm25-ppr-nofan'] = Arm('bm25-ppr-nofan', lambda s: (M2[bm], fan_rows['nofan'], NA2[bm], ppr_label(bm)),
                                 splits, types)
    arms['bm25-ppr'] = Arm('bm25-ppr', lambda s: (M2[bm], list(range(len(PPR))), NA2[bm], ppr_label(bm)),
                           splits, types)
    rm3_rows = [i for i, c in enumerate(QT) if c[0] == 'rm3']
    hop_rows = [i for i, c in enumerate(QT) if c[0] == 'hop']
    arms['rm3'] = Arm('rm3', lambda s: (MQ, rm3_rows, NAQ, lambda c: QT[c]), splits, types)
    arms['hop'] = Arm('hop', lambda s: (MQ, hop_rows, NAQ, lambda c: QT[c]), splits, types)
    arms['query-time'] = Arm('query-time', lambda s: (MQ, list(range(len(QT))), NAQ, lambda c: QT[c]),
                             splits, types)
    times['arms'] = time.perf_counter() - t_start

    # tests
    log('tests')
    primary = [('bm25', 'exact'), ('dense', 'bm25'), ('best-rel+exp', 'best-rel'),
               ('best-rel+pow1', 'best-rel+exp'), ('best-rel+powM', 'best-rel+exp'),
               ('ppr-fan', 'best-q1'), ('ppr-nofan', 'best-q1'), ('rm3', 'bm25'), ('hop', 'bm25'),
               ('bm25-ppr', 'query-time')]
    tests = [compare(arms[a], arms[b]) for a, b in primary]
    for t, p in zip(tests, holm([t['p'] for t in tests])):
        t['p_holm'] = p
        t['reject_0.05'] = p < 0.05
    tarr = np.array(types)
    # paraphrase: share of the question's words found (as whole words) in its gold sessions
    overlap = []
    for q in Qs:
        gw = set().union(*(q.wsets[i] for i in q.gold))
        overlap.append(Fr(sum(w in gw for w in q.qwords), len(q.qwords)) if q.qwords else Fr(1))
    para = np.array([o < PARAPHRASE_BELOW for o in overlap])
    secondary = [('best-rel+exp', 'best-rel', tarr == 'knowledge-update', 'knowledge-update'),
                 ('best-rel+exp', 'best-rel', tarr == 'temporal-reasoning', 'temporal-reasoning'),
                 ('best-rel+exp', 'best-rel', tarr == 'single-session-assistant', 'single-session-assistant'),
                 ('ppr-fan', 'best-q1', tarr == 'multi-session', 'multi-session'),
                 ('bm25', 'exact', para, 'paraphrased')]
    tests2 = []
    for a, b, mask, label in secondary:
        if mask.sum() == 0:
            continue
        t = compare(arms[a], arms[b], mask)
        t['subset'] = label
        tests2.append(t)
    for t, p in zip(tests2, holm([t['p'] for t in tests2])):
        t['p_holm'] = p
        t['reject_0.05'] = p < 0.05
    # per-type mean differences (descriptive) for the pairs of the hypotheses
    by_type = {}
    for a, b in [('best-rel+exp', 'best-rel'), ('best-rel+pow1', 'best-rel'), ('best-rel+powM', 'best-rel'),
                 ('ppr-fan', 'best-q1'), ('ppr-nofan', 'best-q1'), ('bm25-ppr', 'bm25'), ('rm3', 'bm25'),
                 ('hop', 'bm25'), ('bm25', 'exact'), ('dense', 'bm25')]:
        d = arms[a].per_q[:, 0] - arms[b].per_q[:, 0]
        by_type[f'{a} - {b}'] = {t: float(d[tarr == t].mean()) for t in TYPES if (tarr == t).any()}
        by_type[f'{a} - {b}']['paraphrased'] = float(d[para].mean()) if para.any() else None
        by_type[f'{a} - {b}']['not-paraphrased'] = float(d[~para].mean()) if (~para).any() else None
    times['tests'] = time.perf_counter() - t_start

    # Q3 supersession on fixed scorers (no tuning): mean over the knowledge-update questions
    ku = ~np.isnan(NA1[0])
    fixed = {}
    for name, cfg in [('exact', ('exact', 'none', None, 0, 'none')), ('bm25', ('bm25', 'none', None, 0, 'none')),
                      ('dense-mean', ('dense-mean', 'none', None, 0, 'none')),
                      ('dense-max', ('dense-max', 'none', None, 0, 'none')),
                      ('recency', ('recency', 'age', None, 0, 'none'))]:
        fixed[name] = float(NA1[Q1_INDEX[cfg], ku].mean()) if ku.any() else None
    q3_arms = {a: float(np.nanmean(arms[a].per_q_na[ku])) if ku.any() else None for a in arms}

    # running example. Rule: the first knowledge-update question in file order whose gold sessions get different
    # ranks under bm25, best-q1 and ppr-fan, each at the setting split 0 chose; rank = 1 + sessions scored strictly
    # higher (with the number tied, if any)
    q1c, (seedc, pprc) = arms['best-q1'].chosen[0], arms['ppr-fan'].chosen[0]
    example = None
    for q in Qs:
        if q.type != 'knowledge-update':
            continue
        sc = {'bm25': q.rel['bm25'], 'best-q1': q.q1_score(q1c),
              'ppr-fan': q.ppr_scores(q.q1_score(seedc), [pprc])[0]}
        g = sorted(q.gold, key=lambda i: q.stamps[i])
        ranks = {k: [(int((v > v[i]).sum()) + 1, int((v == v[i]).sum()) - 1) for i in g] for k, v in sc.items()}
        if len({tuple(r) for r in ranks.values()}) > 1:
            raw = next(x for x in questions if x['id'] == q.id)
            example = {'id': q.id, 'question': q.text, 'sessions': q.n,
                       'gold_dates': [raw['dates'][i] for i in g], 'question_date': raw['date'],
                       'gold_ages_days': [float(q.age[i]) for i in g],
                       'ranks_old_new': {k: [r[0] for r in v] for k, v in ranks.items()},
                       'tied_others': {k: [r[1] for r in v] for k, v in ranks.items()},
                       'settings_split0': {'best-q1': str(q1c), 'ppr-fan': str((seedc, pprc))},
                       'entities_gold': [q.ents[i] for i in g],
                       'gold_shared_entities': sorted(set(q.ents[g[0]]) & set(q.ents[g[1]]))}
            break
    nb_by_src, date_rank = defaultdict(list), defaultdict(list)
    for q, raw in zip(Qs, questions):
        deg = (q.W['entity'] > 0).sum(1)
        for i, sid in enumerate(raw['session_ids']):
            nb_by_src[source(sid)].append(int(deg[i]))
        order = sorted(range(q.n), key=lambda i: q.stamps[i])
        rank = {i: k / (q.n - 1) for k, i in enumerate(order)}
        date_rank[q.type].extend(rank[i] for i in q.gold)
    stats = {
        'questions': nq, 'types': dict(Counter(types)),
        'sessions_per_question': [int(min(q.n for q in Qs)), float(np.median([q.n for q in Qs])),
                                  int(max(q.n for q in Qs))],
        'candidate_sessions': int(sum(q.n for q in Qs)),
        'unique_sessions': len({k for q in Qs for k in q.keys}),
        'gold_per_type': {t: dict(Counter(len(q.gold) for q in Qs if q.type == t)) for t in TYPES},
        'clipped_ages': int(sum(q.clipped for q in Qs)),
        'clipped_gold': int(sum((q.raw_age[q.gold] < 0).sum() for q in Qs)),
        'max_future_days': float(max(-q.raw_age.min() for q in Qs)),
        'gold_age_median_by_type': {t: float(np.median([q.age[i] for q in Qs if q.type == t for i in q.gold]))
                                    for t in TYPES if t in types},
        'age_median_all': float(np.median(np.concatenate([q.age for q in Qs]))),
        'gold_duplicates': int(sum(1 for q in Qs for i in q.gold for j in range(q.n)
                                   if j not in set(q.gold) and q.keys[j] == q.keys[i])),
        'entities_raw': len(edf), 'entities_kept': len(keep), 'entity_df_cap': A.ENTITY_DF_MAX * len(feats),
        'all_sessions': len(feats),
        'entities_per_session_median': float(np.median([len(e) for q in Qs for e in q.ents])),
        'sessions_without_entity': int(sum(1 for q in Qs for e in q.ents if not e)),
        'accesses_median': float(np.median([a for q in Qs for a in q.accesses])),
        'accesses_mean': float(np.mean([a for q in Qs for a in q.accesses])),
        'entity_edges_median': float(np.median([int((q.W['entity'] > 0).sum() // 2) for q in Qs])),
        'entity_isolated_share': float(np.mean([((q.W['entity'] > 0).sum(1) == 0).mean() for q in Qs])),
        'turn_windows': int(len(W)), 'unique_turns': int(len(off) - 1),
        'paraphrased': int(para.sum()),
        'paraphrased_by_type': {t: int((para & (tarr == t)).sum()) for t in TYPES},
        'overlap_median': float(np.median([float(o) for o in overlap])),
        'dev_size': int(splits[0].sum()), 'test_size': int((~splits[0]).sum()),
        'best_family_counts': dict(Counter(best_fam)),
        'best_q1_counts': {str(Q1[c]): n for c, n in Counter(best_q1).most_common()},
        'pool': pool, 'source_share_full_haystack': src_share,
        'entity_neighbours_by_source': {k: float(np.mean(v)) for k, v in nb_by_src.items()},
        'gold_date_rank_by_type': {t: float(np.mean(v)) for t, v in date_rank.items()},
        'ku_gap_days_median': float(np.median([k['gap_days'] for k in ku_info])) if ku_info else None,
    }
    times['total'] = time.perf_counter() - t_start
    run = {'python': sys.version.split()[0], 'numpy': np.__version__,
           'peak_working_set_mb': psutil.Process().memory_info().peak_wset / 2 ** 20,
           'seconds': {k: round(v, 1) for k, v in times.items()}, 'smoke': smoke,
           'data': {'repo': A.REPO, 'revision': A.REV, 'file': A.NAME, 'bytes': A.SIZE, 'sha256': A.SHA256},
           'encoder': {'revision': A.MODEL_REVISION, 'window': A.WINDOW}}
    per_q = {'ids': [q.id for q in Qs], 'types': types,
             **{a: arms[a].per_q[:, [0, 3]].tolist() for a in ('exact', 'bm25', 'dense', 'best-q1')}}
    return {'_per_q': per_q, 'example': example, 'stats': stats, 'arms': {k: v.summary() for k, v in arms.items()}, 'tests': tests,
            'tests_by_type': tests2, 'diff_by_type': by_type,
            'q3': {'fixed': fixed, 'arms': q3_arms, 'ku_questions': int(ku.sum())}, 'run': run,
            'grids': {'q1': len(Q1), 'ppr': len(PPR), 'query_time': len(QT)}}


# ---- printing and the page check ------------------------------------------------------------------------------
def half_up(value, places):
    value = Fr(repr(float(value))) if not isinstance(value, Fr) else value
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    sign = '-' if value < 0 and k else ''
    return f'{sign}{whole:,}.{part:0{places}d}' if places else f'{sign}{whole:,}'


def fmt(qd, places=3):
    return f"{half_up(qd['median'], places)} [{half_up(qd['q1'], places)}, {half_up(qd['q3'], places)}]"


def report(res):
    st = res['stats']
    print('data', json.dumps(st, sort_keys=True))
    print('run', json.dumps(res['run'], sort_keys=True))
    print('example', json.dumps(res['example'], ensure_ascii=False))
    print('\narm: R@5 | R@10 | MRR | all@5 | all@10   (median [q1, q3] over the 30 test splits)')
    for name, a in res['arms'].items():
        print(f"{name:16s} " + ' | '.join(fmt(a[m]) for m in MEASURES))
    print('\nby type, R@5:')
    for name, a in res['arms'].items():
        print(f"{name:16s} " + ' | '.join(f"{SHORT[t]} {fmt(a['by_type'][t]['r@5'])}" for t in TYPES
                                          if a['by_type'][t]['r@5']))
    print('\nchosen settings:')
    for name, a in res['arms'].items():
        print(f"{name:16s} {a['chosen']}")
    print('\nprimary tests (R@5, per-question mean difference over test splits; Holm over 10):')
    for t in res['tests']:
        print(f"  {t['a']} - {t['b']}: {t['mean_diff']:+.4f} (better {t['better']}, worse {t['worse']}, same "
              f"{t['same']}), p {t['p']:.4f}, Holm {t['p_holm']:.4f}{' *' if t['reject_0.05'] else ''}")
    print('per-type tests (Holm over these):')
    for t in res['tests_by_type']:
        print(f"  [{t['subset']}, n={t['n']}] {t['a']} - {t['b']}: {t['mean_diff']:+.4f} (better {t['better']}, "
              f"worse {t['worse']}), p {t['p']:.4f}, Holm {t['p_holm']:.4f}{' *' if t['reject_0.05'] else ''}")
    print('\nmean R@5 difference by type:')
    for k, v in res['diff_by_type'].items():
        print(f'  {k}: ' + ', '.join(f'{t} {x:+.4f}' for t, x in v.items() if x is not None))
    print('\nQ3 supersession (P newer gold above older), knowledge-update questions:', res['q3']['ku_questions'])
    for k, v in res['q3']['fixed'].items():
        print(f'  fixed {k}: {v:.4f}' if v is not None else f'  fixed {k}: none')
    for k, v in res['q3']['arms'].items():
        print(f'  arm {k}: {v:.4f}' if v is not None else f'  arm {k}: none')
    for name, a in res['arms'].items():
        if 'newer_above' in a:
            print(f"  arm {name} per split: {fmt(a['newer_above'])}")


# Values the page prints: (path in the results, as shown). Filled in once the page exists.
PAGE_VALUES = [   # (path in the results, as shown[, scale]); the writer's list after fix round 2 (pagevalues-r2.txt)
    ('arms/exact/r@5/median', '0.846'),
    ('arms/exact/r@5/q1', '0.840'),
    ('arms/exact/r@5/q3', '0.850'),
    ('arms/exact/r@10/median', '0.920'),
    ('arms/exact/r@10/q1', '0.916'),
    ('arms/exact/r@10/q3', '0.923'),
    ('arms/exact/mrr/median', '0.847'),
    ('arms/exact/mrr/q1', '0.840'),
    ('arms/exact/mrr/q3', '0.849'),
    ('arms/exact/all@5/median', '0.747'),
    ('arms/exact/all@5/q1', '0.742'),
    ('arms/exact/all@5/q3', '0.754'),
    ('arms/exact/all@10/median', '0.856'),
    ('arms/exact/all@10/q1', '0.850'),
    ('arms/exact/all@10/q3', '0.862'),
    ('control_simulated_pool/arms/exact/r@5/median', '0.865'),
    ('control_simulated_pool/arms/exact/r@5/q1', '0.859'),
    ('control_simulated_pool/arms/exact/r@5/q3', '0.869'),
    ('arms/bm25/r@5/median', '0.925'),
    ('arms/bm25/r@5/q1', '0.920'),
    ('arms/bm25/r@5/q3', '0.931'),
    ('arms/bm25/r@10/median', '0.959'),
    ('arms/bm25/r@10/q1', '0.954'),
    ('arms/bm25/r@10/q3', '0.962'),
    ('arms/bm25/mrr/median', '0.919'),
    ('arms/bm25/mrr/q1', '0.915'),
    ('arms/bm25/mrr/q3', '0.924'),
    ('arms/bm25/all@5/median', '0.857'),
    ('arms/bm25/all@5/q1', '0.849'),
    ('arms/bm25/all@5/q3', '0.866'),
    ('arms/bm25/all@10/median', '0.920'),
    ('arms/bm25/all@10/q1', '0.912'),
    ('arms/bm25/all@10/q3', '0.924'),
    ('control_simulated_pool/arms/bm25/r@5/median', '0.936'),
    ('control_simulated_pool/arms/bm25/r@5/q1', '0.931'),
    ('control_simulated_pool/arms/bm25/r@5/q3', '0.941'),
    ('arms/dense/r@5/median', '0.929'),
    ('arms/dense/r@5/q1', '0.924'),
    ('arms/dense/r@5/q3', '0.934'),
    ('arms/dense/r@10/median', '0.972'),
    ('arms/dense/r@10/q1', '0.968'),
    ('arms/dense/r@10/q3', '0.975'),
    ('arms/dense/mrr/median', '0.916'),
    ('arms/dense/mrr/q1', '0.911'),
    ('arms/dense/mrr/q3', '0.920'),
    ('arms/dense/all@5/median', '0.863'),
    ('arms/dense/all@5/q1', '0.851'),
    ('arms/dense/all@5/q3', '0.875'),
    ('arms/dense/all@10/median', '0.942'),
    ('arms/dense/all@10/q1', '0.937'),
    ('arms/dense/all@10/q3', '0.948'),
    ('control_simulated_pool/arms/dense/r@5/median', '0.956'),
    ('control_simulated_pool/arms/dense/r@5/q1', '0.952'),
    ('control_simulated_pool/arms/dense/r@5/q3', '0.959'),
    ('arms/recency/r@5/median', '0.153'),
    ('arms/recency/r@5/q1', '0.147'),
    ('arms/recency/r@5/q3', '0.158'),
    ('arms/recency/r@10/median', '0.285'),
    ('arms/recency/r@10/q1', '0.278'),
    ('arms/recency/r@10/q3', '0.291'),
    ('arms/recency/mrr/median', '0.165'),
    ('arms/recency/mrr/q1', '0.163'),
    ('arms/recency/mrr/q3', '0.170'),
    ('arms/recency/all@5/median', '0.065'),
    ('arms/recency/all@5/q1', '0.061'),
    ('arms/recency/all@5/q3', '0.068'),
    ('arms/recency/all@10/median', '0.137'),
    ('arms/recency/all@10/q1', '0.131'),
    ('arms/recency/all@10/q3', '0.145'),
    ('control_simulated_pool/arms/recency/r@5/median', '0.279'),
    ('control_simulated_pool/arms/recency/r@5/q1', '0.272'),
    ('control_simulated_pool/arms/recency/r@5/q3', '0.285'),
    ('arms/best-q1/r@5/median', '0.931'),
    ('arms/best-q1/r@5/q1', '0.924'),
    ('arms/best-q1/r@5/q3', '0.937'),
    ('arms/best-q1/r@10/median', '0.970'),
    ('arms/best-q1/r@10/q1', '0.966'),
    ('arms/best-q1/r@10/q3', '0.973'),
    ('arms/best-q1/mrr/median', '0.918'),
    ('arms/best-q1/mrr/q1', '0.909'),
    ('arms/best-q1/mrr/q3', '0.924'),
    ('arms/best-q1/all@5/median', '0.868'),
    ('arms/best-q1/all@5/q1', '0.854'),
    ('arms/best-q1/all@5/q3', '0.886'),
    ('arms/best-q1/all@10/median', '0.941'),
    ('arms/best-q1/all@10/q1', '0.929'),
    ('arms/best-q1/all@10/q3', '0.945'),
    ('control_simulated_pool/arms/best-q1/r@5/median', '0.955'),
    ('control_simulated_pool/arms/best-q1/r@5/q1', '0.951'),
    ('control_simulated_pool/arms/best-q1/r@5/q3', '0.959'),
    ('arms/ppr-fan/r@5/median', '0.938'),
    ('arms/ppr-fan/r@5/q1', '0.933'),
    ('arms/ppr-fan/r@5/q3', '0.943'),
    ('arms/ppr-fan/r@10/median', '0.975'),
    ('arms/ppr-fan/r@10/q1', '0.971'),
    ('arms/ppr-fan/r@10/q3', '0.976'),
    ('arms/ppr-fan/mrr/median', '0.911'),
    ('arms/ppr-fan/mrr/q1', '0.900'),
    ('arms/ppr-fan/mrr/q3', '0.920'),
    ('arms/ppr-fan/all@5/median', '0.884'),
    ('arms/ppr-fan/all@5/q1', '0.878'),
    ('arms/ppr-fan/all@5/q3', '0.896'),
    ('arms/ppr-fan/all@10/median', '0.954'),
    ('arms/ppr-fan/all@10/q1', '0.949'),
    ('arms/ppr-fan/all@10/q3', '0.960'),
    ('control_simulated_pool/arms/ppr-fan/r@5/median', '0.960'),
    ('control_simulated_pool/arms/ppr-fan/r@5/q1', '0.957'),
    ('control_simulated_pool/arms/ppr-fan/r@5/q3', '0.965'),
    ('arms/ppr-nofan/r@5/median', '0.941'),
    ('arms/ppr-nofan/r@5/q1', '0.936'),
    ('arms/ppr-nofan/r@5/q3', '0.944'),
    ('arms/ppr-nofan/r@10/median', '0.976'),
    ('arms/ppr-nofan/r@10/q1', '0.973'),
    ('arms/ppr-nofan/r@10/q3', '0.981'),
    ('arms/ppr-nofan/mrr/median', '0.922'),
    ('arms/ppr-nofan/mrr/q1', '0.913'),
    ('arms/ppr-nofan/mrr/q3', '0.926'),
    ('arms/ppr-nofan/all@5/median', '0.889'),
    ('arms/ppr-nofan/all@5/q1', '0.884'),
    ('arms/ppr-nofan/all@5/q3', '0.896'),
    ('arms/ppr-nofan/all@10/median', '0.957'),
    ('arms/ppr-nofan/all@10/q1', '0.949'),
    ('arms/ppr-nofan/all@10/q3', '0.963'),
    ('control_simulated_pool/arms/ppr-nofan/r@5/median', '0.962'),
    ('control_simulated_pool/arms/ppr-nofan/r@5/q1', '0.957'),
    ('control_simulated_pool/arms/ppr-nofan/r@5/q3', '0.966'),
    ('arms/bm25-ppr/r@5/median', '0.940'),
    ('arms/bm25-ppr/r@5/q1', '0.936'),
    ('arms/bm25-ppr/r@5/q3', '0.947'),
    ('arms/bm25-ppr/r@10/median', '0.972'),
    ('arms/bm25-ppr/r@10/q1', '0.968'),
    ('arms/bm25-ppr/r@10/q3', '0.976'),
    ('arms/bm25-ppr/mrr/median', '0.914'),
    ('arms/bm25-ppr/mrr/q1', '0.894'),
    ('arms/bm25-ppr/mrr/q3', '0.925'),
    ('arms/bm25-ppr/all@5/median', '0.892'),
    ('arms/bm25-ppr/all@5/q1', '0.878'),
    ('arms/bm25-ppr/all@5/q3', '0.897'),
    ('arms/bm25-ppr/all@10/median', '0.951'),
    ('arms/bm25-ppr/all@10/q1', '0.946'),
    ('arms/bm25-ppr/all@10/q3', '0.954'),
    ('control_simulated_pool/arms/bm25-ppr/r@5/median', '0.956'),
    ('control_simulated_pool/arms/bm25-ppr/r@5/q1', '0.951'),
    ('control_simulated_pool/arms/bm25-ppr/r@5/q3', '0.958'),
    ('arms/rm3/r@5/median', '0.940'),
    ('arms/rm3/r@5/q1', '0.934'),
    ('arms/rm3/r@5/q3', '0.943'),
    ('arms/rm3/r@10/median', '0.974'),
    ('arms/rm3/r@10/q1', '0.970'),
    ('arms/rm3/r@10/q3', '0.975'),
    ('arms/rm3/mrr/median', '0.896'),
    ('arms/rm3/mrr/q1', '0.890'),
    ('arms/rm3/mrr/q3', '0.904'),
    ('arms/rm3/all@5/median', '0.901'),
    ('arms/rm3/all@5/q1', '0.894'),
    ('arms/rm3/all@5/q3', '0.909'),
    ('arms/rm3/all@10/median', '0.950'),
    ('arms/rm3/all@10/q1', '0.946'),
    ('arms/rm3/all@10/q3', '0.954'),
    ('control_simulated_pool/arms/rm3/r@5/median', '0.951'),
    ('control_simulated_pool/arms/rm3/r@5/q1', '0.946'),
    ('control_simulated_pool/arms/rm3/r@5/q3', '0.954'),
    ('arms/hop/r@5/median', '0.914'),
    ('arms/hop/r@5/q1', '0.908'),
    ('arms/hop/r@5/q3', '0.921'),
    ('arms/hop/r@10/median', '0.957'),
    ('arms/hop/r@10/q1', '0.951'),
    ('arms/hop/r@10/q3', '0.959'),
    ('arms/hop/mrr/median', '0.743'),
    ('arms/hop/mrr/q1', '0.728'),
    ('arms/hop/mrr/q3', '0.905'),
    ('arms/hop/all@5/median', '0.871'),
    ('arms/hop/all@5/q1', '0.861'),
    ('arms/hop/all@5/q3', '0.881'),
    ('arms/hop/all@10/median', '0.930'),
    ('arms/hop/all@10/q1', '0.927'),
    ('arms/hop/all@10/q3', '0.933'),
    ('control_simulated_pool/arms/hop/r@5/median', '0.918'),
    ('control_simulated_pool/arms/hop/r@5/q1', '0.914'),
    ('control_simulated_pool/arms/hop/r@5/q3', '0.921'),
    ('arms/recency-powM/r@5/median', '0.227'),
    ('tests/0/mean_diff', '0.0787'),
    ('tests/0/p_holm', '0.0010'),
    ('control_simulated_pool/tests/0/mean_diff', '0.0693'),
    ('control_simulated_pool/tests/0/p_holm', '0.0010'),
    ('tests/0/better', '105'),
    ('tests/0/worse', '23'),
    ('tests/0/same', '342'),
    ('tests/1/mean_diff', '0.0025'),
    ('tests/1/p_holm', '1.0000'),
    ('control_simulated_pool/tests/1/mean_diff', '0.0171'),
    ('control_simulated_pool/tests/1/p_holm', '0.2300'),
    ('tests/1/better', '41'),
    ('tests/1/worse', '53'),
    ('tests/1/same', '376'),
    ('tests/2/mean_diff', '0.0017'),
    ('tests/2/p_holm', '0.8636'),
    ('control_simulated_pool/tests/2/mean_diff', '-0.0026'),
    ('control_simulated_pool/tests/2/p_holm', '0.5103'),
    ('tests/2/better', '44'),
    ('tests/2/worse', '32'),
    ('tests/2/same', '394'),
    ('tests/3/mean_diff', '-0.0012'),
    ('tests/3/p_holm', '0.4565'),
    ('control_simulated_pool/tests/3/mean_diff', '0.0006'),
    ('control_simulated_pool/tests/3/p_holm', '0.8300'),
    ('tests/3/better', '19'),
    ('tests/3/worse', '44'),
    ('tests/3/same', '407'),
    ('tests/4/mean_diff', '0.0039'),
    ('tests/4/p_holm', '0.4098'),
    ('control_simulated_pool/tests/4/mean_diff', '0.0033'),
    ('control_simulated_pool/tests/4/p_holm', '0.8300'),
    ('tests/4/better', '44'),
    ('tests/4/worse', '30'),
    ('tests/4/same', '396'),
    ('tests/5/mean_diff', '0.0071'),
    ('tests/5/p_holm', '0.0016'),
    ('control_simulated_pool/tests/5/mean_diff', '0.0061'),
    ('control_simulated_pool/tests/5/p_holm', '0.0735'),
    ('tests/5/better', '69'),
    ('tests/5/worse', '25'),
    ('tests/5/same', '376'),
    ('tests/6/mean_diff', '0.0096'),
    ('tests/6/p_holm', '0.0010'),
    ('control_simulated_pool/tests/6/mean_diff', '0.0069'),
    ('control_simulated_pool/tests/6/p_holm', '0.0108'),
    ('tests/6/better', '64'),
    ('tests/6/worse', '12'),
    ('tests/6/same', '394'),
    ('tests/7/mean_diff', '0.0136'),
    ('tests/7/p_holm', '0.0595'),
    ('control_simulated_pool/tests/7/mean_diff', '0.0141'),
    ('control_simulated_pool/tests/7/p_holm', '0.0328'),
    ('tests/7/better', '39'),
    ('tests/7/worse', '22'),
    ('tests/7/same', '409'),
    ('tests/8/mean_diff', '-0.0118'),
    ('tests/8/p_holm', '0.6371'),
    ('control_simulated_pool/tests/8/mean_diff', '-0.0180'),
    ('control_simulated_pool/tests/8/p_holm', '0.1038'),
    ('tests/8/better', '36'),
    ('tests/8/worse', '43'),
    ('tests/8/same', '391'),
    ('tests/9/mean_diff', '0.0023'),
    ('tests/9/p_holm', '1.0000'),
    ('control_simulated_pool/tests/9/mean_diff', '0.0040'),
    ('control_simulated_pool/tests/9/p_holm', '0.8300'),
    ('tests/9/better', '44'),
    ('tests/9/worse', '38'),
    ('tests/9/same', '388'),
    ('tests_by_type/0/mean_diff', '-0.0026'),
    ('tests_by_type/0/p_holm', '0.9449'),
    ('control_simulated_pool/tests_by_type/0/mean_diff', '-0.0003'),
    ('control_simulated_pool/tests_by_type/0/p_holm', '1.0000'),
    ('tests_by_type/1/mean_diff', '0.0024'),
    ('tests_by_type/1/p_holm', '0.8087'),
    ('control_simulated_pool/tests_by_type/1/mean_diff', '-0.0024'),
    ('control_simulated_pool/tests_by_type/1/p_holm', '1.0000'),
    ('tests_by_type/2/mean_diff', '0.0000'),
    ('tests_by_type/2/p_holm', '1.0000'),
    ('control_simulated_pool/tests_by_type/2/mean_diff', '0.0000'),
    ('control_simulated_pool/tests_by_type/2/p_holm', '1.0000'),
    ('tests_by_type/3/mean_diff', '0.0201'),
    ('tests_by_type/3/p_holm', '0.0005'),
    ('control_simulated_pool/tests_by_type/3/mean_diff', '0.0145'),
    ('control_simulated_pool/tests_by_type/3/p_holm', '0.0052'),
    ('tests_by_type/4/mean_diff', '0.2757'),
    ('tests_by_type/4/p_holm', '0.0005'),
    ('control_simulated_pool/tests_by_type/4/mean_diff', '0.2685'),
    ('control_simulated_pool/tests_by_type/4/p_holm', '0.0005'),
    ('diff_by_type/bm25 - exact/paraphrased', '0.2757'),
    ('diff_by_type/bm25 - exact/not-paraphrased', '0.0547'),
    ('diff_by_type/bm25 - exact/single-session-preference', '0.3009'),
    ('diff_by_type/dense - bm25/single-session-preference', '0.1298'),
    ('diff_by_type/dense - bm25/single-session-user', '-0.0320'),
    ('diff_by_type/ppr-fan - best-q1/knowledge-update', '0.0071'),
    ('diff_by_type/ppr-fan - best-q1/temporal-reasoning', '0.0049'),
    ('diff_by_type/ppr-fan - best-q1/single-session-user', '-0.0026'),
    ('diff_by_type/ppr-fan - best-q1/single-session-assistant', '-0.0009'),
    ('diff_by_type/ppr-fan - best-q1/single-session-preference', '-0.0009'),
    ('diff_by_type/ppr-fan - best-q1/multi-session', '0.0201'),
    ('diff_by_type/ppr-nofan - best-q1/multi-session', '0.0264'),
    ('diff_by_type/hop - bm25/single-session-assistant', '-0.0688'),
    ('q3/fixed/exact', '0.556'),
    ('q3/fixed/bm25', '0.569'),
    ('q3/fixed/dense-mean', '0.431'),
    ('q3/fixed/dense-max', '0.444'),
    ('q3/fixed/recency', '1.000'),
    ('q3/arms/bm25+exp', '0.681'),
    ('q3/arms/bm25+pow1', '0.735'),
    ('q3/arms/bm25+powM', '0.493'),
    ('q3/arms/best-rel', '0.484'),
    ('q3/arms/best-rel+exp', '0.580'),
    ('q3/arms/best-q1', '0.477'),
    ('q3/arms/ppr-fan', '0.487'),
    ('stats/clipped_ages', '1,305'),
    ('stats/clipped_gold', '70'),
    ('stats/paraphrased', '51'),
    ('stats/all_sessions', '17,599'),
    ('stats/entities_per_session_median', '15'),
    ('stats/accesses_mean', '1.55'),
    ('stats/dev_size', '141'),
    ('stats/test_size', '329'),
    ('stats/questions', '470'),
    ('stats/sessions_per_question/0', '38'),
    ('stats/sessions_per_question/1', '47'),
    ('stats/sessions_per_question/2', '62'),
    ('example/sessions', '40'),
    ('example/gold_ages_days/0', '33.01'),
    ('example/gold_ages_days/1', '25.98'),
    ('stats/max_future_days', '0.99'),
    ('stats/source_share_full_haystack/answer', '4.0', 100),
    ('stats/source_share_full_haystack/simulated', '45.4', 100),
    ('stats/source_share_full_haystack/sharegpt', '25.6', 100),
    ('stats/source_share_full_haystack/ultrachat', '25.0', 100),
    ('stats/gold_date_rank_by_type/knowledge-update', '0.51'),
    ('stats/gold_date_rank_by_type/single-session-preference', '0.59'),
    ('stats/entity_isolated_share', '48', 100),
    ('control_simulated_pool/stats/sessions_per_question/0', '16'),
    ('control_simulated_pool/stats/sessions_per_question/2', '29'),
]


# Q4 values the page prints: (path in data/memory-for-language-model-agents-q4.json, as shown[, scale]).
Q4_PAGE_VALUES = [   # the writer's q4values.txt without single-digit values (they pass by presence alone)
    ('results/agent-bm25/r@5', '0.767'),
    ('results/agent-bm25/all@5', '0.617'),
    ('results/agent-bm25/by_type/single-session-user', '0.734'),
    ('results/agent-bm25/by_type/single-session-assistant', '0.929'),
    ('results/agent-bm25/by_type/single-session-preference', '0.767'),
    ('results/agent-bm25/by_type/multi-session', '0.711'),
    ('results/agent-bm25/by_type/knowledge-update', '0.674'),
    ('results/agent-bm25/by_type/temporal-reasoning', '0.820'),
    ('results/agent-bm25-filled/r@5', '0.947'),
    ('results/agent-bm25-filled/all@5', '0.894'),
    ('results/agent-bm25-filled/by_type/single-session-user', '0.984'),
    ('results/agent-bm25-filled/by_type/single-session-assistant', '0.964'),
    ('results/agent-bm25-filled/by_type/single-session-preference', '0.867'),
    ('results/agent-bm25-filled/by_type/multi-session', '0.934'),
    ('results/agent-bm25-filled/by_type/knowledge-update', '0.993'),
    ('results/agent-bm25-filled/by_type/temporal-reasoning', '0.926'),
    ('results/agent-bm25-first/r@5', '0.938'),
    ('results/agent-bm25-first/all@5', '0.870'),
    ('results/agent-bm25-first/by_type/single-session-user', '1.000'),
    ('results/agent-bm25-first/by_type/single-session-assistant', '1.000'),
    ('results/agent-bm25-first/by_type/single-session-preference', '0.900'),
    ('results/agent-bm25-first/by_type/multi-session', '0.912'),
    ('results/agent-bm25-first/by_type/knowledge-update', '0.993'),
    ('results/agent-bm25-first/by_type/temporal-reasoning', '0.881'),
    ('results/agent-exact/r@5', '0.763'),
    ('results/agent-exact/all@5', '0.600'),
    ('results/agent-exact/by_type/single-session-user', '0.766'),
    ('results/agent-exact/by_type/single-session-assistant', '0.911'),
    ('results/agent-exact/by_type/single-session-preference', '0.833'),
    ('results/agent-exact/by_type/multi-session', '0.696'),
    ('results/agent-exact/by_type/knowledge-update', '0.667'),
    ('results/agent-exact/by_type/temporal-reasoning', '0.797'),
    ('results/agent-exact-filled/r@5', '0.926'),
    ('results/agent-exact-filled/all@5', '0.857'),
    ('results/agent-exact-filled/by_type/single-session-user', '0.938'),
    ('results/agent-exact-filled/by_type/single-session-assistant', '0.982'),
    ('results/agent-exact-filled/by_type/single-session-preference', '0.933'),
    ('results/agent-exact-filled/by_type/multi-session', '0.904'),
    ('results/agent-exact-filled/by_type/knowledge-update', '0.972'),
    ('results/agent-exact-filled/by_type/temporal-reasoning', '0.890'),
    ('results/agent-exact-first/r@5', '0.887'),
    ('results/agent-exact-first/all@5', '0.815'),
    ('results/agent-exact-first/by_type/single-session-user', '0.953'),
    ('results/agent-exact-first/by_type/single-session-assistant', '1.000'),
    ('results/agent-exact-first/by_type/single-session-preference', '0.767'),
    ('results/agent-exact-first/by_type/multi-session', '0.841'),
    ('results/agent-exact-first/by_type/knowledge-update', '0.944'),
    ('results/agent-exact-first/by_type/temporal-reasoning', '0.843'),
    ('results/bm25/r@5', '0.925'),
    ('results/bm25/all@5', '0.857'),
    ('results/bm25/by_type/single-session-user', '0.984'),
    ('results/bm25/by_type/single-session-assistant', '1.000'),
    ('results/bm25/by_type/single-session-preference', '0.833'),
    ('results/bm25/by_type/multi-session', '0.890'),
    ('results/bm25/by_type/knowledge-update', '0.993'),
    ('results/bm25/by_type/temporal-reasoning', '0.877'),
    ('results/exact/r@5', '0.846'),
    ('results/exact/all@5', '0.749'),
    ('results/exact/by_type/single-session-user', '0.956'),
    ('results/exact/by_type/single-session-assistant', '0.993'),
    ('results/exact/by_type/single-session-preference', '0.532'),
    ('results/exact/by_type/multi-session', '0.776'),
    ('results/exact/by_type/knowledge-update', '0.945'),
    ('results/exact/by_type/temporal-reasoning', '0.811'),
    ('results/best-q1/r@5', '0.929'),
    ('results/best-q1/all@5', '0.868'),
    ('results/best-q1/by_type/single-session-user', '0.959'),
    ('results/best-q1/by_type/single-session-assistant', '1.000'),
    ('results/best-q1/by_type/single-session-preference', '0.937'),
    ('results/best-q1/by_type/multi-session', '0.898'),
    ('results/best-q1/by_type/knowledge-update', '0.981'),
    ('results/best-q1/by_type/temporal-reasoning', '0.881'),
    ('results/dense/r@5', '0.927'),
    ('results/dense/all@5', '0.862'),
    ('results/dense/by_type/single-session-user', '0.952'),
    ('results/dense/by_type/single-session-assistant', '1.000'),
    ('results/dense/by_type/single-session-preference', '0.963'),
    ('results/dense/by_type/multi-session', '0.893'),
    ('results/dense/by_type/knowledge-update', '0.978'),
    ('results/dense/by_type/temporal-reasoning', '0.877'),
    ('tests/0/n', '470'),
    ('tests/0/mean_diff', '-0.1573'),
    ('tests/0/better', '26'),
    ('tests/0/worse', '146'),
    ('tests/0/p_holm', '0.0007'),
    ('tests/1/n', '470'),
    ('tests/1/mean_diff', '-0.0832'),
    ('tests/1/better', '83'),
    ('tests/1/worse', '144'),
    ('tests/1/p_holm', '0.0007'),
    ('tests/2/n', '470'),
    ('tests/2/mean_diff', '0.0223'),
    ('tests/2/better', '32'),
    ('tests/2/p_holm', '0.0060'),
    ('tests/3/n', '470'),
    ('tests/3/mean_diff', '-0.1704'),
    ('tests/3/better', '21'),
    ('tests/3/worse', '149'),
    ('tests/3/p_holm', '0.0007'),
    ('tests/4/n', '470'),
    ('tests/4/mean_diff', '-0.1616'),
    ('tests/4/better', '58'),
    ('tests/4/worse', '162'),
    ('tests/4/p_holm', '0.0007'),
    ('tests/5/n', '121'),
    ('tests/5/mean_diff', '-0.1784'),
    ('tests/5/better', '12'),
    ('tests/5/worse', '55'),
    ('tests/5/p_holm', '0.0007'),
    ('tests/6/n', '150'),
    ('tests/6/mean_diff', '-0.1467'),
    ('tests/6/worse', '24'),
    ('tests/6/p_holm', '0.0007'),
    ('arms/bm25/ends/answer', '399'),
    ('arms/bm25/ends/budget', '71'),
    ('arms/bm25/malformed_calls', '61'),
    ('arms/bm25/named_fewer_than_k', '362'),
    ('arms/bm25/calls_mean', '6.60'),
    ('arms/bm25/searches_mean', '3.92'),
    ('arms/bm25/reads_mean', '1.17'),
    ('arms/bm25/named_mean', '2.35'),
    ('arms/exact/ends/answer', '418'),
    ('arms/exact/ends/budget', '52'),
    ('arms/exact/malformed_calls', '58'),
    ('arms/exact/named_fewer_than_k', '376'),
    ('arms/exact/calls_mean', '6.57'),
    ('arms/exact/searches_mean', '4.07'),
    ('arms/exact/reads_mean', '1.06'),
    ('arms/exact/named_mean', '2.28'),
    ('arms/bm25/seconds', '1,458'),
    ('arms/bm25/prompt_tokens', '7,511,552'),
    ('arms/bm25/completion_tokens', '102,959'),
    ('questions', '470'),
    ('concurrency', '32'),
    ('sampling/max_tokens', '512'),
]


def get(res, path):
    for p in path.split('/'):
        res = res[int(p)] if isinstance(res, list) else res[p]
    return res


def check_page(res):
    if not PAGE.exists():
        log(f'page not written yet ({PAGE.name}): page checks skipped')
        return
    if not PAGE_VALUES:
        log('page exists but PAGE_VALUES is empty: fill it with every value the page prints')
        raise SystemExit(1)
    text = PAGE.read_text(encoding='utf-8').replace('\u2212', '-')   # the page prints a true minus sign
    missing, wrong = [], []
    for entry in PAGE_VALUES:
        path, shown = entry[:2]
        scale = entry[2] if len(entry) > 2 else 1
        places = len(shown.split('.')[1]) if '.' in shown else 0
        got = half_up(Fr(repr(float(get(res, path)))) * scale, places)
        if got != shown:
            wrong.append((path, got, shown))
        if shown not in text:
            missing.append((path, shown))
    if Q4_PAGE_VALUES:
        q4res = json.loads(Q4_OUT.read_text(encoding='utf-8'))
        for entry in Q4_PAGE_VALUES:
            path, shown = entry[:2]
            scale = entry[2] if len(entry) > 2 else 1
            places = len(shown.split('.')[1]) if '.' in shown else 0
            got = half_up(Fr(repr(float(get(q4res, path)))) * scale, places)
            if got != shown:
                wrong.append(('q4:' + path, got, shown))
            if shown not in text:
                missing.append(('q4:' + path, shown))
    else:
        log('Q4_PAGE_VALUES is empty: Q4 values not checked (fill it once the page prints them)')
    assert not wrong, wrong
    assert not missing, missing
    log('page checks passed')


# ---- Q4: a small model that searches and reads its memory (query-time compute) --------------------------------
# Separate mode (--q4): the Q1-Q3 results and their file are untouched; Q4 writes data/<name>-q4.json. Episodes are
# cached one per line in <temp>/agent-memory-cache/q4-<arm>.jsonl, so a run resumes where it stopped.
Q4_OUT = HERE / 'data' / 'memory-for-language-model-agents-q4.json'
Q4_MODEL = 'qwen3-4b-instruct-2507'
Q4_URL = 'http://127.0.0.1:8000/v1'
Q4_BUDGET = 8                # search and read calls before the answer
Q4_K = 5                     # sessions named, and results per search
Q4_SNIPPET = 300
Q4_READ = 2000
Q4_MAX_TOKENS = 512
Q4_SEED = 0
Q4_CONCURRENCY = 32
Q4_VERSION = 'q4-1'
Q4_METHOD_TEXT = {
    'bm25': 'ranked by keyword relevance (BM25: rarer words and repeated matches count more)',
    'exact': 'ranked by how many of your query\'s words appear in the session as whole words (like grep)',
}
Q4_SYSTEM = """You are a personal assistant with a long-term memory: the record of your past chat sessions with this user, \
each labelled S1, S2, ... and dated. You cannot see the sessions until you search or read them. Your task is to find \
the sessions that contain the information needed to answer the user's question. Do not answer the question itself.

You have three tools. Call exactly one tool in each reply, written as
<tool_call>{{"name": "TOOL", "arguments": {{...}}}}</tool_call>
and nothing else.

- search, arguments {{"query": "some words"}}: returns up to 5 sessions that match the query, best first, \
{method}, each with its label, its date and its first 300 characters.
- read, arguments {{"session": "S12", "offset": 0}}: returns 2,000 characters of that session's text, starting at \
the offset.
- answer, arguments {{"sessions": ["S12", "S3"]}}: ends the task. Name up to 5 sessions, the most useful first. Some \
questions need information from several sessions (for example to count events, compare dates or see how something \
changed): name every session that is needed.

You may make at most {budget} search or read calls before you answer."""
Q4_USER = 'Question (asked on {date}): {question}'


def _q4_post(body, timeout=600):
    import urllib.request
    req = urllib.request.Request(Q4_URL + '/chat/completions', json.dumps(body).encode('utf-8'),
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def _q4_parse(text):
    """(name, arguments) of the first tool call in a reply, or (None, error message). Accepted, in this order:
    <tool_call>{"name": ..., "arguments": {...}}</tool_call> (closing tag optional); a bare JSON object with "name"
    and "arguments"; a tool name followed within 20 characters by a JSON object of its arguments, as in
    answer({...}) or answer, {...}."""
    import re as _re
    cands = []
    m = _re.search(r'<tool_call>\s*(.*?)\s*(?:</tool_call>|$)', text, _re.S)
    if m:
        cands.append(('json', m.group(1)))
    m = _re.search(r'\{.*\}', text, _re.S)
    if m:
        cands.append(('json', m.group(0)))
    m = _re.search(r'\b(search|read|answer)\b[^{}]{0,20}?(\{.*\})', text, _re.S)
    if m:
        cands.append((m.group(1), m.group(2)))
    if not cands:
        return None, 'no tool call found'
    for kind, body in cands:
        try:
            obj = json.loads(body)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        if kind == 'json':
            if obj.get('name') in ('search', 'read', 'answer') and isinstance(obj.get('arguments', {}), dict):
                return obj['name'], obj.get('arguments', {})
        else:
            return kind, obj
    return None, 'the tool call is not valid JSON with a known tool name'


class Memory:
    """One question's haystack behind the three tools."""

    def __init__(self, q, sessions, feats, method):
        self.q, self.method = q, method
        n = len(q['keys'])
        order = random.Random(f"q4-labels-{q['id']}").sample(range(n), n)
        self.label = {i: f'S{r + 1}' for r, i in enumerate(order)}           # haystack index -> label
        self.index = {v: i for i, v in self.label.items()}
        self.text = []
        for k in q['keys']:
            self.text.append('\n'.join(f'[{role}] {c}' for role, c in sessions[k]))
        F = [feats[k] for k in q['keys']]
        self.tfs, self.lens, self.wsets = [f['tf'] for f in F], [f['len'] for f in F], [set(f['words']) for f in F]
        self.gold = {i for i, sid in enumerate(q['session_ids']) if sid in set(q['gold_ids'])}

    def ranked(self, query):
        if self.method == 'bm25':
            sc = bm25(Counter(A.stems(query)), self.tfs, self.lens)
        else:
            ws = set(A.words(query))
            sc = np.array([float(len(ws & w)) for w in self.wsets])
        idx = [i for i in range(len(sc)) if sc[i] > 0]
        return sorted(idx, key=lambda i: (-sc[i], int(self.label[i][1:])))[:Q4_K]

    def show_search(self, hits):
        if not hits:
            return 'No session matches this query.'
        out = []
        for i in hits:
            snip = ' '.join(self.text[i].split())[:Q4_SNIPPET]
            out.append(f"{self.label[i]} ({self.q['dates'][i]}): {snip}")
        return '\n'.join(out)

    def show_read(self, label, offset):
        i = self.index[label]
        t = self.text[i]
        a = max(0, min(int(offset), len(t)))
        b = min(len(t), a + Q4_READ)
        more = f' Call read with offset {b} for more.' if b < len(t) else ''
        return f"{label} ({self.q['dates'][i]}), characters {a}-{b} of {len(t)}:{more}\n{t[a:b]}"


def q4_episode(mem, budget=Q4_BUDGET):
    """One episode. Returns the trace and the outcome; never raises for the model's mistakes."""
    q = mem.q
    msgs = [{'role': 'system', 'content': Q4_SYSTEM.format(method=Q4_METHOD_TEXT[mem.method], budget=budget)},
            {'role': 'user', 'content': Q4_USER.format(date=q['date'], question=q['question'])}]
    calls, malformed, seen, read, searches = 0, 0, [], set(), []
    named, end = None, None
    tokens = {'prompt': 0, 'completion': 0}
    while True:
        r = _q4_post({'model': Q4_MODEL, 'messages': msgs, 'temperature': 0, 'seed': Q4_SEED,
                      'max_tokens': Q4_MAX_TOKENS})
        text = r['choices'][0]['message']['content'] or ''
        tokens['prompt'] += r['usage']['prompt_tokens']
        tokens['completion'] += r['usage']['completion_tokens']
        msgs.append({'role': 'assistant', 'content': text})
        name, args = _q4_parse(text)
        if name == 'answer':
            got = args.get('sessions', [])
            if not isinstance(got, list):
                got = [got]
            named = []
            for x in got:
                x = str(x).strip()
                if x in mem.index and mem.index[x] not in named:
                    named.append(mem.index[x])
            named = named[:Q4_K]
            end = 'answer'
            break
        if calls >= budget:                     # the extra turn after the budget was not an answer
            end = 'budget'
            break
        calls += 1
        if name is None:
            malformed += 1
            result = f'Error: {args}. Write one call as <tool_call>{{"name": ..., "arguments": {{...}}}}</tool_call>.'
        elif name == 'search':
            query = str(args.get('query', ''))
            hits = mem.ranked(query)
            searches.append({'query': query, 'hits': hits})
            for i in hits:
                if i not in seen:
                    seen.append(i)
            result = mem.show_search(hits)
        else:
            label = str(args.get('session', '')).strip()
            if label not in mem.index:
                malformed += 1
                result = f'Error: there is no session {label!r}.'
            else:
                try:
                    off = int(args.get('offset', 0) or 0)
                except (TypeError, ValueError):
                    off = 0
                read.add(mem.index[label])
                if mem.index[label] not in seen:
                    seen.append(mem.index[label])
                result = mem.show_read(label, off)
        left = budget - calls
        note = f'(Calls left: {left}.)' if left else '(No calls left: call answer now.)'
        msgs.append({'role': 'user', 'content': f'<tool_response>\n{result}\n{note}\n</tool_response>'})
    if named is None:                           # no answer: the last search's results stand in
        named = searches[-1]['hits'][:Q4_K] if searches else []
    filled = list(named)
    for i in seen:                              # secondary: named, then everything seen, in order of first sight
        if len(filled) >= Q4_K:
            break
        if i not in filled:
            filled.append(i)
    first = searches[0]['hits'][:Q4_K] if searches else []
    return {'id': q['id'], 'end': end, 'calls': calls, 'malformed': malformed, 'searches': len(searches),
            'reads': len(read), 'named': named, 'filled': filled, 'first': first,
            'named_unseen': sum(1 for i in named if i not in seen), 'tokens': tokens,
            'queries': [s['query'] for s in searches], 'transcript': msgs[1:]}


def q4_score(sel, gold):
    g = len(gold)
    hit = len(set(sel[:Q4_K]) & gold)
    return hit / g, float(hit == g)


def q4_main(argv):
    import concurrent.futures as cf
    import psutil
    t0 = time.perf_counter()
    arms = argv[argv.index('--arms') + 1].split(',') if '--arms' in argv else ['bm25', 'exact']
    limit = int(argv[argv.index('--limit') + 1]) if '--limit' in argv else None
    conc = int(argv[argv.index('--concurrency') + 1]) if '--concurrency' in argv else Q4_CONCURRENCY
    index, feats, vec = A.prepare()
    del vec
    questions = index['questions']
    if limit:     # smoke: the first questions of each type in turn
        queues = {t: [q for q in questions if q['type'] == t] for t in TYPES}
        picked = []
        while len(picked) < limit:
            for t in TYPES:
                if queues[t] and len(picked) < limit:
                    picked.append(queues[t].pop(0))
        questions = picked
    _, sessions = A.load_raw()
    import urllib.request
    try:
        with urllib.request.urlopen(Q4_URL.replace('/v1', '') + '/version', timeout=10) as r:
            vllm_version = json.load(r)['version']
    except OSError:     # no server: fine when every episode is cached; the version recorded by the run stands
        vllm_version = json.loads(Q4_OUT.read_text(encoding='utf-8'))['vllm'] if Q4_OUT.exists() else None
    models = json.loads((ROOT / 'tools' / 'vllm' / 'models.json').read_text(encoding='utf-8'))
    out = {'model': Q4_MODEL, 'revision': models[Q4_MODEL]['revision'], 'vllm': vllm_version,
           'sampling': {'temperature': 0, 'seed': Q4_SEED, 'max_tokens': Q4_MAX_TOKENS},
           'budget': Q4_BUDGET, 'k': Q4_K, 'concurrency': conc, 'questions': len(questions), 'arms': {},
           'smoke': limit}
    episodes = {}
    prev = json.loads(Q4_OUT.read_text(encoding='utf-8')) if Q4_OUT.exists() and not limit else None
    for arm in arms:
        cache = A.CACHE / f'{Q4_VERSION}-{arm}{"-smoke" if limit else ""}.jsonl'
        done = {}
        if cache.exists():
            for line in cache.read_text(encoding='utf-8').splitlines():
                e = json.loads(line)
                done[e['id']] = e
        todo = [q for q in questions if q['id'] not in done]
        log(f'Q4 {arm}: {len(done)} cached, {len(todo)} to run')
        ta = time.perf_counter()
        with open(cache, 'a', encoding='utf-8') as f, cf.ThreadPoolExecutor(conc) as ex:
            futs = {ex.submit(q4_episode, Memory(q, sessions, feats, arm)): q for q in todo}
            for n, fu in enumerate(cf.as_completed(futs), 1):
                e = fu.result()
                f.write(json.dumps(e, ensure_ascii=False) + '\n')
                f.flush()
                done[e['id']] = e
                if n % 20 == 0:
                    log(f'  {arm}: {n} of {len(todo)} ({time.perf_counter() - ta:.0f} s)')
        out['arms'][arm] = {'seconds': round(time.perf_counter() - ta, 1)}
        if not todo and prev:       # all cached: the wall time is the run's that made the episodes
            out['arms'][arm]['seconds'] = prev['arms'][arm]['seconds']
        episodes[arm] = done
    # one-shot arms at the same k on the same questions (from the Q1 machinery: all 470 questions)
    ref = main()
    pq = ref['_per_q']
    pos = {qid: i for i, qid in enumerate(pq['ids'])}
    ids = [q['id'] for q in questions]
    types = [q['type'] for q in questions]
    rows = {}
    for arm in arms:
        ep = episodes[arm]
        for key in ('named', 'filled', 'first'):
            vals = []
            for q in questions:
                gold = {i for i, sid in enumerate(q['session_ids']) if sid in set(q['gold_ids'])}
                vals.append(q4_score(ep[q['id']][key], gold))
            rows[f'agent-{arm}' if key == 'named' else f'agent-{arm}-{key}'] = np.array(vals)
        E = [ep[i] for i in ids]
        out['arms'][arm].update({
            'ends': dict(Counter(e['end'] for e in E)), 'malformed_calls': int(sum(e['malformed'] for e in E)),
            'episodes_with_malformed': int(sum(e['malformed'] > 0 for e in E)),
            'calls_mean': float(np.mean([e['calls'] for e in E])), 'searches_mean': float(np.mean([e['searches'] for e in E])),
            'reads_mean': float(np.mean([e['reads'] for e in E])),
            'named_mean': float(np.mean([len(e['named']) for e in E])),
            'named_fewer_than_k': int(sum(len(e['named']) < Q4_K for e in E)),
            'named_unseen': int(sum(e['named_unseen'] for e in E)),
            'prompt_tokens': int(sum(e['tokens']['prompt'] for e in E)),
            'completion_tokens': int(sum(e['tokens']['completion'] for e in E))})
    for a in ('bm25', 'exact', 'best-q1', 'dense'):
        rows[a] = np.array([pq[a][pos[i]] for i in ids])
    tarr = np.array(types)
    out['results'] = {}
    for name, v in rows.items():
        out['results'][name] = {'r@5': float(v[:, 0].mean()), 'all@5': float(v[:, 1].mean()),
                                'by_type': {t: float(v[tarr == t, 0].mean()) for t in TYPES if (tarr == t).any()}}
    single = np.isin(tarr, ['single-session-user', 'single-session-assistant', 'single-session-preference'])
    fam = [('agent-bm25', 'bm25', None, 'all'), ('agent-exact', 'exact', None, 'all'),
           ('agent-bm25-filled', 'bm25', None, 'all'),
           ('agent-bm25', 'agent-bm25-first', None, 'all'), ('agent-bm25', 'best-q1', None, 'all'),
           ('agent-bm25', 'bm25', tarr == 'multi-session', 'multi-session'),
           ('agent-bm25', 'bm25', single, 'single-session')]
    tests = []
    for a, b, mask, label in fam:
        if a not in rows or b not in rows:
            continue
        d = rows[a][:, 0] - rows[b][:, 0]
        if mask is not None:
            d = d[mask]
        if len(d) == 0:
            continue
        tests.append({'a': a, 'b': b, 'subset': label, 'n': int(len(d)), 'mean_diff': float(d.mean()),
                      'better': int((d > 1e-12).sum()), 'worse': int((d < -1e-12).sum()), 'p': randomization(d)})
    for t, p in zip(tests, holm([t['p'] for t in tests])):
        t['p_holm'] = p
        t['reject_0.05'] = p < 0.05
    out['tests'] = tests
    out['seconds'] = round(time.perf_counter() - t0, 1)
    out['peak_working_set_mb'] = psutil.Process().memory_info().peak_wset / 2 ** 20
    if prev and all(out['arms'][a]['seconds'] == prev['arms'][a]['seconds'] for a in arms):
        out['seconds'], out['peak_working_set_mb'] = prev['seconds'], prev['peak_working_set_mb']
        out['rerun_from_cache_seconds'] = round(time.perf_counter() - t0, 1)
    print('Q4', json.dumps({k: v for k, v in out.items() if k not in ('results', 'tests')}, sort_keys=True))
    for name, r in out['results'].items():
        print(f"{name:22s} R@5 {r['r@5']:.3f} all@5 {r['all@5']:.3f} | " +
              ' '.join(f"{SHORT[t]} {v:.3f}" for t, v in r['by_type'].items()))
    for t in tests:
        print(f"  [{t['subset']}, n={t['n']}] {t['a']} - {t['b']}: {t['mean_diff']:+.4f} (better {t['better']}, "
              f"worse {t['worse']}), p {t['p']:.4f}, Holm {t['p_holm']:.4f}{' *' if t['reject_0.05'] else ''}")
    if not limit:
        Q4_OUT.write_text(json.dumps(out, indent=1, sort_keys=True), encoding='utf-8')
    log('Q4 done')


if __name__ == '__main__':
    if '--q4' in sys.argv:
        q4_main(sys.argv)
    elif '--check' in sys.argv:
        check_page(json.loads(OUT.read_text(encoding='utf-8')))
    else:
        smoke = int(sys.argv[sys.argv.index('--smoke') + 1]) if '--smoke' in sys.argv else None
        res = main(smoke)
        res.pop('_per_q')
        report(res)
        log('control: the haystacks cut to the simulated-user sessions')
        ctrl = main(smoke, pool='simulated')
        ctrl.pop('_per_q')
        print('\n==== CONTROL: candidates restricted to simulated-user sessions (no ShareGPT/UltraChat) ====')
        report(ctrl)
        res['control_simulated_pool'] = ctrl
        if smoke:
            log('smoke run: nothing written')
        else:
            OUT.parent.mkdir(exist_ok=True)
            OUT.write_text(json.dumps(res, indent=1, sort_keys=True), encoding='utf-8')
            check_page(res)
    log('done')
