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
   used later in the topic.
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
