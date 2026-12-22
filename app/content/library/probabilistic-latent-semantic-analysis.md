---
title: Probabilistic Latent Semantic Analysis
summary: Hofmann's probabilistic counterpart of latent semantic indexing. The aspect model, in which each document's words are a mixture of topic distributions, and its geometry as a sub-simplex; expectation-maximization derived from a lower bound and traced by hand on six toy documents, where 20 random starts stop at four log-likelihoods and the best separates sea from travel; folding in queries and Hofmann's retrieval results; the relations to LSI, nonnegative matrix factorization and LDA; and the per-document parameters, overfitting and missing model of new documents that led to LDA, with tempered EM as Hofmann's remedy.
tags: information retrieval, topic modeling, pLSA, expectation-maximization
parent: topic-modeling
---

Probabilistic latent semantic analysis (pLSA; Hofmann, 1999a, 1999b) models each document's words as a mixture of $K$ topics, $P(w \mid d) = \sum_z P(w \mid z) P(z \mid d)$, fitted by expectation-maximization (EM). EM's updates follow from a lower bound on the log-likelihood, and no iteration lowers it. On six toy documents with $K = 2$, 20 random starts stopped at four log-likelihoods; the best, −10.55, separates a sea topic from a travel topic. Hofmann's best pLSI variant, combined with cosine term matching, had higher average precision than LSI on all four of his test collections. Limits: EM stops wherever its two steps cannot improve, and a parameter at zero stays there; pLSA has $K(M-1) + N(K-1)$ free parameters, growing with the collection, overfits, and gives a new document no probability, the two problems LDA was introduced to overcome.

Two of six tiny documents, *boat ocean* and *ship*, share no word, yet both are about the sea. The six are $d_1$ *ship ocean voyage*, $d_2$ *boat ocean*, $d_3$ *ship*, $d_4$ *voyage trip*, $d_5$ *voyage* and $d_6$ *trip*. [[latent-semantic-indexing|Latent Semantic Indexing]] brings $d_2$ and $d_3$ together by factoring their term-document matrix, but its numbers are not probabilities: its rank-2 approximation gives $d_2$ $-0.39$ of the word *trip*, and its coordinates are not shares of anything. Probabilistic latent semantic analysis builds the same kind of factorization from probabilities, so that it can say how much of each document is about the sea and how likely each word is in each document.

**Probabilistic latent semantic analysis** (pLSA) explains the co-occurrence of words by a few hidden topics, each a probability distribution over words, mixed in proportions of its own by each document. Hofmann (1999b, §3.3, p. 291) kept LSI's latent factors and changed the objective that fits them. LSI's squared error, in his words, "corresponds to an implicit additive Gaussian noise assumption on (possibly transformed) counts"; pLSA instead maximizes the likelihood of multinomial sampling, so each factor is a distribution over words and the fitted table is a probability distribution. Used for retrieval, the method is called probabilistic latent semantic indexing (pLSI; Hofmann, 1999a). Blei, Ng and Jordan (2003, §4.3) describe it as an attempt to relax the assumption of the mixture of unigrams that each document comes from a single topic: in pLSA each word occurrence has its own topic, so a document can mix several.

This page assumes [[latent-semantic-indexing|Latent Semantic Indexing]], whose six documents it reuses, [[what-is-topic-modeling|What Is Topic Modeling]] for topics and mixtures, and [[maximum-likelihood-estimation|Maximum Likelihood Estimation]]. [[model-based-clustering|Model-Based Clustering and the EM Algorithm]] is the site's home of EM for mixtures and of the weighted-counts lemma; this page carries the derivation out for pLSA, with its own E-step and both M-step updates, and it is the home of the aspect model, folding in and tempered EM. It follows Hofmann (1999a, §§2 to 6; 1999b, §3 and §4.1) and Blei, Ng and Jordan (2003, §4.3 and §7.1). The numbers on the six documents come from `plsa_toy.py` and `plsa_trace.py` in `tools/experiments/topics/`, and the figures from `tools/figures/probabilistic-latent-semantic-analysis.py`.

## The aspect model

pLSA explains every word occurrence by a hidden variable $z$, the **topic** or **aspect**, taking one of $K$ values: the document chooses a topic, and the topic chooses a word (Hofmann, 1999b, §3.1, calls this the aspect model). The probability of word $w$ in document $d$ is

$$P(w \mid d) = \sum_{z=1}^{K} P(w \mid z)\, P(z \mid d).$$

Here $P(w \mid z)$ is topic $z$'s distribution over words, shared by every document, and $P(z \mid d)$ is document $d$'s mixture of topics, a set of proportions of its own.

### The generative story

Hofmann (1999a, §2, p. 51) defines the model by a recipe that generates the collection's word occurrences one pair $(d, w)$ at a time:

1. Select a document $d$ with probability $P(d)$.
2. Pick a topic $z$ with probability $P(z \mid d)$.
3. Generate a word $w$ with probability $P(w \mid z)$.

Only the pair $(d, w)$ is recorded; $z$ is discarded. The probability of a pair is $P(d, w) = P(d) \sum_z P(w \mid z) P(z \mid d)$ (Hofmann, 1999a, eqs. 1 and 2; 1999b, eq. 1). Hofmann names two independence assumptions behind it (1999a, §2). The pairs are generated independently, which is the bag-of-words assumption. And $d$ and $w$ are **conditionally independent given $z$**: once the topic is known, which document the word came from tells nothing more about which word it is. Since the number of topics is smaller than the number of documents, $z$ acts, in Hofmann's term, as a "bottleneck variable" (1999b, §3.1): everything a document says about its words must pass through $K$ values.

By Bayes' rule the same model can be written symmetrically in documents and words (Hofmann, 1999b, eq. 2; 1999a, eq. 4):

$$P(d, w) = \sum_{z} P(z)\, P(d \mid z)\, P(w \mid z).$$

