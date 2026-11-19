"""Numbers for the library article `link-functions` (statistics collection, unit Generalized Linear
Models). System Python (NumPy, SciPy, pandas through glmdata). About 10 seconds.

1. The unit's six groups (age group x obesity, diabetes counts): binomial GLMs with the logit, probit,
   complementary log-log, log and identity links, fitted by glmdata.fit (Newton's method; the same
   estimates by Fisher scoring); coefficients, log-likelihoods, fitted totals (canonical link: equal to
   the observed totals; probit: not).
2. The obesity effect within each age group on three scales (odds ratio, risk ratio, risk difference),
   exact from the counts, and the effects implied by the additive logit fit.
3. The two-group model (obesity only) under every link: the fit reproduces the two proportions, and the
   coefficient is g(p1) - g(p0) (exact values).
4. All 5,107 adults with age in years: logit, probit, complementary log-log and log links; the identity
   link, whose maximum lies on the boundary of the coefficients that keep every probability in [0, 1]:
   Newton's method on that face, and the Karush-Kuhn-Tucker check that proves it is the maximum.
5. Data for the figure (prevalence in age bands with fitted curves), written to data/link-functions.json.
Every number shown is asserted and checked against the article (pagecheck.Page).
"""
import json
import math
import os
import sys
from fractions import Fraction

import numpy as np
from scipy.special import ndtri

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glmdata as gd  # noqa: E402
from pagecheck import Page, fmt  # noqa: E402

page = Page('link-functions', allow_missing='--draft' in sys.argv)
LINKS = ['logit', 'probit', 'cloglog', 'log', 'identity']
NAMES = {'logit': 'Logit', 'probit': 'Probit', 'cloglog': 'Complementary log-log', 'log': 'Log',
         'identity': 'Identity'}

print('1. Six groups')
G = gd.grouped()
m = G['total'].astype(float)
y = G['cases'] / m
X = np.column_stack([np.ones(6), G['agegrp'] == 1, G['agegrp'] == 2, G['obese']]).astype(float)
fits = {}
for link in LINKS:
    rn = gd.fit(X, y, 'binomial', link, w=m, method='newton')
    rs = gd.fit(X, y, 'binomial', link, w=m, method='scoring')
    assert np.max(np.abs(rn['beta'] - rs['beta'])) < 1e-8
    assert np.max(np.abs(rn['U'])) < 1e-8
    fits[link] = rn
    b = rn['beta']
    print(f'  {link}: beta {np.round(b, 5)}, loglik {rn["loglik"]:.4f}, iterations N {rn["iterations"]} S {rs["iterations"]}')
    row = f'| {NAMES[link]} |'
    for j in range(4):
        page.show(f'{link} beta{j}', b[j], 4, near=NAMES[link])
    page.show(f'{link} loglik', rn['loglik'], 2, near=NAMES[link])
# the canonical link reproduces the four totals
obs_tot = X.T @ (m * y)
assert list(obs_tot) == [777, 209, 534, 432]
for link in LINKS:
    tot = X.T @ (m * fits[link]['mu'])
    print(f'  {link} fitted totals {np.round(tot, 2)}')
assert np.max(np.abs(X.T @ (m * fits['logit']['mu']) - obs_tot)) < 1e-8
ptot = X.T @ (m * fits['probit']['mu'])
for j, v in enumerate(ptot):
    page.show(f'probit total {j}', v, 2, near='probit')
page.show('obs total 60+', 534, 0, near='534')
# readings of the obesity coefficient
page.show('OR logit', math.exp(fits['logit']['beta'][3]), 3)
page.show('RR log', math.exp(fits['log']['beta'][3]), 3)
page.show('RD identity', fits['identity']['beta'][3], 4)
page.show('cloglog ratio', math.exp(fits['cloglog']['beta'][3]), 3)
page.show('probit shift', fits['probit']['beta'][3], 3)
# fitted probability in the youngest non-obese group and the oldest obese group under each link
for link in LINKS:
    mu = fits[link]['mu']
    print(f'  {link} fitted p: {np.round(mu, 4)}')
obs = [Fraction(int(c), int(t)) for c, t in zip(G['cases'], G['total'])]
for i in range(6):
    page.show(f'observed share {i}', obs[i], 4)
for link in ['logit', 'cloglog', 'log']:
    page.show(f'{link} fitted youngest', fits[link]['mu'][0], 4, near='youngest non-obese group are close')
page.show('identity fitted youngest', fits['identity']['mu'][0], 4, near='fits the youngest')
# ratios of logit to probit coefficients
ratios = fits['logit']['beta'][1:] / fits['probit']['beta'][1:]
for j, rv in enumerate(ratios):
    page.show(f'logit/probit ratio {j}', rv, 2, near='ratio')
page.show('pi/sqrt(3)', math.pi / math.sqrt(3), 3)

