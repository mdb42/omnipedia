"""Numbers for the Library article activation-functions.

1. Values and derivatives of the step, sigmoid, tanh, ReLU, leaky ReLU (slope 0.01) and GELU
   at z = -3, -1, 0, 1, 3; the maximum of each derivative; GELU's two published approximations
   (Hendrycks and Gimpel) and their largest error on [-6, 6]; tanh(z) = 2 sigmoid(2z) - 1 checked.
2. Softmax of (0, 1, 2), of (1000, 1001, 1002) computed naively (overflow) and stably, and
   with a temperature; its Jacobian at (0, 1, 2) and the gradient of the cross-entropy, p - y,
   checked by finite differences.
3. Vanishing gradients at initialization. Breast cancer data (Wolberg et al., 1993; all 569
   tumors, 30 standardized inputs, malignant = 1), a network with ten hidden layers of 64 units
   and one sigmoid output, cross-entropy loss. For sigmoid, tanh and ReLU hidden units and two
   initializations (uniform on +-1/sqrt(n_in); Glorot's normalized uniform for sigmoid and tanh,
   He's normal for ReLU), the norm of the gradient of the loss with respect to each layer's
   weight matrix and the standard deviation of each layer's activations, medians over 30
   initializations (seeds 0-29).
4. Training the same deep networks: minibatch SGD (batch 32, learning rate 0.05, 50 epochs,
   shuffling seed 100 + s) from the 30 initializations; training loss after epochs 1, 10 and 50,
   median and IQR. Reference: the loss of predicting the overall rate, 212/569, for everyone.
5. Dying ReLUs: three hidden layers of 64 units, He initialization, SGD with batch 32 for 20
   epochs at learning rate 1.0 (too large on purpose) and 0.1, ReLU against leaky ReLU, 30 seeds.
   Each run is classed as diverged (non-finite weights), collapsed (some hidden layer with every
   unit inactive on all 569 inputs) or trained; for trained runs, the number of units inactive on
   every input.
Writes data/activation-functions.json for tools/figures/activation-functions.py.

Run: python tools/experiments/data-science/activation-functions.py   (about three minutes)
"""
import os
import sys
import warnings

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nnet  # noqa: E402
from dsdata import jsonable, save  # noqa: E402

warnings.filterwarnings('ignore', category=RuntimeWarning)
out = {}


def med_iqr(a, axis=None):
    q1, m, q3 = np.percentile(np.asarray(a, float), [25, 50, 75], axis=axis)
    return m, q1, q3


# ---------------------------------------------------------------- 1. values
print('=== 1. Values and derivatives ===')
zs = np.array([-3.0, -1.0, 0.0, 1.0, 3.0])
tab = {}
for name in ['sigmoid', 'tanh', 'relu', 'leaky_relu', 'gelu']:
    f, df = nnet.ACT[name]
    v, d = f(zs), df(zs)
    tab[name] = {'f': v.tolist(), 'df': d.tolist()}
    print(f'{name:11s} f: ' + ' '.join(f'{x:+.4f}' for x in v) + '   df: ' + ' '.join(f'{x:.4f}' for x in d))
out['table_z'] = zs.tolist()
out['table'] = tab
grid = np.linspace(-6, 6, 120001)
for name in ['sigmoid', 'tanh', 'gelu']:
    d = nnet.ACT[name][1](grid)
    print(f'max derivative of {name}: {d.max():.4f} at z = {grid[d.argmax()]:.3f}')
g = nnet.gelu(grid)
print(f'GELU minimum: {g.min():.4f} at z = {grid[g.argmin()]:.3f}')
dg = nnet.gelu_grad(grid)
print(f'GELU derivative: min {dg.min():.4f} at z = {grid[dg.argmin()]:.3f}, max {dg.max():.4f} at {grid[dg.argmax()]:.3f}')
approx_tanh = 0.5 * grid * (1 + np.tanh(np.sqrt(2 / np.pi) * (grid + 0.044715 * grid ** 3)))
approx_sig = grid * nnet.sigmoid(1.702 * grid)
print(f'GELU tanh approximation: max abs error {np.abs(approx_tanh - g).max():.2e}; '
      f'x sigmoid(1.702x): max abs error {np.abs(approx_sig - g).max():.4f}')
