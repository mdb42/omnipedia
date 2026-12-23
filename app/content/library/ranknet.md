---
title: RankNet
summary: RankNet, the pairwise cross-entropy cost of Burges and colleagues (2005), derived in full: the logistic model of a pair and its rule for combining probabilities; the cost for any target, convex, never zero and bounding the misordered pairs; the gradient and its factorization into one lambda per document, which makes a training pass cost one score gradient per document; two steps traced on four Cranfield abstracts; what sigma changes; a linear model and a two-layer net run on Cranfield and LETOR's MQ2008; and this site's BM25F field weights learned from its graded judgments. Worked problems on lambdas by hand, pair counts, a tied pair and a BM25F gradient.
tags: information retrieval, learning to rank, RankNet, pairwise ranking, gradient descent, neural networks
parent: learning-to-rank-methods
---

RankNet (Burges et al., 2005) minimizes the cross entropy of a logistic model of each differently labeled pair's order in the score difference. Proved here: a pair's cost is convex in the scores and at least $\log 2$ when misordered or tied, so total cost over $\log 2$ bounds the misordered pairs; the gradient factors into one $\lambda$ per document, one score gradient each, not two per pair. Measured: on Cranfield, a linear RankNet's median MAP over 30 fold assignments was 0.314 against BM25's 0.307, not significant where tested (one assignment); on MQ2008, nDCG@10 0.703, a two-layer net's median over 30 seeds 0.687. Learned BM25F field weights for this site raised held-out judged-page nDCG@10 from 0.777 to 0.80 ($p = 0.18$). Limits: few features, small collections, site judgments pooled from one ranker.

RankNet learns a scoring function from pairs of documents in which one should rank above the other. Four abstracts that [[okapi-bm25|BM25]] retrieves for Cranfield query 185, *experimental studies on panel flutter*, show what that asks of training. Abstract 766 is the best answer of the four, yet its title matches the query weakly; abstract 390 is not relevant, and its title matches strongly. Their four labels differ, so the four abstracts form six pairs, each with a document that should come first. A pairwise cost makes one complaint about each pair, while the model's parameters reach the ranking only through one score per abstract. RankNet's gradient adds the six complaints into four numbers, one per abstract, and over the hundred candidates of query 185 it turns 845 pairs into 100 such numbers: that regrouping is what makes training on pairs cheap.

**RankNet** (Burges, Shaked, Renshaw, Lazier, Deeds, Hamilton, and Hullender, 2005) trains any scoring model whose output is a differentiable function of its parameters. It turns the difference of two scores into a probability that one document should rank above the other, charges the model the cross entropy between that probability and the target, and descends the gradient. The authors set it against ordinal regression, which learns boundaries between relevance grades: when a user sees one result above another, they argue, only the order matters, so "to cast this as an ordinal regression problem is to solve an unnecessarily hard problem" (§1). Burges (2010, §2.1) calls the regrouping of RankNet's gradient into one $\lambda$ per document "the key observation that led to LambdaRank", and [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]] are built on it.

This page assumes the pairwise approach, with the cost and gradient of one RankNet pair, as [[learning-to-rank|Learning to Rank]] gives them, and [[logistic-regression|Logistic Regression]]. It is the library's home of RankNet's cost for any target probability and its properties, of the factorization into one $\lambda$ per document, of what the parameter $\sigma$ changes, and of RankNet's runs on Cranfield and MQ2008. It follows Burges et al. (2005, §§1 to 6) and Burges (2010, §2, §2.1, §6 and §7). The numbers are computed by `tools/experiments/ltr/ranknet.py` and `tools/experiments/ltr/site_bm25f_weights.py` in the site's repository.

## A probability for each pair

RankNet's first step turns two scores into a probability. Notation: a query has candidates $d_1, \dots, d_n$ with feature vectors $\mathbf{x}_i$ and labels $y_i$. A model $f$ with parameters $\theta$ gives each a score $s_i = f(\mathbf{x}_i)$. The set $I$ holds the ordered pairs $(i, j)$ with $y_i > y_j$, the more relevant document first.

RankNet reads the difference of two scores as evidence about their order. It maps the difference to a probability with the logistic function:

$$P_{ij} = \frac{1}{1 + e^{-\sigma(s_i - s_j)}} .$$

$P_{ij}$ is the model's probability that $d_i$ should rank above $d_j$, and $\sigma > 0$ sets how fast it moves from 0 to 1 (Burges, 2010, §2; the 2005 paper has no $\sigma$, which is the case $\sigma = 1$, its eq. 2). Equal scores give $P_{ij} = \tfrac{1}{2}$. Solving for the exponent gives the reading of a score difference: $\sigma(s_i - s_j) = \log\frac{P_{ij}}{1 - P_{ij}}$, the log odds that $d_i$ belongs above $d_j$. The model sees the two documents only through the difference of their scores: adding the same number to every score changes no $P_{ij}$.

With one free score per item instead of a scoring function, this is the Bradley–Terry model of [[rating-models-from-pairwise-comparisons|Rating Models from Pairwise Comparisons]]. Burges et al. (2005, end of §3.1) note the connection themselves, that one might model Bradley and Terry's item probabilities as proportional to $e^{o_i}$ for outputs $o_i$, and decline to assume that the target probabilities come from such item probabilities, which is "overly restrictive for our needs", since none reproduces a certain ranking such as $P(A \triangleright B) = P(B \triangleright C) = P(A \triangleright C) = 1$. The model's own $P_{ij}$ keeps the Bradley–Terry form. From finite scores it is never exactly 0 or 1, which is why, as the next section shows, a certain target can be approached but never met.

Two properties show that the choice is coherent.

**The two orders of a pair get complementary probabilities.** Multiply the numerator and denominator of $P_{ji} = 1/(1 + e^{\sigma(s_i - s_j)})$ by $e^{-\sigma(s_i - s_j)}$ to get $e^{-\sigma(s_i - s_j)}/(1 + e^{-\sigma(s_i - s_j)}) = 1 - P_{ij}$. So $P_{ij} + P_{ji} = 1$.

**Pair probabilities combine by multiplying odds.** Every pair's log odds is a difference of the same scores, so the log odds add along a chain: $\sigma(s_i - s_k) = \sigma(s_i - s_j) + \sigma(s_j - s_k)$. Exponentiating, the odds multiply:

$$\frac{P_{ik}}{1 - P_{ik}} = \frac{P_{ij}}{1 - P_{ij}} \cdot \frac{P_{jk}}{1 - P_{jk}} .$$

Solve for $P_{ik}$. Write the right side as $a/b$ with $a = P_{ij}P_{jk}$ and $b = (1 - P_{ij})(1 - P_{jk}) = 1 - P_{ij} - P_{jk} + P_{ij}P_{jk}$. Then $P_{ik} = a/(a + b)$, that is,

$$P_{ik} = \frac{P_{ij}\,P_{jk}}{1 + 2\,P_{ij}P_{jk} - P_{ij} - P_{jk}},$$

which is eq. 5 of Burges et al. (2005), stated there for the target probabilities, which must be consistent in the same way if any scores are to reproduce them. If the model is 80% sure that $d_i$ beats $d_j$ and 80% sure that $d_j$ beats $d_k$, it is $0.64/(1 + 1.28 - 1.6) = 0.9412$ sure that $d_i$ beats $d_k$: confidence grows along a chain. Two probabilities of $\tfrac{1}{2}$ combine to $\tfrac{1}{2}$, which the paper describes as "complete uncertainty propagates". A confident pair and a doubtful one partly cancel: 0.9 and 0.3 give 0.7941. The paper proves more (§3.1): target probabilities given for the adjacent pairs of any ordering of the documents determine a unique, consistent target for every pair. That theorem is cited here, and only the combination rule is derived.

The model cannot represent everything. No scores make $d_1$ beat $d_2$, $d_2$ beat $d_3$ and $d_3$ beat $d_1$, each with probability above $\tfrac{1}{2}$, since the three log odds would be positive and sum to $\sigma(s_1 - s_2 + s_2 - s_3 + s_3 - s_1) = 0$. Burges (2010, §2.1) points out that a training set may still contain such a cycle, from "a confused judge", because RankNet needs only the set $I$ of preferences and not consistent labels. The cost then cannot reach its smallest conceivable value, and training settles for the best compromise.

## The cost of a pair

