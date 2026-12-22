"""retrieval-in-a-loop: the site's JSON API as a retrieval tool, and two small recorded model runs.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe: Flask and the site's
packages, NumPy, PyTorch CPU and sentence-transformers for the encoder, anthropic for llm.py).

    python retrieval-in-a-loop.py trace          # part 1, no model: the API called through Flask's test client
    python retrieval-in-a-loop.py hyde [--live]  # part 2: HyDE on the known-item queries (llm.py batch runs)
    python retrieval-in-a-loop.py tools [--live] # part 3: a model answering three questions with the two tools
    python retrieval-in-a-loop.py                # every number of the page from the recorded data, checked

The site. Parts 1 and 3 run the site as it was at commit SITE_COMMIT (git archive of app/ into a folder of the
system temp directory, made once by site_dir()), through Flask's test client: no network, nothing sent to the
public site, and later edits to the pages do not change the responses. The responses are recorded in
data/retrieval-in-a-loop-trace.json (part 1) and in the model run files (part 3).

Part 2 (HyDE, Gao et al. 2023) uses the frozen snapshot of the page Dense Passage Retrieval (encode.py: 679 pages at
commit 643484d, 11,264 passages, sentence-transformers/all-MiniLM-L6-v2 at
1110a243fdf4706b3f48f1d95db1a4f5529b4d41) and the known-item queries whose target is in it
(tools/search/eval/known_items.tsv at commit EVAL_COMMIT). For each query a model writes a passage from
HyDE's web-search instruction; the query vector is the mean of the unit vectors of the passages and of the
query (HyDE's Equation 8), and pages are ranked by their best passage (MaxP). No query text is printed or
written to a data file other than the model run files (which hold the prompts sent).
"""
import json
import math
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'tools' / 'experiments' / 'dense'))
import llm  # noqa: E402

SITE_COMMIT = '817b13a'
EVAL_COMMIT = '3dcfc7e'
SITE_DIR = Path(tempfile.gettempdir()) / 'rag-loop-site'
TRACE = HERE / 'data' / 'retrieval-in-a-loop-trace.json'
OUT = HERE / 'data' / 'retrieval-in-a-loop.json'
SLUG = 'retrieval-in-a-loop'
HYDE_INSTRUCTION = 'Please write a passage to answer the question\nQuestion: {q}\nPassage:'   # HyDE, A.1.1
# The first runs (loop-hyde-haiku, loop-hyde-opus, max_tokens 400) were cut off by the models' thinking (Haiku 5.5
# spent all 400 tokens thinking); they are kept as recorded and superseded by these, with effort low and 1,024 tokens.
HYDE_RUNS = {'haiku': ('loop-hyde-haiku-1024', llm.HAIKU, 4), 'opus': ('loop-hyde-opus-1024', llm.OPUS, 1)}
HYDE_MAX_TOKENS = 1024


# ---- the site at a fixed commit, through the test client -------------------------------------------------
def site_dir():
    done = SITE_DIR / f'complete-{SITE_COMMIT}'
    if not done.exists():
        SITE_DIR.mkdir(parents=True, exist_ok=True)
        tar = SITE_DIR / 'app.tar'
        with open(tar, 'wb') as f:
            subprocess.run(['git', '-C', str(ROOT), 'archive', SITE_COMMIT, 'app'], stdout=f, check=True)
        with tarfile.open(tar) as t:
            t.extractall(SITE_DIR)
        tar.unlink()
        done.write_text(SITE_COMMIT)
    return SITE_DIR


_client = None


def client():
    global _client
    if _client is None:
        d = str(site_dir())
        if d not in sys.path:
            sys.path.insert(0, d)
        t0 = time.time()
        from app import app   # the site of SITE_COMMIT (its own app/ package, found first on sys.path)
        assert Path(sys.modules['app'].__file__).resolve().parent == (site_dir() / 'app').resolve()
        _client = app.test_client()
        print(f'site at {SITE_COMMIT} loaded in {time.time() - t0:.0f} s', file=sys.stderr)
    return _client


def get(path):
    r = client().get(path)
    return r.status_code, r.get_json()


