"""Numbers for the library article `knowledge-graph-embeddings`.

Reads the recorded runs of kge_runs.py (data/kge-*.json) and reports their medians and interquartile ranges
over the 30 seeds; recomputes the dataset statistics of WN18RR and of the site graph's split; retrains
TransE once (seed 0) on WN18RR to report the norm of each relation vector; and checks the worked problems
in exact arithmetic; then (appended later, printed after the earlier lines) the separation of the 30-seed runs with
its exact rank-sum p-value, the rules against every run, a per-query paired test of the reverse-link rule against
the seed-0 DistMult model on the site graph, the `in_topic` pairs, WN18RR's self-loops, the dataset commit and the
seeds. Every number the article shows is asserted and looked up on the page.

System Python 3.13 with NumPy and SciPy (about three minutes, most of it the retraining).
    python tools/experiments/knowledge-stores/knowledge-graph-embeddings.py
"""
import cmath
import json
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kge  # noqa: E402
import kge_runs  # noqa: E402
import wn18rr  # noqa: E402

PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / 'knowledge-graph-embeddings.md'
TEXT = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
R, missing, wrong = {}, [], []


def half_up(value, places):
    value = value if isinstance(value, Fr) else Fr(repr(float(value)))
    k = math.floor(abs(value) * 10 ** places + Fr(1, 2))
    whole, part = divmod(k, 10 ** places)
    sign = '-' if value < 0 and k else ''
    return f'{sign}{whole:,}' + (f'.{part:0{places}d}' if places else '')


def show(name, value, shown=None):
    R[name] = value
    shown = shown if shown is not None else SHOWN.get(name)
    if shown is None:
        return
    places = len(shown.split('.')[1]) if '.' in shown else 0
    got = value if isinstance(value, str) else half_up(Fr(value) if isinstance(value, int) else value, places)
    if got != shown:
        wrong.append((name, got, shown))
    if TEXT and shown not in TEXT:
        missing.append((name, shown))


def quartiles(values):
    """Median, first and third quartile by numpy.percentile's linear rule, in exact arithmetic on the
    floats' shortest decimal forms (so a value half-way at the shown precision rounds half up)."""
    v = sorted(Fr(repr(float(x))) for x in values)
    n = len(v)

    def q(p):
        pos = p * (n - 1)
        lo = math.floor(pos)
        frac = pos - lo
        return v[lo] if frac == 0 else v[lo] + (v[lo + 1] - v[lo]) * frac

    out = (q(Fr(1, 2)), q(Fr(1, 4)), q(Fr(3, 4)))
    ref = np.percentile([float(x) for x in values], [50, 25, 75])
    assert all(abs(float(a) - b) < 1e-12 for a, b in zip(out, ref))
    return out


