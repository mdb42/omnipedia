"""BM25 and BM25F over the fields of entity descriptions, on DBpedia-Entity v2 as BEIR distributes it:
the experiment and every number of the library article `entity-oriented-search`
(app/content/library/entity-oriented-search.md).

Data (downloaded once to <system temp>/entity-search-cache/, checked by SHA-256, never committed):
  BeIR/dbpedia-entity at Hugging Face revision 557e61a19c83e94bb79c1d0e378f599241588b90
      corpus.jsonl.gz   4,635,922 entities, each {_id, title, text}: the DBpedia 2015-10 label and abstract
      queries.jsonl.gz  the 467 queries of DBpedia-Entity v2 (Hasibi et al. 2017)
  BeIR/dbpedia-entity-qrels at revision c81f61ac54bbd5f162f9dc6ad36e236e2aeb8d82
      test.tsv (400 queries), dev.tsv (67 queries; BEIR drew them at random from the original 467)
BEIR keeps two fields of the original five-field index (names and the abstract); the categories, similar
entity names, attributes and related entity names that FSDM and BM25F-CA used are not in this copy.

Method
  Analysis: almost the site's own (app/search.py): lowercase alphanumeric tokens, accents folded, its 33
  stop words removed, Porter stems (app/porter.py, loaded from its file); unlike the site, no possessive
  stripping, no Greek-letter names, no ASCII spelling of letters such as ß, æ and ø (the site's _LETTERS), and
  words of one or two letters are stemmed (the site leaves them unstemmed). Field lengths count analyzed terms.
  One streaming pass over the corpus keeps, for every stem that occurs in any query, its postings with the
  frequency in each field, plus every entity's two field lengths; scoring then needs nothing else.
  Rankers (all over all 4.6 million entities, top 1,000 kept):
    bm25-default   BM25 on title and abstract run together, k1 = 0.9, b = 0.4 (the Anserini defaults BEIR used)
    bm25           the same, k1 and b tuned on the 67 dev queries (coordinate ascent on nDCG@10)
    bm25f          BM25F (Robertson and Zaragoza 2009, eqs. 3.19-3.21): title weight, b_title, b_abstract
                   and k1 tuned on the dev queries the same way (abstract weight fixed at 1)
    title-only     BM25 on the title field alone (the tuned k1, b of bm25), to show what the name carries
  nDCG@10 with gain = grade (0, 1, 2) and log2 discount, unjudged entities graded 0, ideal from all
  judged grades of the query: the measure trec_eval and pytrec_eval compute, which BEIR and Hasibi et al.
  report. Paired two-sided randomization test over queries: 30 seeds (0-29) of 20,000 sign flips,
  p = (b + 1) / 20,001, median over the seeds.

Python: the system Python (3.13, NumPy); the standard library otherwise. First run about 20 to 30 minutes
(the corpus pass); later runs read the postings cache. Results: data/entity-oriented-search.json.
"""
import gzip
import hashlib
import importlib.util
import json
import math
import re
import sys
import tempfile
import time
import unicodedata
import urllib.request
from collections import defaultdict, Counter
from array import array
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = HERE / 'data' / 'entity-oriented-search.json'
PAGE = ROOT / 'app' / 'content' / 'library' / 'entity-oriented-search.md'
CACHE = Path(tempfile.gettempdir()) / 'entity-search-cache'
REV = '557e61a19c83e94bb79c1d0e378f599241588b90'
QREV = 'c81f61ac54bbd5f162f9dc6ad36e236e2aeb8d82'
FILES = {
    'corpus.jsonl.gz': (f'https://huggingface.co/datasets/BeIR/dbpedia-entity/resolve/{REV}/corpus.jsonl.gz',
                        '766b79bbf1fe2a7d1b11f638020021120f1f68e39b423f46c86433351230cd0b'),
    'queries.jsonl.gz': (f'https://huggingface.co/datasets/BeIR/dbpedia-entity/resolve/{REV}/queries.jsonl.gz',
                         '2d493d35f73f6b9cf182924207e7309dab2bc030cf802707429dd9fe3a6487e4'),
    'test.tsv': (f'https://huggingface.co/datasets/BeIR/dbpedia-entity-qrels/resolve/{QREV}/test.tsv',
                 '7939c61fa8f0f99c43bd04e2c118bd3d97ec7ee4d67d05c63d14fde103bedc96'),
    'dev.tsv': (f'https://huggingface.co/datasets/BeIR/dbpedia-entity-qrels/resolve/{QREV}/dev.tsv',
                '316a5c4bab1356cd49dca79175e15f0bbd16cb028063371fe08a69a136505a73'),
}
VERSION = 'eos-postings-1'
T0 = time.perf_counter()