# ---- part 1: a scripted trace of the two operations ------------------------------------------------------
TRACE_CALLS = [
    '/openapi.json',
    '/api/search?q=reciprocal+rank+fusion+constant&limit=5',
    '/api/page/rank-fusion?max_chars=4000',
    '/api/page/rank-fusion?max_chars=4000&offset={next}',
    '/api/search?q=hybrid+retrieval+dense+BM25F+fusion&limit=5',
    '/api/search?q=what+is+the+constant+in+reciprocal+rank+fusion+and+why+is+it+sixty&limit=5',
    '/api/search?q=recriprocal+rank+fusoin&limit=3',
    '/api/search',
    '/api/page/no-such-page',
]


def trace():
    out, nxt = [], None
    for path in TRACE_CALLS:
        if '{next}' in path:
            path = path.format(next=nxt)
        status, body = get(path)
        rec = {'path': path, 'status': status, 'chars': len(json.dumps(body, ensure_ascii=False))}
        if path == '/openapi.json':
            rec['operations'] = sorted(op['operationId'] for p in body['paths'].values() for op in p.values())
            rec['search_description'] = body['paths']['/api/search']['get']['description']
        elif path.startswith('/api/search') and status == 200:
            rec.update({k: body[k] for k in ('query', 'corrected_from', 'notes', 'total')})
            rec['results'] = [{'url': h['url'], 'title': h['title'], 'score': h['score'],
                               'passages': [(p['heading'], len(p['text'])) for p in h['passages']]}
                              for h in body['results']]
        elif path.startswith('/api/page') and status == 200:
            nxt = body['next_offset']
            rec.update({'title': body['title'], 'total_sections': body['total_sections'],
                        'next_offset': body['next_offset'],
                        'sections': [(s['index'], s['heading'], len(s['text'])) for s in body['sections']]})
        else:
            rec['body'] = body
        out.append(rec)
        print(json.dumps(rec)[:300])
    TRACE.parent.mkdir(exist_ok=True)
    TRACE.write_text(json.dumps({'site_commit': SITE_COMMIT, 'calls': out}, indent=1, ensure_ascii=False),
                     encoding='utf-8')


# ---- part 2: HyDE on the known-item queries --------------------------------------------------------------
def known():
    import encode
    import importlib
    encode.site_topical()
    M = importlib.import_module('metrics')
    slugs = {a['slug'] for a in encode.site_pages()}
    rows = M.read_tsv(ROOT / 'tools' / 'search' / 'eval' / 'known_items.tsv', at=EVAL_COMMIT)
    return [r for r in rows if r['slug'] in slugs]


def hyde_records(which, live):
    name, model, n = HYDE_RUNS[which]
    run = llm.Run(name, live=live)
    items = []
    for r in known():
        for j in range(n):
            params = {'model': model, 'max_tokens': HYDE_MAX_TOKENS,
                      'messages': [{'role': 'user', 'content': HYDE_INSTRUCTION.format(q=r['query'])}]}
            params['effort'] = 'low'
            items.append((f"{r['qid']}-{j}", params))
    recs = run.batch(items) if live else {cid: run.call(cid, **p) for cid, p in items}
    return recs


def hyde(live):
    for which in HYDE_RUNS:
        recs = hyde_records(which, live)
        bad = [c for c, r in recs.items() if not llm.ok(r)]
        print(which, len(recs), 'records;', len(bad), 'not ended normally', bad[:5])


def clean_for_bm25f(text):
    """A generated passage as a free-text query for the site's parser: lowercase words only (no quotes,
    minus signs, parentheses or capitalized AND/OR/NOT that the query language would read as operators)."""
    import re
    return ' '.join(re.findall(r'[a-z0-9]+', text.lower()))


