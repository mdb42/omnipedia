"""Numbers for the Library article multilayer-perceptron.

The network code is tools/experiments/data-science/nnet.py (NumPy, written for these articles).

1. One forward and backward pass by hand: a 2-2-1 network (ReLU hidden units, sigmoid output) on
   one tumor of the breast cancer data (Wolberg et al., 1993; tumor 0, malignant), inputs mean
   radius and mean texture standardized over all 569 tumors, hand-chosen weights. Every
   intermediate value, the gradients, and a central finite-difference check of all nine.
2. Gradient checks of nnet.backward against central differences (h = 1e-6, float64) on 20
   tumors (30-8-4-1, tanh and ReLU) and on 20 wines (13-8-3 softmax, tanh); largest relative error
   max|a - b| / max(|a| + |b|, 1e-12) over all parameters.
3. Two interleaving half-moons (sklearn make_moons, noise 0.25): 200 training, 200 validation and
   5,000 test points, seeds 0-29 (training s, validation 1000 + s, test 2000 + s). Logistic
   regression (no penalty) against networks with one hidden layer of 2, 8 and 64 ReLU units (He
   initialization seed s, SGD batch 32, learning rate 0.1, at most 3,000 epochs, early stopping
   with patience 100 on validation loss). Test accuracy median and IQR; seed 0 models kept for
   the decision-boundary figure.
4. Breast cancer, 30 splits (seeds 0-29): stratified 60% training, 20% validation, 20% test,
   inputs standardized on the training part. The NumPy network 30-16-1 (ReLU, He, SGD batch 32,
   learning rate 0.05, at most 1,000 epochs, patience 50); logistic regression (scikit-learn
   default, L2, C = 1) and scikit-learn's MLPClassifier (one hidden layer of 16, otherwise
   defaults: ReLU, Adam, L2 alpha 1e-4, max_iter 1000, random_state s), both fitted to the
   training part. Test accuracy and log loss, median and IQR; paired differences.
   The same for the wine data (Aeberhard and Forina, 1992; 13-16-3 softmax).
5. Overfitting and early stopping: breast cancer, same splits, a large network 30-256-256-1
   (ReLU, He, SGD batch 32, learning rate 0.05) trained for 1,000 epochs with no stopping.
   Training and validation loss curves (split 0 kept for the figure); the epoch of lowest
   validation loss; test loss and accuracy with the weights of that epoch against the final ones.
6. Symmetry: hidden weights initialized all equal (0.05) stay equal after training; all-zero
   initialization of a ReLU network leaves the hidden layer with zero gradient.
7. Universal approximation by construction: a one-hidden-layer ReLU network with N units that
   interpolates sin(2 pi x) at N + 1 equally spaced points of [0, 1]; largest error on a fine
   grid for N = 2, 4, 8, 16, 32, 64.
8. The scikit-learn example of the article: breast cancer, one 80/20 stratified split
   (random_state 0), StandardScaler + MLPClassifier(hidden_layer_sizes=(16,), max_iter=1000,
   random_state=0) with early_stopping False, True, and True with n_iter_no_change=50; test
   accuracy and epochs run, and the size of the internal validation set.
Writes data/multilayer-perceptron.json for tools/figures/multilayer-perceptron.py.

Run: python tools/experiments/data-science/multilayer-perceptron.py   (about ten minutes)
"""
import os
import sys
import warnings

import numpy as np
from sklearn.datasets import load_breast_cancer, load_wine, make_moons
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nnet  # noqa: E402
from dsdata import jsonable, save  # noqa: E402

warnings.filterwarnings('ignore', category=ConvergenceWarning)
out = {}


def med_iqr(a):
    q1, m, q3 = np.percentile(np.asarray(a, float), [25, 50, 75])
    return m, q1, q3


def fmt(a, d=4):
    m, q1, q3 = med_iqr(a)
    return f'{m:.{d}f} (IQR {q1:.{d}f}-{q3:.{d}f})'


bc = load_breast_cancer()
Xbc, ybc = bc.data, (bc.target == 0).astype(int)
wine = load_wine()
Xw, yw = wine.data, wine.target

