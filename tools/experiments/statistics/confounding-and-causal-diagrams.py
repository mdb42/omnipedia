"""Numbers for the library article confounding-and-causal-diagrams (Statistics / Study Design, Sampling and
Causal Inference).

Needs the system Python (NumPy, SciPy, pandas for the NHANES loaders). About 5 seconds (Python 3.13).

Data: the 5,107 NHANES 2017-2018 adults of probdata.nhanes_risk() (the running example of the course page
conditional-probability-and-total-probability): the 4,200 former and never smokers, diagnosed diabetes, age group,
sex and body mass index. No survey weights (the adults are a finite population, as in the course pages).

What is computed (exact arithmetic with fractions.Fraction unless a simulation is named)
1. The smoking table by age group; the crude risk ratio; the g-formula (direct standardization) with three standard
   populations (never smokers, former smokers, all 4,200); the Mantel-Haenszel risk ratio.
2. Adjustment sets: d-separation by the moralized ancestral graph (Lauritzen et al. 1990, as stated in Pearl 1995,
   p. 672); every backdoor set of Pearl's (1995) Figure 2 and of the article's own graphs is enumerated.
3. The collider: the odds ratio among the admitted when two independent diseases each raise the chance of admission
   (noisy-or), exactly; Berkson's selection on a sum of two independent standard normals, the exact correlation
   after selection, and a simulation (30 seeds, 26,000,000 + seed, 10,000 pairs each).
4. M-bias in a linear structural model: the exact bias of adjusting for the collider M; a simulation (30 seeds,
   27,000,000 + seed, 2,000 units each).
5. A mediator with a mediator-outcome confounder: the exact coefficient after adjusting for the mediator; simulation
   (30 seeds, 28,000,000 + seed, 2,000 units).
6. Body mass index as a possible mediator: risk ratios standardized for age group and sex, with and without BMI group.
7. Worked problems.

Run: python tools/experiments/statistics/confounding-and-causal-diagrams.py   (add --draft before the article exists)
"""
import itertools
import math
import sys
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'applied-statistics'))
sys.path.insert(0, str(HERE))
import probdata as pb  # noqa: E402
from pagecheck import Page  # noqa: E402

page = Page('confounding-and-causal-diagrams', allow_missing='--draft' in sys.argv)
SEEDS = range(30)


def med_iqr(v):
    q1, m, q3 = np.percentile(np.asarray(v, float), [25, 50, 75])
    return float(m), float(q1), float(q3)


# ---------------------------------------------------------------------------------------- 1. the smoking table
r = pb.nhanes_risk()
assert len(r) == 5107
s = r[r.smoke != 'current'].reset_index(drop=True)
W = (s.smoke == 'former').to_numpy().astype(int)
D = s.diabetes.to_numpy().astype(int)
A = s.agegrp.to_numpy().astype(int)
SEX = s.sex.to_numpy().astype(int)
BMI = s.bmi.to_numpy()
N = len(s)
assert N == 4200

cnt = {}
for w in (0, 1):
    for a in range(3):
        sel = (W == w) & (A == a)
        cnt[w, a] = (int(D[sel].sum()), int(sel.sum()))
assert [cnt[1, a] for a in range(3)] == [(6, 205), (49, 300), (216, 677)]
assert [cnt[0, a] for a in range(3)] == [(21, 1145), (115, 929), (258, 944)]
n1 = sum(cnt[1, a][1] for a in range(3))
n0 = sum(cnt[0, a][1] for a in range(3))
d1 = sum(cnt[1, a][0] for a in range(3))
d0 = sum(cnt[0, a][0] for a in range(3))
assert (d1, n1, d0, n0) == (271, 1182, 394, 3018)
p1 = Fr(d1, n1)
p0 = Fr(d0, n0)
page.text('n former', '1,182', near='former smokers')
page.text('n never', '3,018', near='never smoked')
page.show('crude risk former', p1, 3, section='Simpson\'s paradox as confounding')
page.show('crude risk never', p0, 3, section='Simpson\'s paradox as confounding')
page.show('crude RR', p1 / p0, 3)
page.show('crude RD (points)', 100 * (p1 - p0), 1, section='Simpson\'s paradox as confounding')

