"""Shared data and runs for cross-encoder-reranking.py, multi-stage-ranking.py and result-diversification.py
(part Neural Ranking and Hybrid Retrieval; any script may import it).

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe). Everything that
touches the bi-encoder goes through tools/experiments/dense/encode.py and siteruns.py; the cross-encoder goes through
xenc.py. Nothing here prints or stores an evaluation query's text: queries are referred to by id.

    import nr_common as nr
    C = nr.cran()                          # cranexp (analyzer, BM25, judgments) as siteruns.py uses it
    nr.CRAN                                # dict: qids (225, numeric order), qtext, dtext, judged {qid: {doc: grade}}
    nr.bm25_run(q)                         # [doc ids], every abstract sharing a stemmed term, BM25 order
    nr.dense_run(q)                        # [doc ids], all 1,400 by cosine (encode.py's vectors), ties by id
    nr.cran_ce(q, docs)                    # {doc: cross-encoder logit} (cached per pair)
    nr.rerank(cands, scores)               # cands sorted by score, ties by original position
    nr.ndcg_cran, nr.recall_cran           # siteruns.py's Cranfield measures (gain 5 - grade)
    nr.site()                              # dict: index, passages by slug, topical queries, qrels, known items
    nr.bm25f(query, limit)                 # [slugs] from the live ranker on the snapshot
    nr.site_ce(query, slugs)               # {slug: [logits of the page's passages, in passage order]}
    nr.ndcg10_site, nr.randtest, nr.paired_t, nr.half_up, nr.Checks
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DENSE = HERE.parent / 'dense'
for p in (str(HERE), str(DENSE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import encode    # noqa: E402
import siteruns  # noqa: E402
import xenc      # noqa: E402

half_up = siteruns.half_up
ndcg_cran = siteruns.ndcg_cran
recall_cran = siteruns.recall_cran
ndcg10_site = siteruns.ndcg10_site
randtest = siteruns.randtest
fmean = siteruns.fmean
ROOT = siteruns.ROOT
LIBRARY = siteruns.LIBRARY


# ---- page checks ----------------------------------------------------------------------------------------
class Checks(siteruns.Checks):
    """siteruns.Checks with a DRAFT switch of its own (NR_DRAFT=1 reports mismatches instead of failing)."""

    def __call__(self, value, shown, what=''):
        import os
        if os.environ.get('NR_DRAFT'):
            places = len(shown.split('.')[1]) if '.' in shown else 0
            got = half_up(value, places)
            if got != shown:
                print(f'      [draft] {what or "value"}: computed {got}, script says {shown}')
            self.shown.append((shown, what))
            return got
        return super().__call__(value, shown, what)

    def done(self, slug):
        import os
        page = LIBRARY / f'{slug}.md'
        if os.environ.get('NR_DRAFT') and page.exists():
            text = page.read_text(encoding='utf-8')
            missing = [(s, w) for s, w in self.shown if s not in text]
            print(f'\n[draft] {len(missing)} of {len(self.shown)} values not on the page:')
            for s, w in missing:
                print('   ', s, '|', w)
            return
        return super().done(slug)


# ---- statistics -----------------------------------------------------------------------------------------
def paired_t(a, b):
    """Mean of b - a, standard deviation, t, two-sided p (t distribution), 95% interval; fsum throughout."""
    from scipy import stats
    d = [y - x for x, y in zip(a, b)]
    n = len(d)
    m = math.fsum(d) / n
    sd = math.sqrt(math.fsum((x - m) ** 2 for x in d) / (n - 1))
    se = sd / math.sqrt(n)
    t = m / se if se > 0 else float('nan')
    p = 2 * stats.t.sf(abs(t), n - 1) if se > 0 else float('nan')
    c = stats.t.ppf(0.975, n - 1)
    wins = sum(1 for x in d if x > 1e-12)
    losses = sum(1 for x in d if x < -1e-12)
    return {'mean': m, 'sd': sd, 'se': se, 't': t, 'p': p, 'lo': m - c * se, 'hi': m + c * se,
            'wins': wins, 'losses': losses, 'ties': n - wins - losses, 'n': n}


def rerank(cands, scores):
    """cands (a ranked list) re-sorted by scores (a dict or a list aligned with cands), highest first; equal
    scores keep the earlier stage's order."""
    if not isinstance(scores, dict):
        scores = dict(zip(cands, scores))
    pos = {d: i for i, d in enumerate(cands)}
    return sorted(cands, key=lambda d: (-scores[d], pos[d]))


