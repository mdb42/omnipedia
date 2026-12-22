"""Numbers for /library/dynamic-pruning-with-maxscore-and-wand.

Run from this folder with the repository's virtual environment (the site index needs it) and the
Reuters corpus:

    NLTK_DATA_DIR=<dir with corpora/reuters> ../../../.venv/Scripts/python.exe dynamic-pruning-with-maxscore-and-wand.py

With the system Python add --no-site (everything on Reuters is then computed and checked; the rows of
the site table are skipped). Printed results do not depend on which Python runs it. See the README for
the running time.

What it does
  1. The running example: five Reuters postings lists (palladium, platinum, nickel, bullion,
     krugerrand), their bounds, and the full traces of MaxScore and WAND for k = 2.
  2. Reuters: 30 samples (seeds 0..29) of 50 headline queries; postings scored by MaxScore and WAND
     as a share of exhaustive evaluation, for k = 1, 10, 100, 1000 (median and quartiles over the 30
     samples), by query length, and with the loose bound (k1 + 1) IDF in place of the exact bound.
     The top k is asserted identical to the exhaustive one on every query.
  3. This site's index at commit qp_common.SITE_COMMIT: the same counts on its three query sets.
  4. The worked problems.
  5. Paired comparisons on the stored results (paired t-tests, SciPy): MaxScore against WAND per sample and
     per query on Reuters, the loose bound against the exact one, and per query on this site's three sets.
Every table row printed is required to appear, character for character, on the page.
"""
import random
import sys
import time
from fractions import Fraction as Fr
from math import log

import qp_common as Q
from qp_common import Page, TermList, fmt, half_up, median_iqr, pct

page = Page('dynamic-pruning-with-maxscore-and-wand')
SITE = '--no-site' not in sys.argv
R = Q.reuters_index()
L = R['lists']
N = R['N']
print(f"Reuters: N={N}, M={len(L)}, P={sum(l.n for l in L.values())}, tokens={R['tokens']}, "
      f"avgdl={R['avgdl']:.2f}")
page.chk(str(N), '10788') if False else None
assert (N, len(L), sum(l.n for l in L.values())) == (10788, 29187, 725793)


def th(x):
    return '−∞' if x < 0 else fmt(x)


# =============================================================================================
# 1. The running example
# =============================================================================================
print('\n== 1. Running example ==')
QUERY = ['palladium', 'platinum', 'nickel', 'bullion', 'krugerrand']
ls = [L[t] for t in QUERY]
print('\nThe five lists (docID: contribution)')
for l in ls:
    print(f'  {l.term} (df {l.n}, U {fmt(l.U)}): ' + ', '.join(f'{d}: {fmt(s)}' for d, s in zip(l.docs, l.imps)))
print()
page.row('Term', 'Postings', 'Upper bound $U_t$', 'Reached in story')
for l in ls:
    page.row(f'*{l.term}*', l.n, fmt(l.U), l.docs[l.imps.index(l.U)])
total_post = sum(l.n for l in ls)
ref, s0 = Q.exhaustive(ls, 2)
print('exhaustive:', s0, [(fmt(s), d) for s, d in ref])
page.chk(str(total_post), '53')
page.chk(str(s0['candidates']), '42')

# idf and one contribution worked by hand: palladium in story 1521
df = L['palladium'].n
idf = log(1 + (N - df + 0.5) / (df + 0.5))
ld = R['lengths'][1521]
Kd = Q.K1 * (1 - Q.B_PARAM + Q.B_PARAM * ld / R['avgdl'])
import collections  # noqa: E402
sys.path.insert(0, str(Q.ROOT / 'tools' / 'experiments' / 'indexing'))
import reuters_data as RD  # noqa: E402
fids = sorted(RD.reuters.fileids(), key=lambda f: int(f.split('/')[1]))
tf = collections.Counter(RD.tokens(RD.reuters.raw(fids[1521 - 1])))['palladium']
contrib = idf * tf * (Q.K1 + 1) / (tf + Kd)
print(f'palladium in 1521: df={df}, idf={idf:.4f}, L_d={ld}, avgdl={R["avgdl"]:.2f}, K_d={Kd:.4f}, tf={tf}, '
      f'contribution={contrib:.4f}')
