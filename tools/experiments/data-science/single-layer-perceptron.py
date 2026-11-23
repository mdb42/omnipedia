"""Numbers for the Library article single-layer-perceptron.

1. The AND function: why no line through the origin works, and the perceptron learning rule traced
   by hand from w = (0, 0), b = 0 with learning rate 1 and 0/1 labels (predict 1 when z >= 0),
   visiting the four inputs in the order (0,0), (0,1), (1,0), (1,1). Every update is printed.
2. The convergence bound (R / gamma)^2 checked on two separable problems:
   - AND, with the bias absorbed as a constant input 1;
   - Fisher's iris data (sklearn.datasets.load_iris), setosa (+1) against the other two species
     (-1), petal length and petal width in cm, raw and centred.
   gamma is the largest margin of a unit vector through the origin of the augmented space,
   found by solving min ||w||^2 subject to y_i w.x_i >= 1 (gamma = 1 / ||w||) with SLSQP.
   The perceptron (+-1 form, w <- w + y x on a mistake, started at 0) is run in 30 random
   orders (seeds 0-29), each epoch a fresh shuffle, until an epoch without mistakes; the number of
   mistakes (updates) is reported as median, IQR and maximum.
3. XOR: the rule run for 1,000 epochs never finishes an epoch without a mistake; the weights
   revisit the same values (the cycle is found and its length printed).
4. The breast cancer data (Wolberg et al., 1993): 30 stratified splits (70% training, 30% test,
   seeds 0-29), inputs standardized on the training part. Is the training part linearly
   separable (hard-margin LP feasibility)? Test accuracy of the plain perceptron (own code, 100
   epochs, final weights), the averaged perceptron (own code, 100 epochs), scikit-learn's
   Perceptron (defaults, random_state = seed) and logistic regression (scikit-learn default,
   L2 with C = 1); median and IQR over the 30 splits.
5. The update of stochastic gradient descent on the log loss against the perceptron's update,
   on one example.
Writes data/single-layer-perceptron.json for tools/figures/single-layer-perceptron.py.

Run: python tools/experiments/data-science/single-layer-perceptron.py
"""
import os
import sys
import warnings

import numpy as np
from scipy.optimize import linprog, minimize
from sklearn.datasets import load_breast_cancer, load_iris
from sklearn.linear_model import LogisticRegression, Perceptron
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402

out = {}


def med_iqr(a):
    a = np.asarray(a, float)
    q1, m, q3 = np.percentile(a, [25, 50, 75])
    return m, q1, q3


# ---------------------------------------------------------------- 1. AND
print('=== 1. AND ===')
X_and = np.array([[0, 0], [0, 1], [1, 0], [1, 1]], float)
y_and = np.array([0, 0, 0, 1])
print('Any line through the origin: z(0,0) = 0 for every w, so (0,0) is predicted 1 (z >= 0) -> AND impossible')

w = np.zeros(2)
b = 0.0
r = 1.0
trace = []
for epoch in range(1, 20):
    errors = 0
    for x, y in zip(X_and, y_and):
        z = w @ x + b
        yhat = int(z >= 0)
        row = {'epoch': epoch, 'x': x.tolist(), 'y': int(y), 'z': z, 'yhat': yhat,
               'w_before': w.tolist(), 'b_before': b}
        if yhat != y:
            errors += 1
            w = w + r * (y - yhat) * x
            b = b + r * (y - yhat)
        row['w_after'] = w.tolist()
        row['b_after'] = b
        trace.append(row)
    print(f'epoch {epoch}: errors {errors}, w = {w}, b = {b}')
    if errors == 0:
        break
for t in trace:
    print(f"  ep {t['epoch']} x={t['x']} y={t['y']} z={t['z']:+.0f} yhat={t['yhat']} "
          f"-> w={t['w_after']} b={t['b_after']:+.0f}")
updates_and = sum(1 for t in trace if t['yhat'] != t['y'])
print('updates:', updates_and, 'final', w, b)
out['and_trace'] = trace
out['and_final'] = {'w': w.tolist(), 'b': b, 'updates': updates_and, 'epochs': trace[-1]['epoch']}

