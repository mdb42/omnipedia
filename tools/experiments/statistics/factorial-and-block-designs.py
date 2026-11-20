"""Numbers for the library article `factorial-and-block-designs` (Blocking and Factorial Designs),
statistics collection, unit Study Design, Sampling and Causal Inference.

Any Python with NumPy (system Python or the repository environment); about one minute. Reads
data/cranfield-science-table.json (build_cranfield_science_table.py). Run from the repository root:

    python tools/experiments/statistics/factorial-and-block-designs.py [--draft]

The units are the first 224 of the 225 Cranfield queries (224 = 8 x 28, so that blocks, pairs and
the eight cells of the factorial design all have equal sizes); the last query, 225, is left out.

Sections:
1. Blocking for the stemming comparison (Y(1) = AP with stemming, Y(0) = without; p = 1/2):
   exact variances under complete randomization (112 treated) and under blocked randomization with
   8 blocks of 28 formed by sorting on a pre-treatment covariate (TF-IDF AP; number of query terms;
   number of relevant documents; ties broken by query order); the between- and within-block mean
   squares of a_i = 2(Y_i(1) + Y_i(0)) (Theorem 2); a "perverse" blocking (every eighth query in
   TF-IDF order) and 30 random partitions (seeds 61,000,000 + s); a simulation of the blocked
   design (30 seeds 62,000,000 + s, 20,000 assignments): variance and coverage.
2. Matched pairs: 112 pairs of adjacent queries in TF-IDF order (blocks of size two); exact variance,
   expectation of the paired variance estimator and its excess (Theorem 3); simulation (30 seeds
   63,000,000 + s, 20,000 assignments).
3. The 2^3 factorial design (stemming, length normalization, stop list): cell means, factorial
   effects, the exact variance of each estimated effect (Theorem 4), the additive approximation,
   a simulation of complete randomization into 8 cells of 28 (30 seeds 64,000,000 + s, 20,000
   assignments) and of one-factor-at-a-time experiments on thirds of the queries (same seeds).
4. Worked problems in exact arithmetic.
"""
import itertools
import math
import os
import sys
from fractions import Fraction as F
from statistics import NormalDist

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import causaldata as cd  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('factorial-and-block-designs', allow_missing=('--draft' in sys.argv))
Z = NormalDist().inv_cdf(0.975)


def show3(label, values, places, near=None, section=None):
    m, lo, hi = cd.med_iqr(values)
    page.show(label + ' median', m, places, near=near, section=section)
    page.show(label + ' q1', lo, places, near=near, section=section)
    page.show(label + ' q3', hi, places, near=near, section=section)
    return m, lo, hi


