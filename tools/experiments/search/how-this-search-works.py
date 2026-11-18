"""Worked examples for the library article "How This Search Works" (/library/how-this-search-works).

Every number the article quotes about the live index is printed here, section by section:
  1. the index: pages, terms, postings, positions, field lengths;
  2. text analysis of one sentence, step by step, and some stemmer conflations;
  3. the postings of one term in one article;
  4. query trees for example queries, and the edge cases of the query language;
  5. a BM25F score worked term by term and field by field, with the title bonus and the
     ranking it produces (also written to data/how-this-search-works.json for the figure);
  6. spelling correction on example queries;
  7. a snippet and the API's passages;
  8. the export for instant results, and an example of typed text;
  9. the title test: how many pages are first for their own title only because of the
     exact-title rule or the title bonus;
 10. the known-item evaluation (the same measures as tools/search/evaluate.py).
 11. how tools/analysis/textnorm.py shares the tokenizer and stemmer (stop list sizes,
     stems compared on the whole vocabulary), quoted by the companion article
     "How the Content Analysis Tools Work" (/library/how-the-content-analysis-tools-work).

The index is rebuilt from the current pages, so the numbers move whenever a page is added or
edited (this article included: it is one of the pages it measures).

Run from the repository root with the project's virtual environment:
    .venv/Scripts/python.exe tools/experiments/search/how-this-search-works.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

import app.search as S  # noqa: E402
from app.query import parse  # noqa: E402
from app.routes import app, search_index as s, wiki, _INDEX_JSON, _INDEX_GZ  # noqa: E402

OUT = Path(__file__).with_name('data') / 'how-this-search-works.json'
data = {}


def head(title):
    print('\n' + '=' * 8, title)


def doc_of(slug):
    return next(i for i, d in enumerate(s.docs) if d['slug'] == slug)


def plain(markup):
    return str(markup).replace('<mark>', '[').replace('</mark>', ']').replace('&#39;', "'").replace('&quot;', '"')


# ---------------------------------------------------------------- 1. the index
head('1. the index')
sections = Counter(d['section'] for d in s.docs)
pairs = sum(len(s._docs_with(t)) for t in s.postings)
positions = sum(S.count(pos) for by_field in s.postings.values() for by_doc in by_field.values()
                for pos in by_doc.values())
tokens_total = sum(sum(s.length[f]) for f in S.FIELDS)
print(f'pages {s.N} ({dict(sections)}), topic pages {sum(d["type"] == "topic" for d in s.docs)}')
print(f'index terms {len(s.postings):,}; surface words {len(s.word_freq):,}')
print(f'postings (term, page pairs) {pairs:,}; positions {positions:,}; tokens incl. stop words {tokens_total:,}')
print('average field length (tokens, stop words counted):', {f: round(s.avg[f], 3) for f in S.FIELDS})
print('weights', S.WEIGHTS, 'b', S.B, 'k1', S.K1, 'title bonus', S.TITLE_BONUS)
print(f'stop words {len(S.STOP)}:', ' '.join(sorted(S.STOP)))
print(f'build time on this machine {s.build_ms:.0f} ms (varies)')
top_df = sorted(s.df.items(), key=lambda x: -x[1])[:8]
print('highest df:', [(t, df) for t, df in top_df])
hapax = sum(1 for df in s.df.values() if df == 1)
print(f'terms in exactly one page: {hapax:,} ({hapax / len(s.df):.0%})')

# ---------------------------------------------------------------- 2. analysis
head('2. analysis of one sentence')
sentence = 'The crawlers were crawling Schütze\'s pages, and (μ,λ)-ES appeared in the summaries.'
folded = S.fold(sentence)
print('folded :', folded)
toks = S.tokens(sentence)
print('tokens :', toks)
pos_terms = [(i, t, None if t in S.STOP else S.stem(t)) for i, t in enumerate(toks)]
print('terms with positions (None = stop word, position still counted):')
for i, t, st in pos_terms:
    print(f'   {i:2d} {t:10s} -> {st}')
words = ['stemmer', 'stemmers', 'stemming', 'stems', 'stem', 'university', 'universe', 'universal',
         'politeness', 'politness', 'policy', 'es', 'e', 'evaluation', 'evaluate', 'relativity', 'relative',
         'general', 'generalization', 'organization', 'organ', 'retrieval', 'retrieve', 'search', 'searching',
         'works', 'working', 'how']
print('stems:', {w: S.stem(w) for w in words})
for t in ('univers', 'stem', 'stemmer', 'polit', 'organ', 'gener', 'e'):
    print(f'   surface forms of {t!r} (df {s.df.get(t, 0)}):', s.surface[t].most_common(8))

# ---------------------------------------------------------------- 3. postings
head('3. postings')
d_ps = doc_of('porter-stemmer')
for t in ('porter', 'stemmer'):
    fp = s.fields_of(t, d_ps)
    print(f'{t!r} in porter-stemmer: ' + '; '.join(f'{f}: tf {S.count(p)} first {list(S.unpack(p)[:6])}'
                                                   for f, p in fp.items()))
    print(f'   df {s.df[t]} of {s.N}')
print('field lengths of porter-stemmer:', {f: s.length[f][d_ps] for f in S.FIELDS})

# ---------------------------------------------------------------- 4. queries
head('4. query trees')
for q in ['porter stemmer', '"inverted index"', '+stemmer porter', 'bm25 -bm25f', 'title:pagerank',
          'crawl*', 'k-means', '"k-means"', '(stemming OR lemmatization) AND NOT porter',
          'stemming lemmatization -porter', 'a AND OR b', '(paper OR date']:
    tree, notes = parse(q)
    r = s.search(q, limit=3, correct=False)
    print(f'{q!r}\n   tree {tree}\n   notes {r["notes"]}; total {r["total"]}; terms {r["terms"]};'
          f' top {[h["slug"] for h in r["hits"]]}')

head('4b. edge cases')
for q in ['(μ,λ)-ES', '(μ, λ)-ES', '(1+1)-ES', '(selection OR mutation)-ES', '(selection OR mutation) -ES',
          'evolution', 'evolution -ES', 'mu lambda', 'μ', 'mu', 'σ', 'Σ', 'sigma', 'porter', 'the AND pagerank', 'λόγος', 'привет', 'the', 'NOT the',
          '"department of defense"', 'retrieval -e']:
    tree, notes = parse(q)
    r = s.search(q, limit=3, correct=False)
    print(f'{q!r}\n   tree {tree}\n   notes {r["notes"]}; total {r["total"]}; terms {r["terms"]};'
          f' top {[(h["slug"], h["score"]) for h in r["hits"]]}')
print(f'pages containing the term "es": {s.df.get("es", 0)}')
print('"selection OR mutation" total:', s.search('selection OR mutation', limit=1, correct=False)['total'])
km = s.search('k-means', limit=1000, correct=False)
k_pages = s._docs_with('k')
print(f'"k-means": total {km["total"]}; containing "mean" {s.df["mean"]}; containing "k" {s.df["k"]};'
      f' matched only through "mean" (no "k"):'
      f' {sum(1 for h in km["hits"] if h["doc"] not in k_pages)}')
for q in ("Fisher's", 'Fisher', '"Fisher\'s exact test"', '"Fisher exact test"', "Fisher’s"):
    print(f'{q!r}: total {s.search(q, limit=1, correct=False)["total"]}')
print(f'pages containing the term "e" (from ES, e.g., e-mail ...): {s.df.get("e", 0)}')
print('surface words indexed as "e":', s.surface['e'].most_common(6))
r = s.search('mu lambda', limit=100, correct=False)
rank = [h['slug'] for h in r['hits']].index('mu-lambda-selection-and-self-adaptation') + 1
print(f'"mu lambda": mu-lambda-selection-and-self-adaptation at rank {rank} of {r["total"]}')
r = s.search('(μ,λ)-ES', limit=500, correct=False)
rank = [h['slug'] for h in r['hits']].index('mu-lambda-selection-and-self-adaptation') + 1
print(f'"(μ,λ)-ES": mu-lambda-selection-and-self-adaptation at rank {rank} of {r["total"]}')
r = s.search('mu lambda selection', limit=3, correct=False)
print('"mu lambda selection" top:', [h['slug'] for h in r['hits']])
d_mu = doc_of('mu-lambda-selection-and-self-adaptation')
print('mu-lambda article fields holding mu:', {f: S.count(p) for f, p in s.fields_of('mu', d_mu).items()},
      'lambda:', {f: S.count(p) for f, p in s.fields_of('lambda', d_mu).items()})
print('mu-lambda title terms:', sorted(s.docs[d_mu]['title_terms']))

# A stop word inside a quoted phrase holds a place but is not checked: which words fill
# that place in the pages a phrase matches?
head('4c. stop word inside a phrase')
for q in ('"rate of change"', '"bag of words"', '"one of the"'):
    ws = q.strip('"').split()
    r = s.search(q, limit=500, correct=False)
    fill = {}
    for h in r['hits']:
        for sent in s.docs[h['doc']]['sentences']:
            tk = S.tokens(sent)
            for i in range(len(tk) - 2):
                if (S.stem(tk[i]), S.stem(tk[i + 2])) == (S.stem(ws[0]), S.stem(ws[2]))                         and tk[i] not in S.STOP and tk[i + 2] not in S.STOP:
                    fill.setdefault(tk[i + 1], []).append((h['slug'], sent[:120]))
    print(q, 'total', r['total'], 'terms', r['terms'])
    for w, where in fill.items():
        if w != ws[1]:
            print(f'   middle word {w!r}:', where[:2])

head('4d. the possessive s')
print('stem("s") =', repr(S.stem('s')), '; pages holding the empty term:', s.df.get(''),
      '; surface:', s.surface[''].most_common(3))
for q in ('s', "Porter's", "\"porter's stemmer\""):
    r = s.search(q, limit=2, correct=False)
    print(f'{q!r}: total {r["total"]}, terms {r["terms"]}, top {[h["slug"] for h in r["hits"]]}')
print('top df terms "it" and "us" come from:', s.surface['it'].most_common(3), s.surface['us'].most_common(4))

# ---------------------------------------------------------------- 5. BM25F worked
head('5. BM25F worked: "porter stemmer"')
query = 'porter stemmer'
r = s.search(query, limit=8, correct=False)
terms = r['terms']
print('terms', terms, 'total', r['total'])
for t in terms:
    print(f'   idf({t}) = ln(1 + ({s.N} - {s.df[t]} + 0.5)/({s.df[t]} + 0.5)) = {s.idf(t):.4f}')


def trace(doc, verbose=True):
    contrib = {}
    for t in terms:
        fp = s.fields_of(t, doc)
        tf_tilde = 0.0
        if verbose:
            print(f'   term {t!r} in {s.docs[doc]["slug"]}')
        for f in S.FIELDS:
            if f not in fp:
                continue
            L, avg = s.length[f][doc], s.avg[f]
            Bf = 1 - S.B[f] + S.B[f] * L / avg
            part = S.WEIGHTS[f] * S.count(fp[f]) / Bf
            tf_tilde += part
            if verbose:
                print(f'      {f:8s} tf {S.count(fp[f]):3d}  len {L:6d}  avg {avg:9.3f}  B {Bf:.4f}  w*tf/B {part:9.4f}')
        sat = tf_tilde / (S.K1 + tf_tilde) if tf_tilde else 0.0
        contrib[t] = s.idf(t) * sat
        if verbose:
            print(f'      pseudo tf {tf_tilde:.3f}; saturation {sat:.4f}; contribution {contrib[t]:.4f}')
    bonus = s.title_bonus(terms, doc)
    total = sum(contrib.values()) + bonus
    assert abs(s._bm25f(terms, doc) + bonus - total) < 1e-9
    if verbose:
        print(f'   BM25F {sum(contrib.values()):.4f} + title bonus {bonus:.4f} = {total:.4f}')
    return contrib, bonus, total


ranked = []
for i, h in enumerate(r['hits'][:5]):
    d = h['doc']
    contrib, bonus, total = trace(d, verbose=i < 3)
    exact = s.docs[d]['title_terms'] == frozenset(terms)
    ranked.append({'slug': h['slug'], 'title': h['title'], 'contrib': contrib, 'bonus': bonus,
                   'total': total, 'exact_title': exact})
    print(f'rank {i + 1}: {h["slug"]} ({h["title"]}) score {h["score"]} exact title {exact}')
data['worked'] = {'query': query, 'terms': terms, 'ranked': ranked,
                  'idf': {t: s.idf(t) for t in terms}}

# ---------------------------------------------------------------- 6. spelling
head('6. spelling')
for q in ['Porter stemer', 'pagernak', 'retreival', 'kmeans', 'politness', 'bm52', 'evolutionary algoritm']:
    r = s.search(q, limit=3)
    sug = s.suggest(q)
    print(f'{q!r}: suggest {sug}; corrected_from {r["corrected_from"]}; query run {r["query"]!r};'
          f' suggestion shown {r["suggestion"]!r}; total {r["total"]}; top {[h["slug"] for h in r["hits"]]}')
    for w in q.lower().split():
        t = s._stems(w)
        print(f'     {w!r} -> term {t!r} df {s.df.get(t, 0)} word_freq {s.word_freq.get(w, 0)}')
print('edit distances:', {(a, b): S.edit_distance(a, b) for a, b in
                          [('stemer', 'stemmer'), ('pagernak', 'pagerank'), ('retreival', 'retrieval'),
                           ('politness', 'politeness')]})
print('bigrams of "stemer":', sorted(S._bigrams('stemer')))
print(f'bigram index: {len(s.gram_index):,} bigrams over {sum(1 for w in s.words if w.isalpha()):,} alphabetic words')

# ---------------------------------------------------------------- 7. snippets, passages
head('7. snippet and passages')
r = s.search('porter stemmer', limit=1, correct=False)
print('snippet:', plain(r['hits'][0]['snippet']))
for p in s.passages(r['hits'][0]['doc'], r['terms']):
    print('passage:', p['heading'], '#' + p['anchor'], len(p['text']), 'chars:', p['text'][:160])
print('passages in porter-stemmer:', len(s.docs[d_ps]['passages']))
with app.test_client() as c:
    js = c.get('/api/search?q=porter%20stemmer&limit=2').get_json()
    print('api/search keys', list(js), 'total', js['total'], 'results',
          [(x['title'], x['url'], x['score'], [p['url'] for p in x['passages']]) for x in js['results']])
    pg = c.get('/api/page/porter-stemmer?max_chars=5000').get_json()
    print('api/page: total_sections', pg['total_sections'], 'returned', len(pg['sections']),
          'next_offset', pg['next_offset'])
    oa = c.get('/openapi.json').get_json()
    print('openapi paths', list(oa['paths']), 'operations', [v['get']['operationId'] for v in oa['paths'].values()])
    bad = c.get('/api/search')
    print('/api/search without q ->', bad.status_code, bad.get_json())

# ---------------------------------------------------------------- 8. export
head('8. export for instant results')
ex = json.loads(_INDEX_JSON)
print(f'export JSON {len(_INDEX_JSON):,} bytes; gzip level 9 {len(_INDEX_GZ):,} bytes'
      f' ({len(_INDEX_GZ) / len(_INDEX_JSON):.0%})')
print(f'docs {len(ex["docs"])}, postings lists {len(ex["postings"])}, weights {sum(len(p) for p in ex["postings"]) // 2:,},'
      f' words {len(ex["words"]):,}')
print('keys', list(ex))
t_id = {t: i for i, t in enumerate(sorted(s.postings))}
pl = ex['postings'][t_id['stemmer']]
print(f'"stemmer" is term {t_id["stemmer"]}; its list starts', pl[:6], f'({len(pl) // 2} pages)')
print('word rows:', [w for w in ex['words'] if w[0] in ('stemmer', 'stemmers', 'the')])
print('porter-stemmer weight for porter:', ex['postings'][t_id['porter']][ex['postings'][t_id['porter']].index(d_ps) + 1],
      'for stemmer:', pl[pl.index(d_ps) + 1])
typed = 'porter ste'
print(f'typed {typed!r} = server query "porter ste*"; prefix terms:', s.expand_prefix('ste', limit=16))
r = s.search('porter ste*', limit=5, correct=False)
print('   server top:', [(h['slug'], h['score']) for h in r['hits']])
for h in r['hits'][:2]:
    print(f'   {h["slug"]} contributions:',
          {t: round(s._bm25f([t], h['doc']), 3) for t in r['terms'] if h['doc'] in s._docs_with(t)})

# ---------------------------------------------------------------- 9. title test
head('9. title test')
first_plain, first_nobonus, fails = 0, 0, []
needs_tier, needs_bonus = [], []
for a in wiki.all():
    rr = s.search(a['title'], limit=500, correct=False)
    if not rr['hits'] or rr['hits'][0]['slug'] != a['slug']:
        fails.append(a['slug'])
        continue
    t = rr['terms']
    scores = {h['slug']: (h['score'], s._bm25f(t, h['doc'])) for h in rr['hits']}
    by_score = max(scores, key=lambda x: scores[x][0])
    by_bm25f = max(scores, key=lambda x: scores[x][1])
    if by_score != a['slug']:
        needs_tier.append((a['slug'], by_score))
    if by_bm25f != a['slug']:
        needs_bonus.append((a['slug'], by_bm25f))
print(f'pages {s.N}; first for own title: {s.N - len(fails)}; failures {fails}')
print(f'would not be first by score alone (needs the exact-title rule): {len(needs_tier)}', needs_tier[:12])
print(f'would not be first by BM25F alone (no bonus, no rule): {len(needs_bonus)}', needs_bonus[:12])
same_terms = Counter(d['title_terms'] for d in s.docs)
print('title term sets shared by two pages:', [sorted(k) for k, v in same_terms.items() if v > 1])
print('own title terms:', sorted(s.docs[doc_of('how-this-search-works')]['title_terms'])
      if any(d['slug'] == 'how-this-search-works' for d in s.docs) else 'not indexed yet')
rr = s.search('How This Search Works', limit=3, correct=False)
print('"How This Search Works" top:', [(h['slug'], h['score']) for h in rr['hits']], 'total', rr['total'])
rr = s.search('how search works', limit=3, correct=False)
print('"how search works" top:', [(h['slug'], h['score']) for h in rr['hits']])

# ---------------------------------------------------------------- 10. evaluation
head('10. known-item evaluation (as tools/search/evaluate.py)')
rows = [l.split('\t') for l in (ROOT / 'tools/search/queries.tsv').read_text(encoding='utf-8').splitlines()
        if l.strip() and not l.startswith('#')]
half = len(rows) // 2
for name, qs in (('tuning', rows[:half]), ('held out', rows[half:])):
    rr_, s1, s3 = [], 0, 0
    for q, target in qs:
        sl = [h['slug'] for h in s.search(q, limit=50)['hits']]
        rk = sl.index(target) + 1 if target in sl else None
        rr_.append(1 / rk if rk else 0)
        s1 += rk == 1
        s3 += bool(rk and rk <= 3)
        if rk != 1:
            print(f'   miss: {q!r} -> {target} at rank {rk}; first {sl[:1]}')
    print(f'{name}: n {len(qs)}, MRR {sum(rr_) / len(qs):.3f}, S@1 {s1}/{len(qs)}, S@3 {s3}/{len(qs)}')

# ---------------------------------------------------------------- 11. analysis tools
head('11. the analysis tools share the analysis')
from tools.analysis import textnorm  # noqa: E402
print(f'search stop list {len(S.STOP)} words; analysis stop list {len(textnorm.STOP)} words;'
      f' search stop words missing from the analysis list: {sorted(S.STOP - textnorm.STOP)}')
print('token pattern identical:', textnorm._TOKEN.pattern == S._TOKEN.pattern)
vocab = list(s.word_freq)
print(f'stems agree on all {len(vocab):,} surface words:', all(textnorm.stem(w) == S.stem(w) for w in vocab))
sample = 'Inverted indexes store the postings of each term.'
print('content_tokens:', textnorm.content_tokens(sample), '| search analyze:', S.analyze(sample))

OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
print('\nwrote', OUT.relative_to(ROOT))
