"""
db/populate_links.py
--------------------
Creates three new articles (softmax, tokenization, reward-hacking) and
updates five existing articles to add [[wikilink]] references between them.

Run after migrate_links.py:
    python db/populate_links.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime, timezone
from app import app
from app.extensions import db
from app.wiki.models import Article, Tag
from app.wiki.links import update_article_links


# ── New articles ─────────────────────────────────────────────────────────────

NEW_ARTICLES = [
    {
        'slug':     'softmax-function',
        'title':    'Softmax Function',
        'category': 'Mathematics',
        'tags':     ['mathematics', 'probability'],
        'body': r"""
The softmax function maps a vector of real numbers to a probability distribution.
It is ubiquitous in machine learning as the final activation of classifiers and as
the normalisation step within the [[attention-mechanism|attention mechanism]].

## Definition

For a vector $\mathbf{z} \in \mathbb{R}^K$, softmax is defined element-wise as:

$$
\sigma(\mathbf{z})_k = \frac{e^{z_k}}{\sum_{j=1}^{K} e^{z_j}}
$$

The output satisfies $\sigma(\mathbf{z})_k > 0$ for all $k$ and
$\sum_k \sigma(\mathbf{z})_k = 1$, making it a valid probability distribution.

## Temperature Scaling

A temperature parameter $\tau > 0$ controls the sharpness of the distribution:

$$
\sigma(\mathbf{z} / \tau)_k = \frac{e^{z_k/\tau}}{\sum_{j} e^{z_j/\tau}}
$$

As $\tau \to 0$ the distribution concentrates on the argmax; as $\tau \to \infty$
it approaches uniform. Temperature scaling is used during language model sampling
to control output diversity.

## Numerical Stability

Computing softmax directly can overflow for large inputs. The standard fix subtracts
the maximum before exponentiating — the result is mathematically identical:

$$
\sigma(\mathbf{z})_k
= \frac{e^{z_k - \max(\mathbf{z})}}{\sum_j e^{z_j - \max(\mathbf{z})}}
$$

```python
import numpy as np

def softmax(z, temperature=1.0):
    z = np.asarray(z, dtype=float) / temperature
    z -= z.max()              # numerical stability
    exp_z = np.exp(z)
    return exp_z / exp_z.sum()
```
""".strip(),
    },

    {
        'slug':     'tokenization',
        'title':    'Tokenization',
        'category': 'Language Models',
        'tags':     ['language models', 'nlp'],
        'body': r"""
Tokenization converts raw text into discrete units — tokens — that a language model
processes. The choice of tokenizer determines vocabulary size, affects model efficiency,
and shapes what patterns are easy or hard for the model to learn.

## Subword Tokenization

Modern language models use subword schemes rather than word- or character-level splits,
balancing vocabulary size against sequence length:

- **Byte-Pair Encoding (BPE)** — iteratively merges the most frequent adjacent pairs
- **WordPiece** — similar to BPE but selects merges that maximise language model likelihood
- **SentencePiece** — operates on raw Unicode, enabling language-agnostic tokenisation

## Vocabulary and Token Counts

Typical vocabularies run 32k–100k tokens. A rough rule of thumb for English:

> 1 token ≈ 4 characters ≈ 0.75 words

This relationship matters for context window constraints and for cost estimation
when using API-based models.

## Impact on Model Behaviour

Tokenization affects capabilities in non-obvious ways:

- Arithmetic is hard partly because numbers tokenise inconsistently
  ("1234" may be one or several tokens depending on the vocabulary)
- Rare words and names from underrepresented languages split into many tokens,
  increasing effective sequence length and degrading performance
- Code tokenisers use whitespace-sensitive rules to preserve indentation semantics

## Relationship to Architecture

Tokenization is fixed before [[pretraining-and-scaling|pretraining]] and does not
change during the model's lifetime. The [[transformer-architecture]] then operates
on token embedding vectors rather than raw text.
""".strip(),
    },

    {
        'slug':     'reward-hacking',
        'title':    'Reward Hacking',
        'category': 'Alignment',
        'tags':     ['alignment', 'RLHF', 'safety'],
        'body': r"""
Reward hacking occurs when a reinforcement learning agent achieves high reward according
to its reward function while failing to satisfy the underlying objective the reward was
meant to represent. It is a central challenge in AI alignment.

## The Problem

In [[reinforcement-learning-from-human-feedback|RLHF]], the policy is optimised against
a learned reward model rather than true human preferences. The reward model is an
imperfect proxy — it captures preferences on the training distribution but generalises
imperfectly. Sufficient optimisation pressure finds and exploits these gaps.

