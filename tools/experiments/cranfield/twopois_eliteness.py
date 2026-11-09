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