SHOWN = {   # name -> the string the article prints
    'wn_entities': '40,943', 'wn_relations': '11', 'wn_train': '86,835', 'wn_valid': '3,034', 'wn_test': '3,134',
    'wn_total': '93,003', 'wn_sha': '1eb9152f804c140d', 'wn_test_reverse': '1,086', 'wn_test_reverse_share': '0.35',
    'wn_test_reverse_drf': '1,011', 'wn_test_noreverse': '2,048', 'wn_train_entities': '40,559', 'wn_test_unseen': '210',
    'wn_hyp_shared_tail': '0.877', 'wn_hyp_max_heads': '363', 'wn_rel__hypernym_n': '34,796',
    'wn_rel__derivationally_related_form_recip': '0.932', 'wn_rel__verb_group_recip': '0.931',
    'wn_rel__similar_to_recip': '0.925', 'wn_rel__also_see_recip': '0.637',
    'tune_best': '0.133', 'tune_best_l1': '0.024',
    'wn18rr_transe_mrr': '0.130', 'wn18rr_transe_mrr_q1': '0.128', 'wn18rr_transe_mrr_q3': '0.136',
    'wn18rr_transe_hits@1': '0.034', 'wn18rr_transe_hits@1_q1': '0.027', 'wn18rr_transe_hits@1_q3': '0.039',
    'wn18rr_transe_hits@10': '0.297', 'wn18rr_transe_hits@10_q1': '0.285', 'wn18rr_transe_hits@10_q3': '0.317',
    'wn18rr_transe_mr': '6,965', 'wn18rr_transe_mr_q1': '6,818', 'wn18rr_transe_mr_q3': '7,110',
    'wn18rr_distmult_mrr': '0.401', 'wn18rr_distmult_mrr_q1': '0.400', 'wn18rr_distmult_mrr_q3': '0.403',
    'wn18rr_distmult_hits@1': '0.380', 'wn18rr_distmult_hits@1_q1': '0.378', 'wn18rr_distmult_hits@1_q3': '0.382',
    'wn18rr_distmult_hits@10': '0.443', 'wn18rr_distmult_hits@10_q1': '0.441', 'wn18rr_distmult_hits@10_q3': '0.445',
    'wn18rr_distmult_mr': '6,660', 'wn18rr_distmult_mr_q1': '6,456', 'wn18rr_distmult_mr_q3': '6,772',
    'wn18rr_transe_train_min': '2.2', 'wn18rr_distmult_train_min': '1.7',
    'site_transe_train_min': '0.4', 'site_distmult_train_min': '0.8',
    'site_transe_mrr': '0.125', 'site_transe_mrr_q1': '0.122', 'site_transe_mrr_q3': '0.126',
    'site_transe_reciprocated_mrr': '0.163', 'site_transe_reciprocated_mrr_q1': '0.159',
    'site_transe_reciprocated_mrr_q3': '0.167', 'site_transe_one_way_mrr': '0.101',
    'site_transe_one_way_mrr_q1': '0.100', 'site_transe_one_way_mrr_q3': '0.103',
    'site_distmult_mrr': '0.152', 'site_distmult_mrr_q1': '0.151', 'site_distmult_mrr_q3': '0.154',
    'site_distmult_reciprocated_mrr': '0.204', 'site_distmult_reciprocated_mrr_q1': '0.201',
    'site_distmult_reciprocated_mrr_q3': '0.207', 'site_distmult_one_way_mrr': '0.121',
    'site_distmult_one_way_mrr_q1': '0.120', 'site_distmult_one_way_mrr_q3': '0.125', 'site_transe_hits@1': '0',
    'site_reverse_mrr': '0.165', 'site_reverse_reciprocated_mrr': '0.443', 'site_reverse_one_way_mrr': '0.001',
    'site_reverse_reciprocated_hits@10': '0.925', 'site_degree_mrr': '0.041',
    'site_degree_reciprocated_mrr': '0.013', 'site_degree_one_way_mrr': '0.058',
    'site_n_train': '38,194', 'site_n_test': '963', 'site_n_reciprocated': '358', 'site_reciprocated_share': '0.37',
    'site_n_one_way': '605', 'site_queries': '1,926',
    'wn_norm__verb_group': '0.066', 'wn_norm__similar_to': '0.080', 'wn_norm__also_see': '0.090',
    'wn_norm__hypernym': '1.241', 'wn_norm__has_part': '1.224', 'wn_norm__derivationally_related_form': '0.510',
    'wn_gap__verb_group': '0.357', 'wn_gap__hypernym': '1.088', 'wn_sym_queries': '2,344',
    'wn_sym_selftop': '0.863', 'wn_asym_selftop': '0.149', 'wn_te0_sym_h1': '0.049', 'wn_te0_sym_h3': '0.502',
    'wn_dm0_rev_mrr': '0.996', 'wn_dm0_norev_mrr': '0.081', 'wn_te0_rev_mrr': '0.313', 'wn_te0_norev_mrr': '0.039',
    'site_te0_links_norm': '0.058', 'site_te0_selftop_n': '1,926', 'site_transe_norm_in_topic': '0.043', 'site_dm0_selftop': '0.877',
    'p1_dpos': '0.1', 'p1_dneg': '1.1', 'p1_loss': '1', 'p1_dpos_after': '0.07', 'p1_dneg_after': '1.18',
    'p1_loss_after': '0.89', 'p1_norm_h1': '0.990', 'p3_fwd': '1', 'p3_bwd': '-1', 'p3b_fwd': '2', 'p3b_bwd': '0',
    'p3b_sym': '1', 'p4_raw_rr': '0.190', 'p4_f_rr': '0.261', 'p4_f_top': '0.333', 'p4_f_bottom': '0.200',
    'p4_f_h3': '0.333', 'p4_raw_rank': '5.5', 'p4_f_rank': '4', 'p5_rr_1': '0.75', 'p5_rr_4': '0.457',
}