RankNet charges each pair the [[cross-entropy-and-kl-divergence|cross entropy]] between a target probability and the model's $P_{ij}$. Let $\bar P_{ij}$ be the target, the probability that $d_i$ should rank above $d_j$. The cost of the pair is the cost of [[logistic-regression|logistic regression]] applied to a pair:

$$C_{ij} = -\bar P_{ij} \log P_{ij} - (1 - \bar P_{ij}) \log (1 - P_{ij}).$$

The target need not be 0 or 1. Both papers allow measured probabilities, estimated for instance by showing a pair to several judges (Burges et al., 2005, §2; Burges, 2010, §2). Here is the plan of the derivation: substitute the logistic model, simplify to one expression in the score difference, then read off the three cases of the labels.

Write $o = \sigma(s_i - s_j)$. Then $\log P_{ij} = -\log(1 + e^{-o})$, and $\log(1 - P_{ij}) = \log\frac{e^{-o}}{1 + e^{-o}} = -o - \log(1 + e^{-o})$. Substituting,

$$C_{ij} = \bar P_{ij} \log(1 + e^{-o}) + (1 - \bar P_{ij})\big(o + \log(1 + e^{-o})\big) = (1 - \bar P_{ij})\, o + \log(1 + e^{-o}).$$

With labels the target is known. Burges (2010, §2) writes $S_{ij} = 1$ if $d_i$ is labeled more relevant than $d_j$, $-1$ if less, and $0$ if the labels are equal, and sets $\bar P_{ij} = \tfrac{1}{2}(1 + S_{ij})$. Then $1 - \bar P_{ij} = \tfrac{1}{2}(1 - S_{ij})$ and

$$C_{ij} = \tfrac{1}{2}(1 - S_{ij})\,\sigma(s_i - s_j) + \log\big(1 + e^{-\sigma(s_i - s_j)}\big).$$

The three cases:

- $S_{ij} = 1$: $C_{ij} = \log\big(1 + e^{-\sigma(s_i - s_j)}\big)$, the form [[learning-to-rank|Learning to Rank]] gives. It is the only case needed when pairs are taken from $I$.
- $S_{ij} = -1$: $C_{ij} = \sigma(s_i - s_j) + \log(1 + e^{-\sigma(s_i - s_j)}) = \log\big(e^{\sigma(s_i - s_j)} + 1\big) = \log\big(1 + e^{-\sigma(s_j - s_i)}\big)$. This is the first case with $i$ and $j$ exchanged, so the cost does not depend on which document of a pair is named first.
- $S_{ij} = 0$: $C_{ij} = \tfrac{1}{2}\sigma(s_i - s_j) + \log(1 + e^{-\sigma(s_i - s_j)})$, which is symmetric in the two scores and smallest when they are equal, as the next paragraph shows. A tied pair is pulled together.

**The cost is smallest where the model matches the target.** Differentiate $C_{ij} = (1 - \bar P_{ij})\,o + \log(1 + e^{-o})$ with respect to $o$: the derivative is $(1 - \bar P_{ij}) - \frac{e^{-o}}{1 + e^{-o}} = (1 - \bar P_{ij}) - (1 - P_{ij}) = P_{ij} - \bar P_{ij}$. It is zero exactly when $P_{ij} = \bar P_{ij}$, that is, at $o = \log\frac{\bar P_{ij}}{1 - \bar P_{ij}}$. That zero is a minimum: differentiating again, the target term $(1 - \bar P_{ij})\,o$ is linear and drops out, and $\frac{d P_{ij}}{d o} = P_{ij}(1 - P_{ij}) > 0$, so the cost is convex in $o$ for every target $\bar P_{ij}$, and a convex function is smallest where its derivative is zero. A target of $\tfrac{3}{4}$ puts the minimum at a scaled score difference of $\log 3 = 1.0986$, and a target of $\tfrac{1}{2}$ puts it at 0. For the certain targets 0 and 1 there is no finite minimum: the cost keeps falling as the scores separate.

Burges et al. (2005, §5.2) tried training on tied pairs, with target $\tfrac{1}{2}$, on artificial data ranked by a random polynomial, with a two-layer net of 10 hidden units, and concluded that "for this kind of data at least, training on ties makes little difference". The rest of this page uses only the pairs of $I$.

### Three properties of the cost of a preferred pair

Take a pair of $I$, so $C_{ij} = \log(1 + e^{-\sigma(s_i - s_j)})$.

**1. It is never zero, and it is $\log 2$ at equal scores.** Since $e^{-\sigma(s_i - s_j)} > 0$, the cost is positive for all scores. At $s_i = s_j$ it is $\log 2 = 0.693$. A pair that is ordered correctly still costs something, more the closer the two scores are. Burges (2010, §2) puts it this way: the model "incorporates a margin", in that documents with different labels and equal scores "are still pushed away from each other". As the pair becomes badly misordered the cost approaches the straight line $\sigma(s_j - s_i)$, and as it becomes well ordered the cost approaches zero. Burges et al. (2005, §3) argue that a cost that grows linearly, not quadratically, "is likely to be more robust" on problems with noisy labels; the paper does not test that.

**2. It is convex in the scores.** The derivative of $C_{ij}$ with respect to $o = \sigma(s_i - s_j)$ is $P_{ij} - 1$, from the calculation above with $\bar P_{ij} = 1$. Differentiating again, $\frac{d P_{ij}}{d o} = P_{ij}(1 - P_{ij})$, which is positive. So $C_{ij}$ is a convex function of the score difference, with second derivative

$$\frac{\partial^2 C_{ij}}{\partial s_i^2} = \sigma^2\, P_{ij}(1 - P_{ij}) > 0 .$$

A convex function of a linear function of the scores is convex in the scores, and a sum of convex functions is convex, so the whole cost $C = \sum_{(i,j) \in I} C_{ij}$ is convex in $(s_1, \dots, s_n)$. For a linear model the scores are linear in $\mathbf{w}$, so $C$ is convex in $\mathbf{w}$ too: gradient descent on a linear RankNet cannot be trapped in a local minimum that is not global. For a neural network the scores are not linear in the parameters and the guarantee is lost. The second derivative, weighted pair by pair, is also what the Newton step of [[lambdarank-and-lambdamart|LambdaMART]] uses (Burges, 2010, §7).

**3. It bounds the number of misordered pairs.** If a pair is misordered or tied, $s_i \le s_j$, then $e^{-\sigma(s_i - s_j)} \ge 1$ and $C_{ij} \ge \log 2$. Every other pair has $C_{ij} > 0$. Therefore

$$\#\{(i,j) \in I : s_i \le s_j\} \ \le\ \frac{1}{\log 2} \sum_{(i,j) \in I} C_{ij} .$$

RankNet minimizes a smooth upper bound on the number of pairwise errors, scaled by $\log 2$. The hinge loss of the [[ranking-svm|Ranking SVM]] is another such bound, with the difference that the hinge is exactly zero beyond the margin and this cost never is.

**Example (a cost with no minimum on orderable data).** One might expect training to stop once every pair is ordered correctly. For data that a linear model can order, it never stops by itself. Suppose a linear model has a $\mathbf{w}$ that orders every pair, $\mathbf{w}^{\mathsf{T}}(\mathbf{x}_i - \mathbf{x}_j) > 0$ for all of $I$. Then the cost at $t\mathbf{w}$ is $\sum \log(1 + e^{-\sigma t\, \mathbf{w}^{\mathsf{T}}(\mathbf{x}_i - \mathbf{x}_j)})$, which tends to 0 as $t$ grows, while by property 1 no weight vector attains 0. The cost has no minimizer, and gradient descent keeps lengthening $\mathbf{w}$. The four abstracts below show it. On the site's reading this is the failure of maximum likelihood that [[rating-models-from-pairwise-comparisons|Rating Models from Pairwise Comparisons]] proves for Bradley–Terry ratings, which do not exist when some group of items never loses to the rest (Ford's condition): a direction that orders every pair plays the part of a group that never loses. This page uses two remedies: training is stopped early on held-out queries, as in the MQ2008 runs below, or a penalty on the weights is added, as in the Cranfield experiment of [[learning-to-rank|Learning to Rank]].

## The gradient of a pair

RankNet's gradient starts from the derivative of a pair's cost with respect to one score, since the cost depends on the model only through the scores. From the pair cost for a general target, $C_{ij} = \tfrac12(1 - S_{ij})\,o + \log(1 + e^{-o})$, with $o = \sigma(s_i - s_j)$ and $\partial o/\partial s_i = \sigma$:

$$\lambda_{ij} \equiv \frac{\partial C_{ij}}{\partial s_i} = \sigma\Big(\tfrac{1}{2}(1 - S_{ij}) - \frac{e^{-o}}{1 + e^{-o}}\Big) = \sigma\Big(\tfrac{1}{2}(1 - S_{ij}) - \frac{1}{1 + e^{\sigma(s_i - s_j)}}\Big),$$

where the last step multiplies numerator and denominator of the fraction by $e^{o}$. This is eq. 3 of Burges (2010). Since $C_{ij}$ depends on the two scores only through their difference, $\partial C_{ij}/\partial s_j = -\lambda_{ij}$. For a pair of $I$, $S_{ij} = 1$ and

$$\lambda_{ij} = \frac{-\sigma}{1 + e^{\sigma(s_i - s_j)}} = -\sigma\,(1 - P_{ij}) = -\sigma\, P_{ji},$$

the formula of [[learning-to-rank|Learning to Rank]]. It has a plain reading: $\lambda_{ij}$ is $\sigma$ times the probability the model still gives to the wrong order, with a minus sign because raising $s_i$ lowers the cost. It lies between $-\sigma$ (badly misordered) and 0 (well ordered), and equals $-\sigma/2$ at equal scores.

## One lambda per document

RankNet's gradient regroups into one number per document. Here is the idea in one sentence: the parameters affect the cost only through the $n$ scores, so the gradient with respect to the parameters is a sum of $n$ terms, one per document, each weighted by the total push that all the pairs exert on that document's score.

**The formal version.** The cost of a query is $C = \sum_{(i,j) \in I} C_{ij}$. Let $\theta_k$ be any parameter of the model. By the chain rule, each pair contributes through its two scores:

$$\frac{\partial C}{\partial \theta_k} = \sum_{(i,j) \in I} \Big( \frac{\partial C_{ij}}{\partial s_i} \frac{\partial s_i}{\partial \theta_k} + \frac{\partial C_{ij}}{\partial s_j} \frac{\partial s_j}{\partial \theta_k} \Big) = \sum_{(i,j) \in I} \lambda_{ij} \Big( \frac{\partial s_i}{\partial \theta_k} - \frac{\partial s_j}{\partial \theta_k} \Big).$$

This is a sum of $2\lvert I \rvert$ terms, but it contains only $n$ different derivatives $\partial s_a/\partial \theta_k$. Collect the terms by document. The derivative $\partial s_a/\partial \theta_k$ appears with coefficient $+\lambda_{aj}$ in every pair $(a, j) \in I$, where $d_a$ is the more relevant document, and with coefficient $-\lambda_{ia}$ in every pair $(i, a) \in I$, where $d_a$ is the less relevant one. So

$$\frac{\partial C}{\partial \theta_k} = \sum_{a=1}^{n} \lambda_a\, \frac{\partial s_a}{\partial \theta_k}, \qquad \lambda_a = \sum_{j : (a, j) \in I} \lambda_{aj} \ -\ \sum_{i : (i, a) \in I} \lambda_{ia} .$$

In words: the gradient of a query's cost is the sum, over its documents, of each document's $\lambda_a$ times the gradient of that document's score. The regrouping is exact: the two expressions are the same finite sum in a different order. Burges (2010, eq. 4) states the result and gives the smallest example: with one pair, $I = \{(1, 2)\}$, $\lambda_1 = \lambda_{12} = -\lambda_2$. The gradient descent update is

$$\theta_k \leftarrow \theta_k - \eta \sum_{a=1}^{n} \lambda_a \frac{\partial s_a}{\partial \theta_k},$$

with $\eta > 0$ the learning rate. Three facts about the $\lambda_a$ follow at once.

**Each $\lambda_a$ is the derivative of the query's cost with respect to that document's score.** Differentiating $C$ with respect to $s_a$ directly picks out the same pairs with the same signs, so $\lambda_a = \partial C/\partial s_a$. The factorization is the chain rule applied in two stages, parameters to scores and scores to cost, with the sum over pairs done once, at the second stage.

**The sign says which way a document's score should move, not which way it will.** Every $\lambda_{aj}$ is negative. A document that is the more relevant member of all its pairs has a negative $\lambda_a$; one that is the less relevant member of all its pairs has a positive $\lambda_a$. The sign of $\lambda_a = \partial C/\partial s_a$ is the direction in which a step taken in the scores themselves would move $s_a$: a negative $\lambda_a$ says the cost falls as $s_a$ rises. A step in the parameters is different, because the documents share the parameters. For a linear model the update adds $-\eta\sum_b \lambda_b \mathbf{x}_b$ to $\mathbf{w}$, which changes $s_a$ by $-\eta\lambda_a \lVert \mathbf{x}_a \rVert^2$ through the document's own term and by $-\eta\sum_{b \ne a} \lambda_b\, \mathbf{x}_b^{\mathsf{T}}\mathbf{x}_a$ through the others' terms, and the second part can outweigh the first. In step 1 of the trace below, abstract 856 has $\lambda = -0.5$ and its score still falls, from 0 to $-0.2810$. Burges (2010, §2.1) describes the $\lambda$s as "little arrows (or forces), one attached to each (sorted) url", whose direction says which way the document should move and whose length says by how much.

**The forces on a query balance.** Each pair $(i, j)$ adds $\lambda_{ij}$ to $\lambda_i$ and subtracts the same number from $\lambda_j$. Summing over documents, every pair's contribution cancels:

$$\sum_{a=1}^{n} \lambda_a = 0 .$$

Pairs move scores apart, never the whole list up or down. That is the gradient's form of the fact that the cost sees only score differences.

### Why the factorization makes training fast

The factorization changes what one pass over a query costs. The expensive operation in training is evaluating $\partial s_a/\partial \theta$, the gradient of one score with respect to all the parameters, which for a neural network is a backward pass.

The cost of pairs was an objection to pairwise training before RankNet. PRank, a perceptron ranker, learns from one example at a time, which Burges et al. (2005, §2) report "is held as an advantage" over pair-based methods, since those must learn from $O(m^2)$ pairs of $m$ examples. They reply that in their application the number of pairs is much smaller than $m^2$, because documents are compared only with documents retrieved for the same query and many share a label, and that memory use was "strongly dominated by the feature vectors themselves". Their training still went pair by pair. Burges (2010, §2.1) recalls that the first implementation "used true stochastic gradient descent", updating the weights after each pair:

- **Pair by pair.** Take a pair, run the network forward on both documents, compute $\lambda_{ij}$, run it backward for both, and update the weights (Burges et al., 2005, eqs. 12 to 15). One pass over a query costs $2\lvert I \rvert$ score gradients and $\lvert I \rvert$ updates.
- **Factored.** Run the network forward once on each of the $n$ documents. Compute every $\lambda_{ij}$ from the scores, which is arithmetic on numbers already in hand, and add them into the $\lambda_a$. Then run the network backward once per document, weighted by $\lambda_a$, and make one update. One pass costs $n$ score gradients.

The ratio is $2\lvert I \rvert / n$. For query 185 the hundred candidates have labels 3, 2, 1 and 0 in numbers 4, 2, 3 and 91, so $\lvert I \rvert = 4 \times 96 + 2 \times 94 + 3 \times 91 = 845$: the pair-by-pair pass needs 1,690 score gradients where the factored pass needs 100. Over all of Cranfield there are 105,334 pairs among 22,500 candidates, 210,668 against 22,500, a factor of 9.4 before counting that the factored pass makes 225 updates and not 105,334. The number of pairs grows with the square of the list length when the labels are mixed, since $n/2$ documents of one grade and $n/2$ of another make $n^2/4$ pairs, while the number of documents is $n$. Burges (2010, §2.1) reports the effect on their implementation: training time "dropped from close to quadratic in the number of urls per query, to close to linear". The report gives no timings.

The factored procedure is not the same algorithm as the pair-by-pair one. Pair-by-pair training updates the weights between pairs, so each pair sees slightly different weights. The factored procedure evaluates all the pairs of a query at the same weights and then moves once. Burges (2010, §2.1) notes that this is mini-batch learning with the query as the batch, "but the speedup results from the way the problem factorizes, not from using mini-batch alone". The Cranfield experiment below compares the two.

## Two steps of training on four abstracts