risk = {(w, a): Fr(*cnt[w, a]) for w in (0, 1) for a in range(3)}
share = {
    'never': [Fr(cnt[0, a][1], n0) for a in range(3)],
    'former': [Fr(cnt[1, a][1], n1) for a in range(3)],
    'all': [Fr(cnt[0, a][1] + cnt[1, a][1], N) for a in range(3)],
}
std = {}
for name, wts in share.items():
    r1 = sum(wts[a] * risk[1, a] for a in range(3))
    r0 = sum(wts[a] * risk[0, a] for a in range(3))
    std[name] = (r1, r0)
    print(f'  standard {name}: former {float(r1):.4f} never {float(r0):.4f} RR {float(r1 / r0):.4f} '
          f'RD {float(100 * (r1 - r0)):.2f}')
assert round(float(std['never'][0] / std['never'][1]), 3) == 1.235
assert round(float(std['former'][0] / std['former'][1]), 3) == 1.200
sec = 'Simpson\'s paradox as confounding'
for a, lab in enumerate(['18-39', '40-59', '60+']):
    page.show(f'all-ages share {lab}', share['all'][a], 4, section=sec)
page.show('std all former risk', std['all'][0], 4, section=sec)
page.show('std all never risk', std['all'][1], 4, section=sec)
page.show('std all RR', std['all'][0] / std['all'][1], 3, section=sec)
page.show('std all RD', 100 * (std['all'][0] - std['all'][1]), 1, section=sec)
page.show('std never RR', std['never'][0] / std['never'][1], 3, section=sec)
page.show('std former RR', std['former'][0] / std['former'][1], 3, section=sec)
page.show('std never RD', 100 * (std['never'][0] - std['never'][1]), 1, section=sec)
page.show('std former RD', 100 * (std['former'][0] - std['former'][1]), 1, section=sec)
# Mantel-Haenszel risk ratio (as on the course page)
num = sum(Fr(cnt[1, a][0] * cnt[0, a][1], cnt[1, a][1] + cnt[0, a][1]) for a in range(3))
den = sum(Fr(cnt[0, a][0] * cnt[1, a][1], cnt[1, a][1] + cnt[0, a][1]) for a in range(3))
page.show('MH RR', num / den, 3, section=sec)
for a, lab in enumerate(['18-39', '40-59', '60+']):
    page.show(f'stratum RR {lab}', risk[1, a] / risk[0, a], 3, section=sec)
import json  # noqa: E402
(HERE / 'data' / 'confounding-and-causal-diagrams.json').write_text(json.dumps({
    'stratum_rr': [float(risk[1, a] / risk[0, a]) for a in range(3)],
    'crude_rr': float(p1 / p0), 'mh_rr': float(num / den),
    'std_rr': {k: float(v[0] / v[1]) for k, v in std.items()},
    'risk_former': [float(risk[1, a]) for a in range(3)], 'risk_never': [float(risk[0, a]) for a in range(3)],
}, indent=1), encoding='utf-8')


# ---------------------------------------------------------------------------------------- 2. d-separation
def ancestors(g, nodes):
    """g: dict child -> set of parents. The nodes and all their ancestors."""
    out = set(nodes)
    stack = list(nodes)
    while stack:
        v = stack.pop()
        for p in g.get(v, ()):
            if p not in out:
                out.add(p)
                stack.append(p)
    return out


def d_separated(g, xs, ys, zs):
    """True if every path between xs and ys is blocked by zs (moralized ancestral graph criterion)."""
    keep = ancestors(g, set(xs) | set(ys) | set(zs))
    adj = {v: set() for v in keep}
    for v in keep:
        ps = [p for p in g.get(v, ()) if p in keep]
        for p in ps:
            adj[v].add(p)
            adj[p].add(v)
        for p, q in itertools.combinations(ps, 2):      # marry parents
            adj[p].add(q)
            adj[q].add(p)
    seen = set(xs)
    stack = [x for x in xs]
    while stack:
        v = stack.pop()
        if v in ys:
            return False
        for u in adj[v]:
            if u not in seen and u not in zs:
                seen.add(u)
                stack.append(u)
    return True


