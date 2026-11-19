"""Numbers for the library article closed-testing (Multiple Testing unit).

System Python (NumPy, SciPy for t tails; pandas through ../applied-statistics/statdata.py). About 2 to 4 minutes.

Part 1  the closure computed by brute force over all intersections, checked against its shortcuts on random
        p-values (seed 1; m = 2..7, 400 vectors each, ties included): Bonferroni local tests give Holm's
        procedure; Simes local tests give the shortcut of the article (Hommel's procedure), and Hochberg's
        procedure never rejects more; fixed-sequence local tests give the fixed-sequence procedure.
Part 2  the course's four age groups (worked sample of one-way-anova, pooled t tests, 36 df): Holm, Shaffer,
        closure over the partition hypotheses with Bonferroni local tests (Bergmann and Hommel), fixed sequence.
        The sets S(k) of possible numbers of true pairwise hypotheses, k = 2..8, by enumeration of partitions.
Part 3  six NHANES age groups (18-29, 30-39, 40-49, 50-59, 60-69, 70 and over), 15 adults each (seed 1),
        Welch t tests for the 15 pairs: Holm, Shaffer, partition closure; the simultaneous upper bound on the
        number of true nulls among the unadjusted discoveries (Goeman and Solari).
Part 4  simulations from the NHANES adults (30 seeds x 1,000 samples, 15 per group, Welch tests):
        (a) partial null: three groups from ages 18-29 and three from 60-69 (seeds 600 + s): FWER and power;
        (b) the six real age groups (seeds 700 + s): share of the 15 differences detected.
Part 5  Benjamini and Hochberg's (1995) fifteen p-values: Holm, Hochberg, Hommel.
Also: Proposition 1 (Shaffer inside the partition closure) asserted in every simulated sample; Proposition 2's
limit 2 alpha - E[g(s_W)^2] for Fisher's LSD with four groups of 10, by numerical integration (SciPy).

Run from the repository root: python tools/experiments/statistics/closed-testing.py
"""
import itertools
import json
import math
import sys
import time
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.stats import t as tdist

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
import statdata as sd  # noqa: E402
from pagecheck import Page  # noqa: E402

T0 = time.time()
SLUG = 'closed-testing'
page = Page(SLUG, allow_missing='--draft' in sys.argv)
ALPHA = 0.05
OUT = {}
SEEDS = range(30)


def show(label, value, places, **kw):
    page.show(label, value, places, **kw)


def ctx(label, snippet):
    """An exact snippet of the article, built from computed values, that ties numbers to their place."""
    page.count += 1
    print(f'  {label}: {snippet}')
    if page.body is not None and snippet not in page.body:
        page.missing.append((label, snippet, 'snippet not on the page'))


# ---------------------------------------------------------------- local tests and the closure by brute force

def bonf_local(ps):
    return min(ps) <= ALPHA / len(ps)


def simes_local(ps):
    s = sorted(ps)
    n = len(s)
    return any(s[i] <= (i + 1) * ALPHA / n for i in range(n))


def closure(p, local):
    """Reject H_i iff every subset containing i is rejected by its local test (brute force)."""
    m = len(p)
    rejected_local = {}
    for r in range(1, m + 1):
        for I in itertools.combinations(range(m), r):
            rejected_local[I] = local([p[i] for i in I])
    return [all(rej for I, rej in rejected_local.items() if i in I) for i in range(m)]


def holm(p):
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    out = [False] * m
    for r, i in enumerate(order, 1):
        if p[i] <= ALPHA / (m - r + 1):
            out[i] = True
        else:
            break
    return out


def hochberg(p):
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    k = 0
    for r, i in enumerate(order, 1):
        if p[i] <= ALPHA / (m - r + 1):
            k = r
    out = [False] * m
    for i in order[:k]:
        out[i] = True
    return out


def shortcut(p, local):
    """The article's shortcut for a symmetric, monotone local test: H_i is rejected iff for every size j the
    set {i} plus the j - 1 largest other p-values is rejected."""
    m = len(p)
    out = []
    for i in range(m):
        others = sorted((p[k] for k in range(m) if k != i), reverse=True)
        out.append(all(local([p[i]] + others[:j - 1]) for j in range(1, m + 1)))
    return out


