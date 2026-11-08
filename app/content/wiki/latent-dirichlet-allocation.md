---
title: Latent Dirichlet Allocation
summary: The standard probabilistic topic model. The generative story of documents as mixtures of topics, the Dirichlet distribution and what its parameters do, why the posterior must be approximated, collapsed Gibbs sampling and variational inference, and twenty topics found in Reuters news stories, with what they get right and wrong.
tags: information retrieval, topic modeling, LDA, Bayesian inference
topic: topic-modeling
---

**Latent Dirichlet allocation** (LDA), introduced by Blei, Ng, and Jordan (2003), is the most widely used topic model. It keeps the picture of [[probabilistic-latent-semantic-analysis|pLSA]], topics as distributions over words and documents as mixtures of topics, and adds the missing piece: an account of where each document's mixture comes from. That makes LDA a complete **generative model** of documents, with a fixed number of parameters however large the collection, and a probability for any document, including ones it has never seen.

## The generative story

LDA imagines that a collection was produced by a random process. With $K$ topics and a vocabulary of $V$ words (the [[probabilistic-latent-semantic-analysis|pLSA]] article calls the vocabulary size $M$):

1. For each topic $k$, draw a distribution over words $\phi_k \sim \mathrm{Dirichlet}(\beta)$.
2. For each document $d$:
   1. Draw its topic proportions $\theta_d \sim \mathrm{Dirichlet}(\alpha)$.
   2. For each word position $i$ in the document:
      1. Draw a topic $z_{d,i}$ from the proportions $\theta_d$.
      2. Draw the word $w_{d,i}$ from that topic's distribution $\phi_{z_{d,i}}$.

No one believes documents are written this way. Word order is ignored, and topics do not choose words independently. The story is a device: if documents had been produced like this, the topics and proportions that best explain the observed words are the ones worth finding. Only the words $w$ are observed. The topics $\phi$, the proportions $\theta$, and the assignments $z$ are all latent, and fitting LDA means inferring them.

The difference from pLSA is step 2.1. In pLSA, each document's proportions are free parameters. In LDA they are random variables drawn from one shared distribution, controlled by a single parameter $\alpha$. The notation follows the smoothed version of the model (Blei, Ng, and Jordan, 2003, §5.4) and Griffiths and Steyvers (2004). In Blei, Ng, and Jordan's paper, $\beta$ names the topic-word matrix itself, and in the smoothed version the prior on it is $\eta$, as in scikit-learn. The model's parameters are just $\alpha$ and $\beta$, and every document, seen or unseen, gets a probability by averaging over the proportions it might have had.

## The Dirichlet distribution

Topic proportions and topics are both probability vectors, lists of nonnegative numbers summing to 1. The **Dirichlet distribution** is a distribution over such vectors. In the symmetric form used here, with $K$ components and concentration parameter $\alpha$, its density is

$$p(\theta \mid \alpha) = \frac{\Gamma(K\alpha)}{\Gamma(\alpha)^K} \prod_{k=1}^{K} \theta_k^{\alpha - 1}.$$

Every component has the same expected value, $1/K$. What $\alpha$ controls is how far a typical draw strays from that average:

| $\alpha$, with $K = 20$ | Average size of the largest component |
|---|---|
| 0.05 | 0.65 |
| 0.5 | 0.25 |
| 1 | 0.18 |
| 10 | 0.08 |

With $\alpha$ below 1, draws are **sparse**, concentrated on a few components. With $\alpha = 0.05$, a typical document puts about two-thirds of its weight on one topic. With $\alpha$ well above 1, draws are close to uniform, and every document is a little of everything. Small values suit text, since most documents are about a few things. Settings in practice vary: Griffiths and Steyvers (2004) used $\alpha = 50/K$, which is above 1 for fewer than 50 topics and so favors broader mixtures, with $\beta = 0.1$, while scikit-learn's defaults are $1/K$ for both. A small $\beta$ makes each topic concentrate on a modest set of words. (The table's values come from 10,000 draws for each setting; `dirichlet_demo.py` in `tools/experiments/topics/`.)