print('2. The obesity effect within each age group')
labels = ['18 to 39', '40 to 59', '60 and over']
logit_mu = fits['logit']['mu']
for g in range(3):
    p0, p1 = obs[2 * g], obs[2 * g + 1]
    OR = p1 / (1 - p1) / (p0 / (1 - p0))
    RR = p1 / p0
    RD = p1 - p0
    f0, f1 = logit_mu[2 * g], logit_mu[2 * g + 1]
    print(f'  {labels[g]}: OR {float(OR):.3f} RR {float(RR):.3f} RD {float(RD):.4f};'
          f' logit fit RR {f1 / f0:.3f} RD {f1 - f0:.4f}')
    page.show(f'OR {g}', OR, 2, near=labels[g])
    page.show(f'RR {g}', RR, 2, near=labels[g])
    page.show(f'RD {g}', RD, 3, near=labels[g])
    page.show(f'fitted RD {g}', f1 - f0, 3, near='fitted risk differences')
    page.show(f'fitted RR {g}', f1 / f0, 2, near='fitted risk ratios')

print('3. The two-group model')
a = gd.adults()
yy = a['diabetes']
ob = a['obese']
c0, n0 = int(yy[ob == 0].sum()), int((ob == 0).sum())
c1, n1 = int(yy[ob == 1].sum()), int((ob == 1).sum())
q0, q1 = Fraction(c0, n0), Fraction(c1, n1)
print(f'  not obese {c0}/{n0}, obese {c1}/{n1}')
for v, lab in [(c0, 'c0'), (n0, 'n0'), (c1, 'c1'), (n1, 'n1')]:
    page.show(lab, v, 0, near='obese')
page.show('q0', q0, 4)
page.show('q1', q1, 4)
X2 = np.column_stack([np.ones(2), [0.0, 1.0]])
y2 = np.array([float(q0), float(q1)])
w2 = np.array([n0, n1], dtype=float)
exact = {'logit': math.log(q1 / (1 - q1)) - math.log(q0 / (1 - q0)), 'log': math.log(q1 / q0),
         'identity': float(q1 - q0), 'probit': float(ndtri(float(q1)) - ndtri(float(q0))),
         'cloglog': math.log(-math.log(1 - q1)) - math.log(-math.log(1 - q0))}
for link in LINKS:
    r = gd.fit(X2, y2, 'binomial', link, w=w2, method='newton')
    assert np.max(np.abs(r['mu'] - y2)) < 1e-10
    assert abs(r['beta'][1] - exact[link]) < 1e-9
page.show('OR two-group', q1 / (1 - q1) / (q0 / (1 - q0)), 3)
page.show('ln OR', exact['logit'], 4)
page.show('RR two-group', q1 / q0, 3)
page.show('ln RR', exact['log'], 4)
page.show('RD two-group', q1 - q0, 4)
page.show('probit two-group', exact['probit'], 4)
page.show('cloglog two-group', exact['cloglog'], 4)

print('4. All 5,107 adults, age in years')
n = len(yy)
XA = np.column_stack([np.ones(n), a['age'], ob]).astype(float)
yA = yy.astype(float)
full = {}
for link in ['logit', 'probit', 'cloglog', 'log']:
    b0 = None if link != 'log' else [math.log(yA.mean()), 0.0, 0.0]
    r = gd.fit(XA, yA, 'binomial', link, method='newton', beta0=b0)
    assert np.max(np.abs(r['U'])) < 1e-6 and sum(r['halvings']) == 0
    full[link] = r
    print(f'  {link}: beta {np.round(r["beta"], 5)}, loglik {r["loglik"]:.3f}, mu in [{r["mu"].min():.4f}, {r["mu"].max():.4f}]')
    for j in range(3):
        page.text(f'full {link} beta{j}', fmt(r['beta'][j], 4 if j != 1 else 5), near=f'| {NAMES[link]} |', window=60,
                  section='When the link does not respect the range of the mean')
    page.text(f'full {link} loglik', fmt(r['loglik'], 1), near=f'| {NAMES[link]} |', window=70,
              section='When the link does not respect the range of the mean')
page.show('max fitted p log link', full['log']['mu'].max(), 3)
page.show('OR per decade logit', math.exp(10 * full['logit']['beta'][1]), 2)
page.show('RR per decade log', math.exp(10 * full['log']['beta'][1]), 2)

# identity link: maximize on the face beta0 + 18 beta1 = 0 (probability 0 for non-obese adults aged 18)
Z = np.column_stack([a['age'] - 18.0, ob]).astype(float)
pos = yA == 1


def parts(bz):
    mu = Z @ bz
    d1 = np.zeros(n)
    d2 = np.zeros(n)
    d1[pos] = 1 / mu[pos]
    d2[pos] = -1 / mu[pos] ** 2
    d1 -= (1 - yA) / (1 - mu)
    d2 -= (1 - yA) / (1 - mu) ** 2
    return mu, d1, d2


bz = np.array([0.004, 0.04])
for it in range(100):
    mu, d1, d2 = parts(bz)
    step = np.linalg.solve(-(Z.T * d2) @ Z, Z.T @ d1)
    bz = bz + step
    if np.max(np.abs(step)) < 1e-15:
        break
