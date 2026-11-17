"""Numbers for /library/block-max-indexes.

Run from this folder with the repository's virtual environment (the site index needs it) and the
Reuters corpus:

    NLTK_DATA_DIR=<dir with corpora/reuters> ../../../.venv/Scripts/python.exe block-max-indexes.py

With the system Python add --no-site. Printed results do not depend on which Python runs it. See the
README for the running time.

What it does
  1. The running example of the unit (five Reuters lists, k = 2) cut into blocks of 4: the block table,
     and the full trace of Block-Max WAND.
  2. Reuters, the 1,500 headline queries of the pruning article (seeds 0..29, 50 each), k = 10: postings
     scored and postings decoded by MaxScore, WAND and Block-Max WAND for block sizes 8 to 128, the cost
     of the block metadata, block maxima rounded up to 8 bits, and k = 1 to 1,000 at blocks of 64.
     The top k is asserted identical to the exhaustive one on every query and every setting.
  3. DocID order: the same lists with the docIDs shuffled (seeds 0..29), on the queries of seed 0.
  4. This site's index at commit qp_common.SITE_COMMIT.
  5. How far block maxima sit below the list maximum, and the data of the figure.
  6. The worked problems, among them the unsafe shortcut (pivoting on block maxima).
Every table row printed is required to appear, character for character, on the page.
"""
import json
import random
import sys
import time
from bisect import bisect_left
from fractions import Fraction as Fr

import qp_common as Q
from qp_common import BlockMeta, Page, TermList, fmt, half_up, median_iqr, pct

page = Page('block-max-indexes')
SITE = '--no-site' not in sys.argv
R = Q.reuters_index()
L = R['lists']
N = R['N']
P_ALL = sum(l.n for l in L.values())
assert (N, len(L), P_ALL) == (10788, 29187, 725793)
SHORT = {'palladium': 'pal', 'platinum': 'pla', 'nickel': 'nic', 'bullion': 'bul', 'krugerrand': 'kru'}


def th(x):
    return '−∞' if x < 0 else fmt(x)


# =============================================================================================
# 1. Running example, blocks of 4
# =============================================================================================
print('== 1. Running example, blocks of 4 ==')
QUERY = ['palladium', 'platinum', 'nickel', 'bullion', 'krugerrand']
ls = [L[t] for t in QUERY]
B0 = 4
metas = [BlockMeta(l, B0) for l in ls]
page.row('List', 'Block', 'docIDs', 'Last docID', 'Block maximum')
for l, mt in zip(ls, metas):
    for j in range(len(mt.last)):
        seg = l.docs[j * B0:(j + 1) * B0]
        page.row(f'*{l.term}*', j + 1, ', '.join(map(str, seg)), mt.last[j], fmt(mt.bmax[j]))
ref, s0 = Q.exhaustive(ls, 2, B0)
_, sw = Q.wand(ls, 2, B0)
_, sm = Q.maxscore(ls, 2, B0)
tb = []
got, sb = Q.block_max_wand(ls, 2, B0, metas, trace=tb)
assert got == ref
print('exhaustive', s0, '\nWAND', sw, '\nMaxScore', sm, '\nBMW', sb)


def cur(c):
    return ' '.join('end' if x == Q.INF else str(x) for x in c)


print('\nBlock-Max WAND trace, k = 2, blocks of 4')
page.row('Step', 'Cursors: pal, pla, nic, bul, kru', 'Pivot', 'Sum of block maxima', 'Action')
for n, r in enumerate(tb, 1):
    if r['kind'] == 'score':
        act = f'score {fmt(r["score"])}' + (', enters' if r['entered'] else ', rejected')
    elif r['kind'] == 'move':
        act = f'move {SHORT[r["moved"]]} to the pivot'
    else:
        tgt = 'the end' if r['target'] == Q.INF else r['target']
        act = f'≤ $\\theta$: move {SHORT[r["moved"]]} to {tgt}'
    page.row(n, cur(r['cursors']), r['pivot'], fmt(r['bsum']), act)
