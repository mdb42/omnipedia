"""The seeded training runs of the article `knowledge-graph-embeddings`, written to data/kge-<data>-<model>.json.

    python tools/experiments/knowledge-stores/kge_runs.py wn18rr transe      # 30 seeds, about an hour
    python tools/experiments/knowledge-stores/kge_runs.py wn18rr distmult
    python tools/experiments/knowledge-stores/kge_runs.py site transe
    python tools/experiments/knowledge-stores/kge_runs.py site distmult
    python tools/experiments/knowledge-stores/kge_runs.py site baselines    # no training; seconds

System Python 3.13 with NumPy (the recorded runs: NumPy 2.2.5). Seeds 0 to 29. Each run trains from its seed
and is evaluated on the test triples with the filtered, tie-aware measures of kge.evaluate. The settings,
fixed before the runs and the same for every seed, are in SETTINGS; TransE's were chosen on WN18RR's
validation set with seed 0 (tune_transe in this file), DistMult's are Yang et al.'s (2015, section 4)
except for the number of epochs. Neither model is tuned on the site graph.

The site graph (sitegraph.py at its pinned commit): all 39,157 triples; a fixed 10% of the links_to triples
(drawn with seed 2026) is the test set and the rest, with every other relation, the training set. The test
links are split by whether the reverse link (t, links_to, h) is in the training set.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kge  # noqa: E402

SEEDS = range(30)
SETTINGS = {
    'transe': {'dim': 50, 'epochs': 100, 'batches': 100, 'gamma': 1.0, 'lr': 0.01, 'norm': 2},
    'distmult': {'dim': 100, 'epochs': 50, 'batches': 10, 'lr': 0.1, 'lam': 0.0001},
}
SITE_TEST_SEED = 2026
SITE_TEST_SHARE = 0.10


def wn18rr_data():
    import wn18rr
    d = wn18rr.load()
    return {'n_ent': len(d['entities']), 'n_rel': len(d['relations']), 'train': d['train'], 'valid': d['valid'],
            'test': d['test'], 'filter': kge.Filter(d['train'], d['valid'], d['test'])}


def site_data():
    import sitegraph
    g = sitegraph.build()
    ents = sorted(g.entities)
    rels = sorted(g.relations())
    ei = {e: i for i, e in enumerate(ents)}
    ri = {r: i for i, r in enumerate(rels)}
    tri = np.array([(ei[h], ri[r], ei[t]) for h, r, t in g.triples], dtype=np.int64)
    links = np.flatnonzero(tri[:, 1] == ri['links_to'])
    rng = np.random.default_rng(SITE_TEST_SEED)
    test_idx = np.sort(rng.choice(links, size=round(SITE_TEST_SHARE * len(links)), replace=False))
    mask = np.ones(len(tri), dtype=bool)
    mask[test_idx] = False
    train, test = tri[mask], tri[test_idx]
    trainset = set(map(tuple, train.tolist()))
    reverse = np.array([(t, r, h) in trainset for h, r, t in test.tolist()])
    return {'n_ent': len(ents), 'n_rel': len(rels), 'train': train, 'valid': test[:0], 'test': test,
            'filter': kge.Filter(train, test), 'reverse': reverse, 'entities': ents, 'relations': rels,
            'digest': sitegraph.digest(g)}


def summarize(ev, subsets=None):
    out = {k: ev[k] for k in ('mrr', 'mr', 'hits@1', 'hits@3', 'hits@10')}
    out['tail_mrr'] = float(np.mean(ev['rr'][0::2]))
    out['head_mrr'] = float(np.mean(ev['rr'][1::2]))
    for name, sel in (subsets or {}).items():
        q = np.repeat(sel, 2)          # both queries of each test triple
        out[f'{name}_mrr'] = float(np.mean(ev['rr'][q]))
        out[f'{name}_hits@10'] = float(np.mean(ev['hits'][10][q]))
        out[f'{name}_n'] = int(sel.sum())
    return out


def run(data_name, model):
    d = wn18rr_data() if data_name == 'wn18rr' else site_data()
    subsets = None if data_name == 'wn18rr' else {'reciprocated': d['reverse'], 'one_way': ~d['reverse']}
    path = HERE / 'data' / f'kge-{data_name}-{model}.json'
    rows = []
    for seed in SEEDS:
        t0 = time.time()
        s = SETTINGS[model]
        if model == 'transe':
            m, losses = kge.train_transe(d['train'], d['n_ent'], d['n_rel'], s['dim'], s['epochs'], s['batches'],
                                         s['gamma'], s['lr'], norm=s['norm'], seed=seed)
        else:
            m, losses = kge.train_distmult(d['train'], d['n_ent'], d['n_rel'], s['dim'], s['epochs'], s['batches'],
                                           s['lr'], s['lam'], seed=seed)
        t1 = time.time()
        ev = kge.evaluate(m, d['test'], d['filter'])
        row = {'seed': seed, 'train_s': round(t1 - t0, 1), 'eval_s': round(time.time() - t1, 1),
               'loss_first': losses[0], 'loss_last': losses[-1], **summarize(ev, subsets)}
        if data_name == 'site' and seed == 0:
            row['relation_norms'] = {d['relations'][i]: float(np.linalg.norm(m.R[i])) for i in range(d['n_rel'])}
        rows.append(row)
        print(json.dumps(row), flush=True)
        path.write_text(json.dumps({'data': data_name, 'model': model, 'settings': SETTINGS[model],
                                    'numpy': np.__version__, 'python': sys.version.split()[0],
                                    'runs': rows}, indent=1), encoding='utf-8')


def baselines():
    """Observed-feature baselines on the site test links, no training: the reverse-link rule (score 1 if the
    reverse link is in training, else 0) and in-degree (score of a candidate = its number of training
    triples as tail for heads queries' role: in-degree for tail queries, out-degree for head queries)."""
    d = site_data()
    ri = {r: i for i, r in enumerate(d['relations'])}
    L = ri['links_to']
    train = d['train']
    tl = train[train[:, 1] == L]
    rev = set((int(t), int(h)) for h, _, t in tl)          # (h, t) such that the link t -> h is in training
    indeg = np.bincount(tl[:, 2], minlength=d['n_ent']).astype(float)
    outdeg = np.bincount(tl[:, 0], minlength=d['n_ent']).astype(float)
    by_t = {}
    by_h = {}
    for h, _, t in tl.tolist():
        by_t.setdefault(t, set()).add(h)    # pages linking to t
        by_h.setdefault(h, set()).add(t)

    class Reverse:
        def tail_scores(self, h, r):
            s = np.zeros(d['n_ent'])
            s[list(by_t.get(h, ()))] = 1.0    # t such that t -> h in training
            return s

        def head_scores(self, r, t):
            s = np.zeros(d['n_ent'])
            s[list(by_h.get(t, ()))] = 1.0    # h such that t -> h in training
            return s

    class Degree:
        def tail_scores(self, h, r):
            return indeg

        def head_scores(self, r, t):
            return outdeg

    out = {'digest': d['digest'], 'n_train': int(len(train)), 'n_test': int(len(d['test'])),
           'n_reciprocated': int(d['reverse'].sum()), 'n_ent': d['n_ent'], 'n_rel': d['n_rel']}
    subsets = {'reciprocated': d['reverse'], 'one_way': ~d['reverse']}
    for name, model in (('reverse', Reverse()), ('degree', Degree())):
        out[name] = summarize(kge.evaluate(model, d['test'], d['filter']), subsets)
    assert len(rev) == len(tl)
    (HERE / 'data' / 'kge-site-baselines.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print(json.dumps(out, indent=1))


def tune_transe():
    """The validation choice of TransE's settings on WN18RR (seed 0, 100 epochs): L1 or L2, d in {20, 50},
    gamma in {1, 2, 10}, learning rate 0.01; written to data/kge-wn18rr-transe-tuning.json."""
    d = wn18rr_data()
    rows = []
    for norm in (1, 2):
        for dim in (20, 50):
            for gamma in (1.0, 2.0, 10.0):
                m, _ = kge.train_transe(d['train'], d['n_ent'], d['n_rel'], dim, 100, 100, gamma, 0.01, norm=norm, seed=0)
                ev = kge.evaluate(m, d['valid'], d['filter'])
                rows.append({'norm': norm, 'dim': dim, 'gamma': gamma, 'lr': 0.01, 'epochs': 100, 'seed': 0,
                             'valid_mrr': round(ev['mrr'], 4), 'valid_hits@10': round(ev['hits@10'], 4),
                             'valid_mr': round(ev['mr'])})
                print(rows[-1], flush=True)
    out = {'note': 'Validation grid for TransE on WN18RR, seed 0, 100 epochs, 100 minibatches, values to four decimals.',
           'rows': rows}
    (HERE / 'data' / 'kge-wn18rr-transe-tuning.json').write_text(json.dumps(out, indent=1), encoding='utf-8')


if __name__ == '__main__':
    if sys.argv[1] == 'tune':
        tune_transe()
    elif sys.argv[2] == 'baselines':
        baselines()
    else:
        run(sys.argv[1], sys.argv[2])