The factorization can be followed by hand on four abstracts of Cranfield query 185, *experimental studies on panel flutter*. Each is described by two of the eight features of the Cranfield experiment in [[learning-to-rank|Learning to Rank]], its BM25 score and the BM25 score of its title alone, both rescaled to run from 0 to 1 over the query's hundred candidates. The label is 5 minus Cranfield's grade for a judged relevant abstract (grade 1 is the most relevant), and 0 for any other:

| Abstract | BM25 | Title BM25 | Label $y$ |
|---|---|---|---|
| 856 | 1.000 | 1.000 | 2 |
| 766 | 0.769 | 0.499 | 3 |
| 390 | 0.764 | 0.900 | 0 |
| 285 | 0.580 | 0.794 | 1 |

The script rounds the features to three decimals and treats the rounded values as exact. The model is linear, $s = w_1 \cdot \text{BM25} + w_2 \cdot \text{title BM25}$, with $\sigma = 1$ and learning rate $\eta = 1$. The four labels differ, so the four abstracts form six pairs. The pairs of $I$, more relevant abstract first, are (766, 856), (766, 390), (766, 285), (856, 390), (856, 285) and (285, 390).

**Step 1, from $\mathbf{w} = (0, 0)$.** All scores are 0, so every pair has $P_{ij} = \tfrac{1}{2}$, cost $\log 2$ and $\lambda_{ij} = -\tfrac{1}{2}$. The cost is $6 \log 2 = 4.159$. Each abstract collects $-\tfrac{1}{2}$ for every abstract it should beat and $+\tfrac{1}{2}$ for every abstract that should beat it:

| Abstract | Label | Should beat | Should lose to | $\lambda_a$ |
|---|---|---|---|---|
| 766 | 3 | 3 | 0 | $-1.5$ |
| 856 | 2 | 2 | 1 | $-0.5$ |
| 285 | 1 | 1 | 2 | $+0.5$ |
| 390 | 0 | 0 | 3 | $+1.5$ |

The four sum to zero. For a linear model $\partial s_a/\partial \mathbf{w} = \mathbf{x}_a$, so the gradient is $\sum_a \lambda_a \mathbf{x}_a$:

$$-1.5\,(0.769, 0.499) - 0.5\,(1, 1) + 0.5\,(0.580, 0.794) + 1.5\,(0.764, 0.900) = (-0.2175,\ 0.4985).$$

The update is $\mathbf{w} \leftarrow (0, 0) - (-0.2175, 0.4985) = (0.2175, -0.4985)$. The first step already says what these four abstracts teach: BM25 should count for, and the title score against, because the abstract that should be last, 390, has a strong title match and the abstract that should be first, 766, a weak one.

**Step 2, from $\mathbf{w} = (0.2175, -0.4985)$.** The scores are now $-0.2810$ for 856, $-0.0815$ for 766, $-0.2825$ for 390 and $-0.2697$ for 285. The pairs:

| Pair $(i, j)$ | $s_i - s_j$ | $P_{ij}$ | $C_{ij}$ | $\lambda_{ij}$ |
|---|---|---|---|---|
| (766, 856) | 0.1995 | 0.5497 | 0.5984 | $-0.4503$ |
| (766, 390) | 0.2010 | 0.5501 | 0.5977 | $-0.4499$ |
| (766, 285) | 0.1882 | 0.5469 | 0.6035 | $-0.4531$ |
| (856, 390) | 0.0015 | 0.5004 | 0.6924 | $-0.4996$ |
| (856, 285) | $-0.0113$ | 0.4972 | 0.6988 | $-0.5028$ |
| (285, 390) | 0.0128 | 0.5032 | 0.6868 | $-0.4968$ |

The cost has fallen from 4.159 to 3.878. Abstract 766 is now first, and its three pairs have the smallest $\lambda$s. One pair is misordered, (856, 285), and it has the largest. Collecting by document:

| Abstract | As the better document | As the worse document | $\lambda_a$ |
|---|---|---|---|
| 766 | $-0.4503 - 0.4499 - 0.4531$ | | $-1.3533$ |
| 856 | $-0.4996 - 0.5028$ | $+0.4503$ | $-0.5522$ |
| 285 | $-0.4968$ | $+0.4531 + 0.5028$ | $0.4591$ |
| 390 | | $+0.4499 + 0.4996 + 0.4968$ | $1.4463$ |

They sum to zero again. The gradient is $\sum_a \lambda_a \mathbf{x}_a = (-0.2216, 0.4388)$ and the new weights are $(0.4391, -0.9373)$, with cost 3.647.

**Later steps: the cost falls while a pair is lost and regained.** After the third step all six pairs are ordered correctly, but descent does not stay there. A weight vector $(a, -b)$ with $a, b > 0$ orders all six pairs only when $1.736\,a < b < 2.039\,a$: the pair (285, 390) needs $b > 1.736\,a$ and the pair (856, 285) needs $b < 2.039\,a$, and the other four pairs hold throughout the band. Steps 3, 4 and 5 land inside this narrow band, at step 6 the ratio $b/a$ falls below it, and from step 6 to step 3,908 the pair (285, 390) is misordered again. Training does not stop at any of these points. The four abstracts can be ordered by a line, so by the example above the cost has no minimum. It keeps falling throughout: it is 2.674 after 10 steps, 1.589 after 100, 1.317 after 1,000 and 1.195 after 2,000, by which time the weights have grown to $(19.89, -32.22)$, still with (285, 390) misordered. (While that pair stays misordered the cost cannot fall below $\log 2$, the least cost a misordered pair can have; the converse does not hold, since after step 3 every pair was ordered and the cost was 3.455.) From step 3,909 on, all six pairs are ordered again. A cost that only bounds the number of misordered pairs need not reduce that number at every step.

**Example (four documents are not a training set).** The trace gives the title score a negative weight. It would be wrong to conclude that a title match is evidence against relevance. Trained on all 225 Cranfield queries, the same cost, with the small weight penalty of the experiment in [[learning-to-rank|Learning to Rank]], gives title BM25 a weight of +2.37, the second largest of the eight. These four abstracts were chosen to show in miniature what that page describes for query 185, where a nonrelevant abstract with a short, matching title outranks relevant ones with long titles; here the nonrelevant 390 has a strong title match while 766, the best of the four, has a weak one. A model fitted to four documents fits their accident.

## What sigma changes in a linear model

The parameter $\sigma$ of RankNet's logistic model looks like something to tune. For a linear model trained by plain gradient descent it is not a separate degree of freedom.

**Claim.** For a linear model, the cost with parameter $\sigma$ at weights $\mathbf{w}$ equals the cost with parameter 1 at weights $\sigma\mathbf{w}$. Gradient descent with $\sigma$ and learning rate $\eta$ from $\mathbf{w}_0$ visits, after rescaling by $\sigma$, exactly the points that gradient descent with parameter 1 and learning rate $\sigma^2\eta$ visits from $\sigma\mathbf{w}_0$.

*Proof.* The cost depends on $\sigma$ and $\mathbf{w}$ only through $\sigma(s_i - s_j) = (\sigma\mathbf{w})^{\mathsf{T}}(\mathbf{x}_i - \mathbf{x}_j)$, which proves the first sentence: $C_\sigma(\mathbf{w}) = C_1(\sigma\mathbf{w})$. Differentiating, $\nabla C_\sigma(\mathbf{w}) = \sigma\, \nabla C_1(\sigma\mathbf{w})$. Let $\mathbf{u} = \sigma\mathbf{w}$. A step $\mathbf{w} \leftarrow \mathbf{w} - \eta\nabla C_\sigma(\mathbf{w})$ becomes, after multiplying by $\sigma$, $\mathbf{u} \leftarrow \mathbf{u} - \sigma^2\eta\, \nabla C_1(\mathbf{u})$, which is a step of the second procedure. By induction the two sequences agree at every step. $\blacksquare$

The script confirms it on the four abstracts, with the cost taken as the mean over the six pairs: 50 steps with $\sigma = 2$ and $\eta = 0.3$ from $(0.1, -0.2)$ end at $(1.1176, -1.6387)$, and 50 steps with $\sigma = 1$ and $\eta = 1.2$ from the doubled start $(0.2, -0.4)$ end at $(2.2352, -3.2774)$, exactly twice as far. The rankings are identical, since multiplying all scores by a positive number changes no order. So for a linear model $\sigma$ sets the unit in which scores are measured and nothing else, and this page takes $\sigma = 1$. It stops being harmless when something else fixes the scale of the scores, such as a penalty on the weights.

