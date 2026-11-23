"""Numbers for the Library article computer-vision.

Data: the handwritten digits shipped with scikit-learn (sklearn.datasets.load_digits), 1,797
images of 8 x 8 pixels with gray levels 0-16, a copy of the test part of the UCI "Optical
Recognition of Handwritten Digits" data (Alpaydin and Kaynak, 1998).

1. Worked convolution: image 7 of the file (a 7), the 3 x 3 vertical-edge kernel
   [[-1, 0, 1]] * 3 (Prewitt) applied as a 'valid' cross-correlation, which is what CNN libraries
   compute and call convolution, giving a 6 x 6 feature map; one window written out; ReLU; then
   2 x 2 max pooling to 3 x 3. Also the horizontal-edge kernel (the transpose).
2. Shift experiment, 30 splits (seeds 0-29): stratified halves (898 training, 899 test images),
   pixels divided by 16. Three classifiers trained on unshifted training images:
   - multinomial logistic regression on the 64 pixels (scikit-learn, L2, C = 1, lbfgs);
   - an MLP with one hidden layer of 64 ReLU units (scikit-learn MLPClassifier, Adam, alpha 1e-4,
     max_iter 2000, random_state = seed);
   - a small convolutional network written here in NumPy: 8 filters of 3 x 3 (valid, stride 1),
     ReLU, 2 x 2 max pooling, a dense softmax layer of 10; 810 parameters; He initialization
     (seed), Adam (learning rate 0.01), mini-batches of 32, 60 epochs, cross-entropy loss.
   Each is tested on the test images as they are and shifted by one pixel (right, left, down,
   up; the vacated column or row filled with 0, the background). Accuracy median and IQR over
   the 30 splits; the shifted figure is the mean over the four directions.
3. A finite-difference check of the convolutional network's gradients.
Writes data/computer-vision.json for tools/figures/computer-vision.py.

Run: python tools/experiments/data-science/computer-vision.py   (a few minutes)
"""
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.datasets import load_digits
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedShuffleSplit
from sklearn.neural_network import MLPClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsdata import jsonable, save  # noqa: E402

warnings.filterwarnings('ignore', category=ConvergenceWarning)
OUT = {}

digits = load_digits()
IMG = digits.images.astype(float)          # (1797, 8, 8), 0..16
Y = digits.target
print('images', IMG.shape, 'classes', np.bincount(Y))


# ---------------------------------------------------------------- 1. worked convolution
def xcorr_valid(img, k):
    h, w = img.shape
    kh, kw = k.shape
    out = np.zeros((h - kh + 1, w - kw + 1))
    for i in range(out.shape[0]):
        for j in range(out.shape[1]):
            out[i, j] = np.sum(img[i:i + kh, j:j + kw] * k)
    return out