# ---- Cranfield ------------------------------------------------------------------------------------------
_C = None
CRAN = {}


def cran():
    global _C
    if _C is None:
        _C = siteruns.cran()
        t = encode.cranfield_texts()
        CRAN['qids'] = sorted(_C.queries, key=int)
        CRAN['qtext'] = dict(zip(t['query_ids'], t['query_texts']))
        CRAN['dtext'] = dict(zip(t['doc_ids'], t['doc_texts']))
        CRAN['judged'] = {q: dict(_C.qrels[q]) for q in CRAN['qids']}
    return _C


_bm25 = {}
_dense = {}
_V = None


def bm25_run(q):
    C = cran()
    if q not in _bm25:
        _bm25[q] = C.bm25(C.queries[q])
    return _bm25[q]


def dense_run(q):
    global _V
    cran()
    if _V is None:
        v = encode.cranfield_vectors()
        _V = {'doc_ids': v['doc_ids'], 'D': v['docs'].astype(np.float64),
              'qpos': {x: i for i, x in enumerate(v['query_ids'])}, 'Q': v['queries'].astype(np.float64)}
    if q not in _dense:
        s = _V['D'] @ _V['Q'][_V['qpos'][q]]
        order = np.lexsort((np.arange(len(s)), -s))
        _dense[q] = [_V['doc_ids'][j] for j in order]
    return _dense[q]


def dense_cos(q, d):
    dense_run(q)
    j = _V['doc_ids'].index(d)
    return float(_V['D'][j] @ _V['Q'][_V['qpos'][q]])


def cran_ce(q, docs):
    """{doc: logit} for query q and the given abstracts (cached per pair in xenc's cache)."""
    cran()
    docs = list(docs)
    s = xenc.score([(CRAN['qtext'][q], CRAN['dtext'][d]) for d in docs])
    return dict(zip(docs, s))


# ---- this site ------------------------------------------------------------------------------------------
_site = None
# The judgments are read as they stood at this commit (the base of the part's branch), so that judgments
# added later (new pooled rankers) do not move the numbers on the pages; the query sets must be unchanged.
EVAL_COMMIT = 'c057efe'