def load_runs(data, model):
    path = HERE / 'data' / f'kge-{data}-{model}.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None


# ------------------------------------------------------------------ WN18RR statistics
d = wn18rr.load()
show('wn_entities', len(d['entities']))
show('wn_relations', len(d['relations']))
for s in ('train', 'valid', 'test'):
    show(f'wn_{s}', len(d[s]))
show('wn_total', sum(len(d[s]) for s in ('train', 'valid', 'test')))
show('wn_sha', wn18rr.SHA256[:16])
train_set = set(map(tuple, d['train'].tolist()))
rev_test = [(t, r, h) in train_set for h, r, t in d['test'].tolist()]
show('wn_test_reverse', sum(rev_test))
show('wn_test_reverse_share', Fr(sum(rev_test), len(d['test'])))
drf = d['relations'].index('_derivationally_related_form')
show('wn_test_noreverse', len(d['test']) - sum(rev_test))
show('wn_test_reverse_drf', sum(1 for (h, r, t), x in zip(d['test'].tolist(), rev_test) if x and r == drf))
seen = set(d['train'][:, 0].tolist()) | set(d['train'][:, 2].tolist())
show('wn_train_entities', len(seen))
show('wn_test_unseen', sum(1 for h, r, t in d['test'].tolist() if h not in seen or t not in seen))
recip = {}
for i, name in enumerate(d['relations']):
    pairs = {(h, t) for h, r, t in d['train'].tolist() if r == i}
    recip[name] = (len(pairs), sum(1 for h, t in pairs if (t, h) in pairs))
    show(f'wn_rel_{name}_n', len(pairs))
    show(f'wn_rel_{name}_recip', Fr(recip[name][1], len(pairs)))

hyp = d['relations'].index('_hypernym')
hyp_tr = d['train'][d['train'][:, 1] == hyp]
tails, counts = np.unique(hyp_tr[:, 2], return_counts=True)
many = set(tails[counts >= 2].tolist())
show('wn_hyp_shared_tail', Fr(sum(1 for t in hyp_tr[:, 2].tolist() if t in many), len(hyp_tr)))
show('wn_hyp_max_heads', int(counts.max()))

# ------------------------------------------------------------------ the recorded runs
for data in ('wn18rr', 'site'):
    for model in ('transe', 'distmult'):
        runs = load_runs(data, model)
        if not runs:
            print('no runs yet:', data, model)
            continue
        rows = runs['runs']
        assert [r['seed'] for r in rows] == list(kge_runs.SEEDS), (data, model, len(rows))
        assert runs['settings'] == kge_runs.SETTINGS[model]
        keys = ['mrr', 'hits@1', 'hits@3', 'hits@10', 'mr', 'tail_mrr', 'head_mrr']
        if data == 'site':
            keys += ['reciprocated_mrr', 'one_way_mrr', 'reciprocated_hits@10', 'one_way_hits@10']
        for k in keys:
            med, q1, q3 = quartiles([r[k] for r in rows])
            show(f'{data}_{model}_{k}', med)
            show(f'{data}_{model}_{k}_q1', q1)
            show(f'{data}_{model}_{k}_q3', q3)
        show(f'{data}_{model}_train_min', Fr(round(float(np.median([r['train_s'] for r in rows])) * 10), 600))
        if data == 'site' and 'relation_norms' in rows[0]:
            for rel, v in rows[0]['relation_norms'].items():
                show(f'site_{model}_norm_{rel}', v)
