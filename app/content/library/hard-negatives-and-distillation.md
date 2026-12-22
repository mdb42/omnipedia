---
title: Hard Negatives and Distillation
summary: Where the negatives of contrastive training should come from, and what can replace a missing relevance label, worked on Cranfield query 185 with the pair-trained MiniLM. The gradient of the contrastive loss is bounded by the loss, proved here and measured under random and mined negatives; mining from BM25, from the encoder and from ANCE's refreshed index, with two accounts of why it helps; false negatives under one label per query; a cross-encoder teacher, the margin mean squared error loss with its gradient, invariances and high-temperature limit, and the teacher's view of false negatives; a toy training run of a linear layer on frozen vectors. Four worked problems.
tags: information retrieval, dense retrieval, contrastive learning, hard negatives, knowledge distillation, cross-encoder
parent: text-embeddings-and-dense-retrieval
---

For the contrastive loss, the gradient's length is at most the loss times twice a bound on each cosine's gradient over the temperature, proved here, so a negative scored far below the positive teaches almost nothing. On Cranfield, with the pair-trained MiniLM, two in five random draws of seven negatives gave a gradient under 10, against almost no draws mined from BM25 or the encoder. Mining brings in false negatives: with one label per query, the encoder's top unlabeled abstract is relevant for 31% of queries, against 0.45% for a random abstract. Margin mean squared error trains a bi-encoder to match only a cross-encoder teacher's score spacing. Limits: one small encoder and collection, an out-of-domain teacher, and a toy run where no variant's median nDCG@10 beat the frozen encoder's.

Cranfield query 185 asks for *experimental studies on panel flutter*, and abstract 15 is one of the nine abstracts judged relevant to it. The site's pinned model, the pair-trained MiniLM, gives the pair a cosine of 0.602. Training the encoder further on this pair needs negatives too: passages that the loss pushes away from the query. Seven abstracts drawn at random from the 1,391 not judged relevant have cosines between 0.108 and 0.464, all below the positive, and against them the contrastive loss is 0.064, close to its minimum of zero. The seven non-relevant abstracts that the encoder itself scores highest have cosines between 0.648 and 0.773, all above the positive, and against them the loss is 4.268. The first seven leave the encoder almost nothing to correct, and the second seven are exactly what it gets wrong.

A **hard negative** is a passage not labeled relevant that the current encoder scores close to a relevant one, or above it. Training on hard negatives concentrates the update on the distinctions the encoder still gets wrong. It also meets the incompleteness of relevance labels head on, because where labels are sparse, a passage that a good encoder places next to a query is, far more often than a random one, a relevant passage that nobody labeled: a **false negative**. **Knowledge distillation** answers that hazard by training the encoder on the graded scores of a stronger, slower model in place of the labels. These choices matter because the negatives decide what a dense retriever learns, as [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]] proves for the loss's optimal score.

This page assumes the contrastive loss and its gradient from [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]], the bi-encoder and the cross-encoder of [[sentence-and-passage-encoders|Sentence and Passage Encoders]], and [[dense-passage-retrieval|Dense Passage Retrieval]]. It is the site's home of hard-negative mining, false negatives in training data, and the distillation of a cross-encoder into a bi-encoder by the margin mean squared error loss. It follows Xiong et al. (2021, §3, §4 and §6.2) for ANCE, Zhan et al. (2021, §4, §5 and §8), Qu et al. (2021, §3.3 and §4.2.2) for RocketQA, Hofstätter et al. (2020, §3 and §5) for the margin loss and Hinton, Vinyals and Dean (2015, §1, §2 and §2.1) for distillation. Every number on Cranfield and in the worked problems is computed by `tools/experiments/dense/hard-negatives-and-distillation.py` in the site's repository, which fails if a number it checks is missing from the page. The encoder is the pinned model `sentence-transformers/all-MiniLM-L6-v2` (revision `1110a243fdf4`) and the teacher is the cross-encoder `cross-encoder/ms-marco-MiniLM-L6-v2` (revision `233902d25c44`).

## The gradient of the contrastive loss is bounded by the loss

A training example of the contrastive loss changes the encoder only as much as its loss allows: the length of the gradient is at most a constant times the loss. The table for query 185 shows the effect, and a short proof gives the bound.

**The loss and its gradient.** For a query $q$, a positive passage $p^+$ and negatives $p^-_1, \dots, p^-_n$, the score of each candidate is its cosine with the query divided by a temperature $\tau$, $s_j = \cos(\vec{q}, \vec{p}_j)/\tau$, with $j = 0$ for the positive. The loss is the negative logarithm of the softmax probability of the positive:

$$\mathcal{L} = -\ln P_0, \qquad P_j = \frac{e^{s_j}}{\sum_{k=0}^{n} e^{s_k}} .$$

[[contrastive-training-for-retrieval|Contrastive Training for Retrieval]] derives its gradient with respect to the scores, $\partial \mathcal{L}/\partial s_j = P_j - y_j$, where $y_j$ is 1 for the positive and 0 for a negative. With respect to the cosines, then,

$$\frac{\partial \mathcal{L}}{\partial \cos(\vec{q}, \vec{p}^{\,+})} = -\frac{1 - P_0}{\tau}, \qquad \frac{\partial \mathcal{L}}{\partial \cos(\vec{q}, \vec{p}^{\,-}_j)} = \frac{P_j}{\tau} .$$

Each negative is pushed away in proportion to the probability the softmax gives it, and the positive is pulled in by the total of those probabilities, $1 - P_0$.

**Query 185 with two sets of negatives.** The positive is abstract 15, at a cosine of 0.602, and $\tau = 0.05$, the temperature of the script that trained the pinned model (a scale of 20).

| Negatives for query 185, positive abstract 15 (cosine 0.602) | Their cosines with the query | Loss | $P_0$ | Total weight on negatives, $1 - P_0$ |
|---|---|---|---|---|
| Seven drawn at random (seed 185): abstracts 41, 307, 395, 504, 747, 1243, 1260 | 0.226, 0.135, 0.108, 0.200, 0.464, 0.257, 0.160 | 0.064 | 0.938 | 0.062 |
| The seven highest-scoring non-relevant abstracts: 658, 864, 878, 390, 627, 948, 391 | 0.773, 0.760, 0.671, 0.664, 0.662, 0.657, 0.648 | 4.268 | 0.014 | 0.986 |

Against the random seven, the pull on the positive's cosine is $0.062/0.05 = 1.24$. Against the mined seven, all of which the encoder scores *above* the relevant abstract, it is $0.986/0.05 = 19.72$, 16 times as much. Of the random seven, abstract 747 alone carries most of the weight: its cosine of 0.464 is the only one within reach of 0.602.

**The bound.** The table is one case of a general fact, which takes three lines to prove.

**Proposition.** Let the cosines depend on parameters $\theta$, and suppose the gradient of every cosine has length at most $G$: $\lvert \nabla_\theta \cos(\vec{q}, \vec{p}) \rvert \le G$. Then the contrastive loss with temperature $\tau$ satisfies

$$\lvert \nabla_\theta \mathcal{L} \rvert \;\le\; \frac{2G}{\tau}\,(1 - P_0) \;\le\; \frac{2G}{\tau}\,\mathcal{L}.$$

