"""Numbers for the Library article introduction-to-neural-networks.

1. One artificial neuron on real data: logistic regression (no penalty) of malignancy on two
   measurements of the breast cancer data (Wolberg et al., 1993), mean radius and mean texture,
   each standardized over all 569 tumors. Its weights, and the neuron's computation for tumor 0
   and for one benign tumor (the first in the file); training accuracy; the same weights with a
   step activation instead of the sigmoid.
2. A McCulloch-Pitts-style threshold network for XOR: hidden units step(x1 - x2 - 0.5) and
   step(x2 - x1 - 0.5), output step(h1 + h2 - 0.5); its table.
3. Two linear layers collapse into one: a random 3-4-2 network with identity activations equals
   the single linear map W1 W2 (largest difference).
4. Parameter counts: the 784-256-128-10 network of James et al. (2021, Section 10.2), its
   multinomial logistic regression comparison (785 x 9), and the 13-16-3 network for the wine data
   (the multilayer-perceptron article's).
Writes data/introduction-to-neural-networks.json for tools/figures/introduction-to-neural-networks.py.

Run: python tools/experiments/data-science/introduction-to-neural-networks.py
"""
import os
import sys

import numpy as np
from sklearn.datasets import load_breast_cancer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402

out = {}

print('=== 1. One neuron ===')
bc = load_breast_cancer()
names = list(bc.feature_names)
cols = [names.index('mean radius'), names.index('mean texture')]
Xraw = bc.data[:, cols]
y = (bc.target == 0).astype(int)
sc = StandardScaler().fit(Xraw)
X = sc.transform(Xraw)
print('means', np.round(sc.mean_, 4), 'sds', np.round(sc.scale_, 4))
m = LogisticRegression(penalty=None, tol=1e-10, max_iter=10000).fit(X, y)  # run to the exact MLE
w, b = m.coef_[0], m.intercept_[0]
print('weights', np.round(w, 4), 'bias', round(b, 4))
benign = int(np.where(y == 0)[0][0])
cases = {}
for i in (0, benign):
    z = X[i] @ w + b
    p = 1 / (1 + np.exp(-z))
    print(f'tumor {i} ({"malignant" if y[i] else "benign"}): raw {Xraw[i]}, standardized {np.round(X[i], 4)}, '
          f'z = {w[0]:.4f} x {X[i, 0]:.4f} + {w[1]:.4f} x {X[i, 1]:.4f} + ({b:.4f}) = {z:.4f}, sigmoid = {p:.4f}, '
          f'step = {int(z >= 0)}')
    cases[i] = {'raw': Xraw[i].tolist(), 'x': X[i].tolist(), 'z': float(z), 'p': float(p), 'y': int(y[i])}
acc = m.score(X, y)
print(f'training accuracy {acc:.4f} ({int(round(acc * len(y)))} of {len(y)})')
step_acc = np.mean(((X @ w + b) >= 0).astype(int) == y)
print(f'step activation with the same weights: accuracy {step_acc:.4f} (identical decisions, cutoff 0.5)')
out['neuron'] = {'w': w.tolist(), 'b': float(b), 'mean': sc.mean_.tolist(), 'sd': sc.scale_.tolist(),
                 'cases': cases, 'benign_index': benign, 'acc': acc,
                 'X': X.tolist(), 'y': y.tolist()}
# boundary in raw units: w0 (r - m0)/s0 + w1 (t - m1)/s1 + b = 0
print('boundary in raw units: radius = a + c * texture with a, c =',
      np.round([sc.mean_[0] - sc.scale_[0] * (b - w[1] * sc.mean_[1] / sc.scale_[1]) / w[0],
                -sc.scale_[0] * w[1] / (sc.scale_[1] * w[0])], 4))

print('\n=== 2. XOR with threshold units ===')
step = lambda z: (np.asarray(z) >= 0).astype(int)  # noqa: E731
rows = []
for x1 in (0, 1):
    for x2 in (0, 1):
        h1 = int(step(x1 - x2 - 0.5))
        h2 = int(step(x2 - x1 - 0.5))
        o = int(step(h1 + h2 - 0.5))
        rows.append([x1, x2, h1, h2, o])
        print(f'x = ({x1}, {x2}): h1 = {h1}, h2 = {h2}, output = {o}, XOR = {x1 ^ x2}')
out['xor'] = rows