def log(*a):
    print(f'[{time.perf_counter() - T0:7.1f}s]', *a, file=sys.stderr, flush=True)


def fetch(name):
    """The cached file, downloaded if missing, always checked against its SHA-256."""
    url, sha = FILES[name]
    path = CACHE / name
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        log(f'downloading {name}')
        req = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
        tmp = path.with_suffix('.part')
        with urllib.request.urlopen(req) as r, open(tmp, 'wb') as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
        tmp.replace(path)
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    assert h.hexdigest() == sha, (name, h.hexdigest())
    return path


# ---- analysis: the site's --------------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location('site_porter', ROOT / 'app' / 'porter.py')
_porter = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_porter)
STOP = frozenset("""a an and are as at be but by for if in into is it no not of on or
such that the their then there these they this to was will with""".split())
TOKEN = re.compile(r'[0-9]+(?:\.[0-9]+)+|[a-z0-9]+')
_stems = {}


def fold(text):
    if text.isascii():
        return text.lower()
    text = unicodedata.normalize('NFKD', text)
    marks = {ord(c): None for c in set(text) if unicodedata.combining(c)}
    return (text.translate(marks) if marks else text).lower()


def stem(w):
    s = _stems.get(w)
    if s is None:
        s = _stems[w] = _porter.stem(w)
    return s


def terms(text):
    return [t for t in TOKEN.findall(fold(text)) if t not in STOP]


def analyze(text):
    return [stem(t) for t in terms(text)]


# ---- data -------------------------------------------------------------------------------------------------
def load_queries():
    with gzip.open(fetch('queries.jsonl.gz'), 'rt', encoding='utf-8') as f:
        return {d['_id']: d['text'] for d in map(json.loads, f)}


def load_qrels(name):
    q = defaultdict(dict)
    with open(fetch(name), encoding='utf-8') as f:
        next(f)
        for line in f:
            qid, did, g = line.rstrip('\n').split('\t')
            q[qid][did] = int(g)
    return dict(q)


def build_postings(qstems):
    """One pass over the corpus. Returns ids, title and abstract lengths, df and postings per query stem."""
    key = hashlib.sha256((VERSION + ' ' + ' '.join(sorted(qstems))).encode()).hexdigest()[:16]
    path = CACHE / f'postings-{key}.npz'
    if path.exists():
        z = np.load(path, allow_pickle=False)
        ids = z['ids'].tolist()
        post = {}
        for s in sorted(qstems):
            if f'd_{s}' in z:
                post[s] = (z[f'd_{s}'], z[f't_{s}'], z[f'x_{s}'])
        return ids, z['lt'], z['lx'], post
    ids, lt, lx = [], array('i'), array('i')
    pd, pt, px = defaultdict(lambda: array('i')), defaultdict(lambda: array('h')), defaultdict(lambda: array('h'))
    with gzip.open(fetch('corpus.jsonl.gz'), 'rt', encoding='utf-8') as f:
        for i, line in enumerate(f):
            d = json.loads(line)
            ids.append(d['_id'])
            tw, xw = terms(d['title']), terms(d['text'])
            lt.append(len(tw))
            lx.append(len(xw))
            ct, cx = Counter(), Counter()
            for w in set(tw):
                s = stem(w)
                if s in qstems:
                    ct[s] += tw.count(w)
            for w in set(xw):
                s = stem(w)
                if s in qstems:
                    cx[s] += xw.count(w)
            for s in ct.keys() | cx.keys():
                pd[s].append(i)
                pt[s].append(min(ct[s], 32767))
                px[s].append(min(cx[s], 32767))
            if i % 500000 == 0:
                log(f'corpus: {i:,} entities')
    arrays = {'ids': np.array(ids), 'lt': np.frombuffer(lt, dtype=np.int32), 'lx': np.frombuffer(lx, dtype=np.int32)}
    for s in pd:
        arrays[f'd_{s}'] = np.frombuffer(pd[s], dtype=np.int32)
        arrays[f't_{s}'] = np.frombuffer(pt[s], dtype=np.int16)
        arrays[f'x_{s}'] = np.frombuffer(px[s], dtype=np.int16)
    tmp = path.with_suffix('.part.npz')
    np.savez(tmp, **arrays)
    tmp.replace(path)
    return build_postings(qstems)