def descendants(g, v):
    kids = {c: set() for c in g}
    for c, ps in g.items():
        for p in ps:
            kids.setdefault(p, set()).add(c)
    out, stack = set(), [v]
    while stack:
        u = stack.pop()
        for c in kids.get(u, ()):
            if c not in out:
                out.add(c)
                stack.append(c)
    return out


def backdoor_ok(g, x, y, zs):
    """Pearl (1995) Definition 3: no node of zs descends from x, and zs blocks every path between x and y that
    has an arrow into x. The second condition is d-separation of x and y given zs in the graph with the arrows
    out of x removed."""
    if set(zs) & descendants(g, x):
        return False
    g2 = {c: {p for p in ps if p != x} for c, ps in g.items()}
    return d_separated(g2, {x}, {y}, set(zs))


def all_backdoor_sets(g, x, y, candidates):
    return [set(c) for k in range(len(candidates) + 1) for c in itertools.combinations(candidates, k)
            if backdoor_ok(g, x, y, c)]


# Pearl (1995) Figure 2: X1 -> X3, X1 -> X4, X2 -> X4, X2 -> X5, X3 -> Xi, X4 -> Xi, X4 -> Xj, X5 -> Xj,
# Xi -> X6, X6 -> Xj
G2 = {'X1': set(), 'X2': set(), 'X3': {'X1'}, 'X4': {'X1', 'X2'}, 'X5': {'X2'}, 'Xi': {'X3', 'X4'},
      'X6': {'Xi'}, 'Xj': {'X4', 'X5', 'X6'}}
assert backdoor_ok(G2, 'Xi', 'Xj', {'X3', 'X4'})
assert backdoor_ok(G2, 'Xi', 'Xj', {'X4', 'X5'})
assert not backdoor_ok(G2, 'Xi', 'Xj', {'X4'})
sets = all_backdoor_sets(G2, 'Xi', 'Xj', ['X1', 'X2', 'X3', 'X4', 'X5'])
minimal = [z for z in sets if not any(o < z for o in sets)]
print('  Pearl Fig 2 backdoor sets:', len(sets), 'minimal:', sorted(sorted(z) for z in minimal))
page.text('Fig 2 number of admissible sets', f'{len(sets)}', section='Worked problems', near='admissible')

# M-structure: U1 -> W, U1 -> M, U2 -> M, U2 -> Y, W -> Y
GM = {'U1': set(), 'U2': set(), 'W': {'U1'}, 'M': {'U1', 'U2'}, 'Y': {'W', 'U2'}}
assert backdoor_ok(GM, 'W', 'Y', set())
assert not backdoor_ok(GM, 'W', 'Y', {'M'})
assert backdoor_ok(GM, 'W', 'Y', {'M', 'U1'}) and backdoor_ok(GM, 'W', 'Y', {'M', 'U2'})
# smoking: Age -> W, Age -> D, W -> D, W -> B (BMI), B -> D
GS = {'Age': set(), 'W': {'Age'}, 'B': {'W'}, 'D': {'Age', 'W', 'B'}}
assert backdoor_ok(GS, 'W', 'D', {'Age'}) and not backdoor_ok(GS, 'W', 'D', {'Age', 'B'})
assert not backdoor_ok(GS, 'W', 'D', set())
# the three elementary structures
assert not d_separated({'C': set(), 'A': {'C'}, 'B': {'C'}}, {'A'}, {'B'}, set())
assert d_separated({'C': set(), 'A': {'C'}, 'B': {'C'}}, {'A'}, {'B'}, {'C'})
assert d_separated({'A': set(), 'C': {'A'}, 'B': {'C'}}, {'A'}, {'B'}, {'C'})
assert d_separated({'A': set(), 'B': set(), 'C': {'A', 'B'}}, {'A'}, {'B'}, set())
assert not d_separated({'A': set(), 'B': set(), 'C': {'A', 'B'}}, {'A'}, {'B'}, {'C'})
assert not d_separated({'A': set(), 'B': set(), 'C': {'A', 'B'}, 'S': {'C'}}, {'A'}, {'B'}, {'S'})

