"""Tests of the hybrid search (app/hybrid.py, app/dense.py). Run from the repository root:

    python tools/search/test_hybrid.py

In CI (production packages only) it checks that the hybrid loaded, the setting and the fallbacks, and that
the site's results are the fusion of its own two rankings on the 260 evaluation queries. With the
repository's development environment it also checks the parts against their references:
- the tokenizer, token for token, against the `tokenizers` package on every passage, query and title
  (needs `tokenizers` and the model's tokenizer.json, which this test downloads into the dense cache);
- the site's ranking against tools/search/eval/rankers.py 'hybrid-rrf' (PyTorch and sentence-transformers):
  identical lists, except where (a) a page whose title is exactly the query's words is moved first
  (hybrid.TITLE_FIRST), or (b) the two encoders' dense lists differ by pages whose reference cosines are
  within NEAR_TIE of each other (float rounding between onnxruntime and PyTorch).
Those two run only where the packages are installed; otherwise each says it was skipped.
"""
import os
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools' / 'search' / 'eval'))
os.environ.setdefault('HOME_STATS_WAREHOUSE', '0')

from app import dense, hybrid  # noqa: E402
from app.routes import search_index as s, searcher, wiki  # noqa: E402

NEAR_TIE = 1e-5
failures = []


def check(name, cond):
    print(('ok    ' if cond else 'FAIL  ') + name)
    if not cond:
        failures.append(name)


def eval_queries():
    qs = []
    for name, col in (('topical.tsv', 'query'), ('known_items.tsv', 'query')):
        lines = [l for l in (ROOT / 'tools/search/eval' / name).read_text(encoding='utf-8').splitlines()
                 if l.strip() and not l.startswith('#')]
        head = lines[0].split('\t')
        qs += [l.split('\t')[head.index(col)] for l in lines[1:]]
    return list(dict.fromkeys(qs))


QUERIES = eval_queries()

# ---- loaded, and the setting ---------------------------------------------------------------------------
if not hybrid.enabled_by_setting():
    print('SEARCH_HYBRID is off: only the BM25F checks run')
check('the hybrid is loaded (build it with tools/search/dense_build.py)', searcher.hybrid or not hybrid.enabled_by_setting())
check('setting: default on', hybrid.enabled_by_setting({}))
check('setting: 0, off, false, no turn it off',
      not any(hybrid.enabled_by_setting({'SEARCH_HYBRID': v}) for v in ('0', 'off', 'FALSE', ' no ')))
off = hybrid.build(s, wiki.all(), environ={'SEARCH_HYBRID': '0'})
check('setting off: no dense index, results are BM25F', off.dense is None and all(
    [h['slug'] for h in off.search(q)['hits']] == [h['slug'] for h in s.search(q)['hits']] for q in QUERIES[:40]))
check('setting off: the result says bm25f', off.search('pagerank')['ranking'] == 'bm25f')

# ---- fallbacks: never fail the app ---------------------------------------------------------------------
with tempfile.TemporaryDirectory() as tmp:
    check('missing model and vectors: None, no exception', dense.load(wiki.all(), Path(tmp) / 'v.npz', Path(tmp)) is None)
if searcher.hybrid:
    fewer = [a for a in wiki.all() if a['slug'] != 'pagerank']
    check('vectors built from other pages: None', dense.load(fewer) is None)
    edited = [dict(a, body=a['body'] + ' x') if a['slug'] == 'pagerank' else a for a in wiki.all()]
    check('vectors built before an edit: None', dense.load(edited) is None)


    class Broken:
        def search(self, *a, **k):
            raise RuntimeError('encoder failed')
    broken = hybrid.HybridSearch(s, Broken())
    r = broken.search('how do search engines use links between pages')
    check('an encoder error answers that query with BM25F', r['ranking'] == 'bm25f' and r['hits'])

# ---- which queries are fused ---------------------------------------------------------------------------
check('fusable: plain words', all(hybrid.fusable(q) for q in
      ('how do crawlers find pages', '(1+1)-ES', 'crawl*', 'why (μ,λ) beats (μ+λ)', '(a b) c')))
check('not fusable: operators', not any(hybrid.fusable(q) for q in
      ('"inverted index"', 'bm25 -bm25f', '+stemmer x', 'title:pagerank', 'a AND b', 'a OR b', 'NOT a',
       '(a OR b) c', '(a b) "c d"', '(a b) title:c', '(a b) -c')))
check('every evaluation query is fused', all(hybrid.fusable(q) for q in QUERIES))
if searcher.hybrid:
    check('operators: BM25F results', all(searcher.search(q)['ranking'] == 'bm25f' and
          [h['slug'] for h in searcher.search(q, limit=50)['hits']] == [h['slug'] for h in s.search(q, limit=50)['hits']]
          for q in ('"inverted index"', 'stemming AND NOT porter', 'title:crawl*', 'bm25 -bm25f')))
    check('nothing matched: no results, a suggestion', searcher.search('zzzzqx')['total'] == 0
          and searcher.search('retreival')['ranking'] == 'hybrid')
    check('stop words only: no results', searcher.search('the of and')['total'] == 0)

