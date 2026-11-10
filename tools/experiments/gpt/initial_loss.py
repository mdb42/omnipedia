"""Why an untrained bigram model scores worse than uniform guessing.

nn.Embedding initializes its weights from a standard normal distribution, so before training
the bigram model's logits for each character are 65 independent N(0, 1) draws. The
cross-entropy of such logits is log(sum_j exp z_j) - z_target, whose expectation is close to
ln 65 + 1/2 (since E[exp z] = exp(1/2)), not ln 65.

This script draws fresh 65 x 65 tables with numpy (seeded) and scores them on the 32
positions of the first batch that step 1_12 / 2_4 draws (random.seed(42), block 8, batch 4).
It reports the median and IQR over 30 tables, and the expectation from a large sample.

    python initial_loss.py [path/to/input.txt]
"""
import math
import random
import sys

import numpy as np

from dataset_stats import load


def main():
    text = load(sys.argv[1] if len(sys.argv) > 1 else None)
    chars = sorted(set(text))
    stoi = {c: i for i, c in enumerate(chars)}
    data = [stoi[c] for c in text]
    train = data[:int(0.9 * len(data))]
    random.seed(42)
    ix = [random.randint(0, len(train) - 8 - 1) for _ in range(4)]
    xs = np.array([train[i:i + 8] for i in ix]).ravel()
    ys = np.array([train[i + 1:i + 9] for i in ix]).ravel()
    V = len(chars)

    losses = []
    for seed in range(30):
        W = np.random.default_rng(seed).standard_normal((V, V))
        z = W[xs]                                   # (32, V) logits
        lse = np.log(np.exp(z).sum(axis=1))
        losses.append(float(np.mean(lse - z[np.arange(len(ys)), ys])))
    q1, med, q3 = np.percentile(losses, [25, 50, 75])
    print(f'untrained table on the first batch, 30 tables: median {med:.3f}, IQR {q1:.3f} to {q3:.3f}, '
          f'min {min(losses):.3f}, max {max(losses):.3f}')

    z = np.random.default_rng(1000).standard_normal((1_000_000, V))
    big = np.log(np.exp(z).sum(axis=1)) - z[:, 0]
    print(f'expected loss of N(0,1) logits over {V} classes (10^6 samples): {big.mean():.3f}')
    print(f'ln {V} = {math.log(V):.3f}; ln {V} + 1/2 = {math.log(V) + 0.5:.3f}')


if __name__ == '__main__':
    main()
