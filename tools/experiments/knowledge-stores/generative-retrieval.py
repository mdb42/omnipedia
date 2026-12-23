"""Numbers for the library article generative-retrieval.

A small differentiable search index (dsi.py) on Cranfield, against BM25 and the pinned dense encoder of dense-passage-retrieval.

1. Arithmetic on figures read from the papers (Tay et al. 2022; Zhuang et al. 2022; Pradeep et al. 2023;
   De Cao et al. 2021) and the parameter cost of atomic identifiers.
2. The identifiers on Cranfield: lengths and depths of the semantic identifiers (hierarchical k-means, k = 10,
   c = 10) against the bound 1 + ceil(log_k(n / c)); trie sizes; prefix-freeness checked; naive identifiers' tokens.
3. BM25 and the dense retriever on the 225 queries (the same runs as dense-passage-retrieval).
4. The trained runs: atomic, naive and semantic identifiers, seeds SEEDS, each indexed by its abstracts' first 32
   tokens and five generated queries per abstract; no Cranfield query is used in training. nDCG@10, recall@10 and
   @20, success@1 and @10 from a beam of 20 (atomic: the full ranking cut at 20); indexing accuracy (an abstract's
   own first tokens decode to its identifier at rank 1); per-seed values, median and interquartile range; paired
   tests of the seed-averaged per-query nDCG@10 against BM25. Learning curves from the checkpoints of seed 0.
5. Decoding checks on seed 0: constrained beam search (beam 10) against the exact best-first top 10; unconstrained
   beam search and how many of its outputs are not identifiers.
6. Adding documents: an atomic index of 1,300 abstracts, then 100 new abstracts indexed alone or with replayed
   generated queries of the old ones; indexing accuracy and nDCG@10 before and after.
7. Query 185 traced. 8. Worked problems.

Training is done first with dsi.py (train SCHEME qg SEED for the nine runs, with DSI_SAVE_AT=4,8 for seed 0; train-d0
for the forgetting test), about an hour per run on four threads of the shared laptop; this script loads the cached runs
and stops if one is missing. It trains only the two short continuations of the forgetting test. Evaluations are cached
per run in the system temp folder; per-query values are written to data/generative-retrieval.json. Run as
SEEDS=0,1,2 (the default); DENSE_DRAFT=1 reports mismatches instead of stopping. About 40 seconds with a warm cache.

--from-json: when the cached runs are gone, sections 4 to 8 are checked from the committed data/generative-retrieval.json
(recomputing what it allows, listing what it does not) and the JSON is not written. Sections 1 to 3 run as usual.

Needs the repository environment (PyTorch CPU, transformers, sentence-transformers, scikit-learn, ir_datasets, NLTK,
SciPy): c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe or C:/Users/mdelb/AppData/Local/Temp/rag-venv. Run
from this directory with PYTHONIOENCODING=utf-8. Set DENSE_DRAFT=1 to report mismatches instead of stopping.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import json  # noqa: E402
import math
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dsi  # noqa: E402
sys.path.insert(0, str(HERE.parent / 'dense'))
import encode  # noqa: E402
import siteruns as R  # noqa: E402

SLUG = 'generative-retrieval'
SEEDS = [int(s) for s in os.environ.get('SEEDS', '0,1,2').split(',')]
SCHEMES = tuple(os.environ.get('SCHEMES', 'atomic,naive,semantic').split(','))
BEAM = 20
chk = R.Checks()
OUT = {}
T0 = time.perf_counter()
ECACHE = dsi.CACHE / 'evals'


def show(t):
    print(f'\n== {t} ==', flush=True)


def tex(n):
    return f'{n:,}'.replace(',', '{,}')


mean = R.fmean


def median_iqr(xs):
    return R.median_iqr(xs)


# ---- 1. Figures from the papers ------------------------------------------------------------------------
show('1. Arithmetic on the papers')
# Pradeep et al. (2023): atomic identifiers on the full MS MARCO passage collection, T5-Base (d_model 768).
MSMARCO = 8_841_823            # ir_datasets metadata, msmarco-passage
p_atomic = MSMARCO * 768
assert p_atomic == 6_790_520_064
chk.text(tex(MSMARCO), 'MS MARCO passages')
chk.text(tex(p_atomic), 'atomic rows for MS MARCO at 768 dimensions')
chk(Fraction(p_atomic, 10 ** 9), '6.8', 'billions')
# Zhuang et al. (2022), Table 1: DSI-QG-base against DSI-base on NQ320k
chk((Fraction('63.49') / Fraction('27.40') - 1) * 100, '132', 'relative Hits@1 gain, base')
chk((Fraction('82.36') / Fraction('56.60') - 1) * 100, '46', 'relative Hits@10 gain, base')
# Tay et al. (2022), Table 6: average of minimum and maximum forgetting, Base semantic Hits@1
chk((Fraction('27.4') + Fraction('12.0')) / 2, '19.7', 'Table 6 average')
# De Cao et al.: 14 of 31 mentions without an exact match
chk(Fraction(14 * 100, 31), '45.2', 'GENRE cold start')
# NCI Table 3: removing the constraint
chk(Fraction('65.86') - Fraction('65.65'), '0.21', 'NCI Recall@1 without constrained beam search')

# ---- 2. Identifiers --------------------------------------------------------------------------------------
show('2. The identifiers on Cranfield')
c = dsi.corpus()
doc_ids = c['doc_ids']
N = len(doc_ids)
chk(N, '1,400', 'abstracts')
chk(N * 512, '716,800', 'atomic rows of t5-small (d_model 512)')
bound = 1 + math.ceil(math.log(N / dsi.C_LEAF, dsi.K_BRANCH) - 1e-12)
assert 10 ** 2 < N / dsi.C_LEAF <= 10 ** 3 and bound == 4
idstats = {}
for seed in SEEDS:
    sem, sem_s = dsi.identifiers('semantic', seed)
    lens = [len(s) for s in sem_s.values()]
    assert len(set(sem_s.values())) == N
    vals = sorted(sem_s.values())
    assert not any(b.startswith(a) for a, b in zip(vals, vals[1:])), 'a semantic identifier is a prefix of another'
    trie = dsi.Trie(sem)
    nv, nv_s = dsi.identifiers('naive', seed)
    nlens = [len(t) - 1 for t in nv.values()]
    idstats[seed] = {'sem_len_hist': {L: lens.count(L) for L in sorted(set(lens))}, 'sem_mean': mean(lens),
                     'sem_max': max(lens), 'sem_nodes': trie.nodes, 'naive_tokens_hist':
                     {L: nlens.count(L) for L in sorted(set(nlens))}, 'naive_mean': mean(nlens),
                     'naive_nodes': dsi.Trie(nv).nodes}
    print(f'   seed {seed}: semantic lengths {idstats[seed]["sem_len_hist"]}, mean {mean(lens):.3f}, '
          f'trie nodes {trie.nodes}; naive tokens {idstats[seed]["naive_tokens_hist"]}, mean {mean(nlens):.3f}, '
          f'trie nodes {idstats[seed]["naive_nodes"]}')
OUT['identifiers'] = idstats
s0 = idstats[SEEDS[0]]
if SEEDS[0] == 0:
    assert s0['sem_len_hist'] == {3: 265, 4: 1108, 5: 27} and s0['sem_max'] == 5
    chk(s0['sem_mean'], '3.83', 'mean semantic identifier length, seed 0')
    chk.text(f"{s0['sem_nodes']:,}")
    chk.text(f"{s0['naive_nodes']:,}")
    assert s0['sem_nodes'] == 3531 and s0['naive_nodes'] == 2802
    assert s0['naive_tokens_hist'] == {1: 88, 2: 1312}
    for v in ('265', '1,108', '27', '88', '1,312'):
        chk.text(v)
chk(Fraction(N * 512 * 100, 60_506_624), '1.2', 'atomic rows as a percentage of t5-small')
chk(Fraction(p_atomic, 220_000_000), '31', 'atomic rows on MS MARCO against the 220M base model')
chk(Fraction('65.86') - Fraction('62.75'), '3.11', 'NCI without semantic identifiers')
chk(math.log(9 / 2, 3), '1.37', 'problem 1 bound')
chk.text('60,506,624')
gq = dsi.generated_queries()
assert sum(len(v) for v in gq.values()) == 7000
chk.text('8,400')
q856 = gq['856']
for q in q856:
    chk.text(q)
sem0, sem0_s = dsi.identifiers('semantic', SEEDS[0])

# ---- 3. Baselines ---------------------------------------------------------------------------------------
show('3. BM25 and the dense retriever on the 225 queries')
C = R.cran()
qids = sorted(C.queries, key=int)
ct = encode.cranfield_texts()
qtext = dict(zip(ct['query_ids'], ct['query_texts']))
cv = encode.cranfield_vectors()
qrow = {q: i for i, q in enumerate(cv['query_ids'])}


def dense_rank(q):
    s = cv['docs'] @ cv['queries'][qrow[q]]
    return [doc_ids[i] for i in np.argsort(-s, kind='stable')]


def measure(rank, judged):
    rel = {d for d, g in judged.items() if g > 0}
    return {'ndcg10': R.ndcg_cran(rank, judged, 10), 'r10': R.recall_cran(rank, judged, 10),
            'r20': R.recall_cran(rank, judged, 20), 's1': float(bool(rel & set(rank[:1]))),
            's10': float(bool(rel & set(rank[:10])))}


KEYS = ('ndcg10', 'r10', 'r20', 's1', 's10')
base_runs = {'BM25': {q: C.bm25(C.queries[q])[:BEAM] for q in qids}, 'dense': {q: dense_rank(q)[:BEAM] for q in qids}}
base = {n: {q: measure(base_runs[n][q], C.qrels[q]) for q in qids} for n in base_runs}
for n in base:
    print(f'   {n:6s} ' + '  '.join(f'{k} {mean(base[n][q][k] for q in qids):.4f}' for k in KEYS))
chk(mean(base['BM25'][q]['ndcg10'] for q in qids), '0.368', 'BM25 nDCG@10 (as on dense-passage-retrieval)')
chk(mean(base['dense'][q]['ndcg10'] for q in qids), '0.382', 'dense nDCG@10')
OUT['baselines'] = {n: {q: base[n][q] for q in qids} for n in base}
if os.environ.get('STAGE') == '3':
    sys.exit(0)


# ---- claims about the trained runs, checked on both paths ------------------------------------------------
# T_: the paired tests keyed (design, other); nd: each run's mean nDCG@10 and ix: its indexing accuracy, keyed
# (design, seed). The default path calls this in section 4 from the cached runs, --from-json from the stored values.
def check_run_claims(T_, nd, ix):
    assert all(T_[k]['p'] < 0.001 for k in (('semantic', 'atomic'), ('semantic', 'naive'), ('semantic', 'BM25'),
                                             ('semantic', 'dense')))     # the page's p < 0.001
    assert min(nd[('atomic', s_)] for s_ in SEEDS) > max(nd[('naive', s_)] for s_ in SEEDS)   # atomic above naive
    chk(min(ix[('naive', s_)] for s_ in SEEDS), '0.365', 'lowest naive indexing')
    chk(max(ix[('naive', s_)] for s_ in SEEDS), '0.648', 'highest naive indexing')
    chk(min(nd[('semantic', s_)] for s_ in SEEDS), '0.219', 'lowest semantic run')
    chk(max(nd[('semantic', s_)] for s_ in SEEDS), '0.236', 'highest semantic run')


# ---- --from-json: sections 4 to 8 from the committed data/generative-retrieval.json ------------------------
# For use when the trained runs in the temp cache are gone (retraining takes about ten hours). Recomputes from the
# JSON every value the page shows from sections 4 to 8, with the same checks, and never writes the JSON. Values the
# JSON cannot give (they need the models) are listed in NOT_RECOMPUTED and checked on the page as text only.
if '--from-json' in sys.argv:
    J = json.loads((HERE / 'data' / f'{SLUG}.json').read_text())
    NOT_RECOMPUTED = []
    h = lambda x: R.half_up(x, 3)
    assert SEEDS == [0, 1, 2] and SCHEMES == ('atomic', 'naive', 'semantic'), '--from-json needs the default seeds and schemes'
    # the baselines of section 3 must agree with the stored ones (same queries, same values)
    for n in ('BM25', 'dense'):
        for q in qids:
            for k in KEYS:
                assert abs(J['baselines'][n][q][k] - base[n][q][k]) < 1e-12, (n, q, k)
    show('4. The trained runs, from the JSON')
    PS = {(sc, s): J['per_seed'][f'{sc}-{s}'] for sc in SCHEMES for s in SEEDS}
    summary = {}
    for sc in SCHEMES:
        row = {k: median_iqr([PS[(sc, s)]['mean'][k] for s in SEEDS]) for k in KEYS}
        row['indexing'] = median_iqr([PS[(sc, s)]['indexing'] for s in SEEDS])
        for k, v in row.items():
            assert all(abs(a - b) < 1e-12 for a, b in zip(v, J['summary'][sc][k])), (sc, k)
        summary[sc] = row
    shown_s = {'atomic': ['0.118 (0.111 to 0.118)', '0.119 (0.112 to 0.121)', '0.148 (0.146 to 0.157)',
                          '0.169 (0.167 to 0.178)', '0.400 (0.400 to 0.418)'],
               'naive': ['0.087 (0.085 to 0.093)', '0.095 (0.092 to 0.101)', '0.125 (0.124 to 0.131)',
                         '0.129 (0.127 to 0.136)', '0.369 (0.367 to 0.384)'],
               'semantic': ['0.233 (0.226 to 0.234)', '0.269 (0.263 to 0.276)', '0.376 (0.370 to 0.383)',
                            '0.240 (0.229 to 0.247)', '0.653 (0.629 to 0.660)']}
    for sc, cells in shown_s.items():
        for k, cell in zip(KEYS, cells):
            got = f'{h(summary[sc][k][0])} ({h(summary[sc][k][1])} to {h(summary[sc][k][2])})'
            assert got == cell, (sc, k, got, cell)
            chk.text(cell)
    chk(summary['atomic']['ndcg10'][0], '0.118', 'median nDCG@10, atomic')
    chk(summary['naive']['ndcg10'][0], '0.087', 'median nDCG@10, naive')
    chk(summary['semantic']['ndcg10'][0], '0.233', 'median nDCG@10, semantic')
    chk(summary['atomic']['indexing'][0], '0.560', 'median indexing, atomic')
    chk(summary['naive']['indexing'][0], '0.556', 'median indexing, naive')
    chk(summary['semantic']['indexing'][0], '0.408', 'median indexing, semantic')
    per_seed = {('atomic', 0): ('0.103', '0.400', '0.558', '4.84', '56'), ('atomic', 1): ('0.118', '0.436', '0.560', '4.90', '55'),
                ('atomic', 2): ('0.119', '0.400', '0.576', '4.82', '41'), ('naive', 0): ('0.082', '0.369', '0.365', '1.88', '63'),
                ('naive', 1): ('0.087', '0.364', '0.556', '1.50', '52'), ('naive', 2): ('0.098', '0.400', '0.648', '1.40', '44'),
                ('semantic', 0): ('0.233', '0.667', '0.391', '0.82', '73'),
                ('semantic', 1): ('0.219', '0.604', '0.408', '0.83', '59'),
                ('semantic', 2): ('0.236', '0.653', '0.471', '0.81', '62')}
    for (sc, s_), vals in per_seed.items():
        p_ = PS[(sc, s_)]
        got = (h(p_['mean']['ndcg10']), h(p_['mean']['s10']), h(p_['indexing']), R.half_up(p_['losses'][-1], 2),
               R.half_up(p_['minutes'], 0))
        assert got == vals, (sc, s_, got, vals)
        assert len(p_['losses']) == dsi.CONFIG['epochs']
        chk.text(f'| {sc.capitalize()} | {s_} | ' + ' | '.join(vals) + ' |')
    nd = {k: PS[k]['mean']['ndcg10'] for k in PS}
    assert min(nd[('semantic', s_)] for s_ in SEEDS) > max(nd[(sc, s_)] for sc in ('atomic', 'naive') for s_ in SEEDS)
    ix = {k: PS[k]['indexing'] for k in PS}
    assert max(ix.values()) == ix[('naive', 2)] and ix[('naive', 0)] < min(ix[('semantic', s_)] for s_ in SEEDS)
    assert 2 * summary['atomic']['ndcg10'][0] < summary['semantic']['ndcg10'][0] * 1.05 and \
        summary['semantic']['ndcg10'][0] > 2.5 * summary['naive']['ndcg10'][0]
    # the paired tests need per-query values of the trained runs, which the JSON does not hold: the stored results
    # are checked against the page, and the differences of means are recomputed from the stored per-seed means
    T_ = {tuple(k.split('-')): v for k, v in J['tests'].items()}
    NOT_RECOMPUTED.append('paired t statistics, p-values, win and loss counts and randomization p-values (stored values)')
    sem_avg = mean(nd[('semantic', s_)] for s_ in SEEDS)
    for (a_, b_), shown in ((('semantic', 'atomic'), '0.116'), (('semantic', 'naive'), '0.140'), (('atomic', 'naive'), '0.024')):
        diff = mean(nd[(a_, s_)] for s_ in SEEDS) - mean(nd[(b_, s_)] for s_ in SEEDS)
        assert abs(diff - T_[(a_, b_)]['diff']) < 1e-12
        chk(diff, shown, f'{a_} - {b_}')
    for bname, shown in (('BM25', '0.139'), ('dense', '0.153')):
        diff = mean(base[bname][q]['ndcg10'] for q in qids) - sem_avg
        assert abs(diff + T_[('semantic', bname)]['diff']) < 1e-12
        chk(diff, shown, f'{bname} - semantic')
    chk(T_[('semantic', 'atomic')]['t'], '9.71', 't')
    assert (T_[('semantic', 'atomic')]['wins'], T_[('semantic', 'atomic')]['losses']) == (157, 34)
    chk(T_[('semantic', 'naive')]['t'], '13.32', 't')
    chk(T_[('atomic', 'naive')]['t'], '2.80', 't')
    chk(T_[('atomic', 'naive')]['p'], '0.006', 'p')
    chk(T_[('semantic', 'BM25')]['t'], '-9.03', 't')
    assert (T_[('semantic', 'BM25')]['wins'], T_[('semantic', 'BM25')]['losses']) == (60, 149)
    chk(T_[('semantic', 'dense')]['t'], '-10.49', 't')
    check_run_claims(T_, nd, ix)
    assert all(T_[k]['p_rand'] < 0.01 for k in (('semantic', 'atomic'), ('semantic', 'naive'), ('atomic', 'naive')))
    df_ = len(qids) - 1
    assert df_ == 224
    for k in (('semantic', 'atomic'), ('semantic', 'naive'), ('atomic', 'naive'), ('semantic', 'BM25'), ('semantic', 'dense')):
        assert abs(2 * stats.t.sf(abs(T_[k]['t']), df_) - T_[k]['p']) < 1e-9, k   # stored p agrees with stored t
    # learning curves of seed 0
    shown_c = {'atomic': [('0.038', '0.083'), ('0.084', '0.409'), ('0.103', '0.558')],
               'semantic': [('0.105', '0.037'), ('0.200', '0.226'), ('0.233', '0.391')]}
    for scheme, rows in shown_c.items():
        curve = J['curves'][scheme]
        assert [c_[0] for c_ in curve] == [4, 8, dsi.CONFIG['epochs']]
        assert curve[-1][1] == nd[(scheme, 0)] and curve[-1][2] == ix[(scheme, 0)]
        for (e, a, b), (sa, sb) in zip(curve, rows):
            chk(a, sa, f'{scheme} nDCG@10 at epoch {e}')
            chk(b, sb, f'{scheme} indexing at epoch {e}')
    la = PS[('atomic', 0)]['losses']
    chk(la[0], '7.29', 'atomic loss, first epoch')
    chk(la[-1], '4.84', 'atomic loss, last epoch')
    chk(math.log(1400), '7.24', 'ln 1400')
    show('5. Decoding checks, from the JSON')
    dec = J['decoding']
    expect = {'semantic': {'same_set': 179, 'same_top1': 225, 'missed_total': 68, 'pops_median': 24, 'pops_max': 46,
                           'invalid': 132, 'total': 2250, 'invalid_top1': 2},
              'naive': {'same_set': 132, 'same_top1': 211, 'missed_total': 200, 'pops_median': 24, 'pops_max': 34,
                        'invalid': 11, 'total': 2250, 'invalid_top1': 0}}
    for scheme, e in expect.items():
        for k, v in e.items():
            assert dec[scheme][k] == v, (scheme, k, dec[scheme][k], v)
        assert dec[scheme]['total'] == 10 * len(qids)
    for v in ('179', '68', '211', '132', '200', '46', '34', '2,250', '11'):
        chk.text(v)
    NOT_RECOMPUTED.append('decoding checks (beam against best-first, unconstrained outputs): stored counts')
    show('6. Adding documents, from the JSON')
    D0, D1 = dsi.split_new()
    assert len(D0) == 1300 and len(D1) == 100
    forget = J['forgetting']
    assert forget['examples'] == {'new': 600, 'replay': 600} and 6 * len(D1) == 600
    for k, (a, b, c_) in {'before': ('0.565', '0.000', '0.092'), 'new-only': ('0.025', '0.190', '0.023'),
                          'replay': ('0.316', '0.400', '0.075')}.items():
        chk(forget[k]['idx_D0'], a, f'{k}: indexing accuracy of the old abstracts')
        chk(forget[k]['idx_D1'], b, f'{k}: indexing accuracy of the new abstracts')
        chk(forget[k]['ndcg10'], c_, f'{k}: nDCG@10')
    r_quarter = forget['new-only']['ndcg10'] / forget['before']['ndcg10']
    r_half = forget['replay']['idx_D0'] / forget['before']['idx_D0']
    assert 0.2 < r_quarter < 0.3 and 0.5 < r_half < 0.6
    NOT_RECOMPUTED.append('forgetting test: stored indexing accuracies and nDCG@10')
    show('7. Query 185, from the JSON')
    q185 = '185'
    rel185 = {d: g for d, g in C.qrels[q185].items() if g > 0}
    trace = J['query185']
    assert {d: int(g) for d, g in trace['relevant'].items()} == rel185
    assert trace['sem_ids'] == {d: sem0_s[d] for d in rel185}        # the clustering of seed 0, recomputed in section 2
    assert trace['runs']['BM25'] == base_runs['BM25'][q185][:10] and trace['runs']['dense'] == base_runs['dense'][q185][:10]
    for name, run in trace['runs'].items():
        assert abs(R.ndcg_cran(run, C.qrels[q185], 10) - trace['ndcg'][name]) < 1e-12, name
    node11 = [d for d, x in sem0_s.items() if x.startswith('11')]
    node30 = [d for d, x in sem0_s.items() if x.startswith('30')]
    assert len(node11) == 12 and len(node30) == 4
    assert sorted(set(node11) & set(rel185), key=int) == ['285', '856', '857', '859', '894', '1008']
    assert sorted(set(node30) & set(rel185), key=int) == ['766', '858'] and sem0_s['15'].startswith('62')
    assert all(sem0_s[d].startswith('11') for d in trace['runs']['semantic'])
    assert trace['outside'] == {'766': None, '858': None, '15': None}     # not in the semantic beam of 20
    assert C.bm25(C.queries[q185])[2] == '766' and C.bm25(C.queries[q185])[4] == '858'
    chk(R.ndcg_cran(trace['runs']['BM25'], C.qrels[q185], 10), '0.807', 'BM25 nDCG@10 for query 185')
    for name, shown in (('semantic', '0.586'), ('atomic', '0.256'), ('naive', '0.132')):
        chk(R.ndcg_cran(trace['runs'][name], C.qrels[q185], 10), shown, f'{name} nDCG@10 for query 185 (seed 0)')
    shown_p = ['0.341', '0.141', '0.069', '0.064', '0.060', '0.055', '0.048', '0.041', '0.035', '0.031']
    assert trace['runs']['semantic'] == ['856', '658', '285', '859', '857', '627', '1008', '894', '864', '390']
    assert all(float(a) > float(b) for a, b in zip(shown_p, shown_p[1:]))
    for d, shown in zip(trace['runs']['semantic'], shown_p):
        chk.text(f'| {d} | {sem0_s[d]} | {shown} |')       # identifier recomputed; probability as text only
    NOT_RECOMPUTED.append('query 185: the ten probabilities of the semantic model (the JSON keeps the ranking, not the scores)')
    grades = {'856': 3, '285': 4, '859': 2, '857': 2, '1008': 3, '894': 4}
    assert {d: C.qrels[q185][d] for d in grades} == grades and all(C.qrels[q185].get(d, 0) == 0 for d in ('658', '627', '864', '390'))
    # section 8 (worked problems) runs unchanged on trace, node11 and rel185; it is executed from this file's own text
    _src = Path(__file__).read_text(encoding='utf-8')
    _a = _src.index('\n# ---- 8. Worked problems') + 1                # the section's own header line, at column 0
    _b = _src.index("print(f'\\n(total {time.perf_counter() - T0:.0f} s)')", _a)
    exec(compile(_src[_a:_b], __file__ + ' [section 8]', 'exec'))
    print('\n--from-json: not recomputed from the JSON (stored values or page text only):')
    for x in NOT_RECOMPUTED:
        print('   -', x)
    print(f'\n(total {time.perf_counter() - T0:.0f} s; data/{SLUG}.json not written)')
    chk.done(SLUG)
    sys.exit(0)


# ---- 4. Trained runs -------------------------------------------------------------------------------------
def load_ckpt(scheme, variant, seed, epoch):
    import torch
    name = dsi.run_name(scheme, variant, seed)
    p = dsi.CACHE / 'runs' / f'{name}-ep{epoch}.pt'
    if not p.exists():
        return None
    m = dsi.new_model(scheme, N)
    m.load_state_dict(torch.load(p, map_location='cpu', weights_only=False)['state'])
    m.eval()
    return m


def evaluate(m, scheme, targets, key):
    return dsi.evaluate(m, scheme, targets, key, BEAM)


show('4. The trained runs (no Cranfield query in training)')
res = {}
for scheme in SCHEMES:
    for seed in SEEDS:
        m, name = dsi.load_run(scheme, 'qg', seed)
        assert m is not None, f'{name} is not trained: run dsi.py train {scheme} qg {seed} first'
        targets = dsi.identifiers(scheme, seed)[0]
        info = json.loads(json.dumps(__import__('torch').load(dsi.CACHE / 'runs' / f'{name}.pt', map_location='cpu',
                                                               weights_only=False)['info']))
        ev = evaluate(m, scheme, targets, name)
        met = {q: measure(ev['runs'][q], C.qrels[q]) for q in qids}
        res[(scheme, seed)] = {'met': met, 'indexing': mean(ev['indexing'].values()), 'info': info, 'ev': ev}
        print(f'   {scheme:8s} seed {seed}: ' + '  '.join(f'{k} {mean(met[q][k] for q in qids):.4f}' for k in KEYS)
              + f'  indexing {res[(scheme, seed)]["indexing"]:.4f}  train {info["seconds"] / 60:.0f} min', flush=True)
        del m

summary = {}
for scheme in SCHEMES:
    row = {}
    for k in KEYS:
        row[k] = median_iqr([mean(res[(scheme, s)]['met'][q][k] for q in qids) for s in SEEDS])
    row['indexing'] = median_iqr([res[(scheme, s)]['indexing'] for s in SEEDS])
    summary[scheme] = row
    print(f'   {scheme:8s} median (IQR): ' + '  '.join(f'{k} {v[0]:.3f} ({v[1]:.3f}-{v[2]:.3f})' for k, v in row.items()))
OUT['summary'] = summary
h = lambda x: R.half_up(x, 3)
print('\n   | Ranker | nDCG@10 | Recall@10 | Recall@20 | Success@1 | Success@10 | Indexing accuracy |')
for n in ('BM25', 'dense'):
    print(f'   | {n} | ' + ' | '.join(h(mean(base[n][q][k] for q in qids)) for k in KEYS) + ' | |')
for sc in SCHEMES:
    print(f'   | {sc} | ' + ' | '.join(f'{h(summary[sc][k][0])} ({h(summary[sc][k][1])} to {h(summary[sc][k][2])})'
                                    for k in list(KEYS) + ['indexing']) + ' |')
print('\n   | Design | Seed | nDCG@10 | Success@10 | Indexing accuracy | Final training loss | Minutes |')
for sc in SCHEMES:
    for s in SEEDS:
        r_ = res[(sc, s)]
        print(f'   | {sc} | {s} | {h(mean(r_["met"][q]["ndcg10"] for q in qids))} | '
              f'{h(mean(r_["met"][q]["s10"] for q in qids))} | {h(r_["indexing"])} | '
              f'{R.half_up(r_["info"]["losses"][-1], 2)} | {R.half_up(r_["info"]["seconds"] / 60, 0)} |')
OUT['per_seed'] = {f'{s}-{seed}': {'mean': {k: mean(res[(s, seed)]['met'][q][k] for q in qids) for k in KEYS},
                                   'indexing': res[(s, seed)]['indexing'], 'minutes': res[(s, seed)]['info']['seconds'] / 60,
                                   'losses': res[(s, seed)]['info']['losses']}
                   for s in SCHEMES for seed in SEEDS}

# seed-averaged per-query nDCG@10 against BM25 and dense
tests = {}
for scheme in SCHEMES:
    avg = [mean(res[(scheme, s)]['met'][q]['ndcg10'] for s in SEEDS) for q in qids]
    for bname in ('BM25', 'dense'):
        b = [base[bname][q]['ndcg10'] for q in qids]
        d = [x - y for x, y in zip(avg, b)]
        t = stats.ttest_rel(avg, b)
        wins = sum(x > 0 for x in d)
        losses = sum(x < 0 for x in d)
        tests[(scheme, bname)] = {'diff': mean(d), 't': float(t.statistic), 'p': float(t.pvalue), 'wins': wins,
                                  'losses': losses, 'p_rand': R.randtest(b, avg)}
        print(f'   {scheme} - {bname}: {mean(d):+.4f}, t {t.statistic:.2f}, p {t.pvalue:.4g}, wins {wins} losses {losses}')
avg_nd = {sc: [mean(res[(sc, s)]['met'][q]['ndcg10'] for s in SEEDS) for q in qids] for sc in SCHEMES}
for a_, b_ in (('semantic', 'atomic'), ('semantic', 'naive'), ('atomic', 'naive')):
    if a_ in avg_nd and b_ in avg_nd:
        d = [x - y for x, y in zip(avg_nd[a_], avg_nd[b_])]
        t = stats.ttest_rel(avg_nd[a_], avg_nd[b_])
        tests[(a_, b_)] = {'diff': mean(d), 't': float(t.statistic), 'p': float(t.pvalue),
                           'wins': sum(x > 0 for x in d), 'losses': sum(x < 0 for x in d),
                           'p_rand': R.randtest(avg_nd[b_], avg_nd[a_])}
        print(f'   {a_} - {b_}: {mean(d):+.4f}, t {t.statistic:.2f}, p {t.pvalue:.4g}, wins {tests[(a_, b_)]["wins"]} '
              f'losses {tests[(a_, b_)]["losses"]}, randomization p {tests[(a_, b_)]["p_rand"]:.4g}')
OUT['tests'] = {f'{a}-{b}': v for (a, b), v in tests.items()}
if SEEDS == [0, 1, 2] and SCHEMES == ('atomic', 'naive', 'semantic'):
    for n, row in (('BM25', ('0.368', '0.397', '0.503', '0.324', '0.858')),
                   ('dense', ('0.382', '0.416', '0.530', '0.351', '0.867'))):
        for k, v in zip(KEYS, row):
            chk(mean(base[n][q][k] for q in qids), v, f'{n} {k}')
    shown_s = {'atomic': ['0.118 (0.111 to 0.118)', '0.119 (0.112 to 0.121)', '0.148 (0.146 to 0.157)',
                          '0.169 (0.167 to 0.178)', '0.400 (0.400 to 0.418)'],
               'naive': ['0.087 (0.085 to 0.093)', '0.095 (0.092 to 0.101)', '0.125 (0.124 to 0.131)',
                         '0.129 (0.127 to 0.136)', '0.369 (0.367 to 0.384)'],
               'semantic': ['0.233 (0.226 to 0.234)', '0.269 (0.263 to 0.276)', '0.376 (0.370 to 0.383)',
                            '0.240 (0.229 to 0.247)', '0.653 (0.629 to 0.660)']}
    for sc, cells in shown_s.items():
        for k, cell in zip(KEYS, cells):
            got = f'{h(summary[sc][k][0])} ({h(summary[sc][k][1])} to {h(summary[sc][k][2])})'
            assert got == cell, (sc, k, got, cell)
            chk.text(cell)
    chk(summary['atomic']['indexing'][0], '0.560', 'median indexing, atomic')
    chk(summary['naive']['indexing'][0], '0.556', 'median indexing, naive')
    chk(summary['semantic']['indexing'][0], '0.408', 'median indexing, semantic')
    per_seed = {('atomic', 0): ('0.103', '0.400', '0.558', '4.84', '56'), ('atomic', 1): ('0.118', '0.436', '0.560', '4.90', '55'),
                ('atomic', 2): ('0.119', '0.400', '0.576', '4.82', '41'), ('naive', 0): ('0.082', '0.369', '0.365', '1.88', '63'),
                ('naive', 1): ('0.087', '0.364', '0.556', '1.50', '52'), ('naive', 2): ('0.098', '0.400', '0.648', '1.40', '44'),
                ('semantic', 0): ('0.233', '0.667', '0.391', '0.82', '73'),
                ('semantic', 1): ('0.219', '0.604', '0.408', '0.83', '59'),
                ('semantic', 2): ('0.236', '0.653', '0.471', '0.81', '62')}
    for (sc, s_), vals in per_seed.items():
        r_ = res[(sc, s_)]
        got = (h(mean(r_['met'][q]['ndcg10'] for q in qids)), h(mean(r_['met'][q]['s10'] for q in qids)), h(r_['indexing']),
               R.half_up(r_['info']['losses'][-1], 2), R.half_up(r_['info']['seconds'] / 60, 0))
        assert got == vals, (sc, s_, got, vals)
        chk.text(f'| {sc.capitalize()} | {s_} | ' + ' | '.join(vals) + ' |')
    assert min(mean(res[('semantic', s_)]['met'][q]['ndcg10'] for q in qids) for s_ in SEEDS) > \
        max(mean(res[(sc, s_)]['met'][q]['ndcg10'] for q in qids) for sc in ('atomic', 'naive') for s_ in SEEDS)
    T_ = tests
    chk(T_[('semantic', 'atomic')]['diff'], '0.116', 'semantic - atomic')
    chk(T_[('semantic', 'atomic')]['t'], '9.71', 't')
    assert (T_[('semantic', 'atomic')]['wins'], T_[('semantic', 'atomic')]['losses']) == (157, 34)
    chk(T_[('semantic', 'naive')]['diff'], '0.140', 'semantic - naive')
    chk(T_[('semantic', 'naive')]['t'], '13.32', 't')
    chk(T_[('atomic', 'naive')]['diff'], '0.024', 'atomic - naive')
    chk(T_[('atomic', 'naive')]['t'], '2.80', 't')
    chk(T_[('atomic', 'naive')]['p'], '0.006', 'p')
    assert all(T_[k]['p_rand'] < 0.01 for k in (('semantic', 'atomic'), ('semantic', 'naive'), ('atomic', 'naive')))
    chk(-T_[('semantic', 'BM25')]['diff'], '0.139', 'BM25 - semantic')
    chk(T_[('semantic', 'BM25')]['t'], '-9.03', 't')
    assert (T_[('semantic', 'BM25')]['wins'], T_[('semantic', 'BM25')]['losses']) == (60, 149)
    chk(-T_[('semantic', 'dense')]['diff'], '0.153', 'dense - semantic')
    chk(T_[('semantic', 'dense')]['t'], '-10.49', 't')
    assert 2 * summary['atomic']['ndcg10'][0] < summary['semantic']['ndcg10'][0] * 1.05 and \
        summary['semantic']['ndcg10'][0] > 2.5 * summary['naive']['ndcg10'][0]
    # untested until the runs are retrained (the cached runs were gone when this call was added)
    check_run_claims(T_, {k: mean(res[k]['met'][q]['ndcg10'] for q in qids) for k in res},
                     {k: res[k]['indexing'] for k in res})

# learning curves from the checkpoints of seed 0
curves = {}
for scheme in [x for x in ('atomic', 'semantic') if x in SCHEMES]:
    curve = []
    for ep in (4, 8):
        m = load_ckpt(scheme, 'qg', SEEDS[0], ep)
        if m is None:
            continue
        targets = dsi.identifiers(scheme, SEEDS[0])[0]
        ev = evaluate(m, scheme, targets, dsi.run_name(scheme, 'qg', SEEDS[0]) + f'-ep{ep}')
        met = {q: measure(ev['runs'][q], C.qrels[q]) for q in qids}
        curve.append((ep, mean(met[q]['ndcg10'] for q in qids), mean(ev['indexing'].values())))
        del m
    r0 = res[(scheme, SEEDS[0])]
    curve.append((dsi.CONFIG['epochs'], mean(r0['met'][q]['ndcg10'] for q in qids), r0['indexing']))
    curves[scheme] = curve
    print(f'   curve {scheme}: ' + ', '.join(f'epoch {e}: nDCG@10 {a:.3f}, indexing {b:.3f}' for e, a, b in curve))
OUT['curves'] = curves
if SEEDS[0] == 0 and set(curves) == {'atomic', 'semantic'}:
    shown_c = {'atomic': [('0.038', '0.083'), ('0.084', '0.409'), ('0.103', '0.558')],
               'semantic': [('0.105', '0.037'), ('0.200', '0.226'), ('0.233', '0.391')]}
    for scheme, rows in shown_c.items():
        for (e, a, b), (sa, sb) in zip(curves[scheme], rows):
            chk(a, sa, f'{scheme} nDCG@10 at epoch {e}')
            chk(b, sb, f'{scheme} indexing at epoch {e}')
    la = res[('atomic', 0)]['info']['losses']
    chk(la[0], '7.29', 'atomic loss, first epoch')
    chk(la[-1], '4.84', 'atomic loss, last epoch')
    chk(math.log(1400), '7.24', 'ln 1400')

print(f'\n(total so far {time.perf_counter() - T0:.0f} s)')
if os.environ.get('STAGE') == '4':
    (HERE / 'data').mkdir(exist_ok=True)
    (HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(OUT, indent=1, default=str))
    sys.exit(0)


# ---- 5. Decoding checks on seed 0 ------------------------------------------------------------------------
def free_beam(m, inputs, beam, max_len=8):
    """Unconstrained beam search: every token of the vocabulary may follow; a hypothesis finishes at the end
    token; hypotheses still open after max_len tokens are returned as they are (and are not identifiers)."""
    import torch
    eos = dsi.tokenizer().eos_token_id
    out = []
    for inp in inputs:
        h, msk = dsi.encode_inputs(m, [inp])
        pool = [(0.0, (), False)]
        for _ in range(max_len):
            live = [x for x in pool if not x[2]]
            if not live:
                break
            lp = dsi.next_logprobs(m, h, msk, [0] * len(live), [p for _, p, _ in live])
            new = [x for x in pool if x[2]]
            for r, (sc, p, _) in enumerate(live):
                v, ix = torch.topk(lp[r], beam)
                for val, t in zip(v.tolist(), ix.tolist()):
                    new.append((sc + val, p + (t,), t == eos))
            pool = sorted(new, key=lambda x: (-x[0], x[1]))[:beam]
        out.append(pool)
    return out


show('5. Decoding checks (seed 0): beam against exact search; unconstrained decoding')
dec = {}
for scheme in [x for x in ('naive', 'semantic') if x in SCHEMES]:
    path = ECACHE / f'{dsi.run_name(scheme, "qg", SEEDS[0])}-decoding.json'
    if path.exists():
        dec[scheme] = json.loads(path.read_text())
        continue
    m, _ = dsi.load_run(scheme, 'qg', SEEDS[0])
    targets = dsi.identifiers(scheme, SEEDS[0])[0]
    trie = dsi.Trie(targets)
    qs = [qtext[q] for q in qids]
    beam10 = dsi.beam_search(m, qs, trie, 10)
    same_set = same_top1 = 0
    pops = []
    missed = []
    for q, b in zip(qids, beam10):
        ex, n = dsi.best_first(m, qtext[q], trie, 10)
        pops.append(n)
        same_set += {d for d, _ in b} == {d for d, _ in ex}
        same_top1 += b[0][0] == ex[0][0]
        missed.append(len({d for d, _ in ex} - {d for d, _ in b}))
    valid = {tuple(t) for t in targets.values()}
    free = free_beam(m, qs, 10)
    invalid = sum(1 for pool in free for sc, p, fin in pool if not (fin and p in valid))
    total = sum(len(pool) for pool in free)
    invalid_top1 = sum(1 for pool in free if not (pool[0][2] and pool[0][1] in valid))
    dec[scheme] = {'same_set': same_set, 'same_top1': same_top1, 'pops_median': float(np.median(pops)),
                   'pops_max': int(max(pops)), 'missed_total': int(sum(missed)), 'invalid': invalid, 'total': total,
                   'invalid_top1': invalid_top1}
    path.write_text(json.dumps(dec[scheme]))
    del m
for scheme, v in dec.items():
    print(f'   {scheme}: beam-10 set equals exact top-10 for {v["same_set"]}/225 queries, same top-1 {v["same_top1"]}/225, '
          f'exact identifiers missed by the beam {v["missed_total"]}, best-first expansions median {v["pops_median"]} '
          f'max {v["pops_max"]}; unconstrained: {v["invalid"]}/{v["total"]} outputs not identifiers, '
          f'top-1 not an identifier for {v["invalid_top1"]}/225')
OUT['decoding'] = dec
if set(dec) == {'naive', 'semantic'}:
    expect = {'semantic': {'same_set': 179, 'same_top1': 225, 'missed_total': 68, 'pops_median': 24, 'pops_max': 46,
                           'invalid': 132, 'total': 2250, 'invalid_top1': 2},
              'naive': {'same_set': 132, 'same_top1': 211, 'missed_total': 200, 'pops_median': 24, 'pops_max': 34,
                        'invalid': 11, 'total': 2250, 'invalid_top1': 0}}
    for scheme, e in expect.items():
        for k, v in e.items():
            assert dec[scheme][k] == v, (scheme, k, dec[scheme][k], v)
    for v in ('179', '68', '211', '132', '200', '46', '34', '2,250', '11'):
        chk.text(v)
if os.environ.get('STAGE') == '5':
    sys.exit(0)


# ---- 6. Adding documents ---------------------------------------------------------------------------------
show('6. Adding 100 abstracts to an atomic index of 1,300')
D0, D1 = dsi.split_new()
t_all = dsi.identifiers('atomic', 0)[0]
m0, base_name = dsi.load_run('atomic', 'qg', 0, tag='-d0')
assert m0 is not None, 'run dsi.py train-d0 first'


def forget_eval(m, key):
    ev = evaluate(m, 'atomic', t_all, key)
    met = {q: measure(ev['runs'][q], C.qrels[q]) for q in qids}
    return {'idx_D0': mean(ev['indexing'][d] for d in D0), 'idx_D1': mean(ev['indexing'][d] for d in D1),
            'ndcg10': mean(met[q]['ndcg10'] for q in qids), 'per_query': {q: met[q]['ndcg10'] for q in qids}}


forget = {'before': forget_eval(m0, base_name + '-before')}
state0 = {k: v.clone() for k, v in m0.state_dict().items()}
ex_new = dsi.examples('atomic', 'qg', 0, targets={d: t_all[d] for d in D1})
old_ex = dsi.examples('atomic', 'qg', 0, targets={d: t_all[d] for d in D0})
old_gen = [e for e in old_ex if e[2] == 'gen']
replay = [old_gen[i] for i in sorted(np.random.default_rng(1).choice(len(old_gen), len(ex_new), replace=False).tolist())]
for mode, ex in (('new-only', ex_new), ('replay', ex_new + replay)):
    import torch
    key = f'{base_name}-{mode}'
    path = dsi.CACHE / 'runs' / f'{key}.pt'
    m0.load_state_dict(state0)
    if path.exists():
        m0.load_state_dict(torch.load(path, map_location='cpu', weights_only=False)['state'])
        m0.eval()
    else:
        losses, secs = dsi.fit(m0, ex, 0, dsi.CONFIG['epochs'], dsi.CONFIG['lr'], name=key)
        torch.save({'state': m0.state_dict(), 'info': {'losses': losses, 'seconds': secs}}, path)
    forget[mode] = forget_eval(m0, key)
for k, v in forget.items():
    print(f'   {k:9s}: indexing D0 {v["idx_D0"]:.3f}, D1 {v["idx_D1"]:.3f}, nDCG@10 {v["ndcg10"]:.4f}')
assert len(D0) == 1300 and len(D1) == 100 and len(ex_new) == 600 and len(replay) == 600
for k, (a, b, c_) in {'before': ('0.565', '0.000', '0.092'), 'new-only': ('0.025', '0.190', '0.023'),
                      'replay': ('0.316', '0.400', '0.075')}.items():
    chk(forget[k]['idx_D0'], a, f'{k}: indexing accuracy of the old abstracts')
    chk(forget[k]['idx_D1'], b, f'{k}: indexing accuracy of the new abstracts')
    chk(forget[k]['ndcg10'], c_, f'{k}: nDCG@10')
r_quarter = forget['new-only']['ndcg10'] / forget['before']['ndcg10']
r_half = forget['replay']['idx_D0'] / forget['before']['idx_D0']
print(f'   nDCG ratio after new-only {r_quarter:.3f}; old indexing kept with replay {r_half:.3f}')
assert 0.2 < r_quarter < 0.3 and 0.5 < r_half < 0.6
OUT['forgetting'] = {k: {kk: vv for kk, vv in v.items() if kk != 'per_query'} for k, v in forget.items()}
OUT['forgetting']['examples'] = {'new': len(ex_new), 'replay': len(replay)}
del m0

# ---- 7. Query 185 ----------------------------------------------------------------------------------------
show('7. Query 185')
q185 = '185'
rel185 = {d: g for d, g in C.qrels[q185].items() if g > 0}
print('   query:', qtext[q185], '| relevant:', sorted(rel185, key=int))
print('   semantic identifiers (seed 0) of the relevant abstracts:', {d: sem0_s[d] for d in sorted(rel185, key=int)})
trace = {'relevant': rel185, 'sem_ids': {d: sem0_s[d] for d in rel185}, 'runs': {}}
for name, run in (('BM25', base_runs['BM25'][q185]), ('dense', base_runs['dense'][q185])):
    trace['runs'][name] = run[:10]
for scheme in SCHEMES:
    trace['runs'][scheme] = res[(scheme, SEEDS[0])]['ev']['runs'][q185][:10]
for name, run in trace['runs'].items():
    print(f'   {name:8s}: ' + ' '.join(d + ('*' if d in rel185 else '') for d in run)
          + f'   nDCG@10 {R.ndcg_cran(run, C.qrels[q185], 10):.3f}')
print('   semantic identifiers of the semantic run\'s top 10:', [sem0_s[d] for d in trace['runs']['semantic']])
node11 = [d for d, x in sem0_s.items() if x.startswith('11')]
node30 = [d for d, x in sem0_s.items() if x.startswith('30')]
assert len(node11) == 12 and len(node30) == 4
assert sorted(set(node11) & set(rel185), key=int) == ['285', '856', '857', '859', '894', '1008']
assert sorted(set(node30) & set(rel185), key=int) == ['766', '858'] and sem0_s['15'].startswith('62')
assert all(sem0_s[d].startswith('11') for d in trace['runs']['semantic'])
full_sem = res[('semantic', SEEDS[0])]['ev']['runs'][q185]
where = {d: (full_sem.index(d) + 1 if d in full_sem else None) for d in ('766', '858', '15')}
print('   ranks in the semantic beam of 20 of the abstracts outside node 11:', where)
assert C.bm25(C.queries[q185])[2] == '766' and C.bm25(C.queries[q185])[4] == '858'
trace['outside'] = where
for name, run in trace['runs'].items():
    trace.setdefault('ndcg', {})[name] = R.ndcg_cran(run, C.qrels[q185], 10)
chk(trace['ndcg']['BM25'], '0.807', 'BM25 nDCG@10 for query 185')
for name, shown in (('semantic', '0.586'), ('atomic', '0.256'), ('naive', '0.132')):
    chk(trace['ndcg'][name], shown, f'{name} nDCG@10 for query 185 (seed 0)')
sem_sc = res[('semantic', SEEDS[0])]['ev']['scores'][q185][:10]
shown_p = ['0.341', '0.141', '0.069', '0.064', '0.060', '0.055', '0.048', '0.041', '0.035', '0.031']
assert trace['runs']['semantic'] == ['856', '658', '285', '859', '857', '627', '1008', '894', '864', '390']
for d, x, shown in zip(trace['runs']['semantic'], sem_sc, shown_p):
    chk(math.exp(x), shown, f'probability of {d}')
    chk.text(f'| {d} | {sem0_s[d]} | {shown} |')
grades = {'856': 3, '285': 4, '859': 2, '857': 2, '1008': 3, '894': 4}
assert {d: C.qrels[q185][d] for d in grades} == grades and all(C.qrels[q185].get(d, 0) == 0 for d in ('658', '627', '864', '390'))
OUT['query185'] = trace

# ---- 8. Worked problems ----------------------------------------------------------------------------------
show('8. Worked problems')
# Problem 1: identifiers from a given clustering, k = 3, c = 2, nine documents a..i
tree = {'0': {'00': 'ab', '01': 'cd', '02': 'e'}, '1': {'10': 'fg', '11': 'h'}, '2': 'i'}
ids = {}
for g, sub in tree.items():
    if isinstance(sub, str):
        for j, d in enumerate(sub):
            ids[d] = g + str(j)
    else:
        for gg, leaf in sub.items():
            for j, d in enumerate(leaf):
                ids[d] = gg + str(j)
assert ids == {'a': '000', 'b': '001', 'c': '010', 'd': '011', 'e': '020', 'f': '100', 'g': '101', 'h': '110', 'i': '20'}
prefixes = {s[:L] for s in ids.values() for L in range(1, len(s) + 1)}
nodes = 1 + len(prefixes) + len(ids)          # root, every prefix, one end-token leaf per identifier
assert nodes == 27, nodes
assert 1 + math.ceil(math.log(9 / 2, 3)) == 3
assert sorted(d for d, s in ids.items() if s.startswith('0')) == list('abcde')
chk.text('27')
# Problem 2: beam search and best-first on the two-level trie
P = {(): {'a': Fraction(3, 5), 'b': Fraction(2, 5)}, ('a',): {'a1': Fraction(1, 2), 'a2': Fraction(1, 2)},
     ('b',): {'b1': Fraction(9, 10), 'b2': Fraction(1, 10)}}
full = {(x, y): P[()][x] * P[(x,)][y] for x in 'ab' for y in P[(x,)]}
assert full[('b', 'b1')] == Fraction(9, 25) and full[('a', 'a1')] == Fraction(3, 10)


def toy_beam(B):
    pool = [((), Fraction(1))]
    for _ in range(2):
        cand = [(p + (t,), s * pr) for p, s in pool for t, pr in P[p].items()]
        pool = sorted(cand, key=lambda x: (-x[1], x[0]))[:B]
    return pool


assert [p for p, _ in toy_beam(1)] == [('a', 'a1')]
assert [p for p, _ in toy_beam(2)] == [('b', 'b1'), ('a', 'a1')]
import heapq  # noqa: E402
heap, outp, expanded = [(-Fraction(1), ())], [], 0
while len(outp) < 2:
    s, p = heapq.heappop(heap)
    if len(p) == 2:
        outp.append((p, -s))
        continue
    expanded += 1
    for t, pr in P[p].items():
        heapq.heappush(heap, (s * pr, p + (t,)))
assert [p for p, _ in outp] == [('b', 'b1'), ('a', 'a1')] and expanded == 3
# Problem 4: sum against mean of log-probabilities
A = [Fraction(1, 2), Fraction(1, 2)]
Bq = [Fraction(1, 2), Fraction(3, 4), Fraction(3, 4), Fraction(3, 4)]
pA, pB = math.prod(A), math.prod(Bq)
assert pA == Fraction(1, 4) and pB == Fraction(27, 128)
chk(Fraction(27, 128), '0.211', 'P(B)')
mA = math.log(0.5)
mB = (math.log(0.5) + 3 * math.log(0.75)) / 4
chk(mA, '-0.693', 'mean log A')
chk(mB, '-0.389', 'mean log B')
assert pA > pB and mB > mA

# Best-first search under the mean log-probability is not exact (counterexample after Theorem 2)
P2 = {(): {'a': 0.55, 'b': 0.45}, ('a',): {'</s>': 1.0}, ('b',): {'c': 1.0}, ('b', 'c'): {'d': 1.0},
      ('b', 'c', 'd'): {'</s>': 1.0}}
logp = lambda seq: math.fsum(math.log(P2[seq[:i]][seq[i]]) for i in range(len(seq)))
A2, B2 = ('a', '</s>'), ('b', 'c', 'd', '</s>')
chk(logp(A2) / 2, '-0.299', 'mean log-probability of a</s>')
chk(logp(B2) / 4, '-0.200', 'mean log-probability of bcd</s>')
chk(logp(('a',)), '-0.598', 'ln 0.55')
chk(logp(('b',)), '-0.799', 'ln 0.45')
heap2, out2 = [(0.0, ())], []
while not out2:                     # best-first by the mean, largest first
    sc_, p_ = heapq.heappop(heap2)
    if p_ and p_[-1] == '</s>':
        out2.append(p_)
        continue
    for t_ in P2[p_]:
        q_ = p_ + (t_,)
        heapq.heappush(heap2, (-logp(q_) / len(q_), q_))
assert out2[0] == A2 and logp(B2) / 4 > logp(A2) / 2 and logp(A2) > logp(B2)
chk(Fraction(1, math.comb(6, 3)), '0.05', 'probability of the run ordering')
chk.text('1/20')
assert dsi.QGEN_SEED == 20261122 and dsi.ATOMIC_BASE + 0 == 32128
chk.text('20261122')
chk.text('32,128')

# Problem 5: nDCG@10 of the semantic list for query 185, and the best a list inside node 11 can do
gains = [R.gain_cran(C.qrels[q185].get(d, 0)) for d in trace['runs']['semantic']]
assert gains == [2, 0, 1, 3, 3, 0, 2, 1, 0, 0]
dcg = math.fsum(g / math.log2(i + 1) for i, g in enumerate(gains, 1))
ideal = sorted((R.gain_cran(g) for g in C.qrels[q185].values() if g > 0), reverse=True)
assert ideal == [3, 3, 3, 3, 2, 2, 1, 1, 1]
idcg = math.fsum(g / math.log2(i + 1) for i, g in enumerate(ideal, 1))
chk(dcg, '5.935', 'DCG@10 of the semantic list')
chk(idcg, '10.121', 'ideal DCG@10 for query 185')
chk(dcg / idcg, '0.586', 'nDCG@10')
in11 = sorted((R.gain_cran(C.qrels[q185][d]) for d in set(node11) & set(rel185)), reverse=True)
assert in11 == [3, 3, 2, 2, 1, 1]
best11 = math.fsum(g / math.log2(i + 1) for i, g in enumerate(in11, 1))
chk(best11, '7.497', 'best DCG inside node 11')
chk(best11 / idcg, '0.741', 'best nDCG@10 inside node 11')
chk((best11 - dcg) / idcg, '0.154', 'what the ordering inside node 11 lost')
assert 0.25 < 1 - best11 / idcg < 0.27
chk(3 / math.log2(5), '1.292', 'term rank 4')
chk(3 / math.log2(6), '1.161', 'term rank 5')
chk(2 / math.log2(8), '0.667', 'term rank 7')
chk(1 / math.log2(9), '0.315', 'term rank 8')

print(f'\n(total {time.perf_counter() - T0:.0f} s)')
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(OUT, indent=1, default=str))
chk.done(SLUG)