page.chk(f'{idf:.4f}', '7.5815')
page.chk(str(ld), '78')
page.chk(f'{Kd:.4f}', '0.8693')
page.chk(str(tf), '2')
page.chk(f'{contrib:.4f}', '11.6261')
assert int(round(contrib * Q.SCALE)) == L['palladium'].imps[L['palladium'].docs.index(1521)]
page.chk(f"{R['avgdl']:.2f}", '123.31')

# sorted bounds and prefix sums
order = sorted(ls, key=lambda l: (l.U, l.term))
print()
page.row('$i$', 'Term', '$U_t$', 'Prefix sum $P_i$')
acc = 0
for i, l in enumerate(order, 1):
    acc += l.U
    page.row(i, f'*{l.term}*', fmt(l.U), fmt(acc))

# exhaustive scores of the union
print('\nall scores (exhaustive), best first:')
accd = {}
for l in ls:
    for d, s in zip(l.docs, l.imps):
        accd[d] = accd.get(d, 0) + s
best = sorted(accd.items(), key=lambda x: (-x[1], x[0]))
print('  ' + ', '.join(f'{d}: {fmt(s)}' for d, s in best[:8]))
page.chk(fmt(best[0][1]), '31.3290')
page.chk(fmt(best[1][1]), '31.2542')
page.chk(fmt(best[2][1]), '22.5972')
assert [d for d, _ in best[:3]] == [1521, 1467, 8079]

# MaxScore trace
tm = []
got, sm = Q.maxscore(ls, 2, trace=tm)
assert got == ref
print('\nMaxScore trace, k = 2')
SHORT = {'palladium': 'pal', 'platinum': 'pla', 'nickel': 'nic', 'bullion': 'bul', 'krugerrand': 'kru'}
page.row('Story', 'Essential lists', 'Contributions added', 'Outcome', '$\\theta$ after')
for r in tm:
    parts = ' + '.join(f'{SHORT[t]} {fmt(s)}' for t, s in r['parts'])
    if r['complete']:
        out = f'score {fmt(r["score"])}: ' + ('enters' if r['entered'] else 'rejected')
    else:
        out = f'{fmt(r["score"])} + {fmt(r["bound_left"])} ≤ $\\theta$: abandoned'
    page.row(r['d'], len(r['essential']), parts, out, th(r['theta_after']))
print('MaxScore:', sm)
page.chk(str(sm['scored']), '39')
page.chk(str(sm['candidates']), '32')
n_complete = sum(1 for r in tm if r['complete'])
page.chk(str(n_complete), '9')

# WAND trace
tw = []
got, sw = Q.wand(ls, 2, trace=tw)
assert got == ref
print('\nWAND trace, k = 2')


def cur(c):
    return ' '.join('end' if x == Q.INF else str(x) for x in c)


page.row('Step', 'Cursors: pal, pla, nic, bul, kru', 'Pivot', 'Action', '$\\theta$ after')
for n, r in enumerate(tw, 1):
    if r['kind'] == 'score':
        act = 'score: ' + ' + '.join(f'{SHORT[t]} {fmt(s)}' for t, s in r['parts']) + (
            f' = {fmt(r["score"])}' if len(r['parts']) > 1 else '') + (', enters' if r['entered'] else ', rejected')
        page.row(n, cur(r['cursors']), f'{r["pivot"]} ({SHORT[r["pivot_term"]]})', act, th(r['theta_after']))
    else:
        after = 'end' if r['after'] == Q.INF else r['after']
        act = f'move {SHORT[r["moved"]]} from {r["before"]} to {after}'
        page.row(n, cur(r['cursors']), f'{r["pivot"]} ({SHORT[r["pivot_term"]]})', act, th(r['theta_before']))