print('tanh(z) - (2 sigmoid(2z) - 1), max abs:', np.abs(np.tanh(grid) - (2 * nnet.sigmoid(2 * grid) - 1)).max())
for z in (5.0, 10.0):
    s = nnet.sigmoid(np.array([z]))[0]
    print(f'sigmoid derivative at z = {z:g}: {s * (1 - s):.2e};  tanh derivative: {1 - np.tanh(z) ** 2:.2e}')
out['gelu'] = {'min': float(g.min()), 'argmin': float(grid[g.argmin()]),
               'err_tanh': float(np.abs(approx_tanh - g).max()), 'err_sig': float(np.abs(approx_sig - g).max())}
print('(1/4)^10 =', 0.25 ** 10)

# ---------------------------------------------------------------- 2. softmax
print('\n=== 2. Softmax ===')
z = np.array([[0.0, 1.0, 2.0]])
p = nnet.softmax(z)[0]
print('softmax(0,1,2) =', np.round(p, 4), 'exp:', np.round(np.exp(z[0]), 4), 'sum', round(np.exp(z[0]).sum(), 4))
with np.errstate(over='ignore', invalid='ignore'):
    big = np.array([1000.0, 1001.0, 1002.0])
    naive = np.exp(big) / np.exp(big).sum()
print('naive softmax(1000,1001,1002) =', naive, '; stable =', np.round(nnet.softmax(big[None])[0], 4))
for T in (0.5, 2.0):
    print(f'temperature {T}: softmax((0,1,2)/T) =', np.round(nnet.softmax(z / T)[0], 4))
print('softmax(0,1,2)+5 shift =', np.round(nnet.softmax(z + 5)[0], 4))
J = np.diag(p) - np.outer(p, p)
print('Jacobian dp_i/dz_j at (0,1,2):\n', np.round(J, 4))
y = np.array([0, 0, 1.0])
grad = p - y
h = 1e-6
fd = np.array([(-np.log(nnet.softmax(z + h * np.eye(3)[j])[0][2]) + np.log(nnet.softmax(z - h * np.eye(3)[j])[0][2])) / (2 * h)
               for j in range(3)])
print('cross-entropy gradient p - y =', np.round(grad, 4), '; finite differences =', np.round(fd, 4),
      '; loss -ln p_3 =', round(-np.log(p[2]), 4))
out['softmax'] = {'p': p.tolist(), 'J': J.tolist(), 'grad': grad.tolist(), 'loss': float(-np.log(p[2]))}

# ---------------------------------------------------------------- 3. gradients at init
print('\n=== 3. Gradient norms by layer at initialization ===')
bc = load_breast_cancer()
X = StandardScaler().fit_transform(bc.data)
yb = (bc.target == 0).astype(int)
base_rate = yb.mean()
base_loss = -(base_rate * np.log(base_rate) + (1 - base_rate) * np.log(1 - base_rate))
print(f'rate {base_rate:.4f}; loss of predicting it for everyone {base_loss:.4f}')
sizes = [30] + [64] * 10 + [1]
configs = [('sigmoid', 'uniform'), ('sigmoid', 'glorot'), ('tanh', 'uniform'), ('tanh', 'glorot'),
           ('relu', 'uniform'), ('relu', 'he')]
grads = {}
for act, sch in configs:
    norms, stds = [], []
    for s in range(30):
        prm = nnet.init(sizes, sch, np.random.default_rng(s))
        P, cache = nnet.forward(prm, X, act)
        gr = nnet.backward(prm, cache, P, yb, act)
        norms.append([np.linalg.norm(w) for w in gr['W']])
        stds.append([a.std() for a in cache['A'][1:]])
    m = np.median(norms, axis=0)
    sd = np.median(stds, axis=0)
    key = f'{act}/{sch}'
    grads[key] = {'norm': m.tolist(), 'std': sd.tolist()}
    print(f'{key:16s} grad norm layer 1 {m[0]:.2e}, layer 10 {m[9]:.2e}, output {m[10]:.2e}; '
          f'ratio layer1/layer10 {m[0] / m[9]:.2e}; activation sd layer 1 {sd[0]:.3f}, layer 10 {sd[9]:.4f}')
out['grads'] = grads
r = np.array(grads['sigmoid/glorot']['norm'][:10])
print('sigmoid/glorot, factor per layer (geometric mean of norm ratios, layers 1-10):',
      round(float(np.exp(np.mean(np.log(r[1:] / r[:-1])))), 2))

