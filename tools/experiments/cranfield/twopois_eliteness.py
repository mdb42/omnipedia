"""Eliteness and the 2-Poisson term weight, for the two-poisson-model article.

For each term: fit the 2-Poisson mixture by EM (same start and 500 iterations as twopois.py,
whose fitted values the article already reports), record the first EM iterations, the
posterior probability of eliteness P(elite | tf), and estimate
    p1 = P(elite | relevant), p0 = P(elite | nonrelevant)
as the mean posterior eliteness of the judged-relevant and the other documents, pooled over
the Cranfield queries that contain the term. Then evaluate the eliteness term weight of
Robertson and Zaragoza (2009, eq. 3.6)

    w(tf) = log [ (p1 E1(tf) + (1-p1) E0(tf)) (p0 E1(0) + (1-p0) E0(0)) ]
                / [ (p1 E1(0) + (1-p1) E0(0)) (p0 E1(tf) + (1-p0) E0(tf)) ]

with E1, E0 the elite and non-elite Poisson distributions, and its limit as tf grows,
log p1 (1-p0) / ((1-p1) p0)   (eq. 3.8). Writes data/twopois_eliteness.json.

Run from this directory with a Python that has ir_datasets and nltk: python twopois_eliteness.py
"""
import collections
import json
import math
import os

from cranexp import docs, queries, qrels

TERMS = ['flutter', 'shock', 'heat', 'boundari']


def pois(k, lam):
    return math.exp(-lam) * lam ** k / math.factorial(k)


def fit(tfs, iters=500, trace=6):
    n = len(tfs)
    lam = sum(tfs) / n
    pi, l1, l2 = 0.1, max(lam * 5, 1.0), lam * 0.3 + 1e-3        # as in twopois.py
    hist = [(0, pi, l1, l2, loglik(tfs, pi, l1, l2))]
    for it in range(1, iters + 1):
        r = []
        for x in tfs:                                           # E-step
            a = pi * pois(x, l1)
            b = (1 - pi) * pois(x, l2)
            r.append(a / (a + b))
        pi = sum(r) / n                                         # M-step
        l1 = sum(ri * x for ri, x in zip(r, tfs)) / sum(r)
        l2 = sum((1 - ri) * x for ri, x in zip(r, tfs)) / sum(1 - ri for ri in r)
        if it <= trace or it in (10, 20, 50, 100, 500):
            hist.append((it, pi, l1, l2, loglik(tfs, pi, l1, l2)))
    return pi, l1, l2, hist


def loglik(tfs, pi, l1, l2):
    return sum(math.log(pi * pois(x, l1) + (1 - pi) * pois(x, l2)) for x in tfs)


def post(tf, pi, l1, l2):
    a = pi * pois(tf, l1)
    return a / (a + (1 - pi) * pois(tf, l2))


def weight(tf, p1, p0, l1, l2):
    E1 = lambda k: pois(k, l1)
    E0 = lambda k: pois(k, l2)
    num = (p1 * E1(tf) + (1 - p1) * E0(tf)) * (p0 * E1(0) + (1 - p0) * E0(0))
    den = (p1 * E1(0) + (1 - p1) * E0(0)) * (p0 * E1(tf) + (1 - p0) * E0(tf))
    return math.log(num / den)