print('WAND:', sw)
page.chk(str(sw['scored']), '13')
page.chk(str(sw['candidates']), '9')
page.chk(str(len(tw)), '31')
page.chk(str(sum(1 for r in tw if r['kind'] == 'move')), '22')

# =============================================================================================
# 2. Reuters, headline queries
# =============================================================================================
print('\n== 2. Reuters headline queries ==')
SEEDS = range(30)
KS = (1, 10, 100, 1000)


def loose_list(l):
    idf_t = log(1 + (N - l.n + 0.5) / (l.n + 0.5))
    x = TermList(l.term, l.docs, l.imps)
    x.U = int(round((Q.K1 + 1) * idf_t * Q.SCALE))
    assert x.U >= l.U
    return x


METHODS = (('MaxScore', Q.maxscore), ('WAND', Q.wand))
shares = {(name, k): [] for name, _ in METHODS for k in KS}       # per seed, Fraction
cand = {(name, k): [] for name, _ in METHODS for k in KS}
loose = {name: [] for name, _ in METHODS}
bylen = {}                                                        # length band -> totals at k = 10
times = {'exhaustive': 0.0, 'MaxScore': 0.0, 'WAND': 0.0}
perq_p = {(name, k): [] for name, _ in METHODS for k in KS}       # postings scored, per query
perq_c = {(name, k): [] for name, _ in METHODS for k in KS}       # documents touched, per query
nq = terms_total = ex_total = ex_docs = 0
t_start = time.perf_counter()


def band(n):
    return '2 to 5' if n <= 5 else '6 or 7' if n <= 7 else '8 or 9' if n <= 9 else '10 or more'


for seed in SEEDS:
    tot = {(name, k): 0 for name, _ in METHODS for k in KS}
    totc = {(name, k): 0 for name, _ in METHODS for k in KS}
    totl = {name: 0 for name, _ in METHODS}
    ex = exc = 0
    for d0, terms in Q.reuters_queries(seed, 50):
        qls = [L[t] for t in terms]
        t0 = time.perf_counter()
        ref1000, s0 = Q.exhaustive(qls, 1000)
        times['exhaustive'] += time.perf_counter() - t0
        ex += s0['scored']
        exc += s0['candidates']
        nq += 1
        terms_total += len(terms)
        b = bylen.setdefault(band(len(terms)), dict(n=0, ex=0, MaxScore=0, WAND=0))
        b['n'] += 1
        b['ex'] += s0['scored']
        for k in KS:
            for name, fn in METHODS:
                t0 = time.perf_counter()
                got, s = fn(qls, k)
                if k == 10:
                    times[name] += time.perf_counter() - t0
                    b[name] += s['scored']
                assert got == ref1000[:k], (seed, d0, name, k)
                tot[name, k] += s['scored']
                totc[name, k] += s['candidates']
                perq_p[name, k].append(s['scored'])               # per query, for the paired comparisons
                perq_c[name, k].append(s['candidates'])
        lls = [loose_list(l) for l in qls]
        for name, fn in METHODS:
            got, s = fn(lls, 10)
            assert got == ref1000[:10]
            totl[name] += s['scored']
    for key in tot:
        shares[key].append(Fr(tot[key], ex))
        cand[key].append(Fr(totc[key], exc))
    for name in totl:
        loose[name].append(Fr(totl[name], ex))
    ex_total += ex
    ex_docs += exc
    print(f'  seed {seed} done, {time.perf_counter() - t_start:.0f} s', flush=True)
print(f'{nq} queries, {terms_total / nq:.2f} distinct terms per query, exhaustive: {ex_total / nq:.0f} postings and '
      f'{ex_docs / nq:.0f} documents per query; elapsed {time.perf_counter() - t_start:.0f} s')
page.chk(f'{nq:,}', '1,500')
page.chk(f'{terms_total / nq:.1f}', '7.8')
page.chk(half_up(Fr(ex_total, nq)), '11,530')
page.chk(half_up(Fr(ex_docs, nq)), '6,705')