def hyde_eval():
    """Known-item ranks of the page targets under each query representation; returns {name: [rank or None]}."""
    import encode
    import siteruns
    rows = known()
    passages = encode.site_passages()
    V = encode.encode([p['text'] for p in passages])
    Q = encode.encode([r['query'] for r in rows])
    gen = {}
    for which in HYDE_RUNS:
        name, model, n = HYDE_RUNS[which]
        run = llm.Run(name)
        gen[which] = [[llm.text(run.records[f"{r['qid']}-{j}"]).strip() for j in range(n)] for r in rows]
    # an empty generation (a refusal, or text cut off before any passage) is left out of the mean; a query with
    # no usable generation keeps its own vector
    every = sorted({t for w in gen for g in gen[w] for t in g if t})
    vec = dict(zip(every, encode.encode(every)))

    def mean_vec(texts, qv, with_query):
        vs = ([qv] if with_query else []) + [vec[t] for t in texts if t]
        return np.mean(vs, axis=0) if vs else qv
    reps = {'dense-query': Q}
    for which, (name, model, n) in HYDE_RUNS.items():
        reps[f'hyde-{which}-1'] = np.array([mean_vec(g[:1], Q[i], False) for i, g in enumerate(gen[which])])
        reps[f'hyde-{which}-{n}+q'] = np.array([mean_vec(g, Q[i], True) for i, g in enumerate(gen[which])])
        if n > 1:
            reps[f'hyde-{which}-{n}'] = np.array([mean_vec(g, Q[i], False) for i, g in enumerate(gen[which])])
    ranks = {}
    for name, R in reps.items():
        ranks[name] = [siteruns.rank_of(siteruns.dense_pages(R[i], V, passages), r['slug'])
                       for i, r in enumerate(rows)]
    idx = siteruns.site_index()
    ranks['bm25f-query'] = [siteruns.rank_of(siteruns.bm25f(idx, r['query']), r['slug']) for r in rows]
    ranks['bm25f-query+haiku-1'] = [siteruns.rank_of(siteruns.bm25f(idx, r['query'] + ' ' + clean_for_bm25f(g[0])),
                                                     r['slug']) for r, g in zip(rows, gen['haiku'])]
    lens = {w: [len(t.split()) for g in gen[w] for t in g] for w in gen}
    return rows, ranks, lens, gen


# ---- part 3: a model with the two tools -------------------------------------------------------------------
TOOL_QUESTIONS = [
    ('q1', 'On this site, what constant does reciprocal rank fusion add to each rank, and did fusing the '
           "site's BM25F ranker with a dense retriever help on the site's own evaluation queries? Cite the pages."),
    ('q2', "Which of this site's pages explains the efSearch parameter of HNSW graphs, and what recall@10 "
           'does it report at efSearch 50? Cite the page.'),
    ('q3', "What weight does this site's search engine give the title field, and which page derives the "
           'BM25F function it uses? Cite the pages.'),
]
TOOL_SYSTEM = ('You answer questions about the website omnipedia.tech using its two tools. Search with a few '
               'specific keywords, read pages when the passages are not enough, and cite the URLs of the pages '
               'you used. Answer in a short paragraph.')
TOOL_MODEL = llm.OPUS
TOOL_MAX_TURNS = 8


def tools_from_openapi():
    """The two operations of /openapi.json as tool definitions (name, description, input schema)."""
    _, spec = get('/openapi.json')
    tools = []
    for path, ops in spec['paths'].items():
        op = ops['get']
        if op['operationId'] not in ('searchSite', 'readPage'):
            continue
        props, req = {}, []
        for prm in op['parameters']:
            sch = dict(prm['schema'])
            if prm.get('description'):
                sch['description'] = prm['description']
            props[prm['name']] = sch
            if prm.get('required'):
                req.append(prm['name'])
        desc = op['summary'] + (' ' + op['description'] if op.get('description') else '')
        tools.append({'name': op['operationId'], 'description': desc,
                      'input_schema': {'type': 'object', 'properties': props, 'required': req}})
    return tools


def execute(name, args):
    from urllib.parse import urlencode
    if name == 'searchSite':
        q = {k: args[k] for k in ('q', 'section', 'limit') if k in args}
        status, body = get('/api/search?' + urlencode(q))
    elif name == 'readPage':
        q = {k: args[k] for k in ('offset', 'max_chars') if k in args}
        status, body = get(f"/api/page/{args.get('slug', '')}" + ('?' + urlencode(q) if q else ''))
    else:
        status, body = 400, {'error': 'unknown tool'}
    return status, json.dumps(body, ensure_ascii=False)