# ---------------------------------------------------------------------------------------- 3. colliders
# noisy-or admission: P(admit | a, b) = 1 - (1 - h0)(1 - hA)^a (1 - hB)^b, diseases independent
sec = 'Colliders and selection bias'


def admitted_or(pa, pb_, h0, ha, hb):
    q = {(a, b): (1 - h0) * (1 - ha) ** a * (1 - hb) ** b for a in (0, 1) for b in (0, 1)}
    joint = {(a, b): (pa if a else 1 - pa) * (pb_ if b else 1 - pb_) * (1 - q[a, b]) for a in (0, 1) for b in (0, 1)}
    tot = sum(joint.values())
    cond = {k: v / tot for k, v in joint.items()}
    oratio = cond[1, 1] * cond[0, 0] / (cond[1, 0] * cond[0, 1])
    pA_given_B = cond[1, 1] / (cond[1, 1] + cond[0, 1])
    pA_given_notB = cond[1, 0] / (cond[1, 0] + cond[0, 0])
    return oratio, pA_given_B, pA_given_notB, tot


ex = dict(pa=Fr(1, 10), pb_=Fr(1, 5), h0=Fr(1, 20), ha=Fr(1, 2), hb=Fr(1, 2))
orr, pab, panb, tot = admitted_or(**ex)
page.show('Berkson OR', orr, 3, section=sec)
page.show('P(A|B,admitted)', pab, 3, section=sec)
page.show('P(A|not B,admitted)', panb, 3, section=sec)
page.show('P(admitted)', tot, 4, section=sec)
# identity: s11 s00 - s10 s01 = -q0 (1 - qA)(1 - qB)
for trial in range(200):
    rng = np.random.default_rng(trial)
    h0, ha, hb = (Fr(int(v), 97) for v in rng.integers(1, 96, 3))
    q0, qa, qb = 1 - h0, 1 - ha, 1 - hb
    s11, s00, s10, s01 = 1 - q0 * qa * qb, 1 - q0, 1 - q0 * qa, 1 - q0 * qb
    assert s11 * s00 - s10 * s01 == -q0 * (1 - qa) * (1 - qb)

# Gaussian selection: X, Y iid N(0,1), keep X + Y > c with P(keep) = 0.2
keep = 0.2
a_ = stats.norm.ppf(1 - keep)                 # threshold for U = (X + Y)/sqrt 2
lam = stats.norm.pdf(a_) / keep
var_u = 1 + a_ * lam - lam ** 2
rho = (var_u - 1) / (var_u + 1)
page.show('threshold a', a_, 3, section=sec)
page.show('c = sqrt2 a', math.sqrt(2) * a_, 3, section=sec)
page.show('lambda', lam, 3, section=sec)
page.show('Var(U|U>a)', var_u, 4, section=sec)
page.show('rho after selection', rho, 3, section=sec)
cors, cors_all = [], []
for seed in SEEDS:
    g = np.random.default_rng(26_000_000 + seed)
    x = g.standard_normal(10_000)
    y = g.standard_normal(10_000)
    kept = (x + y) / math.sqrt(2) > a_
    cors.append(np.corrcoef(x[kept], y[kept])[0, 1])
    cors_all.append(np.corrcoef(x, y)[0, 1])
m, q1, q3 = med_iqr(cors)
page.show('sim rho median', m, 3, section=sec)
page.show('sim rho q1', q1, 3, section=sec)
page.show('sim rho q3', q3, 3, section=sec)
m, q1, q3 = med_iqr(cors_all)
page.show('sim rho all median', m, 3, section=sec)
np.savez(HERE / 'data' / 'confounding-and-causal-diagrams-berkson.npz', x=x[:2000], y=y[:2000],
         a=np.array([a_]))