# learning rate does not matter from zero
for r2 in (0.1, 0.5):
    w2, b2 = np.zeros(2), 0.0
    for epoch in range(20):
        e = 0
        for x, y in zip(X_and, y_and):
            yh = int(w2 @ x + b2 >= 0)
            if yh != y:
                e += 1
                w2 = w2 + r2 * (y - yh) * x
                b2 = b2 + r2 * (y - yh)
        if e == 0:
            break
    print(f'learning rate {r2}: final w = {w2}, b = {b2:.2f} (= {r2} x the r = 1 solution)')


# ---------------------------------------------------------------- 2. bound
def max_margin(Xa, ypm):
    """Largest gamma = min_i y_i u.x_i over unit u (no separate bias: x already augmented)."""
    n, d = Xa.shape
    cons = {'type': 'ineq', 'fun': lambda w: ypm * (Xa @ w) - 1, 'jac': lambda w: ypm[:, None] * Xa}
    w0 = np.linalg.lstsq(Xa, ypm, rcond=None)[0] * 10
    res = minimize(lambda w: w @ w, w0, jac=lambda w: 2 * w, constraints=[cons], method='SLSQP',
                   options={'ftol': 1e-14, 'maxiter': 1000})
    wv = res.x
    u = wv / np.linalg.norm(wv)
    return float((ypm * (Xa @ u)).min()), u


def perceptron_pm(Xa, ypm, rng, max_epochs=100000):
    w = np.zeros(Xa.shape[1])
    mistakes = 0
    for epoch in range(max_epochs):
        e = 0
        for i in rng.permutation(len(ypm)):
            if ypm[i] * (w @ Xa[i]) <= 0:
                w = w + ypm[i] * Xa[i]
                e += 1
        mistakes += e
        if e == 0:
            return mistakes, epoch + 1, w
    raise RuntimeError('did not converge')


def bound_case(name, Xa, ypm):
    gamma, u = max_margin(Xa, ypm)
    R = float(np.linalg.norm(Xa, axis=1).max())
    bound = (R / gamma) ** 2
    ms, eps = [], []
    for s in range(30):
        m, e, _ = perceptron_pm(Xa, ypm, np.random.default_rng(s))
        ms.append(m)
        eps.append(e)
    m, q1, q3 = med_iqr(ms)
    print(f'{name}: n={len(ypm)} R={R:.4f} gamma={gamma:.5f} bound (R/gamma)^2={bound:.1f}; '
          f'mistakes median {m:.1f} IQR {q1:.1f}-{q3:.1f} max {max(ms)}; epochs median {np.median(eps):.1f} max {max(eps)}')
    print('   max-margin unit vector u =', np.round(u, 4))
    return {'R': R, 'gamma': gamma, 'bound': bound, 'mistakes': ms, 'epochs': eps,
            'median': m, 'q1': q1, 'q3': q3, 'max': int(max(ms)), 'u': u.tolist()}


print('\n=== 2. Convergence bound ===')
Xa_and = np.column_stack([X_and, np.ones(4)])
out['bound_and'] = bound_case('AND', Xa_and, np.where(y_and == 1, 1.0, -1.0))

iris = load_iris()
Xi = iris.data[:, 2:4]          # petal length, petal width (cm)
yi = np.where(iris.target == 0, 1.0, -1.0)
print('iris: setosa petal length range', Xi[iris.target == 0, 0].min(), Xi[iris.target == 0, 0].max(),
      '; others', Xi[iris.target != 0, 0].min(), Xi[iris.target != 0, 0].max())
print('iris: setosa petal width range', Xi[iris.target == 0, 1].min(), Xi[iris.target == 0, 1].max(),
      '; others', Xi[iris.target != 0, 1].min(), Xi[iris.target != 0, 1].max())