For a model whose final layer is linear with free weights, such as the network below, the cost identity carries over, since that layer can absorb the factor: $C_\sigma(\mathbf{v}, W, \mathbf{b}) = C_1(\sigma\mathbf{v}, W, \mathbf{b})$. Under plain gradient descent the paths agree only if that last layer's learning rate is multiplied by $\sigma^2$ and the other layers' are left unchanged, because the gradients of the inner layers carry no extra factor of $\sigma$, and only from matching starts, $(\mathbf{v}_0, W_0, \mathbf{b}_0)$ with $\sigma$ against $(\sigma\mathbf{v}_0, W_0, \mathbf{b}_0)$ with parameter 1. (The network below is trained by Adam, whose steps do not scale in this way, so this statement is about plain descent, not about that experiment.) Burges (2010) says in §2 only that $\sigma$ "determines the shape of the sigmoid", and reaches a parallel conclusion for boosted trees: in MART for two classes (§6) and in LambdaMART (§7), for a given learning rate the choice of $\sigma$ makes no difference to training, because the Newton step of each leaf scales as $1/\sigma$ and the scores always appear multiplied by $\sigma$.

## RankNet with a one-hidden-layer network

Nothing in the derivation of RankNet's gradient used the form of the scoring function. For a network with one hidden layer of $h$ units,

$$s = \mathbf{v}^{\mathsf{T}} \tanh(W\mathbf{x} + \mathbf{b}),$$

with $W$ an $h \times m$ matrix, $\mathbf{b}$ and $\mathbf{v}$ vectors of length $h$. Write $\mathbf{h}_a = \tanh(W\mathbf{x}_a + \mathbf{b})$ for the hidden activations of document $a$. The derivative of $\tanh$ is $1 - \tanh^2$, so the three gradients of a score are $\partial s_a/\partial \mathbf{v} = \mathbf{h}_a$, $\partial s_a/\partial \mathbf{b} = \mathbf{v} \odot (1 - \mathbf{h}_a^2)$ and $\partial s_a/\partial W = \big(\mathbf{v} \odot (1 - \mathbf{h}_a^2)\big)\mathbf{x}_a^{\mathsf{T}}$, where $\odot$ multiplies entry by entry. The factorization says to weight each by $\lambda_a$ and add:

$$\frac{\partial C}{\partial \mathbf{v}} = \sum_a \lambda_a \mathbf{h}_a, \qquad \frac{\partial C}{\partial \mathbf{b}} = \sum_a \lambda_a\, \mathbf{v} \odot (1 - \mathbf{h}_a^2), \qquad \frac{\partial C}{\partial W} = \sum_a \lambda_a \big(\mathbf{v} \odot (1 - \mathbf{h}_a^2)\big)\mathbf{x}_a^{\mathsf{T}} .$$

This is ordinary backpropagation, as [[multilayer-perceptron|The Multilayer Perceptron]] derives it, with $\lambda_a$ in the place where a network trained on squared error would put its residual. The script checks these formulas against numerical derivatives on query 185, at one entry each of $W$, $\mathbf{b}$ and $\mathbf{v}$. Burges et al. (2005, eqs. 12 to 15) wrote the pair-by-pair version, in which each gradient is the difference of a term from one document and a term from the other, and described it as "a straightforward modification of back-prop" (§4).

## Burges et al.'s results on commercial search data

Burges et al. (2005, §6) trained on data from a commercial search engine: 17,004 queries for the English / US market, of which 11,336 were used for training, with up to 1,000 documents each and 569 features, counts replaced by their logarithms. Labels ran from 1 (poor match) to 5 (excellent), and unlabeled documents were given 0. Because the "poor" label sometimes went to documents that were still quite relevant, the authors also trained on randomly chosen unlabeled documents as extra examples of low relevance, as many as fit in memory (2% of the unlabeled training data). Training used 384,314 feature vectors and 3,464,289 pairs. Each model was trained for up to 100 epochs, and the epoch with the best validation result was kept. The measure was nDCG at rank 15 (their Table 4, test set, 2,834 queries, with 95% confidence intervals):

| Method | Mean nDCG@15 |
|---|---|
| PRank, quadratic features | 0.327 ± 0.011 |
| PRank, linear | 0.412 ± 0.010 |
| Large-margin PRank (OAP-BPM) | 0.454 ± 0.011 |
| RankProp | 0.460 ± 0.011 |
| RankNet, one layer | 0.477 ± 0.010 |
| RankNet, two layers, 10 hidden units | 0.488 ± 0.010 |

Both RankNets had the highest means. The intervals of the one-layer net and RankProp overlap (0.467 to 0.487 against 0.449 to 0.471, read from the table by the site), and the paper gives no test of that difference. It is careful about the gap between the two nets: it is "not statistically significant at the 5% standard error level", and a Wilcoxon rank test rejects equal medians only at the 16% level. Scored on its own training queries the linear net reached 0.479 and the two-layer net 0.500 (their Table 5), from which the authors conclude that the linear net was "functioning at capacity" while the two-layer net might still benefit from more training data. Only about 1% of the test documents were labeled, and the authors suggest that the low nDCG values are due in part to relevant but unlabeled documents ranked high. A hundred epochs took 1 hour 7 minutes for the linear net and 5 hours 51 minutes for the two-layer net (Table 6), with weights updated after each pair (Burges, 2010, §2.1). The initial learning rate was 0.001, halved whenever an epoch's average error exceeded the previous one's (Burges et al., 2005, §5.1); Burges (2010, §2) gives learning rates of 1e-3 to 1e-5, chosen on a validation set, as typical of their experiments.

## RankNet on Cranfield and MQ2008

RankNet was run here, linear and with the network above, on two collections with expert grades.

### Cranfield

The Cranfield setting is that of [[learning-to-rank|Learning to Rank]]: 225 queries, BM25's top 100 candidates each, eight features rescaled within each query, labels 0 to 4 from the Cranfield grades, 5-fold [[cross-validation|cross-validation]] over queries, and 30 seeded assignments of queries to folds.

**The factored code reproduces the linear model of Learning to Rank.** With that page's training settings (300 full-batch steps on the mean pair cost, a small weight penalty), the factored implementation here returns the same weights as `tools/experiments/cranfield/ltr_example.py` to within $10^{-12}$, including +2.37 for title BM25 and −2.01 for query likelihood, and the same table row.

**Pair by pair against factored.** On the first fold assignment, a linear model was trained for five passes over the training pairs in each of two ways with the same learning rate, 0.01: updating after every pair, in a seeded random order, and updating once per query from its $\lambda$s.

| Training | MAP | nDCG@10 | Score gradients evaluated |
|---|---|---|---|
| Pair by pair | 0.311 | 0.382 | 4,213,360 |
| Factored, one update per query | 0.310 | 0.381 | 436,000 |

In this single run (one fold assignment, one seeded order of the pairs) the two rankings scored within 0.001 of each other, and the factored run evaluated 9.7 times fewer score gradients. (The count for the factored run is five passes over the 21,800 candidates of the 218 queries that have at least one pair, in four of five folds each.) No test compares the two; the run shows only that the cheaper procedure reached nearly the same rankings here. For a linear model a score gradient is the feature vector itself, so the saving here is in arithmetic only; for a network each one is a backward pass.

**A two-layer net.** The network above with 10 hidden units was trained on the same folds, by the Adam variant of gradient descent on the mean pair cost (learning rate 0.02, decay rates 0.9 and 0.999), 400 full-batch steps. The starting weights are seeded by the fold assignment: $W$ drawn from a normal distribution with standard deviation $1/\sqrt{m}$, $\mathbf{v}$ with standard deviation $1/\sqrt{h}$, and $\mathbf{b} = \mathbf{0}$.

| Ranker | MAP, median of 30 (IQR) | nDCG@10, median (IQR) | Improved / harmed vs. BM25 | $p$ vs. BM25 |
|---|---|---|---|---|
| BM25 alone | 0.307 | 0.368 | | |
| RankNet, linear | 0.314 (0.313–0.315) | 0.384 (0.383–0.384) | 126 / 84 | 0.49 |
| RankNet, two layers | 0.315 (0.314–0.318) | 0.383 (0.380–0.385) | 127 / 79 | 0.19 |