# ---------------------------------------------------------------------------------------- 4. M-bias
sec = 'M-bias: adjusting for a pre-treatment collider'
a, b, c, d, tau = 0.8, 0.8, 0.8, 0.8, 0.5
varW = a * a + 1
varM = b * b + c * c + 1
bias = -a * b * c * d / (varW * varM - (a * b) ** 2)
page.show('M varW', varW, 2, section=sec)
page.show('M varM', varM, 2, section=sec)
page.show('M bias', bias, 4, section=sec)
page.show('M adjusted coef', tau + bias, 4, section=sec)
crude_c, adj_c = [], []
for seed in SEEDS:
    g = np.random.default_rng(27_000_000 + seed)
    n = 2000
    u1, u2 = g.standard_normal(n), g.standard_normal(n)
    w = a * u1 + g.standard_normal(n)
    mm = b * u1 + c * u2 + g.standard_normal(n)
    y = tau * w + d * u2 + g.standard_normal(n)
    X1 = np.column_stack([np.ones(n), w])
    X2 = np.column_stack([np.ones(n), w, mm])
    crude_c.append(np.linalg.lstsq(X1, y, rcond=None)[0][1])
    adj_c.append(np.linalg.lstsq(X2, y, rcond=None)[0][1])
for lab, v in (('crude', crude_c), ('adjusted', adj_c)):
    m, q1, q3 = med_iqr(v)
    page.show(f'M sim {lab} median', m, 3, section=sec)
    page.show(f'M sim {lab} q1', q1, 3, section=sec)
    page.show(f'M sim {lab} q3', q3, 3, section=sec)
# for comparison: the bias of omitting a confounder of the same strengths, U -> W (a), U -> Y (d)
conf_bias = a * d / varW
page.show('confounder omitted bias', conf_bias, 4, section=sec)

# ---------------------------------------------------------------------------------------- 5. mediator
sec = 'Mediators: adjustment that removes part of the effect'
dlt, alp, bet, gam, eta = 0.3, 0.6, 0.5, 0.6, 0.6
total = dlt + alp * bet
adj_true = dlt - alp * gam * eta / (1 + gam * gam)
page.show('total effect', total, 2, section=sec)
page.show('direct effect', dlt, 1, section=sec)
page.show('collider part', alp * gam * eta / (1 + gam * gam), 4, section=sec)
page.show('adjusted coef', adj_true, 4, section=sec)
tot_c, adj_c = [], []
for seed in SEEDS:
    g = np.random.default_rng(28_000_000 + seed)
    n = 2000
    w = g.standard_normal(n)
    u = g.standard_normal(n)
    mm = alp * w + gam * u + g.standard_normal(n)
    y = dlt * w + bet * mm + eta * u + g.standard_normal(n)
    tot_c.append(np.linalg.lstsq(np.column_stack([np.ones(n), w]), y, rcond=None)[0][1])
    adj_c.append(np.linalg.lstsq(np.column_stack([np.ones(n), w, mm]), y, rcond=None)[0][1])
for lab, v in (('total', tot_c), ('adjusted', adj_c)):
    m, q1, q3 = med_iqr(v)
    page.show(f'med sim {lab} median', m, 3, section=sec)
    page.show(f'med sim {lab} q1', q1, 3, section=sec)
    page.show(f'med sim {lab} q3', q3, 3, section=sec)

# ---------------------------------------------------------------------------------------- 6. BMI
sec = 'Mediators: adjustment that removes part of the effect'
bmicat = np.select([BMI < 25, BMI < 30, BMI < 35], [0, 1, 2], 3)
page.show('mean BMI former', BMI[W == 1].mean(), 1, section=sec)
page.show('mean BMI never', BMI[W == 0].mean(), 1, section=sec)


def standardized(strata):
    """Risks of former and never smokers standardized to the 4,200 adults over the given strata (exact)."""
    keys = sorted(set(map(tuple, strata)))
    r1 = r0 = Fr(0)
    for k in keys:
        sel = np.all(strata == np.array(k), axis=1)
        s1 = sel & (W == 1)
        s0 = sel & (W == 0)
        assert s1.sum() > 0 and s0.sum() > 0, k
        wt = Fr(int(sel.sum()), N)
        r1 += wt * Fr(int(D[s1].sum()), int(s1.sum()))
        r0 += wt * Fr(int(D[s0].sum()), int(s0.sum()))
    return r1, r0, len(keys)