# ---------------------------------------------------------------- 1. by hand
print('=== 1. One pass by hand ===')
cols = [list(bc.feature_names).index('mean radius'), list(bc.feature_names).index('mean texture')]
Z2 = StandardScaler().fit_transform(Xbc[:, cols])
x = Z2[0]
yv = ybc[0]
print('tumor 0: mean radius', Xbc[0, cols[0]], 'mean texture', Xbc[0, cols[1]], '-> standardized', np.round(x, 4),
      'label', yv)
W1 = np.array([[1.0, -0.5], [0.5, 1.0]])   # rows: inputs, columns: hidden units
b1 = np.array([0.0, -1.0])
W2 = np.array([[1.5], [-2.0]])
b2 = np.array([-0.5])
prm = {'W': [W1.copy(), W2.copy()], 'b': [b1.copy(), b2.copy()]}
P, cache = nnet.forward(prm, x[None], 'relu')
z1 = cache['Z'][0][0]
a1 = cache['A'][1][0]
z2 = cache['Z'][1][0, 0]
p = P[0, 0]
L = nnet.loss(P, np.array([yv]))
print('z1 =', np.round(z1, 4), 'a1 =', np.round(a1, 4), 'z2 =', round(z2, 4), 'p =', round(p, 4), 'loss =', round(L, 4))
g = nnet.backward(prm, cache, P, np.array([yv]), 'relu')
d2 = p - yv
d1 = (W2[:, 0] * d2) * (z1 > 0)
print('delta2 = p - y =', round(d2, 4), '; delta1 =', np.round(d1, 4))
print('dL/dW2 =', np.round(g['W'][1][:, 0], 4), 'dL/db2 =', np.round(g['b'][1], 4))
print('dL/dW1 =\n', np.round(g['W'][0], 4), '\ndL/db1 =', np.round(g['b'][0], 4))


def flat(params):
    return np.concatenate([w.ravel() for w in params['W']] + [v.ravel() for v in params['b']])


def numeric_grad(params, X, y, act, h=1e-6):
    out_g = []
    for group in ('W', 'b'):
        for l, arr in enumerate(params[group]):
            G = np.zeros_like(arr)
            for idx in np.ndindex(arr.shape):
                old = arr[idx]
                arr[idx] = old + h
                lp = nnet.loss(nnet.forward(params, X, act)[0], y)
                arr[idx] = old - h
                lm = nnet.loss(nnet.forward(params, X, act)[0], y)
                arr[idx] = old
                G[idx] = (lp - lm) / (2 * h)
            out_g.append(G)
    nW = len(params['W'])
    return {'W': out_g[:nW], 'b': out_g[nW:]}


ng = numeric_grad(prm, x[None], np.array([yv]), 'relu')
err = np.abs(flat(g) - flat(ng)).max()
print('finite differences, largest absolute difference over the 9 parameters:', f'{err:.1e}')
step = 0.5
prm2 = {'W': [w - step * gw for w, gw in zip(prm['W'], g['W'])], 'b': [v - step * gv for v, gv in zip(prm['b'], g['b'])]}
P2, _ = nnet.forward(prm2, x[None], 'relu')
print(f'after one gradient step with learning rate {step}: p = {P2[0, 0]:.4f}, loss = {nnet.loss(P2, np.array([yv])):.4f}')
out['hand'] = {'x_raw': Xbc[0, cols].tolist(), 'x': x.tolist(), 'y': int(yv), 'W1': W1.tolist(), 'b1': b1.tolist(),
               'W2': W2.tolist(), 'b2': b2.tolist(), 'z1': z1.tolist(), 'a1': a1.tolist(), 'z2': z2, 'p': p,
               'loss': L, 'd2': d2, 'd1': d1.tolist(), 'gW1': g['W'][0].tolist(), 'gb1': g['b'][0].tolist(),
               'gW2': g['W'][1].tolist(), 'gb2': g['b'][1].tolist(), 'fd_err': err,
               'p_after': float(P2[0, 0]), 'loss_after': nnet.loss(P2, np.array([yv]))}

