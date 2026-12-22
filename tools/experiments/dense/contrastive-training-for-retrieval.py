"""Numbers for the library article contrastive-training-for-retrieval.

1. The three-passage batch, exactly: the softmax probabilities are rational numbers (the query vectors'
   coordinates are logarithms of integers), the losses are logarithms of rationals, and the gradient with
   respect to every score and every vector is worked in exact arithmetic, then checked against central
   finite differences and against PyTorch's automatic differentiation. The symmetric loss too.
2. The gradient through length normalization (cosine scores), checked the same two ways.
3. Temperature: the floor ln(1 + n exp(-2/tau)) of the loss with cosine scores; a batch of three Cranfield
   queries at tau = 1 and tau = 0.05; the share of the push that goes to the hardest negatives.
4. The pinned encoder on Cranfield as a fixed scorer: the loss, the probability of the positive, the size of
   the gradient and the bound ln(n + 1) - loss as the number of random negatives grows (30 seeds).
5. In-batch negatives: counts of encodings and scores; how often an in-batch negative is in fact relevant.
6. A toy training run (tools/experiments/dense/toytrain.py does the training and caches each run): the
   six-layer MiniLM before any sentence training, trained end to end on (title, abstract) pairs of the
   Cranfield abstracts with the loss of this article, and evaluated on Cranfield's 225 queries, which the
   training never sees. Number of negatives and temperature varied; seeds listed in toytrain.py.
7. Worked problems.

Parts 1 to 5 and 7 are deterministic or seeded and take about 2 minutes. Part 6 reads the cached runs; with
an empty cache it trains them all, which takes hours on a laptop processor (see toytrain.py). Every number
shown on the page is asserted here, and the last line checks that each appears on the page. Writes
data/contrastive-training-for-retrieval.json for the figure script.

Needs the repository environment (c:\\Dropbox\\omniverse-web\\.venv\\Scripts\\python.exe): PyTorch, NumPy,
ir_datasets, NLTK. Run from this directory.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import json  # noqa: E402
import math  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from fractions import Fraction as F  # noqa: E402
from pathlib import Path  # noqa: E402

import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import encode  # noqa: E402
import siteruns as R  # noqa: E402

chk = R.Checks()
out = {}
T0 = time.perf_counter()
ln = math.log


def show(title):
    print(f'\n== {title} ==')


def mean(xs):
    return R.fmean(xs)


def softmax_rows(S):
    S = S - S.max(axis=1, keepdims=True)
    E = np.exp(S)
    return E / E.sum(axis=1, keepdims=True)


def batch_loss(Q, P, tau=1.0, normalize=False):
    """Mean over the rows of -ln softmax(Q P^T / tau)[i, i]; with normalize, rows are scaled to length 1 first."""
    if normalize:
        Q = Q / np.linalg.norm(Q, axis=1, keepdims=True)
        P = P / np.linalg.norm(P, axis=1, keepdims=True)
    Pr = softmax_rows(Q @ P.T / tau)
    return float(-np.log(np.diag(Pr)).mean())


def finite_diff(f, X, h=1e-6):
    G = np.zeros_like(X)
    for idx in np.ndindex(*X.shape):
        Xp, Xm = X.copy(), X.copy()
        Xp[idx] += h
        Xm[idx] -= h
        G[idx] = (f(Xp) - f(Xm)) / (2 * h)
    return G


# ---- 1. The three-passage batch, exactly --------------------------------------------------------------------
show('1. Three queries, three passages, tau = 1, dot-product scores')
# exp of each coordinate of each query vector, so that exp(q . p) is rational for integer p
EXPQ = [(F(2), F(3)), (F(4), F(1, 2)), (F(1), F(3))]
PINT = [(1, 1), (1, 0), (0, 1)]
B = 3
expS = [[EXPQ[i][0] ** PINT[j][0] * EXPQ[i][1] ** PINT[j][1] for j in range(B)] for i in range(B)]
print('   exp(scores):', [[str(x) for x in row] for row in expS])
assert expS == [[6, 2, 3], [2, 4, F(1, 2)], [3, 1, 3]]
Pr = [[x / sum(row) for x in row] for row in expS]
print('   probabilities:', [[str(x) for x in row] for row in Pr])
assert Pr == [[F(6, 11), F(2, 11), F(3, 11)], [F(4, 13), F(8, 13), F(1, 13)], [F(3, 7), F(1, 7), F(3, 7)]]
loss_i = [-ln(float(Pr[i][i])) for i in range(B)]
for v, s, what in zip(loss_i, ('0.606', '0.486', '0.847'), ('ln(11/6)', 'ln(13/8)', 'ln(7/3)')):
    chk(v, s, f'loss of query: {what}')
prod = F(11, 6) * F(13, 8) * F(7, 3)
assert prod == F(1001, 144)
Lbatch = ln(float(prod)) / 3
chk(Lbatch, '0.646', 'batch loss (1/3) ln(1001/144)')
chk(ln(3), '1.099', 'ln 3, the loss of a uniform guess among three')
# gradient with respect to the scores: G = (Pr - I) / B
G = [[(Pr[i][j] - (1 if i == j else 0)) for j in range(B)] for i in range(B)]
assert G[0] == [F(-5, 11), F(2, 11), F(3, 11)] and G[1] == [F(4, 13), F(-5, 13), F(1, 13)]
assert G[2] == [F(3, 7), F(1, 7), F(-4, 7)]
assert all(sum(row) == 0 for row in G)
# gradient of each query's own loss with respect to its vector: sum_j G_ij p_j (exact)
gq = [tuple(sum(G[i][j] * PINT[j][k] for j in range(B)) for k in range(2)) for i in range(B)]
print('   dL_i/dq_i:', [tuple(str(x) for x in g) for g in gq])
assert gq == [(F(-3, 11), F(-2, 11)), (F(-1, 13), F(5, 13)), (F(4, 7), F(-1, 7))]
# the same as "expected passage minus positive passage"
for i in range(B):
    ebar = tuple(sum(Pr[i][j] * PINT[j][k] for j in range(B)) for k in range(2))
    assert tuple(ebar[k] - PINT[i][k] for k in range(2)) == gq[i]
assert tuple(sum(Pr[2][j] * PINT[j][k] for j in range(B)) for k in range(2)) == (F(4, 7), F(6, 7))
# numeric versions, checked two ways
Q = np.array([[ln(float(a)), ln(float(b))] for a, b in EXPQ])
P = np.array(PINT, dtype=float)
print('   Q =', np.round(Q, 4).tolist())
for v, s in ((ln(2), '0.693'), (ln(3), '1.099'), (ln(4), '1.386')):
    chk(v, s, 'a logarithm among the coordinates')
Gm = np.array([[float(x) for x in row] for row in G]) / B
gQ = Gm @ P                       # d(batch loss)/dQ
gP = Gm.T @ Q                     # d(batch loss)/dP
assert abs(batch_loss(Q, P) - Lbatch) < 1e-12
fdQ = finite_diff(lambda X: batch_loss(X, P), Q)
fdP = finite_diff(lambda X: batch_loss(Q, X), P)
print('   max |analytic - finite difference|:', float(np.abs(gQ - fdQ).max()), float(np.abs(gP - fdP).max()))
assert np.abs(gQ - fdQ).max() < 1e-8 and np.abs(gP - fdP).max() < 1e-8
import torch  # noqa: E402
torch.set_num_threads(4)
tQ = torch.tensor(Q, dtype=torch.float64, requires_grad=True)
tP = torch.tensor(P, dtype=torch.float64, requires_grad=True)
tl = torch.nn.functional.cross_entropy(tQ @ tP.T, torch.arange(B))
tl.backward()
print('   max |analytic - autograd|:', float(np.abs(gQ - tQ.grad.numpy()).max()), float(np.abs(gP - tP.grad.numpy()).max()))
assert abs(float(tl) - Lbatch) < 1e-12
assert np.abs(gQ - tQ.grad.numpy()).max() < 1e-12 and np.abs(gP - tP.grad.numpy()).max() < 1e-12
print('   d(batch)/dP =', np.round(gP, 4).tolist())
for (i, k), s in zip(((0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)),
                     ('0.037', '-0.081', '-0.136', '0.208', '0.099', '-0.127')):
    chk(float(gP[i, k]), s, f'd(batch loss)/dp_{i + 1}, coordinate {k + 1}')
# one step of gradient descent with learning rate 1 on every vector
Q1, P1 = Q - gQ, P - gP
L1 = batch_loss(Q1, P1)
Pr1 = softmax_rows(Q1 @ P1.T)
print('   after one step (rate 1): loss', round(L1, 4), 'diagonal', np.round(np.diag(Pr1), 4).tolist())
chk(L1, '0.497', 'batch loss after one gradient step of rate 1')
for i, s in enumerate(('0.583', '0.752', '0.514')):
    chk(float(Pr1[i, i]), s, f'probability of the positive of query {i + 1} after the step')
for i, s in enumerate(('0.545', '0.615', '0.429')):
    chk(float(Pr[i][i]), s, f'probability of the positive of query {i + 1} before the step')
# the symmetric loss: classify the query given the passage (softmax over columns)
col = [[expS[i][j] / sum(expS[k][j] for k in range(B)) for j in range(B)] for i in range(B)]
assert [col[j][j] for j in range(B)] == [F(6, 11), F(4, 7), F(6, 13)]
Lcol = ln(float(F(11, 6) * F(7, 4) * F(13, 6))) / 3
assert F(11, 6) * F(7, 4) * F(13, 6) == F(1001, 144)
chk(Lcol, '0.646', 'passage-to-query batch loss')
out['toy'] = {'Q': Q.tolist(), 'P': P.tolist(), 'gQ': gQ.tolist(), 'gP': gP.tolist()}

# ---- 2. Through length normalization ----------------------------------------------------------------------
show('2. The gradient through length normalization')
tau = 0.5


def unit_rows(X):
    return X / np.linalg.norm(X, axis=1, keepdims=True)


def grad_normalized(U, Gx):
    """Gradient with respect to raw rows U of a loss whose gradient with respect to the unit rows is Gx:
    (I - x x^T) g / |u| for each row."""
    nrm = np.linalg.norm(U, axis=1, keepdims=True)
    X = U / nrm
    return (Gx - X * np.sum(Gx * X, axis=1, keepdims=True)) / nrm


Xq, Xp = unit_rows(Q), unit_rows(P)
Prn = softmax_rows(Xq @ Xp.T / tau)
Gn = (Prn - np.eye(B)) / (B * tau)
gQn = grad_normalized(Q, Gn @ Xp)
gPn = grad_normalized(P, Gn.T @ Xq)
f = lambda Qx, Px: batch_loss(Qx, Px, tau, normalize=True)
assert np.abs(gQn - finite_diff(lambda X: f(X, P), Q)).max() < 1e-8
assert np.abs(gPn - finite_diff(lambda X: f(Q, X), P)).max() < 1e-8
tQ = torch.tensor(Q, dtype=torch.float64, requires_grad=True)
tP = torch.tensor(P, dtype=torch.float64, requires_grad=True)
tl = torch.nn.functional.cross_entropy(
    torch.nn.functional.normalize(tQ, dim=1) @ torch.nn.functional.normalize(tP, dim=1).T / tau, torch.arange(B))
tl.backward()
assert np.abs(gQn - tQ.grad.numpy()).max() < 1e-12 and np.abs(gPn - tP.grad.numpy()).max() < 1e-12
# the gradient is orthogonal to the vector it belongs to: scaling a vector does not change a cosine
assert np.abs(np.sum(gQn * Q, axis=1)).max() < 1e-12 and np.abs(np.sum(gPn * P, axis=1)).max() < 1e-12
print('   cosine scores, tau = 0.5: loss', round(f(Q, P), 4), '; gradients agree with finite differences and autograd;',
      'each gradient is orthogonal to its vector')
print('   cosines:', np.round(Xq @ Xp.T, 4).tolist())

# ---- 3. Temperature ---------------------------------------------------------------------------------------------
show('3. Temperature')


def floor(n, tau):
    return math.log1p(n * math.exp(-2 / tau))


for n, tau_, s in ((1023, 1.0, '4.94'), (1023, 0.5, '2.98'), (1023, 0.2, '0.0454'), (1023, 0.1, '0.00000211'),
                   (127, 1.0, '2.90'), (2, 1.0, '0.240')):
    chk(floor(n, tau_), s, f'floor of the loss, n = {n}, tau = {tau_}')
chk(ln(1024), '6.93', 'ln 1024')
chk(ln(128), '4.85', 'ln 128')
assert 4.0e-15 < 1023 * math.exp(-40) < 4.5e-15 and 4.2e-18 < math.exp(-40) < 4.3e-18
chk(math.exp(-2), '0.1353', 'e^-2')
chk(1 + 1023 * math.exp(-2), '139.4', '1 + 1023 e^-2')
chk(100 * math.exp(-floor(1023, 1.0)), '0.7', 'largest P0 at tau = 1, percent')
chk.text('20', 'the scale 1/tau of the pinned model')
# the floor is attained by cos = 1 for the positive and -1 for every negative, and nothing does better
rng = np.random.default_rng(0)
for _ in range(200):
    n = int(rng.integers(1, 40))
    t_ = float(rng.choice([1.0, 0.5, 0.2, 0.1]))
    c = rng.uniform(-1, 1, size=n + 1)
    loss = -c[0] / t_ + math.log(np.exp(c / t_).sum())
    assert loss >= floor(n, t_) - 1e-12
# three Cranfield queries with one relevant abstract each
C = R.cran()
cv = encode.cranfield_vectors()
ct = encode.cranfield_texts()
doc_ids, qid_list = cv['doc_ids'], cv['query_ids']
drow = {d: i for i, d in enumerate(doc_ids)}
qrow = {q: i for i, q in enumerate(qid_list)}
D = cv['docs'].astype(np.float64)
Qv = cv['queries'].astype(np.float64)
BATCH3 = (('185', '856'), ('1', '184'), ('3', '5'))
for q, d in BATCH3:
    assert C.qrels[q].get(d, 0) > 0, (q, d, C.qrels[q])
    print(f'   query {q}: {ct["query_texts"][qrow[q]][:90]!r}; abstract {d} (grade {C.qrels[q][d]}): '
          f'{ct["doc_texts"][drow[d]][:60]!r}')
S3 = Qv[[qrow[q] for q, _ in BATCH3]] @ D[[drow[d] for _, d in BATCH3]].T
print('   cosines:', np.round(S3, 3).tolist())
real = {}
for t_ in (1.0, 0.05):
    Pr3 = softmax_rows(S3 / t_)
    real[t_] = (float(-np.log(np.diag(Pr3)).mean()), np.diag(Pr3).tolist())
    print(f'   tau = {t_}: batch loss {real[t_][0]:.4f}, probabilities of the positives {np.round(np.diag(Pr3), 4).tolist()}')
for (i, j), s in zip(((0, 0), (0, 1), (0, 2), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (2, 2)),
                     ('0.751', '0.200', '0.143', '0.217', '0.653', '0.304', '0.155', '0.201', '0.605')):
    chk(float(S3[i, j]), s, f'cosine, row {i + 1} column {j + 1} of the Cranfield batch')
chk(real[1.0][0], '0.814', 'Cranfield batch loss at tau = 1')
chk(real[0.05][0], '0.0005', 'Cranfield batch loss at tau = 0.05')
for i, s in enumerate(('0.471', '0.425', '0.434')):
    chk(real[1.0][1][i], s, f'probability of positive {i + 1} at tau = 1')
# the same batch with query 3 replaced by query 2 and its relevant abstract 12, which is also relevant to query 1
FN3 = (('185', '856'), ('1', '184'), ('2', '12'))
assert C.qrels['1'].get('12', 0) > 0 and C.qrels['2'].get('184', 0) > 0 and C.qrels['2'].get('12', 0) > 0
Sf = Qv[[qrow[q] for q, _ in FN3]] @ D[[drow[d] for _, d in FN3]].T
Pf = softmax_rows(Sf / 0.05)
print('   false-negative batch cosines:', np.round(Sf, 3).tolist(), 'P:', np.round(Pf, 3).tolist(),
      'loss', round(float(-np.log(np.diag(Pf)).mean()), 4))
chk(float(Sf[1, 2]), '0.595', 'cosine of query 1 and abstract 12')
chk(float(Pf[1, 1]), '0.763', 'P of the positive of query 1 in the false-negative batch')
chk(float(Pf[1, 2]), '0.237', 'P of abstract 12 for query 1')
chk(float(-np.log(np.diag(Pf)).mean()), '0.091', 'loss of the false-negative batch')
fn_batch = {'cos': Sf.tolist(), 'P': Pf.tolist(), 'loss': float(-np.log(np.diag(Pf)).mean())}
out['batch3'] = {'cos': S3.tolist(), 'loss': {str(k): v[0] for k, v in real.items()}}

# the share of the push on the negatives that goes to the hardest ones, over all relevant pairs
qids = sorted(C.queries, key=int)
pairs = [(qrow[q], drow[d]) for q in qids for d, g in sorted(C.qrels[q].items(), key=lambda x: int(x[0])) if g > 0]
chk(len(pairs), '1,612', 'relevant query-abstract pairs')
relset = {q: {drow[d] for d, g in C.qrels[q].items() if g > 0} for q in qids}
qid_of_row = {qrow[q]: q for q in qids}
SALL = Qv @ D.T                                       # 225 x 1400 cosines
TAUS = (1.0, 0.5, 0.2, 0.1, 0.05, 0.02, 0.01)
temp_rows = []
for t_ in TAUS:
    neff, top1, losses, ppos = [], [], [], []
    for qi, di in pairs:
        s = SALL[qi] / t_
        neg = np.ones(1400, dtype=bool)
        neg[list(relset[qid_of_row[qi]])] = False          # negatives: the abstracts not judged relevant
        w = np.exp(s[neg] - s[neg].max())
        w /= w.sum()
        neff.append(1.0 / float(np.sum(w * w)))
        top1.append(float(w.max()))
        z = np.concatenate(([s[di]], s[neg]))
        z -= z.max()
        p = np.exp(z) / np.exp(z).sum()
        losses.append(-math.log(p[0]))
        ppos.append(float(p[0]))
    temp_rows.append({'tau': t_, 'neff': float(np.median(neff)), 'top1': float(np.median(top1)),
                      'loss': mean(losses), 'ppos': mean(ppos)})
    print(f'   tau {t_:5.2f}: effective number of negatives (median) {np.median(neff):8.1f}; share of the hardest '
          f'{np.median(top1):.3f}; mean loss {mean(losses):.3f}; mean P(positive) {mean(ppos):.3f}')
tshown = {1.0: ('1,371.7', '0.001', '6.98'), 0.5: ('1,317.9', '0.002', '6.74'), 0.2: ('987.4', '0.005', '6.11'),
          0.1: ('319.2', '0.024', '5.36'), 0.05: ('18.1', '0.185', '5.20'), 0.02: ('1.6', '0.770', '9.25'),
          0.01: ('1.1', '0.969', '17.75')}
for r in temp_rows:
    a, b, c = tshown[r['tau']]
    chk(r['neff'], a, f'effective negatives at tau {r["tau"]}')
    chk(r['top1'], b, f'share of the hardest negative at tau {r["tau"]}')
    chk(r['loss'], c, f'mean loss against all negatives at tau {r["tau"]}')
out['temperature'] = temp_rows
nneg = [1400 - len(relset[qid_of_row[qi]]) for qi, _ in pairs]
chk(int(np.median(nneg)), '1,391', 'median number of abstracts not judged relevant')

# ---- 4. How many negatives? ---------------------------------------------------------------------------------------
show('4. The pinned encoder as a fixed scorer: loss against the number of random negatives (tau = 0.05)')
TAU = 0.05
NS = (1, 3, 7, 15, 31, 63, 127, 255, 511, 1023)
neg_pool = {q: np.array(sorted(set(range(1400)) - relset[q])) for q in qids}
by_n = {n: {'loss': [], 'ppos': [], 'bound': [], 'gnorm': [], 'easy': []} for n in NS}
for seed in range(30):
    rng = np.random.default_rng(seed)
    acc = {n: [[], [], [], []] for n in NS}
    for qi, di in pairs:
        pool = neg_pool[qid_of_row[qi]]
        perm = rng.permutation(len(pool))[:NS[-1]]
        for n in NS:
            idx = pool[perm[:n]]                                   # nested samples: n = 3 extends n = 1, and so on
            z = np.concatenate(([SALL[qi, di]], SALL[qi, idx])) / TAU
            z -= z.max()
            p = np.exp(z)
            p /= p.sum()
            g = (p[1:] @ D[idx] - (1 - p[0]) * D[di]) / TAU         # dL/dq = (sum_j P_j p_j - p+) / tau
            acc[n][0].append(-math.log(p[0]))
            acc[n][1].append(float(p[0]))
            acc[n][2].append(float(np.linalg.norm(g)))
            acc[n][3].append(float(p[0] > 0.99))
    for n in NS:
        by_n[n]['loss'].append(mean(acc[n][0]))
        by_n[n]['ppos'].append(mean(acc[n][1]))
        by_n[n]['gnorm'].append(mean(acc[n][2]))
        by_n[n]['easy'].append(mean(acc[n][3]))
        by_n[n]['bound'].append(ln(n + 1) - mean(acc[n][0]))
neg_rows = []
print(f'   {"n":>5s}  loss (median [IQR])        P(positive)   |gradient|   share with P > 0.99   ln(n+1)   ln(n+1) - loss')
for n in NS:
    med = {k: R.median_iqr(v) for k, v in by_n[n].items()}
    neg_rows.append({'n': n, **{k: med[k] for k in med}})
    print(f'   {n:5d}  {med["loss"][0]:.3f} [{med["loss"][1]:.3f}, {med["loss"][2]:.3f}]   {med["ppos"][0]:.3f}       '
          f'{med["gnorm"][0]:7.3f}     {med["easy"][0]:.3f}               {ln(n + 1):.3f}    {med["bound"][0]:.3f}')
nshown = {1: ('0.200', '0.897', '2.29', '0.564', '0.493'), 7: ('0.795', '0.667', '6.27', '0.177', '1.284'),
          31: ('1.660', '0.431', '9.58', '0.041', '1.806'), 127: ('2.799', '0.234', '11.99', '0.006', '2.053'),
          1023: ('4.871', '0.061', '13.83', '0.000', '2.060')}
for r in neg_rows:
    if r['n'] in nshown:
        a, b, c, d, e = nshown[r['n']]
        chk(r['loss'][0], a, f'median loss with {r["n"]} random negatives')
        chk(r['ppos'][0], b, f'median P(positive) with {r["n"]} random negatives')
        chk(r['gnorm'][0], c, f'median gradient norm with {r["n"]} random negatives')
        chk(r['easy'][0], d, f'share of pairs with P(positive) > 0.99, {r["n"]} negatives')
        chk(r['bound'][0], e, f'ln(n + 1) - loss with {r["n"]} negatives')
chk(ln(2), '0.693', 'ln 2')
chk(ln(8), '2.079', 'ln 8')
chk(ln(32), '3.466', 'ln 32')
chk(ln(128), '4.852', 'ln 128')
chk(ln(1024), '6.931', 'ln 1024')
chk(neg_rows[0]['loss'][2] - neg_rows[0]['loss'][1], '0.022', 'interquartile range of the loss at n = 1 over 30 seeds')
out['negatives'] = neg_rows

# ---- 5. In-batch negatives ---------------------------------------------------------------------------------------
show('5. In-batch negatives')
for Bx, s1, s2, s3 in ((3, '9', '6', '12'), (128, '16,384', '256', '16,512'), (1024, '1,048,576', '2,048', '1,049,600')):
    chk(Bx * Bx, s1, f'scores in a batch of {Bx}')
    chk(2 * Bx, s2, f'texts encoded for a batch of {Bx}')
    chk(Bx * Bx + Bx, s3, f'texts encoded if each query had its own {Bx - 1} negatives, batch of {Bx}')
chk(F(128 * 128 + 128, 256), '64.5', 'ratio of encodings without and with sharing, B = 128')
chk(128 - 1, '127', 'negatives per query at B = 128')
chk(1024 - 1, '1,023', 'negatives per query at B = 1024')
# false negatives on Cranfield: one relevant abstract drawn for each of B distinct queries
by_q = {}
for qi, di in pairs:
    by_q.setdefault(qi, []).append(di)
qrows = sorted(by_q)
chk(len(qrows), '225', 'queries with a relevant abstract')
# exact: probability that the positive drawn for another query q' is relevant to q, q and q' uniform, q' != q
num = F(0)
for a in qrows:
    ra = relset[qid_of_row[a]]
    for b in qrows:
        if a != b:
            num += F(sum(1 for d in by_q[b] if d in ra), len(by_q[b]))
rho = num / (len(qrows) * (len(qrows) - 1))
print('   P(an in-batch negative is judged relevant) =', float(rho))
chk(100 * rho, '0.68', 'percent of in-batch negatives that are judged relevant')
fn = {Bx: [] for Bx in (8, 32, 128)}
for seed in range(30):
    rng = np.random.default_rng(seed)
    for Bx in fn:
        hit = 0
        for _ in range(2000):
            qs = rng.choice(len(qrows), size=Bx, replace=False)
            ds = [by_q[qrows[i]][rng.integers(len(by_q[qrows[i]]))] for i in qs]
            hit += any(ds[j] in relset[qid_of_row[qrows[i]]] for a, i in enumerate(qs) for j in range(Bx) if j != a)
        fn[Bx].append(hit / 2000)
for Bx, s in ((8, '0.263'), (32, '0.996'), (128, '1.000')):
    med = R.median_iqr(fn[Bx])
    print(f'   batches of {Bx}: share with at least one false negative {med[0]:.3f} [{med[1]:.3f}, {med[2]:.3f}]; '
          f'expected false negatives per batch {float(Bx * (Bx - 1) * rho):.2f}')
    if Bx < 128:
        chk(med[0], s, f'share of batches of {Bx} with a false negative')
chk(8 * 7 * rho, '0.38', 'expected false negatives in a batch of 8')
chk(32 * 31 * rho, '6.8', 'expected false negatives in a batch of 32')
chk(128 * 127 * rho, '111', 'expected false negatives in a batch of 128')
out['false_negatives'] = {'rho': float(rho), **{str(k): R.median_iqr(v) for k, v in fn.items()}}

assert 0.8 < 127 * float(rho) < 0.9            # 'a little under one per query' at B = 128
# the opening's cosines before sentence training are computed by sentence-and-passage-encoders.py
enc = json.loads((HERE / 'data' / 'sentence-and-passage-encoders.json').read_text(encoding='utf-8'))['geometry']['untuned/mean']
chk(enc['rel'], '0.835', 'mean cosine of a query and its relevant abstracts, before sentence training')
chk(enc['nonrel'], '0.832', 'the same with the other abstracts')

# the same checkpoint as a retriever at 256 word pieces (previous article), for the note on the toy run's baseline
encr = json.loads((HERE / 'data' / 'sentence-and-passage-encoders.json').read_text(encoding='utf-8'))['retrieval']['untuned/mean']
chk(encr['ndcg10'], '0.034', 'untrained MiniLM, mean pooling, 256 word pieces: nDCG@10')
chk(encr['r100'], '0.168', 'the same: recall@100')
# mutual information of query and relevant abstract when the 1,612 relevant pairs are equally likely
import collections  # noqa: E402
rel_named = [(q, d) for q in qids for d, g in C.qrels[q].items() if g > 0]
n_q = collections.Counter(q for q, _ in rel_named)
n_d = collections.Counter(d for _, d in rel_named)
NP = len(rel_named)
mi_cran = math.fsum(math.log((1 / n_q[q]) / (n_d[d] / NP)) for q, d in rel_named) / NP
print('   mutual information of Cranfield relevant pairs (uniform over pairs):', round(mi_cran, 4), 'nats')
chk(mi_cran, '4.35', 'mutual information of query and relevant abstract, nats')

# ---- 6. The toy training run ------------------------------------------------------------------------------------
show('6. Toy training: MiniLM before sentence training, (title, abstract) pairs, evaluated on the 225 queries')
import toytrain  # noqa: E402
if os.environ.get('DENSE_DRAFT') and toytrain.missing(toytrain.load()):
    toy = toytrain.load()           # drafting: report what there is
else:
    toy = toytrain.results()        # trains whatever is missing; see toytrain.py
out['toytrain'] = toy
base = toy['baseline']
print(f'   {toy["pairs"]} pairs; before training: nDCG@10 {base["ndcg10"]:.4f}, recall@100 {base["r100"]:.4f}')
tsum = {}
for c, runs_c in toy['runs'].items():
    tsum[c] = {k: R.median_iqr([r[k] for r in runs_c]) for k in ('loss_first', 'loss_last5', 'ndcg10', 'r100')}
    print(f'   {c:5s} {len(runs_c)} seeds: loss {tsum[c]["loss_first"][0]:.3f} -> {tsum[c]["loss_last5"][0]:.3f}; nDCG@10 '
          f'{tsum[c]["ndcg10"][0]:.4f} [{tsum[c]["ndcg10"][1]:.4f}, {tsum[c]["ndcg10"][2]:.4f}] min '
          f'{min(r["ndcg10"] for r in runs_c):.4f} max {max(r["ndcg10"] for r in runs_c):.4f}; recall@100 '
          f'{tsum[c]["r100"][0]:.4f} [{tsum[c]["r100"][1]:.4f}, {tsum[c]["r100"][2]:.4f}]')
by_seed = {c: {r['seed']: r for r in toy['runs'][c]} for c in toy['runs']}
common = sorted(set(by_seed['all']) & set(by_seed['one']) & set(by_seed['tau1']))
wins_all_one = sum(by_seed['all'][s_]['ndcg10'] > by_seed['one'][s_]['ndcg10'] for s_ in common)
wins_all_base = sum(by_seed['all'][s_]['ndcg10'] > base['ndcg10'] for s_ in common)
wins_one_base = sum(by_seed['one'][s_]['ndcg10'] > base['ndcg10'] for s_ in common)
wins_tau_base = sum(by_seed['tau1'][s_]['ndcg10'] > base['ndcg10'] for s_ in common)
dd = [by_seed['all'][s_]['ndcg10'] - by_seed['one'][s_]['ndcg10'] for s_ in common]
print(f'   {len(common)} common seeds; all > one in {wins_all_one}; all > base in {wins_all_base}; one > base in '
      f'{wins_one_base}; tau1 > base in {wins_tau_base}; median all - one {np.median(dd):.4f}')
assert len(common) == 30 and all(len(v) == 30 for v in toy['runs'].values()) and toy['pairs'] == 1392
chk.text('1,392', 'title-abstract pairs')
chk(toytrain.BATCH * toytrain.STEPS, '320', 'pairs seen in a run')
chk(base['ndcg10'], '0.084', 'nDCG@10 before training')
chk(base['r100'], '0.263', 'recall@100 before training')
# The cut alone: the untrained checkpoint evaluated by toytrain.evaluate at 64 word pieces (the toy runs' cut) and at
# 256 (the previous article's), and the pinned trained encoder at both cuts (not cached: encoded here, about 2 minutes).
_t0 = time.perf_counter()
_fresh = toytrain.fresh_model()
_saved_len = toytrain.LEN_EVAL
cut = {}
for L_ in (64, 256):
    toytrain.LEN_EVAL = L_
    cut['untrained', L_] = toytrain.evaluate(_fresh)
toytrain.LEN_EVAL = _saved_len
del _fresh


def _pinned_at(L_):
    m_ = encode.model(max_len=L_)
    Dx = m_.encode(ct['doc_texts'], batch_size=32, normalize_embeddings=True).astype(np.float64)
    Qx = m_.encode(ct['query_texts'], batch_size=32, normalize_embeddings=True).astype(np.float64)
    nd_, rc_ = [], []
    for q in sorted(C.queries, key=int):
        rank = [doc_ids[i] for i in np.argsort(-(Dx @ Qx[qrow[q]]), kind='stable')[:1000]]
        nd_.append(R.ndcg_cran(rank, C.qrels[q], 10))
        rc_.append(R.recall_cran(rank, C.qrels[q], 100))
    return R.fmean(nd_), R.fmean(rc_), Qx


for L_ in (64, 256):
    *cut['pinned', L_], _Qx = _pinned_at(L_)
    if L_ == 256:
        assert np.abs(_Qx - Qv).max() < 1e-4          # the same vectors as the cache: the same pipeline
for k_, v_ in cut.items():
    print(f'   {k_[0]} checkpoint at {k_[1]} word pieces: nDCG@10 {v_[0]:.4f}, recall@100 {v_[1]:.4f}')
print(f'   ({time.perf_counter() - _t0:.0f} s)')
assert abs(cut['untrained', 64][0] - base['ndcg10']) < 1e-6 and abs(cut['untrained', 64][1] - base['r100']) < 1e-6
chk(cut['untrained', 256][0], '0.034', 'untrained, 256 word pieces, by the toy runs evaluation: nDCG@10')
chk(cut['untrained', 256][1], '0.168', 'the same: recall@100')
chk(cut['pinned', 256][0], '0.382', 'pinned encoder at 256 word pieces: nDCG@10')
chk(cut['pinned', 64][0], '0.357', 'pinned encoder at 64 word pieces, the toy runs cut: nDCG@10')
out['cut'] = {f'{a}|{b}': list(v) for (a, b), v in cut.items()}
toy_shown = {'all': ('2.49', '1.45', ('0.152', '0.147', '0.157'), ('0.444', '0.438', '0.457')),
             'one': ('0.56', '0.33', ('0.131', '0.127', '0.136'), ('0.391', '0.374', '0.406')),
             'tau1': ('2.76', '2.58', ('0.071', '0.066', '0.076'), ('0.249', '0.236', '0.266'))}
for c, (l0, l1, nd, rc) in toy_shown.items():
    chk(tsum[c]['loss_first'][0], l0, f'{c}: median loss at step 1')
    chk(tsum[c]['loss_last5'][0], l1, f'{c}: median loss over the last 5 steps')
    for v, sh in zip(tsum[c]['ndcg10'], nd):
        chk(v, sh, f'{c}: nDCG@10 median or quartile')
    for v, sh in zip(tsum[c]['r100'], rc):
        chk(v, sh, f'{c}: recall@100 median or quartile')
chk(min(r['ndcg10'] for r in toy['runs']['all']), '0.134', 'lowest run with 15 negatives')
chk(max(r['ndcg10'] for r in toy['runs']['all']), '0.166', 'highest run with 15 negatives')
chk(max(r['ndcg10'] for r in toy['runs']['one']), '0.149', 'highest run with one negative')
assert wins_all_one == 30 and wins_all_base == 30 and wins_one_base == 30 and wins_tau_base == 1
chk(30 - wins_tau_base, '29', 'seeds in which raw-cosine training ends below the untrained network')
chk(float(np.median(dd)), '0.018', 'median paired difference, 15 negatives minus one')
chk(min(dd), '0.006', 'smallest paired difference')
chk(max(dd), '0.051', 'largest paired difference')
chk(math.log1p(15 * math.exp(-2)), '1.11', 'floor of the loss with 15 negatives at tau = 1')
chk(ln(16), '2.77', 'ln 16')

# ---- 7. Worked problems ---------------------------------------------------------------------------------------------
show('7. Worked problems')
# Problem 1: one query, scores 2, 1, 0 and -1 (positive first), tau = 1 and tau = 1/2
for t_, sp, sl, sw in ((1.0, '0.644', '0.440', '0.665'), (0.5, '0.865', '0.145', '0.867')):
    z = np.array([2.0, 1.0, 0.0, -1.0]) / t_
    p = np.exp(z) / np.exp(z).sum()
    chk(float(p[0]), sp, f'P(positive), tau = {t_}')
    chk(-math.log(p[0]), sl, f'loss, tau = {t_}')
    chk(float(p[1] / p[1:].sum()), sw, f'share of the push on the hardest negative, tau = {t_}')
e = [math.exp(x) for x in (2, 1, 0, -1)]
chk(e[0], '7.389', 'e^2')
chk(e[1], '2.718', 'e')
chk(e[3], '0.368', '1/e')
chk(math.fsum(e), '11.475', 'sum of the four exponentials')
e2 = [math.exp(x) for x in (4, 2, 0, -2)]
chk(e2[0], '54.598', 'e^4')
chk(e2[3], '0.135', 'e^-2')
chk(math.fsum(e2), '63.123', 'sum at tau = 1/2')
# Problem 2: the optimal score is the log density ratio: a two-passage universe, checked by minimizing numerically
# P(p | q) for the positive: (0.8, 0.2); noise distribution (0.5, 0.5); one negative (n = 1).
pd, pn = np.array([0.8, 0.2]), np.array([0.5, 0.5])


def expected_loss(delta):
    """Expected two-way InfoNCE loss when s(q, p_1) - s(q, p_2) = delta: positive from pd, negative from pn."""
    s = np.array([delta, 0.0])
    tot = 0.0
    for a in range(2):
        for b in range(2):
            tot += pd[a] * pn[b] * -math.log(math.exp(s[a]) / (math.exp(s[a]) + math.exp(s[b])))
    return tot


grid = np.linspace(0, 3, 30001)
best = grid[int(np.argmin([expected_loss(x) for x in grid]))]
print('   minimizing difference of scores:', round(float(best), 4), '; ln(0.8/0.2) =', round(ln(4), 4))
assert abs(best - ln(4)) < 1e-3
chk(ln(4), '1.386', 'ln 4, the optimal difference of the two scores')
chk(expected_loss(ln(4)), '0.597', 'expected loss at the optimum')
chk(expected_loss(0.0), '0.693', 'expected loss with equal scores')
chk(ln(2) - expected_loss(ln(4)), '0.096', 'ln 2 minus the optimal loss')
mi = float(np.sum(pd * np.log(pd / pn)))
chk(mi, '0.193', 'the divergence of the positive distribution from the noise distribution')
# Problem 3: the floor for the batch of the pinned model's training (B = 1024, tau = 0.05) is asserted in part 3.
# Problem 4: query 3 alone takes one step of rate 1 on the batch loss
q3 = Q[2] - gQ[2]
assert abs(gQ[2][0] - 4 / 21) < 1e-12 and abs(gQ[2][1] + 1 / 21) < 1e-12
sc = P @ q3
assert abs(sc[0] - (ln(3) - 3 / 21)) < 1e-12 and abs(sc[1] + 4 / 21) < 1e-12 and abs(sc[2] - (ln(3) + 1 / 21)) < 1e-12
chk(float(sc[2] - sc[0]), '0.190', 'margin of the positive over passage 1 after the step')

(HERE / 'data').mkdir(exist_ok=True)
(HERE / 'data' / 'contrastive-training-for-retrieval.json').write_text(json.dumps(out, indent=0), encoding='utf-8')
print(f'\nwrote data/contrastive-training-for-retrieval.json; {time.perf_counter() - T0:.0f} s')
# ---- Checks added in the revision of December 2026 (after the JSON is written, so earlier output is unchanged) ----
# Rows n = 255 and 511 of the table of random negatives
for r in neg_rows:
    if r['n'] in (255, 511):
        a, b, c, d, e = {255: ('3.446', '0.159', '12.83', '0.002', '2.099'),
                         511: ('4.138', '0.102', '13.43', '0.001', '2.100')}[r['n']]
        chk(r['loss'][0], a, f'median loss with {r["n"]} random negatives')
        chk(r['ppos'][0], b, f'median P(positive) with {r["n"]} random negatives')
        chk(r['gnorm'][0], c, f'median gradient norm with {r["n"]} random negatives')
        chk(r['easy'][0], d, f'share of pairs with P(positive) > 0.99, {r["n"]} negatives')
        chk(r['bound'][0], e, f'ln(n + 1) - loss with {r["n"]} negatives')
chk(ln(256), '5.545', 'ln 256')
chk(ln(512), '6.238', 'ln 512')
# Quartiles of the share of batches with a false negative
for Bx, lo, hi in ((8, '0.258', '0.272'), (32, '0.995', '0.997')):
    med = R.median_iqr(fn[Bx])
    chk(med[1], lo, f'lower quartile, batches of {Bx}')
    chk(med[2], hi, f'upper quartile, batches of {Bx}')
# The false-negative batch: query 2's positive, and exactly 3 of the 6 in-batch negatives judged relevant
assert C.qrels['2'].get('856', 0) > 0 and C.qrels['2'].get('184', 0) > 0
chk(float(Pf[2, 2]), '0.998', 'P of the positive of query 2 in the false-negative batch')
n_false = sum(1 for i, (q, _) in enumerate(FN3) for j, (_, d) in enumerate(FN3) if i != j and C.qrels[q].get(d, 0) > 0)
assert n_false == 3, n_false
# The sign test on the paired seeds, 15 negatives against one: two-sided, 30 wins of 30
assert wins_all_one == 30
p_sign = 2 * 0.5 ** wins_all_one
assert p_sign == 2 ** -29
chk(p_sign * 1e9, '1.9', 'two-sided sign-test p, times 10^9')
# Prose forms of table values
chk(100 * neg_rows[0]['easy'][0], '56.4', 'percent of pairs with P(positive) > 0.99, one negative')
chk(100 * [r for r in neg_rows if r['n'] == 127][0]['easy'][0], '0.6', 'the same with 127 negatives')
chk(100 * [r for r in temp_rows if r['tau'] == 0.01][0]['top1'], '97', 'percent of the push on the hardest negative at tau 0.01')

chk.done('contrastive-training-for-retrieval')
