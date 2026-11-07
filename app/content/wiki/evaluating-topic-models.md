---
title: Evaluating Topic Models
summary: How to tell whether a topic model is good, and how many topics to use. Held-out likelihood and perplexity, human judgments of interpretability, automatic coherence measures such as NPMI, and how perplexity and coherence disagreed about the number of topics in Reuters.
tags: information retrieval, topic modeling, evaluation, coherence
topic: topic-modeling
---

A topic model, like a [[clustering-evaluation|clustering]], has no right answer to be checked against. Yet a model must be judged somehow: to choose the number of topics, to compare algorithms, and to decide whether the topics found are worth reading. Three kinds of evidence are used: how well the model predicts text it has not seen, how interpretable people find its topics, and automatic scores designed to stand in for those people. They do not always agree, and the disagreement is instructive.

## Held-out likelihood and perplexity

A probabilistic topic model assigns a probability to any document. A good model should assign high probability to new documents from the same source, ones it was not fitted to. The standard summary is **perplexity**, the inverse of the geometric mean probability per word on a held-out set of documents:

$$\mathrm{perplexity} = \exp\left( - \frac{\sum_d \log p(\mathbf{w}_d)}{\sum_d N_d} \right),$$

where $\mathbf{w}_d$ is the sequence of words in held-out document $d$ and $N_d$ its length. Lower is better. A perplexity of 2,000 means the model is, on average, as uncertain about each word as if it were choosing uniformly among 2,000 equally likely words.

Computing $p(\mathbf{w}_d)$ for LDA is itself hard, since it requires averaging over all possible topic proportions for the document. Wallach, Murray, Salakhutdinov, and Mimno (2009) compared methods for estimating it and found that several in common use were badly biased. Many implementations, including scikit-learn's, report perplexity computed from the variational lower bound on the likelihood, which gives an upper bound on the true perplexity rather than the value itself.

Perplexity also measures prediction, not meaning. A model can predict words well with topics no person would find sensible.

## What people think of the topics

Chang, Boyd-Graber, Gerrish, Wang, and Blei (2009) measured interpretability directly, with two tasks given to people through a crowdsourcing service:

- **Word intrusion.** Show the five most probable words of a topic plus one *intruder*, a word that is probable in another topic but not this one. If the topic is coherent, people readily spot the word that does not belong. If it is a jumble, they guess.
- **Topic intrusion.** Show a document's title and opening, three topics prominent in it, and one that is not. People who can spot the intruding topic find the document's assigned topics meaningful.

Their central finding was that held-out likelihood and human interpretability can move in opposite directions. Across models and numbers of topics, the settings with better predictive likelihood often produced topics people found harder to interpret. A model tuned only for perplexity is not tuned for what most users of topic models want.

## Coherence measures

Human evaluation is slow and expensive, so automatic **coherence** measures were developed to approximate it. Most score a topic by how often its top words occur together in documents, on the reasoning that a coherent topic's words belong to the same subject and so co-occur.

- **UMass coherence** (Mimno, Wallach, Talley, Leenders, and McCallum, 2011) uses co-document frequencies from the collection the model was fitted to, $\sum \log \frac{D(w_i, w_j) + 1}{D(w_j)}$ over pairs of top words, where $D$ counts documents.
- **PMI coherence** (Newman, Lau, Grieser, and Baldwin, 2010) averages the [[feature-selection|pointwise mutual information]] between pairs of top words, estimated from a large external corpus such as Wikipedia.
- **NPMI coherence** normalizes each pair's PMI by $-\log P(w_i, w_j)$, so it ranges from −1, for words that never appear together, through 0, for independence, to 1, for words that always appear together (Bouma, 2009). Lau, Newman, and Baldwin (2014) found it among the measures that best matched human judgments.

For a topic with top words $w_1, \dots, w_n$, NPMI coherence is the average over pairs:

$$\mathrm{NPMI}(w_i, w_j) = \frac{\log \dfrac{P(w_i, w_j)}{P(w_i)\,P(w_j)}}{-\log P(w_i, w_j)}.$$

Coherence measures are proxies too. Hoyle and colleagues (2021) found that automatic coherence had rarely been validated for newer neural topic models and could disagree with human ratings of them, and recommended that claims of better topics be checked with people.

## On Reuters

The [[latent-dirichlet-allocation|LDA model of Reuters]] was fitted with five values of $K$ to the 7,769 training stories, and evaluated on the 3,019 test stories. Coherence is the average NPMI of each topic's ten most probable words, with probabilities estimated from document co-occurrence in the training stories.