print('\n=== 3. Linear layers collapse ===')
rng = np.random.default_rng(0)
W1, b1 = rng.normal(size=(3, 4)), rng.normal(size=4)
W2, b2 = rng.normal(size=(4, 2)), rng.normal(size=2)
Xt = rng.normal(size=(5, 3))
two = (Xt @ W1 + b1) @ W2 + b2
one = Xt @ (W1 @ W2) + (b1 @ W2 + b2)
print('largest difference between the two-layer identity network and one linear map:', np.abs(two - one).max())

print('\n=== 4. Parameter counts ===')


def count(sizes):
    return sum((a + 1) * b for a, b in zip(sizes[:-1], sizes[1:]))


for s in ([784, 256, 128, 10], [13, 16, 3], [30, 16, 1], [2, 2, 1]):
    print(s, count(s), ' per layer', [(a + 1) * b for a, b in zip(s[:-1], s[1:])])
print('multinomial logistic regression on 784 pixels, 10 classes (one class as reference): 785 x 9 =', 785 * 9)
out['counts'] = {'mnist': count([784, 256, 128, 10]), 'wine': count([13, 16, 3])}

save('introduction-to-neural-networks', jsonable(out))

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from scipy.optimize import linprog  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert rnd(w[0], 4) == 3.722 and rnd(w[1], 4) == 0.9374 and rnd(b, 4) == -0.7076
assert rnd(cases[0]['z'], 4) == 1.4321 and rnd(cases[0]['p'], 4) == 0.8072
assert rnd(cases[benign]['z'], 4) == -2.4038 and rnd(cases[benign]['p'], 4) == 0.0829 and benign == 19
assert int(round(acc * len(y))) == 507 and step_acc == acc
assert count([784, 256, 128, 10]) == 235146 and count([13, 16, 3]) == 275 and 785 * 9 == 7065

# Worked problem 1: contours in the original units.
mr, mt = sc.mean_
sr, st = sc.scale_
assert (rnd(mr, 4), rnd(sr, 4), rnd(mt, 4), rnd(st, 4)) == (14.1273, 3.521, 19.2896, 4.2973)
slope = -sr * w[1] / (st * w[0])
ln9 = float(np.log(9))
icpt = {z0: mr - sr * (b - z0 - w[1] * mt / st) / w[0] for z0 in (0.0, ln9, -ln9)}
print(f'P1: slope {slope:.4f}; intercepts p=0.5 {icpt[0.0]:.4f}, p=0.9 {icpt[ln9]:.4f}, p=0.1 {icpt[-ln9]:.4f}; '
      f'spacing {sr * ln9 / w[0]:.4f}')
assert rnd(slope, 4) == -0.2064 and rnd(ln9, 4) == 2.1972
assert rnd(icpt[0.0], 4) == 18.7772 and rnd(icpt[ln9], 4) == 20.8557 and rnd(icpt[-ln9], 4) == 16.6987
assert rnd(sr * ln9 / w[0], 4) == 2.0785
# the contour formula agrees with z computed directly
for z0, a in icpt.items():
    for t in (10.0, 20.0, 30.0):
        r = a + slope * t
        assert abs(w[0] * (r - mr) / sr + w[1] * (t - mt) / st + b - z0) < 1e-12
z_all = X @ w + b
p_all = 1 / (1 + np.exp(-z_all))
mid = (p_all > 0.1) & (p_all < 0.9)
c_mid = int(((p_all[mid] >= 0.5) == y[mid]).sum())
c_out = int(((p_all[~mid] >= 0.5) == y[~mid]).sum())
print(f'P1: {mid.sum()} tumors between the contours, {c_mid} correct; {(~mid).sum()} outside, {c_out} correct')
assert (int(mid.sum()), c_mid, int((~mid).sum()), c_out) == (203, 149, 366, 358)
assert rnd(100 * c_mid / 203, 1) == 73.4 and rnd(100 * c_out / 366, 1) == 97.8 and 569 - c_mid - c_out == 62

# The two standardized measurements are not linearly separable (LP feasibility of y(w.x+b) >= 1).
ypm = np.where(y == 1, 1.0, -1.0)
Xa = np.column_stack([X, np.ones(len(y))])
lp = linprog(np.zeros(3), A_ub=-(ypm[:, None] * Xa), b_ub=-np.ones(len(y)), bounds=[(None, None)] * 3, method='highs')
print('two measurements linearly separable:', lp.status == 0)
assert lp.status == 2  # infeasible