**Proof.** Write $c_j$ for the cosine of candidate $j$. By the chain rule and the two derivatives above,

$$\nabla_\theta \mathcal{L} = -\frac{1 - P_0}{\tau}\,\nabla_\theta c_0 + \sum_{j=1}^{n} \frac{P_j}{\tau}\,\nabla_\theta c_j = \frac{1}{\tau}\sum_{j=1}^{n} P_j\left(\nabla_\theta c_j - \nabla_\theta c_0\right),$$

where the second form uses $\sum_{j \ge 1} P_j = 1 - P_0$. Each difference in brackets has length at most $2G$ by the triangle inequality, and the weights $P_j$ are positive and sum to $1 - P_0$, which gives the first inequality. For the second, $P_0 = e^{-\mathcal{L}}$ by the definition of the loss, and $1 - e^{-x} \le x$ for every $x \ge 0$. $\blacksquare$

In words: the gradient is at most proportional to the loss. A training example whose negatives all sit far below the positive has a loss near zero, and a step on it barely moves the encoder, whatever the learning rate. Xiong et al. (2021, §3, equations 11 and 12) make the same point for deep networks by citing an upper bound on per-example gradient norms derived for multilayer perceptrons, and state that a loss near zero gives a gradient near zero for the binary cross-entropy and pairwise hinge losses. The proposition is the elementary version for the softmax loss used here. The bound says which examples give a step its size. It does not say where training ends up, and on that the literature disagrees, as the section on mining reports.

### How often a random draw holds an informative negative

A random draw of negatives rarely contains one the encoder confuses with the positive, and less often as the collection grows. Call a negative *informative* for a pair if the encoder scores it at least as high as the positive. For query 185 and abstract 15 there are 9 such abstracts among the 1,391 not judged relevant. If $n$ negatives are drawn at random without replacement from $M$ candidates of which $h$ are informative, the chance that the draw contains at least one is

$$1 - \binom{M - h}{n} \Big/ \binom{M}{n} \;\approx\; \frac{nh}{M} \quad\text{when } nh \ll M.$$