out = {}
for term in TERMS:
    tf = {d: collections.Counter(ts)[term] for d, ts in docs.items()}
    tfs = list(tf.values())
    pi, l1, l2, hist = fit(tfs)
    counts = collections.Counter(tfs)
    # p1, p0 from the queries that contain the term
    qs = [q for q in queries if term in queries[q]]
    er, en = [], []
    for q in qs:
        rel = {d for d, g in qrels[q].items() if g > 0}
        for d in docs:
            (er if d in rel else en).append(post(tf[d], pi, l1, l2))
    p1, p0 = sum(er) / len(er), sum(en) / len(en)
    wlim = math.log(p1 * (1 - p0) / ((1 - p1) * p0))          # eq. 3.8, which treats E1(0) as 0
    e10, e00 = pois(0, l1), pois(0, l2)                          # exact limit keeps E1(0)
    wlim_exact = math.log(p1 * (p0 * e10 + (1 - p0) * e00) / (p0 * (p1 * e10 + (1 - p1) * e00)))
    ws = [weight(k, p1, p0, l1, l2) for k in range(0, 21)]
    out[term] = dict(pi=pi, l1=l1, l2=l2, hist=hist, counts=sorted(counts.items()),
                     posterior=[post(k, pi, l1, l2) for k in range(0, 21)],
                     queries=sorted(qs, key=int), nrel=len(er), p1=p1, p0=p0, wlim=wlim, wlim_exact=wlim_exact, E1_0=e10, w=ws)
    print(f'\n{term}: pi {pi:.4f} lambda_E {l1:.3f} lambda_N {l2:.4f}; max tf {max(tfs)}')
    print(' EM trace (iteration, pi, lambda_E, lambda_N, log-likelihood):')
    for h in hist:
        print(f'  {h[0]:4d} {h[1]:.4f} {h[2]:7.3f} {h[3]:.4f} {h[4]:10.2f}')
    print(' P(elite | tf) for tf = 0..8:', ' '.join(f'{x:.4f}' for x in out[term]['posterior'][:9]))
    print(f' queries containing the term: {len(qs)}, relevant pairs {len(er)}; p1 = {p1:.3f}, p0 = {p0:.4f}')
    print(f' w(tf) for tf = 0..10:', ' '.join(f'{x:.3f}' for x in ws[:11]), f'| limit eq. 3.8 {wlim:.3f}, exact {wlim_exact:.3f} (E1(0) = {e10:.4f})')
    print(f' w(tf)/exact limit:', ' '.join(f'{x / wlim_exact:.3f}' for x in ws[:11]))

json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'twopois_eliteness.json'), 'w'), indent=1)

print('\n== Reference pass (Nov 2026)')
fl, sh = out['flutter'], out['shock']
tf_fl = [collections.Counter(ts)['flutter'] for ts in docs.values()]
n_docs = len(tf_fl)
lam1 = sum(tf_fl) / n_docs
print(f'Single Poisson for flutter: {sum(tf_fl)} occurrences in {n_docs} documents, mean {lam1:.4f}')
assert (sum(tf_fl), n_docs) == (282, 1400) and round(lam1, 3) == 0.201
assert round(n_docs * pois(0, lam1), 1) == 1144.6 and round(n_docs * pois(1, lam1), 1) == 230.6
assert round(n_docs * pois(0, 0.20), 1) == 1146.2 and round(n_docs * pois(1, 0.20), 1) == 229.2   # the rounded mean would differ
tail6 = n_docs * (1 - sum(pois(j, lam1) for j in range(6)))
print(f'   expected documents with 6 or more occurrences: {tail6:.5f}; observed {sum(1 for x in tf_fl if x >= 6)}')
assert round(tail6, 4) == 0.0001 and sum(1 for x in tf_fl if x >= 6) == 22

print('EM: the log-likelihood never decreases; the M-step keeps the mixture mean equal to the sample mean')
for term in TERMS:
    h = out[term]['hist']
    assert all(b[4] >= a[4] - 1e-9 for a, b in zip(h, h[1:])), term
    tfs_ = [collections.Counter(ts)[term] for ts in docs.values()]
    o = out[term]
    assert abs(o['pi'] * o['l1'] + (1 - o['pi']) * o['l2'] - sum(tfs_) / len(tfs_)) < 1e-9, term
    # M-step formulas are the maximizers of the expected complete-data log-likelihood Q
    r = [post(x, o['pi'], o['l1'], o['l2']) for x in tfs_]
    def Q(pi_, a_, b_):
        return sum(ri * (math.log(pi_) - a_ + x * math.log(a_)) + (1 - ri) * (math.log(1 - pi_) - b_ + x * math.log(b_))
                   for ri, x in zip(r, tfs_))
    m = (sum(r) / len(r), sum(ri * x for ri, x in zip(r, tfs_)) / sum(r),
         sum((1 - ri) * x for ri, x in zip(r, tfs_)) / sum(1 - ri for ri in r))
    for i in range(3):
        for f in (0.97, 1.03):
            m2 = list(m); m2[i] *= f
            assert Q(*m2) < Q(*m), (term, i, f)
print(f"   flutter: pi*lE + (1-pi)*lN = {fl['pi'] * fl['l1'] + (1 - fl['pi']) * fl['l2']:.4f}")

print('Rearranged weight (Robertson and Walker 1994, eq. 6), monotonicity, and the limit')
def w_rearranged(tf, p1, p0, l1, l2):
    x = (l2 / l1) ** tf * math.exp(l1 - l2)
    eps = math.exp(l2 - l1)
    return math.log((p1 + (1 - p1) * x) * (p0 * eps + 1 - p0) / ((p0 + (1 - p0) * x) * (p1 * eps + 1 - p1)))