TOOL_RUNS = {'opus': ('loop-tools-opus', llm.OPUS, 'low'), 'haiku': ('loop-tools-haiku', llm.HAIKU, None)}
TOOLS_OUT = HERE / 'data' / 'retrieval-in-a-loop-tools.json'


def tool_runs(live):
    tools = tools_from_openapi()
    summary = {}
    for which, (name, model, effort) in TOOL_RUNS.items():
        summary[which] = tool_run(name, model, effort, tools, live)
    TOOLS_OUT.write_text(json.dumps({'site_commit': SITE_COMMIT, 'questions': dict(TOOL_QUESTIONS),
                                     'system': TOOL_SYSTEM, 'runs': summary}, indent=1, ensure_ascii=False),
                         encoding='utf-8')


def tool_run(name, model, effort, tools, live):
    run = llm.Run(name, live=live, keep_thinking=True)
    out = {}
    for qid, question in TOOL_QUESTIONS:
        messages = [{'role': 'user', 'content': question}]
        steps = []
        for turn in range(TOOL_MAX_TURNS):
            kw = {'effort': effort} if effort else {}
            rec = run.call(f'{qid}-t{turn}', model=model, max_tokens=4000, system=TOOL_SYSTEM,
                           tools=tools, messages=messages, **kw)
            resp = rec['response']
            calls = [b for b in resp['content'] if b.get('type') == 'tool_use']
            step = {'turn': turn, 'stop_reason': resp['stop_reason'], 'usage': resp['usage'],
                    'cost_usd': rec['cost_usd'], 'calls': []}
            if resp['stop_reason'] != 'tool_use':
                step['answer'] = llm.text(rec)
                steps.append(step)
                break
            messages = messages + [{'role': 'assistant', 'content': resp['content']}]
            results = []
            for b in calls:
                status, body = execute(b['name'], b['input'])
                step['calls'].append({'name': b['name'], 'input': b['input'], 'status': status, 'chars': len(body)})
                results.append({'type': 'tool_result', 'tool_use_id': b['id'], 'content': body})
            messages = messages + [{'role': 'user', 'content': results}]
            steps.append(step)
        out[qid] = steps
        for s in steps:
            print(qid, s['turn'], s['stop_reason'], [(c['name'], c['input'], c['chars']) for c in s['calls']],
                  s.get('answer', '')[:400])
    return out


# ---- the page's numbers ------------------------------------------------------------------------------------
def main():
    args = sys.argv[1:]
    live = llm.live_flag(args)
    if args and args[0] == 'trace':
        return trace()
    if args and args[0] == 'hyde':
        return hyde(live)
    if args and args[0] == 'tools':
        return tool_runs(live)
    analysis()