IQR is the interquartile range over the 30 fold assignments. The counts are queries whose average precision rose or fell against BM25's on the first fold assignment, and $p$ is a two-sided paired randomization test on those per-query values with 20,000 random sign assignments (as in [[significance-testing|Comparing Systems with Significance Tests]]). Neither learned model's gain over BM25 was significant there. To four places, the network's median MAP is 0.3153 against the linear model's 0.3136, and its median nDCG@10 is 0.3826 against 0.3837, with a wider spread; on the site's reading the network's random starting weights are a second source of variation, besides the fold assignment. Its MAP was the higher of the two in 21 of the 30 fold assignments, and its nDCG@10 in 11. The 30 assignments reuse the same 225 queries, so these counts are not 30 independent trials. On the first fold assignment the network's average precision was higher on 98 queries and lower on 105, and a paired randomization test on the difference in MAP gives $p = 0.51$. Trained and scored on all 225 queries, with nothing held out, the linear model reaches a MAP of 0.315 and the network 0.325. In this experiment the network fitted the training queries better, and the advantage did not carry over to held-out queries. [[learning-to-rank|Learning to Rank]] found that four losses for a linear model land within 0.002 of each other in median MAP; on the site's reading, the two observations together suggest that on these eight features neither the loss nor this step up in model class is what limits the result, though neither experiment tests that directly.

### MQ2008

LETOR 4.0's MQ2008 (Qin and Liu, 2013) has 784 queries from the TREC 2008 Million Query track, over the Gov2 web collection, with 15,211 judged query-document pairs, 46 features normalized within each query, labels 0 to 2, and five predefined folds with training, validation and test parts; the shared loader, `tools/experiments/ltr/letor.py`, counts a median of 8 judged documents per query. [[features-for-ranking|Features for Ranking]] describes the features. The 784 queries have 80,925 pairs in all, and 220 queries have no relevant document; nDCG@10 (gain $2^y - 1$) and average precision are undefined for those, so means are over the other 564. Each model was trained on a fold's training part and stopped at the step with the best nDCG@10 on its validation part. The linear model was trained by plain full-batch gradient descent on the mean pair cost (learning rate 10, no weight penalty, up to 500 steps, validation checked every 10), which makes it deterministic. The network was trained as on Cranfield, by Adam, up to 300 steps, from 30 seeded starting points, with validation checked every 10 steps.

| Ranker | nDCG@10 | MAP |
|---|---|---|
| Best single feature (column 39) | 0.689 | |
| RankNet, linear | 0.703 | 0.665 |
| RankNet, two layers, median of 30 seeds (IQR) | 0.687 (0.683–0.689) | 0.647 (0.643–0.651) |

The best single feature is the column that alone ranks the test queries best; by the grouping established in [[features-for-ranking|Features for Ranking]], column 39 is a language model score of the whole document. It was chosen by its score on the test queries themselves, so it is an optimistic baseline. The linear RankNet scored 0.014 above it. No paired test is given: the script keeps no per-query results for the single feature. Validation stopped the linear model early: in the five folds it was stopped after 100, 50, 30, 10 and 20 steps, that is, validation nDCG@10 was highest within the first 100 of the 500 steps in every fold. The two-layer network did worse than the linear model: over the 30 seeds the network's nDCG@10 ran from 0.677 to 0.692, none of the 30 seeds reached the linear model's 0.703, and 9 of them, by at most 0.003, were above the best single feature; the network's median, 0.687, is below that optimistic baseline's 0.689. The seeds vary only the starting weights, on the same folds and queries, and the script keeps no per-query results for the network, so no paired test over queries is given. This experiment does not show why the network did worse. Each fold trains on 470 or 471 queries, many with few judged documents, and stops on validation parts of 105 to 122 usable queries, far less evidence than the commercial data of Burges et al. (2005); that is a possible reason, not a tested one. Other articles in this part of the collection report their MQ2008 runs under their own training protocols ([[lambdarank-and-lambdamart|LambdaRank and LambdaMART]], [[listwise-losses|Listwise Losses]]); the protocols differ, so small differences between those pages and this one are not comparisons of the losses.

## Learning this site's BM25F field weights

RankNet's cost can fit a classical ranking formula, and this site's lexical ranker is one. It scores pages with [[bm25f|BM25F]] over five fields; [[implementing-bm25|Implementing BM25]] names each choice of that implementation in its own terms, and [[how-this-search-works|How This Search Works]] describes the whole search. As of 22 December 2026 the site's instant results are BM25F alone, and its full results fuse the BM25F ranking with a dense ranking by reciprocal rank fusion, except for queries with operators and queries BM25F finds nothing for (`app/hybrid.py`; [[hybrid-retrieval|Hybrid Retrieval]]). The weights studied here set the BM25F ranking only. The weights of the fields (12 for the title, 1 for the summary, 4 for the headings, 1 for the body and 0.1 for mathematics, in `app/search.py`) were set by a grid search on known-item queries, each with one page that should come first. [[bm25f|BM25F]] says that field weights are tuned on judged queries. Here they are learned from graded judgments with the RankNet cost.

The judgments used here are those of the site's evaluation set (`tools/search/eval/` in the repository) as it stood at commit b5416d8, before its re-pooling of 17 November 2026 added pages from other rankers: 60 topical queries, each with a stated information need, and 1,199 judged query-page pairs on a scale of 0 to 3. Which pages were judged matters here. For each query the judged pages are the top 20 that BM25F with the hand-tuned weights returned, and nothing else (one of the 1,200 pooled pages was left unjudged): no other ranker contributed to the pool. A language model graded all of them against a written guide. For 150 of them, chosen to calibrate the judges, the site's owner and a second, full-reading pass of the model graded them as well. The evaluation uses the mean of the grades a pair received, so 54 pairs carry a fractional grade.

That origin limits what learning from these judgments can show. Every training pair is a pair of pages that the hand-tuned BM25F already placed in a query's top 20. Weights learned from them can only learn to re-order BM25F's own candidates. A gain measured on the same judgments says nothing about relevant pages that the hand-tuned BM25F does not put in its top 20: such pages are neither in the training pairs nor counted as relevant when a ranking is scored. The case is still worth working, because the score is not linear in its weights, so the factorization has to do real work.

### The BM25F score and its gradient

The BM25F score's derivative with respect to a field weight is all the factorization needs from it. For a query with terms $t$ and a page, let $x_{tf}$ be the term's frequency in field $f$ divided by that field's length normalizer, as in [[bm25f|BM25F]]. The site's score is

$$s = \sum_t \mathrm{idf}_t\, \frac{T_t}{k_1 + T_t} + \text{bonus}, \qquad T_t = \sum_f w_f\, x_{tf},$$

with $k_1 = 1.2$ and a title bonus that does not depend on the weights. $T_t$ is the pseudo frequency of [[bm25f|BM25F]]. The weights $w_f$ sit inside the saturation, so the score is not a linear function of them. Its derivative follows from $\frac{d}{dT}\frac{T}{k_1 + T} = \frac{k_1}{(k_1 + T)^2}$ and $\partial T_t/\partial w_f = x_{tf}$:

$$\frac{\partial s}{\partial w_f} = \sum_t \mathrm{idf}_t\, \frac{k_1}{(k_1 + T_t)^2}\, x_{tf} .$$

The weights must stay positive, so the script learns $\theta_f = \log w_f$, for which $\partial s/\partial \theta_f = w_f\, \partial s/\partial w_f$. Everything else is the general recipe: compute the scores of a query's judged pages, form the $\lambda_a$ from the pairs with different grades, and descend $\sum_a \lambda_a\, \partial s_a/\partial \theta_f$. The script checks this gradient against a numerical derivative.

Multiplying all five weights by a constant $c$ multiplies every $T_t$ by $c$, and $\frac{cT}{k_1 + cT} = \frac{T}{k_1/c + T}$. Scaling the weights together is the same as dividing $k_1$ by $c$. So learning five weights with $k_1$ fixed also learns $k_1$, and only the ratios of the weights say how the fields compare.

### Setup of the field-weight experiment