tune = json.loads((HERE / 'data' / 'kge-wn18rr-transe-tuning.json').read_text(encoding='utf-8'))['rows']
best = max(tune, key=lambda r: r['valid_mrr'])
assert (best['norm'], best['dim'], best['gamma']) == (2, 50, 1.0) == (kge_runs.SETTINGS['transe']['norm'], kge_runs.SETTINGS['transe']['dim'], kge_runs.SETTINGS['transe']['gamma'])
show('tune_best', best['valid_mrr'])
show('tune_best_l1', max(r['valid_mrr'] for r in tune if r['norm'] == 1))
base = HERE / 'data' / 'kge-site-baselines.json'
if base.exists():
    b = json.loads(base.read_text(encoding='utf-8'))
    for k in ('n_train', 'n_test', 'n_reciprocated'):
        show(f'site_{k}', b[k])
    show('site_reciprocated_share', Fr(b['n_reciprocated'], b['n_test']))
    show('site_n_one_way', b['n_test'] - b['n_reciprocated'])
    show('site_queries', 2 * b['n_test'])
    for name in ('reverse', 'degree'):
        for k in ('mrr', 'hits@10', 'reciprocated_mrr', 'one_way_mrr', 'reciprocated_hits@10'):
            show(f'site_{name}_{k}', b[name][k])

# ------------------------------------------------------------------ TransE relation norms on WN18RR (seed 0)
s = kge_runs.SETTINGS['transe']
m, _ = kge.train_transe(d['train'], len(d['entities']), len(d['relations']), s['dim'], s['epochs'], s['batches'],
                        s['gamma'], s['lr'], norm=s['norm'], seed=0)
assert abs(kge.evaluate(m, d['test'], kge.Filter(d['train'], d['valid'], d['test']))['mrr']
           - load_runs('wn18rr', 'transe')['runs'][0]['mrr']) < 1e-6
norms = {name: float(np.linalg.norm(m.R[i])) for i, name in enumerate(d['relations'])}
for name, v in norms.items():
    show(f'wn_norm_{name}', v)
# how far apart TransE puts the two ends of a training triple, by relation (mean ||h - t||)
for i, name in enumerate(d['relations']):
    sel = d['train'][d['train'][:, 1] == i]
    show(f'wn_gap_{name}', float(np.mean(np.linalg.norm(m.E[sel[:, 0]] - m.E[sel[:, 2]], axis=1))))

# How often the best filtered candidate is the query's own entity (seed 0, test set, both directions),
# for the relations reciprocated in training (share > 0.5) and for the rest; and the MRR of each group.
filt = kge.Filter(d['train'], d['valid'], d['test'])
sym_rel = {i for i, name in enumerate(d['relations']) if recip[name][1] / recip[name][0] > 0.5}
self_top = {True: [0, 0], False: [0, 0]}
for h, r, t in d['test'].tolist():
    for scores, given, true, known in ((m.tail_scores(h, r), h, t, filt.tails.get((h, r), set())),
                                       (m.head_scores(r, t), t, h, filt.heads.get((r, t), set()))):
        s2 = scores.copy()
        s2[[k for k in known if k != true]] = -np.inf
        self_top[r in sym_rel][0] += int(np.argmax(s2) == given)
        self_top[r in sym_rel][1] += 1
show('wn_sym_queries', self_top[True][1])
show('wn_sym_selftop', Fr(self_top[True][0], self_top[True][1]))
show('wn_asym_selftop', Fr(self_top[False][0], self_top[False][1]))
ev0 = kge.evaluate(m, d['test'], filt)
sel = np.repeat(np.array([r in sym_rel for _, r, _ in d['test'].tolist()]), 2)
show('wn_te0_sym_mrr', float(np.mean(ev0['rr'][sel])))
show('wn_te0_asym_mrr', float(np.mean(ev0['rr'][~sel])))
show('wn_te0_sym_h1', float(np.mean(ev0['hits'][1][sel])))
show('wn_te0_sym_h3', float(np.mean(ev0['hits'][3][sel])))
show('wn_te0_mrr', ev0['mrr'])
# DistMult seed 0 on the same two groups, and on the test triples whose reverse is in training
sdm0 = kge_runs.SETTINGS['distmult']
mdw, _ = kge.train_distmult(d['train'], len(d['entities']), len(d['relations']), sdm0['dim'], sdm0['epochs'],
                            sdm0['batches'], sdm0['lr'], sdm0['lam'], seed=0)