The Dirichlet is also the **conjugate prior** of the multinomial: after observing counts, the posterior is again Dirichlet, with the counts added to the parameters. That property is what makes the inference below tractable, and it gives $\alpha$ and $\beta$ an interpretation as **pseudo-counts**, imaginary observations added to every topic in every document and to every word in every topic, the same idea as the add-one smoothing of [[naive-bayes|Naive Bayes]].

## Inference

Given the documents, the goal is the posterior distribution of the latent variables, $p(\theta, \phi, z \mid w)$. Its normalizing constant sums over every possible assignment of topics to every word in the collection, $K^n$ assignments for $n$ word occurrences, and cannot be computed exactly. Two families of approximation are standard.

### Collapsed Gibbs sampling

Griffiths and Steyvers (2004) observed that $\theta$ and $\phi$ can be integrated out, thanks to conjugacy, leaving only the topic assignments $z$. **Gibbs sampling** then visits each word occurrence in turn and resamples its topic from its conditional distribution given all the other assignments:

$$P(z_i = k \mid z_{-i}, w) \propto \left(n_{d,k}^{-i} + \alpha\right) \frac{n_{k,w_i}^{-i} + \beta}{n_{k}^{-i} + V\beta}.$$

Here $n_{d,k}^{-i}$ is the number of other words in document $d$ assigned to topic $k$, $n_{k,w_i}^{-i}$ the number of times word $w_i$ is assigned to topic $k$ across the collection, and $n_k^{-i}$ the total number of words assigned to topic $k$, all excluding the current word. The two factors read naturally: a word is likely to be assigned to a topic that is common in its document and that often produces this word. Each sweep through the collection costs time proportional to the number of word occurrences times $K$. After many sweeps, the assignments are samples from the posterior, and estimates of the topics and proportions follow from the counts:

$$\hat{\phi}_{k,w} = \frac{n_{k,w} + \beta}{n_k + V\beta}, \qquad \hat{\theta}_{d,k} = \frac{n_{d,k} + \alpha}{n_d + K\alpha}.$$

The sampler is short to implement and widely used, as in the MALLET toolkit (McCallum, 2002).

### Variational inference

Blei, Ng, and Jordan (2003) instead approximated the posterior with a simpler distribution in which the latent variables are independent, and adjusted that distribution to be as close as possible to the true posterior, by maximizing a lower bound on the likelihood of the data. The procedure resembles EM, alternating between updating each document's variational parameters and the topics. **Online** variational inference (Hoffman, Blei, and Bach, 2010) updates the topics from small batches of documents at a time, so it can process collections too large to hold in memory, or streams of new documents. The scikit-learn implementation used below offers both batch and online variants.

### Hyperparameters

The values of $\alpha$ and $\beta$ affect the topics found, and they can be learned from the data instead of fixed. Wallach, Mimno, and McCallum (2009) found that an asymmetric prior on the document proportions, letting some topics be generally more common than others, gave better models and absorbed common words into a few general topics, while the prior on the topics could safely stay symmetric.

## Twenty topics in Reuters

LDA was fitted to the 7,769 training stories of Reuters-21578, after lowercasing, keeping words of at least three letters, removing English stop words and a few Reuters-specific abbreviations (*mln*, *dlrs*, *pct*, *shr*, and others), and keeping the 6,855 words that appear in at least 5 stories and at most half of them. The model used $K = 20$, priors $\alpha = \beta = 1/K$, and 30 passes of batch variational inference. The labels below are interpretations of the top words. The average weight is the topic's mean proportion across stories, each story counting equally. The category is the one most common among the stories where the topic has the largest weight, with the share of those stories that carry it; stories can have several categories.