page.row('Method', 'Postings scored', 'Blocks decoded (of 16)', 'Postings decoded (of 53)')
tot_blocks = sum(len(m.last) for m in metas)
assert tot_blocks == 16 and s0['decoded'] == 16
for name, s in (('Exhaustive', s0), ('MaxScore', sm), ('WAND', sw), ('Block-Max WAND', sb)):
    page.row(name, s['scored'], s['decoded'], s['decoded_postings'])
page.chk(str(len(tb)), '30')
assert sum(1 for r in tb if r['kind'] == 'skip') == 11
n_skip = sum(1 for r in tb if r['kind'] == 'skip')
print('steps', len(tb), 'block-skips', n_skip, 'scores', sum(1 for r in tb if r['kind'] == 'score'))

# =============================================================================================
# 2. Reuters
# =============================================================================================
print('\n== 2. Reuters headline queries, k = 10 ==')
BS = (8, 16, 32, 64, 128)
SEEDS = range(30)
meta_cache = {}


def meta(l, B):
    key = (l.term, B)
    if key not in meta_cache:
        meta_cache[key] = BlockMeta(l, B)
    return meta_cache[key]


def quantized(l, B, step):
    """Block maxima rounded up to a multiple of `step` (still upper bounds)."""
    key = (l.term, B, step)
    if key not in meta_cache:
        m = BlockMeta(l, B)
        m.bmax = [-(-x // step) * step for x in m.bmax]
        meta_cache[key] = m
    return meta_cache[key]


GLOBAL_MAX = max(l.U for l in L.values())
STEP = -(-GLOBAL_MAX // 255)                       # 8 bits: 255 steps reach the largest contribution
print(f'largest contribution in the index {fmt(GLOBAL_MAX)}, 8-bit step {fmt(STEP)}')
page.chk(fmt(GLOBAL_MAX), '17.5572')
page.chk(fmt(STEP), '0.0689')

scored = {B: [] for B in BS}                       # BMW postings scored / exhaustive, per seed
dec = {(m, B): [] for m in ('MaxScore', 'WAND', 'BMW') for B in BS}   # postings decoded / exhaustive
scored_q8 = []
wand_scored, ms_scored = [], []
byk = {('BMW', k): [] for k in (1, 100, 1000)}
times = {'WAND': 0.0, 'BMW': 0.0}
nq = 0
t_start = time.perf_counter()
for seed in SEEDS:
    ex = 0
    tot_s = {B: 0 for B in BS}
    tot_d = {key: 0 for key in dec}
    tq = tw = tm = 0
    tk = {key: 0 for key in byk}
    for d0, terms in Q.reuters_queries(seed, 50):
        qls = [L[t] for t in terms]
        ref1000, s0 = Q.exhaustive(qls, 1000)
        ref = ref1000[:10]
        ex += s0['scored']
        nq += 1
        for B in BS:
            t0 = time.perf_counter()
            g, s = Q.block_max_wand(qls, 10, B, [meta(l, B) for l in qls])
            if B == 64:
                times['BMW'] += time.perf_counter() - t0
            assert g == ref
            tot_s[B] += s['scored']
            tot_d['BMW', B] += s['decoded_postings']
        # WAND and MaxScore do not depend on the block size: one run each, with the cursors' resting
        # positions logged, from which the postings decoded follow for every block size
        for name, fn in (('WAND', Q.wand), ('MaxScore', Q.maxscore)):
            logs = {}
            t0 = time.perf_counter()
            g, s = fn(qls, 10, 64, logs=logs)
            if name == 'WAND':
                times['WAND'] += time.perf_counter() - t0
                tw += s['scored']
            else:
                tm += s['scored']
            assert g == ref
            for B in BS:
                dp = sum(Q.decoded_postings(l.n, logs[l.term], B) for l in qls)
                if B == 64:
                    assert dp == s['decoded_postings']
                tot_d[name, B] += dp
        g, s = Q.block_max_wand(qls, 10, 64, [quantized(l, 64, STEP) for l in qls])
        assert g == ref
        tq += s['scored']
        for k in (1, 100, 1000):
            g, s = Q.block_max_wand(qls, k, 64, [meta(l, 64) for l in qls])
            assert g == ref1000[:k]
            tk['BMW', k] += s['scored']
    for B in BS:
        scored[B].append(Fr(tot_s[B], ex))
    for key in dec:
        dec[key].append(Fr(tot_d[key], ex))
    scored_q8.append(Fr(tq, ex))
    wand_scored.append(Fr(tw, ex))
    ms_scored.append(Fr(tm, ex))
    for key in byk:
        byk[key].append(Fr(tk[key], ex))
    print(f'  seed {seed} done, {time.perf_counter() - t_start:.0f} s', flush=True)
print(f'{nq} queries, elapsed {time.perf_counter() - t_start:.0f} s')
assert nq == 1500


def miq(vals, places=1):
    m, q1, q3 = median_iqr(vals)
    return f'{half_up(m * 100, places)}% [{half_up(q1 * 100, places)}, {half_up(q3 * 100, places)}]'


def meta_bits(B, score_bits):
    blocks = sum(-(-l.n // B) for l in L.values())
    return Fr(blocks * (14 + score_bits), P_ALL), blocks


print('\nPostings scored (share of exhaustive), median [quartiles] over 30 samples')
page.row('Method', 'Postings scored')
page.row('MaxScore', miq(ms_scored))
page.row('WAND', miq(wand_scored))
for B in BS:
    page.row(f'Block-Max WAND, blocks of {B}', miq(scored[B]))
page.row('Block-Max WAND, blocks of 64, maxima rounded up to 8 bits', miq(scored_q8))
print('\nPostings decoded (share of all the postings of the query terms)')
page.row('Block size', 'MaxScore', 'WAND', 'Block-Max WAND')
for B in BS:
    page.row(B, miq(dec['MaxScore', B]), miq(dec['WAND', B]), miq(dec['BMW', B]))
print('\nBlock metadata over the whole index (one last docID of 14 bits and one maximum per block)')
page.row('Block size', 'Blocks in the index', 'Bits per posting, 32-bit maxima', 'Bits per posting, 8-bit maxima')
for B in BS:
    b32, blocks = meta_bits(B, 32)
    b8, _ = meta_bits(B, 8)
    page.row(B, f'{blocks:,}', half_up(b32, 2), half_up(b8, 2))
print('\nBy k, blocks of 64')
byk['BMW', 10] = scored[64]
page.row('$k$', 'Block-Max WAND, blocks of 64')
for k in (1, 10, 100, 1000):
    page.row(f'{k:,}', miq(byk['BMW', k]))
print('times at k = 10, blocks of 64, on this machine (pure Python), ms per query: ' +
      ', '.join(f'{n} {1000 * t / nq:.1f}' for n, t in times.items()))

# =============================================================================================
# 3. DocID order
# =============================================================================================
print('\n== 3. DocID order (queries of seed 0) ==')
queries0 = Q.reuters_queries(0, 50)
need = sorted({t for _, terms in queries0 for t in terms})


def run_order(lists_by_term):
    ex = w = b64 = b16 = 0
    for _, terms in queries0:
        qls = [lists_by_term[t] for t in terms]
        ref, s0 = Q.exhaustive(qls, 10)
        ex += s0['scored']
        g, s = Q.wand(qls, 10)
        assert g == ref
        w += s['scored']
        for B in (64, 16):
            g, s = Q.block_max_wand(qls, 10, B)
            assert g == ref
            if B == 64:
                b64 += s['scored']
            else:
                b16 += s['scored']
    return Fr(w, ex), Fr(b64, ex), Fr(b16, ex)


filing = run_order(L)
shuf = []
ids = list(range(1, N + 1))
for seed in range(30):
    perm = ids[:]
    random.Random(seed).shuffle(perm)
    sl = {}
    for t in need:
        pairs = sorted((perm[d - 1], s) for d, s in zip(L[t].docs, L[t].imps))
        sl[t] = TermList(t, [d for d, _ in pairs], [s for _, s in pairs])
    shuf.append(run_order(sl))
page.row('Method', 'Filing order', 'Random order, median [quartiles] of 30')
for i, name in enumerate(('WAND', 'Block-Max WAND, blocks of 64', 'Block-Max WAND, blocks of 16')):
    page.row(name, half_up(filing[i] * 100, 1) + '%', miq([s[i] for s in shuf]))

# =============================================================================================
# 4. This site's index
# =============================================================================================
if SITE:
    print('\n== 4. This site, commit', Q.SITE_COMMIT, '==')
    S = Q.site_index()
    SL = S['lists']
    assert (S['N'], len(SL), S['postings']) == (679, 26905, 472166)
    sets = {}
    for name, text, terms in S['queries']:
        qls = [SL[t] for t in terms]
        ref, s0 = Q.exhaustive(qls, 10)
        a = sets.setdefault(name, dict(n=0, ex=0, wand=0, b64=0, b16=0, b8=0))
        a['n'] += 1
        a['ex'] += s0['scored']
        g, s = Q.wand(qls, 10)
        assert g == ref
        a['wand'] += s['scored']
        for B in (64, 16, 8):
            g, s = Q.block_max_wand(qls, 10, B)
            assert g == ref
            a[f'b{B}'] += s['scored']
    page.row('Query set', 'WAND', 'Block-Max WAND, blocks of 64', 'Blocks of 16', 'Blocks of 8')
    for name in ('title', 'known-item', 'topical'):
        a = sets[name]
        page.row(name, pct(a['wand'], a['ex']) + '%', pct(a['b64'], a['ex']) + '%', pct(a['b16'], a['ex']) + '%',
                 pct(a['b8'], a['ex']) + '%')
else:
    print('\n(site index skipped: --no-site)')

# =============================================================================================
# 5. Block maxima against the list maximum; figure data
# =============================================================================================
print('\n== 5. Block maxima against list maxima ==')
page.row('Block size', 'Lists with two or more blocks', 'Mean of block maximum / list maximum')
for B in BS:
    num = den = cnt = 0
    for l in L.values():
        if l.n > B:
            m = meta(l, B)
            cnt += 1
            for x in m.bmax:
                num += Fr(x, l.U)
                den += 1
    page.row(B, f'{cnt:,}', half_up(num / den, 2))
oil = L['oil']
mo = BlockMeta(oil, 64)
print(f'oil: df {oil.n}, U {fmt(oil.U)}, blocks {len(mo.last)}, block maxima min {fmt(min(mo.bmax))} '
      f'median {fmt(sorted(mo.bmax)[len(mo.bmax) // 2])}; mean contribution {sum(oil.imps) / oil.n / Q.SCALE:.4f}')
page.chk(f'{oil.n:,}', '1,038')
page.chk(str(len(mo.last)), '17')
page.chk(fmt(oil.U, 2), '4.64')
page.chk(fmt(min(mo.bmax), 2), '4.19')
out = Q.ROOT / 'tools' / 'experiments' / 'query-processing' / 'data'
out.mkdir(exist_ok=True)
(out / 'block_max_oil.json').write_text(json.dumps(
    {'term': 'oil', 'block': 64, 'U': oil.U, 'docs': oil.docs, 'imps': oil.imps, 'last': mo.last, 'bmax': mo.bmax},
    separators=(',', ':')) + '\n', encoding='utf-8')

# =============================================================================================
# 6. Worked problems
# =============================================================================================
print('\n== 6. Worked problems ==')


def naive_block_wand(lists, k, block):
    """UNSAFE: WAND with the maximum of each cursor's current block in place of the list maximum."""
    st = Q._stats()
    metas_ = [BlockMeta(l, block) for l in lists]
    cu = [Q.Cursor(l, block, st) for l in lists]
    top = Q.TopK(k)
    while True:
        order = sorted((i for i in range(len(lists)) if cu[i].doc() != Q.INF), key=lambda i: (cu[i].doc(), i))
        acc, p = 0, None
        for idx, i in enumerate(order):
            acc += metas_[i].bmax[cu[i].pos // block]
            if acc > top.theta:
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


# Problem 1: two lists, blocks of 2, k = 1
A = TermList('a', [2, 3, 6, 7], [1, 1, 5, 1])
Bl = TermList('b', [1, 9], [4, 4])
p1 = [A, Bl]
ref, _ = Q.exhaustive(p1, 1, 2)
gn, _ = naive_block_wand(p1, 1, 2)
tb1 = []
gb, sb1 = Q.block_max_wand(p1, 1, 2, trace=tb1)
gw, sw1 = Q.wand(p1, 1, 2)
print('P1 exact', ref, 'naive', gn, 'BMW', gb, [(r['kind'], r['pivot'], r['bsum'], r.get('target'), r['cursors']) for r in tb1],
      'BMW scored', sb1['scored'], 'WAND scored', sw1['scored'])
assert ref == [(5, 6)] and gn == [(4, 1)] and gb == ref and gw == ref
mA, mB = BlockMeta(A, 2), BlockMeta(Bl, 2)
assert (mA.last, mA.bmax, mB.last, mB.bmax) == ([3, 7], [1, 5], [9], [4])
assert [(r['kind'], r['pivot']) for r in tb1] == [('score', 1), ('skip', 2), ('score', 6), ('skip', 9)]

# Problem 2: the running example: the block check at the pivot of step after the two top stories
for r in tb:
    if r['kind'] == 'skip':
        first_skip = r
        break
print('P2 first block skip:', {k: v for k, v in first_skip.items()})
# which blocks: recompute the block of each list up to the pivot
piv = first_skip['pivot']
c = first_skip['cursors']
order = sorted((i for i in range(5) if c[i] != Q.INF), key=lambda i: (c[i], i))
print('   order', [(QUERY[i], c[i]) for i in order])
for i in order:
    if c[i] <= piv:
        j = bisect_left(metas[i].last, piv)
        print('   ', QUERY[i], 'block', j + 1, 'last', metas[i].last[j] if j < len(metas[i].last) else None,
              'max', fmt(metas[i].bmax[j]) if j < len(metas[i].last) else None)

# Problem 3: metadata arithmetic
b32, blocks64 = meta_bits(64, 32)
print('P3: blocks of 64:', blocks64, 'blocks; lists with one block:', sum(1 for l in L.values() if l.n <= 64),
      'of', len(L))
page.chk(f"{sum(1 for l in L.values() if l.n <= 64):,}", '27,584')
long_blocks = sum(-(-l.n // 64) for l in L.values() if l.n > 64)
long_post = sum(l.n for l in L.values() if l.n > 64)
print(f'   lists longer than 64: {sum(1 for l in L.values() if l.n > 64)} lists, {long_post} postings, {long_blocks} blocks, '
      f'{float(Fr(long_blocks * 46, long_post)):.3f} bits per posting at 46 bits a block')
page.chk(f'{long_post:,}', '573,263')
page.chk(f'{long_blocks:,}', '9,862')
page.chk(f'{long_blocks * 46:,}', '453,652')
page.chk(half_up(Fr(long_blocks * 22, long_post), 2), '0.38')
assert sb1['scored'] == 2 and sw1['scored'] == 4
page.chk(half_up(Fr(long_blocks * 46, long_post), 2), '0.79')
page.done()