sc = cd.science()
n = 224
y1, y0 = (v[:n] for v in cd.stemming(sc))
x = sc['tfidf'][:n]
qterms = sc['qterms'][:n]
nrel = sc['nrel'][:n]
tau = y1 - y0
tau_fp = cd.mean(tau)
p = 0.5
a = y1 / p + y0 / (1 - p)
V_cr, EV_cr = cd.neyman(y1, y0, n // 2)
BL = 'Blocks: the exact gain'
page.show('n', n, 0, near='queries')
page.show('tau_fp 224', tau_fp, 4, near='224')
page.show('V_cr', V_cr, 6, section=BL)


def V_block(blocks):
    v = 0.0
    for b in blocks:
        vb, _ = cd.neyman(y1[b], y0[b], len(b) // 2)
        v += (len(b) / n) ** 2 * vb
    return v


def mean_squares(blocks):
    K = len(blocks)
    means = [cd.mean(a[b]) for b in blocks]
    abar = cd.mean(a)
    msb = math.fsum(len(b) * (mk - abar) ** 2 for b, mk in zip(blocks, means)) / (K - 1)
    msw = math.fsum((len(b) - 1) * cd.var1(a[b]) for b in blocks) / (n - K)
    return msb, msw


def check_theorem2(blocks):
    """V_CR - V_B = p(1-p) / (n^2 (n-1)) [n sum n_k (abar_k - abar)^2 - sum (n - n_k) S_k^2]."""
    abar = cd.mean(a)
    between = math.fsum(len(b) * (cd.mean(a[b]) - abar) ** 2 for b in blocks)
    within = math.fsum((n - len(b)) * cd.var1(a[b]) for b in blocks)
    pred = p * (1 - p) / (n ** 2 * (n - 1)) * (n * between - within)
    assert abs((V_cr - V_block(blocks)) - pred) < 1e-15
    K = len(blocks)
    if len({len(b) for b in blocks}) == 1:
        msb, msw = mean_squares(blocks)
        assert abs(pred - p * (1 - p) * (K - 1) / (n * (n - 1)) * (msb - msw)) < 1e-15
    return pred


def sorted_blocks(key, K):
    order = np.lexsort((np.arange(n), key))          # sort by key, ties by query order
    m = n // K
    return [order[k * m:(k + 1) * m] for k in range(K)]


rows = {}
for name, key in (('tfidf', x), ('qterms', qterms), ('nrel', nrel)):
    blocks = sorted_blocks(key, 8)
    check_theorem2(blocks)
    vb = V_block(blocks)
    msb, msw = mean_squares(blocks)
    rows[name] = (vb, msb, msw)
    page.show(f'V_B {name}', vb, 6, section=BL)
    page.show(f'ratio {name}', V_cr / vb, 3, section=BL)
    page.show(f'MSB {name}', msb, 3, section=BL)
    page.show(f'MSW {name}', msw, 3, section=BL)
    page.show(f'F {name}', msb / msw, 2, section=BL)
# perverse: every eighth query in TF-IDF order
order = np.lexsort((np.arange(n), x))
perverse = [order[k::8] for k in range(8)]
check_theorem2(perverse)
msb, msw = mean_squares(perverse)
page.show('perverse ratio', V_cr / V_block(perverse), 3, section=BL)
page.show('perverse MSB', msb, 3, section=BL)
page.show('perverse MSW', msw, 3, section=BL)
page.show('perverse F', msb / msw, 2, section=BL)
page.show('perverse V_B', V_block(perverse), 6, section=BL)
rand_ratio = []
for s in range(1, 31):
    perm = np.random.default_rng(61_000_000 + s).permutation(n)
    blocks = [perm[k * 28:(k + 1) * 28] for k in range(8)]
    check_theorem2(blocks)
    rand_ratio.append(V_cr / V_block(blocks))
show3('random ratio', rand_ratio, 3, section=BL)
# the a-values: correlation of a with the covariate
page.show('corr a x', cd.cov1(a, x) / math.sqrt(cd.var1(a) * cd.var1(x)), 3, section=BL)
page.show('corr a qterms', cd.cov1(a, qterms) / math.sqrt(cd.var1(a) * cd.var1(qterms)), 3, section=BL)

# simulation of the TF-IDF blocked design
blocks = sorted_blocks(x, 8)
vb_tfidf = rows['tfidf'][0]
sim_var, sim_cov = [], []
for s in range(1, 31):
    r = np.random.default_rng(62_000_000 + s)
    est = np.zeros(20_000)
    vh = np.zeros(20_000)
    for b in blocks:
        Wm = cd.assignments(r, len(b), len(b) // 2, 20_000)
        est += (len(b) / n) * cd.diff_means(Wm, y1[b], y0[b])
        vh += (len(b) / n) ** 2 * cd.neyman_hat(Wm, y1[b], y0[b])
    sim_var.append(float(np.var(est)) / vb_tfidf)
    sim_cov.append(float(np.mean(np.abs(est - tau_fp) <= Z * np.sqrt(vh))))
show3('blocked var ratio', sim_var, 3, section=BL)
show3('blocked coverage', sim_cov, 3, section=BL)
EV_b = 0.0
for b in blocks:
    _, e = cd.neyman(y1[b], y0[b], len(b) // 2)
    EV_b += (len(b) / n) ** 2 * e
page.show('blocked EV/V', EV_b / vb_tfidf, 3, section=BL)

# ------------------------------------------------------------------ 2. matched pairs
PR = 'Pairs: blocks of size two'
pairs = [order[2 * j:2 * j + 2] for j in range(n // 2)]
check_theorem2(pairs)
m = len(pairs)
Vj = [((y1[u] + y0[u]) - (y1[v] + y0[v])) ** 2 / 4 for u, v in pairs]
V_pair = math.fsum(Vj) / m ** 2
assert abs(V_pair - V_block(pairs)) < 1e-15
tau_j = np.array([(tau[u] + tau[v]) / 2 for u, v in pairs])
excess = math.fsum((tau_j - tau_fp) ** 2) / (m * (m - 1))
page.show('pairs', m, 0, section=PR)
page.show('V_pair', V_pair, 6, section=PR)
page.show('pair ratio', V_cr / V_pair, 2, section=PR)
page.show('pair excess', excess, 6, section=PR)
page.show('pair EV/V', (V_pair + excess) / V_pair, 3, section=PR)
msb_p, msw_p = mean_squares(pairs)
page.show('pair MSB', msb_p, 3, section=PR)
page.show('pair MSW', msw_p, 3, section=PR)
sim_pv, sim_pe, sim_pc = [], [], []
U = np.array([u for u, v in pairs])
Vv = np.array([v for u, v in pairs])
for s in range(1, 31):
    r = np.random.default_rng(63_000_000 + s)
    flip = r.random((20_000, m)) < 0.5            # True: the first unit of the pair is treated
    d = np.where(flip, y1[U] - y0[Vv], y1[Vv] - y0[U])
    est = d.mean(axis=1)
    vh = d.var(axis=1, ddof=1) / m
    sim_pv.append(float(np.var(est)) / V_pair)
    sim_pe.append(float(np.mean(vh)) / (V_pair + excess))
    sim_pc.append(float(np.mean(np.abs(est - tau_fp) <= Z * np.sqrt(vh))))
show3('pair var ratio', sim_pv, 3, section=PR)
show3('pair E ratio', sim_pe, 3, section=PR)
show3('pair coverage', sim_pc, 3, section=PR)

# ------------------------------------------------------------------ 3. factorial 2^3
FA = 'Three factors on Cranfield'
keys = [''.join(k) for k in itertools.product('01', repeat=3)]   # stem, norm, stop
Y = np.array([sc['ap'][k][:n] for k in keys])                     # 8 x 224
cellmean = {k: cd.mean(Y[i]) for i, k in enumerate(keys)}
for k in keys:
    page.show(f'cell {k}', cellmean[k], 4, section=FA)
sign = {k: [1 if c == '1' else -1 for c in k] for k in keys}
effects = {
    'stem': [sign[k][0] for k in keys], 'norm': [sign[k][1] for k in keys], 'stop': [sign[k][2] for k in keys],
    'stem:norm': [sign[k][0] * sign[k][1] for k in keys], 'stem:stop': [sign[k][0] * sign[k][2] for k in keys],
    'norm:stop': [sign[k][1] * sign[k][2] for k in keys],
    'stem:norm:stop': [sign[k][0] * sign[k][1] * sign[k][2] for k in keys],
}
G = {e: np.array(g, dtype=float) for e, g in effects.items()}
for e1, e2 in itertools.combinations(list(G) + ['mean'], 2):
    g1 = G.get(e1, np.ones(8))
    g2 = G.get(e2, np.ones(8))
    assert g1 @ g2 == 0
r_ = n // 8
S2 = [cd.var1(Y[i]) for i in range(8)]
Sbar2 = math.fsum(S2) / 8
truth, Vfac = {}, {}
for e, g in G.items():
    unit = (g @ Y) / 4                      # 2^{-(K-1)} g' Y_i
    truth[e] = cd.mean(unit)
    Vfac[e] = math.fsum(S2) / (16 * r_) - cd.var1(unit) / n
    page.show(f'effect {e}', truth[e], 4, section=FA)
    page.show(f'sd {e}', math.sqrt(Vfac[e]), 4, section=FA)
    page.show(f'unit sd {e}', math.sqrt(cd.var1(unit)), 3, section=FA)
page.show('additive sd', math.sqrt(4 * Sbar2 / n), 4, section=FA)
# the stemming effect in the running comparison (norm and stop at their high levels) on 224 queries
page.show('stem at 11', cd.mean(Y[keys.index('111')] - Y[keys.index('011')]), 4, section=FA)
sim_fv = {e: [] for e in G}
ofat_ratio = []
for s in range(1, 31):
    r = np.random.default_rng(64_000_000 + s)
    reps = 20_000
    perm = np.argsort(r.random((reps, n)), axis=1)
    cell = np.empty((reps, n), dtype=np.int64)
    rows_idx = np.arange(reps)[:, None]
    cell[rows_idx, perm] = np.repeat(np.arange(8), r_)[None, :]
    means = np.stack([(np.where(cell == i, Y[i][None, :], 0.0).sum(axis=1) / r_) for i in range(8)], axis=1)
    for e, g in G.items():
        est = means @ g / 4
        sim_fv[e].append(float(np.var(est)) / Vfac[e])
    # one factor at a time: queries split at random into thirds (75, 75, 74); in the first third,
    # stemming varied with norm and stop at their high levels, half stemmed
    third = perm[:, :75]
    Wt = np.zeros((reps, 75))
    Wt[:, :37] = 1
    Wt = r.permuted(Wt, axis=1)
    est_ofat = (Wt * Y[keys.index('111')][third]).sum(1) / 37 - ((1 - Wt) * Y[keys.index('011')][third]).sum(1) / 38
    ofat_ratio.append(float(np.var(est_ofat)) / Vfac['stem'])
show3('fac var ratio stem', sim_fv['stem'], 3, section=FA)
meds = [cd.med_iqr(sim_fv[e])[0] for e in G]
page.show('fac var ratio lowest median', min(meds), 3, section=FA)
page.show('fac var ratio highest median', max(meds), 3, section=FA)
show3('ofat ratio', ofat_ratio, 2, section=FA)
# exact, by Theorem 4: complete randomization into groups of 37, 38 and 149 (unused)
Y111, Y011 = Y[keys.index('111')], Y[keys.index('011')]
V_ofat = cd.var1(Y111) / 37 + cd.var1(Y011) / 38 - cd.var1(Y111 - Y011) / n
page.show('ofat V exact', V_ofat, 7, section=FA)
page.show('fac V stem', Vfac['stem'], 8, section=FA)
page.show('ofat ratio exact', V_ofat / Vfac['stem'], 3, section=FA)

# ------------------------------------------------------------------ 4. worked problems
WP = 'Worked problems'
Y1 = [F(7), F(5), F(4), F(2)]
Y0 = [F(3), F(4), F(1), F(2)]


def fvar(v):
    mu = sum(v) / len(v)
    return sum((t - mu) ** 2 for t in v) / (len(v) - 1)


def V_pairs(pr):
    return sum(((Y1[u] + Y0[u]) - (Y1[v] + Y0[v])) ** 2 / 4 for u, v in pr) / len(pr) ** 2


Vcr4 = fvar(Y1) / 2 + fvar(Y0) / 2 - fvar([s - t for s, t in zip(Y1, Y0)]) / 4
assert Vcr4 == F(13, 6)
good = [(0, 1), (2, 3)]
bad = [(0, 3), (1, 2)]
a4 = [2 * (s + t) for s, t in zip(Y1, Y0)]
for name, pr in (('good', good), ('bad', bad)):
    vb = V_pairs(pr)
    means = [(a4[u] + a4[v]) / 2 for u, v in pr]
    abar = sum(a4) / 4
    msb = sum(2 * (mk - abar) ** 2 for mk in means) / 1
    msw = sum(fvar([a4[u], a4[v]]) for u, v in pr) / 2
    assert Vcr4 - vb == F(1, 4) * 1 / (4 * 3) * (msb - msw)
    page.text(f'wp {name} V', str(vb), section=WP)
    page.text(f'wp {name} MSB', str(msb), section=WP)
    page.text(f'wp {name} MSW', str(msw), section=WP)
    page.text(f'wp {name} diff', str(Vcr4 - vb), section=WP)
# paired variance estimator on the good pairing, by enumeration
vhs = []
for f1, f2 in itertools.product((0, 1), repeat=2):
    d = []
    for (u, v), f in zip(good, (f1, f2)):
        d.append(Y1[u] - Y0[v] if f == 0 else Y1[v] - Y0[u])
    mu = sum(d) / 2
    vhs.append(sum((t - mu) ** 2 for t in d) / (2 * 1))
EVp = sum(vhs) / 4
tj = [((Y1[u] - Y0[u]) + (Y1[v] - Y0[v])) / 2 for u, v in good]
assert EVp - V_pairs(good) == sum((t - 2) ** 2 for t in tj) / (2 * 1)
page.text('wp EVp', str(EVp), section=WP)
page.text('wp vhs', ', '.join(str(v) for v in vhs), section=WP)
# a 2^2 factorial with 8 units, 2 per cell, additive: Y_i(z1, z2) = b_i + 3 z1 + 1 z2 (z = +-1)
b = [F(v) for v in (1, 2, 4, 5, 7, 8, 10, 13)]
cells = list(itertools.product((-1, 1), repeat=2))
Ypo = {z: [bi + 3 * z[0] + z[1] for bi in b] for z in cells}
g1 = {z: z[0] for z in cells}
vals = []
units = list(range(8))
count = 0
for c1 in itertools.combinations(units, 2):
    rest1 = [u for u in units if u not in c1]
    for c2 in itertools.combinations(rest1, 2):
        rest2 = [u for u in rest1 if u not in c2]
        for c3 in itertools.combinations(rest2, 2):
            c4 = tuple(u for u in rest2 if u not in c3)
            assign = dict(zip(cells, (c1, c2, c3, c4)))
            mz = {z: sum(Ypo[z][u] for u in assign[z]) / 2 for z in cells}
            vals.append(sum(g1[z] * mz[z] for z in cells) / 2)
            count += 1
assert count == 2520
Ee = sum(vals) / count
Ve = sum((v - Ee) ** 2 for v in vals) / count
S2b = fvar(b)
assert Ee == 6 and Ve == 4 * S2b / 8
page.text('wp fac count', '2,520', section=WP)
page.text('wp fac S2', str(S2b), section=WP)
page.text('wp fac V', str(Ve), section=WP)
# a two-arm experiment on factor 1 alone with the same 8 units (4 and 4) has the same variance
assert fvar(b) / 4 + fvar(b) / 4 == Ve
page.done()