def fixed_sequence(p):
    out = [False] * len(p)
    for i in range(len(p)):
        if p[i] <= ALPHA:
            out[i] = True
        else:
            break
    return out


print('=== Part 1: closure by brute force against the shortcuts ===')
rng = np.random.default_rng(1)
checked = 0
hoch_strict = 0
for m in range(2, 8):
    for _ in range(400):
        # a mix of small and large p-values, rounded to create ties
        p = list(np.round(np.where(rng.random(m) < 0.5, rng.random(m) * 0.06, rng.random(m)), 3))
        assert closure(p, bonf_local) == holm(p)
        cs = closure(p, simes_local)
        assert cs == shortcut(p, simes_local)
        hb = hochberg(p)
        assert all(c or not h for c, h in zip(cs, hb))
        hoch_strict += sum(cs) > sum(hb)
        # fixed sequence: H_I tested by its first hypothesis in the order 0, 1, ..., m - 1
        fs = []
        for i in range(m):
            ok = True
            for r in range(1, m + 1):
                for I in itertools.combinations(range(m), r):
                    if i in I and not (p[min(I)] <= ALPHA):
                        ok = False
            fs.append(ok)
        assert fs == fixed_sequence(p)
        checked += 1
print('vectors checked', checked, 'Hommel rejected more than Hochberg in', hoch_strict)
OUT['part1'] = dict(checked=checked, hommel_more=hoch_strict)


# ---------------------------------------------------------------- pairwise families: partitions

def set_partitions(items):
    if not items:
        yield []
        return
    first, rest = items[0], items[1:]
    for part in set_partitions(rest):
        for k in range(len(part)):
            yield part[:k] + [[first] + part[k]] + part[k + 1:]
        yield [[first]] + part