# ---- the fusion of the site's own two rankings ---------------------------------------------------------
if searcher.hybrid:
    bad = []
    for q in QUERIES:
        lex = [h['slug'] for h in s.search(q, limit=100)['hits']]
        den = [slug for slug, _ in searcher.dense.search(q, 100)]
        scores, fused = hybrid.rrf([lex, den])
        terms = frozenset(s.search(q, limit=1)['terms'])
        fused.sort(key=lambda x: s.docs[searcher.doc_of[x]]['title_terms'] != terms)
        got = searcher.search(q, limit=len(fused))
        if [h['slug'] for h in got['hits']] != fused or got['total'] != len(fused):
            bad.append(q)
    check(f'site results = RRF of its BM25F top 100 and dense top 100 on {len(QUERIES)} queries ({len(bad)} differ)', not bad)
    for q in bad[:5]:
        print('      ', q)
    # Pages of results continue each other; the section filter applies to both rankings.
    q = 'how do search engines use links between pages'
    one, two = searcher.search(q, limit=20), searcher.search(q, limit=20, offset=20)
    check('pages: the second page continues the first',
          [h['slug'] for h in one['hits'] + two['hits']] == [h['slug'] for h in searcher.search(q, limit=40)['hits']])
    for sec in ('wiki', 'library'):
        r = searcher.search(q, limit=200, section=sec)
        check(f'section {sec}: every result in it', r['hits'] and all(h['section'] == sec for h in r['hits']))
    check('hits carry snippets and fused scores', all(h['snippet'] is not None and 0 < h['score'] < 0.034
                                                     for h in searcher.search(q)['hits']))
    r = searcher.search('Porter stemer')
    check('spelling correction kept', r['corrected_from'] == 'Porter stemer' and r['hits'][0]['slug'] == 'porter-stemmer')

# ---- references (development environment only) ---------------------------------------------------------
try:
    import tokenizers
except ImportError:
    tokenizers = None
if tokenizers is None or not searcher.hybrid:
    print('skip  tokenizer against `tokenizers` (not installed, or no dense index)')
else:
    import urllib.request
    sys.path.insert(0, str(ROOT / 'tools' / 'search'))
    import dense_build
    tj = dense_build.CACHE / 'model' / dense.REVISION[:12] / 'tokenizer.json'
    if not tj.exists():
        tj.parent.mkdir(parents=True, exist_ok=True)
        url = dense_build.HUB.format(model=dense.MODEL, revision=dense.REVISION, path='tokenizer.json')
        tj.write_bytes(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})).read())
    T = tokenizers.Tokenizer.from_file(str(tj))
    T.enable_truncation(dense.MAX_LEN)
    T.no_padding()
    sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'neural-ranking'))
    import sitedense
    texts = [p['text'] for p in sitedense.passages_of(wiki.all())] + QUERIES + [a['title'] for a in wiki.all()]
    texts += ['ΣΑΣ ΟΔΟΣ', 'Schütze naïve​café', 'x\x0by\x0cz\x85w', '检索 привет', 'İstanbul ǅ ß ﬁ',
              'a' * 150, '(μ,λ)-ES ∀x∈ℝ', '😀 ™ © ½', 'the [CLS] vector, [SEP]x [cls] [MASK]']
    W = searcher.dense.encoder.tokenizer
    ref = T.encode_batch(texts)
    differ = [t for t, e in zip(texts, ref) if W.encode(t) != e.ids]
    check(f'tokenizer = tokenizers on {len(texts)} texts ({len(differ)} differ)', not differ)

try:
    import torch  # noqa: F401
    import sentence_transformers  # noqa: F401
    have_torch = True
except ImportError:
    have_torch = False
if not have_torch or not searcher.hybrid:
    print("skip  against rankers.py 'hybrid-rrf' (needs PyTorch and sentence-transformers, and the dense index)")
else:
    import rankers
    rankers._pages = wiki.all()
    ref = rankers.build('hybrid-rrf')
    sd = rankers._sitedense()
    exact = title_moved = near_tie = 0
    unexplained = []
    for q in QUERIES:
        want = ref(q, 100)
        got = [h['slug'] for h in searcher.search(q, limit=100)['hits']]
        if got == want:
            exact += 1
            continue
        # (a) the title rule alone: apply it to the reference and compare.
        terms = frozenset(s.search(q, limit=1)['terms'])
        moved = sorted(want, key=lambda x: s.docs[searcher.doc_of[x]]['title_terms'] != terms)
        if moved == got:
            title_moved += 1
            continue
        # (b) near ties between the encoders' dense lists, judged by the reference's own cosines.
        ref_dense = ref.dense.search(q, 10 ** 6)
        cos = {slug: c for slug, c, _ in ref_dense}
        mine = [slug for slug, _ in searcher.dense.search(q, 100)]
        theirs = [slug for slug, _, _ in ref_dense[:100]]
        if all(abs(cos[a] - cos[b]) < NEAR_TIE for a, b in zip(mine, theirs)):
            near_tie += 1
            continue
        unexplained.append(q)
    check(f"site = rankers.py 'hybrid-rrf' on {len(QUERIES)} queries: {exact} identical top 100s, "
          f"{title_moved} differ by the title rule only, {near_tie} by dense near ties (< {NEAR_TIE}), "
          f"{len(unexplained)} otherwise", not unexplained)
    for q in unexplained[:5]:
        print('      ', q)

print(f'{len(failures)} failures')
sys.exit(1 if failures else 0)