out['bound_iris_raw'] = bound_case('iris raw', np.column_stack([Xi, np.ones(150)]), yi)
mu = Xi.mean(0)
print('iris means', mu)
out['bound_iris_centred'] = bound_case('iris centred', np.column_stack([Xi - mu, np.ones(150)]), yi)
out['iris_means'] = mu.tolist()
# one run's final boundary for the figure (seed 0, raw)
_, _, w_iris = perceptron_pm(np.column_stack([Xi, np.ones(150)]), yi, np.random.default_rng(0))
out['iris_w_seed0'] = w_iris.tolist()
print('seed 0 final w (raw):', w_iris)

# ---------------------------------------------------------------- 3. XOR
print('\n=== 3. XOR ===')
y_xor = np.array([0, 1, 1, 0])
w, b = np.zeros(2), 0.0
seen = {}
errs = []
cycle = None
for epoch in range(1000):
    key = (tuple(w), b)
    if key in seen and cycle is None:
        cycle = (seen[key], epoch)
    seen.setdefault(key, epoch)
    e = 0
    for x, y in zip(X_and, y_xor):
        yh = int(w @ x + b >= 0)
        if yh != y:
            e += 1
            w = w + (y - yh) * x
            b = b + (y - yh)
    errs.append(e)
print('errors per epoch, first 8:', errs[:8], ' min over 1000 epochs:', min(errs))
print('weights at start of epoch repeat: first seen at epoch', cycle[0], 'again at epoch', cycle[1],
      '-> cycle length', cycle[1] - cycle[0])
states = []
w, b = np.zeros(2), 0.0
for epoch in range(4):
    states.append((w.tolist(), b))
    for x, y in zip(X_and, y_xor):
        yh = int(w @ x + b >= 0)
        if yh != y:
            w = w + (y - yh) * x
            b = b + (y - yh)
print('weights at the start of epochs 1-4:', states)
out['xor'] = {'errors_first': errs[:8], 'min_errors': min(errs), 'cycle': list(cycle), 'states': states}

# ---------------------------------------------------------------- 4. breast cancer
print('\n=== 4. Breast cancer, 30 splits ===')
bc = load_breast_cancer()
X, y = bc.data, (bc.target == 0).astype(int)   # malignant = 1
print('n', len(y), 'malignant', y.sum())


def own_perceptron(Xtr, ytr, epochs, rng, average=False):
    Xa = np.column_stack([Xtr, np.ones(len(ytr))])
    ypm = np.where(ytr == 1, 1.0, -1.0)
    w = np.zeros(Xa.shape[1])
    wsum = np.zeros_like(w)
    count = 0
    errs = []
    for _ in range(epochs):
        e = 0
        for i in rng.permutation(len(ytr)):
            if ypm[i] * (w @ Xa[i]) <= 0:
                w = w + ypm[i] * Xa[i]
                e += 1
            wsum += w
            count += 1
        errs.append(e)
    return (wsum / count if average else w), errs


def separable(Xtr, ytr):
    """Feasibility of y_i (w.x_i + b) >= 1 by linear programming."""
    ypm = np.where(ytr == 1, 1.0, -1.0)
    Xa = np.column_stack([Xtr, np.ones(len(ytr))])
    A = -(ypm[:, None] * Xa)
    res = linprog(np.zeros(Xa.shape[1]), A_ub=A, b_ub=-np.ones(len(ytr)), bounds=[(None, None)] * Xa.shape[1],
                  method='highs')
    return res.status == 0


acc = {'perceptron': [], 'averaged perceptron': [], 'sklearn Perceptron': [], 'logistic regression': []}
train_errs_last = []
sep = []
curve0 = None
for s in range(30):
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=s)
    sc = StandardScaler().fit(Xtr)
    Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
    sep.append(separable(Xtr, ytr))
    Xte_a = np.column_stack([Xte, np.ones(len(yte))])
    w, errs = own_perceptron(Xtr, ytr, 100, np.random.default_rng(s))
    if s == 0:
        curve0 = errs
    train_errs_last.append(errs[-1])
    acc['perceptron'].append(np.mean((Xte_a @ w >= 0).astype(int) == yte))
    wa, _ = own_perceptron(Xtr, ytr, 100, np.random.default_rng(s), average=True)
    acc['averaged perceptron'].append(np.mean((Xte_a @ wa >= 0).astype(int) == yte))
    acc['sklearn Perceptron'].append(Perceptron(random_state=s).fit(Xtr, ytr).score(Xte, yte))
    acc['logistic regression'].append(LogisticRegression().fit(Xtr, ytr).score(Xte, yte))