The index was built from the 679 pages that existed at a fixed earlier commit of the site's repository (643484d), so that pages added since do not move the numbers; when the script rebuilt its data it checked that its reimplementation puts the same top 100 pages in the same order as the site's BM25F ranker for every topical query, with spelling correction off. The 60 queries are split, by the evaluation set's own seeded assignment, into 29 for tuning and 31 held out. Training used the 3,668 pairs of judged pages with different grades among the 29 tuning queries, 2,000 full-batch steps of plain gradient descent on the mean pair cost, with step size 0.5 on the log-weights $\theta_f$. It was started from the hand-tuned weights, from all weights equal to 1, and from 30 seeded random points. At each of those, every $\theta_f$ is drawn from a standard normal distribution (seeds 0 to 29), so that each starting weight is $e^{\theta_f}$, between about 0.1 and 10 for most draws.

### Learned field weights and their fit

The five BM25F field weights learned with the RankNet cost, against the hand-tuned ones:

| Weights | title | summary | headings | body | math |
|---|---|---|---|---|---|
| Hand-tuned | 12 | 1 | 4 | 1 | 0.1 |
| Learned, started from the hand-tuned weights | 13.58 | 1.63 | 0.91 | 0.31 | 0.10 |
| Learned, started from all ones | 1.08 | 1.48 | 0.55 | 0.28 | 1.00 |
| Learned, 30 random starts: median (IQR) | 1.06 (0.55–1.59) | 1.49 (1.48–1.52) | 0.52 (0.40–0.68) | 0.28 (0.28–0.29) | 1.53 (0.72–3.13) |

How well each set fits the judgments, on the judged pages of each query:

| Weights | Mean pair cost, tuning queries | Misordered pairs, tuning | Misordered pairs, held | nDCG@10, tuning | nDCG@10, held |
|---|---|---|---|---|---|
| Hand-tuned | 0.510 | 24.8% | 29.2% | 0.743 | 0.777 |
| Learned, from the hand-tuned weights | 0.483 | 23.1% | 27.4% | 0.799 | 0.803 |
| Learned, from all ones | 0.483 | 22.5% | 27.6% | 0.808 | 0.802 |

Over the 30 random starts the held nDCG@10 has median 0.800 (0.798–0.802), and every start ends above the hand-tuned 0.777.

**The cost is the same from every start, and the weights are not.** All 32 runs end at a mean pair cost of 0.483, to three decimals. Two weights are pinned by the data: the summary's and the body's hardly vary between random starts. The other three are not, and for one of them the reason is exact. No judged page contains a query term in its math field, so every $x$ of that field is 0 and the derivative of every score with respect to the math weight is 0. So the math weight never leaves its starting value: 0.10 from the hand-tuned start, 1.00 from all ones, and a different value from each random start. Over the 30 random starts the title weight ends anywhere from 0.19 to 6.58 (median 1.06), and at 13.58 when started at 12, all with the same cost. For the title the data suggest a reason, though the run does not test it, and for the headings this page offers none. A query term occurs in the title in 34% of the judged pages, and at the hand-tuned weights such a term has $T_t/(k_1 + T_t) = 0.974$ (IQR 0.958–0.983) at the median: close to its ceiling, where, as Problem 4 below computes, the derivative is small. The site's title bonus and its rule for exact title matches play no part here: the title bonus or the exact-title rule applies to 1 of the 1,199 judged pages. What the judgments do determine is a ratio: the summary should count about 5.3 times as much as the body, where the hand-tuned weights count them equally. A learned weight is meaningful only as far as the cost depends on it, and here that holds even though the model is not linear.

