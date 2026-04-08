"""
db/seed.py
----------
Populates the database with the four sample wiki articles.
Skips any article whose slug already exists.

Usage:
    python db/seed.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from app.extensions import db
from app.wiki.models import Article, Tag

ARTICLES = [
    {
        'slug':  'attention-mechanism',
        'title': 'Attention Mechanism',
        'tags':  ['machine learning', 'transformers'],
        'body':  """\
The attention mechanism allows a model to focus on relevant parts of an input sequence
when producing each element of an output sequence. It was introduced in the context of
neural machine translation and later became the foundation of the transformer architecture.

## Scaled Dot-Product Attention

Given queries $Q$, keys $K$, and values $V$, attention is computed as:

$$
\\text{Attention}(Q, K, V) = \\text{softmax}\\!\\left(\\frac{QK^\\top}{\\sqrt{d_k}}\\right)V
$$

The scaling factor $\\frac{1}{\\sqrt{d_k}}$ prevents the dot products from growing large
in magnitude when $d_k$ is large, which would push the softmax into regions of
extremely small gradients.

## Implementation

```python
import torch
import torch.nn.functional as F

def scaled_dot_product_attention(Q, K, V, mask=None):
    d_k = Q.size(-1)
    scores = Q @ K.transpose(-2, -1) / d_k ** 0.5
    if mask is not None:
        scores = scores.masked_fill(mask == 0, float('-inf'))
    weights = F.softmax(scores, dim=-1)
    return weights @ V, weights
```

## Multi-Head Attention

Rather than performing a single attention pass, multi-head attention projects $Q$, $K$,
and $V$ into $h$ different subspaces and computes attention in each:

$$
\\text{MultiHead}(Q,K,V) = \\text{Concat}(\\text{head}_1,\\ldots,\\text{head}_h)\\,W^O
$$

where $\\text{head}_i = \\text{Attention}(QW_i^Q,\\, KW_i^K,\\, VW_i^V)$.
""",
    },
    {
        'slug':  'entropy-and-information',
        'title': 'Entropy and Information',
        'tags':  ['information theory', 'machine learning'],
        'body':  """\
Shannon entropy quantifies the average uncertainty in a random variable.
It is the foundational measure of information theory and appears throughout
machine learning in loss functions, compression bounds, and model evaluation.

## Definition

For a discrete random variable $X$ with probability mass function $p$:

$$
H(X) = -\\sum_{x \\in \\mathcal{X}} p(x)\\log_2 p(x)
$$

Entropy is measured in bits when the logarithm is base 2, and in nats when base $e$.
By convention, $0 \\log 0 = 0$.

## Cross-Entropy and KL Divergence

Cross-entropy between a true distribution $p$ and a model distribution $q$ is:

$$
H(p, q) = -\\sum_x p(x)\\log q(x)
$$

The gap between cross-entropy and entropy is the KL divergence:
$D_{\\mathrm{KL}}(p \\| q) = H(p,q) - H(p) \\geq 0$.
Minimising cross-entropy loss is therefore equivalent to minimising KL divergence
from the true distribution.

## Entropy of Common Distributions

| Distribution | Parameters | Entropy (nats) |
|---|---|---|
| Bernoulli | $p$ | $-p\\ln p - (1-p)\\ln(1-p)$ |
| Categorical | $k$ classes, uniform | $\\ln k$ |
| Gaussian | $\\mu, \\sigma^2$ | $\\tfrac{1}{2}\\ln(2\\pi e\\sigma^2)$ |
| Exponential | $\\lambda$ | $1 - \\ln\\lambda$ |
""",
    },
    {
        'slug':  'gradient-descent',
        'title': 'Gradient Descent',
        'tags':  ['optimisation', 'machine learning'],
        'body':  """\
Gradient descent is a first-order iterative optimisation algorithm for finding a local
minimum of a differentiable function. It is the core update rule behind training
nearly all deep learning models.

## Update Rule

Given a loss $\\mathcal{L}(\\theta)$ and learning rate $\\eta$, parameters are updated as:

$$
\\theta_{t+1} = \\theta_t - \\eta\\,\\nabla_\\theta\\,\\mathcal{L}(\\theta_t)
$$

The gradient $\\nabla_\\theta\\,\\mathcal{L}$ points in the direction of steepest ascent,
so subtracting it moves toward lower loss.

## Variants

| Variant | Batch size | Characteristic |
|---|---|---|
| Batch GD | Full dataset | Stable, slow per step |
| Stochastic GD | 1 sample | Noisy, fast, escapes local minima |
| Mini-batch GD | $m$ samples | Practical balance; standard in practice |

## With Momentum

Momentum accumulates a velocity vector in the gradient direction, dampening oscillation:

$$
v_{t+1} = \\beta v_t + (1-\\beta)\\,\\nabla_\\theta\\,\\mathcal{L}(\\theta_t)
\\qquad
\\theta_{t+1} = \\theta_t - \\eta\\,v_{t+1}
$$

## Implementation

```python
def sgd(params, grads, lr=0.01, momentum=0.9, velocity=None):
    if velocity is None:
        velocity = [0.0] * len(params)
    updated = []
    for p, g, v in zip(params, grads, velocity):
        v_new = momentum * v + (1 - momentum) * g
        updated.append((p - lr * v_new, v_new))
    return updated
```
""",
    },
    {
        'slug':  'markov-chains',
        'title': 'Markov Chains',
        'tags':  ['probability', 'stochastic processes'],
        'body':  """\
A Markov chain is a stochastic process over a set of states where the probability of
transitioning to any state depends only on the current state — not on the history
of prior states. This memoryless property is called the Markov property.

## The Markov Property

$$
P(X_{n+1} = j \\mid X_n = i,\\, X_{n-1},\\ldots,X_0) = P(X_{n+1} = j \\mid X_n = i) = p_{ij}
$$

The values $p_{ij}$ form a *transition matrix* $P$ where each row sums to 1.

## Example Transition Matrix

| From \\ To | State A | State B | State C |
|---|---|---|---|
| **State A** | 0.1 | 0.6 | 0.3 |
| **State B** | 0.4 | 0.4 | 0.2 |
| **State C** | 0.2 | 0.3 | 0.5 |

## Stationary Distribution

A distribution $\\pi$ is *stationary* if $\\pi P = \\pi$.
For an ergodic chain, repeated application of $P$ converges to $\\pi$
regardless of the starting state:

$$
\\pi = \\lim_{n \\to \\infty} \\mu_0\\, P^n
$$

```python
import numpy as np

def stationary_distribution(P, steps=1000):
    n = P.shape[0]
    dist = np.ones(n) / n          # uniform start
    for _ in range(steps):
        dist = dist @ P
    return dist
```
""",
    },
]


def get_or_create_tag(name):
    tag = Tag.query.filter_by(name=name).first()
    if not tag:
        tag = Tag(name=name)
        db.session.add(tag)
    return tag


with app.app_context():
    seeded = 0
    skipped = 0
    for data in ARTICLES:
        if Article.query.filter_by(slug=data['slug']).first():
            print(f"  skip  {data['slug']}")
            skipped += 1
            continue
        article = Article(
            slug  = data['slug'],
            title = data['title'],
            body  = data['body'],
        )
        article.tags = [get_or_create_tag(t) for t in data['tags']]
        db.session.add(article)
        seeded += 1
        print(f"  seed  {data['slug']}")

    db.session.commit()
    print(f"\nDone — {seeded} seeded, {skipped} skipped.")