print('training part linearly separable in', sum(sep), 'of 30 splits')
print('own perceptron: training mistakes in epoch 100, median', np.median(train_errs_last),
      'range', min(train_errs_last), '-', max(train_errs_last))
print('split 0 mistakes per epoch, epochs 1-10:', curve0[:10], ' epochs 91-100:', curve0[90:],
      ' range over epochs 6-100:', min(curve0[5:]), '-', max(curve0[5:]))
summary = {}
for k, v in acc.items():
    m, q1, q3 = med_iqr(v)
    summary[k] = {'median': m, 'q1': q1, 'q3': q3, 'all': v}
    print(f'  {k:22s} test accuracy median {m:.4f} IQR {q1:.4f}-{q3:.4f}  min {min(v):.4f}')
lr_minus_p = np.array(acc['logistic regression']) - np.array(acc['perceptron'])
print('LR minus plain perceptron: median', np.median(lr_minus_p), 'LR better in', (lr_minus_p > 0).sum(),
      'ties', (lr_minus_p == 0).sum())
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, stratify=y, random_state=0)
Xtr = StandardScaler().fit(Xtr).transform(Xtr)
g_bc, _ = max_margin(np.column_stack([Xtr, np.ones(len(ytr))]), np.where(ytr == 1, 1.0, -1.0))
R_bc = float(np.linalg.norm(np.column_stack([Xtr, np.ones(len(ytr))]), axis=1).max())
print(f'split 0 training part: R = {R_bc:.3f}, gamma = {g_bc:.6f}, bound (R/gamma)^2 = {(R_bc / g_bc) ** 2:,.0f}')
m_bc, ep_bc, _ = perceptron_pm(np.column_stack([Xtr, np.ones(len(ytr))]), np.where(ytr == 1, 1.0, -1.0),
                               np.random.default_rng(0), max_epochs=200000)
print(f'split 0: perceptron run to convergence: {m_bc} mistakes in {ep_bc} epochs')
out['bc_margin'] = {'R': R_bc, 'gamma': g_bc, 'bound': (R_bc / g_bc) ** 2, 'mistakes': m_bc, 'epochs': ep_bc}
out['bc'] = {'separable': sum(sep), 'acc': summary, 'curve0': curve0, 'train_errs_last': train_errs_last}

# ---------------------------------------------------------------- 5. update comparison
print('\n=== 5. One update, perceptron vs logistic SGD ===')
w = np.array([0.6, -0.1])
b = -0.2
x = np.array([1.0, 2.0])
for yv in (1, 0):
    z = w @ x + b
    p = 1 / (1 + np.exp(-z))
    yh = int(z >= 0)
    print(f'x={x}, y={yv}: z={z:.3f}, p={p:.4f}, perceptron step (y - yhat) = {yv - yh}, logistic step (y - p) = {yv - p:.4f}')
out['update_example'] = {'w': w.tolist(), 'b': b, 'x': x.tolist(), 'z': float(w @ x + b),
                         'p': float(1 / (1 + np.exp(-(w @ x + b))))}