evd = kge.evaluate(mdw, d['test'], filt)
assert abs(evd['mrr'] - load_runs('wn18rr', 'distmult')['runs'][0]['mrr']) < 1e-6
revsel = np.repeat(np.array(rev_test), 2)
show('wn_dm0_sym_mrr', float(np.mean(evd['rr'][sel])))
show('wn_dm0_asym_mrr', float(np.mean(evd['rr'][~sel])))
show('wn_dm0_rev_mrr', float(np.mean(evd['rr'][revsel])))
show('wn_dm0_norev_mrr', float(np.mean(evd['rr'][~revsel])))
show('wn_te0_rev_mrr', float(np.mean(ev0['rr'][revsel])))
show('wn_te0_norev_mrr', float(np.mean(ev0['rr'][~revsel])))
show('wn_dm0_mrr', evd['mrr'])

# The same on the site graph: retrain TransE seed 0 and count test queries whose best candidate is the query page.
sd = kge_runs.site_data()
ms, _ = kge.train_transe(sd['train'], sd['n_ent'], sd['n_rel'], s['dim'], s['epochs'], s['batches'],
                         s['gamma'], s['lr'], norm=s['norm'], seed=0)
ev_s = kge.evaluate(ms, sd['test'], sd['filter'])
assert abs(ev_s['mrr'] - load_runs('site', 'transe')['runs'][0]['mrr']) < 1e-6
selfs = 0
for h, r, t in sd['test'].tolist():
    for scores, given, true, known in ((ms.tail_scores(h, r), h, t, sd['filter'].tails.get((h, r), set())),
                                       (ms.head_scores(r, t), t, h, sd['filter'].heads.get((r, t), set()))):
        s2 = scores.copy()
        s2[[k for k in known if k != true]] = -np.inf
        selfs += int(np.argmax(s2) == given)
show('site_te0_selftop', Fr(selfs, 2 * len(sd['test'])))
assert selfs == 2 * len(sd['test'])
show('site_te0_selftop_n', selfs)
show('site_te0_links_norm', float(np.linalg.norm(ms.R[sd['relations'].index('links_to')])))
sdm = kge_runs.SETTINGS['distmult']
md, _ = kge.train_distmult(sd['train'], sd['n_ent'], sd['n_rel'], sdm['dim'], sdm['epochs'], sdm['batches'],
                           sdm['lr'], sdm['lam'], seed=0)
selfd = 0
for h, r, t in sd['test'].tolist():
    for scores, given, true, known in ((md.tail_scores(h, r), h, t, sd['filter'].tails.get((h, r), set())),
                                       (md.head_scores(r, t), t, h, sd['filter'].heads.get((r, t), set()))):
        s2 = scores.copy()
        s2[[k for k in known if k != true]] = -np.inf
        selfd += int(np.argmax(s2) == given)
show('site_dm0_selftop', Fr(selfd, 2 * len(sd['test'])))

# ------------------------------------------------------------------ the theory, checked numerically
rng = np.random.default_rng(1)
# TransE gradient (L2) against finite differences
h, r, t = rng.normal(size=(3, 5))
f = lambda h, r, t: np.linalg.norm(h + r - t)  # noqa: E731
g = (h + r - t) / f(h, r, t)
eps = 1e-6
num = np.array([(f(h + eps * e, r, t) - f(h - eps * e, r, t)) / (2 * eps) for e in np.eye(5)])
assert np.allclose(num, g, atol=1e-8)
# DistMult is symmetric in head and tail; ComplEx with imaginary relation is antisymmetric
hh, rr, tt = rng.normal(size=(3, 7))
assert abs(np.sum(hh * rr * tt) - np.sum(tt * rr * hh)) < 1e-12
es, eo = rng.normal(size=7) + 1j * rng.normal(size=7), rng.normal(size=7) + 1j * rng.normal(size=7)
w_im = 1j * rng.normal(size=7)
w_re = rng.normal(size=7) + 0j
cx = lambda w, a, b: np.real(np.sum(w * a * np.conj(b)))  # noqa: E731
assert abs(cx(w_im, es, eo) + cx(w_im, eo, es)) < 1e-12
assert abs(cx(w_re, es, eo) - cx(w_re, eo, es)) < 1e-12
# the four-term real form of the ComplEx score
w = rng.normal(size=7) + 1j * rng.normal(size=7)
four = (np.sum(w.real * es.real * eo.real) + np.sum(w.real * es.imag * eo.imag)
        + np.sum(w.imag * es.real * eo.imag) - np.sum(w.imag * es.imag * eo.real))
