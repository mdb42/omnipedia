"""A small multilayer perceptron in NumPy, written for the Artificial Neural Networks articles.

Rows of X are examples. A network with layer sizes [p, h1, ..., hL, k] has weight matrices
W[l] of shape (n_in, n_out) and bias vectors b[l] of length n_out. Hidden layers apply the
activation g element by element; the output layer applies a sigmoid when k = 1 (binary labels
0/1) and a softmax when k > 1 (integer labels 0..k-1). The loss is the mean cross-entropy.

    Z[l] = A[l-1] W[l] + b[l],   A[l] = g(Z[l])       (A[0] = X)
    output:  P = sigmoid(Z[L+1]) or softmax(Z[L+1])

Backpropagation (mean loss over n rows):
    dZ[out] = (P - Y) / n
    dW[l] = A[l-1]^T dZ[l],   db[l] = column sums of dZ[l]
    dA[l-1] = dZ[l] W[l]^T,   dZ[l-1] = dA[l-1] * g'(Z[l-1])
"""
import numpy as np
from math import erf, sqrt, pi

_erf = np.vectorize(erf)


def sigmoid(z):
    out = np.empty_like(z, dtype=float)
    pos = z >= 0
    out[pos] = 1 / (1 + np.exp(-z[pos]))
    ez = np.exp(z[~pos])
    out[~pos] = ez / (1 + ez)
    return out


def gelu(z):
    return 0.5 * z * (1 + _erf(z / sqrt(2)))


def gelu_grad(z):
    Phi = 0.5 * (1 + _erf(z / sqrt(2)))
    phi = np.exp(-z ** 2 / 2) / sqrt(2 * pi)
    return Phi + z * phi


ACT = {
    'identity': (lambda z: z, lambda z: np.ones_like(z)),
    'sigmoid': (sigmoid, lambda z: sigmoid(z) * (1 - sigmoid(z))),
    'tanh': (np.tanh, lambda z: 1 - np.tanh(z) ** 2),
    'relu': (lambda z: np.maximum(z, 0), lambda z: (z > 0).astype(float)),
    'leaky_relu': (lambda z: np.where(z > 0, z, 0.01 * z), lambda z: np.where(z > 0, 1.0, 0.01)),
    'gelu': (gelu, gelu_grad),
}


def softmax(Z):
    Z = Z - Z.max(axis=1, keepdims=True)
    E = np.exp(Z)
    return E / E.sum(axis=1, keepdims=True)


def init(sizes, scheme, rng):
    """scheme: 'uniform' (U[-1/sqrt(n_in), 1/sqrt(n_in)]), 'glorot' (U[-a, a], a = sqrt(6/(n_in+n_out))),
    'he' (normal, sd sqrt(2/n_in)), or a float s (normal with sd s)."""
    W, b = [], []
    for n_in, n_out in zip(sizes[:-1], sizes[1:]):
        if scheme == 'uniform':
            a = 1 / np.sqrt(n_in)
            W.append(rng.uniform(-a, a, (n_in, n_out)))
        elif scheme == 'glorot':
            a = np.sqrt(6 / (n_in + n_out))
            W.append(rng.uniform(-a, a, (n_in, n_out)))
        elif scheme == 'he':
            W.append(rng.normal(0, np.sqrt(2 / n_in), (n_in, n_out)))
        else:
            W.append(rng.normal(0, float(scheme), (n_in, n_out)))
        b.append(np.zeros(n_out))
    return {'W': W, 'b': b}


def forward(params, X, act):
    g = ACT[act][0]
    A, Z = [X], []
    L = len(params['W'])
    for l in range(L):
        z = A[-1] @ params['W'][l] + params['b'][l]
        Z.append(z)
        if l < L - 1:
            A.append(g(z))
    zo = Z[-1]
    P = sigmoid(zo) if zo.shape[1] == 1 else softmax(zo)
    return P, {'A': A, 'Z': Z}


def targets(y, k):
    if k == 1:
        return np.asarray(y, float).reshape(-1, 1)
    Y = np.zeros((len(y), k))
    Y[np.arange(len(y)), y] = 1
    return Y


def loss(P, y):
    k = P.shape[1]
    eps = 1e-15
    if k == 1:
        p = np.clip(P[:, 0], eps, 1 - eps)
        y = np.asarray(y, float)
        return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))
    return float(-np.mean(np.log(np.clip(P[np.arange(len(y)), y], eps, 1))))


def backward(params, cache, P, y, act):
    dg = ACT[act][1]
    n, k = P.shape
    dZ = (P - targets(y, k)) / n
    L = len(params['W'])
    gW, gb = [None] * L, [None] * L
    for l in range(L - 1, -1, -1):
        gW[l] = cache['A'][l].T @ dZ
        gb[l] = dZ.sum(axis=0)
        if l > 0:
            dZ = (dZ @ params['W'][l].T) * dg(cache['Z'][l - 1])
    return {'W': gW, 'b': gb}


def predict(params, X, act):
    P, _ = forward(params, X, act)
    return (P[:, 0] >= 0.5).astype(int) if P.shape[1] == 1 else P.argmax(axis=1)


def train(params, X, y, act, lr, epochs, batch, rng, Xval=None, yval=None, patience=None, record=True):
    """Minibatch stochastic gradient descent. With Xval and patience, stops when the validation
    loss has not improved for `patience` epochs and returns the parameters of the best epoch.
    Returns (params, history) where history holds per-epoch training and validation losses."""
    hist = {'train': [], 'val': [], 'best_epoch': None}
    best, best_loss, wait = None, np.inf, 0
    n = len(y)
    for epoch in range(1, epochs + 1):
        order = rng.permutation(n)
        for s in range(0, n, batch):
            idx = order[s:s + batch]
            P, cache = forward(params, X[idx], act)
            g = backward(params, cache, P, y[idx], act)
            for l in range(len(params['W'])):
                params['W'][l] -= lr * g['W'][l]
                params['b'][l] -= lr * g['b'][l]
        if record or Xval is not None:
            hist['train'].append(loss(forward(params, X, act)[0], y))
        if Xval is not None:
            vl = loss(forward(params, Xval, act)[0], yval)
            hist['val'].append(vl)
            if vl < best_loss - 1e-12:
                best_loss, wait = vl, 0
                best = {'W': [w.copy() for w in params['W']], 'b': [v.copy() for v in params['b']]}
                hist['best_epoch'] = epoch
            else:
                wait += 1
                if patience is not None and wait >= patience:
                    break
    if patience is not None and best is not None:
        params = best
    return params, hist