# ---- ranking ----------------------------------------------------------------------------------------------
class Index:
    def __init__(self, ids, lt, lx, post):
        self.ids = ids
        self.N = len(ids)
        self.lt = lt.astype(np.float64)
        self.lx = lx.astype(np.float64)
        self.avg_t = float(np.mean(self.lt))
        self.avg_x = float(np.mean(self.lx))
        self.avg_all = float(np.mean(self.lt + self.lx))
        self.post = post
        self.idf = {s: math.log(1 + (self.N - len(d) + 0.5) / (len(d) + 0.5)) for s, (d, _, _) in post.items()}

    def score(self, qterms, model, p):
        """Scores of the entities that contain a query term: (docs, scores)."""
        acc = defaultdict(float)
        docs_all, contribs = [], []
        for s, c in Counter(qterms).items():
            if s not in self.post:
                continue
            d, t, x = self.post[s]
            t = t.astype(np.float64)
            x = x.astype(np.float64)
            if model == 'bm25':
                tf = t + x
                L = self.lt[d] + self.lx[d]
                sat = tf * (p['k1'] + 1) / (tf + p['k1'] * (1 - p['b'] + p['b'] * L / self.avg_all))
            elif model == 'title':
                keep = t > 0
                d, t = d[keep], t[keep]
                L = self.lt[d]
                sat = t * (p['k1'] + 1) / (t + p['k1'] * (1 - p['b'] + p['b'] * L / self.avg_t))
            elif model == 'bm25f':
                bt = 1 - p['bt'] + p['bt'] * self.lt[d] / self.avg_t
                bx = 1 - p['bx'] + p['bx'] * self.lx[d] / self.avg_x
                # a field with no terms has frequency 0 there; avoid 0/0 when b = 1 and the length is 0
                tf = (p['wt'] * np.divide(t, bt, out=np.zeros_like(t), where=t > 0)
                      + np.divide(x, bx, out=np.zeros_like(x), where=x > 0))
                sat = tf * (p['k1'] + 1) / (tf + p['k1'])
            else:
                raise ValueError(model)
            docs_all.append(d)
            contribs.append(c * self.idf[s] * sat)
        if not docs_all:
            return np.zeros(0, np.int64), np.zeros(0)
        d = np.concatenate(docs_all)
        v = np.concatenate(contribs)
        u, inv = np.unique(d, return_inverse=True)
        sc = np.zeros(len(u))
        np.add.at(sc, inv, v)
        return u, sc

    def rank(self, qterms, model, p, k=1000):
        u, sc = self.score(qterms, model, p)
        if len(u) > k:
            part = np.argpartition(-sc, k)[:k]
            u, sc = u[part], sc[part]
        order = np.lexsort((u, -sc))      # score descending, then entity index ascending
        return [self.ids[j] for j in u[order]]