# ---------------------------------------------------------------- 2. gradient checks
print('\n=== 2. Gradient checks ===')
Xs = StandardScaler().fit_transform(Xbc)[:20]
ys = ybc[:20]
Xws = StandardScaler().fit_transform(Xw)
idx = np.random.default_rng(0).choice(len(yw), 20, replace=False)
checks = {}
for name, sizes, act, Xc, yc in [('30-8-4-1 tanh', [30, 8, 4, 1], 'tanh', Xs, ys),
                                  ('30-8-4-1 relu', [30, 8, 4, 1], 'relu', Xs, ys),
                                  ('13-8-3 softmax tanh', [13, 8, 3], 'tanh', Xws[idx], yw[idx])]:
    prm = nnet.init(sizes, 'glorot', np.random.default_rng(1))
    for v in prm['b']:
        v += np.random.default_rng(2).normal(0, 0.1, v.shape)
    P, cache = nnet.forward(prm, Xc, act)
    a = flat(nnet.backward(prm, cache, P, yc, act))
    b = flat(numeric_grad(prm, Xc, yc, act))
    rel = np.abs(a - b).max() / max(np.abs(a).max() + np.abs(b).max(), 1e-12)
    checks[name] = {'n_params': int(len(a)), 'max_abs': float(np.abs(a - b).max()), 'rel': float(rel)}
    print(f'{name:22s} {len(a)} parameters: largest absolute difference {np.abs(a - b).max():.1e}, relative {rel:.1e}')
out['grad_checks'] = checks


# ---------------------------------------------------------------- 3. two moons
def fit_net(sizes, act, Xtr, ytr, Xva, yva, lr, epochs, patience, seed, init='he'):
    prm = nnet.init(sizes, init, np.random.default_rng(seed))
    return nnet.train(prm, Xtr, ytr, act, lr, epochs, 32, np.random.default_rng(10_000 + seed), Xva, yva, patience)


print('\n=== 3. Two moons ===')
moons = {'lr': [], 'h2': [], 'h8': [], 'h64': []}
moons_epochs = {'h2': [], 'h8': [], 'h64': []}
keep = {}
for s in range(30):
    Xtr, ytr = make_moons(200, noise=0.25, random_state=s)
    Xva, yva = make_moons(200, noise=0.25, random_state=1000 + s)
    Xte, yte = make_moons(5000, noise=0.25, random_state=2000 + s)
    lr_m = LogisticRegression(penalty=None).fit(Xtr, ytr)
    moons['lr'].append(lr_m.score(Xte, yte))
    if s == 0:
        keep['lr'] = {'coef': lr_m.coef_[0].tolist(), 'intercept': float(lr_m.intercept_[0])}
        keep['Xtr'] = Xtr.tolist()
        keep['ytr'] = ytr.tolist()
    for h in (2, 8, 64):
        prm, hist = fit_net([2, h, 1], 'relu', Xtr, ytr, Xva, yva, 0.1, 3000, 100, s)
        moons[f'h{h}'].append(np.mean(nnet.predict(prm, Xte, 'relu') == yte))
        moons_epochs[f'h{h}'].append(hist['best_epoch'])
        if s == 0:
            keep[f'h{h}'] = {'W': [w.tolist() for w in prm['W']], 'b': [v.tolist() for v in prm['b']]}
for k, v in moons.items():
    extra = f'; best epoch median {np.median(moons_epochs[k]):.0f}' if k in moons_epochs else ''
    print(f'{k:4s} test accuracy {fmt(v)}{extra}')
out['moons'] = {'acc': {k: list(map(float, v)) for k, v in moons.items()}, 'seed0': keep,
                'epochs': moons_epochs}


# ---------------------------------------------------------------- 4. breast cancer and wine
def three_way(X, y, s):
    Xtv, Xte, ytv, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=s)
    Xtr, Xva, ytr, yva = train_test_split(Xtv, ytv, test_size=0.25, stratify=ytv, random_state=s)
    sc = StandardScaler().fit(Xtr)
    return sc.transform(Xtr), sc.transform(Xva), sc.transform(Xte), ytr, yva, yte