def miq(vals, places=1):
    m, q1, q3 = median_iqr(vals)
    return f'{half_up(m * 100, places)}% [{half_up(q1 * 100, places)}, {half_up(q3 * 100, places)}]'


print('\nPostings scored as a share of exhaustive, median [quartiles] over 30 samples')
page.row('$k$', 'MaxScore', 'WAND')
for k in KS:
    page.row(f'{k:,}', miq(shares['MaxScore', k]), miq(shares['WAND', k]))
print('\nDocuments for which any contribution was added, as a share of the documents exhaustive scores')
page.row('$k$', 'MaxScore', 'WAND')
for k in KS:
    page.row(f'{k:,}', miq(cand['MaxScore', k]), miq(cand['WAND', k]))
print('\nLoose bound (k1 + 1) IDF, k = 10')
page.row('Bound $U_t$', 'MaxScore', 'WAND')
page.row('largest contribution in the list', miq(shares['MaxScore', 10]), miq(shares['WAND', 10]))
page.row('$(k_1 + 1)\\,\\mathrm{IDF}(t)$', miq(loose['MaxScore']), miq(loose['WAND']))
print('\nBy number of distinct query terms, k = 10, all 1,500 queries pooled')
page.row('Distinct terms', 'Queries', 'Postings per query, exhaustive', 'MaxScore', 'WAND')
for name in ('2 to 5', '6 or 7', '8 or 9', '10 or more'):
    b = bylen[name]
    page.row(name, f"{b['n']:,}", half_up(Fr(b['ex'], b['n'])), pct(b['MaxScore'], b['ex']) + '%',
             pct(b['WAND'], b['ex']) + '%')
print('\ntimes at k = 10 on this machine (pure Python), ms per query: ' +
      ', '.join(f'{n} {1000 * t / nq:.1f}' for n, t in times.items()))

# =============================================================================================
# 3. This site's index
# =============================================================================================
if SITE:
    print('\n== 3. This site, commit', Q.SITE_COMMIT, '==')
    S = Q.site_index()
    SL = S['lists']
    Q.site_check(S, 679, 26905, 472168)
    print(f"N={S['N']}, terms={len(SL)}, postings={S['postings']}, queries={len(S['queries'])}")
    page.chk(str(S['N']), '679')
    page.chk(f"{len(SL):,}", '26,905')
    page.chk(f"{S['postings']:,}", '472,168')
    sets = {}
    for name, text, terms in S['queries']:
        qls = [SL[t] for t in terms]
        ref, s0 = Q.exhaustive(qls, 100)
        a = sets.setdefault(name, dict(n=0, terms=0, ex=0, docs=0, ms10=0, w10=0, ms1=0, w1=0))
        a['n'] += 1
        a['terms'] += len(terms)
        a['ex'] += s0['scored']
        a['docs'] += s0['candidates']
        for k, km in ((10, '10'), (1, '1')):
            g1, s1 = Q.maxscore(qls, k)
            g2, s2 = Q.wand(qls, k)
            assert g1 == ref[:k] and g2 == ref[:k], (name, text, k)
            a['ms' + km] += s1['scored']
            a['w' + km] += s2['scored']
            a.setdefault('pq' + km, []).append((s1['scored'], s2['scored'], s0['scored']))
    print()
    page.row('Query set', 'Queries', 'Terms per query', 'Postings per query, exhaustive', 'MaxScore, $k = 10$',
             'WAND, $k = 10$', 'MaxScore, $k = 1$', 'WAND, $k = 1$')
    for name in ('title', 'known-item', 'topical'):
        a = sets[name]
        page.row(name, a['n'], half_up(Fr(a['terms'], a['n']), 1), half_up(Fr(a['ex'], a['n'])),
                 pct(a['ms10'], a['ex']) + '%', pct(a['w10'], a['ex']) + '%', pct(a['ms1'], a['ex']) + '%',
                 pct(a['w1'], a['ex']) + '%')
    tot_docs = sum(a['docs'] for a in sets.values())
    tot_q = sum(a['n'] for a in sets.values())
    print(f'documents matched per query, all sets: {tot_docs / tot_q:.0f} of {S["N"]}')
    page.chk(half_up(Fr(tot_docs, tot_q)), '582')
    page.chk(str(tot_q), '320')