| Topics $K$ | Test perplexity | Training perplexity | Mean NPMI |
|---|---|---|---|
| 5 | 2,158 | 1,649 | 0.203 |
| 10 | 2,240 | 1,478 | 0.242 |
| 20 | 2,376 | 1,308 | 0.251 |
| 40 | 2,916 | 1,241 | 0.208 |
| 80 | 4,319 | 1,239 | 0.122 |

The two criteria point in different directions:

- **Training perplexity fell steadily as $K$ grew**, as more topics fit the training stories more closely, and stopped improving after about 40.
- **Test perplexity rose at every step**, so by this measure five topics is best. The gap between training and test widens with $K$, the pattern of a model that fits its training data at the expense of new data. Part of the rise may also come from the variational bound, which can loosen as $K$ grows, so the comparison should be read with care.
- **Coherence peaked at 20 topics.** With five or ten topics, each topic must cover several subjects, and its top words co-occur less. With 40 or 80, topics fragment into narrow, sometimes accidental word groups.

Five topics are too few for a collection with dozens of subjects, so each must combine several. Twenty topics give the readable list in the LDA article. For exploring a collection, which is what most topic models are used for, coherence and inspection pointed to the more useful choice, as Chang and colleagues would predict.

### Scoring individual topics

Coherence is also useful topic by topic, to flag ones not worth reading. Among the twenty topics, scores ranged from 0.391 for energy production (*oil*, *gas*, *energy*, *reserves*, *production*) down to 0.076 for the mixed topic of metals and European currencies. One topic scored −0.329: *department*, *dutch*, *guilders*, *credit*, *hughes*, *court*, *baker*, *bonus*, *ccc*, *turkey*. These words rarely occur in the same stories, and no person would call them a subject. Coherence flagged exactly the topic that inspection does.

The same measure applied to [[latent-semantic-indexing|LSI]] on the same stories, scoring the ten terms with the largest positive weight in each of 20 dimensions, gave a mean of 0.097, against 0.251 for LDA with 20 topics. LSI's dimensions are contrasts between groups of words, not groups of words in their own right, so their top terms are not meant to form a subject, and the score reflects that.

## Choosing the number of topics

No method settles $K$. In practice it is chosen by:

- fitting several values and comparing coherence, held-out likelihood, or both, while expecting them to disagree;
- reading the topics, since a model with a few junk topics or with obviously merged subjects needs a different $K$;
- checking stability, refitting with different random starts and seeing whether the same topics reappear, since topics that appear only in some runs should not be trusted;
- letting the purpose decide, since a browsing interface needs few broad topics and a fine-grained analysis many narrow ones.

Nonparametric models, described in [[topic-models-beyond-lda|topic models beyond LDA]], infer the number of topics from the data, though they have parameters of their own that influence how many they find.

The experiment is `reuters_lda.py` in `tools/experiments/topics/` in the site repository.

## References

- Bouma, G. (2009). Normalized (pointwise) mutual information in collocation extraction. In *Proceedings of the Biennial GSCL Conference*, 31–40.
- Chang, J., Boyd-Graber, J., Gerrish, S., Wang, C., and Blei, D. M. (2009). Reading tea leaves: How humans interpret topic models. In *Advances in Neural Information Processing Systems 22 (NIPS 2009)*, 288–296.
- Hoyle, A., Goel, P., Hian-Cheong, A., Peskov, D., Boyd-Graber, J., and Resnik, P. (2021). Is automated topic model evaluation broken? The incoherence of coherence. In *Advances in Neural Information Processing Systems 34 (NeurIPS 2021)*.
- Lau, J. H., Newman, D., and Baldwin, T. (2014). Machine reading tea leaves: Automatically evaluating topic coherence and topic model quality. In *Proceedings of EACL 2014*, 530–539.
- Mimno, D., Wallach, H. M., Talley, E., Leenders, M., and McCallum, A. (2011). Optimizing semantic coherence in topic models. In *Proceedings of EMNLP 2011*, 262–272.
- Newman, D., Lau, J. H., Grieser, K., and Baldwin, T. (2010). Automatic evaluation of topic coherence. In *Proceedings of NAACL-HLT 2010*, 100–108.
- Wallach, H. M., Murray, I., Salakhutdinov, R., and Mimno, D. (2009). Evaluation methods for topic models. In *Proceedings of ICML 2009*, 1105–1112.
