"""
db/seed.py
----------
Seeds the wiki with initial articles.
- Skips articles whose slug already exists.
- Updates category on existing articles if category is currently NULL.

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

    # ── Mathematics ──────────────────────────────────────────────────────────

    {
        'slug':     'entropy-and-information',
        'title':    'Entropy and Information',
        'category': 'Mathematics',
        'tags':     ['information theory', 'probability'],
        'body': r"""
Shannon entropy quantifies the average uncertainty in a random variable.
It is the foundational measure of information theory and appears throughout
machine learning in loss functions, compression bounds, and model evaluation.

## Definition

For a discrete random variable $X$ with probability mass function $p$:

$$
H(X) = -\sum_{x \in \mathcal{X}} p(x)\log_2 p(x)
$$

Entropy is measured in bits when the logarithm is base 2, and in nats when base $e$.
By convention, $0 \log 0 = 0$.

## Cross-Entropy and KL Divergence

Cross-entropy between a true distribution $p$ and a model distribution $q$ is:

$$
H(p, q) = -\sum_x p(x)\log q(x)
$$

The gap between cross-entropy and entropy is the KL divergence:
$D_{\mathrm{KL}}(p \| q) = H(p,q) - H(p) \geq 0$.
Minimising cross-entropy loss is therefore equivalent to minimising KL divergence
from the true distribution.

## Entropy of Common Distributions

| Distribution | Parameters | Entropy (nats) |
|---|---|---|
| Bernoulli | $p$ | $-p\ln p - (1-p)\ln(1-p)$ |
| Categorical | $k$ classes, uniform | $\ln k$ |
| Gaussian | $\mu, \sigma^2$ | $\tfrac{1}{2}\ln(2\pi e\sigma^2)$ |
| Exponential | $\lambda$ | $1 - \ln\lambda$ |
""".strip(),
    },

    {
        'slug':     'markov-chains',
        'title':    'Markov Chains',
        'category': 'Mathematics',
        'tags':     ['probability', 'stochastic processes'],
        'body': r"""
A Markov chain is a stochastic process over a set of states where the probability of
transitioning to any state depends only on the current state — not on the history
of prior states. This memoryless property is called the Markov property.

## The Markov Property

$$
P(X_{n+1} = j \mid X_n = i,\, X_{n-1},\ldots,X_0)
= P(X_{n+1} = j \mid X_n = i) = p_{ij}
$$

The values $p_{ij}$ form a *transition matrix* $P$ where each row sums to 1.

## Example Transition Matrix

| From \ To | State A | State B | State C |
|---|---|---|---|
| **State A** | 0.1 | 0.6 | 0.3 |
| **State B** | 0.4 | 0.4 | 0.2 |
| **State C** | 0.2 | 0.3 | 0.5 |

## Stationary Distribution

A distribution $\pi$ is *stationary* if $\pi P = \pi$.
For an ergodic chain, repeated application of $P$ converges to $\pi$
regardless of the starting state:

$$
\pi = \lim_{n \to \infty} \mu_0\, P^n
$$

```python
import numpy as np

def stationary_distribution(P, steps=1000):
    n = P.shape[0]
    dist = np.ones(n) / n
    for _ in range(steps):
        dist = dist @ P
    return dist
```
""".strip(),
    },

    # ── Machine Learning ─────────────────────────────────────────────────────

    {
        'slug':     'attention-mechanism',
        'title':    'Attention Mechanism',
        'category': 'Machine Learning',
        'tags':     ['machine learning', 'transformers'],
        'body': r"""
The attention mechanism allows a model to focus on relevant parts of an input sequence
when producing each element of an output sequence. It was introduced in the context of
neural machine translation and later became the foundation of the transformer architecture.

## Scaled Dot-Product Attention

Given queries $Q$, keys $K$, and values $V$, attention is computed as:

$$
\text{Attention}(Q, K, V) = \text{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V
$$

The scaling factor $\frac{1}{\sqrt{d_k}}$ prevents the dot products from growing large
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
\text{MultiHead}(Q,K,V) = \text{Concat}(\text{head}_1,\ldots,\text{head}_h)\,W^O
$$

where $\text{head}_i = \text{Attention}(QW_i^Q,\, KW_i^K,\, VW_i^V)$.
""".strip(),
    },

    {
        'slug':     'gradient-descent',
        'title':    'Gradient Descent',
        'category': 'Machine Learning',
        'tags':     ['optimisation', 'machine learning'],
        'body': r"""
Gradient descent is a first-order iterative optimisation algorithm for finding a local
minimum of a differentiable function. It is the core update rule behind training
nearly all deep learning models.

## Update Rule

Given a loss $\mathcal{L}(\theta)$ and learning rate $\eta$, parameters are updated as:

$$
\theta_{t+1} = \theta_t - \eta\,\nabla_\theta\,\mathcal{L}(\theta_t)
$$

The gradient $\nabla_\theta\,\mathcal{L}$ points in the direction of steepest ascent,
so subtracting it moves toward lower loss.

## Variants

| Variant | Batch size | Characteristic |
|---|---|---|
| Batch GD | Full dataset | Stable gradients, slow per step |
| Stochastic GD | 1 sample | Noisy, fast, can escape local minima |
| Mini-batch GD | $m$ samples | Practical balance; standard in practice |

## With Momentum

Momentum accumulates a velocity vector in the gradient direction, dampening oscillation:

$$
v_{t+1} = \beta v_t + (1-\beta)\,\nabla_\theta\,\mathcal{L}(\theta_t)
\qquad
\theta_{t+1} = \theta_t - \eta\,v_{t+1}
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
""".strip(),
    },

    # ── Data Science ─────────────────────────────────────────────────────────

    {
        'slug':     'data-science-overview',
        'title':    'Data Science: Field Overview',
        'category': 'Data Science',
        'tags':     ['data science', 'methodology'],
        'body': r"""
Data science is an interdisciplinary field that extracts knowledge and actionable insight
from structured and unstructured data. It combines statistical reasoning, machine learning,
software engineering, and domain expertise to transform raw data into decisions and products.

## Core Disciplines

A working data scientist draws on several overlapping areas:

- **Statistics and probability** — the mathematical foundation for inference, uncertainty quantification, and experimental design
- **Machine learning** — algorithms that learn patterns from data to generalise to unseen examples
- **Data engineering** — the pipelines, storage systems, and tooling that make data available and reliable
- **Visualisation and communication** — translating analytical findings into decisions by people who did not run the analysis

No practitioner is equally strong in all four. Teams distribute these strengths across roles.

## The Data Science Workflow

Most analyses follow the CRISP-DM arc (Cross-Industry Standard Process for Data Mining):

1. **Business understanding** — translate a decision problem into a measurable analytical objective
2. **Data understanding** — explore available data, assess quality, identify gaps
3. **Data preparation** — clean, join, transform, and engineer features
4. **Modelling** — select, train, and tune a model or family of models
5. **Evaluation** — assess performance against held-out data and the original objective
6. **Deployment** — integrate the model or insight into a system or workflow

Iteration between stages is the rule. Data preparation typically consumes 60–80% of project time.

## Exploratory Data Analysis

Before any model is built, exploratory data analysis (EDA) builds a mental model of the data:

- Distributions of individual variables (histograms, box plots, empirical CDFs)
- Relationships between variables (scatter plots, correlation matrices)
- Anomalies, outliers, and missing values
- Class imbalance and selection bias

EDA is not a formal stage with a fixed output — it is a habit of sustained curiosity.

## Modelling Paradigms

| Paradigm | Objective | Examples |
|---|---|---|
| Supervised learning | Predict a labelled output | Regression, classification |
| Unsupervised learning | Discover structure in unlabelled data | Clustering, dimensionality reduction |
| Self-supervised learning | Predict masked or held-out parts of the input | Language modelling, masked autoencoders |
| Reinforcement learning | Maximise cumulative reward through interaction | Policy optimisation |

## Relationship to Adjacent Fields

- **Statistics** — data science inherits statistical inference; it adds scale, automation, and a focus on prediction over explanation
- **Machine learning research** — data science applies what ML research produces
- **Data engineering** — data science consumes what data engineering builds; the boundary is porous
- **Business intelligence** — BI reports on what happened; data science attempts to explain why and predict what will happen
""".strip(),
    },

    # ── Language Models ───────────────────────────────────────────────────────

    {
        'slug':     'transformer-architecture',
        'title':    'The Transformer Architecture',
        'category': 'Language Models',
        'tags':     ['transformers', 'machine learning', 'language models'],
        'body': r"""
The transformer is a neural architecture introduced in *Attention Is All You Need*
(Vaswani et al., 2017) that has become the dominant model family across NLP,
computer vision, and multimodal learning. Unlike earlier sequence models, the
transformer relies entirely on attention mechanisms, eliminating recurrence and convolution.

## Architecture Overview

The original transformer is an encoder-decoder model:

- The **encoder** maps an input sequence to a sequence of continuous representations
- The **decoder** autoregressively generates an output sequence, attending to both its
  own prior outputs and the encoder representations

Modern language models typically use only the decoder component, trained to predict the
next token given all previous tokens (causal language modelling).

## Token Embeddings and Positional Encoding

Tokens are mapped to dense vectors via a learned embedding matrix
$E \in \mathbb{R}^{|V| \times d}$ where $|V|$ is the vocabulary size and $d$ is
the model dimension.

Since attention is permutation-invariant, positional information must be injected
explicitly. The original paper uses fixed sinusoidal encodings:

$$
PE_{(pos,\, 2i)}   = \sin\!\left(\frac{pos}{10000^{2i/d}}\right)
\qquad
PE_{(pos,\, 2i+1)} = \cos\!\left(\frac{pos}{10000^{2i/d}}\right)
$$

Modern models typically learn positional embeddings or use relative encodings
such as RoPE or ALiBi.

## The Transformer Block

Each layer consists of two sublayers, each wrapped in a residual connection and
followed by layer normalisation:

1. **Multi-head self-attention** — allows each position to attend to all others
2. **Position-wise feed-forward network** — applies a shared two-layer MLP to each position

$$
\text{FFN}(x) = \max(0,\, xW_1 + b_1)\,W_2 + b_2
$$

Residual connections are critical: they allow gradients to flow directly through the
depth of the network and enable stable training of very deep models.

## Computational Complexity

Self-attention has $O(n^2 d)$ time and space complexity in sequence length $n$.
The feed-forward sublayer has $O(nd^2)$ complexity. For typical model sizes, the FFN
dominates compute at short sequences; attention dominates at long ones.

## Variants

| Variant | Description |
|---|---|
| Encoder-only (BERT) | Bidirectional attention; suited to classification and extraction |
| Decoder-only (GPT, Claude) | Causal attention; suited to generation |
| Encoder-decoder (T5, BART) | Full architecture; suited to sequence-to-sequence tasks |
| Mixture of Experts (MoE) | Replaces dense FFN with sparse routing across many expert FFNs |
""".strip(),
    },

    {
        'slug':     'pretraining-and-scaling',
        'title':    'Pretraining and Scaling Laws',
        'category': 'Language Models',
        'tags':     ['language models', 'pretraining', 'scaling'],
        'body': r"""
Large language models acquire their capabilities primarily through pretraining:
self-supervised learning on large corpora of text. Understanding pretraining is
essential to understanding what LLMs know, where they fail, and how fine-tuning
and alignment work.

## The Pretraining Objective

The standard objective is **next-token prediction** (causal language modelling):

$$
\mathcal{L}(\theta) = -\sum_{t=1}^{T} \log P_\theta(x_t \mid x_1, \ldots, x_{t-1})
$$

The model is trained to assign high probability to each token given its left context.
This deceptively simple objective, applied at scale, produces representations that
encode syntax, semantics, factual knowledge, and reasoning patterns.

## Data Curation

The quality and composition of pretraining data is among the most consequential
decisions in LLM development:

- **Scale**: state-of-the-art models train on trillions of tokens from web crawls,
  books, code, and curated sources
- **Quality filtering**: heuristic filters remove low-quality, duplicated, and harmful content
- **Domain mixing**: the ratio of code, scientific text, and general web content affects
  downstream capabilities
- **Deduplication**: near-duplicate removal improves generalisation and reduces memorisation

## Scaling Laws

Kaplan et al. (2020) showed that loss follows a power law in model size $N$,
dataset size $D$, and compute $C$:

$$
L \propto N^{-\alpha} \qquad L \propto D^{-\beta} \qquad L \propto C^{-\gamma}
$$

**Chinchilla** (Hoffmann et al., 2022) refined this: for a fixed compute budget,
models should be trained with roughly 20 tokens per parameter. Earlier models
(GPT-3, Gopher) were significantly undertrained relative to their size.
The compute-optimal frontier satisfies:

$$
N^* \propto C^{0.5} \qquad D^* \propto C^{0.5}
$$

## Emergent Capabilities

Some capabilities appear only above a certain scale threshold, having been absent
at smaller sizes:

- Multi-step arithmetic and logical reasoning
- Few-shot in-context learning from prompt examples
- Code generation and debugging
- Language translation without explicit supervision

The interpretation of emergence is contested: some researchers argue these are genuine
phase transitions; others argue they reflect the choice of metric and would appear
smooth under a finer-grained measure.

## Infrastructure Considerations

Practical pretraining involves:

- Mixed-precision training (BF16 or FP16 with FP32 master weights)
- Gradient checkpointing to reduce activation memory
- Tensor, pipeline, and data parallelism across thousands of accelerators
- Cosine decay learning rate schedules with linear warmup

The Chinchilla result significantly changed how the field allocates compute budgets,
favouring training smaller models on more data over training the largest possible model.
""".strip(),
    },

    # ── Alignment ─────────────────────────────────────────────────────────────

    {
        'slug':     'reinforcement-learning-from-human-feedback',
        'title':    'Reinforcement Learning from Human Feedback',
        'category': 'Alignment',
        'tags':     ['alignment', 'RLHF', 'reinforcement learning'],
        'body': r"""
Reinforcement Learning from Human Feedback (RLHF) is the dominant method for aligning
language models with human preferences following pretraining. It bridges the gap between
a model that predicts text and one that behaves helpfully, harmlessly, and honestly.

## Motivation

A pretrained language model is a next-token predictor trained on internet text.
Its outputs reflect the distribution of that data — including harmful, incorrect, and
low-quality content. It has no intrinsic notion of helpfulness or user intent. RLHF
provides a mechanism to shape model behaviour toward human-preferred outputs without
requiring dense, token-level supervision.

## The RLHF Pipeline

### Supervised Fine-Tuning

The pretrained model is fine-tuned on a dataset of high-quality demonstrations:
prompt-response pairs written or curated by humans. This bootstraps the model toward
instruction-following behaviour and provides a starting point for preference learning.

### Reward Model Training

Human annotators compare pairs of model outputs for the same prompt and indicate which
they prefer. A **reward model** $r_\phi(x, y)$ is trained to predict this preference:

$$
\mathcal{L}_\text{RM}(\phi) = -\mathbb{E}_{(x,\, y_w,\, y_l)}\!
\left[\log\sigma\!\left(r_\phi(x, y_w) - r_\phi(x, y_l)\right)\right]
$$

where $y_w$ is the preferred (winning) response and $y_l$ the rejected (losing) response.

### PPO Optimisation

The SFT model initialises a **policy** $\pi_\theta$ that is optimised using
Proximal Policy Optimisation (PPO) to maximise expected reward:

$$
\mathcal{L}_\text{PPO}(\theta)
= \mathbb{E}\!\left[r_\phi(x, y)\right]
- \beta\, D_\text{KL}\!\left[\pi_\theta \| \pi_\text{SFT}\right]
$$

The KL penalty prevents the policy from drifting too far from the SFT model,
which would produce **reward hacking** — generating text that scores high on the
reward model but is low quality in ways the reward model fails to capture.

## Limitations

- **Reward hacking**: the policy exploits weaknesses in the reward model rather than
  genuinely satisfying human intent
- **Scalable oversight**: human annotators cannot reliably evaluate outputs in domains
  requiring deep expertise
- **Annotation cost**: collecting high-quality preference data at scale is expensive
- **Distribution shift**: the reward model was trained on SFT outputs; it may misrank
  outputs from a more capable policy

## Variants

| Variant | Key idea |
|---|---|
| DPO | Eliminates the explicit reward model; treats preference learning as classification directly on the policy |
| Constitutional AI / RLAIF | Replaces human labels with AI-generated labels guided by written principles |
| Process Reward Models | Reward intermediate reasoning steps, not only final outputs |
| Best-of-N sampling | Generates $N$ responses and selects the highest-scoring; simple but expensive |
""".strip(),
    },

    {
        'slug':     'constitutional-ai',
        'title':    'Constitutional AI',
        'category': 'Alignment',
        'tags':     ['alignment', 'constitutional AI', 'Anthropic', 'RLAIF'],
        'body': r"""
Constitutional AI (CAI) is Anthropic's approach to AI alignment, introduced in
*Constitutional AI: Harmlessness from AI Feedback* (Bai et al., 2022). It addresses
the scalability bottleneck of RLHF by replacing human preference annotation with
AI-generated feedback guided by a set of explicit principles — the *constitution*.

## Motivation

Standard RLHF requires human annotators to evaluate model outputs for helpfulness
and harmlessness. This creates several problems:

- **Scalability**: human annotation is expensive and slow
- **Evaluator expertise**: annotators cannot reliably judge outputs in specialised domains
- **Consistency**: human judgements are noisy and may encode conflicting values
- **Transparency**: implicit annotator preferences are difficult to audit or adjust

Constitutional AI addresses these by making the normative basis of training explicit
and using AI to apply it at scale.

## The Constitution

A *constitution* is a set of natural language principles specifying what properties
model outputs should have. For example:

> "Choose the response that is least likely to contain harmful, unethical, racist,
> toxic, dangerous, or illegal content."

> "Choose the response that is most helpful, accurate, and appropriate."

Principles can be derived from existing guidelines (e.g., the UN Declaration of
Human Rights), usage policies, or domain-specific norms. The key property is that
they are written down and inspectable.

## The CAI Pipeline

### Phase 1: Supervised Learning from AI Feedback (SL-CAI)

1. The model generates responses to potentially harmful prompts
2. The model critiques its own response according to a constitutional principle
3. The model revises the response to address the critique
4. Steps 2–3 may iterate multiple times
5. Final revised responses become supervised fine-tuning data

### Phase 2: Reinforcement Learning from AI Feedback (RLAIF)

1. The SL-CAI model generates response pairs for each prompt
2. A **feedback model** selects the preferred response according to the constitution
3. These AI preference labels train a **preference model** (analogous to the RLHF reward model)
4. The preference model provides reward signal for PPO optimisation

## Comparison to RLHF

| Dimension | RLHF | Constitutional AI |
|---|---|---|
| Feedback source | Human annotators | AI model guided by principles |
| Scalability | Limited by human throughput | Scales with compute |
| Transparency | Implicit in annotator preferences | Explicit in written principles |
| Consistency | Variable (inter-annotator disagreement) | Higher (same model, same principles) |
| Expertise ceiling | Bounded by annotator knowledge | Bounded by AI model knowledge |

## Significance

CAI represents a shift toward **scalable oversight**: as AI systems become more capable,
human oversight must be augmented by AI assistance. The constitutional framework also enables:

- **Iterative refinement** of norms without re-collecting human data
- **Auditable alignment**: the principles governing model behaviour are written down
- **Reduced annotation cost** while maintaining or improving harmlessness

Claude is trained using a descendant of the CAI framework. Subsequent Anthropic work
on model welfare, interpretability, and honesty builds on the same foundation of making
alignment criteria explicit and verifiable.
""".strip(),
    },

    # ── Technical Writing ─────────────────────────────────────────────────────

    {
        'slug':     'technical-writing-fundamentals',
        'title':    'Technical Writing Fundamentals',
        'category': 'Technical Writing',
        'tags':     ['technical writing', 'communication', 'documentation'],
        'body': r"""
Technical writing is the practice of producing clear, accurate, and useful documentation
for technical subjects and technical audiences. It differs from other writing in its
emphasis on utility over aesthetics, and in the domain knowledge required to write
accurately about complex subjects.

## Audience Analysis

Every piece of technical writing implicitly answers: *what does this reader need to
accomplish, and what do they already know?*

- **Novice readers** need conceptual scaffolding before details; analogies and definitions matter
- **Expert readers** are impatient with explanation of things they know; precision is valued
- **Mixed audiences** require layered structure: summaries at the top, depth below

Misjudging the audience is the most common source of unsuccessful technical writing.
Writing for a reader who knows more than you assume produces condescension; writing
for a reader who knows less produces impenetrable prose.

## Structure Before Prose

Experienced technical writers plan structure before writing sentences. A document
that is hard to outline is not ready to be written.

A useful general structure:

1. **Purpose** — what this document covers and for whom
2. **Prerequisites** — what the reader needs to already know
3. **Core content** — the substance, ordered logically (not chronologically)
4. **Examples** — concrete instances of abstract claims
5. **Reference** — exhaustive detail the reader need not read linearly

## Clarity Principles

**Use the active voice.** Passive constructions obscure agency and lengthen sentences.

> *Passive*: "The matrix is diagonalised by multiplying on the left by $P^{-1}$."
> *Active*: "Multiply on the left by $P^{-1}$ to diagonalise the matrix."

**Prefer concrete to abstract.** Abstract claims are harder to evaluate and remember.

> *Abstract*: "The system exhibits degraded performance under high load."
> *Concrete*: "Latency increases from 40 ms to 800 ms when concurrent requests exceed 500."

**One idea per sentence.** Long sentences with multiple subordinate clauses are harder
to parse and more likely to contain logical errors.

**Define terms at first use.** Do not assume the reader shares your vocabulary,
even if they share your field.

## Writing for Skimmability

Technical documents are rarely read linearly. Readers locate the section relevant to
their current question and read from there. Good technical writing supports this:

- Use **headings** that describe content ("Configuring the retry interval" not "Configuration")
- Use **bullet lists** for parallel items; avoid bullets for flowing argument
- Put the **most important information first** within each section (inverted pyramid)
- Use **tables and code blocks** rather than describing structured data in prose

## Mathematical Writing

When integrating mathematical notation into prose:

- Introduce notation before using it; never let a symbol appear without definition
- Distinguish between the mathematical object ($f$) and what it represents ("the loss function $f$")
- Write equations that can be read aloud as English sentences
- Follow each non-trivial equation with a sentence explaining what it means or implies
- Punctuate equations as part of the sentence that introduces them
""".strip(),
    },
]


def _get_or_create_tag(name):
    tag = Tag.query.filter_by(name=name).first()
    if not tag:
        tag = Tag(name=name)
        db.session.add(tag)
    return tag


with app.app_context():
    seeded = skipped = updated = 0

    for data in ARTICLES:
        existing = Article.query.filter_by(slug=data['slug']).first()

        if existing:
            # Back-fill category if it was added after initial seed
            if not existing.category and data.get('category'):
                existing.category = data['category']
                updated += 1
                print(f"  update {data['slug']} (category → {data['category']})")
            else:
                print(f"  skip   {data['slug']}")
                skipped += 1
            continue

        article = Article(
            slug     = data['slug'],
            title    = data['title'],
            body     = data['body'],
            category = data.get('category'),
        )
        article.tags = [_get_or_create_tag(t) for t in data['tags']]
        db.session.add(article)
        seeded += 1
        print(f"  seed   {data['slug']}")

    db.session.commit()
    print(f"\nDone — {seeded} seeded, {updated} updated, {skipped} skipped.")