assert abs(four - cx(w, es, eo)) < 1e-12
# Trouillon et al.'s Theorem 2: Z = X + i X^T is normal and Re(Z) = X
X = rng.normal(size=(6, 6))
Z = X + 1j * X.T
assert np.allclose(Z @ Z.conj().T, Z.conj().T @ Z) and np.allclose(Z.real, X)
# and its unitary diagonalization reproduces X as Re(E W E*)
vals, vecs = np.linalg.eig(Z)
Q, _ = np.linalg.qr(vecs)          # the eigenvectors of a normal matrix can be taken orthonormal
Wd = np.diag(np.diag(Q.conj().T @ Z @ Q))
assert np.allclose(Q @ Wd @ Q.conj().T, Z, atol=1e-8) and np.allclose((Q @ Wd @ Q.conj().T).real, X, atol=1e-8)
# RotatE: a symmetric relation needs r_i = +-1
hv = np.exp(1j * rng.uniform(0, 2 * np.pi, 4)) * rng.uniform(0.5, 1.5, 4)
r_sym = np.array([1, -1, -1, 1], dtype=complex)
tv = hv * r_sym
assert np.allclose(tv * r_sym, hv)

# ------------------------------------------------------------------ worked problems
# Problem 1: one TransE step with the L1 distance, exact.
H = (Fr(3, 5), Fr(4, 5)); T = (Fr(4, 5), Fr(3, 5)); T2 = (Fr(0), Fr(1)); Rv = (Fr(1, 5), Fr(-1, 10))  # noqa: E702
gamma, lr = Fr(2), Fr(1, 100)
dpos = [a + b - c for a, b, c in zip(H, Rv, T)]
dneg = [a + b - c for a, b, c in zip(H, Rv, T2)]
Dp, Dn = sum(abs(x) for x in dpos), sum(abs(x) for x in dneg)
show('p1_dpos', Dp)
show('p1_dneg', Dn)
show('p1_loss', gamma + Dp - Dn)
sgn = lambda x: (x > 0) - (x < 0)  # noqa: E731
sp, sn = [sgn(x) for x in dpos], [sgn(x) for x in dneg]
gH = [a - b for a, b in zip(sp, sn)]
gT = [-a for a in sp]
gT2 = list(sn)
assert gH == [-1, 2] and gT == [0, -1] and gT2 == [1, -1]
H1 = [a - lr * g_ for a, g_ in zip(H, gH)]
T1 = [a - lr * g_ for a, g_ in zip(T, gT)]
T21 = [a - lr * g_ for a, g_ in zip(T2, gT2)]
R1 = [a - lr * g_ for a, g_ in zip(Rv, gH)]
assert H1 == [Fr(61, 100), Fr(78, 100)] and R1 == [Fr(21, 100), Fr(-12, 100)]
assert T1 == [Fr(80, 100), Fr(61, 100)] and T21 == [Fr(-1, 100), Fr(101, 100)]
# after the step (before renormalizing), the loss on the same pair
dp1 = sum(abs(a + b - c) for a, b, c in zip(H1, R1, T1))
dn1 = sum(abs(a + b - c) for a, b, c in zip(H1, R1, T21))
show('p1_loss_after', gamma + dp1 - dn1)
show('p1_dpos_after', dp1)
show('p1_dneg_after', dn1)
nrm = lambda v: math.sqrt(sum(float(x) ** 2 for x in v))  # noqa: E731
show('p1_norm_h1', nrm(H1))
# Problem 3: ComplEx with d = 1
w3, a3, b3 = 1j, 1 + 0j, 1j
show('p3_fwd', (w3 * a3 * b3.conjugate()).real)
show('p3_bwd', (w3 * b3 * a3.conjugate()).real)
w3b, t3b = 1 + 1j, 1 + 1j
show('p3b_fwd', (w3b * a3 * t3b.conjugate()).real)
show('p3b_bwd', (w3b * t3b * a3.conjugate()).real)
show('p3b_sym', w3b.real * (a3 * t3b.conjugate()).real)
# Problem 4: one query, ten candidates, filtered and tie-aware ranks
scores = {'t': 5, 'A': 7, 'B': 5, 'C': 5, 'D': 9, 'E': 3, 'F': 5, 'G': 1, 'H': 8, 'I': 2}
known = {'A', 'C'}                     # other true tails (in train/valid/test)
raw_better = sum(1 for k, v in scores.items() if k != 't' and v > 5)
raw_ties = sum(1 for k, v in scores.items() if k != 't' and v == 5)
f_better = sum(1 for k, v in scores.items() if k != 't' and k not in known and v > 5)
f_ties = sum(1 for k, v in scores.items() if k != 't' and k not in known and v == 5)
show('p4_raw_better', raw_better); show('p4_raw_ties', raw_ties)  # noqa: E702
show('p4_f_better', f_better); show('p4_f_ties', f_ties)  # noqa: E702
rr, hits, rank = kge.expected_metrics([raw_better, f_better], [raw_ties, f_ties], ks=(3,))
exact_rr = lambda b, s: sum(Fr(1, j) for j in range(b + 1, b + s + 2)) / (s + 1)  # noqa: E731
assert abs(float(exact_rr(raw_better, raw_ties)) - rr[0]) < 1e-15 and abs(float(exact_rr(f_better, f_ties)) - rr[1]) < 1e-15
show('p4_raw_rr', exact_rr(raw_better, raw_ties))
show('p4_f_rr', exact_rr(f_better, f_ties))
show('p4_f_top', Fr(1, f_better + 1))
show('p4_f_bottom', Fr(1, f_better + f_ties + 1))
show('p4_f_h3', Fr(max(0, min(3, f_better + f_ties + 1) - f_better), f_ties + 1))
show('p4_raw_rank', Fr(2 * raw_better + raw_ties + 2, 2))
show('p4_f_rank', Fr(2 * f_better + f_ties + 2, 2))
# Problem 5: the reverse rule on a reciprocated test link with s other candidates scored 1
for s_ in (0, 1, 4):
    show(f'p5_rr_{s_}', exact_rr(0, s_))