def compare(name, X, y, k):
    print(f'\n=== 4. {name}: 30 splits ===')
    res = {m: {'acc': [], 'll': []} for m in ('numpy MLP', 'logistic regression', 'sklearn MLPClassifier')}
    epochs = []
    sizes_shape = None
    for s in range(30):
        Xtr, Xva, Xte, ytr, yva, yte = three_way(X, y, s)
        if s == 0:
            sizes_shape = (len(ytr), len(yva), len(yte))
        sizes = [X.shape[1], 16, 1 if k == 2 else k]
        prm, hist = fit_net(sizes, 'relu', Xtr, ytr, Xva, yva, 0.05, 1000, 50, s)
        epochs.append(hist['best_epoch'])
        P = nnet.forward(prm, Xte, 'relu')[0]
        res['numpy MLP']['acc'].append(np.mean(nnet.predict(prm, Xte, 'relu') == yte))
        res['numpy MLP']['ll'].append(nnet.loss(P, yte))
        for m, model in (('logistic regression', LogisticRegression(max_iter=1000)),
                         ('sklearn MLPClassifier', MLPClassifier(hidden_layer_sizes=(16,), max_iter=1000, random_state=s))):
            model.fit(Xtr, ytr)
            res[m]['acc'].append(model.score(Xte, yte))
            res[m]['ll'].append(log_loss(yte, model.predict_proba(Xte), labels=list(range(k))))
    print('sizes (train, validation, test):', sizes_shape, '; numpy MLP best epoch median', np.median(epochs),
          'IQR', np.percentile(epochs, [25, 75]))
    for m, r in res.items():
        print(f'  {m:22s} accuracy {fmt(r["acc"])}  log loss {fmt(r["ll"])}')
    for m in ('logistic regression', 'sklearn MLPClassifier'):
        da = np.array(res[m]['acc']) - np.array(res['numpy MLP']['acc'])
        dl = np.array(res[m]['ll']) - np.array(res['numpy MLP']['ll'])
        print(f'  {m} minus numpy MLP: accuracy median {np.median(da):+.4f} (higher in {(da > 0).sum()}, lower in '
              f'{(da < 0).sum()}, tied {(da == 0).sum()}); log loss median {np.median(dl):+.4f} (lower in {(dl < 0).sum()})')
    return {'sizes': sizes_shape, 'epochs': epochs,
            'res': {m: {kk: list(map(float, vv)) for kk, vv in r.items()} for m, r in res.items()}}


out['bc'] = compare('Breast cancer', Xbc, ybc, 2)
out['wine'] = compare('Wine', Xw, yw, 3)
print('parameters in 30-16-1:', 30 * 16 + 16 + 16 + 1, '; in 13-16-3:', 13 * 16 + 16 + 16 * 3 + 3)

# ---------------------------------------------------------------- 5. overfitting
print('\n=== 5. Overfitting and early stopping: 30-256-256-1 for 1,000 epochs ===')
of = {'best_epoch': [], 'val_best': [], 'val_end': [], 'train_end': [], 'test_ll_best': [], 'test_ll_end': [],
      'test_acc_best': [], 'test_acc_end': []}