def analysis():
    import siteruns
    from fractions import Fraction as Fr
    chk = siteruns.Checks()
    out = {}
    # part 1: the trace
    tr = json.loads(TRACE.read_text(encoding='utf-8'))
    calls = {c['path']: c for c in tr['calls']}
    print('trace:', [(c['path'][:60], c['status'], c['chars'], c.get('total')) for c in tr['calls']])
    out['trace'] = [(c['path'], c['status'], c['chars'], c.get('total')) for c in tr['calls']]
    # part 3: the tool runs
    tl = json.loads(TOOLS_OUT.read_text(encoding='utf-8'))
    out['tools'] = {}
    for which, runs in tl['runs'].items():
        for qid, steps in runs.items():
            u = [s['usage'] for s in steps]
            row = {'turns': len(steps), 'calls': [(c['name'], c['input'], c['chars']) for s in steps for c in s['calls']],
                   'input_tokens': sum(x['input_tokens'] + (x.get('cache_read_input_tokens') or 0)
                                       + (x.get('cache_creation_input_tokens') or 0) for x in u),
                   'output_tokens': sum(x['output_tokens'] for x in u),
                   'thinking_tokens': sum((x.get('output_tokens_details') or {}).get('thinking_tokens', 0) for x in u),
                   'cost_usd': math.fsum(s['cost_usd'] for s in steps), 'answer': steps[-1].get('answer', '')}
            row['turn_inputs'] = [x['input_tokens'] for x in u]
            out['tools'][f'{which}-{qid}'] = row
            print(which, qid, {k: v for k, v in row.items() if k != 'answer'})
    # part 2: HyDE
    rows, ranks, lens, gen = hyde_eval()
    n = len(rows)
    out['hyde'] = {'n': n, 'lens_median': {w: float(np.median(v)) for w, v in lens.items()}}
    base = ranks['dense-query']
    for name, rk in ranks.items():
        rr = [1 / r if r else 0.0 for r in rk]
        m = {'mrr': math.fsum(rr) / n, 's1': sum(1 for r in rk if r == 1) / n,
             's10': sum(1 for r in rk if r and r <= 10) / n}
        if name != 'dense-query':
            d, lo, hi, p = siteruns.paired_boot([1 / r if r else 0.0 for r in base], rr)
            m.update({'diff': d, 'lo': lo, 'hi': hi, 'p_le0': p})
        out['hyde'][name] = m
        print('hyde', name, {k: round(v, 3) for k, v in m.items()})
    a = [1 / r if r else 0.0 for r in ranks['bm25f-query']]
    b = [1 / r if r else 0.0 for r in ranks['bm25f-query+haiku-1']]
    d, lo, hi, p = siteruns.paired_boot(a, b)
    out['hyde']['bm25f-expansion-vs-bm25f'] = {'diff': d, 'lo': lo, 'hi': hi}
    print('bm25f+passage minus bm25f', round(d, 3), round(lo, 3), round(hi, 3))
    for which, (name, model, n) in HYDE_RUNS.items():
        run = llm.Run(name)
        recs = list(run.records.values())
        stop = {}
        for r in recs:
            stop[r['response']['stop_reason']] = stop.get(r['response']['stop_reason'], 0) + 1
        empty = sum(1 for r in recs if not llm.text(r).strip())
        none_usable = sum(1 for g in gen[which] if not any(g))
        outs = sorted(r['response']['usage']['output_tokens'] for r in recs)
        out['hyde'][f'{which}-run'] = {'requests': len(recs), 'stop': stop, 'empty': empty,
                                       'queries_without_passage': none_usable,
                                       'cost': math.fsum(r['cost_usd'] for r in recs),
                                       'median_output_tokens': float(np.median(outs))}
        print(which, out['hyde'][f'{which}-run'])
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')
    page_checks(chk, out, tr)
    chk.done(SLUG)