# ------------------------------------------------------------------ appended: separation, rules, paired test, counts
# (printed after every earlier line)
# 30 seeds for every recorded run file
for data in ('wn18rr', 'site'):
    for model in ('transe', 'distmult'):
        assert [r['seed'] for r in load_runs(data, model)['runs']] == list(range(30))
# Complete separation of DistMult's runs above TransE's; the exact two-sided Mann-Whitney p-value is then
# 2 / C(60, 30) (one arrangement in each direction among all C(60, 30)).
for data, keys in (('wn18rr', ('mrr',)), ('site', ('mrr', 'reciprocated_mrr', 'one_way_mrr'))):
    te_runs, dm_runs = load_runs(data, 'transe')['runs'], load_runs(data, 'distmult')['runs']
    for k in keys:
        assert min(r[k] for r in dm_runs) > max(r[k] for r in te_runs), (data, k)
p_sep = Fr(2, math.comb(60, 30))
R['ranksum_p_separated'] = float(p_sep)  # 2 / C(60, 30)
assert f'{float(p_sep):.1e}' == '1.7e-17'
if TEXT and '1.7 \\times 10^{-17}' not in TEXT:
    missing.append(('ranksum_p_separated', '1.7 \\times 10^{-17}'))
# The reverse-link rule above every run of both models in MRR; on the one-way links both models above both rules
# in every run.
te_site, dm_site = load_runs('site', 'transe')['runs'], load_runs('site', 'distmult')['runs']
for rows_ in (te_site, dm_site):
    assert b['reverse']['mrr'] > max(r['mrr'] for r in rows_)
    assert min(r['one_way_mrr'] for r in rows_) > b['degree']['one_way_mrr']
    assert min(r['one_way_mrr'] for r in rows_) > b['reverse']['one_way_mrr']