curve0 = None
for s in range(30):
    Xtr, Xva, Xte, ytr, yva, yte = three_way(Xbc, ybc, s)
    prm = nnet.init([30, 256, 256, 1], 'he', np.random.default_rng(s))
    best = None
    best_v = np.inf
    tr, va = [], []
    rng = np.random.default_rng(10_000 + s)
    best_ep = None
    for ep in range(1, 1001):
        prm, _ = nnet.train(prm, Xtr, ytr, 'relu', 0.05, 1, 32, rng, record=False)
        tl = nnet.loss(nnet.forward(prm, Xtr, 'relu')[0], ytr)
        vl = nnet.loss(nnet.forward(prm, Xva, 'relu')[0], yva)
        tr.append(tl)
        va.append(vl)
        if vl < best_v:
            best_v, best_ep = vl, ep
            best = {'W': [w.copy() for w in prm['W']], 'b': [v.copy() for v in prm['b']]}
    if s == 0:
        curve0 = {'train': tr, 'val': va}
    of['best_epoch'].append(best_ep)
    of['val_best'].append(best_v)
    of['val_end'].append(va[-1])
    of['train_end'].append(tr[-1])
    for tag, pr in (('best', best), ('end', prm)):
        of[f'test_ll_{tag}'].append(nnet.loss(nnet.forward(pr, Xte, 'relu')[0], yte))
        of[f'test_acc_{tag}'].append(np.mean(nnet.predict(pr, Xte, 'relu') == yte))
    if s == 0:
        print(f'split 0: best epoch {best_ep}, validation loss {best_v:.4f} there and {va[-1]:.4f} at epoch 1000; '
              f'training loss {tr[best_ep - 1]:.4f} there and {tr[-1]:.2e} at epoch 1000')
for k2, v in of.items():
    print(f'  {k2:14s} {fmt(v)}')
d = np.array(of['test_ll_end']) - np.array(of['test_ll_best'])
print(f'  test log loss, end minus best: median {np.median(d):+.4f}; larger at the end in {(d > 0).sum()} of 30')
da = np.array(of['test_acc_end']) - np.array(of['test_acc_best'])
print(f'  test accuracy, end minus best: median {np.median(da):+.4f}; higher {(da > 0).sum()}, lower {(da < 0).sum()}, '
      f'tied {(da == 0).sum()}')
of['curve0'] = curve0
out['overfit'] = jsonable(of)
print('parameters in 30-256-256-1:', 30 * 256 + 256 + 256 * 256 + 256 + 256 + 1)

# ---------------------------------------------------------------- 6. symmetry
print('\n=== 6. Symmetry ===')
Xtr, Xva, Xte, ytr, yva, yte = three_way(Xbc, ybc, 0)
prm = {'W': [np.full((30, 16), 0.05), np.full((16, 1), 0.05)], 'b': [np.zeros(16), np.zeros(1)]}
prm, _ = nnet.train(prm, Xtr, ytr, 'tanh', 0.05, 200, 32, np.random.default_rng(0), record=False)
W1t = prm['W'][0]
print('constant initialization 0.05, tanh, 200 epochs: largest difference between any two hidden units\' weights:',
      np.abs(W1t - W1t[:, :1]).max(), '; training accuracy', np.mean(nnet.predict(prm, Xtr, 'tanh') == ytr))
prm1 = {'W': [W1t[:, :1].copy(), prm['W'][1].sum(0, keepdims=True)], 'b': [prm['b'][0][:1].copy(), prm['b'][1].copy()]}
same = np.abs(nnet.forward(prm1, Xte, 'tanh')[0] - nnet.forward(prm, Xte, 'tanh')[0]).max()
print('a one-unit network with the summed output weight gives the same predictions (largest difference', same, ')')
prm0 = {'W': [np.zeros((30, 16)), np.zeros((16, 1))], 'b': [np.zeros(16), np.zeros(1)]}
P, cache = nnet.forward(prm0, Xtr, 'relu')
g0 = nnet.backward(prm0, cache, P, ytr, 'relu')
print('all-zero ReLU network: hidden-layer gradient norm', np.linalg.norm(g0['W'][0]), '; output bias gradient',
      g0['b'][1])
out['symmetry'] = {'max_diff': float(np.abs(W1t - W1t[:, :1]).max()), 'same_pred': float(same)}

# ---------------------------------------------------------------- 7. universal approximation
print('\n=== 7. Interpolating sin(2 pi x) with N ReLU units ===')


def relu_interpolant(N, f):
    knots = np.linspace(0, 1, N + 1)
    vals = f(knots)
    slopes = np.diff(vals) / np.diff(knots)
    # f(x) ~ vals[0] + sum_j c_j relu(x - knots[j]), c_0 = slope_0, c_j = slope_j - slope_{j-1}
    c = np.concatenate([[slopes[0]], np.diff(slopes)])
    return knots[:-1], c, vals[0]