def ndcg10(ranking, grades):
    dcg = math.fsum(grades.get(e, 0) / math.log2(r + 2) for r, e in enumerate(ranking[:10]))
    ideal = sorted(grades.values(), reverse=True)[:10]
    idcg = math.fsum(gv / math.log2(r + 2) for r, gv in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def evaluate(index, qa, qrels, model, p):
    return {q: ndcg10(index.rank(qa[q], model, p), qrels[q]) for q in sorted(qrels)}


def mean(d):
    return math.fsum(d.values()) / len(d)


def coordinate_ascent(index, qa, dev, model, grid, start):
    """Line searches over one parameter at a time on the grid until no change improves dev nDCG@10."""
    p = dict(start)
    best = mean(evaluate(index, qa, dev, model, p))
    trace = [(dict(p), best)]
    improved = True
    while improved:
        improved = False
        for name, values in grid.items():
            for v in values:
                if v == p[name]:
                    continue
                cand = dict(p, **{name: v})
                m = mean(evaluate(index, qa, dev, model, cand))
                if m > best + 1e-12:
                    p, best, improved = cand, m, True
                    trace.append((dict(p), best))
        log(f'{model}: {p} dev nDCG@10 {best:.4f}')
    return p, best, trace


def randomization(a, b, seeds=range(30), flips=20000):
    d = np.array([a[q] - b[q] for q in sorted(a)])
    obs = abs(d.mean())
    ps = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        signs = rng.choice([-1.0, 1.0], size=(flips, len(d)))
        means = np.abs((signs * d).mean(axis=1))
        ps.append((int(np.sum(means >= obs - 1e-15)) + 1) / (flips + 1))
    return float(np.median(ps)), d


def paired_t(d):
    n = len(d)
    m = float(np.mean(d))
    sd = float(np.std(d, ddof=1))
    return m, sd, m / (sd / math.sqrt(n))


def check_page(res):
    """Every number the page shows, recomputed from the results file and found on the page."""
    if not PAGE.exists():
        log('page not written yet: checks skipped')
        return
    text = PAGE.read_text(encoding='utf-8')
    missing = []

    def half_up(value, places):
        value = Fr(repr(float(value))) if not isinstance(value, Fr) else value
        k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
        whole, part = divmod(k, 10 ** places)
        sign = '-' if value < 0 and k else ''
        return f'{sign}{whole:,}.{part:0{places}d}' if places else f'{sign}{whole:,}'

    def chk(value, shown):
        places = len(shown.split('.')[1]) if '.' in shown else 0
        got = half_up(value, places)
        assert got == shown, (got, shown)
        if shown not in text:
            missing.append(shown)

    st = res['stats']
    assert st['entities'] == 4635922 and st['test_queries'] == 400 and st['dev_queries'] == 67
    chk(st['entities'], '4,635,922')
    chk(st['avg_title'], '2.754')
    chk(st['avg_abstract'], '33.161')
    chk(st['test_judgments'], '43,515')
    g = st['test_grades']
    chk(g['0'], '28,229')
    chk(g['1'], '8,785')
    chk(g['2'], '6,501')
    assert res['category_counts'] == {'SemSearch_ES': 86, 'INEX_LD': 84, 'ListSearch': 105, 'QALD2': 125}
    assert res['params']['bm25'] == {'k1': 0.6, 'b': 0.4}
    assert res['params']['bm25f'] == {'wt': 12.0, 'bt': 0.9, 'bx': 0.0, 'k1': 0.9}
    rows = {'bm25-default': 'BM25, BEIR\'s parameters', 'bm25': 'BM25, tuned', 'bm25f': 'BM25F, tuned',
            'title-only': 'Title only'}
    for name, label in rows.items():
        cells = [half_up(res['test'][name], 3)] + [half_up(res['by_category'][name][c], 3)
                                                   for c in ('SemSearch_ES', 'INEX_LD', 'ListSearch', 'QALD2')]
        row = f'| {label} | ' + ' | '.join(cells) + ' |'
        if row not in text:
            missing.append(row)
    t = res['tests']['bm25f vs bm25']
    chk(t['mean_diff'], '0.0188')
    chk(t['sd'], '0.1207')
    chk(t['t'], '3.12')
    chk(t['p_randomization'], '0.002')
    assert (t['wins'], t['losses'], t['ties']) == (171, 136, 93)
    chk(t['mean_diff'], '0.019')
    t2 = res['tests']['bm25 vs bm25-default']
    chk(t2['mean_diff'], '-0.0005')
    chk(t2['p_randomization'], '0.83')
    chk(res['test']['bm25f'], '0.343')
    chk(res['test']['bm25'], '0.324')
    chk(res['by_category']['title-only']['SemSearch_ES'], '0.574')
    # comparisons with the published numbers (theirs are typed in from the sources)
    # per-category paired tests (BM25F minus tuned BM25)
    ct = res['category_tests']
    for c, n, md, tt, pv in (('SemSearch_ES', 86, '+0.0705', '4.93', None), ('INEX_LD', 84, '+0.0264', '2.27', '0.025'),
                             ('ListSearch', 105, '−0.0203', '−1.79', '0.077'), ('QALD2', 125, '+0.0110', '1.09', '0.28')):
        x = ct[c]
        assert x['n'] == n
        chk(abs(x['mean_diff']), md.lstrip('+−'))
        assert (x['mean_diff'] > 0) == md.startswith('+')
        chk(abs(x['t']), tt.lstrip('−'))
        if pv is None:
            assert x['p_randomization'] < 0.001
        else:
            chk(x['p_randomization'], pv)
        row_part = f"| {n} | {md} | {tt} |"
        if row_part not in text:
            missing.append(row_part)
    chk(ct['SemSearch_ES']['contribution'], '0.015')
    ex = res['example']
    assert ex['qid'] == 'SemSearch_ES-16' and ex['in_test'] and ex['judged'] == 52
    assert ex['grade_counts'] == {'0': 38, '1': 12, '2': 2}, ex['grade_counts']
    assert [e for e, _ in ex['bm25'][:4]] == ['<dbpedia:Brooklyn_Bridge_Park>', '<dbpedia:The_Second_Brooklyn_Bridge>',
                                             '<dbpedia:Brooklyn_Bridge_(album)>', '<dbpedia:Brooklyn_Bridge>']
    assert ex['bm25f'][0][0] == '<dbpedia:Brooklyn_Bridge>' and ex['bm25f'][2][0] == '<dbpedia:Brooklyn_Bridge_(Gleizes)>'
    chk(ex['bm25_ndcg10'], '0.708')
    chk(ex['bm25f_ndcg10'], '0.825')
    assert ex['bm25f_top10_grades'] == [2, 1, 2, 1, 1, 1, 0, 0, 0, 1]
    assert ex['ideal_top10'] == [2, 2, 1, 1, 1, 1, 1, 1, 1, 1]
    # problem 4 by hand
    dcg = [gv / math.log2(r + 2) for r, gv in enumerate(ex['bm25f_top10_grades'])]
    for r, s in ((1, '0.631'), (3, '0.431'), (4, '0.387'), (5, '0.356'), (9, '0.289')):
        chk(dcg[r], s)
    chk(math.fsum(dcg), '5.094')
    ideal = [gv / math.log2(r + 2) for r, gv in enumerate(ex['ideal_top10'])]
    chk(ideal[1], '1.262')
    chk(math.fsum(ideal[2:]), '2.913')
    chk(math.fsum(ideal), '6.174')
    for x, s in ((math.log2(3), '1.585'), (math.log2(5), '2.322'), (math.log2(6), '2.585'),
                 (math.log2(7), '2.807'), (math.log2(11), '3.459')):
        chk(x, s)
    # the BM25F trace (problem 1) and the normalizers of the explanation
    tr = ex['trace']
    assert tr['entity'] == '<dbpedia:Brooklyn_Bridge>' and (tr['len_title'], tr['len_abstract']) == (2, 40)
    b, r = tr['terms']['brooklyn'], tr['terms']['bridg']
    assert (b['tf_title'], b['tf_abstract'], r['tf_title'], r['tf_abstract']) == (1, 2, 1, 4)
    chk(b['idf'], '6.2791')
    chk(r['idf'], '5.3714')
    chk(b['B_title'], '0.7535')
    chk(b['B_title'], '0.754')
    chk(1 - 0.9 + 0.9 * 3 / st['avg_title'], '1.080')
    chk((1 - 0.9 + 0.9 * 3 / st['avg_title']) / b['B_title'] * 100 - 100, '43')
    chk(b['pseudo_tf'], '17.925')
    chk(12 / Fr('0.7535') + 2, '17.926')
    chk(12 / Fr('0.7535') + 4, '19.926')
    chk(r['pseudo_tf'], '19.925')
    chk(b['pseudo_tf'] + 0.9, '18.825')
    chk(r['pseudo_tf'] + 0.9, '20.825')
    chk(b['score'], '11.360')
    chk(r['score'], '9.765')
    chk(tr['total'], '21.125')
    chk(1.9 * b['idf'], '11.930')
    chk(1.9 * r['idf'], '10.206')
    chk(12 / b['B_title'], '16')
    # PRMS (problem 2)
    pr = ex['prms']
    assert (ex['C_title'], ex['C_abstract']) == (12768550, 153733381)
    assert (pr['brooklyn']['cf_title'], pr['brooklyn']['cf_abstract']) == (736, 10181)
    assert (pr['bridg']['cf_title'], pr['bridg']['cf_abstract']) == (7747, 42576)
    chk(pr['brooklyn']['p_t_title'] * 1e5, '5.764')
    chk(pr['brooklyn']['p_t_abstract'] * 1e5, '6.623')
    chk(pr['brooklyn']['p_title_given_t'], '0.465')
    chk(pr['bridg']['p_t_title'] * 1e4, '6.067')
    chk(pr['bridg']['p_t_abstract'] * 1e4, '2.769')
    chk(pr['bridg']['p_title_given_t'], '0.687')
    for x, s in ((736, '736'), (10181, '10,181'), (7747, '7,747'), (42576, '42,576'),
                 (12768550, '12,768,550'), (153733381, '153,733,381')):
        chk(x, s)
    # problem 5
    se = Fr('0.1207') / 20     # from the shown standard deviation
    chk(se, '0.00604')
    chk(0.0188 / 0.00604, '3.11')
    assert 6 < t['sd'] / t['mean_diff'] < 7
    # fix round: prose copies of table cells, the Bonferroni threshold, the gap to BEIR's BM25, the title-only claim
    bc = res['by_category']
    for name, c, s in (('bm25f', 'SemSearch_ES', '0.620'), ('bm25', 'SemSearch_ES', '0.550'),
                       ('bm25f', 'INEX_LD', '0.342'), ('bm25', 'INEX_LD', '0.316'),
                       ('bm25f', 'ListSearch', '0.270'), ('bm25', 'ListSearch', '0.290'),
                       ('bm25f', 'QALD2', '0.213'), ('bm25', 'QALD2', '0.202'),
                       ('title-only', 'ListSearch', '0.199'), ('title-only', 'QALD2', '0.155')):
        chk(bc[name][c], s)
    chk(Fr(5, 100) / 4, '0.0125')
    assert ct['SemSearch_ES']['p_randomization'] < 0.0125
    assert all(ct[c]['p_randomization'] > 0.0125 for c in ('INEX_LD', 'ListSearch', 'QALD2'))
    chk(Fr(repr(res['test']['bm25-default'])) - Fr('0.313'), '0.011')    # 0.313: BEIR Table 2, typed in
    assert bc['title-only']['SemSearch_ES'] > max(bc['bm25']['SemSearch_ES'], bc['bm25-default']['SemSearch_ES'])
    assert not missing, missing
    log('page checks passed')


def add_category_tests(res):
    """The paired tests of BM25F against tuned BM25 within each query category."""
    a, b = res['per_query']['bm25f'], res['per_query']['bm25']
    out = {}
    for c in ('SemSearch_ES', 'INEX_LD', 'ListSearch', 'QALD2'):
        qs = sorted(q for q in a if category(q) == c)
        p, d = randomization({q: a[q] for q in qs}, {q: b[q] for q in qs})
        m, sd, t = paired_t(d)
        out[c] = {'n': len(qs), 'mean_diff': m, 'sd': sd, 't': t, 'p_randomization': p,
                  'contribution': m * len(qs) / len(a)}
    res['category_tests'] = out
    return res


def category(qid):
    for c in ('SemSearch_ES', 'INEX_LD', 'QALD2'):
        if qid.startswith(c):
            return c
    return 'ListSearch'


def main():
    queries = load_queries()
    test, dev = load_qrels('test.tsv'), load_qrels('dev.tsv')
    qa = {q: analyze(t) for q, t in queries.items()}
    qstems = {s for q in list(test) + list(dev) for s in qa[q]}
    log(f'{len(queries)} queries, test {len(test)}, dev {len(dev)}, {len(qstems)} query stems')
    ids, lt, lx, post = build_postings(qstems)
    index = Index(ids, lt, lx, post)
    log(f'index: {index.N:,} entities, avg title {index.avg_t:.3f}, avg abstract {index.avg_x:.3f}')
    runs, params = {}, {}
    params['bm25-default'] = {'k1': 0.9, 'b': 0.4}
    kgrid = [0.3, 0.6, 0.9, 1.2, 1.5, 2.0, 3.0, 5.0]
    bgrid = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 0.9, 1.0]
    params['bm25'], dev_bm25, _ = coordinate_ascent(index, qa, dev, 'bm25', {'k1': kgrid, 'b': bgrid},
                                                     {'k1': 0.9, 'b': 0.4})
    params['bm25f'], dev_bm25f, _ = coordinate_ascent(
        index, qa, dev, 'bm25f',
        {'wt': [1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0, 30.0], 'bt': bgrid, 'bx': bgrid, 'k1': kgrid},
        {'wt': 1.0, 'bt': 0.4, 'bx': 0.4, 'k1': 0.9})
    params['title-only'] = dict(params['bm25'])
    models = {'bm25-default': 'bm25', 'bm25': 'bm25', 'bm25f': 'bm25f', 'title-only': 'title'}
    for name, model in models.items():
        runs[name] = evaluate(index, qa, test, model, params[name])
        log(f'{name}: test nDCG@10 {mean(runs[name]):.4f}')
    res = {'stats': {'entities': index.N, 'avg_title': index.avg_t, 'avg_abstract': index.avg_x,
                     'queries': len(queries), 'test_queries': len(test), 'dev_queries': len(dev),
                     'test_judgments': sum(len(v) for v in test.values()),
                     'test_grades': dict(Counter(g for v in test.values() for g in v.values())),
                     'query_stems': len(qstems)},
           'params': params, 'dev': {'bm25': dev_bm25, 'bm25f': dev_bm25f},
           'test': {n: mean(r) for n, r in runs.items()},
           'by_category': {n: {c: mean({q: v for q, v in r.items() if category(q) == c})
                               for c in ('SemSearch_ES', 'INEX_LD', 'ListSearch', 'QALD2')}
                           for n, r in runs.items()},
           'category_counts': dict(Counter(category(q) for q in test)),
           'per_query': runs}
    for a, b in (('bm25f', 'bm25'), ('bm25', 'bm25-default'), ('bm25f', 'bm25-default'), ('bm25', 'title-only')):
        p, d = randomization(runs[a], runs[b])
        m, sd, t = paired_t(d)
        res.setdefault('tests', {})[f'{a} vs {b}'] = {
            'mean_diff': m, 'sd': sd, 't': t, 'p_randomization': p,
            'wins': int(np.sum(d > 0)), 'losses': int(np.sum(d < 0)), 'ties': int(np.sum(d == 0))}
    res['example'] = example(index, qa, test, queries, params)
    add_category_tests(res)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True), encoding='utf-8')
    return res, index, qa, test, queries