for term in TERMS:
    o = out[term]
    for k in range(0, 21):
        assert abs(w_rearranged(k, o['p1'], o['p0'], o['l1'], o['l2']) - o['w'][k]) < 1e-9
    assert abs(o['w'][0]) < 1e-12 and all(b > a for a, b in zip(o['w'], o['w'][1:5]))
    assert all(b >= a - 1e-12 for a, b in zip(o['w'], o['w'][1:]))   # strictly increasing in exact arithmetic
    eps = math.exp(o['l2'] - o['l1'])
    exact = math.log(o['p1'] * (o['p0'] * eps + 1 - o['p0']) / (o['p0'] * (o['p1'] * eps + 1 - o['p1'])))
    assert abs(exact - o['wlim_exact']) < 1e-12 and abs(o['w'][20] - exact) < 1e-6
    print(f"   {term}: eps = e^-(lE - lN) = {eps:.4f}; exact limit {exact:.3f}; eq. 3.8 {o['wlim']:.3f}")
assert round(math.exp(fl['l2'] - fl['l1']), 4) == 0.0042 and round(math.exp(out['boundari']['l2'] - out['boundari']['l1']), 3) == 0.028

print('Worked problems')
# 2. shock: posterior eliteness at tf = 1 and 2, with the fitted parameters
pi_, a_, b_ = sh['pi'], sh['l1'], sh['l2']
e1, n1 = pi_ * pois(1, a_), (1 - pi_) * pois(1, b_)
e2, n2 = pi_ * pois(2, a_), (1 - pi_) * pois(2, b_)
print(f'   2. shock pi {pi_:.4f} lE {a_:.4f} lN {b_:.4f}: tf=1 elite {e1:.5f} non-elite {n1:.5f} post {e1 / (e1 + n1):.3f}; '
      f'tf=2 elite {e2:.5f} non-elite {n2:.5f} post {e2 / (e2 + n2):.3f}')
assert round(e1 / (e1 + n1), 3) == 0.111 and round(e2 / (e2 + n2), 3) == 0.898
# 3. flutter: the two limits from p1, p0
print(f"   3. flutter p1 {fl['p1']:.4f} p0 {fl['p0']:.4f}: eq. 3.8 limit {fl['wlim']:.3f}, exact {fl['wlim_exact']:.3f}, "
      f"w(1..3) {[round(x, 3) for x in fl['w'][1:4]]}, share of exact limit at tf=1 {fl['w'][1] / fl['wlim_exact']:.3f}")
# 5. where the BM25 curve reaches 90 percent of its limit: tf = 9 k1
for k1, t90 in ((1.2, 10.8), (0.3, 2.7)):
    assert abs(t90 / (t90 + k1) - 0.9) < 1e-12
assert round(3 / 4.2, 2) == 0.71 and round(10 / 11.2, 2) == 0.89
# numbers quoted in the article's text and worked problems
assert round(pois(0, lam1), 4) == 0.8176 and round(pois(1, lam1), 4) == 0.1647
assert 7.5e-8 < tail6 / n_docs < 8.5e-8
assert (round(pi_, 4), round(a_, 4), round(b_, 4)) == (0.1205, 4.4067, 0.0628)
assert (round(e1, 5), round(n1, 5), round(e2, 5), round(n2, 5)) == (0.00648, 0.05188, 0.01427, 0.00163)
assert round(a_ / b_) == 70
assert (round(fl['p1'], 4), round(fl['p0'], 4), round(fl['l1'], 3), round(fl['l2'], 4)) == (0.7911, 0.0323, 5.485, 0.0044)
assert round(fl['wlim'], 3) == 4.732 and round(fl['wlim_exact'], 3) == 4.717
assert round(math.exp(fl['wlim']), 1) == 113.6
eps_f = math.exp(fl['l2'] - fl['l1'])
assert round(1 - fl['p0'], 4) == 0.9677 and round(1 - fl['p1'], 4) == 0.2089
assert round(fl['p0'] * eps_f + 1 - fl['p0'], 4) == 0.9679 and round(fl['p1'] * eps_f + 1 - fl['p1'], 4) == 0.2122
assert [round(x, 3) for x in fl['w'][1:4]] == [2.862, 4.712, 4.717]
assert [round(100 * x / fl['wlim_exact'], 1) for x in fl['w'][1:4]] == [60.7, 99.9, 100.0]
assert round(0.0360 * 5.485 + 0.9640 * 0.0044, 4) == 0.2017
steps = {t: (round(out[t]['w'][1], 2), round(out[t]['w'][2] - out[t]['w'][1], 2)) for t in TERMS}
print('   first and second steps of the weight:', steps)
assert steps == {'flutter': (2.86, 1.85), 'shock': (0.87, 1.67), 'heat': (1.00, 1.15), 'boundari': (0.81, 1.14)}
assert all(out[t]['w'][2] / out[t]['wlim_exact'] >= 0.93 for t in TERMS)
# tables of the page (posteriors, weights, limits), the EM trace, and the bound's properties
post_table = {'flutter': [0.000, 0.164, 0.996, 1.000, 1.000], 'shock': [0.002, 0.111, 0.898, 0.998, 1.000],
              'heat': [0.005, 0.222, 0.944, 0.999, 1.000], 'boundari': [0.009, 0.187, 0.856, 0.994, 1.000]}