f = lambda t: np.sin(2 * np.pi * t)  # noqa: E731
xs = np.linspace(0, 1, 100001)
ua = {}
for N in (2, 4, 8, 16, 32, 64):
    kn, c, v0 = relu_interpolant(N, f)
    approx = v0 + np.maximum(xs[:, None] - kn[None, :], 0) @ c
    e = np.abs(approx - f(xs)).max()
    ua[N] = {'knots': kn.tolist(), 'c': c.tolist(), 'v0': float(v0), 'err': float(e)}
    print(f'N = {N:2d}: largest error {e:.5f}' + (f'; bound (2 pi)^2 / (8 N^2) = {(2 * np.pi) ** 2 / (8 * N ** 2):.5f}'))
out['ua'] = ua

# ---------------------------------------------------------------- 8. scikit-learn example
print('\n=== 8. scikit-learn MLPClassifier example ===')
from sklearn.pipeline import make_pipeline  # noqa: E402
Xa, Xb, ya, yb = train_test_split(bc.data, bc.target, test_size=0.2, stratify=bc.target, random_state=0)
print('training', len(ya), 'test', len(yb), '; internal validation set with early_stopping:',
      len(ya) - len(train_test_split(Xa, ya, test_size=0.1, stratify=ya, random_state=0)[0]))
skl = {}
for name, kw in (('no early stopping', {}), ('early stopping', {'early_stopping': True}),
                 ('early stopping, n_iter_no_change=50', {'early_stopping': True, 'n_iter_no_change': 50})):
    mdl = make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(16,), max_iter=1000, random_state=0, **kw))
    mdl.fit(Xa, ya)
    skl[name] = {'acc': mdl.score(Xb, yb), 'epochs': int(mdl[-1].n_iter_)}
    print(f'  {name:38s} test accuracy {skl[name]["acc"]:.4f} after {skl[name]["epochs"]} epochs')
out['sklearn_example'] = skl