show('site_one_way_min_run', min(r['one_way_mrr'] for r in te_site + dm_site), '0.096')
# Paired test over the 1,926 queries of the seed-0 models: reverse-link rule against DistMult (md, trained above).
from scipy import stats  # noqa: E402
ev_dm = kge.evaluate(md, sd['test'], sd['filter'])
assert abs(ev_dm['mrr'] - load_runs('site', 'distmult')['runs'][0]['mrr']) < 1e-6
L_ = sd['relations'].index('links_to')
tl_ = sd['train'][sd['train'][:, 1] == L_]
into, outof = {}, {}
for h_, _, t_ in tl_.tolist():
    into.setdefault(t_, set()).add(h_)      # pages linking to t_
    outof.setdefault(h_, set()).add(t_)     # pages h_ links to


class ReverseRule:
    def tail_scores(self, h, r):
        s_ = np.zeros(sd['n_ent']); s_[list(into.get(h, ()))] = 1.0; return s_  # noqa: E702

    def head_scores(self, r, t):
        s_ = np.zeros(sd['n_ent']); s_[list(outof.get(t, ()))] = 1.0; return s_  # noqa: E702


ev_rev = kge.evaluate(ReverseRule(), sd['test'], sd['filter'])
assert abs(ev_rev['mrr'] - b['reverse']['mrr']) < 1e-12
dq = ev_rev['rr'] - ev_dm['rr']
assert len(dq) == 1926
show('site_dm0_mrr', ev_dm['mrr'], '0.149')
show('site_rev_dm_up', int((dq > 0).sum()), '612')
show('site_rev_dm_down', int((dq < 0).sum()), '1,313')
show('site_rev_dm_diff', float(dq.mean()), '0.016')
t_stat = float(dq.mean() / (dq.std(ddof=1) / math.sqrt(len(dq))))
p_t = float(2 * stats.t.sf(abs(t_stat), len(dq) - 1))
assert abs(p_t - stats.ttest_rel(ev_rev['rr'], ev_dm['rr']).pvalue) < 1e-12
show('site_rev_dm_p', p_t, '0.008')
# in_topic pairs (page, topic page): the topic page links to every page in it; some pages link back.
import sitegraph  # noqa: E402
g_ = sitegraph.build()
links_ = {(h_, t_) for h_, r_, t_ in g_.triples if r_ == 'links_to'}
topic_ = [(h_, t_) for h_, r_, t_ in g_.triples if r_ == 'in_topic']
assert all((t_, h_) in links_ for h_, t_ in topic_)
both_ = sum((h_, t_) in links_ for h_, t_ in topic_)
show('in_topic_n', len(topic_), '802')
show('in_topic_both', both_, '113')
show('in_topic_both_share', Fr(both_, len(topic_)), '0.141')
# WN18RR self-loops: seven in training, two in validation, none in test, all _derivationally_related_form, and no
# test query (head or tail) whose self-candidate is a known triple.
loops = {s: [d['relations'][r] for h, r, t in d[s].tolist() if h == t] for s in ('train', 'valid', 'test')}
assert [len(loops[s]) for s in ('train', 'valid', 'test')] == [7, 2, 0]
assert set(loops['train'] + loops['valid']) == {'_derivationally_related_form'}
known_ = set()
for s in ('train', 'valid', 'test'):
    known_ |= set(map(tuple, d[s].tolist()))
assert sum(((h, r, h) in known_) + ((t, r, t) in known_) for h, r, t in d['test'].tolist()) == 0
R['wn_selfloops'] = '7 train, 2 valid, 0 test'
show('wn_commit', wn18rr.URL.split('/raw/')[1][:8], 'bc288dd3')

if __name__ == '__main__':
    for k, v in R.items():
        print(f'{k:40} {v if not isinstance(v, Fr) else f"{v} = {float(v):.6f}"}')
    assert not wrong, wrong
    if TEXT:
        assert not missing, missing
        print('page check: every shown value appears on the page')