EXAMPLE_QUERY = 'brooklyn bridge'     # the collection's own example of a SemSearch ES query (its README)


def example(index, qa, test, queries, params):
    """The running query: its id and judgments, the top five of BM25 and BM25F with grades, the PRMS
    mapping probabilities of its terms over the two fields, and one BM25F term score traced by hand."""
    qid = next(q for q, t in sorted(queries.items()) if t.strip().lower() == EXAMPLE_QUERY)
    grades = test.get(qid, {})
    out = {'qid': qid, 'in_test': qid in test, 'terms': qa[qid], 'judged': len(grades),
           'grade_counts': dict(Counter(grades.values()))}
    for name, model in (('bm25', 'bm25'), ('bm25f', 'bm25f')):
        r = index.rank(qa[qid], model, params[name], k=10)
        out[name] = [(e, grades.get(e)) for e in r[:5]]
        out[name + '_top10_grades'] = [grades.get(e, 0) for e in r[:10]]
        out[name + '_ndcg10'] = ndcg10(r, grades) if grades else None
    # PRMS: P(t|f) from each field's collection model, P(f|t) by Bayes with a uniform prior over fields
    Ct, Cx = float(np.sum(index.lt)), float(np.sum(index.lx))
    prms = {}
    for s in qa[qid]:
        d, t, x = index.post[s]
        cft, cfx = int(np.sum(t, dtype=np.int64)), int(np.sum(x, dtype=np.int64))
        pt, px = cft / Ct, cfx / Cx
        prms[s] = {'cf_title': cft, 'cf_abstract': cfx, 'df': len(d), 'p_t_title': pt, 'p_t_abstract': px,
                   'p_title_given_t': pt / (pt + px), 'idf': index.idf[s]}
    out['ideal_top10'] = sorted(grades.values(), reverse=True)[:10]
    out['prms'] = prms
    out['C_title'], out['C_abstract'] = int(Ct), int(Cx)
    # one entity's BM25F score, term by term
    top = out['bm25f'][0][0]
    j = index.ids.index(top)
    p = params['bm25f']
    trace = {'entity': top, 'len_title': int(index.lt[j]), 'len_abstract': int(index.lx[j]), 'terms': {}}
    total = 0.0
    for s in qa[qid]:
        d, t, x = index.post[s]
        pos = np.searchsorted(d, j)
        tt = int(t[pos]) if pos < len(d) and d[pos] == j else 0
        xx = int(x[pos]) if pos < len(d) and d[pos] == j else 0
        bt = 1 - p['bt'] + p['bt'] * index.lt[j] / index.avg_t
        bx = 1 - p['bx'] + p['bx'] * index.lx[j] / index.avg_x
        tf = p['wt'] * tt / bt + xx / bx
        sc = index.idf[s] * tf * (p['k1'] + 1) / (tf + p['k1'])
        total += sc
        trace['terms'][s] = {'tf_title': tt, 'tf_abstract': xx, 'B_title': bt, 'B_abstract': bx,
                             'pseudo_tf': tf, 'idf': index.idf[s], 'score': sc}
    trace['total'] = total
    out['trace'] = trace
    return out