save('multilayer-perceptron', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from math import factorial  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
h = out['hand']
assert rnd(h['p'], 4) == 0.3991 and rnd(h['loss'], 4) == 0.9187 and rnd(h['d2'], 4) == -0.6009
assert rnd(h['p_after'], 4) == 0.9871 and rnd(h['loss_after'], 4) == 0.0129 and rnd(h['fd_err'] * 1e10, 1) == 1.3
assert [rnd(v['err'], 4) for v in ua.values()] == [1.0, 0.2105, 0.0704, 0.0188, 0.0048, 0.0012]
assert rnd(np.median(moons['lr']), 4) == 0.8614 and rnd(np.median(moons['h8']), 4) == 0.9358
assert rnd(np.median(out['bc']['res']['numpy MLP']['ll']), 4) == 0.0858
assert rnd(np.median(out['bc']['res']['logistic regression']['ll']), 4) == 0.0764
assert 30 * 256 + 256 + 256 * 256 + 256 + 256 + 1 == 73985
assert skl['no early stopping']['epochs'] == 391 and rnd(skl['no early stopping']['acc'], 4) == 0.9649

# Worked problem 1: the step on tumor 0, carried through.
W1n, b1n = prm2['W'][0], prm2['b'][0]
W2n, b2n = prm2['W'][1], prm2['b'][1]
print('P1: new hidden unit 1 weights', np.round(W1n[:, 0], 4), 'bias', np.round(b1n[0], 4),
      '; output weights', np.round(W2n[:, 0], 4), 'bias', np.round(b2n[0], 4))
assert (rnd(W1n[0, 0], 4), rnd(W1n[1, 0], 4), rnd(b1n[0], 4)) == (1.4945, -0.4345, 0.4507)
assert np.array_equal(W1n[:, 1], W1[:, 1]) and b1n[1] == b1[1] and W2n[1, 0] == -2.0
assert (rnd(W2n[0, 0], 4), rnd(b2n[0], 4)) == (1.5181, -0.1995)
z1n = x @ W1n + b1n
zon = np.maximum(z1n, 0) @ W2n[:, 0] + b2n[0]
print(f'P1: z1 = {z1n[0]:.4f}, z2 = {z1n[1]:.4f}, output sum {zon:.4f}, p {1 / (1 + np.exp(-zon)):.4f}')
assert rnd(z1n[0], 4) == 2.991 and rnd(z1n[1], 4) == -3.6219 and rnd(zon, 4) == 4.3413
assert rnd(1 / (1 + np.exp(-zon)), 4) == 0.9871 and rnd(-np.log(1 / (1 + np.exp(-zon))), 4) == 0.0129
assert rnd(z1[0], 4) == 0.0604

# Worked problem 2: the interpolation bound against the measured errors.
bounds = {N: (2 * np.pi) ** 2 / (8 * N ** 2) for N in ua}
print('P2: bounds', {N: round(v, 5) for N, v in bounds.items()})
assert [rnd(v, 4) for v in bounds.values()] == [1.2337, 0.3084, 0.0771, 0.0193, 0.0048, 0.0012]
assert all(ua[N]['err'] <= bounds[N] for N in ua)
assert rnd(ua[64]['err'], 3) == rnd(bounds[64], 3)

# Worked problem 3: symmetry and the count of equivalent weight vectors.
assert out['symmetry']['max_diff'] == 0.0 and out['symmetry']['same_pred'] < 7e-16
assert factorial(16) == 20922789888000 and rnd(2 ** 16 * factorial(16) / 1e18, 2) == 1.37
rngp = np.random.default_rng(5)
prmp = nnet.init([30, 16, 1], 'glorot', rngp)
perm = rngp.permutation(16)
flip = np.where(rngp.random(16) < 0.5, -1.0, 1.0)
prmq = {'W': [prmp['W'][0][:, perm] * flip, (prmp['W'][1][perm].T * flip).T],
        'b': [prmp['b'][0][perm] * flip, prmp['b'][1].copy()]}
Xs30 = StandardScaler().fit_transform(Xbc)
dperm = np.abs(nnet.forward(prmp, Xs30, 'tanh')[0] - nnet.forward(prmq, Xs30, 'tanh')[0]).max()
cs = rngp.uniform(0.5, 2, 16)
prmr = {'W': [prmp['W'][0] * cs, (prmp['W'][1].T / cs).T], 'b': [prmp['b'][0] * cs, prmp['b'][1].copy()]}
drelu = np.abs(nnet.forward(prmp, Xs30, 'relu')[0] - nnet.forward(prmr, Xs30, 'relu')[0]).max()
print(f'P3: permuted and sign-flipped tanh network differs by {dperm:.1e}; rescaled ReLU network by {drelu:.1e}')
assert dperm < 1e-12 and drelu < 1e-12
print('review pass: all assertions passed')

# Fixes after the independent review.
from scipy.optimize import linprog  # noqa: E402
sep_w = {k: 0 for k in range(3)}
for s in range(30):
    Xtr_w, _, _, ytr_w, _, _ = three_way(Xw, yw, s)
    Xa_w = np.column_stack([Xtr_w, np.ones(len(ytr_w))])
    for k in range(3):
        ypm_w = np.where(ytr_w == k, 1.0, -1.0)
        res_w = linprog(np.zeros(Xa_w.shape[1]), A_ub=-(ypm_w[:, None] * Xa_w), b_ub=-np.ones(len(ytr_w)),
                        bounds=[(None, None)] * Xa_w.shape[1], method='highs')
        sep_w[k] += int(res_w.status == 0)
print('review fix: wine training parts, cultivar separable from the other two in', sep_w, 'of 30')
assert sep_w == {0: 30, 1: 30, 2: 30}
for N in (4, 8, 16, 32, 64):  # x = 1/4 is a knot, so the interpolant passes through the sine's peak
    assert abs(N / 4 - round(N / 4)) == 0
assert 2 / 4 != round(2 / 4)
print('review fixes: all assertions passed')