# ---------------------------------------------------------------- 4. training deep nets
print('\n=== 4. Training the ten-layer networks (50 epochs) ===')
train_res = {}
for act, sch in [('sigmoid', 'glorot'), ('tanh', 'glorot'), ('relu', 'he')]:
    curves = []
    for s in range(30):
        prm = nnet.init(sizes, sch, np.random.default_rng(s))
        prm, hist = nnet.train(prm, X, yb, act, 0.05, 50, 32, np.random.default_rng(100 + s))
        curves.append(hist['train'])
    curves = np.array(curves)
    key = f'{act}/{sch}'
    train_res[key] = {'median_curve': np.median(curves, 0).tolist(),
                      'q1_curve': np.percentile(curves, 25, 0).tolist(),
                      'q3_curve': np.percentile(curves, 75, 0).tolist()}
    for e in (1, 10, 50):
        m, q1, q3 = med_iqr(curves[:, e - 1])
        print(f'{key:15s} epoch {e:2d}: training loss median {m:.4f} (IQR {q1:.4f}-{q3:.4f})')
out['train'] = train_res
out['base_loss'] = base_loss


# ---------------------------------------------------------------- 5. dying ReLUs
print('\n=== 5. Dying ReLUs ===')


def inactive_counts(prm, act):
    """Units per hidden layer whose weighted sum is <= 0 on every tumor (forward pass with `act`)."""
    g = nnet.ACT[act][0]
    A, outc = X, []
    for l in range(len(prm['W']) - 1):
        Z = A @ prm['W'][l] + prm['b'][l]
        A = g(Z)
        outc.append(int(((Z > 0).sum(0) == 0).sum()))
    return outc


dead = {}
for lr in (0.1, 1.0):
    for act in ('relu', 'leaky_relu'):
        classes = {'diverged': 0, 'collapsed': 0, 'trained': 0}
        inactive_trained, final_loss_collapsed, init_inactive, new_dead = [], [], [], []
        for s in range(30):
            prm = nnet.init([30, 64, 64, 64, 1], 'he', np.random.default_rng(s))
            init_inactive.append(sum(inactive_counts(prm, act)))
            init_c = inactive_counts(prm, act)
            prm, hist = nnet.train(prm, X, yb, act, lr, 20, 32, np.random.default_rng(100 + s))
            if not all(np.isfinite(w).all() for w in prm['W']):
                classes['diverged'] += 1
                continue
            c = inactive_counts(prm, act)
            if max(c) == 64:
                classes['collapsed'] += 1
                final_loss_collapsed.append(hist['train'][-1])
            else:
                classes['trained'] += 1
                inactive_trained.append(sum(c))
                new_dead.append(sum(max(0, a - b) for a, b in zip(c, init_c)))
        key = f'{act} lr={lr}'
        dead[key] = {'classes': classes, 'inactive_trained': inactive_trained,
                     'collapsed_loss': final_loss_collapsed, 'init_inactive': init_inactive}
        it = f'median {np.median(inactive_trained):.1f} of 192, max {max(inactive_trained)}' if inactive_trained else '-'
        cl = f'; collapsed final losses {np.round(final_loss_collapsed, 4).tolist()}' if final_loss_collapsed else ''
        print(f'{key:18s} {classes}; units inactive on every input in trained runs: {it}{cl}; '
              f'inactive at initialization: median {np.median(init_inactive):.0f}, max {max(init_inactive)}; '
              f'more inactive units than at initialization (trained runs, summed over layers): {new_dead}')
out['dead'] = dead