# Worked problem 2: one hidden unit cannot do XOR; two ReLUs can.
for _ in range(1000):
    w1_, w2_, b_ = rng.normal(size=3)
    u = {(a1, a2): w1_ * a1 + w2_ * a2 + b_ for a1 in (0, 1) for a2 in (0, 1)}
    assert abs((u[0, 0] + u[1, 1]) - (u[0, 1] + u[1, 0])) < 1e-12
relu = lambda v: max(v, 0.0)  # noqa: E731
for x1 in (0, 1):
    for x2 in (0, 1):
        assert relu(x1 - x2) + relu(x2 - x1) == (x1 ^ x2)
print('P2: identity u00 + u11 = u01 + u10 checked; ReLU(x1 - x2) + ReLU(x2 - x1) = XOR')

# Worked problem 3 (Hastie et al., Exercise 11.2): small input weights give a nearly linear network.
rng3 = np.random.default_rng(0)
A3 = rng3.normal(size=(2, 8))
beta3 = rng3.normal(size=8)
b03 = 0.3
sig = lambda v: 1 / (1 + np.exp(-v))  # noqa: E731
dev = {}
for eps in (0.1, 0.01):
    f = b03 + sig(eps * X @ A3) @ beta3
    linpart = b03 + beta3.sum() / 2 + (eps / 4) * (X @ A3) @ beta3
    dev[eps] = (float(np.abs(f - linpart).max()), float(np.abs((eps / 4) * (X @ A3) @ beta3).max()))
    print(f'P3: eps {eps}: largest departure from linear {dev[eps][0]:.3e}, '
          f'{100 * dev[eps][0] / dev[eps][1]:.3f}% of the largest linear term')
assert rnd(dev[0.1][0], 4) == 0.0062 and rnd(100 * dev[0.1][0] / dev[0.1][1], 1) == 4.4
assert rnd(dev[0.01][0] * 1e6, 1) == 6.8 and rnd(100 * dev[0.01][0] / dev[0.01][1], 3) == 0.048
assert round(dev[0.1][0] / dev[0.01][0]) == 924
print('review pass: all assertions passed')

# Fix after the independent review: with direct input-output connections one hidden unit suffices.
for x1 in (0, 1):
    for x2 in (0, 1):
        hh = int(step(x1 + x2 - 1.5))
        assert int(step(x1 + x2 - 2 * hh - 0.5)) == (x1 ^ x2)
print('review fix: one hidden unit with skip connections computes XOR')

# ---------------------------------------------------------------- ML part 5 revision (Dec 2026)
print('\n== Revision checks (Dec 2026)')
n_benign = int((y == 0).sum())
print(f'benign {n_benign} of {len(y)}: all-benign accuracy {n_benign / len(y):.4f}')
assert n_benign == 357 and rnd(100 * n_benign / len(y), 1) == 62.7 and rnd(100 * acc, 1) == 89.1
md = LogisticRegression(penalty=None).fit(X, y)          # default tolerance, no penalty
ml2 = LogisticRegression().fit(X, y)                     # default L2 penalty, C = 1.0
print('default tol, no penalty: weights', np.round(md.coef_[0], 4),
      '; default L2: weights', np.round(ml2.coef_[0], 4), 'accuracy', round(ml2.score(X, y), 4))
assert (rnd(md.coef_[0][0], 4), rnd(md.coef_[0][1], 4)) == (3.7183, 0.9367)
assert (rnd(ml2.coef_[0][0], 4), rnd(ml2.coef_[0][1], 4)) == (3.3364, 0.8767)
assert int(round(ml2.score(X, y) * len(y))) == 507
assert np.abs(two - one).max() < 9e-16
print(f'P1 spacing in sds of radius: {ln9 / w[0]:.4f}')
assert rnd(ln9 / w[0], 2) == 0.59
assert 785 * 10 == 7850 and rnd(235146 / 7065, 2) == 33.28 and round(235146 / 7850) == 30
assert 569 - int(round(acc * len(y))) == 62
# Fix round: tumor values on the page, and the two penalized/unpenalized disagreements.
assert Xraw[0].tolist() == [17.99, 10.38] and Xraw[19].tolist() == [13.54, 14.36]
assert (rnd(X[0, 0], 4), rnd(X[0, 1], 4)) == (1.0971, -2.0733)
n_diff = int((ml2.predict(X) != m.predict(X)).sum())
print(f'decisions differing between the default-L2 fit and the maximum likelihood fit: {n_diff}')
assert n_diff == 2
print('revision checks: all assertions passed')