def maxpool2(a):
    h, w = a.shape
    return a.reshape(h // 2, 2, w // 2, 2).max(axis=(1, 3))


k_idx = 7
img = IMG[k_idx]
print('\nimage', k_idx, 'label', Y[k_idx])
print(img.astype(int))
KV = np.array([[-1, 0, 1], [-1, 0, 1], [-1, 0, 1]], dtype=float)
KH = KV.T
fv = xcorr_valid(img, KV)
fh = xcorr_valid(img, KH)
print('vertical-edge map\n', fv.astype(int))
print('horizontal-edge map\n', fh.astype(int))
# one window written out: top-left corner of the window at row r, column c
r, c = 1, 2
win = img[r:r + 3, c:c + 3]
print('window at', (r, c), '\n', win.astype(int), '\nproducts\n', (win * KV).astype(int), '\nsum', np.sum(win * KV))
relu_v = np.maximum(fv, 0)
pool_v = maxpool2(relu_v)
print('relu\n', relu_v.astype(int), '\npooled\n', pool_v.astype(int))
# true convolution flips the kernel: for KV the flip negates it
conv_true = xcorr_valid(img, KV[::-1, ::-1])
print('true convolution = -cross-correlation for this kernel:', np.allclose(conv_true, -fv))
OUT['worked'] = dict(index=k_idx, label=int(Y[k_idx]), image=img, kv=KV, fv=fv, fh=fh,
                     window_rc=[r, c], window=win, window_sum=float(np.sum(win * KV)),
                     relu=relu_v, pooled=pool_v, relu_h=np.maximum(fh, 0))


# ---------------------------------------------------------------- 2. the CNN in NumPy
def im2col(X):
    """(n, 8, 8) -> (n, 6, 6, 9) patches, patch order row-major over the 3 x 3 window."""
    n = X.shape[0]
    P = np.empty((n, 6, 6, 9))
    t = 0
    for di in range(3):
        for dj in range(3):
            P[..., t] = X[:, di:di + 6, dj:dj + 6]
            t += 1
    return P


class CNN:
    def __init__(self, F=8, seed=0):
        rng = np.random.default_rng(seed)
        self.F = F
        self.p = {
            'W': rng.normal(0, np.sqrt(2 / 9), (9, F)),
            'b': np.zeros(F),
            'V': rng.normal(0, np.sqrt(2 / (9 * F)), (9 * F, 10)),
            'c': np.zeros(10),
        }

    def n_params(self):
        return sum(v.size for v in self.p.values())

    def forward(self, X):
        P = im2col(X)
        Z = P @ self.p['W'] + self.p['b']                     # (n, 6, 6, F)
        A = np.maximum(Z, 0)
        n, F = X.shape[0], self.F
        A6 = A.reshape(n, 3, 2, 3, 2, F)
        H = A6.max(axis=(2, 4))                               # (n, 3, 3, F)
        flat = H.reshape(n, -1)
        logits = flat @ self.p['V'] + self.p['c']
        return P, Z, A6, H, flat, logits

    @staticmethod
    def softmax(z):
        z = z - z.max(axis=1, keepdims=True)
        e = np.exp(z)
        return e / e.sum(axis=1, keepdims=True)

    def loss_grad(self, X, y):
        P, Z, A6, H, flat, logits = self.forward(X)
        n, F = X.shape[0], self.F
        prob = self.softmax(logits)
        loss = -np.mean(np.log(prob[np.arange(n), y] + 1e-300))
        d = prob.copy()
        d[np.arange(n), y] -= 1
        d /= n
        g = {'V': flat.T @ d, 'c': d.sum(0)}
        dH = (d @ self.p['V'].T).reshape(n, 3, 3, F)
        # route each pooled gradient to the first maximal entry of its 2 x 2 window
        win = A6.transpose(0, 1, 3, 5, 2, 4).reshape(n, 3, 3, F, 4)
        arg = win.argmax(axis=-1)
        mask = np.zeros_like(win)
        np.put_along_axis(mask, arg[..., None], 1.0, axis=-1)
        dwin = mask * dH[..., None]
        dA = dwin.reshape(n, 3, 3, F, 2, 2).transpose(0, 1, 4, 2, 5, 3).reshape(n, 6, 6, F)
        dZ = dA * (Z > 0)
        g['W'] = P.reshape(-1, 9).T @ dZ.reshape(-1, F)
        g['b'] = dZ.reshape(-1, F).sum(0)
        return loss, g

    def fit(self, X, y, epochs=60, batch=32, lr=0.01, seed=0):
        rng = np.random.default_rng(seed + 10_000)
        m = {k: np.zeros_like(v) for k, v in self.p.items()}
        v2 = {k: np.zeros_like(v) for k, v in self.p.items()}
        b1, b2, eps, t = 0.9, 0.999, 1e-8, 0
        for _ in range(epochs):
            order = rng.permutation(len(X))
            for s in range(0, len(X), batch):
                idx = order[s:s + batch]
                _, g = self.loss_grad(X[idx], y[idx])
                t += 1
                for k in self.p:
                    m[k] = b1 * m[k] + (1 - b1) * g[k]
                    v2[k] = b2 * v2[k] + (1 - b2) * g[k] ** 2
                    mh = m[k] / (1 - b1 ** t)
                    vh = v2[k] / (1 - b2 ** t)
                    self.p[k] -= lr * mh / (np.sqrt(vh) + eps)
        return self

    def predict(self, X):
        return self.forward(X)[-1].argmax(1)


# ---------------------------------------------------------------- 3. gradient check
rng = np.random.default_rng(123)
net = CNN(F=3, seed=1)
Xc, yc = IMG[:6] / 16, Y[:6]
_, g = net.loss_grad(Xc, yc)
worst = 0.0
for k in net.p:
    it = np.nditer(net.p[k], flags=['multi_index'])
    for _ in it:
        i = it.multi_index
        old = net.p[k][i]
        net.p[k][i] = old + 1e-6
        lp, _ = net.loss_grad(Xc, yc)
        net.p[k][i] = old - 1e-6
        lm, _ = net.loss_grad(Xc, yc)
        net.p[k][i] = old
        num = (lp - lm) / 2e-6
        worst = max(worst, abs(num - g[k][i]) / max(abs(num) + abs(g[k][i]), 1e-12))
print('\ngradient check, largest relative error', worst)
OUT['gradcheck'] = worst


# ---------------------------------------------------------------- 4. shift experiment
def shift(X, dr, dc):
    out = np.zeros_like(X)
    h, w = X.shape[1:]
    rs = slice(max(dr, 0), h + min(dr, 0))
    rd = slice(max(-dr, 0), h + min(-dr, 0))
    cs = slice(max(dc, 0), w + min(dc, 0))
    cd = slice(max(-dc, 0), w + min(-dc, 0))
    out[:, rs, cs] = X[:, rd, cd]
    return out


SHIFTS = {'right': (0, 1), 'left': (0, -1), 'down': (1, 0), 'up': (-1, 0)}
Xall = IMG / 16
models = ['logistic', 'mlp', 'cnn']
acc = {m: {'none': [], **{s: [] for s in SHIFTS}} for m in models}
nparams = {}
for seed in range(30):
    tr, te = next(StratifiedShuffleSplit(n_splits=1, test_size=0.5, random_state=seed).split(Xall, Y))
    Xtr, Xte, ytr, yte = Xall[tr], Xall[te], Y[tr], Y[te]
    lr = LogisticRegression(max_iter=5000).fit(Xtr.reshape(len(tr), -1), ytr)
    mlp = MLPClassifier(hidden_layer_sizes=(64,), max_iter=2000, random_state=seed).fit(Xtr.reshape(len(tr), -1), ytr)
    cnn = CNN(F=8, seed=seed).fit(Xtr, ytr, seed=seed)
    nparams = {'logistic': 65 * 10, 'mlp': 65 * 64 + 65 * 10, 'cnn': cnn.n_params()}
    tests = {'none': Xte, **{s: shift(Xte, *d) for s, d in SHIFTS.items()}}
    for name, Xt in tests.items():
        flat = Xt.reshape(len(Xt), -1)
        acc['logistic'][name].append(np.mean(lr.predict(flat) == yte))
        acc['mlp'][name].append(np.mean(mlp.predict(flat) == yte))
        acc['cnn'][name].append(np.mean(cnn.predict(Xt) == yte))
    if seed % 5 == 0:
        print('split', seed, {m: round(acc[m]['none'][-1], 3) for m in models},
              {m: round(np.mean([acc[m][s][-1] for s in SHIFTS]), 3) for m in models})
    if seed == 0:
        OUT['cnn_filters_seed0'] = cnn.p['W'].T.reshape(8, 3, 3)


def mi(v):
    v = np.asarray(v)
    q1, q2, q3 = np.percentile(v, [25, 50, 75])
    return dict(median=q2, q1=q1, q3=q3, iqr=q3 - q1)


summary = {}
print('\nparameters', nparams)
for m in models:
    sh = np.mean([acc[m][s] for s in SHIFTS], axis=0)
    summary[m] = {'none': mi(acc[m]['none']), 'shifted': mi(sh),
                  **{s: mi(acc[m][s]) for s in SHIFTS},
                  'drop': mi(np.asarray(acc[m]['none']) - sh)}
    print(f"{m:9s} unshifted {summary[m]['none']['median']:.3f} (IQR {summary[m]['none']['iqr']:.3f})"
          f"  shifted {summary[m]['shifted']['median']:.3f} (IQR {summary[m]['shifted']['iqr']:.3f})"
          f"  drop {summary[m]['drop']['median']:.3f}"
          + ''.join(f"  {s} {summary[m][s]['median']:.3f}" for s in SHIFTS))
OUT['shift'] = dict(summary=summary, raw=acc, nparams=nparams, n_train=898, n_test=899)
save('computer-vision', jsonable(OUT))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert np.sum(win * KV) == 12 and fh.max() == 33
assert pool_v.astype(int).tolist() == [[15, 25, 3], [33, 19, 0], [44, 1, 0]]
assert nparams == {'logistic': 650, 'mlp': 4810, 'cnn': 810}
assert worst < 2e-5
for m_, a_, b_, d_ in (('logistic', 0.961, 0.422, 0.539), ('mlp', 0.971, 0.454, 0.518), ('cnn', 0.973, 0.601, 0.373)):
    assert rnd(summary[m_]['none']['median'], 3) == a_ and rnd(summary[m_]['shifted']['median'], 3) == b_
    assert rnd(summary[m_]['drop']['median'], 3) == d_

# Worked problem 1: equivariance of the feature map to a one-pixel shift, away from the border.
print('Problem 1: shifting the 7 one pixel right shifts its edge map one column right')
img_r = shift(img[None], 0, 1)[0]
fv_r = xcorr_valid(img_r, KV)
same = np.array_equal(fv_r[:, 1:], fv[:, :-1])
print('  shifted map, columns 1-5, equals original map, columns 0-4:', same)
assert same
print('  new column 0 of the shifted map:', fv_r[:, 0].astype(int).tolist(), ' lost column 5 of the original:', fv[:, 5].astype(int).tolist())
lost_ink = img[:, 7].astype(int).tolist()
print('  ink in the 7\'s last column, pushed out of the frame:', lost_ink)
# the 8 x 8 general statement on random images, every direction, interior entries only
rng_e = np.random.default_rng(5)
for _ in range(200):
    Xr = rng_e.integers(0, 17, (8, 8)).astype(float)
    Kr = rng_e.normal(size=(3, 3))
    F0 = xcorr_valid(Xr, Kr)
    assert np.allclose(xcorr_valid(shift(Xr[None], 0, 1)[0], Kr)[:, 1:], F0[:, :-1])
    assert np.allclose(xcorr_valid(shift(Xr[None], 1, 0)[0], Kr)[1:, :], F0[:-1, :])

# Worked problem 2: pooling is not invariant to the same shift.
print('Problem 2: the pooled map of the shifted 7')
pool_r = maxpool2(np.maximum(fv_r, 0))
print('  original pooled\n', pool_v.astype(int), '\n  shifted pooled\n', pool_r.astype(int))
n_changed = int(np.sum(pool_r != pool_v))
print('  entries changed:', n_changed, 'of 9')
pool_r2 = maxpool2(np.maximum(xcorr_valid(shift(img[None], 0, 2)[0], KV), 0))
print('  shifted two pixels, pooled\n', pool_r2.astype(int), '\n  equals original pooled moved one block right:',
      np.array_equal(pool_r2[:, 1:], pool_v[:, :-1]))

# Worked problem 3: data augmentation with one-pixel shifts.
# Training set = the 898 training images plus their four one-pixel shifts (4,490 images).
# Logistic regression as before; the CNN trained for 12 epochs, the same number of gradient
# steps as 60 epochs on the unaugmented set.
print('Problem 3: training on one-pixel shifts (30 splits)')
aug = {m: {'none': [], 'shifted': []} for m in ('logistic', 'cnn')}
for seed in range(30):
    tr, te = next(StratifiedShuffleSplit(n_splits=1, test_size=0.5, random_state=seed).split(Xall, Y))
    Xtr, Xte, ytr, yte = Xall[tr], Xall[te], Y[tr], Y[te]
    Xa = np.concatenate([Xtr] + [shift(Xtr, *d) for d in SHIFTS.values()])
    ya = np.concatenate([ytr] * 5)
    lr = LogisticRegression(max_iter=5000).fit(Xa.reshape(len(Xa), -1), ya)
    cnn = CNN(F=8, seed=seed).fit(Xa, ya, epochs=12, seed=seed)
    tests = {'none': Xte, **{s: shift(Xte, *d) for s, d in SHIFTS.items()}}
    for mname, pred in (('logistic', lambda Z: lr.predict(Z.reshape(len(Z), -1))), ('cnn', cnn.predict)):
        aug[mname]['none'].append(np.mean(pred(tests['none']) == yte))
        aug[mname]['shifted'].append(np.mean([np.mean(pred(tests[s]) == yte) for s in SHIFTS]))
AUG = {m: {k: mi(v) for k, v in aug[m].items()} for m in aug}
for m in AUG:
    print(f"  {m:8s} as drawn {AUG[m]['none']['median']:.3f} (IQR {AUG[m]['none']['iqr']:.3f}); "
          f"shifted {AUG[m]['shifted']['median']:.3f} (IQR {AUG[m]['shifted']['iqr']:.3f})")

assert fv_r[:, 0].astype(int).tolist() == [0, 4, 6, 6, 2, 0] and fv[:, 5].astype(int).tolist() == [-39, -39, -32, -19, -4, 0]
assert lost_ink == [1, 0, 0, 0, 0, 0, 0, 0]
assert pool_r.astype(int).tolist() == [[15, 15, 25], [19, 33, 9], [22, 44, 0]] and n_changed == 7
assert np.array_equal(pool_r2[:, 1:], pool_v[:, :-1])
assert rnd(AUG['logistic']['none']['median'], 3) == 0.890 and rnd(AUG['logistic']['shifted']['median'], 3) == 0.761
assert rnd(AUG['cnn']['none']['median'], 3) == 0.974 and rnd(AUG['cnn']['shifted']['median'], 3) == 0.923
assert rnd(AUG['cnn']['shifted']['iqr'], 3) == 0.015 and rnd(AUG['logistic']['shifted']['iqr'], 3) == 0.006
print('Review pass checks passed.')

# Page strings: the numbers above as they appear on the page.
_page = (Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / 'computer-vision.md').read_text(encoding='utf-8')
for _s in ['$(0, 4, 6, 6, 2, 0)$', '$(-39, -39, -32, -19, -4, 0)$', '7 of the 9 entries differ', '15 & 15 & 25', '19 & 33 & 9', '22 & 44 & 0', '$(4, 6, 2)$', '| 0.890 (IQR 0.011) | 0.761 (IQR 0.006) |', '| 0.974 (IQR 0.011) | 0.923 (IQR 0.015) |', '| 0.961 (IQR 0.008) | 0.422 (IQR 0.013) | 0.539 |', '| 0.973 (IQR 0.011) | 0.601 (IQR 0.031) | 0.373 |']:
    assert _s in _page, _s
print('Page strings checked.')