def possible_true_counts(k):
    return sorted({sum(len(b) * (len(b) - 1) // 2 for b in part) for part in set_partitions(list(range(k)))})


S_k = {k: possible_true_counts(k) for k in range(2, 9)}
for k, s in S_k.items():
    print('S(%d) =' % k, s)
assert S_k[4] == [0, 1, 2, 3, 6]
assert S_k[3] == [0, 1, 3]


def recursion(k, memo={0: {0}, 1: {0}}):
    if k not in memo:
        memo[k] = {j * (j - 1) // 2 + x for j in range(1, k + 1) for x in recursion(k - j)}
    return memo[k]


for k in range(2, 9):
    assert sorted(recursion(k)) == S_k[k]
print('S(5) as set', S_k[5], 'S(6)', S_k[6])


def shaffer_t(k):
    m = k * (k - 1) // 2
    return [max(s for s in S_k[k] if s <= m - i + 1) for i in range(1, m + 1)]


def shaffer(p, k):
    t = shaffer_t(k)
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    out = [False] * m
    for r, i in enumerate(order, 1):
        if p[i] <= ALPHA / t[r - 1]:
            out[i] = True
        else:
            break
    return out


def partition_masks(k):
    pairs = [(i, j) for i in range(k) for j in range(i + 1, k)]
    masks = []
    for part in set_partitions(list(range(k))):
        block = {}
        for b, bl in enumerate(part):
            for x in bl:
                block[x] = b
        mk = np.array([block[i] == block[j] for i, j in pairs])
        if mk.any():
            masks.append(mk)
    return pairs, np.array(masks)


def partition_closure(P, masks):
    """P: reps x m. Local test of a partition hypothesis: Bonferroni over the pairs it makes equal.
    H_ij is rejected iff every partition hypothesis in which i and j share a block is rejected."""
    P = np.atleast_2d(P)
    sizes = masks.sum(axis=1)
    big = np.where(masks[None, :, :], P[:, None, :], np.inf)
    local = big.min(axis=2) <= ALPHA / sizes[None, :]           # reps x partitions
    # retained: some unrejected partition contains the pair
    retained = ((~local)[:, :, None] & masks[None, :, :]).any(axis=1)
    return ~retained, local


print('shaffer t for k = 4:', shaffer_t(4), 'k = 6:', shaffer_t(6))
assert shaffer_t(4) == [6, 3, 3, 3, 2, 1]

# ======================================================================== Part 2: the four age groups
print('\n=== Part 2: four age groups ===')
W = json.load(open(HERE.parent / 'applied-statistics' / 'data' / 'one-way-anova.json', encoding='utf-8'))
S = [np.array(x) for x in W['worked']]
sw2 = math.fsum(float(((g - g.mean()) ** 2).sum()) for g in S) / 36
se = math.sqrt(sw2 * 0.2)
pairs4, masks4 = partition_masks(4)
p4 = [2 * (1 - sd.t_cdf(abs((S[i].mean() - S[j].mean()) / se), 36)) for i, j in pairs4]
for (i, j), pv in zip(pairs4, p4):
    print('pair', i, j, round(pv, 4))
print('partitions with a shared block', len(masks4))
assert len(masks4) == 14
h4, s4 = holm(p4), shaffer(p4, 4)
c4, local4 = partition_closure(np.array(p4), masks4)
print('Holm', sum(h4), 'Shaffer', sum(s4), 'partition closure', int(c4.sum()))
assert (sum(h4), sum(s4), int(c4.sum())) == (2, 3, 3)
p_old_mid = p4[pairs4.index((2, 3))]
show('p 60+ vs 45-59', p_old_mid, 4, near='45–59')
show('Shaffer threshold', ALPHA / 3, 4, near='Shaffer')
show('Holm threshold rank 3', ALPHA / 4, 4, near='Holm')
# the partitions in which groups 3 and 4 (45-59 and 60+) share a block, with their local tests
for mk, lc in zip(masks4, local4[0]):
    if mk[pairs4.index((2, 3))]:
        mins = min(pv for pv, b in zip(p4, mk) if b)
        print('  partition pairs', [pairs4[q] for q in range(6) if mk[q]], 'min p', round(mins, 4),
              'level', ALPHA / mk.sum(), 'rejected', bool(lc))
# fixed sequence by age gap from the oldest group: 60+ vs 18-29, vs 30-44, vs 45-59, then 45-59 vs 18-29, ...
seq = [(0, 3), (1, 3), (2, 3), (0, 2), (1, 2), (0, 1)]
fs = fixed_sequence([p4[pairs4.index(q)] for q in seq])
print('fixed sequence rejects', sum(fs))
assert sum(fs) == 3
OUT['four'] = dict(p=p4)

# ======================================================================== Part 3: six NHANES age groups
print('\n=== Part 3: six NHANES age groups, 15 each ===')
sbp, age = sd.nhanes_sbp()
BANDS = [(18, 29), (30, 39), (40, 49), (50, 59), (60, 69), (70, 200)]
BNAMES = ['18–29', '30–39', '40–49', '50–59', '60–69', '70+']
pops = [sbp[(age >= lo) & (age <= hi)] for lo, hi in BANDS]
for nm, pp in zip(BNAMES, pops):
    print(nm, len(pp), round(pp.mean(), 2), round(pp.std(), 2))
    show('pop mean ' + nm, pp.mean(), 2, near=[nm, '70 and over'])
pairs6, masks6 = partition_masks(6)
print('partition hypotheses for six groups', len(masks6))
assert len(masks6) == 202
NPER = 15


def welch_p(x, y):
    mx, my = x.mean(axis=-1), y.mean(axis=-1)
    vx, vy = x.var(axis=-1, ddof=1) / x.shape[-1], y.var(axis=-1, ddof=1) / y.shape[-1]
    t = (mx - my) / np.sqrt(vx + vy)
    df = (vx + vy) ** 2 / (vx ** 2 / (x.shape[-1] - 1) + vy ** 2 / (y.shape[-1] - 1))
    return 2 * tdist.sf(np.abs(t), df)


g = np.random.default_rng(1)
G = [pp[g.choice(len(pp), NPER, replace=False)] for pp in pops]
for nm, x in zip(BNAMES, G):
    print('  sample', nm, round(x.mean(), 2), round(x.std(ddof=1), 2))
    show('sample mean ' + nm, x.mean(), 1, near=[nm, "the samples'"])
p6 = [float(welch_p(G[i], G[j])) for i, j in pairs6]
order6 = sorted(range(15), key=lambda q: p6[q])
for q in order6:
    print('  ', BNAMES[pairs6[q][0]], 'vs', BNAMES[pairs6[q][1]], round(p6[q], 4))
h6, s6 = holm(p6), shaffer(p6, 6)
c6, local6 = partition_closure(np.array(p6), masks6)
c6 = c6[0]
unadj6 = [x <= ALPHA for x in p6]
print('unadjusted', sum(unadj6), 'Holm', sum(h6), 'Shaffer', sum(s6), 'partition closure', int(c6.sum()))
print('shaffer t for k = 6', shaffer_t(6))
# Goeman-Solari: simultaneous upper bound on true nulls among a chosen set R
accepted = [mk for mk, lc in zip(masks6, local6[0]) if not lc]


def t_bound(R):
    Rm = np.zeros(15, bool)
    Rm[list(R)] = True
    return max([int((mk & Rm).sum()) for mk in accepted] + [0])


R_unadj = [q for q in range(15) if unadj6[q]]
tb = t_bound(R_unadj)
print('unadjusted discoveries', len(R_unadj), 'upper bound on true nulls among them', tb)
R_closure = [q for q in range(15) if c6[q]]
print('closure discoveries bound', t_bound(R_closure))
print('bound on true nulls among all 15 pairs', t_bound(range(15)))
R_rest = [q for q in range(15) if not c6[q]]
print('bound among the 8 retained pairs', t_bound(R_rest))
# the largest accepted partitions
best = sorted(accepted, key=lambda mk: -int(mk.sum()))[:3]
for mk in best:
    print('  accepted partition pairs', [(BNAMES[pairs6[q][0]], BNAMES[pairs6[q][1]]) for q in range(15) if mk[q]],
          'min p', round(min(p6[q] for q in range(15) if mk[q]), 4), 'level', ALPHA / mk.sum())
# for the pairs rejected by the closure but not by Holm: the partition hypothesis closest to acceptance
for q in range(15):
    if c6[q] and not h6[q]:
        worst = None
        for mk in masks6:
            if mk[q]:
                mn = min(p6[r] for r in range(15) if mk[r])
                margin = mn * mk.sum() / ALPHA
                if worst is None or margin > worst[0]:
                    worst = (margin, mk)
        mk = worst[1]
        print('  closure-only pair', BNAMES[pairs6[q][0]], BNAMES[pairs6[q][1]], 'p', round(p6[q], 4),
              'hardest partition pairs', [(BNAMES[pairs6[r][0]], BNAMES[pairs6[r][1]]) for r in range(15) if mk[r]],
              'min p', round(min(p6[r] for r in range(15) if mk[r]), 4), 'size', int(mk.sum()))
# BH's discoveries on the six-group sample, and the Simes closure of their intersection
sorted6 = sorted(p6)
k_bh6 = max([i for i in range(1, 16) if sorted6[i - 1] <= i * ALPHA / 15] + [0])
print('BH rejects', k_bh6, 'on the six-group sample')
OUT['six'] = dict(p=p6, unadj=sum(unadj6), holm=sum(h6), shaffer=sum(s6), closure=int(c6.sum()), t_unadj=tb)

# ======================================================================== Part 4: simulations
print('\n=== Part 4: simulations ===')
REPS = 1000


def simulate(pop_for_group, seed_base, true_mask):
    rows = {k: [] for k in ('none', 'holm', 'shaffer', 'closure')}
    k = len(pop_for_group)
    for s in SEEDS:
        rr = np.random.default_rng(seed_base + s)
        X = np.empty((REPS, k, NPER))
        for r_ in range(REPS):
            used = {}
            for gi, pi in enumerate(pop_for_group):
                used.setdefault(pi, [])
            for pi in used:
                members = [gi for gi, q in enumerate(pop_for_group) if q == pi]
                idx = rr.choice(len(pops[pi]), NPER * len(members), replace=False)
                for b, gi in enumerate(members):
                    X[r_, gi] = pops[pi][idx[b * NPER:(b + 1) * NPER]]
        P = np.column_stack([welch_p(X[:, i], X[:, j]) for i, j in pairs6])
        rej = {'none': P <= ALPHA}
        rej['holm'] = np.array([holm(list(row)) for row in P])
        rej['shaffer'] = np.array([shaffer(list(row), 6) for row in P])
        rej['closure'] = partition_closure(P, masks6)[0]
        assert not (rej['shaffer'] & ~rej['closure']).any()   # Proposition 1
        for name, rj in rej.items():
            V = (rj & true_mask[None, :]).sum(axis=1)
            Sx = (rj & ~true_mask[None, :]).sum(axis=1)
            nfalse = int((~true_mask).sum())
            rows[name].append((sd.share(V > 0), sd.Share(Fraction(int(Sx.sum()), REPS * nfalse)) if nfalse else None))
    out = {}
    for name, rr_ in rows.items():
        fw = sd.median_iqr([x[0] for x in rr_])
        pw = sd.median_iqr([x[1] for x in rr_]) if rr_[0][1] is not None else None
        out[name] = (fw, pw)
        print(f'  {name}: FWER {float(fw[0]):.4f} ({float(fw[1]):.4f}-{float(fw[2]):.4f})',
              '' if pw is None else f'power {float(pw[0]):.4f} ({float(pw[1]):.4f}-{float(pw[2]):.4f})')
    return out


# (a) partial null: groups 1-3 from 18-29 (population 0), groups 4-6 from 60-69 (population 4)
print('(a) partial null')
popmap = [0, 0, 0, 4, 4, 4]
true_a = np.array([popmap[i] == popmap[j] for i, j in pairs6])
assert true_a.sum() == 6
SIM_A = simulate(popmap, 600, true_a)
print(f'  ({time.time() - T0:.0f} s)')
print('(b) six real age groups')
true_b = np.zeros(15, bool)
SIM_B = simulate([0, 1, 2, 3, 4, 5], 700, true_b)
print(f'  ({time.time() - T0:.0f} s)')
OUT['sim'] = {'a': {k: [[float(x) for x in v[0]], None if v[1] is None else [float(x) for x in v[1]]]
                    for k, v in SIM_A.items()},
              'b': {k: [[float(x) for x in v[0]], [float(x) for x in v[1]]] for k, v in SIM_B.items()}}

# ======================================================================== Part 5: Benjamini and Hochberg's fifteen
print('\n=== Part 5: the fifteen p-values ===')
BH15 = [float(x) for x in ['0.0001', '0.0004', '0.0019', '0.0095', '0.0201', '0.0278', '0.0298', '0.0344',
                           '0.0459', '0.3240', '0.4262', '0.5719', '0.6528', '0.7590', '1.000']]
r_holm, r_hoch, r_homm = sum(holm(BH15)), sum(hochberg(BH15)), sum(shortcut(BH15, simes_local))
print('Holm', r_holm, 'Hochberg', r_hoch, 'Hommel (Simes closure)', r_homm)

print('\n=== Part 6: small exact cases ===')
P3 = [0.02, 0.03, 0.04]
print('p = 0.02, 0.03, 0.04: Holm', sum(holm(P3)), 'Hochberg', sum(hochberg(P3)), 'Simes closure',
      sum(closure(P3, simes_local)))
assert (sum(holm(P3)), sum(hochberg(P3)), sum(closure(P3, simes_local))) == (0, 3, 3)
P3b = [0.02, 0.03, 0.06]
cl3b = closure(P3b, simes_local)
print('p = 0.02, 0.03, 0.06: Holm', sum(holm(P3b)), 'Hochberg', sum(hochberg(P3b)), 'Simes closure', cl3b)
assert (sum(holm(P3b)), sum(hochberg(P3b)), cl3b) == (0, 0, [True, False, False])

# Fisher's least significant difference with three groups as a closed test: 30-44, 45-59, 60+
G3 = [S[1], S[2], S[3]]
grand = np.concatenate(G3).mean()
ssb = math.fsum(10 * float((x.mean() - grand) ** 2) for x in G3)
ssw3 = math.fsum(float(((x - x.mean()) ** 2).sum()) for x in G3)
F3 = (ssb / 2) / (ssw3 / 27)
pF3 = 1 - sd.f_cdf(F3, 2, 27)
se3 = math.sqrt(ssw3 / 27 * 0.2)
t3 = {(i, j): (G3[j].mean() - G3[i].mean()) / se3 for i in range(3) for j in range(i + 1, 3)}
p3 = {k: 2 * (1 - sd.t_cdf(abs(v), 27)) for k, v in t3.items()}
print('three groups 30-44, 45-59, 60+: F', round(F3, 3), 'p', round(pF3, 4), 's_W^2', round(ssw3 / 27, 2))
for k, v in t3.items():
    print('  pair', k, 't', round(v, 3), 'p', round(p3[k], 4))
OUT['lsd3'] = dict(F=F3, pF=pF3, t={str(k): v for k, v in t3.items()}, p={str(k): v for k, v in p3.items()})

print('\n=== Page checks ===')
show('vectors checked', checked, 0, near='random vectors')
show('Hommel more than Hochberg', hoch_strict, 0, near='rejected more than Hochberg')
assert S_k[6] == [0, 1, 2, 3, 4, 6, 7, 10, 15] and S_k[5] == [0, 1, 2, 3, 4, 6, 10]
ctx('S(6)', 'S(6) = \\{0, 1, 2, 3, 4, 6, 7, 10, 15\\}')
ctx('S(5)', '$S(5) = \\{0, 1, 2, 3, 4, 6, 10\\}$')
assert shaffer_t(5) == [10, 6, 6, 6, 6, 4, 4, 3, 2, 1]
ctx('Shaffer t k=5', '$10, 6, 6, 6, 6, 4, 4, 3, 2, 1$')
ctx('Shaffer t k=4', '$6, 3, 3, 3, 2, 1$')
# four age groups: the course's p-values and the partition table
for (i, j), pv in zip(pairs4, p4):
    print('  four-group p', i, j, round(pv, 4))
show('p 60+ vs 18-29', p4[pairs4.index((0, 3))], 4, near='0.0025')
show('p 60+ vs 30-44', p4[pairs4.index((1, 3))], 4, near='0.0128')
show('p 45-59 vs 18-29', p4[pairs4.index((0, 2))], 4, near='fourth')
show('p 30-44 vs 18-29', p4[pairs4.index((0, 1))], 4, near='younger pair first')
rows = []
for mk, lc in zip(masks4, local4[0]):
    if mk[pairs4.index((2, 3))]:
        assert lc
        rows.append((int(mk.sum()), min(pv for pv, b in zip(p4, mk) if b)))
for c, mn in rows:
    ctx(f'partition row c={c}', f'| {c} | {mn:.4f} | {ALPHA / c:.4f} |')
show('fixed seq 4th', p4[pairs4.index((0, 2))], 4, near='fourth')
# six groups
for q in order6[:7]:
    show('six p rank', p6[q], 4, near=f'{BNAMES[pairs6[q][0]]} vs {BNAMES[pairs6[q][1]]}')
holm_thr = [ALPHA / (15 - r) for r in range(7)]
sh_thr = [ALPHA / t for t in shaffer_t(6)[:7]]
for r in range(7):
    q = order6[r]
    ctx(f'six row {r + 1}', f'| {r + 1} | {BNAMES[pairs6[q][0]]} vs {BNAMES[pairs6[q][1]]} | {p6[q]:.4f} | '
             f'{holm_thr[r]:.4f} | {sh_thr[r]:.4f} |')
show('eighth smallest p', sorted(p6)[7], 4, near='other eight')
show('largest p', sorted(p6)[14], 4, near='other eight')
assert (sum(unadj6), sum(h6), sum(s6), int(c6.sum())) == (7, 5, 5, 7)
assert shaffer_t(6)[5] == 10
# the hardest partitions quoted
q_70 = [q for q in range(15) if pairs6[q] == (1, 5)][0]
q_60 = [q for q in range(15) if pairs6[q] == (1, 4)][0]
ten = [mk for mk in masks6 if mk.sum() == 10 and mk[q_70]]
worst_ten = max(min(p6[r] for r in range(15) if mk[r]) for mk in ten)
assert worst_ten <= 0.0019 + 1e-12 and round(worst_ten, 4) == 0.0019
show('six p 30-39 vs 50-59', p6[[q for q in range(15) if pairs6[q] == (1, 3)][0]], 4, near='0.0019 or less')
show('Shaffer t6 level', ALPHA / 6, 4, near='0.0055')
show('level 4', ALPHA / 4, 4, near='0.0096')
show('acc partition min', 0.0874, 4, near='{18–29, 30–39}')
assert round(min(p6[r] for r in range(15) if best[0][r]), 4) == 0.0874 and int(best[0].sum()) == 7
assert t_bound(range(15)) == 7 and tb == 0
show('level 7', ALPHA / 7, 4, near='{18–29, 30–39}')
# simulations
fa, fb = SIM_A, SIM_B
for name, label in (('none', 'Unadjusted'), ('holm', 'Holm'), ('shaffer', 'Shaffer'), ('closure', 'Closure over partitions')):
    fw, pw = fa[name]
    ctx(f'sim a {name}', f'| {fw[0]:.4f} ({fw[1]:.4f} to {fw[2]:.4f}) | {pw[0]:.4f} |')
    show(f'sim b {name}', fb[name][1][0], 4, near='differences detected was')
cost_a = fa['none'][1][0].exact - fa['holm'][1][0].exact
gain_a = fa['closure'][1][0].exact - fa['holm'][1][0].exact
cost_b = fb['none'][1][0].exact - fb['holm'][1][0].exact
gain_b = fb['closure'][1][0].exact - fb['holm'][1][0].exact
show('cost a', cost_a, 3, near='won back')
show('gain a', gain_a, 3, near='won back')
show('cost b', cost_b, 3, near='won back')
show('gain b', gain_b, 3, near='won back')
# three groups
show('F3', F3, 3, near='one-way')
show('pF3', pF3, 4, near='one-way')
show('sW2 3', ssw3 / 27, 2, near='s_W^2')
for k_, nm in (((0, 1), '30–44 vs 45–59'), ((0, 2), '30–44 vs 60+'), ((1, 2), '45–59 vs 60+')):
    show('t3 ' + nm, t3[k_], 3, near=nm)
    show('p3 ' + nm, p3[k_], 4, section='Worked problems')

# Proposition 2: the limit 2 alpha - E[g(s_W)^2] for four groups of 10 (36 df)
from scipy import integrate, stats  # noqa: E402
c36 = stats.t.ppf(0.975, 36)


def g_of(v):
    return 2 * stats.norm.sf(c36 * np.sqrt(v / 36))


Eg = integrate.quad(lambda v: g_of(v) * stats.chi2.pdf(v, 36), 0, np.inf)[0]
Eg2 = integrate.quad(lambda v: g_of(v) ** 2 * stats.chi2.pdf(v, 36), 0, np.inf)[0]
assert abs(Eg - ALPHA) < 1e-9 and Eg2 < ALPHA
print('Fisher LSD, four groups: E g =', Eg, 'E g^2 =', Eg2, 'limit', 2 * ALPHA - Eg2)
show('LSD limit', 2 * ALPHA - Eg2, 4, near='computes the limit')
# Problem 2: where Shaffer's divisors are smaller than Holm's
holm_div = list(range(10, 0, -1))
smaller = [r + 1 for r in range(10) if shaffer_t(5)[r] < holm_div[r]]
assert smaller == [2, 3, 4, 6]
ctx('Shaffer smaller steps', 'smaller at steps 2, 3, 4 and 6 and equal at the others')

json.dump(OUT, open(HERE / 'data' / f'{SLUG}.json', 'w', encoding='utf-8'))
print(f'total {time.time() - T0:.0f} s')
page.done()