**The fit improves, modestly, and not significantly.** On the tuning queries the share of misordered pairs falls from 24.8% to 22.5%. On the held queries nDCG@10 over the judged pages rises from 0.777 to about 0.80. The learned weights (from all ones) do better than the hand-tuned ones on 19 of the 31 held queries and worse on 12, and a paired randomization test on those 31 differences gives $p = 0.18$. Ranking the whole index and not only the judged pages, the held nDCG@10 goes from 0.771 to 0.790, with 0.789 (0.787–0.791) over the random starts and $p = 0.30$. (Over all 60 queries the hand-tuned weights score 0.753, with the search's correction of misspelled queries switched off. The weights learned from the hand-tuned start score 0.792 on the held queries, with 0.958 of their top ten judged.) That comparison is tilted against the learned weights: the share of the top ten that has a judgment falls from 0.984 to 0.942, because new weights bring up pages that were never pooled, and an unjudged page counts as not relevant. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] simulates this bias of pooled judgments on Cranfield, where systems outside the pool are scored partly on unjudged documents. Burges et al. (2005, §6.2) name the same effect on their own test set, where about 1% of documents were labeled.

**What the result does not show.** Four cautions keep this from being a recommendation to change the site's weights. There are 29 training queries. The differences on held queries are within what chance produces. Every judgment comes from the hand-tuned ranker's own top 20, so the learned weights were rewarded only for re-ordering those pages, and nothing here measures whether they find relevant pages that the hand-tuned weights miss. And the evaluation set's documentation, read in its current form on 22 December 2026 and so later than the judgments used here (`tools/search/eval/README.md`, "Known limits"), says that its queries were written by a model from page summaries, not by readers, and that "a variant that raises the summary field's weight would be favored by how they were written"; `model-judging-2026-11-14.md` there records that the skim judge, which graded all 1,199 pairs, read each page's "frontmatter, headings and the sections bearing on the need", while the full-read judge, which graded 150 of them again, read every page in full. Both would favor the summary field, which is the weight the learning raised. The same weights, applied to the set's 200 known-item queries, raise the mean reciprocal rank from 0.942 to 0.975 and success at rank 1 from 0.905 to 0.960, and the same documentation says those queries were written from each target's title, summary and headings. The learned weights may describe how the test was written as much as what readers want. What the case does show is the method: a pairwise cost, a per-document $\lambda$ and the derivative of a scoring function are enough to fit the parameters of a classical ranking formula to graded judgments, and starts that disagree show which parameters the judgments determine.

## What is proved here, what is cited, and what the experiments show

**Proved on this page.** The combination rule for pair probabilities. The closed form of the pair cost for any target and its minimum where model and target agree. That the cost of a pair of $I$ is positive, convex in the scores with second derivative $\sigma^2 P_{ij}(1 - P_{ij})$, and at least $\log 2$ for a misordered or tied pair, so that the total cost divided by $\log 2$ bounds the number of misordered pairs. That the cost has no minimizer when a linear model can order every pair. The gradient $\lambda_{ij}$, the factorization $\partial C/\partial\theta = \sum_a \lambda_a\, \partial s_a/\partial\theta$, that $\lambda_a = \partial C/\partial s_a$ and that the $\lambda_a$ of a query sum to zero. That for a linear model under plain gradient descent, $\sigma$ can be absorbed into the weights and the learning rate. The gradient of the BM25F score with respect to its field weights, and that scaling all field weights together is the same as changing $k_1$.

**Cited.** RankNet's motivation against ordinal regression, the consistency theorem for target probabilities, the authors' remark on Bradley–Terry, their argument for a cost that grows linearly, and all experimental results of Burges et al. (2005); from Burges (2010), the notation $S_{ij}$, the remark on inconsistent preferences, the report that factoring took training time from near quadratic to near linear in the list length, and that $\sigma$ makes no difference in MART and LambdaMART.

**Shown by the experiments.** On Cranfield, in one run, pair-by-pair and factored training gave rankings within 0.001 of each other, the factored run with 9.7 times fewer score gradients. On Cranfield's held-out queries, neither the linear model nor a two-layer net improved detectably on BM25, nor the net on the linear model, by paired tests on the first fold assignment; on MQ2008 the net did worse than the linear model on all 30 seeds. On this site's judgments, which cover only the hand-tuned BM25F's own top 20 for each query, learned field weights fit the held-out judgments somewhat better than the hand-tuned ones, by a margin that chance could produce. Only two of the five weights were determined by the data. These are observations on small collections with the features and settings stated.

## Terms used on this page

- **Pair set $I$.** The ordered pairs $(i, j)$ of one query's documents with $y_i > y_j$, the more relevant first.
- **Target probability $\bar P_{ij}$.** The probability, given by labels or measured, that $d_i$ should rank above $d_j$; 1 for every pair of $I$.
- **Score difference, log odds.** $\sigma(s_i - s_j)$, which RankNet reads as the log odds of $P_{ij}$.
- **$\lambda_{ij}$.** The derivative of a pair's cost with respect to the score of its first document; minus it is the derivative with respect to the second.
- **$\lambda_a$.** The sum of the $\lambda_{ij}$ of the pairs a document belongs to, with signs; equal to the derivative of the query's cost with respect to the document's score.
- **Score gradient.** The gradient of one document's score with respect to all the model's parameters; for a neural network, one backward pass.
- **Pair-by-pair and factored training.** Updating the parameters after each pair, against collecting the $\lambda_a$ of a query and updating once.
- **$\sigma$.** The steepness of RankNet's logistic function; for a linear model, the unit of the scores.

## Worked problems

The problems are the site's own, posed on small exact cases and on this page's data. `tools/experiments/ltr/ranknet.py` recomputes each answer.

**Problem 1 (lambdas by hand).** Three documents of a query have labels $y = (2, 1, 0)$ and current scores $s = (0.5, 1.5, 0)$. With $\sigma = 1$, compute the cost of each pair, the three $\lambda_a$, and say which way each score should move.

*Solution.* The costs are 1.3133, 0.4741 and 0.2014, and $\lambda = (-1.1086,\ 0.5486,\ 0.5600)$. The set $I$ is $\{(1, 2), (1, 3), (2, 3)\}$.

| Pair | $s_i - s_j$ | $C_{ij} = \log(1 + e^{-(s_i - s_j)})$ | $\lambda_{ij} = -1/(1 + e^{s_i - s_j})$ |
|---|---|---|---|
| (1, 2) | $-1$ | 1.3133 | $-0.7311$ |
| (1, 3) | 0.5 | 0.4741 | $-0.3775$ |
| (2, 3) | 1.5 | 0.2014 | $-0.1824$ |

Document 1 is the better member of two pairs: $\lambda_1 = -0.7311 - 0.3775 = -1.1086$. Document 2 is the worse member of (1, 2) and the better of (2, 3): $\lambda_2 = +0.7311 - 0.1824 = 0.5486$ (from unrounded values). Document 3 is the worse member of two pairs: $\lambda_3 = 0.3775 + 0.1824 = 0.5600$. Their sum is zero. A step taken in the scores themselves raises $s_1$ and lowers $s_2$ and $s_3$; a step in a model's parameters moves the scores through the shared parameters, as the section on the factorization shows. The misordered pair (1, 2) supplies most of the force on both of its documents. Document 3 is already last, yet it is pushed down slightly harder than document 2 (0.5600 against 0.5486), because the cost of a correctly ordered pair is not zero. The total cost is 1.9888, and $1.9888/\log 2 = 2.87$ bounds the one misordered pair.

**Problem 2 (counting pairs).** A query has 100 candidates: 5 with label 2, 15 with label 1 and 80 with label 0. Find $\lvert I \rvert$ and the number of score gradients one pass costs pair by pair and factored. Then do the same for 50 candidates of label 1 and 50 of label 0.

*Solution.* The first query has $\lvert I \rvert = 5 \times 95 + 15 \times 80 = 475 + 1{,}200 = 1{,}675$ pairs: each label-2 document is paired with the 95 documents below it, and each label-1 document with the 80 below it. A pair-by-pair pass costs $2 \times 1{,}675 = 3{,}350$ score gradients and a factored pass 100, a ratio of 33.5. The second query has $50 \times 50 = 2{,}500$ pairs, the most that 100 documents on two labels can have, and the ratio is $5{,}000/100 = 50 = n/2$.

**Problem 3 (a tied pair).** Two documents have the same label, and scores with $s_i - s_j = 1$. With $\sigma = 1$, compute the cost of the pair under the target $\bar P_{ij} = \tfrac{1}{2}$, the cost if the scores were equal, and $\lambda_{ij}$.

*Solution.* The cost is 0.8133, against 0.6931 at equal scores, and $\lambda_{ij} = 0.2311$. With $S_{ij} = 0$, $C_{ij} = \tfrac{1}{2}(s_i - s_j) + \log(1 + e^{-(s_i - s_j)}) = 0.5 + \log(1 + e^{-1}) = 0.5 + 0.3133 = 0.8133$. At equal scores it is $\log 2 = 0.6931$, the minimum. The gradient is $\lambda_{ij} = \tfrac{1}{2} - \frac{1}{1 + e^{1}} = 0.5 - 0.2689 = 0.2311$, positive, so descent lowers $s_i$ and raises $s_j$: the tied pair is pulled together.

**Problem 4 (a BM25F gradient).** A query has one term with idf 2. A page has $x = 1$ in the title field and $x = 3$ in the body, and nothing in the other fields. With title weight 12, body weight 1 and $k_1 = 1.2$, compute the term's score and its derivatives with respect to the two weights. Which weight would descent change more if this page had $\lambda_a = -1$, first for descent on the weights themselves, then for descent on the log-weights $\theta_f = \log w_f$ that the field-weight experiment uses?

*Solution.* The score is 1.8519, and the derivatives are 0.0091 for the title weight and 0.0274 for the body weight. The pseudo frequency is $T = 12 \times 1 + 1 \times 3 = 15$, so the score is $2 \times 15/16.2 = 1.8519$, close to its ceiling of 2. The common factor of the derivatives is $\mathrm{idf} \cdot k_1/(k_1 + T)^2 = 2 \times 1.2/16.2^2 = 0.009145$. Multiplying by $x$ gives $0.0091$ for the title and $0.0274$ for the body. With $\lambda_a = -1$, descent on the weights adds $\eta \times 0.0091$ to the title weight and $\eta \times 0.0274$ to the body weight: the body moves three times as much, because the page has three times the normalized frequency there. On the log-weights the answer reverses. Since $\partial s/\partial\theta_f = w_f\,\partial s/\partial w_f$, the derivatives become $12 \times 0.009145 = 0.1097$ for the title and $1 \times 0.0274 = 0.0274$ for the body. Descent moves the title's log-weight four times as much as the body's, and since the title weight is twelve times larger, it changes by more in absolute terms too (to first order, $w_f$ changes by $w_f$ times the change in $\theta_f$: $\eta \times 1.317$ for the title against $\eta \times 0.0274$ for the body). Both derivatives are small because the term is nearly saturated; at $T = 1$ the common factor would be $2.4/2.2^2 = 0.496$, fifty-four times larger. A term that is already near its ceiling tells the weights almost nothing.

## A pairwise cost sees the model only through score differences

RankNet's cost sees a model only through its scores, and the scores only through their differences. The first fact gives the factorization: since the parameters reach the cost through one score per document, the sum over pairs collapses into one $\lambda_a = \partial C/\partial s_a$ per document, and a training pass costs one score gradient per document instead of two per pair, 9.4 times fewer on Cranfield. The second fact accounts for what training cannot set. A shift of every score changes nothing, so the $\lambda_a$ of a query sum to zero. For a linear model under plain gradient descent, $\sigma$ only sets the unit of the scores. When a linear model can order every pair, the cost keeps rewarding larger differences and has no minimizer, as the four abstracts showed. A field weight that moves no score difference, like this site's math weight, never leaves its start. What the cost does bound is the number of misordered pairs, and it bounds them without tracking them: on the four abstracts the pair (285, 390) was misordered again from step 6 to step 3,908 while the cost fell.

Every pair counts the same in this cost, wherever its documents stand in the list, while the measures a search engine is judged by count the top of the list far more. [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]] keep the $\lambda$s, scale each pair's by the change in nDCG its swap would cause, and derive LambdaMART's Newton step in each leaf of a boosted tree. [[listwise-losses|Listwise Losses]] builds the Plackett-Luce model of whole rankings, whose probability for any one pair is RankNet's $P_{ij}$ with $\sigma = 1$, and derives ListNet and ListMLE from it. [[ranking-svm|Ranking SVM]] trains on the same pairs with the hinge in place of the logistic cost and compares the two on Cranfield and MQ2008. [[learning-from-clicks|Learning from Clicks]] bounds a propensity-weighted estimate from clicks by a weighted form of RankNet's pair cost and trains on simulated clicks.

## References

- Burges, C. J. C. (2010). *From RankNet to LambdaRank to LambdaMART: An overview*. Microsoft Research Technical Report MSR-TR-2010-82.
- Burges, C., Shaked, T., Renshaw, E., Lazier, A., Deeds, M., Hamilton, N., and Hullender, G. (2005). Learning to rank using gradient descent. In *Proceedings of ICML 2005*, 89–96.
- Qin, T., and Liu, T.-Y. (2013). Introducing LETOR 4.0 datasets. arXiv:1306.2597.
