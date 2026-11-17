"""Write data/cranfield-term-counts.json: for four stemmed Cranfield terms, the number of
documents at each within-document count.

The counts are those of tools/experiments/cranfield/twopois.py (the article two-poisson-model):
the 1,400 Cranfield abstracts, title and text, lowercased, split on non-alphanumerics, 31 stop
words removed, Porter-stemmed (cranexp.py). The JSON lets the Likelihood and Estimation scripts
run without ir_datasets.

Needs the repository environment (ir_datasets, NLTK):
    .venv/Scripts/python.exe tools/experiments/statistics/build_cranfield_term_counts.py
"""
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cranfield'))
import cranexp  # noqa: E402

TERMS = ['flutter', 'shock', 'heat', 'boundari']
out = {'source': 'Cranfield collection via ir_datasets, analyzed by tools/experiments/cranfield/cranexp.py',
       'documents': cranexp.N, 'terms': {}}
for term in TERMS:
    hist = collections.Counter(collections.Counter(cranexp.docs[d])[term] for d in cranexp.docs)
    assert sum(hist.values()) == cranexp.N == 1400
    out['terms'][term] = [[k, hist[k]] for k in sorted(hist)]
    print(term, out['terms'][term])
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'cranfield-term-counts.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf-8')