save('single-layer-perceptron', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import itertools  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert out['and_final'] == {'w': [2.0, 1.0], 'b': -3.0, 'updates': 11, 'epochs': 6}
b_and, b_raw, b_cen = out['bound_and'], out['bound_iris_raw'], out['bound_iris_centred']
assert (rnd(b_and['R'], 3), rnd(b_and['gamma'], 4), rnd(b_and['bound'], 1)) == (1.732, 0.2425, 51.0)
assert (b_and['median'], b_and['q1'], b_and['q3'], b_and['max']) == (17.5, 15.0, 20.0, 22)
assert (rnd(b_raw['R'], 3), rnd(b_raw['gamma'], 4), rnd(b_raw['bound'], 1)) == (7.342, 0.2685, 747.7)
assert (b_raw['median'], b_raw['q1'], rnd(b_raw['q3'], 1), b_raw['max']) == (8.0, 4.0, 11.8, 20)
assert (rnd(b_cen['R'], 3), rnd(b_cen['gamma'], 4), rnd(b_cen['bound'], 1)) == (3.476, 0.4014, 75.0)
assert (b_cen['median'], b_cen['q1'], b_cen['q3'], b_cen['max']) == (2.0, 1.0, 4.0, 6)
assert out['xor']['errors_first'][:3] == [3, 3, 4] and out['xor']['min_errors'] == 3
assert out['bc']['separable'] == 30 and out['bc_margin']['mistakes'] == 1335 and out['bc_margin']['epochs'] == 234
assert round(out['bc_margin']['bound']) == 122415

# Body: the bias-free perceptron under each convention at z = 0 (exhaustive over a weight grid,
# plus the inequality argument on the page). Convention A: predict 1 when z >= 0; B: when z > 0.
grid = np.linspace(-3, 3, 61)
X4 = [(0, 0), (0, 1), (1, 0), (1, 1)]
funcs = {'AND': (0, 0, 0, 1), 'OR': (0, 1, 1, 1), 'NAND': (1, 1, 1, 0)}
found = {}
for conv in ('A', 'B'):
    for name, tgt in funcs.items():
        ok = False
        for w1_, w2_ in itertools.product(grid, grid):
            pred = tuple(int((w1_ * a + w2_ * c >= 0) if conv == 'A' else (w1_ * a + w2_ * c > 0)) for a, c in X4)
            if pred == tgt:
                ok = True
                break
        found[conv, name] = ok
print('bias-free perceptron computes:', found)
assert found == {('A', 'AND'): False, ('A', 'OR'): False, ('A', 'NAND'): False,
                 ('B', 'AND'): False, ('B', 'OR'): True, ('B', 'NAND'): False}

# Worked problem 1: the XOR cycle traced by hand.
w, b = np.zeros(2), 0.0
starts, errs_ep = [], []
for epoch in range(6):
    starts.append((w.tolist(), b))
    e = 0
    for x, yv in zip(X_and, y_xor):
        yh = int(w @ x + b >= 0)
        if yh != yv:
            e += 1
            w = w + (yv - yh) * x
            b = b + (yv - yh)
    errs_ep.append(e)
print('P1: start of epochs 1-6:', starts, 'mistakes', errs_ep)
assert starts[1] == ([-1.0, 0.0], -1.0) and all(s == ([-1.0, 0.0], 0.0) for s in starts[2:])
assert errs_ep == [3, 3, 4, 4, 4, 4]

# Worked problem 2 (Hastie et al., Exercise 4.6): normalized inputs.
p2 = {}
for name, Xb in (('raw', Xi), ('centred', Xi - mu)):
    Xa = np.column_stack([Xb, np.ones(150)])
    Zn = Xa / np.linalg.norm(Xa, axis=1, keepdims=True)
    gz, uz = max_margin(Zn, yi)
    beta_sep = uz / gz
    assert (yi * (Zn @ beta_sep)).min() > 1 - 1e-9
    ms = [perceptron_pm(Zn, yi, np.random.default_rng(s))[0] for s in range(30)]
    p2[name] = (gz, 1 / gz ** 2, *med_iqr(ms), max(ms), ms)
    print(f'P2 {name}: gamma_z {gz:.4f}, bound {1 / gz ** 2:.1f}, mistakes median {p2[name][2]} '
          f'IQR {p2[name][3]}-{p2[name][4]} max {max(ms)}')
    # the distance to beta_sep falls by at least 1 at every mistake (one run)
    bvec, rng_ = np.zeros(3), np.random.default_rng(0)
    for _ in range(10):
        for i in rng_.permutation(150):
            if yi[i] * (bvec @ Zn[i]) <= 0:
                before = np.sum((bvec - beta_sep) ** 2)
                bvec = bvec + yi[i] * Zn[i]
                assert before - np.sum((bvec - beta_sep) ** 2) >= 1 - 1e-12
assert rnd(p2['raw'][0], 4) == 0.1045 and rnd(p2['raw'][1], 1) == 91.6 and set(p2['raw'][6]) == {2}
assert rnd(p2['centred'][0], 4) == 0.2482 and rnd(p2['centred'][1], 1) == 16.2
assert p2['centred'][2:6] == (2.0, 1.0, 3.0, 5)

# Worked problem 3: the size of the constant input.
p3 = {}
for c in (0.5, 1, 2, 4, 8):
    Xa = np.column_stack([Xi, c * np.ones(150)])
    gc, _ = max_margin(Xa, yi)
    Rc = float(np.linalg.norm(Xa, axis=1).max())
    ms = [perceptron_pm(Xa, yi, np.random.default_rng(s))[0] for s in range(30)]
    m_, q1_, q3_ = med_iqr(ms)
    p3[c] = (rnd(Rc, 3), rnd(gc, 4), rnd((Rc / gc) ** 2, 1), rnd(m_, 1), rnd(q1_, 1), rnd(q3_, 1), max(ms))
    print('P3 c =', c, p3[c])
assert p3[0.5] == (7.29, 0.1458, 2500.7, 20.5, 13.3, 26.0, 46)
assert p3[1] == (7.342, 0.2685, 747.7, 8.0, 4.0, 11.8, 20)
assert p3[2] == (7.543, 0.4239, 316.7, 6.0, 3.0, 8.8, 11)
assert p3[4] == (8.301, 0.5569, 222.2, 5.0, 5.0, 5.0, 7)
assert p3[8] == (10.812, 0.6231, 301.1, 15.0, 15.0, 17.0, 19)
assert min(p3, key=lambda k: p3[k][2]) == 4
assert rnd(np.linalg.norm(Xi, axis=1).max(), 2) == 7.27
print('review pass: all assertions passed')

# Fixes after the independent review.
# Three collinear points labeled 1, 0, 1 are not linearly separable (LP feasibility of y(w x + b) >= 1).
xc, yc = np.array([[0.0], [1.0], [2.0]]), np.array([1.0, -1.0, 1.0])
res_c = linprog(np.zeros(2), A_ub=-(yc[:, None] * np.column_stack([xc, np.ones(3)])), b_ub=-np.ones(3),
                bounds=[(None, None)] * 2, method='highs')
assert res_c.status == 2
# Any three non-collinear points are shattered: check every labeling of a triangle.
tri = np.array([[0.0, 0.0], [1.0, 0.0], [0.3, 0.8]])
for lab in itertools.product((-1.0, 1.0), repeat=3):
    lab = np.array(lab)
    res_t = linprog(np.zeros(3), A_ub=-(lab[:, None] * np.column_stack([tri, np.ones(3)])), b_ub=-np.ones(3),
                    bounds=[(None, None)] * 3, method='highs')
    assert res_t.status == 0
# No line through the origin separates setosa on raw petals; their width/length ratios overlap.
res_o = linprog(np.zeros(2), A_ub=-(yi[:, None] * Xi), b_ub=-np.ones(150), bounds=[(None, None)] * 2, method='highs')
ratio = Xi[:, 1] / Xi[:, 0]
rs, ro = ratio[iris.target == 0], ratio[iris.target != 0]
print(f'review fix: through-origin LP status {res_o.status}; setosa ratios {rs.min():.3f}-{rs.max():.3f}, '
      f'others {ro.min():.3f}-{ro.max():.3f}')
assert res_o.status == 2 and (Xi > 0).all()
assert (rnd(rs.min(), 3), rnd(rs.max(), 3), rnd(ro.min(), 3), rnd(ro.max(), 3)) == (0.067, 0.375, 0.244, 0.471)
print('review fixes: all assertions passed')