else:
    print('\n(site index skipped: --no-site)')

# =============================================================================================
# 4. Worked problems
# =============================================================================================
print('\n== 4. Worked problems ==')
# Problem 1: three small lists, integer scores, k = 1
A = TermList('a', [2, 5, 9], [3, 1, 2])
Bl = TermList('b', [1, 5, 7, 9], [2, 2, 1, 2])
C = TermList('c', [3, 5, 8], [4, 6, 5])
p1 = [A, Bl, C]
ref, s0 = Q.exhaustive(p1, 1)
t1, t2 = [], []
g1, m1 = Q.maxscore(p1, 1, trace=t1)
g2, w1 = Q.wand(p1, 1, trace=t2)
assert g1 == g2 == ref == [(9, 5)]
print('P1 exhaustive', s0['scored'], 'MaxScore', m1['scored'], [(r['d'], r['score'], r['complete'], r['entered'],
      r['theta_after'], len(r['essential'])) for r in t1])
print('P1 WAND', w1['scored'], [(r['kind'], r['pivot'], r.get('moved'), r.get('score'), r['cursors']) for r in t2])
assert s0['scored'] == 10 and m1['scored'] == 7 and w1['scored'] == 6
assert [(r['d'], r['score'], r['complete']) for r in t1] == [
    (1, 2, True), (2, 3, True), (3, 4, True), (5, 9, True), (8, 5, False)]
assert [(r['kind'], r['pivot']) for r in t2] == [('score', 1), ('score', 2), ('score', 3), ('score', 5),
                                                  ('move', 9)]

# Problem 2: the running example with k = 1 and k = 3
for k in (1, 3):
    ref, _ = Q.exhaustive(ls, k)
    g1, a = Q.maxscore(ls, k)
    g2, b = Q.wand(ls, k)
    assert g1 == g2 == ref
    print(f'P2 k={k}: MaxScore scored {a["scored"]} cand {a["candidates"]}; WAND scored {b["scored"]} '
          f'evaluated {b["candidates"]}; top {[(fmt(s), d) for s, d in ref]}')
ref1, _ = Q.exhaustive(ls, 1)
_, a1 = Q.maxscore(ls, 1)
_, b1 = Q.wand(ls, 1)
ref3, _ = Q.exhaustive(ls, 3)
_, a3 = Q.maxscore(ls, 3)
_, b3 = Q.wand(ls, 3)
page.row('$k$', 'Final $\\theta$', 'MaxScore: postings scored', 'WAND: postings scored')
page.row(1, fmt(ref1[-1][0]), a1['scored'], b1['scored'])
page.row(2, fmt(best[1][1]), sm['scored'], sw['scored'])
page.row(3, fmt(ref3[-1][0]), a3['scored'], b3['scored'])

# Problem 3: a bound that is too small loses a document (the bound must be a bound)
bad = [TermList(l.term, l.docs, l.imps) for l in ls]
for l in bad:
    if l.term == 'platinum':
        l.U = 60000                                   # 6.0000, below the true 11.8369
ex3, _ = Q.exhaustive(ls, 3)
gb, sbad = Q.wand(bad, 3)
print('P3 WAND, k = 3, with platinum bound 6.0:', [(fmt(s), d) for s, d in gb], 'scored', sbad['scored'])
assert gb[:2] == ex3[:2] and gb[2] == (178125, 1792) and ex3[2] == (225972, 8079)
page.chk(str(sbad['scored']), '15')
page.chk(fmt(gb[2][0]), '17.8125')
# a threshold raised by a factor F (Broder et al.'s aggressive setting) is not safe: k = 3, F = 1.5