save('activation-functions', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from math import erf as _erf_s, exp as _exp, pi as _pi, sqrt as _sqrt  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert rnd(base_loss, 4) == 0.6603 and rnd(base_rate, 3) == 0.373
gs, gg = grads['sigmoid/glorot']['norm'], grads['sigmoid/uniform']['norm']
assert rnd(gs[0] * 1e7, 1) == 9.1 and rnd(gs[9], 3) == 0.192 and rnd(gg[0] * 1e9, 1) == 3.8
assert rnd(grads['tanh/glorot']['norm'][0] / grads['tanh/glorot']['norm'][9], 2) == 1.0
assert rnd(grads['relu/he']['norm'][0] / grads['relu/he']['norm'][9], 2) == 0.32
assert rnd(float(np.exp(np.mean(np.log(r[1:] / r[:-1])))), 1) == 3.9
assert dead['relu lr=1.0']['classes'] == {'diverged': 15, 'collapsed': 5, 'trained': 10}
assert dead['leaky_relu lr=1.0']['classes'] == {'diverged': 19, 'collapsed': 0, 'trained': 11}
assert rnd(out['gelu']['min'], 4) == -0.17 and rnd(out['gelu']['argmin'], 3) == -0.752

# Worked problems 1 and 2: the variance recursion, forward and backward, on the ten-layer networks.
fac, gsq = {}, {}
for act, sch in [('tanh', 'uniform'), ('tanh', 'glorot'), ('relu', 'uniform'), ('relu', 'he'), ('sigmoid', 'glorot')]:
    fr, sq = [], []
    for s in range(30):
        prm = nnet.init(sizes, sch, np.random.default_rng(s))
        _, cache = nnet.forward(prm, X, act)
        m2 = np.array([np.mean(z ** 2) for z in cache['Z'][:10]])
        fr.append(float(np.exp(np.mean(np.log(m2[1:] / m2[:-1])))))
        sq.append(float(np.mean([np.mean(nnet.ACT[act][1](z) ** 2) for z in cache['Z'][:10]])))
    fac[act, sch], gsq[act, sch] = float(np.median(fr)), float(np.median(sq))
    print(f'P1/P2 {act}/{sch}: forward factor per layer {fac[act, sch]:.3f}; mean g\'(z)^2 {gsq[act, sch]:.4f}')
assert rnd((2 / 8) ** 2 / 12 * 64, 4) == rnd(1 / 3, 4)  # U[-1/sqrt(n), 1/sqrt(n)] has variance 1/(3n), n = 64
assert rnd(fac['tanh', 'uniform'], 3) == 0.304 and rnd(fac['relu', 'uniform'], 3) == 0.161
assert rnd(fac['relu', 'he'], 3) == 0.965 and rnd(fac['tanh', 'glorot'], 3) == 0.755
assert rnd(fac['tanh', 'uniform'], 2) == 0.30 and rnd(fac['relu', 'uniform'], 2) == 0.16
assert rnd(gsq['sigmoid', 'glorot'], 4) == 0.0553 and rnd(1 / _sqrt(gsq['sigmoid', 'glorot']), 2) == 4.25
assert rnd(gsq['relu', 'he'], 3) == 0.502 and rnd(2 * gsq['relu', 'he'], 2) == 1.0

# Worked problem 3: squared error against cross-entropy at a sigmoid output, y = 1.
p5 = 1 / (1 + _exp(5.0))
ce, se = p5 - 1, (p5 - 1) * p5 * (1 - p5)
print(f'P3: p = {p5:.6f}, cross-entropy gradient {ce:.4f}, squared-error gradient {se:.6f}, ratio {ce / se:.0f}')
assert rnd(p5, 6) == 0.006693 and rnd(ce, 4) == -0.9933 and rnd(p5 * (1 - p5), 6) == 0.006648
assert rnd(se, 6) == -0.006604 and round(ce / se) == 150
assert (0.5 - 1) == -0.5 and (0.5 - 1) * 0.25 == -0.125

# Worked problem 4: GELU's extremes.
phi = lambda t: _exp(-t * t / 2) / _sqrt(2 * _pi)  # noqa: E731
Phi = lambda t: 0.5 * (1 + _erf_s(t / _sqrt(2)))  # noqa: E731
dgelu = lambda t: Phi(t) + t * phi(t)  # noqa: E731
r2 = _sqrt(2)
assert rnd(phi(r2), 5) == 0.14676 and rnd(Phi(r2), 5) == 0.92135 and rnd(r2 * phi(r2), 5) == 0.20755
assert rnd(dgelu(r2), 4) == 1.1289 and rnd(dgelu(-r2), 4) == -0.1289 and abs(dgelu(r2) + dgelu(-r2) - 1) < 1e-15
for t in (-3.0, -1.0, 0.0, 0.5, 2.0, 4.0):  # GELU'' = phi (2 - z^2), checked by central differences
    h = 1e-5
    assert abs((dgelu(t + h) - dgelu(t - h)) / (2 * h) - phi(t) * (2 - t * t)) < 1e-8
lo, hi = -2.0, 0.0  # bisection for GELU'(z) = 0
for _ in range(200):
    mid = (lo + hi) / 2
    if dgelu(mid) < 0:
        lo = mid
    else:
        hi = mid
zmin = (lo + hi) / 2
print(f'P4: GELU minimum at z = {zmin:.4f}, value {zmin * Phi(zmin):.4f}')
assert rnd(zmin, 4) == -0.7518 and rnd(zmin * Phi(zmin), 4) == -0.17
assert all(dgelu(t) < 0 for t in (-3.0, -5.0, -8.0))
print('review pass: all assertions passed')

# Fixes after the independent review: the sigmoid factors, and the error vectors themselves.
fu = (1 / (grads['sigmoid/uniform']['norm'][0] / grads['sigmoid/uniform']['norm'][9])) ** (1 / 9)
print(f'review fix: sigmoid/uniform factor per layer {fu:.2f}; ReLU/He layer 10 / layer 1 '
      f'{grads["relu/he"]["norm"][9] / grads["relu/he"]["norm"][0]:.2f}')
assert rnd(fu, 1) == 6.4 and rnd(grads['relu/he']['norm'][9] / grads['relu/he']['norm'][0], 1) == 3.1
fd_, fw_, fw2_, m2in, m2h = [], [], [], [], []
for s in range(30):
    prm = nnet.init(sizes, 'glorot', np.random.default_rng(s))
    P, cache = nnet.forward(prm, X, 'sigmoid')
    dZ = (P - yb.reshape(-1, 1)) / len(yb)
    dn = [None] * 10
    for l in range(len(prm['W']) - 1, 0, -1):
        dZ = (dZ @ prm['W'][l].T) * nnet.ACT['sigmoid'][1](cache['Z'][l - 1])
        dn[l - 1] = np.linalg.norm(dZ)
    dn = np.array(dn)
    gr = nnet.backward(prm, cache, P, yb, 'sigmoid')
    gn = np.array([np.linalg.norm(gr['W'][l]) for l in range(10)])
    fd_.append(float(np.exp(np.mean(np.log(dn[1:] / dn[:-1])))))
    fw_.append(float(np.exp(np.mean(np.log(gn[1:] / gn[:-1])))))
    fw2_.append(float(np.exp(np.mean(np.log(gn[2:] / gn[1:-1])))))
    m2in.append(float(np.mean(cache['A'][0] ** 2)))
    m2h.append(float(np.mean([np.mean(a ** 2) for a in cache['A'][1:10]])))
print(f'review fix: error factor {np.median(fd_):.2f}, weight-gradient factor {np.median(fw_):.2f} '
      f'(layers 2-10: {np.median(fw2_):.2f}); second moments {np.median(m2in):.2f} and {np.median(m2h):.2f}')
assert rnd(np.median(fd_), 2) == 4.28 and rnd(np.median(fw_), 1) == 3.9 and rnd(np.median(fw2_), 2) == 4.15
assert rnd(np.median(m2in), 2) == 1.0 and rnd(np.median(m2h), 2) == 0.26
print('review fixes: all assertions passed')

# ---------------------------------------------------------------- tests (ML part 5 revision, Dec 2026)
# Paired tests for every comparison the page ranks, the seed as the unit (each seed fixes the
# initialization draw and the shuffling). The family of six was declared after the counts and
# medians above were known; Holm's correction is applied within it.
print('\n== Tests (ML part 5 revision, Dec 2026)')
from scipy.stats import binomtest  # noqa: E402


def sign_test(a, b):
    """Exact two-sided sign test of a > b over paired seeds, ties dropped."""
    a, b = np.asarray(a), np.asarray(b)
    k, n = int((a > b).sum()), int((a != b).sum())
    return k, n, binomtest(k, n, 0.5).pvalue


# Final training losses per seed. Section 4's loop left the last configuration's curves (ReLU, He).
final = {'relu/he': curves[:, -1].copy()}
assert np.allclose(np.median(curves, 0), train_res['relu/he']['median_curve'])
for act, sch in [('sigmoid', 'glorot'), ('tanh', 'glorot')]:
    f_ = []
    for s in range(30):
        prm = nnet.init(sizes, sch, np.random.default_rng(s))
        prm, hist = nnet.train(prm, X, yb, act, 0.05, 50, 32, np.random.default_rng(100 + s))
        f_.append(hist['train'][-1])
    final[f'{act}/{sch}'] = np.array(f_)
    assert np.isclose(np.median(f_), train_res[f'{act}/{sch}']['median_curve'][-1])
fs = final['sigmoid/glorot']
print(f'sigmoid/glorot epoch 50: min {fs.min():.4f}, max {fs.max():.4f}; runs below the base-rate loss '
      f'{base_loss:.4f}: {int((fs < base_loss).sum())} of 30')
print(f'tanh/glorot epoch 50: max {final["tanh/glorot"].max():.4f}; relu/he epoch 50: max {final["relu/he"].max():.4f}')

# Per-seed outcomes of the dying-unit experiment (section 5 repeated, outcomes kept).
outcome = {}
for lr, act in [(1.0, 'relu'), (1.0, 'leaky_relu'), (0.1, 'relu')]:
    oc = []
    for s in range(30):
        prm = nnet.init([30, 64, 64, 64, 1], 'he', np.random.default_rng(s))
        prm, hist = nnet.train(prm, X, yb, act, lr, 20, 32, np.random.default_rng(100 + s))
        if not all(np.isfinite(w).all() for w in prm['W']):
            oc.append('diverged')
        elif max(inactive_counts(prm, act)) == 64:
            oc.append('collapsed')
        else:
            oc.append('trained')
    outcome[act, lr] = np.array(oc)
    cnt = {c: int((outcome[act, lr] == c).sum()) for c in ('diverged', 'collapsed', 'trained')}
    assert cnt == dead[f'{act} lr={lr}']['classes']
    print(f'{act} lr={lr}: ' + ''.join({'diverged': 'D', 'collapsed': 'C', 'trained': '.'}[c] for c in oc))
r1, l1, r01 = outcome['relu', 1.0], outcome['leaky_relu', 1.0], outcome['relu', 0.1]
both = [(c1, c2) for c1, c2 in zip(r1, l1)]
print('ReLU (rows) against leaky ReLU (columns) at learning rate 1.0, seeds:')
for c1 in ('diverged', 'collapsed', 'trained'):
    print(f'  {c1:9s} ' + ' '.join(f'{sum(1 for a, b in both if a == c1 and b == c2):2d}'
                                   for c2 in ('diverged', 'collapsed', 'trained')))

tests = {
    'sigmoid > tanh, epoch-50 loss': sign_test(fs, final['tanh/glorot']),
    'sigmoid > ReLU, epoch-50 loss': sign_test(fs, final['relu/he']),
    'tanh > ReLU, epoch-50 loss': sign_test(final['tanh/glorot'], final['relu/he']),
    'collapsed: ReLU vs leaky, lr 1.0': sign_test(r1 == 'collapsed', l1 == 'collapsed'),
    'diverged: leaky vs ReLU, lr 1.0': sign_test(l1 == 'diverged', r1 == 'diverged'),
    'failed: ReLU lr 1.0 vs 0.1': sign_test(r1 != 'trained', r01 != 'trained'),
}
names = sorted(tests, key=lambda k: tests[k][2])
holm, run = {}, 0.0
for i, k in enumerate(names):
    run = max(run, min(1.0, (len(names) - i) * tests[k][2]))
    holm[k] = run
for k in tests:
    a, n, p = tests[k]
    print(f'{k:34s} {a} of {n} discordant seeds; exact p = {p:.3g}; Holm-adjusted p = {holm[k]:.3g}')
t = tests
assert int((fs < base_loss).sum()) == 0 and rnd(fs.min(), 4) == 0.6603 and rnd(fs.max(), 4) == 0.6672
assert rnd(final['tanh/glorot'].max(), 4) == 0.0299 and rnd(final['relu/he'].max(), 4) == 0.0036
cross = {(a, b): sum(1 for x, y in both if x == a and y == b) for a in ('diverged', 'collapsed', 'trained')
         for b in ('diverged', 'collapsed', 'trained')}
assert cross[('collapsed', 'diverged')] == 5 and cross[('diverged', 'diverged')] == 13
assert cross[('diverged', 'trained')] == 2 and cross[('trained', 'diverged')] == 1 and cross[('trained', 'trained')] == 9
for k in ('sigmoid > tanh, epoch-50 loss', 'sigmoid > ReLU, epoch-50 loss', 'tanh > ReLU, epoch-50 loss'):
    assert t[k][:2] == (30, 30) and holm[k] < 1e-7
assert t['collapsed: ReLU vs leaky, lr 1.0'][:2] == (5, 5) and t['collapsed: ReLU vs leaky, lr 1.0'][2] == 0.0625
assert rnd(holm['collapsed: ReLU vs leaky, lr 1.0'], 3) == 0.125
assert t['diverged: leaky vs ReLU, lr 1.0'][:2] == (6, 8) and rnd(t['diverged: leaky vs ReLU, lr 1.0'][2], 2) == 0.29
assert rnd(holm['diverged: leaky vs ReLU, lr 1.0'], 2) == 0.29
assert t['failed: ReLU lr 1.0 vs 0.1'][:2] == (20, 20) and holm['failed: ReLU lr 1.0 vs 0.1'] < 1e-5
print('tests: all assertions passed')

# ---------------------------------------------------------------- fix round (ML part 5, Dec 2026)
# Page numbers that earlier blocks print but do not assert, at the page's rounding (from unrounded values).
print('\n== Fix round (ML part 5, Dec 2026)')
# Section 1: values and derivatives table, derivatives at 5 and 10, identities and approximations.
sg, th, ge = tab['sigmoid'], tab['tanh'], tab['gelu']
assert [rnd(v, 4) for v in sg['f']] == [0.0474, 0.2689, 0.5, 0.7311, 0.9526]
assert [rnd(v, 4) for v in sg['df']] == [0.0452, 0.1966, 0.25, 0.1966, 0.0452]
assert [rnd(v, 4) for v in th['df']] == [0.0099, 0.42, 1.0, 0.42, 0.0099]
assert [rnd(v, 4) for v in ge['f']] == [-0.004, -0.1587, 0.0, 0.8413, 2.996]
assert [rnd(v, 4) for v in ge['df']] == [-0.0119, -0.0833, 0.5, 1.0833, 1.0119]
s5, s10 = nnet.sigmoid(np.array([5.0]))[0], nnet.sigmoid(np.array([10.0]))[0]
assert rnd(s5 * (1 - s5), 4) == 0.0066 and rnd(s10 * (1 - s10) * 1e6, 0) == 45 and rnd((1 - np.tanh(5.0) ** 2) * 1e4, 1) == 1.8
assert np.abs(np.tanh(grid) - (2 * nnet.sigmoid(2 * grid) - 1)).max() < 4e-16
assert rnd(0.25 ** 10 * 1e7, 1) == 9.5
dgg = nnet.gelu_grad(grid)
assert rnd(dgg.max(), 4) == 1.1289 and rnd(grid[dgg.argmax()], 3) == 1.414 and rnd(dgg.min(), 4) == -0.1289
assert rnd(out['gelu']['err_tanh'] * 1e4, 1) == 4.7 and rnd(out['gelu']['err_sig'], 4) == 0.0203
# Section 2: softmax values, exponentials, temperatures, Jacobian, loss and gradient (p and z were reused above).
sp, zz = np.array(out['softmax']['p']), np.array([[0.0, 1.0, 2.0]])
assert [rnd(v, 4) for v in sp] == [0.09, 0.2447, 0.6652]
assert [rnd(v, 4) for v in np.exp([0.0, 1.0, 2.0])] == [1.0, 2.7183, 7.3891] and rnd(np.exp([0.0, 1.0, 2.0]).sum(), 4) == 11.1073
assert np.isnan(naive).all() and [rnd(v, 4) for v in nnet.softmax(big[None])[0]] == [0.09, 0.2447, 0.6652]
assert [rnd(v, 4) for v in nnet.softmax(zz + 5)[0]] == [0.09, 0.2447, 0.6652]
assert [rnd(v, 4) for v in nnet.softmax(zz / 0.5)[0]] == [0.0159, 0.1173, 0.8668]
assert [rnd(v, 4) for v in nnet.softmax(zz / 2.0)[0]] == [0.1863, 0.3072, 0.5065]
assert [[rnd(v, 4) for v in row] for row in out['softmax']['J']] == [[0.0819, -0.022, -0.0599], [-0.022, 0.1848, -0.1628],
                                                   [-0.0599, -0.1628, 0.2227]]
assert rnd(-np.log(sp[2]), 4) == 0.4076 and [rnd(v, 4) for v in out['softmax']['grad']] == [0.09, 0.2447, -0.3348]
assert [rnd(v, 4) for v in fd] == [0.09, 0.2447, -0.3348]
# Section 3: every cell of the gradient-norm table, the spread across layers, the output layer.
G = {k: (np.array(v['norm']), np.array(v['std'])) for k, v in grads.items()}
cells = {  # layer 1, layer 10, ratio, SD layer 1, SD layer 10, as printed on the page
    'sigmoid/uniform': ('3.8e-09', '0.066', '5.8e-08', '0.126', '0.072'),
    'sigmoid/glorot': ('9.1e-07', '0.192', '4.7e-06', '0.163', '0.122'),
    'tanh/uniform': ('0.0037', '0.0052', '0.71', '0.423', '0.0027'),
    'tanh/glorot': ('0.554', '0.556', '1.00', '0.515', '0.213'),
    'relu/uniform': ('5.2e-05', '6.4e-05', '0.81', '0.348', '0.0001'),
    'relu/he': ('0.404', '1.25', '0.32', '0.857', '0.715'),
}


def as_page(v, text):
    """True if v, rounded half up as the page prints text, equals it."""
    if 'e' in text:
        man, ex = text.split('e')
        return rnd(v / 10 ** int(ex), len(man.split('.')[1])) == float(man)
    return rnd(v, len(text.split('.')[1])) == float(text)


for k, (l1, l10, ra, s1, s10) in cells.items():
    n_, sd_ = G[k]
    assert as_page(n_[0], l1) and as_page(n_[9], l10) and as_page(n_[0] / n_[9], ra), k
    assert as_page(sd_[0], s1) and as_page(sd_[9], s10), k
assert rnd(G['tanh/uniform'][1][0], 2) == 0.42 and rnd(G['relu/uniform'][1][0], 2) == 0.35
spread = {k: G[k][0][:10].max() / G[k][0][:10].min() for k in ('tanh/glorot', 'tanh/uniform', 'relu/uniform')}
print('max/min gradient norm over layers 1-10: ' + ', '.join(f'{k} {v:.3f}' for k, v in spread.items()))
assert rnd(spread['tanh/glorot'], 2) == 1.12 and rnd(spread['tanh/uniform'], 1) == 1.5 and rnd(spread['relu/uniform'], 1) == 1.6
assert G['relu/uniform'][0][:10].max() < 1e-4
first_out = G['sigmoid/glorot'][0][0] / G['sigmoid/glorot'][0][10]
print(f'sigmoid/glorot layer 1 / output layer gradient norm: {first_out:.3g}')
assert first_out < 2e-6 and rnd(G['sigmoid/glorot'][0][10], 3) == 0.562
# Section 4: the training table, medians and interquartile ranges at epochs 1, 10 and 50.
table = {'sigmoid/glorot': [(0.6609, 0.6606, 0.6619), (0.6609, 0.6604, 0.6622), (0.6609, 0.6605, 0.6614)],
         'tanh/glorot': [(0.1054, 0.0990, 0.1151), (0.0394, 0.0367, 0.0431), (0.0020, 0.0013, 0.0102)],
         'relu/he': [(0.1673, 0.1369, 0.1952), (0.0190, 0.0136, 0.0244), (0.0003, 0.0002, 0.0004)]}
for k, rows in table.items():
    tr = train_res[k]
    for e, (m_, a_, b_) in zip((1, 10, 50), rows):
        assert (rnd(tr['median_curve'][e - 1], 4), rnd(tr['q1_curve'][e - 1], 4), rnd(tr['q3_curve'][e - 1], 4)) == (m_, a_, b_), (k, e)
# Section 5: collapsed losses, inactive units, units added at learning rate 0.1.
cl_ = dead['relu lr=1.0']['collapsed_loss']
assert rnd(min(cl_), 4) == 0.6604 and rnd(max(cl_), 4) == 0.6649
for key, (m_, mx) in {'relu lr=0.1': (1, 4), 'relu lr=1.0': (4, 25), 'leaky_relu lr=1.0': (11, 26)}.items():
    it_ = dead[key]['inactive_trained']
    assert np.median(it_) == m_ and max(it_) == mx, key
ii_ = dead['relu lr=0.1']['init_inactive']
assert np.median(ii_) == 1 and max(ii_) == 4
added = []
for s in range(30):  # section 5's units added during training, kept for ReLU at learning rate 0.1
    prm = nnet.init([30, 64, 64, 64, 1], 'he', np.random.default_rng(s))
    c0 = inactive_counts(prm, 'relu')
    prm, _ = nnet.train(prm, X, yb, 'relu', 0.1, 20, 32, np.random.default_rng(100 + s))
    added.append(sum(max(0, a - b) for a, b in zip(inactive_counts(prm, 'relu'), c0)))
print(f'ReLU lr=0.1: most inactive units added by training in one run: {max(added)}')
assert max(added) == 2
# Worked problem 4: Phi(-sqrt 2).
assert rnd(1 - Phi(r2), 5) == 0.07865
print('fix round: all assertions passed')
