"""Write data/cranfield-science-table.json: the "science table" of the Study Design unit.

The 225 Cranfield queries are the units. For each query, average precision (AP, to depth 1,000,
grades 1 to 4 relevant; tools/experiments/cranfield/evalruns.py) is recorded under each of the eight
BM25 configurations of a 2 x 2 x 2 factorial design:

    stem  Porter stemming on (1) or off (0)
    norm  BM25 document-length normalization b = 0.75 (1) or b = 0 (0)
    stop  the 31-word stop list of evalruns.py removed (1) or kept (0)

with k1 = 1.2 throughout. A ranker is deterministic, so every potential outcome of every query is
known: the table is what an experiment that ran each query under one configuration could never see.
Two pre-treatment covariates are recorded as well: the AP of TF-IDF (lnc.ltc, stemmed, stop words
removed; evalruns.tfidf), a measure of query difficulty under a system not in the experiment, and the
number of relevant documents.

Needs ir_datasets and NLTK (the repository environment, or C:/Users/.../rag-venv):
    <venv python> tools/experiments/statistics/build_cranfield_science_table.py
Runs in about one minute. The articles' scripts (potential-outcomes.py, randomized-experiments.py,
factorial-and-block-designs.py) read only the JSON, under any Python with NumPy.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'cranfield'))
import evalruns as er  # noqa: E402

out = {
    'source': 'Cranfield collection via ir_datasets; runs and AP as in tools/experiments/cranfield/evalruns.py',
    'factors': {'stem': 'Porter stemming (1 on, 0 off)', 'norm': 'BM25 b = 0.75 (1) or b = 0 (0)',
                'stop': 'stop words removed (1) or kept (0)'},
    'k1': 1.2,
    'queries': er.QIDS,
    'ap': {},
}
for stem in (0, 1):
    for norm in (0, 1):
        for stop in (0, 1):
            ix = er.index(bool(stem), bool(stop))
            b = 0.75 if norm else 0.0
            key = f'{stem}{norm}{stop}'
            out['ap'][key] = [er.ap(er.bm25(ix, ix.q(q), 1.2, b), er.REL[q]) for q in er.QIDS]
            print(key, sum(out['ap'][key]) / len(er.QIDS))
ix = er.index(True, True)
out['tfidf_ap'] = [er.ap(er.tfidf(ix, ix.q(q)), er.REL[q]) for q in er.QIDS]
out['n_relevant'] = [len(er.REL[q]) for q in er.QIDS]
out['query_terms'] = [len(ix.q(q)) for q in er.QIDS]
# the two BM25 runs of the retrieval-evaluation articles are cells of the design
assert out['ap']['111'] == [er.ap(r, er.REL[q]) for q, r in er.run('BM25').items()]
assert out['ap']['011'] == [er.ap(r, er.REL[q]) for q, r in er.run('BM25 unstemmed').items()]
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'cranfield-science-table.json').write_text(json.dumps(out) + '\n', encoding='utf-8')
print('wrote data/cranfield-science-table.json')