def refresh_example():
    """Recompute only the running example from the cached postings and the saved parameters."""
    res = json.loads(OUT.read_text(encoding='utf-8'))
    queries = load_queries()
    test, dev = load_qrels('test.tsv'), load_qrels('dev.tsv')
    qa = {q: analyze(t) for q, t in queries.items()}
    qstems = {s for q in list(test) + list(dev) for s in qa[q]}
    index = Index(*build_postings(qstems))
    res['example'] = json.loads(json.dumps(example(index, qa, test, queries, res['params'])))
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True), encoding='utf-8')
    return res


if __name__ == '__main__' and '--example' in sys.argv:
    res = refresh_example()
    check_page(res)
    log('done')
elif __name__ == '__main__' and '--categories' in sys.argv:
    res = add_category_tests(json.loads(OUT.read_text(encoding='utf-8')))
    OUT.write_text(json.dumps(res, indent=1, sort_keys=True), encoding='utf-8')
    print(json.dumps(res['category_tests'], indent=1))
    check_page(res)
    log('done')
elif __name__ == '__main__' and '--check' in sys.argv:
    check_page(json.loads(OUT.read_text(encoding='utf-8')))
    log('done')
elif __name__ == '__main__':
    res, index, qa, test, queries = main()
    check_page(json.loads(OUT.read_text(encoding='utf-8')))
    print(json.dumps({k: v for k, v in res.items() if k != 'per_query'}, indent=1, sort_keys=True))
    log('done')