| Topic | Top words | Average weight | Most common category |
|---|---|---|---|
| Earnings tables | loss profit qtr revs oper note avg shrs sales includes | 15.6% | earn (98%) |
| Interest rates | bank rate banks market money rates central dealers fed week | 7.4% | interest (46%) |
| Asset sales | unit sale acquisition agreement sell assets terms subsidiary completed purchase | 7.0% | acq (89%) |
| Currencies and Japan | dollar japan economic government yen exchange japanese trade foreign currency | 6.4% | money-fx (40%) |
| Dividends | april record div gold pay qtly prior march sets dividend | 6.2% | earn (93%) |
| Economic statistics | january february rose rise stg december fell deficit compared surplus | 6.1% | trade (18%) |
| Grain and commodities | tonnes sugar wheat corn export usda production prices week grain | 5.3% | grain (51%) |
| Earnings reports | quarter earnings share sales profit expects reported results income profits | 5.1% | earn (94%) |
| Stakes | shares stock stake group common investment securities share exchange outstanding | 5.0% | acq (91%) |
| Takeover bids | offer share shares merger board tender shareholders bid stock acquisition | 4.9% | acq (93%) |
| Trade policy | trade japan states united house japanese usair officials reagan countries | 4.8% | trade (48%) |
| Metals and mixed | francs prices new plant steel marks copper price capacity group | 4.0% | crude (21%) |
| Stock splits | stock dividend split share april board record shareholders declared common | 3.6% | earn (91%) |
| Oil markets | oil opec bpd crude gulf prices saudi strike union ecuador | 3.2% | crude (56%) |
| British companies | stg plc group british standard shares bid pretax royal shell | 3.0% | earn (42%) |
| Soft commodities | coffee brazil cocoa prices stock producers new buffer export price | 2.9% | coffee (43%) |
| Energy production | oil gas energy reserves production petroleum exploration prices natural barrels | 2.8% | crude (58%) |
| Futures trading | analysts futures market analyst exchange american trading new contracts shearson | 2.6% | acq (35%) |
| (incoherent) | department dutch guilders credit hughes court baker bonus ccc turkey | 2.0% | acq (35%) |
| Agriculture abroad | china soviet grain wheat union crop weather state soybean agriculture | 2.0% | grain (56%) |

Most topics are immediately recognizable. Several patterns are typical of LDA:

- **Large categories are split by their language.** Earnings reports, the largest Reuters category, appear as four topics: results tables, dividend announcements, stock splits, and the prose of quarterly reports. Acquisitions appear as three: sales of units and assets, purchases of stakes, and takeover bids. As with [[k-means-in-practice|K-means on Reuters]], distinct vocabularies within one category are easier to separate than small categories with overlapping language.
- **Topics follow co-occurrence, not meaning.** "Trade policy" includes *usair*, which appears in 43 training stories, 42 of them about acquisitions, so its place in a trade topic is an artifact of the fit, not a theme. "Currencies and Japan" combines two subjects that often appeared in the same stories.
- **Some topics are mixtures or junk.** "Metals and mixed" combines steel, copper, and European currencies (francs and marks). One topic, of *dutch*, *guilders*, *hughes*, *court*, and *turkey*, has no coherent subject at all, and its coherence score, discussed in [[evaluating-topic-models|evaluating topic models]], is the only negative one among the twenty.

### One story's mixture

The story `training/1000`, about a raised bid for Viacom, is labeled `acq`. Its inferred mixture is 35 percent takeover bids, 33 percent British companies, 19 percent stock splits, and 12 percent earnings tables. The first is right. The second is a mistake: nothing in the story concerns a British company. A short story gives inference little evidence, and words shared by several topics, such as *bid*, can be credited to the wrong one. Across the training set, 71 percent of stories had a single topic above one-half of their mixture, and stories had on average 2.3 topics with more than a tenth of their weight, which is close to what the prior with $\alpha = 1/K$ predicts, 2.25 topics above a tenth for random draws.

The script is `reuters_lda.py` in `tools/experiments/topics/` in the site repository.

## References

- Blei, D. M., Ng, A. Y., and Jordan, M. I. (2003). Latent Dirichlet allocation. *Journal of Machine Learning Research*, 3, 993–1022.
- Griffiths, T. L., and Steyvers, M. (2004). Finding scientific topics. *Proceedings of the National Academy of Sciences*, 101(suppl. 1), 5228–5235.
- Hoffman, M. D., Blei, D. M., and Bach, F. (2010). Online learning for latent Dirichlet allocation. In *Advances in Neural Information Processing Systems 23 (NIPS 2010)*, 856–864.
- McCallum, A. K. (2002). MALLET: A machine learning for language toolkit. Software, University of Massachusetts Amherst.
- Wallach, H. M., Mimno, D., and McCallum, A. (2009). Rethinking LDA: Why priors matter. In *Advances in Neural Information Processing Systems 22 (NIPS 2009)*, 1973–1981.
