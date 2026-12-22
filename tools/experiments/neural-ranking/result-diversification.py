"""Numbers for the library article result-diversification.

1. MMR on a small exact case (four passages, two of them near copies), every step; its properties: lambda = 1
   gives the relevance order, and a change of scale of the relevance scores changes MMR's choices.
2. The coverage objective of Agrawal et al. (2009): the three-document example of their Table 1 (optimal
   sets not nested), submodularity and monotonicity checked on random small instances, the greedy
   algorithm's ratio to the optimum over random instances (seeds 0..29), against the bound 1 - 1/e.
3. xQuAD's diversity term equals the marginal gain of the coverage objective (checked on random cases).
4. alpha-nDCG on a small exact case.
5. This site: a five-passage context for each of the 60 topical queries, from the passages of BM25F's top
   20 pages scored by the cross-encoder: the top five by score, MMR at several lambda (relevance sigma(logit),
   similarity the bi-encoder cosine), and at most one passage per page. Measures: distinct pages, distinct
   pages judged relevant (average grade >= 2), mean cosine between the chosen passages, mean relevance.
6. Worked problems.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe); cross-encoder
scores from xenc.py's cache. Deterministic apart from seeded random instances. NR_DRAFT=1 reports
mismatches with the page instead of failing. Writes data/result-diversification.json.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import itertools  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import random  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from fractions import Fraction as Fr  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import nr_common as nr  # noqa: E402
import xenc  # noqa: E402

SLUG = 'result-diversification'
chk = nr.Checks()
OUT = {}
R = {}
T0 = time.perf_counter()


def show(title):
    print(f'\n== {title} ==', flush=True)


def mmr(cands, rel, sim, lam, k):
    """Greedy MMR: at each step the candidate maximizing lam*rel - (1-lam)*max sim to the chosen ones
    (no penalty for the first); ties go to the earlier candidate. Returns (order, list of step tables)."""
    chosen, steps = [], []
    left = list(cands)
    while left and len(chosen) < k:
        sc = {}
        for d in left:
            pen = max((sim[d][c] for c in chosen), default=0)
            sc[d] = lam * rel[d] - (1 - lam) * pen
        best = max(left, key=lambda d: (sc[d], -left.index(d)))
        steps.append(dict(sc))
        chosen.append(best)
        left.remove(best)
    return chosen, steps


# =========================================================================================================
show('1. MMR on four passages')
# a and b are near copies of each other; c and e are on other aspects.
rel = {'a': Fr(9, 10), 'b': Fr(88, 100), 'c': Fr(7, 10), 'e': Fr(5, 10)}
sim = {'a': {'b': Fr(95, 100), 'c': Fr(3, 10), 'e': Fr(2, 10)},
       'b': {'a': Fr(95, 100), 'c': Fr(3, 10), 'e': Fr(2, 10)},
       'c': {'a': Fr(3, 10), 'b': Fr(3, 10), 'e': Fr(1, 10)},
       'e': {'a': Fr(2, 10), 'b': Fr(2, 10), 'c': Fr(1, 10)}}
for lam in (Fr(1), Fr(7, 10), Fr(1, 2)):
    order, steps = mmr(list(rel), rel, sim, lam, 4)
    R[f'mmr4_{lam}'] = (order, steps)
    print('lambda', lam, 'order', order)
    for i, st in enumerate(steps):
        print('   step', i + 1, {d: str(v) for d, v in st.items()})
# threshold at which b (the near copy) beats c at step 2: lam*0.88 - (1-lam)*0.95 > lam*0.7 - (1-lam)*0.3
# <=> 0.18 lam > 0.65 (1 - lam) <=> lam > 0.65/0.83
R['mmr4_threshold'] = Fr(65, 83)
print('b beats c at step 2 iff lambda >', R['mmr4_threshold'], float(R['mmr4_threshold']))
# scale: double every relevance score (rel in [0, 2]); at lambda 0.7 the choice at step 2 changes?
rel2 = {d: 2 * v for d, v in rel.items()}
o1, _ = mmr(list(rel), rel, sim, Fr(1, 2), 4)
o2, st2 = mmr(list(rel), rel2, sim, Fr(1, 2), 4)
R['mmr4_scaled'] = (o1, o2, st2)
print('lambda 1/2 with rel:', o1, ' with 2*rel:', o2)

# =========================================================================================================
show('2. The coverage objective')


def cover(S, P, V):
    """P(S|q) = sum_c P(c|q) (1 - prod_{d in S} (1 - V(d|c))) in exact arithmetic."""
    tot = Fr(0)
    for c, pc in P.items():
        miss = Fr(1)
        for d in S:
            miss *= 1 - V[d].get(c, Fr(0))
        tot += pc * (1 - miss)
    return tot


P = {'c1': Fr(1, 2), 'c2': Fr(1, 2)}
V = {'d1': {'c1': Fr(8, 10), 'c2': Fr(8, 10)}, 'd2': {'c1': Fr(1), 'c2': Fr(0)}, 'd3': {'c1': Fr(0), 'c2': Fr(1)}}
best1 = max(itertools.combinations(V, 1), key=lambda S: cover(S, P, V))
best2 = max(itertools.combinations(V, 2), key=lambda S: cover(S, P, V))
R['t1_vals'] = {S: cover(S, P, V) for r in (1, 2) for S in itertools.combinations(V, r)}
R['t1_best1'], R['t1_best2'] = best1, best2
print('best single', best1, cover(best1, P, V), '; best pair', best2, cover(best2, P, V))
for S, v in R['t1_vals'].items():
    print('  ', S, v)


def greedy(cands, P, V, k):
    S = []
    for _ in range(k):
        d = max((d for d in cands if d not in S), key=lambda d: (cover(S + [d], P, V), -cands.index(d)))
        S.append(d)
    return S


g = greedy(list(V), P, V, 2)
R['t1_greedy2'] = (g, cover(g, P, V))
print('greedy picks', g, cover(g, P, V))

# random instances: submodularity, monotonicity, and the greedy ratio
ratios = []
violations = 0
n_pairs_checked = 0
n_inst = 0
for seed in range(30):
    rng = random.Random(seed)
    worst = Fr(1)
    for inst in range(20):
        nd, nc, k = 8, 4, 3
        w = [rng.randint(1, 10) for _ in range(nc)]
        Pc = {f'c{i}': Fr(w[i], sum(w)) for i in range(nc)}
        Vd = {f'd{j}': {f'c{i}': Fr(rng.randint(0, 10), 10) for i in range(nc) if rng.random() < 0.5} for j in range(nd)}
        ds = list(Vd)
        # submodularity and monotonicity on random S subset T
        for _ in range(10):
            T = [d for d in ds if rng.random() < 0.5]
            Ss = [d for d in T if rng.random() < 0.5]
            rest = [d for d in ds if d not in T]
            if not rest:
                continue
            x = rng.choice(rest)
            n_pairs_checked += 1
            gs = cover(Ss + [x], Pc, Vd) - cover(Ss, Pc, Vd)
            gt = cover(T + [x], Pc, Vd) - cover(T, Pc, Vd)
            if not (gs >= gt >= 0):
                violations += 1
        opt = max(cover(list(S), Pc, Vd) for S in itertools.combinations(ds, k))
        gr = cover(greedy(ds, Pc, Vd, k), Pc, Vd)
        if opt > 0:
            n_inst += 1
            worst = min(worst, gr / opt)
    ratios.append(worst)
assert violations == 0
R['n_pairs_checked'] = n_pairs_checked
R['n_inst'] = n_inst
print('nested pairs checked', n_pairs_checked)
R['greedy_worst_median'] = float(np.median([float(r) for r in ratios]))
R['greedy_worst_min'] = min(ratios)
R['one_minus_inv_e'] = 1 - 1 / math.e
R['greedy_k3_bound'] = 1 - (1 - Fr(1, 3)) ** 3
print('greedy/optimum, worst of 20 instances per seed: median', R['greedy_worst_median'], 'min', float(min(ratios)),
      '; bound 1-(1-1/k)^k at k=3', float(R['greedy_k3_bound']), '; 1-1/e', R['one_minus_inv_e'])

# =========================================================================================================
show('3. xQuAD term = marginal gain of coverage')
rng = random.Random(1)
for _ in range(200):
    nc = 3
    Pc = {f'c{i}': Fr(rng.randint(1, 5)) for i in range(nc)}
    z = sum(Pc.values())
    Pc = {c: v / z for c, v in Pc.items()}
    Vd = {f'd{j}': {c: Fr(rng.randint(0, 10), 10) for c in Pc} for j in range(5)}
    S = ['d0', 'd1']
    for d in ('d2', 'd3', 'd4'):
        term = sum(Pc[c] * Vd[d][c] * math.prod(1 - Vd[x][c] for x in S) for c in Pc)
        assert term == cover(S + [d], Pc, Vd) - cover(S, Pc, Vd)
print('xQuAD diversity term equals the marginal coverage gain in 600 exact cases')

# =========================================================================================================
show('4. alpha-nDCG')


def alpha_ndcg(ranking, J, alpha, k, ideal=None):
    """Clarke et al. (2008): G[r] = sum_i J(d_r, i) (1 - alpha)^{c_i}, c_i = earlier documents with nugget i;
    discount log2(1 + r); ideal by the greedy ordering (exact here: no ties matter in the examples)."""
    def dcg(rk):
        seen, tot = {}, 0.0
        for r, d in enumerate(rk[:k], 1):
            g = sum((1 - alpha) ** seen.get(i, 0) for i in J.get(d, ()))
            for i in J.get(d, ()):
                seen[i] = seen.get(i, 0) + 1
            tot += float(g) / math.log2(1 + r)
        return tot
    if ideal is None:
        pool, ideal, seen = list(J), [], {}
        while pool:
            d = max(pool, key=lambda d: (sum((1 - alpha) ** seen.get(i, 0) for i in J[d]), -pool.index(d)))
            ideal.append(d)
            pool.remove(d)
            for i in J[d]:
                seen[i] = seen.get(i, 0) + 1
    return dcg(ranking) / dcg(ideal), dcg(ranking), dcg(ideal), ideal


Jn = {'a': {1, 2}, 'b': {1, 2}, 'c': {3, 4}, 'e': set()}
for rk in (['a', 'b', 'c', 'e'], ['a', 'c', 'b', 'e']):
    v = alpha_ndcg(rk, Jn, Fr(1, 2), 3)
    R[f'andcg_{"".join(rk)}'] = v
    print(rk, 'alpha-nDCG@3', v[0], 'DCG', v[1], 'ideal', v[2], v[3])
v0 = alpha_ndcg(['a', 'b', 'c', 'e'], Jn, Fr(0), 3)
R['andcg_alpha0_abce'] = v0
print('alpha 0, a b c e:', v0[0])

# =========================================================================================================
# The greedy ideal is not exact in general (review finding): six documents, alpha 1/2, cutoff 4
Jg = {'d0': {1, 2, 4, 7}, 'd1': {0, 3, 5}, 'd2': {3, 4, 5, 6, 7}, 'd3': {1, 7, 8}, 'd4': {0, 1, 2, 4, 6, 7, 8}, 'd5': {0, 1, 4, 5}}


def dcg_alpha(rk, J, alpha, k):
    seen, tot = {}, 0.0
    gains = []
    for r, d in enumerate(rk[:k], 1):
        g = sum((1 - alpha) ** seen.get(i, 0) for i in J[d])
        gains.append(g)
        for i in J[d]:
            seen[i] = seen.get(i, 0) + 1
        tot += float(g) / math.log2(1 + r)
    return tot, gains


pool, greedy_rk, seen = list(Jg), [], {}
while len(greedy_rk) < 4:
    gains = {d: sum(Fr(1, 2) ** seen.get(i, 0) for i in Jg[d]) for d in pool}
    best = max(gains.values())
    assert sum(1 for v in gains.values() if v == best) == 1, 'greedy tie'
    d = max(pool, key=lambda x: gains[x])
    greedy_rk.append(d); pool.remove(d)
    for i in Jg[d]:
        seen[i] = seen.get(i, 0) + 1
g_dcg = dcg_alpha(greedy_rk, Jg, Fr(1, 2), 4)[0]
o_dcg, o_rk = max((dcg_alpha(list(pm), Jg, Fr(1, 2), 4)[0], pm) for pm in itertools.permutations(Jg, 4))
assert o_dcg > g_dcg + 1e-9
R['greedy_ideal_counter'] = (greedy_rk, g_dcg, list(o_rk), o_dcg)
print('greedy alpha-nDCG ideal', greedy_rk, g_dcg, 'true best', o_rk, o_dcg)

show('5. This site: a five-passage context')
S_ = nr.site()
sv = nr.encode.site_vectors()
pid_row = {p['pid']: i for i, p in enumerate(sv['passages'])}
Vp = sv['vectors'].astype(np.float64)
K = 5
LAMS = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5]
res = {name: {'pages': [], 'relpages': [], 'cos': [], 'rel': [], 'samepage': []} for name in
       [f'mmr{l}' for l in LAMS] + ['cap1']}
examples = {}
LOGITS = []
for q in S_['topical']:
    judged = S_['qrels'].get(q['qid'], {})
    slugs = nr.bm25f(q['query'], 20)
    sc = nr.site_ce(q['query'], slugs)
    cands, relv = [], {}
    for s in slugs:
        for p, z in zip(S_['by_slug'].get(s, []), sc[s]):
            LOGITS.append(z)
            cands.append(p['pid'])
            relv[p['pid']] = float(xenc.sigma(z))
    cands.sort(key=lambda pid: -relv[pid])          # stable: ties keep BM25F page order, then passage order
    owner = {pid: pid.split('#')[0] for pid in cands}
    top = cands[:60]                                  # MMR over the 60 best passages (enough for k = 5)
    X = np.array([Vp[pid_row[pid]] for pid in top])
    G = X @ X.T
    simd = {a: {b: float(G[i, j]) for j, b in enumerate(top) if j != i} for i, a in enumerate(top)}

    def measures(sel):
        pages = {owner[p] for p in sel}
        relp = {s for s in pages if judged.get(s, 0) >= 2}
        cs = [simd[a][b] for a, b in itertools.combinations(sel, 2)]
        same = sum(1 for a, b in itertools.combinations(sel, 2) if owner[a] == owner[b])
        return len(pages), len(relp), (math.fsum(cs) / len(cs) if cs else 0.0), math.fsum(relv[p] for p in sel) / len(sel), same

    for lam in LAMS:
        sel, _ = mmr(top, relv, simd, lam, K)
        for key, v in zip(('pages', 'relpages', 'cos', 'rel', 'samepage'), measures(sel)):
            res[f'mmr{lam}'][key].append(v)
        if lam in (1.0, 0.7):
            examples.setdefault(q['qid'], {})[lam] = [(owner[p], judged.get(owner[p]), relv[p]) for p in sel]
        if lam == 1.0:
            examples[q['qid']]['cos_top5'] = [simd[a][b] for a, b in itertools.combinations(sel, 2)]
    cap, used = [], set()
    for pid in cands:
        if owner[pid] not in used:
            cap.append(pid)
            used.add(owner[pid])
        if len(cap) == K:
            break
    for key, v in zip(('pages', 'relpages', 'cos', 'rel', 'samepage'), measures(cap)):
        res['cap1'][key].append(v)
    examples[q['qid']]['cap'] = [(owner[p], judged.get(owner[p]), relv[p]) for p in cap]
for name, m in res.items():
    for key, v in m.items():
        R[f'site_{name}_{key}'] = nr.fmean(v)
    print(f'{name:7s} pages {nr.fmean(m["pages"]):.2f}  relevant pages {nr.fmean(m["relpages"]):.2f}  '
          f'mean cos {nr.fmean(m["cos"]):.3f}  mean sigma {nr.fmean(m["rel"]):.3f}  same-page pairs {nr.fmean(m["samepage"]):.2f}')
R['logit_min'], R['logit_max'] = min(LOGITS), max(LOGITS)
print('logit range over the candidates', R['logit_min'], R['logit_max'], len(LOGITS))
single = [qid for qid, ex in examples.items() if len({s for s, _, _ in ex[1.0]}) == 1]
R['single_grades'] = sorted({ex_g for qid in single for _, ex_g, _ in examples[qid][1.0]})
R['single_min_sigma'] = min(r for qid in single for _, _, r in examples[qid][1.0])
R['single_max_sigma'] = max(r for qid in single for _, _, r in examples[qid][1.0])
print('single-page queries', single, 'grades', R['single_grades'], 'sigma range', R['single_min_sigma'], R['single_max_sigma'])
EX = 'T22'
ex = examples[EX]
R['ex_top5'] = ex[1.0]
R['ex_mmr07'] = ex[0.7]
R['ex_cap'] = ex['cap']
R['ex_cos_min'], R['ex_cos_max'] = min(ex['cos_top5']), max(ex['cos_top5'])
print(EX, 'top5', [(g, round(r, 4)) for _, g, r in ex[1.0]], 'cos', R['ex_cos_min'], R['ex_cos_max'])
print(EX, 'mmr0.7', [(s == ex[1.0][0][0], g) for s, g, _ in ex[0.7]], 'cap', [g for _, g, _ in ex['cap']])
R['sigma_cost_05'] = R['site_mmr1.0_rel'] - R['site_mmr0.5_rel']
R['site_top5_onepage'] = sum(1 for v in res['mmr1.0']['pages'] if v == 1)
R['site_top5_le2pages'] = sum(1 for v in res['mmr1.0']['pages'] if v <= 2)
print('top-5 contexts drawn from one page:', R['site_top5_onepage'], '; from at most two:', R['site_top5_le2pages'])
for name in ('mmr0.7', 'mmr0.5', 'cap1'):
    t = nr.paired_t(res['mmr1.0']['relpages'], res[name]['relpages'])
    t['p_rand'] = nr.randtest(res['mmr1.0']['relpages'], res[name]['relpages'])
    R[f't_relpages_{name}'] = t
    print(f'relevant pages, {name} - top5: {t["mean"]:+.3f} t {t["t"]:.2f} p {t["p"]:.4f} rand {t["p_rand"]:.4f} W/L/T {t["wins"]}/{t["losses"]}/{t["ties"]}')
OUT['site'] = {k: v for k, v in res.items()}

# =========================================================================================================
show('6. Worked problems')
# Problem 2: lambda = 1/2 with doubled relevance equals lambda' = 2/3 with the original scores
lam_p = Fr(2) * Fr(1, 2) / (Fr(2) * Fr(1, 2) + 1 - Fr(1, 2))
assert lam_p == Fr(2, 3)
o_eq, st_eq = mmr(list(rel), rel, sim, lam_p, 4)
assert o_eq == R['mmr4_scaled'][1]
R['p2_steps_23'] = st_eq
print('Problem 2: lambda 2/3 on the original scores:', o_eq, [{d: str(v) for d, v in s.items()} for s in st_eq])
# Problem 3: IA-Select's weights on the Table 1 example
U = dict(P)
U1 = {c: U[c] * (1 - V['d1'][c]) for c in U}
g2 = sum(U1[c] * V['d2'][c] for c in U1)
g3 = sum(U1[c] * V['d3'][c] for c in U1)
R['p3_U1'], R['p3_g2'], R['p3_g3'] = U1, g2, g3
print('Problem 3: U after d1', U1, 'gains d2', g2, 'd3', g3)
# Problem 5: xQuAD on two sub-queries
Pq = {'q1': Fr(7, 10), 'q2': Fr(3, 10)}
Pd = {'x': {'q1': Fr(9, 10), 'q2': Fr(1, 10)}, 'y': {'q1': Fr(8, 10), 'q2': Fr(2, 10)}, 'z': {'q1': Fr(1, 10), 'q2': Fr(9, 10)}}
rel_q = {'y': Fr(6, 10), 'z': Fr(4, 10)}
div = {d: sum(Pq[c] * Pd[d][c] * (1 - Pd['x'][c]) for c in Pq) for d in ('y', 'z')}
for d in ('y', 'z'):
    assert div[d] == cover(['x', d], Pq, Pd) - cover(['x'], Pq, Pd)
xq = {d: Fr(1, 2) * rel_q[d] + Fr(1, 2) * div[d] for d in ('y', 'z')}
lam_star = (rel_q['y'] - rel_q['z']) / ((rel_q['y'] - rel_q['z']) + (div['z'] - div['y']))
R['p5_div'], R['p5_xq'], R['p5_lam'] = div, xq, lam_star
print('Problem 5: diversity terms', div, 'scores at 1/2', xq, 'z wins for lambda >', lam_star)

print(f'\n{time.perf_counter() - T0:.0f} s')


def jsonable(x):
    if isinstance(x, Fr):
        return float(x)
    if isinstance(x, dict):
        return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, set)):
        return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    return x


OUT['values'] = jsonable(R)
(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / f'{SLUG}.json').write_text(json.dumps(OUT, indent=0), encoding='utf-8')

assert nr.pinned_pool_rankers() == {'baseline': 1200}
o07, st07 = R['mmr4_7/10']
o05, st05 = R['mmr4_1/2']
o1s, o2s, st2s = R['mmr4_scaled']
assert R['mmr4_1'][0] == ['a', 'b', 'c', 'e'] and o07 == ['a', 'c', 'b', 'e'] and o05 == ['a', 'c', 'e', 'b'] and o2s == ['a', 'c', 'b', 'e']
v = R['t1_vals']
assert v[('d1',)] == Fr(4, 5) and v[('d2',)] == Fr(1, 2) and v[('d1', 'd2')] == Fr(9, 10) and v[('d2', 'd3')] == 1
assert R['t1_greedy2'] == (['d1', 'd2'], Fr(9, 10)) and R['t1_best1'] == ('d1',) and R['t1_best2'] == ('d2', 'd3')
assert R['greedy_k3_bound'] == Fr(19, 27) and R['p3_g2'] == R['p3_g3'] == Fr(1, 10)
assert R['p5_div'] == {'y': Fr(11, 100), 'z': Fr(1, 4)} and R['p5_lam'] == Fr(10, 17)
assert R['p5_xq'] == {'y': Fr(71, 200), 'z': Fr(13, 40)}
assert Fr(75, 113) < Fr(65, 83) and abs(float(Fr(75, 113)) - 0.664) < 5e-4
assert R['single_grades'] == [3.0] and R['site_top5_onepage'] == 10 and R['site_top5_le2pages'] == 20
assert [g for _, g, _ in R['ex_top5']] == [3.0] * 5 and len({s for s, _, _ in R['ex_top5']}) == 1
assert [g for _, g, _ in R['ex_cap']][1:4] == [2.0, 2.0, 2.0]
assert all(nr.half_up(r, 3) in ('0.999', '1.000') for _, _, r in R['ex_top5'])
ab_c, ac_b = R['andcg_abce'], R['andcg_acbe']
assert ac_b[0] == 1.0 and ac_b[3] == ['a', 'c', 'b', 'e']
tc, t5, tcap = R['t_relpages_mmr0.7'], R['t_relpages_mmr0.5'], R['t_relpages_cap1']
assert tcap['losses'] == 0 and tcap['p'] < 0.001
x_single = math.fsum(1 / math.log2(r) for r in (3,))
PM = nr.pool_membership(20)
assert PM['pairs'] == 1200 and PM['in_pool_unjudged'] == 1 and PM['judged_outside_pool'] == 0 and PM['pool_size'] == 1200
CHECKS = [
    (R['greedy_ideal_counter'][1], '10.568', ''), (R['greedy_ideal_counter'][3], '10.604', ''),
    (PM['judged'], '1,151', 'pairs judged at c057efe'), (PM['pairs'] - PM['judged'], '49', 'pairs without judgment'),
    (PM['not_in_pool'], '48', 'pairs outside the 13 November pool'), (nr.skim_kappa(), '0.85', 'kappa read from judgment-sets.tsv'),
    (st07[0]['a'], '0.630', ''), (st07[0]['b'], '0.616', ''), (st07[0]['c'], '0.490', ''), (st07[0]['e'], '0.350', ''),
    (st07[1]['b'], '0.331', ''), (st07[1]['c'], '0.400', ''), (st07[1]['e'], '0.290', ''),
    (R['mmr4_threshold'], '0.783', ''),
    (-st05[1]['b'], '0.035', ''), (st05[1]['c'], '0.20', ''), (st05[1]['e'], '0.15', ''),
    (st2s[2]['b'], '0.405', 'doubled run'), (st2s[2]['e'], '0.40', ''),
    (R['p2_steps_23'][2]['b'], '0.27', ''),
    (R['greedy_k3_bound'], '0.704', ''), (R['one_minus_inv_e'], '0.632', ''),
    (R['greedy_worst_median'], '0.977', ''), (R['greedy_worst_min'], '0.911', ''),
    (R['n_inst'], '600', ''), (R['n_pairs_checked'], '5,974', ''),
    (ab_c[1], '3.631', ''), (ac_b[1], '3.762', ''), (ab_c[0], '0.965', ''),
    (1 / math.log2(3), '0.631', ''), (2 / math.log2(3), '1.262', ''), (2 + 2 / math.log2(3) + 1, '4.262', ''),
    (-R['logit_min'], '11.5', ''), (R['logit_max'], '9.1', ''),
    (R['ex_cos_min'], '0.687', ''), (R['ex_cos_max'], '0.852', ''),
    (R['single_min_sigma'], '0.947', ''), (R['single_max_sigma'], '1.000', ''),
    (R['sigma_cost_05'], '0.023', ''),
    (tc['mean'], '0.13', ''), (tc['t'], '1.13', ''), (tc['p'], '0.26', ''), (tc['wins'], '14', ''), (tc['losses'], '7', ''), (tc['ties'], '39', ''),
    (t5['mean'], '0.17', ''), (t5['p'], '0.22', ''),
    (tcap['mean'], '0.90', ''), (tcap['t'], '7.62', ''), (tcap['wins'], '35', ''), (tcap['ties'], '25', ''),
]
for name, row in (('mmr1.0', ('2.92', '2.10', '0.604', '0.953')), ('mmr0.9', ('3.37', '2.22', '0.527', '0.952')),
                  ('mmr0.8', ('3.47', '2.22', '0.502', '0.948')), ('mmr0.7', ('3.55', '2.23', '0.486', '0.944')),
                  ('mmr0.6', ('3.60', '2.27', '0.473', '0.938')), ('mmr0.5', ('3.72', '2.27', '0.459', '0.930')),
                  ('cap1', ('5.00', '3.00', '0.547', '0.911'))):
    for key, s in zip(('pages', 'relpages', 'cos', 'rel'), row):
        CHECKS.append((R[f'site_{name}_{key}'], s, f'{name} {key}'))
assert 1200 - sum(1 for q in S_['topical'] for s in nr.bm25f(q['query'], 20) if s not in S_['qrels'].get(q['qid'], {})) == 1151
unj = sum(1 for q in S_['topical'] for s in nr.bm25f(q['query'], 20) if s not in S_['qrels'].get(q['qid'], {}))
CHECKS.append((unj, '49', 'unjudged candidate pages'))
CHECKS.append((1200, '1,200', ''))
# Fix round: the T22 example as the page names it, and the number of scored query-passage pairs
assert {s for s, _, _ in R['ex_top5']} == {'sleeper-agents'}
assert [s for s, _, _ in R['ex_cap']][1:4] == ['a-small-number-of-samples-can-poison-llms-of-any-size', 'anthropic-research',
                                                'written-principles-and-model-behavior']
assert R['ex_cap'][4][1] < 2
assert len({s for s, _, _ in R['ex_mmr07']}) == 3 and sum(s == 'sleeper-agents' for s, _, _ in R['ex_mmr07']) == 2
assert {s for s, _, _ in R['ex_mmr07']} - {'sleeper-agents'} == {'a-small-number-of-samples-can-poison-llms-of-any-size', 'anthropic-research'}
assert all(g == 2.0 for s, g, _ in R['ex_mmr07'] if s != 'sleeper-agents')
CHECKS.append((len(LOGITS), '23,851', 'query-passage pairs scored'))
for value, shown, what in CHECKS:
    chk(value, shown, what)
chk.done(SLUG)
