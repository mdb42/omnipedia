"""Check the pipeline-trace demo (app/static/wiki/demos/pipeline-trace.js) against this site's
engine: for a set of queries, the demo's index terms, Boolean AND set and BM25F scores must equal
those of app.search.SearchIndex built over the same four documents (body field only), and its
TF-IDF scores must equal tf * log10(N / df). Needs Node on the PATH.

Run from the repository root:
    .venv/Scripts/python.exe tools/experiments/foundations/pipeline_trace_check.py
"""
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app.search as S  # noqa: E402
from site_engine_trace import toy_index, DOCS  # noqa: E402

QUERIES = ['arctic climate warming', 'warmer winters', 'the seabirds of europe', 'warm climates',
           'ice is declining', 'the who', 'Arctic', 'sea ice', 'guides fields food', 'climate climate',
           'Europe winter warmer models', 'declined declines', 'Seabird']

js = ROOT / 'app' / 'static' / 'wiki' / 'demos' / 'pipeline-trace.js'
node = ("const m = require(process.argv[1]); const qs = JSON.parse(process.argv[2]);"
        "console.log(JSON.stringify(qs.map(q => m.run(q))));")
res = json.loads(subprocess.run(['node', '-e', node, str(js), json.dumps(QUERIES)],
                                capture_output=True, text=True, check=True).stdout)
ix = toy_index()
names = list(DOCS)
bad = 0
for q, r in zip(QUERIES, res):
    tree, _ = S.parse_query(q)
    terms = list(dict.fromkeys(ix.positive_terms(tree))) if tree else []
    ok = terms == r['terms']
    and_py = sorted(set.intersection(*(set(ix.postings.get(t, {})) for t in terms))) if terms else []
    ok &= and_py == r['and']
    for s in r['scores']:
        d = s['doc']
        ok &= abs(s['bm25f'] - ix._bm25f(terms, d)) < 1e-9
        tfidf = sum(len(ix.postings[t][d]['body']) * math.log10(ix.N / ix.df[t])
                    for t in terms if d in ix.postings.get(t, {}))
        ok &= abs(s['tfidf'] - tfidf) < 1e-9
    py_docs = sorted(d for d in range(ix.N) if any(d in ix.postings.get(t, {}) for t in terms))
    ok &= py_docs == sorted(s['doc'] for s in r['scores'])
    bad += not ok
    print('OK ' if ok else 'BAD', repr(q), terms, [names[d] for d in and_py],
          [(names[s['doc']], round(s['tfidf'], 3), round(s['bm25f'], 4)) for s in r['scores']])
print(f'{bad} mismatches over {len(QUERIES)} queries')