def page_checks(chk, out, tr):
    """Every number of the page, against the computed values."""
    import siteruns
    from fractions import Fraction as Fr
    c = {x['path']: x for x in tr['calls']}
    s1 = c['/api/search?q=reciprocal+rank+fusion+constant&limit=5']
    assert s1['total'] == 475 and s1['chars'] == 16507 and s1['results'][0]['title'] == 'Rank Fusion'
    chk(s1['results'][0]['score'], '7.863', 'score 1')
    chk(s1['results'][1]['score'], '7.481', 'score 2')
    assert s1['results'][0]['passages'][0][0] == 'Reciprocal rank fusion'
    p1 = c['/api/page/rank-fusion?max_chars=4000']
    assert (p1['chars'], p1['total_sections'], p1['next_offset']) == (3876, 15, 2)
    p2 = c['/api/page/rank-fusion?max_chars=4000&offset=2']
    assert (p2['chars'], p2['next_offset']) == (5177, 6)
    s2 = c['/api/search?q=hybrid+retrieval+dense+BM25F+fusion&limit=5']
    assert (s2['total'], s2['chars']) == (282, 17119)
    chk(s2['results'][0]['score'], '13.201', 'score hybrid')
    assert [p[0] for p in s2['results'][0]['passages']] == ['This site', 'The judged comparison']
    s3 = [x for x in tr['calls'] if x['path'].startswith('/api/search?q=what+is')][0]
    assert s3['total'] == 759 and s3['results'][0]['title'] == 'Hybrid Retrieval' and s3['results'][1]['title'] == 'Rank Fusion'
    s4 = c['/api/search?q=recriprocal+rank+fusoin&limit=3']
    assert s4['corrected_from'] == 'recriprocal rank fusoin' and s4['query'] == 'reciprocal rank fusion'
    assert c['/api/search']['status'] == 400 and c['/api/page/no-such-page']['status'] == 404
    for n in ('475', '16,507', '3,876', '5,177', '282', '17,119', '759'):
        chk.text(n)
    # Problem 5 from the recorded section sizes
    sec = p1['sections'] + p2['sections']
    sizes = [ln + len(h) for _, h, ln in sec]
    assert sizes[:3] == [1699, 1199, 1243] and sum(sizes[:2]) == 2898 and sum(sizes[:3]) == 4141
    assert sizes[3:6] == [1667, 359, 689] and sum(sizes[2:6]) == 3958
    for n in ('1{,}688', '1{,}172', '1{,}225', '4{,}141', '2{,}898', '1,243', '1,667', '1,654', '359', '342', '689',
              '674', '3,958'):
        chk.text(n)
    # the counterexample after Proposition 1: second in both rankings, first in the fused one
    sq, sg = (Fr(9, 10), Fr(1, 10), Fr(6, 10)), (Fr(1, 10), Fr(9, 10), Fr(6, 10))
    fused = [(x + y) / 2 for x, y in zip(sq, sg)]
    assert sorted(sq, reverse=True).index(sq[2]) == 1 and sorted(sg, reverse=True).index(sg[2]) == 1
    assert fused == [Fr(1, 2), Fr(1, 2), Fr(6, 10)] and max(fused) == fused[2]
    # the general construction: m rankings, r rivals per ranking; p is rank r + 1 everywhere and first fused
    for m in (2, 3, 5):
        for r in (1, 2, 4):
            rows_ = {'p': [Fr(6, 10)] * m}
            for i in range(m):
                for j in range(r):
                    rows_[(i, j)] = [Fr(1) if x == i else Fr(0) for x in range(m)]
            for i in range(m):
                assert sorted((v[i] for v in rows_.values()), reverse=True).index(Fr(6, 10)) == r
            fused = {k: sum(v) / m for k, v in rows_.items()}
            assert max(fused, key=fused.get) == 'p' and all(fused[k] == Fr(1, m) for k in fused if k != 'p')
    # pages by their best passage: B ahead in both rankings, A ahead after fusion
    A, Bp = [(Fr(7, 10), Fr(7, 10))], [(Fr(9, 10), Fr(0)), (Fr(0), Fr(9, 10))]
    for i in (0, 1):
        assert max(x[i] for x in Bp) > max(x[i] for x in A)
    assert max(sum(x) / 2 for x in A) == Fr(7, 10) and max(sum(x) / 2 for x in Bp) == Fr(45, 100)
    # Problem 1, exactly
    q, d1, d2, a, b = (Fr(1), Fr(0)), (Fr(6, 10), Fr(8, 10)), (Fr(0), Fr(1)), (Fr(8, 10), Fr(6, 10)), (Fr(28, 100), Fr(96, 100))
    dot = lambda x, y: x[0] * y[0] + x[1] * y[1]  # noqa: E731
    v = tuple((q[i] + d1[i] + d2[i]) / 3 for i in range(2))
    assert dot(v, a) == (dot(q, a) + dot(d1, a) + dot(d2, a)) / 3 and dot(v, b) == (dot(q, b) + dot(d1, b) + dot(d2, b)) / 3
    chk(dot(v, a), '0.7867', 'P1 a')
    chk(dot(v, b), '0.7253', 'P1 b')
    chk(v[0], '0.5333', 'P1 v')
    assert (dot(d1, a) + dot(d2, a)) / 2 == Fr(78, 100) and (dot(d1, b) + dot(d2, b)) / 2 == Fr(948, 1000)
    # the tool runs
    t = out['tools']
    hr0, or0 = out['hyde']['haiku-run'], out['hyde']['opus-run']
    rows = [('opus-q1', 4, 1, 2, '48,791', '0.211'), ('opus-q2', 2, 1, 0, '8,375', '0.040'),
            ('opus-q3', 2, 1, 0, '7,887', '0.042'), ('haiku-q1', 2, 2, 0, '14,231', '0.002'),
            ('haiku-q2', 2, 1, 0, '8,397', '0.001'), ('haiku-q3', 3, 3, 0, '34,556', '0.004')]
    for key, turns, searches, reads, tok, cost in rows:
        r = t[key]
        assert r['turns'] == turns
        assert sum(1 for x in r['calls'] if x[0] == 'searchSite') == searches
        assert sum(1 for x in r['calls'] if x[0] == 'readPage') == reads
        assert f"{r['input_tokens']:,}" == tok
        chk(r['cost_usd'], cost, key)
    o1 = t['opus-q1']
    assert o1['turn_inputs'] == [879, 7287, 18757, 21868] and o1['calls'][0][2] == 17729
    assert o1['calls'][1][1] == {'max_chars': 8000, 'slug': 'hybrid-retrieval#this-site'} and o1['calls'][1][2] == 29143
    assert o1['calls'][2][1].get('offset') == 13
    for n in ('879', '7,287', '18,757', '21,868', '17,729', '6,408', '29,143', '8,000'):
        chk.text(n)
    assert 7287 - 879 == 6408
    assert ' 0.771 ' in ' ' + o1['answer'].replace(',', ' ') + ' ' or '0.771' in o1['answer']
    # HyDE
    h = out['hyde']
    assert h['n'] == 200
    for name, cells in (('dense-query', ('0.795', '0.705', '0.950')), ('hyde-haiku-1', ('0.835', '0.755', '0.975')),
                        ('hyde-haiku-4', ('0.833', '0.735', '0.970')), ('hyde-haiku-4+q', ('0.854', '0.765', '0.965')),
                        ('hyde-opus-1', ('0.816', '0.715', '0.965')), ('hyde-opus-1+q', ('0.847', '0.755', '0.975')),
                        ('bm25f-query', ('0.942', '0.905', '1.000'))):
        for key, s in zip(('mrr', 's1', 's10'), cells):
            chk(h[name][key], s, f'{name} {key}')
    # signed phrases, whole: '+0.040 [−0.005, +0.085]' as the page writes them (Unicode minus)
    def signed(x):
        t = siteruns.half_up(x, 3)
        return ('−' + t[1:]) if t.startswith('-') else '+' + t
    for name, phrase in (('hyde-haiku-1', '+0.040 [−0.005, +0.085]'), ('hyde-haiku-4', '+0.038 [−0.001, +0.078]'),
                         ('hyde-haiku-4+q', '+0.058 [+0.025, +0.093]'), ('hyde-opus-1', '+0.021 [−0.033, +0.073]'),
                         ('hyde-opus-1+q', '+0.052 [+0.017, +0.087]')):
        got = f"{signed(h[name]['diff'])} [{signed(h[name]['lo'])}, {signed(h[name]['hi'])}]"
        assert got == phrase, (name, got, phrase)
        chk.text(phrase)
    chk(h['bm25f-query+haiku-1']['mrr'], '0.695', 'bm25f+passage')
    e = h['bm25f-expansion-vs-bm25f']
    got = f"{signed(e['diff'])} [{signed(e['lo'])}, {signed(e['hi'])}]"
    assert got == '−0.247 [−0.297, −0.199]', got
    chk.text('a change of ' + got)
    # truncation and the superseded first runs
    assert hr0['stop'].get('max_tokens') == 316 and or0['stop'].get('max_tokens') == 168
    assert hr0['median_output_tokens'] == 911.5 and or0['median_output_tokens'] == 1024
    for n in ('316', '168', '911.5', '1,024'):
        chk.text(n)
    for name, empty in (('loop-hyde-haiku', 378), ('loop-hyde-opus', 33)):
        recs = list(llm.Run(name).records.values())
        assert len(recs) == (800 if 'haiku' in name else 200)
        assert sum(1 for r in recs if not llm.text(r).strip()) == empty, name
        assert all(r['request']['max_tokens'] == 400 for r in recs)
        chk.text(str(empty))
    hr, orun = h['haiku-run'], h['opus-run']
    assert hr['requests'] == 800 and orun['requests'] == 200 and hr['empty'] == 19 and orun['empty'] == 3
    # refusal and emptiness classified independently, from the run files
    from collections import Counter
    def kinds(name):
        recs = list(llm.Run(name).records.values())
        return Counter((r['response']['stop_reason'], bool(llm.text(r).strip())) for r in recs), recs
    kh, rh = kinds('loop-hyde-haiku-1024')
    ko, ro = kinds('loop-hyde-opus-1024')
    assert kh[('refusal', False)] == 8 and kh[('max_tokens', False)] == 11 and kh[('refusal', True)] == 1
    assert ko[('refusal', False)] == 2 and ko[('max_tokens', False)] == 1 and ko[('refusal', True)] == 1
    used = {r['custom_id']: llm.text(r).strip() for r in rh + ro if r['response']['stop_reason'] == 'refusal'
            and llm.text(r).strip()}
    assert set(used) == {'K013-0', 'K094-0'} and len(used['K013-0']) == 1100 and used['K094-0'] == '**'
    import statistics
    th = lambda recs: statistics.median((r['response']['usage'].get('output_tokens_details') or {}).get('thinking_tokens', 0) for r in recs)  # noqa: E731
    assert th(rh) == 210 and th(ro) == 145.5
    k0h, r0h = kinds('loop-hyde-haiku')
    k0o, r0o = kinds('loop-hyde-opus')
    assert k0h[('max_tokens', False)] == 370 and k0h[('refusal', False)] == 8
    assert k0o[('max_tokens', False)] == 31 and k0o[('refusal', False)] == 2
    assert all(not (r['request'].get('output_config') or {}).get('effort') for r in r0h)
    assert all((r['request'].get('output_config') or {}).get('effort') == 'low' for r in rh + ro + r0o)
    for x in ('1,100', '210', '145.5', '370', '31'):
        chk.text(x)
    assert hr['queries_without_passage'] == 4 and orun['queries_without_passage'] == 3
    chk(hr['cost'], '0.18', 'haiku cost')
    chk(orun['cost'], '2.00', 'opus cost')
    assert round(orun['cost'] / hr['cost']) == 11          # "about eleven times the cost"
    assert 290 <= h['lens_median']['haiku'] <= 310   # "some 300 words"
    # added in the fix round (append-only): facts of the tool runs read from the recorded run files
    import gzip
    def requests(name):
        with gzip.open(HERE / 'data' / 'runs' / f'{name}.jsonl.gz', 'rt', encoding='utf-8') as f:
            return {r['custom_id']: r for r in map(json.loads, f)}
    ro_, rh_ = requests('loop-tools-opus'), requests('loop-tools-haiku')
    assert ro_['q1-t0']['response']['usage']['output_tokens'] == 68        # "68 of them the model's own call"
    assert t['opus-q1']['turn_inputs'][1] - t['opus-q1']['turn_inputs'][0] == 6408
    chk.text('68 of them')
    hq1 = json.dumps(rh_['q1-t1']['request'], ensure_ascii=False)
    for quote in ('a clear advantage for BM25F on known-item queries',
                  'is not ahead of it, with a lower point estimate, on the known-item queries'):
        assert quote in hq1, quote
        chk.text(quote)
    every = [json.dumps(r['request'], ensure_ascii=False) for r in list(ro_.values()) + list(rh_.values())]
    assert not any('first and third quartiles' in x or 'median over the 30 builds' in x for x in every)
    for runs in (ro_, rh_):
        assert any('The interquartile ranges are narrow' in json.dumps(r['request'], ensure_ascii=False)
                   for r in runs.values())
    # reciprocal rank 0 outside the top 100: every ranking above is cut at 100 (siteruns.dense_pages, siteruns.bm25f)
    import inspect
    assert all(inspect.signature(f).parameters['limit'].default == 100 for f in (siteruns.dense_pages, siteruns.bm25f))
    chk.text('a target outside the top 100 counts as reciprocal rank 0')


if __name__ == '__main__':
    main()