def _git_tsv(rel):
    import subprocess
    txt = subprocess.run(['git', 'show', f'{EVAL_COMMIT}:{rel}'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8')
    lines = [l for l in txt.splitlines() if l.strip() and not l.startswith('#')]
    head = lines[0].split('\t')
    return [dict(zip(head, l.split('\t'))) for l in lines[1:]]


def pinned_qrels():
    """{qid: {slug: grade averaged over judges}} from qrels.tsv at EVAL_COMMIT (as metrics.qrels())."""
    acc = {}
    for r in _git_tsv('tools/search/eval/qrels.tsv'):
        acc.setdefault(r['qid'], {}).setdefault(r['slug'], []).append(float(r['grade']))
    return {q: {s: math.fsum(g) / len(g) for s, g in d.items()} for q, d in acc.items()}


def pinned_pool_rankers():
    """The ranker names in pool.tsv's ranks column at EVAL_COMMIT, with their counts."""
    out = {}
    for r in _git_tsv('tools/search/eval/pool.tsv'):
        for part in (r.get('ranks') or '').split(','):
            if part.strip():
                name = part.split(':')[0]
                out[name] = out.get(name, 0) + 1
    return out


POOL_COMMIT = '82a5d2f'   # the 13 November pool (1,200 pairs) that the judgments at EVAL_COMMIT were made on


def _git_tsv_at(rev, rel):
    import subprocess
    txt = subprocess.run(['git', 'show', f'{rev}:{rel}'], cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8')
    lines = [l for l in txt.splitlines() if l.strip() and not l.startswith('#')]
    head = lines[0].split('	')
    return [dict(zip(head, l.split('	'))) for l in lines[1:]]


def pool_membership(depth=20):
    """Counts over the snapshot's BM25F top `depth` pages of the 60 topical queries: pairs in the 13 November pool,
    pairs judged at EVAL_COMMIT, judged-and-in-pool, not in the pool, in the pool but unjudged."""
    pool = {(r['qid'], r['slug']) for r in _git_tsv_at(POOL_COMMIT, 'tools/search/eval/pool.tsv')}
    S, qr = site(), pinned_qrels()
    pairs = [(q['qid'], s) for q in S['topical'] for s in bm25f(q['query'], depth)]
    judged = {(q, s) for q, s in pairs if s in qr.get(q, {})}
    inpool = {p for p in pairs if p in pool}
    return {'pairs': len(pairs), 'pool_size': len(pool), 'in_pool': len(inpool), 'judged': len(judged),
            'not_in_pool': len(pairs) - len(inpool), 'in_pool_unjudged': len(inpool - judged),
            'judged_outside_pool': len(judged - inpool)}


def skim_kappa():
    """The skim judge's quadratic-weighted kappa against the owner, read from judgment-sets.tsv at EVAL_COMMIT."""
    import re
    for r in _git_tsv('tools/search/eval/judgment-sets.tsv'):
        if r['name'] == 'claude-sonnet-5-5-skim':
            return float(re.search(r'quadratic-weighted kappa ([0-9]+\.[0-9]+)', r['protocol']).group(1))


def site():
    global _site
    if _site is None:
        qs, _live = encode.site_topical()
        qrels = pinned_qrels()
        assert [(q['qid'], q['query']) for q in qs] == [(r['qid'], r['query']) for r in _git_tsv('tools/search/eval/topical.tsv')], \
            'topical.tsv changed since ' + EVAL_COMMIT
        passages = encode.site_passages()
        by_slug = {}
        for p in passages:
            by_slug.setdefault(p['slug'], []).append(p)
        known, n_known = siteruns.known_items()
        _site = {'index': siteruns.site_index(), 'passages': passages, 'by_slug': by_slug,
                 'topical': qs, 'qrels': qrels, 'known': known, 'n_known_all': n_known}
    return _site


def bm25f(query, limit=100):
    return siteruns.bm25f(site()['index'], query, limit)


def site_ce(query, slugs):
    """{slug: [logit of each passage of the page, in passage order]}; pages with no passage get []."""
    S = site()
    pairs, owner = [], []
    for slug in slugs:
        for p in S['by_slug'].get(slug, []):
            pairs.append((query, p['text']))
            owner.append(slug)
    s = xenc.score(pairs) if pairs else []
    out = {slug: [] for slug in slugs}
    for slug, v in zip(owner, s):
        out[slug].append(float(v))
    return out


if __name__ == '__main__':
    S = site()
    for depth in (10, 20, 50):
        n_t = sum(len(S['by_slug'].get(s, [])) for q in S['topical'] for s in bm25f(q['query'], depth))
        n_k = sum(len(S['by_slug'].get(s, [])) for q in S['known'] for s in bm25f(q['query'], depth))
        print(f'depth {depth}: topical passages {n_t:,}, known-item passages {n_k:,}')
    cran()
    for depth in (20, 50, 100):
        print('cranfield pairs at depth', depth, sum(min(depth, len(bm25_run(q))) for q in CRAN['qids']))