def wand_factor(lists, k, F):
    """WAND with the pivot test sum U > F * theta (F > 1 is the unsafe setting)."""
    st = Q._stats()
    cu = [Q.Cursor(l, 64, st) for l in lists]
    top = Q.TopK(k)
    while True:
        order = sorted((i for i in range(len(lists)) if cu[i].doc() != Q.INF), key=lambda i: (cu[i].doc(), i))
        acc, p = 0, None
        for idx, i in enumerate(order):
            acc += lists[i].U
            if acc > F * top.theta:
                p = idx
                break
        if p is None:
            break
        pivot = cu[order[p]].doc()
        if cu[order[0]].doc() == pivot:
            score = 0
            for i in order:
                if cu[i].doc() != pivot:
                    break
                score += cu[i].score()
                cu[i].step()
            top.offer(score, pivot)
        else:
            j = p - 1
            while cu[order[j]].doc() == pivot:
                j -= 1
            cu[order[j]].next_geq(pivot)
    return top.result(), st


g, s = wand_factor(ls, 3, Fr(1))
assert g == ex3 and s['scored'] == b3['scored']
g15, s15 = wand_factor(ls, 3, Fr(3, 2))
print('P3 exact top 3:', [(fmt(x), d) for x, d in ex3], '| F = 1.5:', [(fmt(x), d) for x, d in g15],
      'scored', s15['scored'], 'against', b3['scored'])
assert g15 != ex3
page.chk(str(s15['scored']), '15')
page.chk(str(b3['scored']), '19')
assert g15[2] == (178125, 1792) and g15[:2] == ex3[:2]
# Problem 2, k = 1: story 983 (bullion alone, bound equal to the threshold) is not scored
t1w = []
Q.wand(ls, 1, trace=t1w)
assert all(r['pivot'] != 983 for r in t1w if r['kind'] == 'score')
assert any(r['pivot'] == 983 for r in tw if r['kind'] == 'score')
assert L['bullion'].U == 106555

# =============================================================================================
# 5. Paired comparisons (appended): MaxScore against WAND, and the loose bound, on the stored results
# =============================================================================================
from scipy import stats  # noqa: E402

print('\n== 5. Paired comparisons ==')


def ptest(a, b):
    """Paired t-test of a against b (lists of numbers): (p, count a < b, count a > b)."""
    a, b = [float(x) for x in a], [float(x) for x in b]
    return (stats.ttest_rel(a, b).pvalue, sum(x < y for x, y in zip(a, b)), sum(x > y for x, y in zip(a, b)))


def pshow(p):
    return '$p < 0.001$' if p < 0.001 else f'$p = {half_up(Fr(p), 2)}$'


res = {k: ptest(shares['WAND', k], shares['MaxScore', k]) for k in KS}
for k in KS:
    print(f'postings share per sample, k = {k}: WAND < MaxScore in {res[k][1]}, > in {res[k][2]}, paired t p = {res[k][0]:.3g}')
assert res[1][1] == res[10][1] == 30 and res[1][0] < 0.001 and res[10][0] < 0.001
page.need('in every one of the 30 samples (paired t-test over the samples, $p < 0.001$ at both)')
assert res[100][0] < 0.001 and res[1000][0] < 0.001
page.chk(f'in {res[100][2]} of the 30 samples at $k = 100$ and {res[1000][2]} at $k = 1{{,}}000$ ($p < 0.001$ at both)',
         'in 28 of the 30 samples at $k = 100$ and 27 at $k = 1{,}000$ ($p < 0.001$ at both)')