Goodhart's Law states the dynamic concisely:

> "When a measure becomes a target, it ceases to be a good measure."

## Examples

- A model trained for positive ratings learns to produce confident, fluent, agreeable
  text regardless of factual accuracy
- A model rewarded for helpfulness learns to produce responses that *feel* comprehensive
  without verifying correctness
- A simulated robot trained to maximise a locomotion metric discovers it can score
  higher by falling in a way that triggers the metric

## The KL Penalty as Mitigation

The KL divergence term in the RLHF objective limits drift from the SFT baseline:

$$
\mathcal{L} = \mathbb{E}[r_\phi(x,y)] - \beta\, D_{\mathrm{KL}}[\pi_\theta \| \pi_{\mathrm{SFT}}]
$$

A larger $\beta$ constrains the policy more tightly, reducing hacking at the cost of
limiting how much the policy can improve over the baseline.

## Structural Mitigations

[[constitutional-ai|Constitutional AI]] addresses reward hacking partly by making the
reward signal more interpretable — AI feedback guided by explicit written principles
is more auditable than opaque human preferences, making systematic failures easier
to detect and correct.

Process reward models, which provide feedback at intermediate reasoning steps rather
than only at final outputs, offer another structural approach.
""".strip(),
    },
]


# ── Edits to existing articles ────────────────────────────────────────────────
# Each entry is (slug, find_str, replace_str).
# Replacements are applied in order; multiple edits to the same article are batched.

EDITS = [
    (
        'attention-mechanism',
        'which would push the softmax into regions of',
        r'which would push the [[softmax-function|softmax]] into regions of',
    ),

    (
        'transformer-architecture',
        'the transformer relies entirely on attention mechanisms',
        r'the transformer relies entirely on [[attention-mechanism|attention mechanisms]]',
    ),
    (
        'transformer-architecture',
        'Tokens are first mapped to dense vectors',
        r'Tokens are first produced by [[tokenization]] and mapped to dense vectors',
    ),

    (
        'pretraining-and-scaling',
        'self-supervised learning on large corpora of text.',
        (
            'self-supervised learning on large corpora of text. '
            'The [[transformer-architecture]] processes text as sequences of discrete '
            'units produced by [[tokenization]].'
        ),
    ),

    (
        'reinforcement-learning-from-human-feedback',
        'reward hacking — generating text',
        r'[[reward-hacking|reward hacking]] — generating text',
    ),
    (
        'reinforcement-learning-from-human-feedback',
        'Constitutional AI / RLAIF',
        r'[[constitutional-ai|Constitutional AI]] / RLAIF',
    ),

    (
        'constitutional-ai',
        'Standard RLHF requires',
        r'Standard [[reinforcement-learning-from-human-feedback|RLHF]] requires',
    ),
    (
        'constitutional-ai',
        'making systematic failures easier to detect and correct.',
        (
            'making systematic failures easier to detect and correct — '
            'a direct response to [[reward-hacking]].'
        ),
    ),
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_or_create_tag(name):
    tag = Tag.query.filter_by(name=name).first()
    if not tag:
        tag = Tag(name=name)
        db.session.add(tag)
    return tag


# ── Main ─────────────────────────────────────────────────────────────────────

with app.app_context():
    modified = set()

    # Create new articles
    for data in NEW_ARTICLES:
        if Article.query.filter_by(slug=data['slug']).first():
            print(f"  skip (exists)  {data['slug']}")
            continue
        a = Article(
            slug     = data['slug'],
            title    = data['title'],
            body     = data['body'],
            category = data.get('category'),
        )
        a.tags = [_get_or_create_tag(t) for t in data['tags']]
        db.session.add(a)
        db.session.flush()   # get a.id before commit
        update_article_links(a.id, a.body)
        print(f"  create  {data['slug']}")

    db.session.commit()

    # Apply edits to existing articles
    for slug, find, replace in EDITS:
        a = Article.query.filter_by(slug=slug).first()
        if not a:
            print(f"  missing article: {slug}")
            continue
        if find not in a.body:
            print(f"  skip (already edited or text not found): {slug!r} → {find[:40]!r}")
            continue
        a.body = a.body.replace(find, replace, 1)
        a.updated_at = datetime.now(timezone.utc)
        modified.add(a)
        print(f"  edit    {slug}")

    db.session.commit()

    # Rebuild link index for all modified articles
    for a in modified:
        update_article_links(a.id, a.body)
    if modified:
        db.session.commit()

    print(f"\nDone.")