mu, d1, d2 = parts(bz)
beta_id = np.array([-18 * bz[0], bz[0], bz[1]])
ll_id = math.fsum(np.log(mu[pos])) + math.fsum(np.log1p(-mu[~pos]))
Ufull = XA.T @ d1
lam = -Ufull[0]
assert abs(Ufull[1] - 18 * Ufull[0]) < 1e-6 * abs(Ufull[1]) and abs(Ufull[2]) < 1e-6
assert lam > 0
zero_rows = int((mu == 0).sum())
assert zero_rows == int(((a['age'] == 18) & (ob == 0)).sum()) and yA[mu == 0].sum() == 0
assert mu[pos].min() > 0 and mu.max() < 1
# no other constraint is active: every diabetic adult has positive fitted probability; maximum below 1
print(f'  identity on the face: beta {beta_id}, loglik {ll_id:.3f}, lambda {lam:.2f}, zeros {zero_rows}')
page.show('identity b0', beta_id[0], 4, near='identity')
page.show('identity b1', beta_id[1], 5, near='identity')
page.show('identity b2', beta_id[2], 4, near='identity')
page.show('identity loglik', ll_id, 1, near='Identity (on the boundary)', window=80)
page.show('lambda', lam, 1)
page.show('zero rows', zero_rows, 0, near='18')
page.show('max identity p', mu.max(), 3)
page.show('youngest diabetic not obese fitted', float(mu[pos & (ob == 0)].min()), 4)
page.show('youngest diabetic not obese age', int(a['age'][pos & (ob == 0)].min()), 0, near='aged')
# a feasible check: the unconstrained logit fit of the same data is better than the identity maximum
assert full['logit']['loglik'] > ll_id

# grouped and individual log-likelihoods differ by the binomial coefficients (same fitted probabilities)
from scipy.special import gammaln  # noqa: E402
const = math.fsum(gammaln(m + 1) - gammaln(G['cases'] + 1) - gammaln(m - G['cases'] + 1))
page.show('binomial coefficient constant', const, 2, near='binomial coefficients')
mu_g = fits['logit']['mu']
bern = math.fsum(G['cases'] * np.log(mu_g) + (m - G['cases']) * np.log1p(-mu_g))
assert abs(fits['logit']['loglik'] - (bern + const)) < 1e-8
# the largest identity-link probability is for obese adults at the age top code 80
assert int(a['age'].max()) == 80 and abs(mu.max() - (beta_id[0] + 80 * beta_id[1] + beta_id[2])) < 1e-12

print('5. Figure data')
bands = [(18, 29), (30, 39), (40, 49), (50, 59), (60, 69), (70, 80)]
pts = []
for o in (0, 1):
    for lo, hi in bands:
        sel = (ob == o) & (a['age'] >= lo) & (a['age'] <= hi)
        pts.append({'obese': o, 'lo': lo, 'hi': hi, 'mid': float(a['age'][sel].mean()),
                    'cases': int(yA[sel].sum()), 'n': int(sel.sum())})
ages = np.arange(18, 81)
curves = {}
for link in ['logit', 'cloglog', 'log']:
    b = full[link]['beta']
    curves[link] = {str(o): [float(v) for v in gd.LINKS[link][1](b[0] + b[1] * ages + b[2] * o)] for o in (0, 1)}
curves['identity'] = {str(o): [float(v) for v in beta_id[0] + beta_id[1] * ages + beta_id[2] * o] for o in (0, 1)}
# caption claims: the logit, cloglog and log curves stay within 0.03 of one another at every age;
# the identity line (not obese) is above the observed share in the bands 30-39, 40-49, 50-59 and is 0 at 18
for o in ('0', '1'):
    c3 = np.array([curves[k][o] for k in ('logit', 'cloglog', 'log')])
    spread = c3.max(axis=0) - c3.min(axis=0)
    print('  largest gap between the three curves:', o, round(float(spread.max()), 4))
    assert spread.max() < 0.03
for pnt in pts:
    if pnt['obese'] == 0 and pnt['lo'] in (18, 30, 40, 50):
        assert beta_id[0] + beta_id[1] * pnt['mid'] > pnt['cases'] / pnt['n']
assert abs(beta_id[0] + 18 * beta_id[1]) < 1e-15
# full-data logit/probit ratios
fr = full['logit']['beta'][1:] / full['probit']['beta'][1:]
page.show('full ratio age', fr[0], 2, near='age and')
page.show('full ratio obese', fr[1], 2, near='for obesity')
# Problem 2 and Problem 4
page.show('-ln 0.9', -math.log(0.9), 4)
page.show('ln 2', math.log(2), 4)
assert abs((1 - 0.9 ** 2) - 0.19) < 1e-15
page.show('cloglog(0.1)', math.log(-math.log(0.9)), 4)
page.show('cloglog(0.9)', math.log(-math.log(0.1)), 4)
os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
with open(os.path.join(HERE, 'data', 'link-functions.json'), 'w') as fh:
    json.dump({'ages': ages.tolist(), 'points': pts, 'curves': curves}, fh, indent=1)

page.done()