for t, row in post_table.items():
    assert [round(x, 3) for x in out[t]['posterior'][:5]] == row, t
w_table = {'flutter': (11, 0.791, 0.032, [2.86, 4.71, 4.72], 4.73, 4.72),
           'shock': (10, 0.657, 0.117, [0.87, 2.54, 2.64], 2.67, 2.65),
           'heat': (23, 0.653, 0.167, [1.00, 2.14, 2.20], 2.23, 2.20),
           'boundari': (28, 0.728, 0.237, [0.81, 1.95, 2.08], 2.15, 2.09)}
for t, (nq, p1, p0, ws, lim38, limx) in w_table.items():
    o = out[t]
    assert (len(o['queries']), round(o['p1'], 3), round(o['p0'], 3)) == (nq, p1, p0), t
    assert [round(x, 2) for x in o['w'][1:4]] == ws and (round(o['wlim'], 2), round(o['wlim_exact'], 2)) == (lim38, limx), t
    assert o['wlim_exact'] < o['wlim'], t                       # the exact limit lies below the eq. 3.8 limit
    assert 0.65 <= o['p1'] <= 0.80 and o['p0'] < 0.25, t
assert out['flutter']['nrel'] == 75
assert (round(min(out[t]['p1'] for t in TERMS) * 100), round(max(out[t]['p1'] for t in TERMS) * 100)) == (65, 79)
assert (round(min(out[t]['p0'] for t in TERMS), 3), round(max(out[t]['p0'] for t in TERMS), 3)) == (0.032, 0.237)
# flutter at one occurrence, by hand
ea, na = fl['pi'] * pois(1, fl['l1']), (1 - fl['pi']) * pois(1, fl['l2'])
assert (round(ea, 5), round(na, 5), round(fl['l2'], 5), round(ea / (ea + na), 3)) == (0.00082, 0.00418, 0.00436, 0.164)
# EM trace rows of the page (iteration, pi, lambda_E, lambda_N, log-likelihood)
trace = {0: (0.1000, 1.007, 0.0614, -656.26), 1: (0.0766, 2.586, 0.0036, -434.93), 2: (0.0451, 4.450, 0.0010, -374.00),
         3: (0.0391, 5.113, 0.0015, -369.53), 4: (0.0375, 5.294, 0.0028, -368.08), 6: (0.0361, 5.463, 0.0042, -367.61),
         10: (0.0360, 5.485, 0.0044, -367.60)}
for h in fl['hist']:
    if h[0] in trace:
        assert (round(h[1], 4), round(h[2], 3), round(h[3], 4), round(h[4], 2)) == trace[h[0]], h[0]
# p0 = 0: unbounded; p1 = 1 as well: linear, w = tf log(lE / lN); p1 = 1, p0 > 0: finite limit
for t in TERMS:
    o = out[t]
    lin = [weight(k, 1.0, 0.0, o['l1'], o['l2']) for k in range(0, 8)]
    assert all(abs(lin[k] - k * math.log(o['l1'] / o['l2'])) < 1e-9 for k in range(8)), t
    unb = [weight(k, o['p1'], 0.0, o['l1'], o['l2']) for k in range(0, 15)]
    steps_ = [b - a for a, b in zip(unb, unb[1:])]
    assert abs(steps_[-1] - math.log(o['l1'] / o['l2'])) < 1e-6 and unb[-1] > 2 * o['wlim'], t
    e = math.exp(o['l2'] - o['l1'])
    fin = math.log((o['p0'] * e + 1 - o['p0']) / (o['p0'] * e))
    assert abs(weight(25, 1.0, o['p0'], o['l1'], o['l2']) - fin) < 1e-6, t
print('   all asserts passed')