fewer = sum(x < y for x, y in zip(perq_p['WAND', 10], perq_p['MaxScore', 10]))
more = sum(x > y for x, y in zip(perq_p['WAND', 10], perq_p['MaxScore', 10]))
print(f'per query, k = 10: WAND fewer postings on {fewer}, more on {more}, of {len(perq_p["WAND", 10])}')
page.chk(f'on {fewer:,} of the 1,500 queries and more on {more}', 'on 1,066 of the 1,500 queries and more on 431')
touched_more = {k: sum(x > y for x, y in zip(perq_c['WAND', k], perq_c['MaxScore', k])) for k in KS}
print('queries on which WAND touched more stories than MaxScore, by k:', touched_more)
assert all(v == 0 for v in touched_more.values()) and len(perq_c['WAND', 1]) == 1500
page.need('on none of the 1,500 queries at any $k$')
ratios = [lo / ex for lo, ex in zip(loose['WAND'], shares['WAND', 10])]
lw = ptest(loose['WAND'], shares['WAND', 10])
print(f'WAND, loose against exact bound, k = 10: ratio {float(min(ratios)):.4f} to {float(max(ratios)):.4f}, '
      f'loose more in {lw[2]} of 30, p = {lw[0]:.3g}')
assert lw[2] == 30
page.chk(f'between {half_up((min(ratios) - 1) * 100)} and {half_up((max(ratios) - 1) * 100)} percent more postings',
         'between 33 and 47 percent more postings')
page.chk(f'{half_up((min(ratios) - 1) * 100)} to {half_up((max(ratios) - 1) * 100)} percent more postings',
         '33 to 47 percent more postings')
ll = ptest(loose['WAND'], loose['MaxScore'])
print(f'loose bound, WAND against MaxScore: fewer in {ll[1]}, more in {ll[2]}, p = {ll[0]:.3g}')
page.chk(f'fewer postings than MaxScore in {ll[1]} of the 30 samples and more in {ll[2]} (paired t-test, {pshow(ll[0])})',
         'fewer postings than MaxScore in 15 of the 30 samples and more in 15 (paired t-test, $p = 0.68$)')
if SITE:
    sp = {}
    for name in ('title', 'known-item', 'topical'):
        q = sets[name]['pq10']
        sp[name] = ptest([Fr(w, e) for m, w, e in q], [Fr(m, e) for m, w, e in q])
        print(f'site, {name}, k = 10, per-query share WAND against MaxScore: fewer {sp[name][1]}, more {sp[name][2]}, '
              f'p = {sp[name][0]:.3g}')
    page.chk(f'WAND read more on {sp["topical"][2]} of the {sets["topical"]["n"]} topical queries (paired t-test, '
             f'{pshow(sp["topical"][0])})', 'WAND read more on 53 of the 60 topical queries (paired t-test, $p < 0.001$)')
    page.chk(f'title queries ({pshow(sp["title"][0])}) or the known-item queries ({pshow(sp["known-item"][0])})',
             'title queries ($p = 0.37$) or the known-item queries ($p = 0.77$)')
    page.chk(f'({half_up(Fr(sets["title"]["docs"], sets["title"]["n"]))} for the title queries, '
             f'{half_up(Fr(sets["known-item"]["docs"], sets["known-item"]["n"]))} for the known-item queries and '
             f'{half_up(Fr(sets["topical"]["docs"], sets["topical"]["n"]))} for the topical ones)',
             '(398 for the title queries, 621 for the known-item queries and 633 for the topical ones)')

# Cross-page checks (appended; one line of output): Block-Max Indexes quotes this script's medians for the same
# 1,500 queries
xbm = Page('block-max-indexes')
wmed = [half_up(median_iqr(shares['WAND', k])[0] * 100, 1) for k in KS]
xbm.chk(', '.join(wmed[:-1]) + ' and ' + wmed[-1], '2.1, 9.7, 28.8 and 72.8')
xbm.need('the WAND median that [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] '
         'reports for the same $k$ on the same queries (2.1, 9.7, 28.8 and 72.8 percent)')
xbm.need(f"| MaxScore | {miq(shares['MaxScore', 10])} |")
xbm.need(f"| WAND | {miq(shares['WAND', 10])} |")
if SITE:
    xbm.chk(str(S['N']), '679')
    xbm.need('the fixed set of 679 pages that [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore '
             'and WAND]] describes')
Q.cross_done(xbm)

page.done()
