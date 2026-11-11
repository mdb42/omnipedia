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
