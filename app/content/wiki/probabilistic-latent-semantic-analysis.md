---
title: Probabilistic Latent Semantic Analysis
summary: Hofmann's probabilistic reformulation of latent semantic indexing. The aspect model of documents as mixtures of topics, fitting it by expectation-maximization with a worked example, its relation to LSI and nonnegative matrix factorization, and the overfitting and lack of a model for new documents that led to LDA.
tags: information retrieval, topic modeling, pLSA, expectation-maximization
topic: topic-modeling
---

[[latent-semantic-indexing|Latent semantic indexing]] finds latent dimensions by minimizing squared error, a criterion with no natural interpretation for word counts. Its dimensions mix positive and negative values, and a document's coordinates are not proportions of anything. Hofmann (1999a, 1999b) kept LSI's idea, a small number of latent factors explaining word co-occurrence, and replaced the linear algebra with a probability model. **Probabilistic latent semantic analysis** (pLSA), called probabilistic latent semantic indexing (pLSI) when used for retrieval, was the first model to describe documents as mixtures of topics, each topic a distribution over words.

## The aspect model

pLSA introduces a hidden variable $z$, the **topic** or **aspect**, taking one of $K$ values. Each word occurrence in a document is explained by a topic: the document chooses a topic, and the topic chooses a word. The probability of word $w$ appearing in document $d$ is

$$P(w \mid d) = \sum_{z=1}^{K} P(w \mid z)\, P(z \mid d).$$

- $P(w \mid z)$ is the topic's distribution over words, shared by all documents.
- $P(z \mid d)$ is the document's mixture of topics, its own set of proportions.

Each document's word distribution is a weighted average of $K$ topic distributions. With a vocabulary of $M$ words, every word distribution is a point in an $(M-1)$-dimensional simplex, and the model forces all of a collection's document distributions into the sub-simplex whose corners are the $K$ topics, of at most $K-1$ dimensions, which is the probabilistic counterpart of LSI's rank-$k$ subspace. Unlike LSI's dimensions, the topics and the mixture weights are probabilities: nonnegative, summing to 1, and readable as "this document is two-thirds about the sea".

## Fitting the model

With $n(d, w)$ the number of times word $w$ occurs in document $d$, the parameters are chosen to maximize the log-likelihood of the collection:

$$\mathcal{L} = \sum_{d} \sum_{w} n(d, w) \log \sum_{z} P(w \mid z)\, P(z \mid d).$$

The sum inside the logarithm makes this hard to maximize directly. If the topic of every word occurrence were known, the estimates would be simple counts. They are not known, which is the situation **expectation-maximization** (EM) handles, as it did for the [[two-poisson-model|2-Poisson model]]. Starting from random parameters, EM alternates two steps:

- **E-step.** For each document and word, compute the probability that each topic produced it:
$$P(z \mid d, w) = \frac{P(w \mid z)\, P(z \mid d)}{\sum_{z'} P(w \mid z')\, P(z' \mid d)}.$$
- **M-step.** Re-estimate the parameters from the expected counts, as if each occurrence were divided among topics in those proportions:
$$P(w \mid z) \propto \sum_{d} n(d, w)\, P(z \mid d, w), \qquad P(z \mid d) \propto \sum_{w} n(d, w)\, P(z \mid d, w).$$

Each round never decreases the likelihood, so EM converges, but, like [[k-means|K-means]], only to a local maximum that depends on the starting point.

### The example

Applied to the five-term, six-document matrix of the LSI article (terms *ship*, *boat*, *ocean*, *voyage*, *trip*) with $K = 2$, EM run from 20 random starts reached four different solutions. The best one, with log-likelihood −10.55, found:

| Topic | Word probabilities |
|---|---|
| Sea | ship 0.40, ocean 0.40, boat 0.20 |
| Travel | voyage 0.60, trip 0.40 |

Documents $d_2$ (*boat ocean*) and $d_3$ (*ship*) are entirely sea, and $d_4$, $d_5$, and $d_6$ entirely travel. Document $d_1$, containing *ship*, *ocean*, and *voyage*, is two-thirds sea and one-third travel. The topics are the same division LSI's second dimension found, but expressed as distributions with no negative values. The other starts converged to worse solutions, with log-likelihoods −11.37, −11.61, and −12.14, showing the local maxima directly. The script is `plsa_toy.py` in `tools/experiments/topics/`.

### Using it for retrieval

For retrieval, Hofmann (1999a) compared queries and documents through their topic mixtures, and combined the result with ordinary term matching. He reported better retrieval than LSI on four small test collections, among them Cranfield. A query, being a new document, has no $P(z \mid d)$ of its own. It is **folded in** by running EM on the query alone with the topics $P(w \mid z)$ held fixed.

## Relation to other methods

pLSA sits between LSI and the models that followed:

- **LSI.** Both factor the term-document matrix into $K$ factors. LSI minimizes squared error, which corresponds to Gaussian noise, and allows negative values. pLSA maximizes a multinomial likelihood, suited to counts, and keeps everything nonnegative.
- **Nonnegative matrix factorization.** Factoring a nonnegative matrix into two nonnegative matrices, with the generalized Kullback–Leibler divergence as the measure of error, optimizes the same objective as pLSA, and a pLSA solution is, after normalization, a solution of that NMF problem (Gaussier and Goutte, 2005). NMF is described in [[topic-models-beyond-lda|topic models beyond LDA]].
- **LDA.** pLSA is a special case of LDA, the maximum a posteriori estimate when the Dirichlet prior on topic mixtures is uniform (Girolami and Kabán, 2003).

## Why pLSA was not the end

Two weaknesses, identified by Blei, Ng, and Jordan (2003), led to [[latent-dirichlet-allocation|latent Dirichlet allocation]]:

- **The number of parameters grows with the collection.** Every document has its own $K - 1$ free mixture weights, in addition to the $K(M - 1)$ topic parameters, so a collection of $N$ documents has $K(M-1) + N(K-1)$ parameters. In the example that is 14 parameters for 10 word occurrences. A model with so much freedom fits the training documents closely and overfits. Hofmann used **tempered EM**, which softens the E-step's posteriors, to reduce the problem.
- **It is not a model of documents.** The mixtures $P(z \mid d)$ are parameters attached to the training documents, with no account of where they come from. There is no principled probability for a new document, only the folding-in procedure, which fits new parameters for it.

LDA addresses both by treating each document's mixture as a random draw from a shared Dirichlet distribution. The number of parameters then depends only on $K$ and the vocabulary, and any document, seen or unseen, has a probability under the model.

## References

- Blei, D. M., Ng, A. Y., and Jordan, M. I. (2003). Latent Dirichlet allocation. *Journal of Machine Learning Research*, 3, 993–1022.
- Gaussier, E., and Goutte, C. (2005). Relation between PLSA and NMF and implications. In *Proceedings of SIGIR 2005*, 601–602.
- Girolami, M., and Kabán, A. (2003). On an equivalence between PLSI and LDA. In *Proceedings of SIGIR 2003*, 433–434.
- Hofmann, T. (1999a). Probabilistic latent semantic indexing. In *Proceedings of SIGIR 1999*, 50–57.
- Hofmann, T. (1999b). Probabilistic latent semantic analysis. In *Proceedings of the Fifteenth Conference on Uncertainty in Artificial Intelligence (UAI 1999)*, 289–296.