Here a topic is picked first, and it generates both a document and a word. The two forms are parameterizations of one model, and the symmetric one makes the resemblance to LSI plain, as Hofmann points out (1999b, §3.3). In matrix form it is $\hat{P} = U_z \Sigma_z V_z^{\mathsf{T}}$, with $U_z$ holding $P(d \mid z)$, $\Sigma_z$ the diagonal of the $P(z)$, and $V_z$ holding $P(w \mid z)$: a factorization with the shape of the SVD, in which the topic weights $P(z)$ stand where the singular values stood, and every entry is a probability.

### The geometry: a sub-simplex of word distributions

The bottleneck has a picture. Each document's word distribution is a weighted average of $K$ topic distributions. With a vocabulary of $M$ words, every word distribution is a point in an $(M-1)$-dimensional simplex. The model confines all of a collection's document distributions to the sub-simplex whose corners are the $K$ topics, of at most $K-1$ dimensions (Hofmann, 1999b, §3.3, p. 291). That sub-simplex is the probabilistic counterpart of LSI's rank-$k$ subspace. Unlike LSI's dimensions, the topics and the mixture weights are probabilities: nonnegative, summing to 1, and readable as "this document is two-thirds about the sea".

With three words the simplex is a triangle and can be drawn. Restrict the six documents to *ship*, *ocean* and *voyage* (dropping $d_6$, which contains none of them) and fit two topics:

{{figure: simplex.svg | Word distributions over three words as points in a triangle; each corner is a distribution that puts all its probability on one word. Two topics (diamonds) span a line segment, and pLSA must place every document's fitted distribution (crosses) on it. Notice that d1, with one of each word, lies on the segment already, while d2 ("ocean") and d3 ("ship") sit at corners off the segment and are pulled onto it, to the topic halfway between ship and ocean.}}

The best fit (log-likelihood −4.68, from 20 random starts) puts one topic at *ship* 0.5, *ocean* 0.5 and the other at *voyage* 1.0. A document the segment cannot reach is moved to the point on it that loses least likelihood. Hofmann (1999a, §4.4, eq. 10) names the rule: with the topics fixed, choosing a document's mixture by maximum likelihood projects its observed word frequencies onto the sub-simplex by Kullback–Leibler divergence, which he contrasts with the orthogonal projection that squared error would give. Restricted to these three words, $d_2$ says only *ocean*; the nearest point of the segment in that divergence is the one with the most *ocean*, the first topic itself. So the fitted $d_2$ gives *ship* probability 0.5, a word it never contains, because *ship* shares a topic with *ocean*. That loss of fit is the price of describing five documents with two topics, and the probability it moves to unseen words is the gain.

**Example (documents the fit does not move).** Restricted to these three words, $d_4$ and $d_5$ both say only *voyage*. They sit at the *voyage* corner of the triangle and stay there: that corner is itself a topic, so the model reproduces them exactly. Only $d_2$ and $d_3$ pay the price of the bottleneck here.

## Fitting the model

pLSA's parameters are fitted by maximum likelihood. With $n(d, w)$ the number of times word $w$ occurs in document $d$, they are chosen to maximize the log-likelihood of the collection:

$$\mathcal{L} = \sum_{d} \sum_{w} n(d, w) \log \sum_{z} P(w \mid z)\, P(z \mid d).$$

(The factor $P(d)$ is dropped. Its logarithm separates from the rest, $\log P(d, w) = \log P(d) + \log P(w \mid d)$, as in Hofmann (1999a, eq. 10), and its maximum-likelihood value is each document's share of the words, by the lemma proved in step 4 below.) The sum inside the logarithm makes $\mathcal{L}$ hard to maximize directly. If the topic of every word occurrence were known, the estimates would be simple counts. They are not known, and that is the situation **expectation-maximization** (EM) handles (Dempster, Laird, and Rubin, 1977), as it did for the two-component mixture of [[two-poisson-model|The 2-Poisson Model and Eliteness]]. Starting from random parameters, EM alternates two steps:

- **E-step.** For each document and word, compute the probability that each topic produced it, a posterior over a hidden variable of the kind [[rag-sequence-and-rag-token|The RAG Models]] compute over retrieved passages:
$$P(z \mid d, w) = \frac{P(w \mid z)\, P(z \mid d)}{\sum_{z'} P(w \mid z')\, P(z' \mid d)}.$$
- **M-step.** Re-estimate the parameters from the expected counts, as if each occurrence were divided among the topics in those proportions:
$$P(w \mid z) \propto \sum_{d} n(d, w)\, P(z \mid d, w), \qquad P(z \mid d) \propto \sum_{w} n(d, w)\, P(z \mid d, w).$$

Hofmann (1999b, eqs. 3 to 6; 1999a, eqs. 5 to 8) gives the same steps for the symmetric form, with $P(d \mid z)$ and $P(z)$ in place of $P(z \mid d)$. He writes that alternating them "defines a convergent procedure that approaches a local maximum of the log-likelihood" (1999a, §3, p. 51). The derivation below proves less, and Problem 4 below gives a start on the six documents that EM never leaves, at the unigram model's −15.571, far below the best fit's −10.549. No round decreases the log-likelihood. The log-likelihood is a sum of logarithms of probabilities, so it is at most 0, and a sequence that never decreases and is bounded above converges: the values of $\mathcal{L}$ settle. Where they settle depends on the start, as with [[k-means|The k-means Algorithm]]. If the parameters settle, they settle at a point that EM's two steps cannot improve, which need not be the best fit, or even a local maximum ([[em-algorithm|The EM Algorithm]] characterizes the points where EM can stop). The derivation does not prove that the parameters settle; in every run on this page they do.

### Deriving the two steps

The updates follow from a lower bound on $\mathcal{L}$. Here is the plan of the derivation. We build a function $F$ that lies below the log-likelihood everywhere. The E-step lifts $F$ to touch $\mathcal{L}$ at the current parameters, and the M-step climbs $F$; since $\mathcal{L}$ lies above $F$, it climbs at least as far.

1. **Introduce a distribution over topics for each pair.** For every $(d, w)$, let $q_{dw}(z)$ be any probability distribution over the $K$ topics. Multiply and divide inside the logarithm:
$$\log \sum_z P(w \mid z) P(z \mid d) = \log \sum_z q_{dw}(z)\, \frac{P(w \mid z) P(z \mid d)}{q_{dw}(z)}.$$
2. **Apply Jensen's inequality.** The logarithm is concave, so the log of an average is at least the average of the logs ([[probability-inequalities|Probability Inequalities: Markov, Chebyshev, Jensen and Cauchy–Schwarz]] proves the inequality for every concave function):
$$\log \sum_z q_{dw}(z)\, \frac{P(w \mid z) P(z \mid d)}{q_{dw}(z)} \;\ge\; \sum_z q_{dw}(z) \log \frac{P(w \mid z) P(z \mid d)}{q_{dw}(z)}.$$
Weighting by $n(d, w)$ and summing gives a lower bound $F(q, \text{parameters}) \le \mathcal{L}$ that holds for every choice of $q$.
3. **The E-step makes the bound tight.** The bound is an equality when $q_{dw}(z)$ is the posterior $P(z \mid d, w)$ of the E-step; [[model-based-clustering|Model-Based Clustering and the EM Algorithm]] proves the general statement, for any mixture. For pLSA, substituting the posterior shows it directly: with $q_{dw}(z) = P(w \mid z) P(z \mid d) / \sum_{z'} P(w \mid z') P(z' \mid d)$, the ratio inside the logarithm on the right is $\sum_{z'} P(w \mid z') P(z' \mid d)$ for every $z$, so the right side is the logarithm of that sum, which is the left side. With that $q$, $F = \mathcal{L}$ at the current parameters.
4. **The M-step maximizes the bound.** With $q$ fixed, $F$ is
$$F = \sum_{d,w} n(d,w) \sum_z q_{dw}(z) \left[ \log P(w \mid z) + \log P(z \mid d) \right] - \sum_{d,w} n(d,w) \sum_z q_{dw}(z) \log q_{dw}(z),$$
and the parameters appear only in the first sum. That sum splits into one piece for each topic's word distribution and one piece for each document's mixture. Each piece has its own constraint and can be maximized by itself.
    - *The topics.* Write $a_{zw} = \sum_d n(d,w)\, q_{dw}(z)$, the expected number of occurrences of word $w$ credited to topic $z$. The piece for topic $z$ is $\sum_w a_{zw} \log P(w \mid z)$, to be maximized subject to $\sum_w P(w \mid z) = 1$. With a Lagrange multiplier $\lambda_z$, set the derivative of $\sum_w a_{zw} \log P(w \mid z) - \lambda_z \left( \sum_w P(w \mid z) - 1 \right)$ with respect to $P(w \mid z)$ to zero: $a_{zw} / P(w \mid z) - \lambda_z = 0$, so $P(w \mid z) = a_{zw} / \lambda_z$. Summing over $w$ and using the constraint gives $\lambda_z = \sum_w a_{zw}$. So $P(w \mid z) = a_{zw} / \sum_{w'} a_{zw'}$, the first update.
    - *The mixtures.* Write $b_{dz} = \sum_w n(d,w)\, q_{dw}(z)$, the expected number of document $d$'s occurrences credited to topic $z$. The piece for document $d$ is $\sum_z b_{dz} \log P(z \mid d)$, to be maximized subject to $\sum_z P(z \mid d) = 1$. With a multiplier $\mu_d$, the derivative of $\sum_z b_{dz} \log P(z \mid d) - \mu_d \left( \sum_z P(z \mid d) - 1 \right)$ with respect to $P(z \mid d)$ is $b_{dz} / P(z \mid d) - \mu_d$. Setting it to zero gives $P(z \mid d) = b_{dz} / \mu_d$, and the constraint gives $\mu_d = \sum_z b_{dz}$. Each $q_{dw}$ sums to 1 over $z$, so $\mu_d = \sum_w n(d,w)$, the length of the document. So $P(z \mid d) = b_{dz} / \sum_w n(d,w)$, the second update.
    - *Why each stationary point is the maximum.* Both pieces have the form $\sum_i c_i \log p_i$, with weights $c_i \ge 0$ of total $c > 0$ and $p$ a probability distribution. The updates set $p_i = c_i / c$. For any other distribution $p$, Jensen's inequality over the indices with $c_i > 0$ gives
$$\sum_i c_i \log p_i - \sum_i c_i \log \frac{c_i}{c} = c \sum_{i:\, c_i > 0} \frac{c_i}{c} \log \frac{p_i}{c_i / c} \le c \log \sum_{i:\, c_i > 0} p_i \le c \log 1 = 0.$$
So no distribution gives a piece a larger value than its update does. This is the weighted-counts lemma of [[model-based-clustering|Model-Based Clustering and the EM Algorithm]], proved there with $\log t \le t - 1$; [[variational-inference-for-lda|Variational Inference for LDA]] cites it from this step as the **weighted-log inequality**.
5. **Why the likelihood cannot fall.** With $\theta$ the old parameters and $\theta'$ the new, $\mathcal{L}(\theta') \ge F(q, \theta') \ge F(q, \theta) = \mathcal{L}(\theta)$, by steps 2, 4 and 3. This is the monotonicity of EM, proved in general in [[model-based-clustering|Model-Based Clustering and the EM Algorithm]], and for models with any kind of missing data in [[em-algorithm|The EM Algorithm]].

The derivation shows two limits of EM. First, EM climbs, but only to a point where no single E-step and M-step can improve; nothing guarantees that this is the global maximum. The second limit comes from the multiplications in the E-step.

**Example (a zero stays zero).** If a start sets $P(\text{boat} \mid z_2) = 0$, EM can never give *boat* positive probability in topic 2. The E-step's numerator for topic 2 contains $P(\text{boat} \mid z_2)$, so every occurrence of *boat* gets posterior 0 for that topic, and the M-step gives it an expected count of 0. A parameter that reaches zero stays at zero, since every update multiplies by it, so a start with zeros can never discover the words or topics it excluded. [[model-based-clustering|Model-Based Clustering and the EM Algorithm]] shows the same lock on eleven documents, where a zero held EM at a point that is not even a stationary point of the likelihood.

### Two iterations by hand

On the six documents, run EM with $K = 2$ from a fixed start that leans slightly toward the sea in topic 1 and toward travel in topic 2, with every document's mixture even:

| | ship | boat | ocean | voyage | trip |
|---|---|---|---|---|---|
| $P(w \mid z_1)$ | 0.30 | 0.20 | 0.20 | 0.15 | 0.15 |
| $P(w \mid z_2)$ | 0.15 | 0.15 | 0.20 | 0.30 | 0.20 |

and $P(z_1 \mid d) = P(z_2 \mid d) = 0.5$ for all six documents. Every document then has the same predicted distribution, $P(w \mid d) = (0.225, 0.175, 0.200, 0.225, 0.175)$. The log-likelihood of the ten word occurrences is $\mathcal{L} = -15.906$. Values below are from `plsa_trace.py` in `tools/experiments/topics/`, rounded to three or four decimals.

**Iteration 1, E-step.** For *ship* in $d_1$ the numerators are $P(\text{ship} \mid z_1) P(z_1 \mid d_1) = 0.30 \times 0.5 = 0.150$ and $0.15 \times 0.5 = 0.075$. So $P(z_1 \mid d_1, \text{ship}) = 0.150 / 0.225 = 0.667$. Because every mixture is still even, the posterior depends only on the word, and it is the same in every document:

| Word | ship | boat | ocean | voyage | trip |
|---|---|---|---|---|---|
| $P(z_1 \mid d, w)$ | 0.667 | 0.571 | 0.500 | 0.333 | 0.429 |

**Iteration 1, M-step.** Each occurrence is split between the topics in those proportions. *ship* occurs twice, so it contributes $2 \times 0.667 = 1.333$ expected occurrences to topic 1 and 0.667 to topic 2. *voyage*, three times, contributes 1.0 and 2.0. Topic 1 receives 4.762 expected occurrences in all and topic 2 receives 5.238. Dividing each word's expected count by its topic's total:

| | ship | boat | ocean | voyage | trip |
|---|---|---|---|---|---|
| $P(w \mid z_1)$ | 0.280 | 0.120 | 0.210 | 0.210 | 0.180 |
| $P(w \mid z_2)$ | 0.127 | 0.082 | 0.191 | 0.382 | 0.218 |

Each document's mixture is its share of expected occurrences. $d_3$ (*ship*) has one occurrence, 0.667 of it in topic 1, so $P(z_1 \mid d_3) = 0.667$. $d_1$ has 1.5 of its 3 occurrences in topic 1, so it stays at 0.5:

| | $d_1$ | $d_2$ | $d_3$ | $d_4$ | $d_5$ | $d_6$ |
|---|---|---|---|---|---|---|
| $P(z_1 \mid d)$ | 0.500 | 0.536 | 0.667 | 0.381 | 0.333 | 0.429 |

The log-likelihood rises to $-15.242$. The bound of the derivation shows the mechanism at work:

- at the old parameters, with $q$ the posterior, $F = -15.906 = \mathcal{L}$;
- at the new parameters with the same $q$, $F = -15.397$;
- the true log-likelihood at the new parameters, $-15.242$, is higher still.

**Iteration 2.** Now the mixtures differ, so the same word gets different posteriors in different documents. For *ship* in $d_3$ the numerators are $0.280 \times 0.667 = 0.187$ and $0.127 \times 0.333 = 0.042$, so the posterior is 0.815. For *ship* in $d_1$, whose mixture is still even, it is 0.688. A document's other words pull each of its words toward the document's dominant topic:

| Occurrence | $P(z_1 \mid d, w)$ | Occurrence | $P(z_1 \mid d, w)$ |
|---|---|---|---|
| $d_1$ ship | 0.688 | $d_3$ ship | 0.815 |
| $d_1$ ocean | 0.524 | $d_4$ voyage | 0.253 |
| $d_1$ voyage | 0.355 | $d_4$ trip | 0.337 |
| $d_2$ boat | 0.629 | $d_5$ voyage | 0.216 |
| $d_2$ ocean | 0.559 | $d_6$ trip | 0.382 |

**Example (the mixture of a one-word document).** $d_3$'s new mixture is $P(z_1 \mid d_3) = 0.815$, and it can be read off before the M-step is run. $d_3$ contains a single word, *ship*, whose posterior in iteration 2 is 0.815. A document's mixture is its share of expected occurrences, and $d_3$ has only one, so its mixture is that occurrence's posterior, as in iteration 1.

The M-step gives $P(w \mid z_1) = (0.316, 0.132, 0.228, 0.173, 0.151)$ and $P(w \mid z_2) = (0.095, 0.071, 0.175, 0.415, 0.244)$. The mixtures are $P(z_1 \mid d) = (0.522, 0.594, 0.815, 0.295, 0.216, 0.382)$, with 0.815 for $d_3$ as the example said, and the log-likelihood is $-14.678$.

**The rest of the run.** The separation feeds on itself. The log-likelihood over the first ten iterations is $-15.906$, $-15.242$, $-14.678$, $-13.571$, $-12.050$, $-10.970$, $-10.650$, $-10.589$, $-10.571$, $-10.563$, $-10.558$. It settles at $-10.549$ by iteration 50. The parameters approach a limit that puts *ship* 0.4, *ocean* 0.4, *boat* 0.2 in topic 1 and *voyage* 0.6, *trip* 0.4 in topic 2, with every other probability tending to zero. From a start in which every parameter is positive, every update keeps them positive: each E-step numerator is a product of positive numbers, so each expected count is positive. The zeros are therefore reached only in the limit. Some are approached very fast. The smallest parameter is $5.5 \times 10^{-4}$ after 5 iterations and about $4 \times 10^{-49}$ after 10, and in the script's double-precision arithmetic it becomes exactly 0 at iteration 15, by underflow. The limit is the best solution found from random starts, described next.

### The best solution and the worse ones

EM run on the six documents with $K = 2$ from 20 random starts ended at four different values of the log-likelihood. The best one, −10.55, belongs to this solution:

| Topic | Word probabilities |
|---|---|
| Sea | ship 0.40, ocean 0.40, boat 0.20 |
| Travel | voyage 0.60, trip 0.40 |

Documents $d_2$ (*boat ocean*) and $d_3$ (*ship*) are entirely sea, and $d_4$, $d_5$ and $d_6$ entirely travel. Document $d_1$, containing *ship*, *ocean* and *voyage*, is two-thirds sea and one-third travel. The topics are the same division LSI's second dimension found, but expressed as distributions with no negative values. Because $d_3$ is entirely sea, it inherits the sea topic's whole distribution, and the model gives it probability 0.2 for *boat*, a word it does not contain, as [[what-is-topic-modeling|What Is Topic Modeling]] computes.

Each probability is a simple count: the sea topic received the five sea-word occurrences (two of *ship*, one of *boat*, two of *ocean*), and the travel topic the three of *voyage* and two of *trip*. The other starts converged to worse solutions, with log-likelihoods −11.37, −11.61 and −12.14, local optima found directly. The script is `plsa_toy.py` in `tools/experiments/topics/`.

The worse solutions divide the same ten occurrences differently (`plsa_trace.py` prints them). In each, as in the best one, every occurrence is credited wholly to one topic:

| Log-likelihood | Topic 1 | Topic 2 | Mixed documents |
|---|---|---|---|
| −11.37 | ship 2/7, voyage 3/7, trip 2/7 | boat 1/3, ocean 2/3 | $d_1$: 2/3 and 1/3 |
| −11.61 | ship 1/3, ocean 1/6, voyage 1/2 | boat 1/4, ocean 1/4, trip 1/2 | $d_4$: 1/2 and 1/2 |
| −12.14 | ship 1/3, voyage 1/2, trip 1/6 | boat 1/4, ocean 1/2, trip 1/4 | $d_1$: 2/3 and 1/3 |
| −12.14 | ship 1/2, ocean 1/4, voyage 1/4 | boat 1/6, ocean 1/6, voyage 1/3, trip 1/3 | none |
| −12.14 | ship 1/2, trip 1/2 | boat 1/6, ocean 1/3, voyage 1/2 | $d_1$: 1/3 and 2/3; $d_4$: 1/2 and 1/2 |

The first separates *boat* and *ocean*, the words of $d_2$, from everything else. The second puts the two occurrences of *ocean* in different topics. The lowest value is shared by three different solutions, whose likelihoods are all exactly $1/186{,}624$. So the 20 starts ended at six different solutions with four different values. Each is a point EM cannot leave, because of its zeros. Each also behaved as a local maximum under random search: of 9,000 small perturbations of each solution's parameters, none raised the log-likelihood. That is evidence from the script, not a proof.

{{figure: em-curves.svg | Log-likelihood against EM iteration for 20 random starts, with each line styled by the value it converged to. Every curve rises monotonically, as the derivation guarantees, but the starts end at four different levels. Notice the start that rests near −10.75 for about 200 iterations before climbing to the best solution: a run that stops when progress looks negligible can stop on a plateau.}}

Six of the 20 starts found the best solution, two reached −11.37, six −11.61, and six −12.14. The remedy used here, as for k-means, is to run EM from many starts and keep the best.

## Folding in queries, and Hofmann's retrieval results

A query is a new document, so pLSA has no mixture $P(z \mid q)$ for it. Hofmann (1999a, §4.6, p. 54) computes one by **folding in**: EM is run on the query alone, with the topics $P(w \mid z)$ held fixed, so that only the query's mixture changes in each M-step. His example on the TDT-1 broadcast news collection folds in the query *aid food medical people UN war*, built so that only a factor about the crisis in Rwanda matches every term. After the first iteration that factor has the highest weight but the others still hold more than half the probability; after further iterations it dominates, because, he writes, the aspect model "introduces feedback between the terms": the other query words raise the probability that this occurrence of *UN*, by itself best explained by a factor about Bosnia, belongs to Rwanda. The six documents show the same pull at iteration 2 of the trace in the fitting section: *ocean* has posterior 0.559 for the sea topic in $d_2$, beside *boat*, and 0.524 in $d_1$, beside *voyage*.

Take the query *boat ocean* and the best fit of the six documents (sea: *ship* 0.4, *ocean* 0.4, *boat* 0.2; travel: *voyage* 0.6, *trip* 0.4). Both words have probability zero in the travel topic. In the E-step each query word therefore has posterior 1 for the sea topic, whatever the current mixture, provided the mixture gives the sea topic some weight. The M-step then sets the mixture to entirely sea, and further rounds change nothing. That is the mixture of $d_2$ and $d_3$, so both would be retrieved, as LSI retrieved them.

Hofmann (1999a, §5.2 and §6) tested two ways of using pLSA for retrieval. PLSI-U uses as each document's vector its fitted word distribution $P(w \mid d)$, in his words "a smooth version of the empirical distribution"; PLSI-Q compares the topic mixtures $P(z \mid d)$ and $P(z \mid q)$, with queries folded in by tempered EM (described in the section on overfitting below). In both, the pLSA score was combined linearly with the cosine score of term matching, with a weight tuned by hand per collection. The collections were MED, CRAN (Cranfield), CACM and CISI, of 1,033 to 3,204 abstracts, which he calls "medium-sized"; the measure was average precision over the recall levels 10% to 90%. Models with $K$ = 32, 48, 64, 80 and 128 were trained with 10% of the data held out. For PLSI-U and PLSI-Q the best of the five models is reported; the variants PLSI-U\* and PLSI-Q\* combine all five with uniform weights, averaging their word distributions or their cosine scores (§5.2, p. 56). LSI is reported at its best dimension between 32 and 512. In his Table 3 (p. 54), the best of his pLSI variants, every one combined with cosine term matching, had higher average precision than LSI on all four collections, with raw term frequencies and with idf weighting, and in every column that best figure is one of the combined variants; Hofmann writes that "in all cases the (uniformly) combined model performed better than the best single model" (p. 57). The margins vary. On Cranfield with raw term frequencies, no LSI setting beat the term-matching baseline's 29.9 (the table reports 28.7), and the best combined variant, PLSI-Q\*, reached 37.5; with idf weighting, the best combined variant, PLSI-U\*, reached 40.4 against LSI's 38.7, and PLSI-Q, the best of its five single models, was below LSI at 38.6. The paper reports no variance across runs and no significance test. Hofmann's explanation of LSI's failures on raw frequencies is that "large frequencies dominate the squared error deviation used in SVD" (p. 57). These are his results; this site has not run pLSA for retrieval and reproduces none of his figures.

## LSI, nonnegative matrix factorization and LDA as relatives

pLSA shares its fitted objects with three other methods, and differs from each in what it optimizes or how it treats a document's mixture.

**LSI.** Both factor the term-document matrix into $K$ factors. LSI minimizes squared error, which corresponds to Gaussian noise, and allows negative values; pLSA maximizes a multinomial likelihood, suited to counts, and keeps everything nonnegative (Hofmann, 1999b, §3.3). Where LSI's truncated SVD is computed exactly, EM is iterative and depends on its start; Hofmann reports that in his experiments its computing time "has not been significantly worse than performing an SVD" (1999b, §3.3, p. 291). On the MED collection he measured perplexity against the unigram model: pLSA reduced it by a factor of 3.3 (3,073 to 936) and LSA, turned into probabilities by a method from earlier work, by less than 2 (to 1,647) (1999b, §4.1, p. 294). The figures are stated in his text beside Fig. 5, which plots perplexity against the number of dimensions for LSA and for pLSA trained by tempered EM and by EM with early stopping; the text names neither the curve nor the number of dimensions they come from.

**Nonnegative matrix factorization.** NMF factors a nonnegative matrix into two nonnegative matrices. Gaussier and Goutte (2005) state that "PLSA solves the problem of NMF with KL divergence". Ding, Li and Peng (2006, p. 343) show that the two optimize the same objective, NMF with the generalized Kullback–Leibler divergence on the count matrix normalized to sum to 1 (their Proposition 1), and that NMF with its columns normalized to sum to 1 is pLSA's factorization (Proposition 2). They also write (p. 344, in the section "An Illustration of NMF/PLSI Difference") that Gaussier and Goutte's proof that the two algorithms reach the same fixed point "is not accurate", and report that in all their experiments NMF and pLSA started from the same point converged to different solutions: the two are different algorithms for one objective. On the six documents, [[topic-models-beyond-lda|Topic Models Beyond LDA]] runs KL-divergence NMF from 20 random starts, and its best run, normalized, is exactly the best pLSA fit of the six documents (sea: *ship* 0.4, *ocean* 0.4, *boat* 0.2; travel: *voyage* 0.6, *trip* 0.4), with the same log-likelihood, −10.549.

**LDA.** In [[latent-dirichlet-allocation|Latent Dirichlet Allocation]] each document's mixture is drawn from a Dirichlet distribution. Girolami and Kabán (2003) state that "PLSI is a maximum a posteriori estimated LDA model under a uniform Dirichlet prior". The reasoning is short, and the following version is the site's: when every Dirichlet parameter is 1, the density is constant over the simplex, so the posterior of a document's mixture is proportional to its likelihood, and the mixture that maximizes the posterior is the one that maximizes the likelihood, pLSA's estimate. A prior that favors no mixture adds nothing to the fit, including nothing that would move a mixture away from 0 or 1.

## Overfitting and the missing model of new documents

pLSA's best fit is too good for the documents it was fitted to, and it has nothing to say about any other document.

**Example (a word the best fit rules out).** Under the best fit of the six documents (sea: *ship* 0.4, *ocean* 0.4, *boat* 0.2; travel: *voyage* 0.6, *trip* 0.4), the model gives the word *trip* probability exactly 0 in $d_2$ (*boat ocean*). $d_2$ is entirely sea, the sea topic gives *trip* no probability, and $d_2$ has no travel in its mixture. The fit shares probability among the words of a topic, which gave $d_3$ its 0.2 for *boat*, but each document's mixture is fitted to that document's words alone. Blei, Ng and Jordan (2003, §1, p. 994, and §4.3) trace two problems to one source: pLSA "provides no probabilistic model at the level of documents".

**The number of parameters grows with the collection.** Blei, Ng and Jordan (2003, §4.3, p. 1001) count $kV + kM$ parameters for $k$ topics, a vocabulary of $V$ words and $M$ training documents: linear growth in the number of documents, which "suggests that the model is prone to overfitting". In this page's notation, after Hofmann's, $M$ is the vocabulary size and $N$ the number of documents. Each topic has $M - 1$ free probabilities and each document $K - 1$ free mixture weights, since each distribution sums to 1, so a collection has $K(M-1) + N(K-1)$ free parameters. In the six documents that is $2 \times 4 + 6 \times 1 = 14$ parameters for 10 word occurrences. The best solution gives five of the six documents a mixture of exactly 0 or 1. It says that $d_2$ and $d_3$ could never contain the word *trip*, or $d_4$ the word *ship*: $P(\text{trip} \mid d_2) = 0$.

At scale the problem was measured. Blei, Ng and Jordan (2003, §7.1, Table 1, p. 1011) fitted pLSA to 90% of 16,333 AP newswire articles and measured the perplexity of the held-out 10%, with a held-out document scored, as their text describes, by averaging over the mixtures of the training documents. The perplexity rose from 7,052 with 2 topics to $2.52 \times 10^5$ with 20 and $1.72 \times 10^7$ with 100 (it was $1.31 \times 10^7$ with 200). They explain the rise by mixtures with components near zero: a new document's words are likely only under training documents that happen to mix the same topics. They report no variance across runs.

**Tempered EM.** To reduce overfitting, Hofmann used **tempered EM**, which raises the E-step's joint probabilities to a power $\beta < 1$ before normalizing (Hofmann, 1999b, §3.6, eq. 9, in the symmetric form):
$$P_\beta(z \mid d, w) = \frac{\left[ P(z)\, P(d \mid z)\, P(w \mid z) \right]^{\beta}}{\sum_{z'} \left[ P(z')\, P(d \mid z')\, P(w \mid z') \right]^{\beta}}.$$
Since $P(z) P(d \mid z) = P(d) P(z \mid d)$ and $P(d)^\beta$ cancels, this is $[P(w \mid z) P(z \mid d)]^\beta$ normalized over $z$ in this page's notation. The SIGIR paper's version differs: it leaves $P(z)$ outside the power and tempers only $[P(d \mid z) P(w \mid z)]^\beta$, the "likelihood part" (Hofmann, 1999a, §3, eq. 9). This page computes with the UAI version. With $\beta = 1$ it is the ordinary E-step, and as $\beta$ falls toward 0 the posteriors move toward uniform, which softens the fit (1999b, §3.6). For *ship* in $d_3$ at iteration 2 of the hand trace in the fitting section, the numerators 0.187 and 0.042 gave the posterior 0.815. With $\beta = 0.5$ their square roots, 0.4320 and 0.2060 before rounding the numerators, give $0.4320 / 0.6380 = 0.677$. Hofmann chose $\beta$ on held-out data (1999b, §3.6, p. 293): run ordinary EM with early stopping, then lower $\beta$ by a constant factor $\eta < 1$ and continue for as long as held-out performance improves, stopping when a lower $\beta$ brings no further improvement. On Cranfield, with no early stopping, he found that the model fitted by maximum likelihood, at $\beta = 1$, "actually deteriorates the retrieval performance" (1999a, §6, p. 57). The paper gives two sizes for that model: the caption of its Fig. 4 (p. 56) says $K = 256$, and the text on p. 57 "a 128 factor model". Tempering does not settle the matter: Blei, Ng and Jordan (2003, §4.3, p. 1001) write that overfitting "can occur even when tempering is used", citing Popescul and colleagues (2001).

**It is not a model of documents.** The mixtures $P(z \mid d)$ are parameters attached to the training documents, with no account of where they come from. Blei, Ng and Jordan (2003, §4.3, p. 1001) put it this way: "there is no natural way to use it to assign probability to a previously unseen document". Folding in fits a new mixture to the new document, which they call a heuristic that gives pLSA "an unfair advantage by allowing it to refit $k-1$ parameters to the test data" (§7.1, p. 1012).

LDA addresses both problems by "treating the topic mixture weights as a k-parameter hidden random variable rather than a large set of individual parameters which are explicitly linked to the training set" (Blei, Ng and Jordan, 2003, §4.3, p. 1001). Its $k + kV$ parameters do not grow with the collection, and any document, seen or unseen, has a probability under the model.

## Terms used on this page

- **Aspect, topic:** a value of the hidden variable $z$; its distribution over words $P(w \mid z)$.
- **Mixture:** a document's topic proportions $P(z \mid d)$.
- **Bottleneck:** Hofmann's term for $z$, through which, with few topics, everything a document says about its words must pass.
- **Sub-simplex:** the set of word distributions that are mixtures of the $K$ topics, of at most $K - 1$ dimensions.
- **E-step, M-step:** EM's two steps, computing the posterior $P(z \mid d, w)$ of each occurrence's topic and re-estimating the parameters from expected counts.
- **Fixed point:** parameters that one E-step and M-step return unchanged.
- **Folding in:** fitting a mixture for a new document or query by EM with the topics held fixed.
- **Tempered EM:** EM with the E-step's joint probabilities raised to a power $\beta < 1$, chosen on held-out data.
- **Free parameters:** parameters left after each distribution's sum-to-one constraint, $K(M-1) + N(K-1)$ for pLSA.

## Worked problems

Problems 1, 2 and 4 are posed on the six documents and Problem 3 on the Reuters collection; `plsa_trace.py` checks every number in them.

**Problem 1 (the best solution, checked by hand).** Show that the best solution of the six documents is left unchanged by one round of EM, and compute its log-likelihood.

The solution is a fixed point of EM, and its log-likelihood is $-10.549$. For the E-step, each word has positive probability in only one topic: *ship*, *boat* and *ocean* in the sea topic, *voyage* and *trip* in the travel topic. Every document that contains a word gives that word's topic positive weight, so every posterior $P(z \mid d, w)$ is 1 for the word's own topic and 0 for the other.

For the M-step, the expected counts are then plain counts. The sea topic receives *ship* twice, *boat* once and *ocean* twice, five occurrences, so $P(w \mid \text{sea}) = (2/5, 1/5, 2/5) = (0.4, 0.2, 0.4)$. The travel topic receives *voyage* three times and *trip* twice, so $P(w \mid \text{travel}) = (3/5, 2/5) = (0.6, 0.4)$. $d_1$ has two sea occurrences and one travel occurrence, so its mixture is $(2/3, 1/3)$, and every other document has all its occurrences in one topic. These are the parameters we started from.

For the log-likelihood, $d_1$'s word probabilities are $P(\text{ship} \mid d_1) = P(\text{ocean} \mid d_1) = \tfrac{2}{3} \times 0.4 = \tfrac{4}{15}$ and $P(\text{voyage} \mid d_1) = \tfrac{1}{3} \times 0.6 = 0.2$. The other documents take their probabilities straight from one topic:

| Document | Its occurrences' probabilities | Log-likelihood |
|---|---|---|
| $d_1$ = *ship ocean voyage* | $4/15$, $4/15$, $0.2$ | $2 \log \tfrac{4}{15} + \log 0.2 = -4.253$ |
| $d_2$ = *boat ocean* | $0.2$, $0.4$ | $-2.526$ |
| $d_3$ = *ship* | $0.4$ | $-0.916$ |
| $d_4$ = *voyage trip* | $0.6$, $0.4$ | $-1.427$ |
| $d_5$ = *voyage* | $0.6$ | $-0.511$ |
| $d_6$ = *trip* | $0.4$ | $-0.916$ |

The sum is $-10.549$, the value the trace converged to.

**Problem 2 (folding in a new document).** Fold the new document *boat trip* into the best solution: find its mixture with the topics held fixed, its log-likelihood, and the word distribution the model gives it.

The mixture is $(0.5, 0.5)$, reached in one round from any start that gives both topics some weight. *boat* has probability 0 in the travel topic and *trip* has probability 0 in the sea topic, so the E-step credits *boat* wholly to the sea and *trip* wholly to travel, whatever the current mixture. The M-step then gives each topic one of the two occurrences, and repeating the round changes nothing.

It is the maximum, not only a fixed point. With mixture $(\pi, 1 - \pi)$ the document's log-likelihood is $\log(0.2\pi) + \log(0.4(1 - \pi))$. Its derivative, $1/\pi - 1/(1 - \pi)$, is zero only at $\pi = 0.5$, positive below and negative above. The value there is $\log 0.1 + \log 0.2 = -3.912$. The fitted word distribution is the even mixture of the two topics, $(0.2, 0.1, 0.2, 0.3, 0.2)$ over *ship, boat, ocean, voyage, trip*. The model gives the new document probability for *ship* and *voyage*, which it does not contain. Unlike LSI's fold-in, which placed *boat trip* at $(0.39, 0.32)$ in a plane, the result is a pair of proportions.

**Problem 3 (counting parameters on Reuters).** The Reuters experiment of [[latent-dirichlet-allocation|Latent Dirichlet Allocation]] has 7,769 training stories, a vocabulary of 6,855 words and 20 topics. Count pLSA's free parameters for it, and say what happens to the count if the collection doubles.

By the formula $K(M-1) + N(K-1)$, the topics take $20 \times 6{,}854 = 137{,}080$ parameters and the documents' mixtures $7{,}769 \times 19 = 147{,}611$, for $284{,}691$ in all. More than half belong to individual documents. With twice the stories and the same vocabulary, the mixtures take $15{,}538 \times 19 = 295{,}222$, and the total is $432{,}302$. The topic part stays fixed and the document part grows in proportion to the collection: the linear growth that Blei, Ng and Jordan (2003, §4.3) connect with overfitting.

**Problem 4 (a start that EM cannot improve).** Start EM with both topics equal to the collection's overall word frequencies, $(0.2, 0.1, 0.2, 0.3, 0.2)$, and every document's mixture equal to $(0.5, 0.5)$. Find where EM goes.

Nowhere: this start is a fixed point, with log-likelihood $-15.571$, the unigram model's. In the E-step the two topics give every word the same probability, so the posterior of each occurrence is its document's mixture, $(0.5, 0.5)$. In the M-step each topic then receives half of every occurrence, so each topic's word distribution is again the overall word frequencies, and each document's mixture is again $(0.5, 0.5)$. The same happens for any common mixture $(\pi, 1 - \pi)$ in place of $(0.5, 0.5)$: each topic receives the share $\pi$ or $1 - \pi$ of every occurrence, and the shares cancel when the topic is normalized.

The point is far from a maximum. The best solution's log-likelihood is $-10.549$. EM stops wherever its two steps reproduce the parameters, and step 5 of the derivation promises only that the likelihood does not fall. This is why the trace began from a start in which the two topics lean different ways, and why the runs on this page start from random parameters.

## Shared topics generalize; private mixtures overfit

pLSA keeps LSI's factorization and makes every factor a probability, and it is fitted by EM, derived from a lower bound that the E-step makes tight and the M-step climbs. The derivation guarantees the climb and nothing more: on the six documents the best of 20 starts found a sea topic and a travel topic, with $d_1$ two-thirds sea, while other starts stopped at five worse solutions, at three lower values of the likelihood.

What the maximum-likelihood fit does with probability follows from its two kinds of parameter. Topics are shared by every document, so probability spreads among words that occur together: $d_3$, which says only *ship*, gets 0.2 for *boat*, and the restricted fit gives $d_2$ 0.5 for *ship*. Mixtures are private to each document and fitted to its words alone, so the fit withholds every topic a document's words did not call for: $d_2$ has no chance of ever containing *trip*, five of the six mixtures are exactly 0 or 1, a document outside the training set has no mixture until one is fitted for it, and on AP news the held-out perplexity of Blei, Ng and Jordan's pLSA rose from 7,052 with 2 topics to $1.72 \times 10^7$ with 100. Tempered EM softens the posteriors by departing from maximum likelihood, and a uniform prior, by the argument above, changes nothing.

[[latent-dirichlet-allocation|Latent Dirichlet Allocation]] draws each document's mixture from a Dirichlet distribution shared by the collection, so that the parameters no longer grow with it and every document has a probability. [[variational-inference-for-lda|Variational Inference for LDA]] fits that model with a lower bound built as this page's was, and uses the weighted-log inequality for its topics. [[evaluating-topic-models|Evaluating Topic Models]] scores the best pLSA fit of the six documents by document completion, where the held-out *ship trip* has infinite perplexity. [[topic-models-beyond-lda|Topic Models Beyond LDA]] recovers the best pLSA solution by nonnegative matrix factorization and uses topic models to smooth documents for retrieval.

## References

- Blei, D. M., Ng, A. Y., and Jordan, M. I. (2003). Latent Dirichlet allocation. *Journal of Machine Learning Research*, 3, 993–1022.
- Dempster, A. P., Laird, N. M., and Rubin, D. B. (1977). Maximum likelihood from incomplete data via the EM algorithm. *Journal of the Royal Statistical Society, Series B*, 39(1), 1–38.
- Ding, C., Li, T., and Peng, W. (2006). Nonnegative matrix factorization and probabilistic latent semantic indexing: Equivalence, chi-square statistic, and a hybrid method. In *Proceedings of the Twenty-First National Conference on Artificial Intelligence (AAAI 2006)*, 342–347.
- Gaussier, E., and Goutte, C. (2005). Relation between PLSA and NMF and implications. In *Proceedings of SIGIR 2005*, 601–602. Abstract only.
- Girolami, M., and Kabán, A. (2003). On an equivalence between PLSI and LDA. In *Proceedings of SIGIR 2003*, 433–434. Abstract only.
- Hofmann, T. (1999a). Probabilistic latent semantic indexing. In *Proceedings of SIGIR 1999*, 50–57.
- Hofmann, T. (1999b). Probabilistic latent semantic analysis. In *Proceedings of the Fifteenth Conference on Uncertainty in Artificial Intelligence (UAI 1999)*, 289–296.
- Popescul, A., Ungar, L. H., Pennock, D. M., and Lawrence, S. (2001). Probabilistic models for unified collaborative and content-based recommendation in sparse-data environments. In *Proceedings of the Seventeenth Conference on Uncertainty in Artificial Intelligence (UAI 2001)*. Cited from Blei, Ng, and Jordan (2003).