With $M = 1{,}391$, $h = 9$ and $n = 7$ that is 0.0445, about one draw in 22. Cranfield is tiny. For a collection of 8.8 million passages, the size of MS MARCO, take $n = 127$ negatives (a batch of 128, each query using the other queries' passages) and suppose, for the sake of the arithmetic, that 200 passages are informative. Treating the in-batch negatives as random draws from the collection, which they are only roughly, since they are other queries' positives, the chance is 0.00288: about one training example in 347 sees any informative negative at all. Xiong et al. (2021, §3) argue the same from two conditions, that the batch is far smaller than the corpus and that only a few negatives are informative. They also measure it (§6.2): for their models, none of the in-batch negatives were among the 100 highest-scored negatives of the dense retriever.

### The gradient measured on Cranfield

The proposition bounds the gradient; the script measures it, with respect to all of the pinned model's parameters and not only the cosines. For each of 30 seeds the script draws 4 Cranfield queries and, for each, one relevant abstract as the positive. It then forms three sets of seven negatives: seven non-relevant abstracts drawn at random, the seven highest-ranked non-relevant abstracts of [[okapi-bm25|BM25]], and the seven highest-ranked non-relevant abstracts of the encoder itself. Each set gives one loss and one backward pass through the encoder at $\tau = 0.05$, 360 passes in all, a scale chosen to fit a laptop processor. The table gives, for each kind of negative, the median over seeds of the median over a seed's 4 queries, with quartiles over seeds in brackets.

| Negatives | Loss | Length of the gradient over all parameters |
|---|---|---|
| Random | 0.326 [0.122, 1.094] | 24.98 [10.78, 49.93] |
| Mined with BM25 | 3.844 [2.804, 4.854] | 85.70 [79.43, 90.31] |
| Mined with the encoder | 4.579 [3.419, 5.818] | 84.39 [79.78, 88.61] |

Mined negatives produce a median loss more than ten times that of random negatives. For the gradient, the random row's 24.98 is a median of medians of four and is not a typical value of anything, so the 120 draws are better read one by one:

| Negatives | Gradient length over the 120 draws: median | Quartiles | Share of draws below 10 |
|---|---|---|---|
| Random | 18.2 | 1.6 and 69.2 | 0.400 |
| Mined with BM25 | 85.8 | 73.2 and 98.1 | 0.008 |
| Mined with the encoder | 84.9 | 73.0 and 95.0 | 0.000 |

The random draws are of two kinds. Two in five give a gradient under 10, a quarter give one under 1.6, and another quarter give one above 69, as long as a mined draw's. Which kind a draw is depends on whether it happened to include an abstract the encoder places near the query, as abstract 747 was for query 185. The script shows this from its cached draws. For each of the 120 random draws it takes the cosine of the draw's closest negative to the query minus the positive's cosine: the rank correlation of the gradient's length with that margin is 0.991 (with the draw's loss, 0.993). In 35 draws some random negative scores above the positive, and their median gradient is 93.7; in the other 85 it is 4.0. Mined negatives give a long gradient almost every time. Within a seed, the ratio of the encoder-mined to the random median has a median of 3.6 over seeds, with quartiles 1.8 and 7.8, but the last column is the more faithful summary: random negatives leave a large share of training examples with little to learn from, and mined negatives leave almost none. BM25's negatives and the encoder's own are equally hard by this measure.

The gradient does not vanish for random negatives here, and the proposition does not say it must: it says the gradient can be no larger than a multiple of the loss, and a median loss of 0.33 is not near zero. The site's reading, not tested here, is that Cranfield's 1,400 abstracts all come from one branch of engineering, so that a random abstract is a much closer neighbor of a query than a random passage of a web-scale collection would be.

This is one small encoder at one point in its life, already trained on over a billion pairs according to its model card, and the queries are Cranfield's, not training data. Xiong et al. (2021, §6.2 and Figure 4) report the corresponding measurement during training on MS MARCO, after a warm-up on BM25 negatives: with local negatives (random, or the hardest within the batch), and with BM25 and random negatives, the training loss stays near zero and the gradient norms are "restricted closely to zero", while those with ANCE's negatives are larger "by orders of magnitude" (read from the plot by the site, roughly 8 to 20 against under 2).

{{figure: query-185-scores.svg | Notice how few abstracts stand out. The curve is the encoder's cosine for all 1,400 abstracts of query 185, sorted; the nine relevant abstracts are marked, and so are the seven random and the seven mined negatives of the table. Six of the seven random draws land in the long flat part, where the softmax gives them almost no weight, and the seventh, abstract 747, is at rank 38. The mined ones sit among the relevant abstracts at the top, as the inset shows.}}

## Mining negatives from BM25, from the encoder and from a refreshed index

Random negatives rarely carry a gradient, so harder ones must be searched for, and a retrieval system is a machine for finding passages that look relevant to a query. Three sources have been used: a lexical ranker, the encoder itself once, and the encoder refreshed as it trains.

**A lexical ranker.** Karpukhin et al. (2020, §3.2 and §5.2) added BM25 negatives to the in-batch negatives of the dense passage retriever: passages with high BM25 scores for the question that "do not contain the answer string", each shared as a negative by every question in the batch. As Qu et al. (2021, §3.3) point out, the answer-string test also guards against false negatives, and it works because the questions have short factoid answers. On Natural Questions the top-20 accuracy rose from 70.8 to 77.3 (their Table 3, development set, 31 in-batch negatives without and with one BM25 negative), and a second BM25 negative did not help further; [[dense-passage-retrieval|Dense Passage Retrieval]] gives the rest of that ablation. BM25 negatives are passages that share the query's words. They are fixed before training and say nothing about what the encoder itself finds confusing.

**The encoder itself, once.** Encode the collection with a partly trained encoder, retrieve the top passages for each training query, and use the non-relevant ones as negatives for further training. Zhan et al. (2021, §5) call these *static* hard negatives, since they are computed once, or once every so many steps, while the encoder keeps changing.

**The encoder itself, refreshed as it trains.** This is ANCE, approximate nearest neighbor negative contrastive estimation (Xiong et al., 2021, §4). Its negatives are constructed, in the authors' words, "using the being-optimized DR model to retrieve from the entire corpus" (§1). The obstacle is cost. After every parameter update the passage vectors are out of date, and re-encoding a whole corpus takes far longer than a training step: their Table 5 gives 10 hours to encode the TREC Deep Learning document corpus on one graphics processor. So the index cannot be rebuilt at every step, and ANCE runs two processes side by side:

1. A *trainer* takes gradient steps, drawing each query's negatives from the top results of the most recent index.
2. An *inferencer* takes the latest saved checkpoint, re-encodes the whole corpus with it, rebuilds the nearest-neighbor index, and hands the index to the trainer. Then it starts again with the next checkpoint.

The negatives are therefore always a little stale: they are the hard negatives of a checkpoint some thousands of steps old. The authors call this asynchronous index refresh. Their reported configuration (§5) splits the graphics processors evenly between the two processes, refreshes the index every 10,000 training batches, and for each positive samples one negative uniformly from the top 200 retrieved passages. Training starts from an encoder already trained with BM25 negatives. Zhan et al. (2021, §1 and §5) count such periodically refreshed negatives as static too, since they stay fixed "for a few thousand training steps". Finding the top passages quickly is a subject of its own, that of [[vector-search|Vector Search]].

Their Table 1 compares ways of choosing negatives for the same model, a RoBERTa-base bi-encoder scored by dot product, on the MS MARCO passage collection, one number per setting. The three rows marked "after BM25 warm-up" start, as ANCE does, from the encoder trained on BM25 negatives, and are the like-for-like comparison:

| Negatives | MRR@10, MS MARCO development queries | Recall@1,000 |
|---|---|---|
| BM25 alone, no dense retriever | 0.240 | 0.814 |
| Random, in batch | 0.261 | 0.949 |
| Hardest in batch | 0.256 | 0.943 |
| Random from BM25's top 100 | 0.299 | 0.928 |
| BM25 and random, as in DPR | 0.311 | 0.952 |
| Random, after BM25 warm-up | 0.280 | 0.948 |
| Hardest in batch, after BM25 warm-up | 0.279 | 0.942 |
| BM25 and random, after BM25 warm-up | 0.306 | 0.939 |
| ANCE (after BM25 warm-up) | 0.330 | 0.959 |

They also report (§6.2) how much each kind of negative resembles what the model must separate: 15% of BM25 negatives were among the dense model's 100 top-scored negatives, none of the in-batch negatives were, and ANCE's negatives started at 63% and converged to 100%, "by design".

### Two accounts of why mined negatives help

Two papers analyze why mining helps, and give different reasons; the later one, Zhan et al., says that its results contradict the earlier. Xiong et al. (2021, §3) argue from convergence: by a standard result in importance sampling, a stochastic gradient converges faster when negatives are sampled in proportion to their gradient norms, so negatives with near-zero gradients slow training, and ANCE's negatives approximate the better distribution.

Zhan et al. (2021, §3 and §4) argue from the objective instead, for an idealized pairwise loss that counts the relevant and non-relevant pairs a model orders wrongly (their equation 2). Training on uniformly random negatives minimizes the total number of wrongly ordered pairs (their equation 5), which is unbounded for a single query, so a few difficult queries with many wrong pairs dominate it: for their model trained on random negatives, 0.2% of the queries contributed 60% of the pairwise errors (§8.1, Figure 3, MS MARCO passage development queries). Training on the top-$K$ hard negatives minimizes only the wrong pairs among the top $K$ (their equation 6), which is what measures cut off at rank 10 reward. Their Theorem 4.1 gives the condition under which the two objectives share an optimum: when a model can rank every relevant passage near the top. In their Table 1 (MS MARCO passage development queries, $K = 200$), the model trained on random negatives has 659 total pairwise errors and 39.3 among the top 200, against 1,128 and 35.8 for STAR, their model trained on hard negatives; they conclude that "the benefits of hard negatives are not about convergence speed" and that their experiments "contradict" the earlier analysis (§8.1). They also find static hard negatives risky, because training quickly ranks them low, so that they stop resembling the current hard negatives (§5.1; in their Figure 4a the overlap with the current hard negatives stays below 70%). Their test of this is their version of ANCE's periodic refresh: with negatives retrieved every 5,000 training steps by an earlier checkpoint, starting from a model trained on BM25 negatives, ranking performance on the MS MARCO document training set "fluctuates wildly and periodically" and most of the time falls below random sampling (§8.2 and Figure 4b, one run). ANCE's Table 1 reports the opposite for its own configuration, with one number per setting. They propose ADORE, which fixes the passage index and trains the query encoder on negatives retrieved afresh at every step.

The site reads the two accounts as compatible with the proposition above, which says only which examples give a step its size: a negative with zero loss teaches nothing on either account, and they differ on what training with many such negatives converges to. On the narrower question of what each sampling scheme optimizes, Zhan and colleagues' evidence is the more direct: they measure both objectives and find that random negatives reach fewer total pairwise errors than hard ones (659 against 1,128) and more top-200 errors (39.3 against 35.8), the reverse of what a pure convergence account predicts. Xiong and colleagues' evidence, gradient norms and end effectiveness, is consistent with either account. Both papers report one run per setting.

## False negatives: the closest unlabeled passages are often relevant

A mined negative is a passage the encoder thinks relevant and the labels do not mark as relevant, and sometimes the encoder is right and the labels are incomplete. Such a passage is a **false negative**, and a training step on it pushes a relevant passage away from its query, with a weight that the gradient section showed grows with the passage's score.

**On MS MARCO.** Incomplete labels are the normal state of large training collections. Qu et al. (2021, §1) note that MS MARCO has on average 1.1 labeled positive passages per question in a collection of 8.8 million. They examined by hand the top-retrieved passages that were not labeled positive, for 100 questions, and found that "about 70% of them are actually positives or highly relevant" (§4.2.2). Their ablation (§4.2.2, Table 3, MRR@10 in percent on MS MARCO passage ranking, one number per setting) gives 32.39 with in-batch negatives and 33.32 with negatives shared across the batches of several processors; with hard negatives taken from the dense retriever's top results as they came, it was 26.03, below both. With the false negatives filtered out, the same kind of hard negatives gave 36.38. The authors "speculate" that the drop is caused by the large number of unlabeled positives, and their hand check is the evidence for it.

**On Cranfield, by hiding labels.** Cranfield judges a mean of 7.16 abstracts relevant per query, so its labels can be thinned to the sparsity of MS MARCO and the hazard counted. For each query with at least two relevant abstracts (219 of the 225), the script chooses one relevant abstract at random to be the only labeled positive. It then takes the top $k$ unlabeled abstracts of the encoder's ranking, or of BM25's, as the mined negatives, and counts how many of them the full judgments mark relevant. Thirty seeds choose the labeled abstract; the cells are medians over seeds with quartiles. The counts are against Cranfield's judgments: a relevant abstract the judges missed would count here as a true negative.

| Mined from | Depth $k$ | Share of mined negatives that are relevant | Queries with at least one false negative |
|---|---|---|---|
| The encoder | 1 | 0.311 [0.301, 0.320] | 0.311 [0.301, 0.320] |
| The encoder | 5 | 0.280 [0.279, 0.282] | 0.744 [0.727, 0.749] |
| The encoder | 10 | 0.214 [0.213, 0.215] | 0.836 [0.831, 0.845] |
| The encoder | 50 | 0.078 [0.078, 0.079] | 0.963 [0.959, 0.968] |
| BM25 | 1 | 0.281 [0.269, 0.291] | 0.281 [0.269, 0.291] |
| BM25 | 10 | 0.205 [0.203, 0.205] | 0.826 [0.817, 0.836] |
| BM25 | 50 | 0.072 [0.072, 0.073] | 0.945 [0.941, 0.953] |
| Random unlabeled abstract | | 0.0045 | |

With one label per query, the single hardest negative is a relevant abstract for 31% of the queries, and more than a fifth of the top ten are. A random unlabeled abstract is relevant with probability 0.0045, so mining from the top ten raises the false-negative rate by a factor of nearly fifty. For five queries in six, at least one of the ten mined negatives is false. BM25's top results are scarcely safer. The rates are lower than the 70% that RocketQA's authors found on MS MARCO, a different collection labeled in a different way, and they point the same way: the passages most worth mining, those near the query that carry the gradient, are the ones most likely to be unlabeled positives.

**Example (a common misreading).** "Harder negatives are better negatives." The table and RocketQA's ablation both contradict it. The hardest negative of all is, for 31% of Cranfield queries under one label, a relevant passage that nobody labeled. The value of a mined negative depends on two things that pull in opposite directions as mining improves: how close it is to the positive, and how likely it is to be a positive itself.

**Three remedies.** Each trades some of the gradient for safety from false negatives.

- **Mine deeper and sample.** ANCE samples from the top 200 instead of taking the top few. In the Cranfield table the share of false negatives falls with depth, from 0.214 at depth 10 to 0.078 at depth 50, while the abstracts at depth 50 are still, by construction, among the 50 the encoder scores highest out of 1,400.
- **Filter with a stronger model.** DPR's answer-string test filters BM25 negatives for factoid questions. Qu et al. (2021, §3.3) note that such a test cannot apply to non-factoid questions, and filter with a cross-encoder instead, a model that reads the query and the passage together (the subject of [[cross-encoder-reranking|Cross-Encoder Re-ranking]]): they keep as negatives only top-retrieved passages it scores below 0.1, take those it scores above 0.9 as positives for augmentation, and report checking by hand that the selected data were more than 90% accurate (§4.1.3).
- **Stop treating the label as all-or-nothing.** If a stronger model can tell that a mined passage is about as relevant as the labeled one, the encoder can be trained to reproduce that judgment. That is distillation.

## Distillation replaces the label with a teacher's scores

Filtering throws a doubtful negative away; distillation keeps it and changes what the encoder is asked to do with it. A bi-encoder must compress each passage into a vector before it sees any query. A cross-encoder reads the two texts together and can compare them word by word, and it is far too slow to score a whole collection, as [[sentence-and-passage-encoders|Sentence and Passage Encoders]] counts in encoder passes. In the BEIR benchmark a cross-encoder re-ranking BM25's candidates did best of the models tested and outperformed BM25 on 16 of 18 datasets (Thakur et al., 2021, §5). **Knowledge distillation** uses the slow model to train the fast one.

**From matched logits to soft targets.** Hinton, Vinyals and Dean (2015, §1) named the method "distillation", for training a small network on the output probabilities of a large one, its "soft targets", in place of the correct labels alone, and credit an earlier version to Caruana and his collaborators, who trained the small model to match the large one's logits by squared error. Their argument is that the large model's probabilities for the wrong answers carry information: "The relative probabilities of incorrect answers tell us a lot about how the cumbersome model tends to generalize." A softmax at a high temperature $T$ spreads that information over the classes, and the student is trained to match the teacher's softened distribution (§2). They show that matching logits is a special case of their method, its limit at high temperature (§2.1); the last of the three properties below works this out for two candidates.

**Why the obvious loss fits retrieval poorly.** For retrieval the teacher is a cross-encoder and the student a bi-encoder. Write $s_T(q, p)$ for the teacher's score of a pair and $s_S(q, p)$ for the student's. The obvious loss asks the student to reproduce each teacher score, the squared error $(s_S - s_T)^2$ summed over pairs. Hofstätter et al. (2020, §1 and Figure 1) observed that different architectures settle on different score ranges during training: a BERT cross-encoder's scores are positive for relevant passages and below zero on average for non-relevant ones, while the dot-product models produce high scores. They note that a ranking "solely depends on the relative ordering of the scores for the candidate documents per query", so the ranges carry nothing a ranking needs.

The same mismatch is visible with the two models of this page. On 2,409 query-abstract pairs from Cranfield (described below), the teacher's scores run from −11.41 to 9.59, and the student's cosines from 0.078 to 0.940. A cosine cannot exceed 1, so on every pair the teacher scores above 1, and on every pair it scores below −1, a pointwise squared error could never reach zero, however well the student ranked.

### The margin mean squared error loss

Hofstätter and colleagues' remedy (§3) trains the student to reproduce the *difference* between the teacher's scores for a positive and a negative passage, which a ranking depends on, and not the scores themselves. For a training triple $(q, p^+, p^-)$ define the two margins

$$\Delta_S = s_S(q, p^+) - s_S(q, p^-), \qquad \Delta_T = s_T(q, p^+) - s_T(q, p^-).$$

The **margin mean squared error** (Margin-MSE) loss over a batch of $B$ triples is

$$\mathcal{L} = \frac{1}{B}\sum_{i=1}^{B}\left(\Delta_{S,i} - \Delta_{T,i}\right)^2$$

(their equations 11 and 12). The teacher's margins are computed once, before the student's training, and stored. The relevance labels do not appear in the loss. They only decide which passage of a triple is written $p^+$, and the authors note that the teacher's margin "can potentially be negative, which would indicate a reverse ordering from the original training data".

### The gradient of the margin loss

The gradient of Margin-MSE moves the student's two scores in a triple by equal and opposite amounts, in whichever direction closes the gap to the teacher's margin. The plan: differentiate with respect to the student's two scores, then with respect to the vectors, for a student whose score is a dot product.

Write $e_i = \Delta_{S,i} - \Delta_{T,i}$ for the error of triple $i$. The margin $\Delta_{S,i}$ contains $s_S(q_i, p_i^+)$ with coefficient $+1$ and $s_S(q_i, p_i^-)$ with coefficient $-1$, and no other triple's scores, so

$$\frac{\partial \mathcal{L}}{\partial s_S(q_i, p_i^+)} = \frac{2}{B}\,e_i, \qquad \frac{\partial \mathcal{L}}{\partial s_S(q_i, p_i^-)} = -\frac{2}{B}\,e_i.$$

When the student's margin is too small ($e_i < 0$), gradient descent raises the positive's score and lowers the negative's by the same amount. When the margin is too large ($e_i > 0$), it does the reverse and pulls the two together. The contrastive loss never does that: its gradient always raises the positive and lowers every negative, and it has no notion of a margin that is too large.

For a student that scores by the dot product $s_S(q, p) = \vec{q} \cdot \vec{p}$, the derivative of a score with respect to the query vector is the passage vector and conversely. The chain rule then gives, for the three vectors of triple $i$,

$$\frac{\partial \mathcal{L}}{\partial \vec{q}_i} = \frac{2}{B}\,e_i\left(\vec{p}_i^{\,+} - \vec{p}_i^{\,-}\right), \qquad \frac{\partial \mathcal{L}}{\partial \vec{p}_i^{\,+}} = \frac{2}{B}\,e_i\,\vec{q}_i, \qquad \frac{\partial \mathcal{L}}{\partial \vec{p}_i^{\,-}} = -\frac{2}{B}\,e_i\,\vec{q}_i.$$

If the same passage or query occurs in several triples, its gradients add. A step of gradient descent with a negative $e_i$ moves the query vector toward $\vec{p}^{\,+} - \vec{p}^{\,-}$, the positive toward the query and the negative away from it, each by an amount proportional to how far the student's margin falls short of the teacher's. The gradient with respect to the encoder's parameters follows by one more application of the chain rule through the encoder, which is ordinary backpropagation.

### Three properties of the margin loss

**1. The margin loss ignores any constant added to the student's scores for a query.** If $s_S(q, p)$ is replaced by $s_S(q, p) + c_q$, with $c_q$ any number depending only on the query, each margin $\Delta_S$ is unchanged, since $c_q$ cancels in the difference. So is the loss. The same holds for the teacher's scores. The pointwise squared error has no such freedom. Writing $e^+ = s_S(q, p^+) - s_T(q, p^+)$ and $e^- = s_S(q, p^-) - s_T(q, p^-)$ for the two pointwise errors of a triple,

$$\left(\Delta_S - \Delta_T\right)^2 = \left(e^+ - e^-\right)^2 = (e^+)^2 + (e^-)^2 - 2e^+e^-.$$

The margin loss is zero whenever the two pointwise errors are equal, however large they are. The student may sit at any level; only its spacing is trained. That is the freedom the authors wanted, leaving the models "to find the most comfortable or natural range" for their architecture (§1).

**2. The margin loss does not ignore scale.** Multiplying the student's scores by a constant multiplies $\Delta_S$ by it, and the loss changes. The student must reproduce the teacher's margins in the teacher's units. For a student whose score is a cosine, $\lvert \Delta_S \rvert \le 2$, since each cosine lies between $-1$ and 1. A teacher margin of 10 can then never be matched, and the loss on that triple can never fall below $(10 - 2)^2 = 64$. Hofstätter and colleagues' students score by an unnormalized dot product, whose range is unlimited. A cosine student needs a scale factor, such as dividing by the temperature: with $\tau = 0.05$ its margins can reach $\pm 40$.

**3. On a single triple, Margin-MSE is the high-temperature limit of Hinton's distillation.** Treat a triple as a two-way classification between $p^+$ and $p^-$. At temperature $T$ the teacher's soft target for $p^+$ is $\sigma(\Delta_T/T)$ and the student's probability is $\sigma(\Delta_S/T)$, where $\sigma(x) = 1/(1 + e^{-x})$, because a softmax over two scores is the logistic function of their difference. The distillation loss is the cross-entropy of the student's probabilities against the teacher's,

$$C = -\sigma(\Delta_T/T)\,\ln \sigma(\Delta_S/T) - \left(1 - \sigma(\Delta_T/T)\right)\ln\left(1 - \sigma(\Delta_S/T)\right).$$

Using $\frac{d}{dx}\ln\sigma(x) = 1 - \sigma(x)$ and $\frac{d}{dx}\ln(1 - \sigma(x)) = -\sigma(x)$, the derivative with respect to $x = \Delta_S/T$ is $-\sigma(\Delta_T/T)(1 - \sigma(x)) + (1 - \sigma(\Delta_T/T))\,\sigma(x) = \sigma(x) - \sigma(\Delta_T/T)$, so

$$\frac{\partial C}{\partial \Delta_S} = \frac{1}{T}\left(\sigma(\Delta_S/T) - \sigma(\Delta_T/T)\right).$$

For large $T$ both arguments are small, and $\sigma(x) = \tfrac12 + \tfrac{x}{4} + O(x^3)$, so

$$\frac{\partial C}{\partial \Delta_S} \approx \frac{\Delta_S - \Delta_T}{4T^2}.$$

That is the gradient of $(\Delta_S - \Delta_T)^2/(8T^2)$: the squared error of the margins, up to a constant. Hinton and colleagues derive the corresponding statement for a classifier with many classes, by a first-order approximation of the exponential at high temperature and with the logits zero-meaned for each case: in that limit, distillation is equivalent to matching logits by squared error (§2.1, equations 2 to 4). The script checks the two-candidate version numerically: with $\Delta_S = 3$ and $\Delta_T = 12$, the ratio of the exact gradient to $(\Delta_S - \Delta_T)/(4T^2)$ is 0.0211 at $T = 1$, 0.9418 at $T = 16$ and 0.9998 at $T = 256$. At low temperature the logistic function saturates, and a student margin of 3 against a teacher margin of 12 produces almost no gradient, since both probabilities are close to 1. The squared error of margins keeps asking for the full 12. Hinton and colleagues note the same contrast from the other side (§2.1): at lower temperatures distillation "pays much less attention" to matching logits far below the average.

### What Hofstätter and colleagues report

Hofstätter and colleagues trained a BERT-base cross-encoder teacher on MS MARCO, scored the training triples with it, and trained students of four other architectures and a smaller cross-encoder, the BERT-based ones initialized from a six-layer DistilBERT, with a batch size of 32 (§4.2 and §4.3). For the dot-product bi-encoder, their Table 2 (§5.1) compares losses with that single teacher on the MS MARCO development queries, with each model re-ranking BM25's candidates:

| Training of the bi-encoder | nDCG@10 | MRR@10 |
|---|---|---|
| Labels only, no teacher | 0.373 | 0.316 |
| Weighted RankNet with teacher margins | 0.384 | 0.326 |
| Pointwise squared error | 0.387 | 0.328 |
| Margin-MSE | 0.388 | 0.330 |

The weighted RankNet row applies the pairwise cost of [[ranknet|RankNet]] to the triples, each triple weighted by the size of the teacher's margin (their equation 14). All three teacher losses improve on the labels alone, and Margin-MSE is the best of the three by 0.001 in nDCG@10 on this architecture (by 0.003 and 0.004 on the two other students in that table). The table gives one number per setting.

Their Table 4 changes the setting, so its figures are not comparable with those above: there the student retrieves from the whole collection with no BM25 stage. As a first-stage retriever, that table gives the DistilBERT dot-product student an MRR@10 of 0.299 without a teacher, 0.321 with one teacher and 0.323 with an ensemble of three, with recall at 1,000 of 0.930, 0.954 and 0.957. They note (§5.2) that this was achieved with a batch size of 32 on one graphics processor, without index refreshes.

Hofstätter et al. (2021, §2.3 and §3) later combined Margin-MSE against an ensemble of cross-encoders with in-batch negatives scored by a ColBERT teacher, and sampled each batch from one cluster of queries, in a model known as TAS-B. The BEIR benchmark found TAS-B the best of the dense retrievers it tested outside the training domain, ahead of ANCE on 14 of 18 datasets (Thakur et al., 2021, §5), and its authors "speculate" that the reason is that training setup; [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] reports the comparison in full. Lin, Nogueira and Yates (2021, §5.6) survey these and related distillation methods.

### What the teacher makes of false negatives on Cranfield

Distillation helps with false negatives only if the teacher can tell a hidden positive from a true negative. On Cranfield this can be checked, since the full judgments say which mined negatives are false.

Take the labeling of seed 1 from the false-negative experiment: one labeled positive for each of the 219 queries, and the top 10 unlabeled abstracts of the encoder's ranking as mined negatives. Of these 2,190 mined negatives, 466 are relevant by the full judgments and 1,724 are not. The teacher scores every pair, 2,409 in all with the positives, and the table gives its margin $\Delta_T$, the score of the labeled positive minus that of the mined negative.

| Mined negatives | Teacher margin $\Delta_T$, median [quartiles] | Share with $\Delta_T \le 0$ |
|---|---|---|
| True negatives | −0.24 [−3.76, 3.28] | 0.524 |
| False negatives | −1.82 [−5.74, 1.19] | 0.655 |

The teacher leans the right way. For the false negatives its margin is lower, and for about two thirds of them it is zero or negative, which says that the passage labeled negative is at least as good as the labeled positive. Used as a score for telling false negatives from true ones, the teacher's score has an area under the ROC curve of 0.687 on this labeling, where the student's own cosine has 0.615. The figure depends a little on which relevant abstract happened to be labeled: over the 30 labelings of the false-negative experiment the teacher's area has a median of 0.690 with quartiles 0.688 and 0.693 (range 0.684 to 0.701), and the student's a median of 0.619 with quartiles 0.617 and 0.622.

It is a weak teacher here, though, and the first row shows it. For more than half of the *true* negatives the teacher also scores the negative at least as high as the labeled positive. Its median score for the labeled positives is −0.76, below zero, where its median for the false negatives is 2.04 and for the true negatives −1.09. The teacher was trained on MS MARCO, web search queries over web passages, and is applied here to aeronautics abstracts. The site's reading, not tested here, adds that the labeled positive is a randomly chosen relevant abstract, which Cranfield may have graded among the least useful of its relevant ones. A student trained to reproduce these margins would be taught a good deal of noise along with the correction. Distillation transfers what the teacher knows, and on a collection unlike the teacher's training data that can be little more than the student already knows. The gains Hofstätter and colleagues report were measured on MS MARCO, where their teacher was trained.

The two losses treat a false negative differently. Under the contrastive loss every mined negative, true or false, is pushed away with a weight that grows with its score. Under Margin-MSE the push is proportional to $\Delta_T - \Delta_S$, and for a false negative with $\Delta_T$ near zero the student is asked to hold the two passages at about the same score, which is the right answer for two relevant passages.

Filtering in the manner of RocketQA can be simulated with the same scores. Keeping only the mined negatives whose logistic-transformed teacher score is below 0.5 keeps 1,017 of the 1,724 true negatives and 147 of the 466 false ones, and the share of false negatives among those kept falls from 0.213 to 0.126. A stricter threshold of 0.1 brings it to 0.101 and discards 58% of the true negatives. The thresholds are applied to this teacher's score as it is: RocketQA's thresholds of 0.1 and 0.9 were chosen for its own cross-encoder, and this teacher's score is not calibrated as a probability.

## A toy training run on frozen vectors

The mechanisms of mining, false negatives and distillation can be watched at toy scale by training a single linear layer on the pinned model's frozen vectors. Training a transformer encoder on MS MARCO takes days on graphics processors and is out of reach of the laptop processor these experiments run on, so the run below is an illustration of the mechanisms and not evidence about full fine-tuning.

**Setup.** The 1,400 abstract vectors and 225 query vectors of the pinned model are fixed. The trainable part is one $384 \times 384$ matrix $W$, starting at the identity, and the score is the cosine of $W\vec{q}$ and $W\vec{p}$. The 225 queries are split as in [[comparing-ranking-models|Comparing Ranking Models]] into 112 development queries, used for training, and 113 test queries. Training takes 60 steps of the Adam optimizer (learning rate 0.0002) on all training pairs at once, with the contrastive loss at $\tau = 0.05$ and seven negatives per pair, redrawn at every step, uniformly and with replacement, from a pool. The mined pools hold 30 abstracts. The pool is one of four kinds:

- *random*: all abstracts not labeled relevant for the query;
- *BM25*: the top abstracts of BM25 not labeled relevant;
- *static*: the top abstracts of the frozen encoder not labeled relevant, computed once;
- *refreshed*: the top abstracts not labeled relevant under the current $W$, recomputed every 10 steps, which is ANCE's scheme in miniature (with no lag between a checkpoint and its index, since re-encoding here is one matrix product; the pool is still kept for 10 steps).

Each is run with full labels, where every relevant abstract is a labeled positive, and with one label per query, where a single relevant abstract chosen by the seed is labeled and the others can turn up as negatives. Thirty seeds; the cells are medians with quartiles over seeds, on the 113 test queries. The frozen encoder scores nDCG@10 0.362 and recall@100 0.763 on them.

| Labels | Negatives | nDCG@10 | Recall@100 | Share of negatives used that were relevant |
|---|---|---|---|---|
| Full | Random | 0.360 [0.358, 0.361] | 0.794 [0.793, 0.795] | 0.000 |
| Full | BM25 | 0.346 [0.346, 0.347] | 0.768 [0.767, 0.769] | 0.000 |
| Full | Static | 0.356 [0.354, 0.357] | 0.767 [0.766, 0.768] | 0.000 |
| Full | Refreshed | 0.359 [0.358, 0.359] | 0.776 [0.773, 0.777] | 0.000 |
| One per query | Random | 0.357 [0.352, 0.360] | 0.781 [0.776, 0.788] | 0.004 |
| One per query | BM25 | 0.345 [0.336, 0.350] | 0.751 [0.744, 0.759] | 0.099 |
| One per query | Static | 0.348 [0.343, 0.356] | 0.757 [0.749, 0.766] | 0.108 |
| One per query | Refreshed | 0.351 [0.345, 0.359] | 0.762 [0.758, 0.771] | 0.111 |
| One per query | Static, filtered by the teacher | 0.351 [0.348, 0.353] | 0.770 [0.762, 0.775] | 0.059 |
| One per query | Static, Margin-MSE against the teacher | 0.359 [0.357, 0.362] | 0.793 [0.787, 0.798] | 0.108 |

The filtered row keeps a mined negative only if the teacher's score for it is below zero. The Margin-MSE row replaces the contrastive loss by the margin loss against the teacher's scores, with the student's score taken as the cosine divided by $\tau$.

The toy does not reproduce the headline of the published work, and it does reproduce the hazard.

- **No variant's median nDCG@10 reaches the frozen encoder's 0.362.** A single linear layer trained on 112 queries may simply have little to add to an encoder trained on a billion pairs. What training does change is recall deeper in the list: every variant with full labels raises the median recall@100 above the frozen 0.763.
- **Mined negatives do not beat random ones here.** With full labels, random negatives give the best recall@100 (0.794), and the refreshed pool (0.776) does better than the static one (0.767) and BM25's (0.768). That current negatives do better than stale ones agrees with the published accounts. Their standing against random negatives agrees with neither paper: static negatives falling below random ones is what Zhan and colleagues found and ANCE's Table 1 did not, but the refreshed pool also falls below random (0.776 against 0.794), where Zhan and colleagues' dynamic negatives did not. One possible reason, which the experiment does not test, is that a single linear map acts on the whole space at once, so that pushing a query away from its thirty nearest non-relevant abstracts also moves its relevant neighbors. The published gains are for encoders whose every layer is trained, on collections thousands of times larger.
- **Hiding labels hurts mined negatives and hardly touches random ones.** With one label per query, about a tenth of the mined negatives used are relevant abstracts (0.099 to 0.111), against 0.004 of the random ones. Median recall@100 falls by 0.010 for the static pool (0.767 to 0.757), by 0.014 for the refreshed pool and by 0.016 for BM25's, and nDCG@10 falls with it. For random negatives the fall is from 0.794 to 0.781. False negatives are rare among them (0.004), so that fall more likely comes from training on one positive per query instead of every relevant abstract (a mean of 7.16 per query over the 225); no run with the labels thinned and the negatives kept clean was made to confirm it.
- **Both remedies recover ground.** Filtering by the teacher roughly halves the share of false negatives (0.108 to 0.059) and brings median recall@100 back from 0.757 to 0.770. Margin-MSE on the same unfiltered pool, false negatives included, reaches 0.793 and the best nDCG@10 of the one-label rows, 0.359. This is with the MS MARCO cross-encoder, whose scores separated Cranfield's false negatives from true ones with an area of only 0.687 under the ROC curve. The margin loss never asks for more separation than the teacher sees, which may matter more here than the teacher's accuracy; the experiment does not separate those two explanations.

These are thirty seeds of one small design, and the script runs no paired test between rows: differences of a few thousandths are within what another design could reverse. The pattern that holds across the rows is that mined negatives are where missing labels do their damage, and that a teacher's margins limit it.

## Terms used on this page

- **Positive, negative:** the passage paired with a query in training; any other candidate it is scored against.
- **Hard negative:** a negative that the current encoder scores close to, or above, the positive.
- **Informative negative:** here, a negative the encoder scores at least as high as the positive.
- **Mined negatives:** negatives taken from a retriever's top results for the training query; *static* if retrieved once by an earlier model, *refreshed* if retrieved again as the encoder changes.
- **False negative:** a negative that is in fact relevant to the query.
- **Teacher, student:** the model whose scores are the training targets (here a cross-encoder), and the model trained to reproduce them (here a bi-encoder).
- **Margin:** the difference between a model's scores for the positive and the negative of a triple, $\Delta_S$ for the student and $\Delta_T$ for the teacher.
- **Margin-MSE:** the mean over triples of $(\Delta_S - \Delta_T)^2$.
- **Knowledge distillation:** training a model on another model's outputs in place of, or beside, the labels.

## Worked problems

These problems are the site's own, posed on small exact cases to exercise each result of the page; the script recomputes every number.

**Problem 1 (the loss and its gradient, easy and hard negatives).** A query has a positive with cosine 0.60 and two negatives. Compute the contrastive loss at $\tau = 0.05$, and the gradient with respect to each cosine, (a) for negatives with cosines 0.20 and 0.10, and (b) for negatives with cosines 0.58 and 0.55.

*Solution.* Divide the cosines by $\tau$. (a) The scores are 12, 4 and 2. Subtracting 12, the exponentials are $1$, $e^{-8} = 0.000335$ and $e^{-10} = 0.0000454$, with sum 1.000381. So $P_0 = 0.999619$, the loss is $-\ln 0.999619 = 0.000381$, and the gradients are $-(1 - P_0)/\tau = -0.00761$ for the positive, $0.000335/1.000381/0.05 = 0.00671$ for the first negative and $0.00091$ for the second. (b) The scores are 12, 11.6 and 11. The exponentials relative to the positive are $1$, $e^{-0.4} = 0.6703$ and $e^{-1} = 0.3679$, with sum 2.0382. So $P_0 = 0.4906$, the loss is 0.7121, and the gradients are $-0.5094/0.05 = -10.19$ for the positive, $0.3289/0.05 = 6.58$ for the first negative and $0.1805/0.05 = 3.61$ for the second. The positive is 0.02 above the nearer negative in (b), yet the loss is 1,870 times that of (a) and the pull on the positive 1,338 times as large. By the proposition, the gradient length in (a) can be at most $(2G/\tau) \times 0.000381$.

**Problem 2 (Margin-MSE against the pointwise error).** A batch has three triples. The student's scores $(s_S^+, s_S^-)$ are $(8, 5)$, $(7, 6)$ and $(4, 6)$; the teacher's $(s_T^+, s_T^-)$ are $(9, -3)$, $(6, 5)$ and $(2, 7)$. Compute the Margin-MSE loss and the gradient with respect to each student score. Compare with the pointwise squared error, and say what happens to each loss if 100 is added to every student score.

*Solution.* The student margins are $3$, $1$ and $-2$; the teacher margins are $12$, $1$ and $-5$. The errors $e_i = \Delta_S - \Delta_T$ are $-9$, $0$ and $3$, with squares 81, 0 and 9. The loss is $(81 + 0 + 9)/3 = 30$. The gradients $\pm\tfrac{2}{3}e_i$ are: for the first triple $-6$ on the positive's score and $+6$ on the negative's; for the second, 0 and 0; for the third, $+2$ and $-2$.

Read the three triples in turn. In the first the student agrees with the teacher about the order and has a quarter of its margin, so the positive is raised and the negative lowered. In the second the student's scores are each 1 above the teacher's; the margins agree and nothing moves. In the third both models rank the passage labeled negative *above* the one labeled positive, which is what a false negative looks like, and the teacher does so by more. The gradient $+2$ on the positive's score means that descent *lowers* the labeled positive and raises the labeled negative. The label is overruled.

The pointwise squared error on the same scores sums $(s_S - s_T)^2$ over the six scores: $1 + 64 + 1 + 1 + 4 + 1 = 72$, or 24 per triple. It charges the second triple 2 for being one unit too high on both scores, a difference that changes no ranking. If 100 is added to every student score the margins do not change, and the Margin-MSE loss stays 30. The pointwise loss becomes $(99^2 + 108^2 + 101^2 + 101^2 + 102^2 + 99^2)/3 = 62{,}072/3$, which is 20,690.7.

**Problem 3 (a cosine student and its largest margin).** A student scores by cosine divided by the temperature $\tau = 0.05$. For one triple the cosines are 0.70 for the positive and 0.55 for the negative, and the teacher's margin is 8. Compute the loss on this triple and the direction of the update. What is the largest teacher margin this student can match?

*Solution.* The student's margin is $(0.70 - 0.55)/0.05 = 3$. The error is $3 - 8 = -5$ and the loss on the triple is 25. The error is negative, so descent raises the positive's score and lowers the negative's. The gradient with respect to the positive's cosine is $2 \times (-5)/0.05 = -200$: a step of size $\eta$ raises that cosine by $200\eta$. Cosines lie between $-1$ and 1, so the student's margin lies between $-40$ and $40$, and a teacher margin beyond that cannot be matched. Without the division by $\tau$ the limit would be 2, as the second property of the margin loss states.

**Problem 4 (random draws in a large collection).** In a collection of one million passages, 50 are informative negatives for a given training pair. What is the chance that a batch supplying 31 random negatives contains at least one? How many negatives would make the chance one half?

*Solution.* The chance of none is $\binom{999{,}950}{31}/\binom{1{,}000{,}000}{31}$, which is close to $(1 - 50/10^6)^{31} = 0.99845$. So the chance of at least one is 0.00155, which the approximation $nh/M = 31 \times 50/10^6$ also gives. For a chance of one half, $(1 - 0.00005)^n = 0.5$ gives $n = \ln 2/0.00005$, which is 13,863 negatives per query. That is the arithmetic behind very large batches. RocketQA's cross-batch negatives share passages across the batches of 8 processors of 512 questions each on MS MARCO (Qu et al., 2021, §3.3 and §4.1.3), which Hofstätter et al. (2020, §5.2) describe as a batch size of 4,000, raising $n$ toward this range; mining raises the informative share of the candidates directly.

## The negatives that carry the gradient are the ones most likely to be mislabeled

The contrastive loss learns mostly from negatives that the encoder scores near or above the positive: its gradient is at most a constant times the loss, proved here, and on Cranfield the random draws that held no such negative gave a median gradient of 4.0 against 93.7 for those that did. Mining with a retriever supplies those negatives, and ANCE refreshes them periodically from the encoder being trained; whether the gain comes from faster convergence or from a different objective, one aimed at the top of the ranking, is argued both ways by the papers that measured it. The same nearness to the query that gives a negative its gradient makes it likely to be a relevant passage nobody labeled: with one label per query, the encoder's top unlabeled Cranfield abstract was relevant for 31% of queries, RocketQA's hand check found about 70% on MS MARCO, and in the toy run about a tenth of the mined negatives were hidden positives, against 0.004 of the random ones. A cross-encoder teacher can filter such negatives, or train the student by the margin mean squared error loss, which replaces the label with the teacher's margin, trains only the spacing of the student's scores, can pull a pair together as readily as push it apart, and is two-candidate distillation at high temperature. A teacher can correct a label only where it knows more than the student: on Cranfield, away from the data it was trained on, its scores separated false negatives from true ones with an area of 0.687 under the ROC curve, against 0.615 for the student's cosine. The effectiveness figures for ANCE, RocketQA, Margin-MSE and TAS-B are the papers' own; the measurements here are of one small encoder and one small teacher on one collection of 1,400 abstracts.

All of this makes a single vector per passage as good as training can make it. [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] bounds what one vector per passage can hold, however it is trained, and reports BEIR's comparison of retrievers outside their training domain. [[evaluating-embedding-models|Evaluating Embedding Models]] measures trained encoders as first-stage retrievers, and [[cross-encoder-reranking|Cross-Encoder Re-ranking]] sets out the teacher's architecture as a re-ranker in its own right.

## References

- Hinton, G., Vinyals, O., and Dean, J. (2015). Distilling the knowledge in a neural network. arXiv:1503.02531.
- Hofstätter, S., Althammer, S., Schröder, M., Sertkan, M., and Hanbury, A. (2020). Improving efficient neural ranking models with cross-architecture knowledge distillation. arXiv:2010.02666.
- Hofstätter, S., Lin, S.-C., Yang, J.-H., Lin, J., and Hanbury, A. (2021). Efficiently teaching an effective dense retriever with balanced topic aware sampling. In *Proceedings of SIGIR 2021*, 113–122. arXiv:2104.06967, version 2.
- Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of EMNLP 2020*, 6769–6781. arXiv:2004.04906; section and table numbers follow version 3.
- Lin, J., Nogueira, R., and Yates, A. (2021). *Pretrained Transformers for Text Ranking: BERT and Beyond*. Synthesis Lectures on Human Language Technologies, 14(4). Morgan & Claypool (reissued by Springer, 2022). Preprint: arXiv:2010.06467; section numbers here follow version 3 of the preprint.
- Qu, Y., Ding, Y., Liu, J., Liu, K., Ren, R., Zhao, W. X., Dong, D., Wu, H., and Wang, H. (2021). RocketQA: An optimized training approach to dense passage retrieval for open-domain question answering. In *Proceedings of NAACL-HLT 2021*, 5835–5847. Section and table numbers follow arXiv:2010.08191.
- sentence-transformers (n.d.). *cross-encoder/ms-marco-MiniLM-L6-v2*. Model card at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`. https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2 (accessed 17 November 2026).
- sentence-transformers (n.d.). *sentence-transformers/all-MiniLM-L6-v2*. Model card and `train_script.py` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 (accessed 17 November 2026).
- Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., and Gurevych, I. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. In *Proceedings of the NeurIPS 2021 Datasets and Benchmarks Track*. arXiv:2104.08663; section numbers follow version 4 of the arXiv paper, whose Table 2 agrees with the published version.
- Xiong, L., Xiong, C., Li, Y., Tang, K.-F., Liu, J., Bennett, P., Ahmed, J., and Overwijk, A. (2021). Approximate nearest neighbor negative contrastive learning for dense text retrieval. In *Proceedings of ICLR 2021*. arXiv:2007.00808; section, table and figure numbers follow version 2 of the arXiv paper, which was not compared with the published version.
- Zhan, J., Mao, J., Liu, Y., Guo, J., Zhang, M., and Ma, S. (2021). Optimizing dense retrieval model training with hard negatives. In *Proceedings of SIGIR 2021*, 1503–1512. Section, equation, table and figure numbers follow arXiv:2104.08051.