# the sentence 'former smokers are more often men and men more often report diabetes in these data'
assert np.mean(SEX[W == 1] == 1) > np.mean(SEX[W == 0] == 1)
assert D[SEX == 1].mean() > D[SEX == 2].mean()
r1a, r0a, ka = standardized(np.column_stack([A, SEX]))
r1b, r0b, kb = standardized(np.column_stack([A, SEX, bmicat]))
assert (ka, kb) == (6, 24)
page.show('RR age-sex', r1a / r0a, 3, section=sec)
page.show('RR age-sex-bmi', r1b / r0b, 3, section=sec)
page.show('RD age-sex', 100 * (r1a - r0a), 1, section=sec)
page.show('RD age-sex-bmi', 100 * (r1b - r0b), 1, section=sec)
for k, lab in enumerate(['<25', '25-30', '30-35', '35+']):
    print(f'  BMI {lab}: former share {np.mean(bmicat[W == 1] == k):.3f}, never {np.mean(bmicat[W == 0] == k):.3f}')

# ---------------------------------------------------------------------------------------- 7. worked problems
sec = 'Worked problems'
# Problem 2: if no former smokers were under 40, the effect among former smokers is still identified
f40 = Fr(cnt[1, 1][0] + cnt[1, 2][0], cnt[1, 1][1] + cnt[1, 2][1])
sh = [Fr(cnt[1, a][1], cnt[1, 1][1] + cnt[1, 2][1]) for a in (1, 2)]
n40 = sh[0] * risk[0, 1] + sh[1] * risk[0, 2]
page.text('P2 former 40+ cases', '265', section=sec, near='977')
page.show('P2 former 40+ risk', f40, 4, section=sec)
page.show('P2 share 40-59', sh[0], 4, section=sec)
page.show('P2 share 60+', sh[1], 4, section=sec)
page.show('P2 never standardized', n40, 4, section=sec)
page.show('P2 RR', f40 / n40, 3, section=sec)
# the average effect among all adults aged 40 and over (former and never), standard = their age distribution
tot40 = sum(cnt[w, a][1] for w in (0, 1) for a in (1, 2))
sa = [Fr(cnt[0, a][1] + cnt[1, a][1], tot40) for a in (1, 2)]
r1_40 = sa[0] * risk[1, 1] + sa[1] * risk[1, 2]
r0_40 = sa[0] * risk[0, 1] + sa[1] * risk[0, 2]
page.show('P2 all-40 share 40-59', sa[0], 4, section=sec)
page.show('P2 all-40 share 60+', sa[1], 4, section=sec)
page.show('P2 all-40 former', r1_40, 4, section=sec)
page.show('P2 all-40 never', r0_40, 4, section=sec)
page.show('P2 all-40 RR', r1_40 / r0_40, 3, section=sec)
# Problem 3: Berkson with other admission chances
orr3, pab3, panb3, tot3 = admitted_or(pa=Fr(1, 10), pb_=Fr(1, 5), h0=Fr(1, 10), ha=Fr(3, 10), hb=Fr(3, 5))
page.show('P3 OR', orr3, 3, section=sec)
page.show('P3 P(A|B)', pab3, 3, section=sec)
page.show('P3 P(A|notB)', panb3, 3, section=sec)
q0, qa, qb = Fr(9, 10), Fr(7, 10), Fr(2, 5)
s11, s00, s10, s01 = 1 - q0 * qa * qb, 1 - q0, 1 - q0 * qa, 1 - q0 * qb
assert orr3 == s11 * s00 / (s10 * s01)
page.show('P3 s11', s11, 3, section=sec)
page.show('P3 s10', s10, 2, section=sec)
page.show('P3 s01', s01, 2, section=sec)
page.show('P3 s00', s00, 1, section=sec)
# Problem 4: M-bias with weaker arrows 0.3
a4 = b4 = c4 = d4 = 0.3
vW4, vM4 = a4 * a4 + 1, b4 * b4 + c4 * c4 + 1
bias4 = -a4 * b4 * c4 * d4 / (vW4 * vM4 - (a4 * b4) ** 2)
page.show('P4 varW', vW4, 2, section=sec)
page.show('P4 varM', vM4, 2, section=sec)
page.show('P4 bias', bias4, 5, section=sec)
page.show('P4 conf bias', a4 * d4 / vW4, 4, section=sec)
page.done()
