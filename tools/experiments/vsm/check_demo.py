"""Check that app/static/wiki/demos/vsm-weights.js computes the same scores as running_example.py.

Needs node on the PATH. Runs every document scheme against every query scheme offered by the
demo, on the running example and on one edited input, and prints the largest difference.
"""
import json
import subprocess
from pathlib import Path

import running_example as rx

ROOT = Path(__file__).resolve().parents[3]
DEMO = ROOT / 'app' / 'static' / 'wiki' / 'demos' / 'vsm-weights.js'
DOC_SCHEMES = ['nnn', 'ntn', 'ntc', 'lnc', 'ltc', 'anc', 'bnc']
QUERY_SCHEMES = ['bnn', 'nnn', 'ntn', 'ntc', 'ltc', 'atc', 'btc']
TEXTS = ['car insurance rate', 'car car car car car best best auto',
         'auto auto auto insurance insurance best', 'car car car loan loan loan loan rate rate rate best best']
CASES = [(TEXTS, 'best car insurance', rx.DOCS, rx.QUERY),
         (TEXTS[:3] + ['Car loans: the best car loan rates, and car insurance rates'], 'auto insurance rates',
          dict(rx.DOCS, d4={'car': 3, 'loan': 2, 'best': 1, 'rate': 2, 'insurance': 1}),
          {'auto': 1, 'insurance': 1, 'rate': 1})]

js = f"""
const m = require({json.dumps(str(DEMO))});
const cases = {json.dumps([[c[0], c[1]] for c in CASES])};
const out = [];
for (const [docs, q] of cases) for (const d of {json.dumps(DOC_SCHEMES)}) for (const s of {json.dumps(QUERY_SCHEMES)})
  out.push(m.compute(docs, q, d, s).scores);
console.log(JSON.stringify(out));
"""
res = json.loads(subprocess.run(['node', '-e', js], capture_output=True, text=True, check=True).stdout)
worst, k = 0.0, 0
for texts, qtext, docs, query in CASES:
    for d in DOC_SCHEMES:
        for s in QUERY_SCHEMES:
            py = rx.scores(f'{d}.{s}', query, docs)
            worst = max(worst, max(abs(py[n] - res[k][i]) for i, n in enumerate(rx.NAMES)))
            k += 1
print(f'{k} scheme pairs compared; largest difference {worst:.2e}')
assert worst < 1e-12
