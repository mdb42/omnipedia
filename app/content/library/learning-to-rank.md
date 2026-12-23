---
title: Learning to Rank
summary: Learning a ranking function from judged queries instead of designing it by hand. The textbook's two-feature example worked as a classifier; why ranking is better posed as ordering within a query; the pointwise, pairwise and listwise approaches, with the Ranking SVM, RankNet and ListNet losses, RankNet's gradient derived, LambdaRank's nDCG-weighted gradients and LambdaMART's boosted trees; an experiment on Cranfield in which four learned linear combinations of eight retrieval features barely improve on BM25, with query 185 traced; and where learning to rank pays off, up to neural re-rankers. Five worked problems.
tags: information retrieval, learning to rank, machine learning, ranking
parent: text-classification
---

Learning to rank fits a scoring function to judged queries: each query-document pair is a vector of features, and sorting by the learned score should put more relevant documents first. Its losses come in three families: pointwise (each pair alone, as in classification), pairwise (Ranking SVM and RankNet penalize misordered pairs within a query) and listwise (ListNet). LambdaRank and LambdaMART weight each pair by the change in nDCG its swap would cause. On Cranfield, four linear rankers over eight features re-ranked BM25's top 100 in 5-fold cross-validation with 30 fold assignments: they gained 0.007 to 0.009 in median MAP over BM25's 0.307, none significantly on the first assignment, and fitted to all 225 queries reached at most 0.316. Limits: one small collection, linear models, term-matching features only.

Cranfield query 185 asks for *experimental studies on panel flutter*. [[okapi-bm25|BM25]] ranks the collection's abstracts for it with an average precision of 0.784 and puts abstract 766, which is relevant, third. Other evidence points elsewhere. Abstract 864, *status of flutter of flat and curved panels*, is not relevant, yet its short title holds both *panel* and *flutter*, and [[tf-idf|TF-IDF]] with cosine normalization ranks it first, as [[rank-fusion|Rank Fusion]] reports. Abstract 766 has the two words in a long title about thermal stress and buckling. A title match, a short abstract, query words side by side: each is evidence, and how much each should count against the others is a weight someone has to choose. The two datasets Yahoo! released from its web search engine describe each query-document pair by 519 or 596 such features, 700 different ones in all (Chapelle and Chang, 2011, §1 and Table 2). A formula built by hand over the first set alone would need 519 weights, each chosen by someone. Learning to rank sets them from judged queries instead.

**Learning to rank** is the use of supervised machine learning to build a ranking function. Each query-document pair is described by a vector of **features**, numbers computed from the query, the document or both. A model is trained on queries whose documents have been judged, and it learns to score pairs so that sorting by score puts the more relevant documents first. Manning, Raghavan and Schütze (2008, §15.4) introduce the idea in their chapter on support vector machines, as an application of classification. [[zones-and-weighted-zone-scoring|Zones and Weighted Zone Scoring]] already learned one such combination from judgments, the weights of a document's zones (§6.1.2).

This page assumes linear classifiers and the support vector machine's margin as [[vector-space-classification|Vector Space Classification]] presents them, held-out testing as [[classification-evaluation|Evaluating Classifiers]] presents it, and [[ndcg|nDCG]]. It is the library's overview of learning to rank: the home of the textbook's two-feature example, the three approaches and the Cranfield experiment. Each method it names is derived in full in [[learning-to-rank-methods|Learning to Rank Methods]]. It follows Manning, Raghavan and Schütze (2008, §§15.4–15.5), Liu (2009, §1.2.3), Burges (2010) and the original papers. The Cranfield numbers and the worked problems' arithmetic are computed by `tools/experiments/cranfield/ltr_example.py` in the site's repository, and the figures by `tools/figures/learning-to-rank.py`.

## Ranking as classification: the textbook's two features

The simplest way to learn a ranking function is to train a classifier of relevance and sort by its score. Manning, Raghavan and Schütze (2008, §15.4.1, Table 15.3) work it with two features for each query-document pair:

- $\alpha$, the vector space [[cosine-similarity|cosine score]] of the document for the query;
- $\omega$, the width of the smallest window of text that contains all the query terms. The textbook notes that query term proximity is often a strong sign that a document is on topic, especially for longer documents and on the web, and that the window gives an implementation of implicit phrases.

The table below gives the seven judged pairs:

| Query | Document | $\alpha$ | $\omega$ | Judgment |
|---|---|---|---|---|
| linux operating system | 37 | 0.032 | 3 | relevant |
| penguin logo | 37 | 0.020 | 4 | nonrelevant |
| operating system | 238 | 0.043 | 2 | relevant |
| runtime environment | 238 | 0.004 | 2 | nonrelevant |
| kernel layer | 1741 | 0.022 | 3 | relevant |
| device driver | 2094 | 0.030 | 2 | relevant |
| device driver | 3191 | 0.027 | 5 | nonrelevant |

Coding relevant as 1 and nonrelevant as 0, we look for a linear score

$$\mathrm{Score}(d, q) = a\,\alpha + b\,\omega + c$$

that is high for the relevant examples and low for the others, and then a threshold $\theta$ that separates them (§15.4.1). The points where the score equals $\theta$ form a line in the $(\alpha, \omega)$ plane, so this is the linear classification problem of [[vector-space-classification|Vector Space Classification]], with query-document pairs in place of documents.

**Example (the signs of the weights, and a line that works).** The weight $a$ should be positive and $b$ negative, because a higher cosine and a narrower window both indicate relevance. One line that works, found by inspection rather than by training, is $100\,\alpha - \omega = -1$. Scored by $100\,\alpha - \omega$, the relevant examples get $+0.2$, $+2.3$, $-0.8$ and $+1.0$, and the nonrelevant ones $-2.0$, $-1.6$ and $-2.3$. Every relevant example is above $-1$ and every nonrelevant one below it.

{{figure: textbook-line.svg | The seven training examples of the textbook's Table 15.3, with relevant pairs as circles and nonrelevant pairs as crosses. Notice that the dashed line, 100 times the cosine minus the window width equals -1, has every relevant pair on the side of high cosine and narrow window. Pairs from different queries share the plane, although only pairs from the same query are ever ranked against each other.}}

To rank, the threshold is dropped and documents are sorted by score. The textbook calls this ordering by "the confidence of a two-class classifier in its relevance decision" and notes that it "is sometimes used in practice" (§15.4). Just before, it warns that the classification approach is "not necessarily best", and §15.4.2 gives the alternative, ranking as ordering.

## Why ranking is not classification

A classifier of relevance asks more than a ranking needs. In the textbook's table, document 3191, nonrelevant for *device driver*, has a higher cosine (0.027) than document 1741, relevant for *kernel layer* (0.022). A classifier must put both on one scale of relevance, so the cosine alone cannot classify both correctly. A ranking never compares them: they answer different queries and never appear in the same list. Only one pair in the table is ever ranked, the two *device driver* documents, 2094 (relevant) and 3191 (nonrelevant).

The textbook calls ranking an **ordinal regression** problem: the goal is an ordering of the documents for each query, not a label for each pair (§15.4.2). That changes the problem in two ways, which the textbook names. It adds power, since a document need only be compared with the other candidates for the same query instead of being "mapped to a global scale of goodness". It also weakens the problem, since only a ranking is required, not an absolute measure of relevance. Worked Problem 2 below builds a case of the second: eight examples that no line can classify, all of whose within-query pairs one linear score orders correctly.

Joachims (2002, §4) adds two reasons from retrieval practice. Nonrelevant documents are a large majority, so a learner will typically reach its highest accuracy by always answering "nonrelevant", wherever the relevant documents are ranked. And clicks in a search log, which are abundant and cheap to record (abstract), give relative judgments, not absolute ones: a user who skips the second result and clicks the third says that the third looked better than the second, not that it is relevant (§2.2). The measures that matter, such as [[ndcg|nDCG]] and [[mean-average-precision|average precision]], also reward the top of the list far more than the bottom, and relevance judgments are often graded, as Cranfield's are.

Liu (2009, §1.2.3) groups the training methods into three approaches, by what one training example is and so by what the loss can see. The table gives his grouping, with the methods this page treats:

| Approach | One training example | What the loss cannot see, in Liu's account | Methods on this page |
|---|---|---|---|
| Pointwise | One query-document pair, with its label (as regression, classification or ordinal regression) | That documents belong to the same query; their positions in the ranked list | Logistic regression on Cranfield |
| Pairwise | Two documents for the same query, with which should rank higher | Where the two documents fall in the final list; which pairs come from the same query | Ranking SVM, RankNet; LambdaRank, which adds positions through its gradient |
| Listwise | The whole candidate list for a query | No limit of this kind is named; the loss is defined on the list | ListNet |

Liu calls the limits in the third column intuitive, given that most retrieval measures are computed per query and weight positions. All three approaches train the same kind of model, a function $f(\mathbf{x})$ that gives a score to a feature vector $\mathbf{x}$. They differ in the loss that training minimizes, and so in which errors the trained model is most willing to make.

## Pairwise learning: Ranking SVM and RankNet

Pairwise methods turn each pair of documents for the same query, one judged more relevant than the other, into a training example, and penalize a model that scores the less relevant one higher.

**Ranking SVM.** For documents $d_i$ and $d_j$ with feature vectors $\psi(d_i, q)$ and $\psi(d_j, q)$, form the difference

$$\Phi(d_i, d_j, q) = \psi(d_i, q) - \psi(d_j, q).$$

If $d_i$ was judged more relevant, the model should satisfy $\mathbf{w}^{\mathsf{T}} \Phi(d_i, d_j, q) > 0$. The ranking SVM, which Cao et al. (2007, §1) credit to Herbrich and colleagues, finds $\mathbf{w}$ by minimizing $\tfrac{1}{2}\mathbf{w}^{\mathsf{T}}\mathbf{w} + C \sum \xi_{i,j}$ subject to $\mathbf{w}^{\mathsf{T}}\Phi(d_i, d_j, q) \ge 1 - \xi_{i,j}$ and $\xi_{i,j} \ge 0$ for every such pair (Manning, Raghavan, and Schütze, 2008, eqs. 15.18 to 15.20). Every symbol carries a meaning over from the support vector machine:

- $\mathbf{w}$ is the weight vector of the linear scoring function $f(\mathbf{x}) = \mathbf{w}^{\mathsf{T}}\mathbf{x}$, one vector for all queries. Since $\mathbf{w}^{\mathsf{T}}\Phi(d_i, d_j, q) = f(\psi(d_i, q)) - f(\psi(d_j, q))$, the constraint asks the more relevant document to outscore the other by at least 1.
- $\xi_{i,j} \ge 0$ is the **slack variable** of the pair, the amount by which the pair falls short of that requirement. Pairs are formed within each query, and the sum runs over every judged pair of every training query; Joachims (2002, §4.1) writes $\xi_{i,j,k}$, with $k$ the query. The slack is zero for a pair ordered correctly with room to spare, and at the optimum it exceeds 1 for a pair ordered wrongly.
- $C > 0$ is the cost charged for each unit of slack. A large $C$ insists on ordering the training pairs correctly, and a small $C$ accepts some misordered pairs in exchange for a smaller $\mathbf{w}$.
- $\tfrac{1}{2}\mathbf{w}^{\mathsf{T}}\mathbf{w}$ is half the squared length of $\mathbf{w}$. Making it small makes the margin $2/\lVert \mathbf{w} \rVert$ wide.

This is the soft-margin problem stated in [[vector-space-classification|Vector Space Classification]] and derived, with the margin $2/\lVert \mathbf{w} \rVert$, in the library's [[support-vector-machines|Support Vector Machines]]. The training points are the difference vectors, one for each pair, written with the more relevant document first so that every label is $+1$. There is no intercept, because an intercept added to both scores would cancel in their difference: it is a two-class SVM on difference vectors. [[support-vector-machines|Support Vector Machines]] derives the dual of the separable problem, the soft-margin dual in a worked problem, and the equivalent hinge-loss formulation. In the textbook's table, the one usable pair gives $\Phi = (0.030 - 0.027,\ 2 - 5) = (0.003, -3)$, and the line $100\,\alpha - \omega = -1$ scores it $100 \times 0.003 + 3 = 3.3 > 0$, ranking the pair correctly.

Joachims (2002) trained a ranking SVM on preferences derived from the results that users clicked in a meta-search engine's logs, in place of expert judgments; the textbook notes that the classification approach otherwise depends on relevance assessments "made by experts" (§15.4.1). [[ranking-svm|Ranking SVM]] proves the reduction to difference vectors, solves the problem exactly on small cases, and works through those preferences from clicks.

**RankNet.** Burges and colleagues (2005) gave the pairwise idea a probabilistic loss, trained by gradient descent. The model scores two documents, $s_i = f(\mathbf{x}_i)$ and $s_j = f(\mathbf{x}_j)$, and the difference becomes the probability that $d_i$ should rank above $d_j$:

$$P_{ij} = \frac{1}{1 + e^{-\sigma (s_i - s_j)}},$$

where $\sigma$ sets the steepness of the sigmoid. The loss is the cross entropy between $P_{ij}$ and the target probability $\bar P_{ij}$, which is 1 if $d_i$ was judged more relevant:

$$C_{ij} = -\bar P_{ij} \log P_{ij} - (1 - \bar P_{ij}) \log (1 - P_{ij}).$$

For a pair with $d_i$ more relevant, $\bar P_{ij} = 1$, the second term vanishes, and the loss is

$$C_{ij} = -\log P_{ij} = \log \frac{1}{P_{ij}} = \log\big(1 + e^{-\sigma(s_i - s_j)}\big)$$

(Burges, 2010, §2). The loss equals $\log 2$ when the two scores are equal and falls toward 0 as $s_i$ pulls ahead. It grows linearly when the pair is misordered, since $\log(1 + e^{x})$ is close to $x$ for large $x$. Its derivative with respect to the score $s_i$ follows from the chain rule. Writing $\Delta = s_i - s_j$,

$$\lambda_{ij} = \frac{\partial C_{ij}}{\partial s_i} = \frac{1}{1 + e^{-\sigma \Delta}} \cdot \big( -\sigma\, e^{-\sigma \Delta} \big) = \frac{-\sigma\, e^{-\sigma \Delta}}{1 + e^{-\sigma \Delta}} = \frac{-\sigma}{1 + e^{\sigma (s_i - s_j)}},$$

where the last step multiplies numerator and denominator by $e^{\sigma \Delta}$. The loss depends on the scores only through $\Delta$, and $\partial \Delta / \partial s_j = -1$, so $\partial C_{ij} / \partial s_j = -\lambda_{ij}$. Burges (2010, §2.1) describes the $\lambda$s as arrows, or forces, attached to the documents. Each document collects one from every pair it belongs to, and the sum says how far and in which direction its score should move. [[ranknet|RankNet]] derives the cost for any target and proves that the forces factor into one lambda per document.

**One loss in two shapes.** Chapelle and Chang (2011, §2) write the pairwise methods in one form: sum, over the pairs of each query in which $d_i$ has the higher label, a function $\phi$ of the score difference $f(\mathbf{x}_i) - f(\mathbf{x}_j)$. Ranking SVM takes the hinge, $\phi(t) = \max(0, 1 - t)$, and RankNet the logistic loss, $\phi(t) = \log(1 + e^{-t})$; the SVM adds its penalty on $\lVert \mathbf{w} \rVert$, and RankNet's $\phi$ here is the case $\sigma = 1$. Apart from that penalty, the two methods differ only in how they charge a pair. The hinge charges nothing once a pair is ordered with a margin of 1, and RankNet's loss is never exactly zero, so it keeps pushing correctly ordered pairs apart, a little. Worked Problem 3 computes both on the *device driver* pair. Neither charge depends on where in the ranking the pair sits.

## Weighting pairs by their effect on nDCG: LambdaRank and LambdaMART

RankNet minimizes a smooth stand-in for the number of misordered pairs, and the measures people care about count errors differently. nDCG and average precision change only when two documents swap places, so as functions of the scores they are everywhere either flat or discontinuous, and gradient descent cannot use them directly (Burges, 2010, §3).

Here is the mismatch in numbers. Take ten documents for a query with one relevant document at rank 1 and another at rank 10, and binary gains with the logarithmic discount of [[ndcg|nDCG]]. The ranking's nDCG is $(1 + 1/\log_2 11)/(1 + 1/\log_2 3) = 1.289/1.631 = 0.790$. Moving the first relevant document from rank 1 to rank 3 creates two misordered pairs and lowers nDCG to $(1/\log_2 4 + 1/\log_2 11)/1.631 = 0.484$. Moving the second from rank 10 to rank 4 fixes six misordered pairs and raises nDCG only to $(1 + 1/\log_2 5)/1.631 = 0.877$. Counted in pairs, the second move is three times as large as the first; counted in nDCG, the first matters far more. Burges's schematic example makes the same point (2010, Figure 1): a change that reduces the pairwise errors from thirteen to eleven, by moving the top relevant document down three places and the bottom one up five, is not what a top-weighted measure wants.

**LambdaRank** (Burges, Ragno, and Le, 2006) writes down the gradient it wants instead of deriving it from a loss. The form it settled on was found by trial. The authors tried ten functions for the force on a document, among them step potentials, spring models and finite-difference estimates of the nDCG gradient, and kept the one that did best on their web validation data: RankNet's gradient scaled by the nDCG gained by swapping the two documents (§6.2). In RankNet's notation, with every other document left in place,

$$\lambda_{ij} = \frac{-\sigma}{1 + e^{\sigma (s_i - s_j)}}\, \big|\Delta \mathrm{NDCG}_{ij}\big|$$

(Burges, 2010, §4.1 and §7). A misordered pair near the top of the current ranking now pushes much harder than one far down: in the ten-document example, Worked Problem 4 finds the factor for the pair at ranks 1 and 2 about 31 times that for the pair at ranks 9 and 10. Burges (2010, §4.1) reports that the authors showed empirically that such a model optimizes nDCG directly, and that replacing nDCG by another measure, such as MRR or MAP, adapts the method to that measure. The size of the effect depended on the data. LambdaRank clearly beat RankNet on artificial data built to remove feature and label noise, but on an intranet dataset of 400 queries its higher mean nDCG was not significant at 95% confidence, which the authors give as a case where larger datasets are needed to see a difference, adding that more powerful statistical tests might also find one (Burges, Ragno, and Le, 2006, §6.3.2). [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]] derives $\lvert \Delta \mathrm{NDCG}_{ij} \rvert$, the cost these gradients come from when the ranks are held fixed, and LambdaMART's Newton step in each leaf, with one boosting round by hand.

**LambdaMART** combines the same $\lambda$ gradients with gradient-boosted regression trees, a model built by adding small trees, each fitted to the current gradients (Wu, Burges, Svore, and Gao, 2010; Burges, 2010, §7; see [[boosting|Boosting]]). A sum of trees is not linear in the features: a tree that splits on one feature and then on another gives a score in which the effect of one feature depends on the value of the other, which a weighted sum cannot represent. A linear combination of twelve rankers, eight of them LambdaMART models, won Track 1 of the 2010 Yahoo! Learning to Rank Challenge (Chapelle and Chang, 2011, §6.2; Burges, 2010, §1). PubMed's Best Match ranking, described in [[search-in-professional-domains|Search in Professional Domains]], re-ranks the top 500 of BM25's candidates with LambdaMART trained on relevance derived from PubMed's search logs (Fiorini et al., 2018).

## Listwise learning: ListNet

The listwise approach defines the loss on the whole candidate list of a query. **ListNet** (Cao et al., 2007) turns a list of scores into a probability distribution over which document is ranked first. The conference paper defines a top $k$ probability, the probability that $k$ given documents fill the first $k$ ranks in a given order (§4.2), and runs ListNet with $k = 1$ (§5). The technical report version of the paper (MSR-TR-2007-40, §4.2) calls that case the **top one probability**, the probability that a document is ranked first. With an exponential transformation of the scores it is

$$P_s(j) = \frac{e^{s_j}}{\sum_{k} e^{s_k}}.$$

The judged relevance labels $y_j$ are turned into a distribution $P_y(j)$ the same way, and the loss is the cross entropy between them, $-\sum_j P_y(j) \log P_s(j)$. A model whose scores put the most probability on the most relevant documents has a low loss. With only two documents for a query the listwise loss becomes RankNet's pairwise loss, as Cao et al. note (§5). On this page's reading, the listwise loss extends the pairwise one rather than replacing it.

Cao et al. compared ListNet with three pairwise methods, Ranking SVM, RankBoost and RankNet, on three retrieval datasets, with results averaged over five trials and no significance tests reported (§6). ListNet outperformed RankNet and RankBoost on every measure on all three. Ranking SVM could be run on only two of them, because the third was too large for their SVM tool: ListNet beat it on every measure on one and on most measures on the other. The authors propose a cause: in the pairwise approach the number of pairs varies greatly from query to query, so the trained model may be biased toward the queries with the most pairs, while a listwise loss counts each query once. They found the skew in all three datasets and say it "appears to be one of the reasons" for ListNet's higher scores (§6.3). [[listwise-losses|Listwise Losses]] builds these probabilities from the Plackett-Luce model of permutations and derives ListNet and ListMLE with their gradients.

## An experiment on Cranfield

The textbook's example has seven pairs. Cranfield has 225 judged queries, enough to train and test a small learned ranker on real judgments. The experiment follows the usual two-stage design: BM25 retrieves the top 100 abstracts for each query, a learned model re-orders them, and the documents below rank 100 keep BM25's order. The top 100 hold 1,114 of the collection's 1,612 relevant query-document pairs, 69%, so no re-ranker can reach the rest. Seven queries have no relevant abstract in their top 100.

### Eight features for each candidate

Every candidate is described by eight features, the first four of them the retrieval scores of [[vector-space-model|The Vector Space Model]] and [[probabilistic-retrieval|Probabilistic Retrieval]]:

1. [[okapi-bm25|BM25]] ($k_1 = 1.2$, $b = 0.75$);
2. [[tf-idf|TF-IDF]] cosine (lnc.ltc);
3. the [[binary-independence-model|Binary Independence Model]] without relevance information;
4. [[language-models-for-retrieval|query likelihood]] with Dirichlet smoothing, $\mu = 200$;
5. BM25 over the title alone, a crude stand-in for the field weighting of [[bm25f|BM25F]];
6. coverage, the fraction of the query's distinct terms that the abstract contains;
7. proximity, the reciprocal of the smallest distance in tokens between two different query terms, a version of the textbook's window width;
8. the logarithm of the abstract's length.

Each feature is rescaled to run from 0 to 1 within each query's candidates, because raw scores such as BM25's differ greatly between queries and only comparisons within a query matter. [[features-for-ranking|Features for Ranking]] catalogs the features of the LETOR benchmark and proves what such normalization can and cannot change.

Before any learning, each feature alone can re-rank the candidates. The table gives the mean average precision over all 225 queries of each single-feature ranking, rounded to three decimals:

| Feature alone | MAP |
|---|---|
| BM25 | 0.307 |
| proximity | 0.299 |
| TF-IDF | 0.294 |
| query likelihood | 0.287 |
| title BM25 | 0.277 |
| BIM | 0.229 |
| coverage | 0.228 |
| length (shortest first) | 0.101 |

### Four learned linear rankers

All four models are linear, $f(\mathbf{x}) = \mathbf{w}^{\mathsf{T}}\mathbf{x}$, trained by gradient descent with a small penalty on the size of $\mathbf{w}$:

- **pointwise**: [[logistic-regression|logistic regression]] on relevant versus nonrelevant, with the classes weighted equally, ranking by the predicted score;
- **RankNet**: the pairwise loss above, $\sigma = 1$, over every pair of candidates with different relevance grades;
- **LambdaRank**: the same, with each pair's gradient multiplied by $|\Delta \mathrm{nDCG@10}|$;
- **ListNet**: the top one cross entropy, with targets from the graded labels.

The graded labels use the gains of the [[ndcg|nDCG]] article (4 for Cranfield's grade 1 down to 1 for grade 4). Each model was evaluated by 5-fold [[cross-validation|cross-validation]] over queries: trained on four fifths of the queries and tested on the rest, five times, so that every query is ranked by a model that never saw its judgments. The assignment of queries to folds is random, so the whole procedure was repeated with 30 seeded assignments.

{{figure: cranfield-runs.svg | Mean average precision on held-out queries for the four learned rankers, one dot for each of 30 random assignments of queries to folds, with the median as a bar. Notice how close all four are to each other and to BM25 alone, the dashed line: the learned combinations gain less than 0.01.}}

The table gives each ranker's held-out MAP and nDCG@10, and a per-query comparison with BM25:

| Ranker | MAP, median of 30 (IQR) | nDCG@10, median (IQR) | Improved / harmed vs. BM25 | $p$ |
|---|---|---|---|---|
| BM25 alone | 0.307 | 0.368 | | |
| Pointwise | 0.314 (0.313–0.314) | 0.385 (0.384–0.385) | 130 / 78 | 0.26 |
| RankNet | 0.314 (0.313–0.315) | 0.384 (0.383–0.384) | 126 / 84 | 0.49 |
| LambdaRank | 0.314 (0.314–0.315) | 0.382 (0.382–0.384) | 128 / 79 | 0.14 |
| ListNet | 0.315 (0.315–0.316) | 0.385 (0.384–0.386) | 130 / 77 | 0.16 |

IQR is the interquartile range over the 30 fold assignments. The counts and $p$ values are for the first fold assignment, from a two-sided paired randomization test on per-query average precision with 20,000 random sign assignments (see [[significance-testing|Comparing Systems with Significance Tests]]). Every learned ranker gained 0.007 to 0.009 in median MAP and 0.014 to 0.017 in median nDCG@10, and none of the gains in average precision was significant on the first fold assignment. The four training objectives made almost no difference. LambdaRank, the one that weights its gradients by nDCG@10, had the lowest median nDCG@10 of the four, 0.003 below the highest, with an IQR that overlaps RankNet's; on the site's reading this is no evidence against it on 225 queries, fewer than the 400 on which its gain over RankNet was not significant in the original experiments.

**Example (why eight signals gain so little).** On the site's reading, the learned rankers gain so little because the eight signals say nearly the same thing. Seven of them are computed from which query terms an abstract contains, how often, and where, and over all candidates BM25's correlation with TF-IDF is 0.89 and with query likelihood 0.83. A further test uses the training queries themselves. Trained and scored on all 225 queries, with no held-out data at all, the four rankers reached MAP 0.314 to 0.316. Scoring a model on the queries it was fitted to is optimistic, so about 0.316 is the most that more judged queries of the same kind could be expected to give these models: by this check the limit lies in the features, the linear form or the losses, not in the number of judged queries, and since the four losses land within 0.002 of each other in median MAP, the site reads it as the features and the linear form. The textbook observes that machine learning, at the time of writing, was very good at weighting features in a linear combination but not at inventing nonlinear scalings, such as the logarithm of term frequency or IDF, which remained "the domain of human feature engineering" (§15.4.2). BM25 already carries such scalings. A signal of a different kind changes the picture: in [[hybrid-retrieval|Hybrid Retrieval]], fusing BM25 with a dense retriever, which errs on different abstracts, raises nDCG@10 on the same 225 queries by about 0.05 over BM25, whether by reciprocal rank fusion or by a weighted sum of scores tuned with cross-validation.

### Reading the weights

The learned weights describe the combination, not the value of each feature on its own. Fitted on all 225 queries, the pointwise model's weights were BM25 +2.08, title BM25 +2.17, TF-IDF +1.46, BIM +0.62, proximity +0.56, query likelihood −0.48, coverage −0.57 and length +0.01. RankNet's had the same signs, except for a small negative weight on length (−0.11), and gave query likelihood −2.01 and coverage −1.11.

**Example (a negative weight is not evidence against relevance).** It would be tempting to read the negative weight on query likelihood as a finding that the score indicates *non*-relevance. That reading is wrong. Query likelihood alone ranks better than all but three features. Its correlation with BM25 over all candidates is 0.83, and with TF-IDF 0.87. When features are strongly correlated, a linear model can trade weight between them almost freely, and on the site's reading the negative weights correct for counting the evidence the features share more than once.

### Query 185: a weight that helps on average hurts one query

Learned rankers are judged on average, and individual queries can lose. For query 185, the RankNet model that held it out in the first fold assignment re-ranked BM25's list to an average precision of 0.511, against BM25's 0.784.

The RankNet model fitted on all queries gives the same average precision on query 185, and its scores can be traced. Abstract 864, which BM25 ranks 8th, rises to 1st, and abstracts 285 and 15, both relevant at Cranfield's lowest grade, 4, rise from 12th to 4th and from 14th to 8th. Relevant abstracts 857, 1008, 766 and 858 fall from 2nd to 6th, 6th to 14th, 3rd to 12th and 5th to 10th. Proximity is no help: two different query terms stand side by side somewhere in every abstract of the new top ten, so the feature is 1.0 for all of them.

Two kinds of weight do the work. Title BM25 (weight +2.37) favors short titles that hold both words. Its normalized value is 0.68 to 1.00 for the other nine abstracts of the new top ten, against 0.51 for 858 and 0.50 for 766, whose titles are long (with the spacing of the numbers normalized, "experimental investigation at mach number of 3.0 of effects of thermal stress and buckling on flutter characteristics of flat single-bay panels of length-width ratio 0.96", for 766). The negative weights on query likelihood and coverage then favor abstracts that match less of the query. Abstract 864 scores 5.623 against 5.600 for abstract 856, which is relevant, although 856 leads on BM25 (normalized 1.00 against 0.62) and on title BM25 (1.00 against 0.79): 864 makes up the difference on query likelihood (0.50 against 1.00) and coverage (0.33 against 1.00), where a lower value costs less under a negative weight, and on TF-IDF (1.00 against 0.85), the one score that ranks it first. Computed from the unrounded weights and features, the differences in contribution (864 minus 856) are −1.269 for BM25, −0.291 for BIM and −0.488 for title BM25, against +1.002 for query likelihood, +0.741 for coverage, +0.254 for TF-IDF and +0.076 for length: without TF-IDF, 864 would lose. Abstract 864, 35 tokens long, contains only two of the query's four stemmed terms, *panel* and *flutter*, where 856 contains all four. On the site's reading, both kinds of weight help on average, because titles usually state a paper's subject and correlated scores overcount shared evidence; on this query they reward an abstract for matching less of it.

## Where learning to rank pays off

On Cranfield, learning had little to work with: few features, all variations on term matching, a small number of judged queries, and a linear model. The settings in which learning to rank became standard differ on each count.

- **Many and different signals.** Web search combines text matches over many fields with link-based authority such as [[pagerank|PageRank]], freshness, and the behavior of past users (see [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]]). Such signals are not variations on one another, and no model of term matching says what weight each deserves.
- **Much more training data.** The two datasets released for the Yahoo! challenge held about 36,000 queries and 883,000 documents, described by 700 different features (Chapelle and Chang, 2011, §1). Logs of clicks supply preferences at a far larger scale, although clicks are biased toward the top of the ranking, as [[online-evaluation|Online Evaluation]] shows; [[learning-from-clicks|Learning from Clicks]] derives a training loss that corrects for the bias.
- **Nonlinear models.** Gradient-boosted trees such as LambdaMART can represent interactions between features that a linear model cannot. In the Yahoo! challenge all the winners used decision trees and ensemble methods (Chapelle and Chang, 2011, §6.2), and the differences between the winners were very small (§1): Track 1's first and second entries scored 0.46861 and 0.46786 in expected reciprocal rank, the measure that ranked the entries (Table 7).

The textbook tells the history of the idea as one of shortages. It names work by Wong and colleagues, by Fuhr and by Gey, between 1988 and 1994, as the pioneers, but "limited training data and poor machine learning techniques meant that these pieces of work achieved only middling results" (§15.5). Writing in 2008, it saw machine learning knowledge, training collections and computing power coming together only "very recently", and expected the use of learned ranking to grow, because hand tuning "has to be done again for each new document collection and class of users" (§15.4.2).

### Neural re-rankers

The same two-stage design can end in a neural network that reads the query and the document text together. Nogueira and Cho (2019, §2) fine-tuned the pretrained language model BERT as a binary classifier of relevance, trained with a cross-entropy loss and applied to each passage independently, and used it to re-rank the passages that BM25 retrieved. At the time of the paper it was the top entry on the MS MARCO passage leaderboard, ahead of the previous state of the art by 27% (relative) in MRR@10, and the state of the art on TREC-CAR (abstract; §3.3). The model is pointwise, the simplest of the three formulations. On the site's reading, this is the textbook's limit lifted: a model that reads the text learns its own features instead of weighting a fixed set, and with such features the pointwise loss was enough. Such a model is called a [[cross-encoder-reranking|cross-encoder]]. [[sentence-and-passage-encoders|Sentence and Passage Encoders]] contrasts it with the bi-encoder of dense retrieval, which encodes query and passage apart, and [[hard-negatives-and-distillation|Hard Negatives and Distillation]] trains a bi-encoder on a cross-encoder's scores. The bi-encoder's usual loss is listwise in form: [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]] derives InfoNCE, a softmax over one relevant passage and sampled negatives, which is ListNet's top one cross entropy with all the target probability on the relevant passage. Learning can also reach the first stage: [[learned-sparse-retrieval|Learned Sparse Retrieval]] keeps BM25's inverted index but has a trained model set the term weights that BM25 computes by formula.

## Terms used on this page

- **Feature**: a number computed from a query, a document or both, such as a BM25 score or a title match; a query-document pair is described by a vector of them.
- **Pointwise, pairwise, listwise**: the three approaches, by whether one training example is a single query-document pair, two documents for the same query, or a query's whole candidate list (Liu, 2009).
- **Ordinal regression**: predicting an order, between classification (a category) and regression (a real number); the textbook's name for learning to rank.
- **Difference vector**: $\psi(d_i, q) - \psi(d_j, q)$, the training point of the ranking SVM for a pair.
- **Slack variable**: $\xi_{i,j}$, the amount by which a pair falls short of the required margin of 1.
- **$\lambda$ (lambda)**: the gradient of a pairwise loss with respect to a document's score, which Burges describes as a force on the document; LambdaRank multiplies RankNet's by $\lvert \Delta \mathrm{NDCG}_{ij} \rvert$, the change in nDCG from swapping the pair.
- **Top one probability**: the probability that a document is ranked first, the softmax of the scores in ListNet.
- **Re-ranking**: a second stage that re-orders the top candidates of a first-stage ranker such as BM25.
- **Gradient-boosted regression trees**: a model built by adding small regression trees, each fitted to the current gradients; LambdaMART is this model with $\lambda$ gradients.

## Worked problems

Problems 1 and 2 are adapted from Manning, Raghavan and Schütze (2008), Exercises 15.8 and 15.9, with a new set of examples in place of their Table 15.3. Problems 3 to 5 are posed on this page's examples, one for each family of losses. The script `tools/experiments/cranfield/ltr_example.py` rechecks the arithmetic of all five problems at its end.

**Problem 1 (adapted from Exercise 15.8).** Three queries, A, B and C, each have two judged documents, described by the cosine $\alpha$ and the window width $\omega$ of the textbook's example:

| Query | Document | $\alpha$ | $\omega$ | Judgment |
|---|---|---|---|---|
| A | 1 | 0.041 | 2 | relevant |
| A | 2 | 0.035 | 6 | nonrelevant |
| B | 3 | 0.018 | 2 | relevant |
| B | 4 | 0.026 | 7 | nonrelevant |
| C | 5 | 0.030 | 4 | relevant |
| C | 6 | 0.012 | 3 | nonrelevant |

Find a line in the $(\alpha, \omega)$ plane that separates the relevant examples from the nonrelevant ones, and describe all the lines of the form $100\,\alpha - \omega = \theta$ that do.

*Solution.* The signs come from the meaning of the features: relevance should rise with the cosine and fall with the window width, so we try a score of the form $100\,\alpha - \omega$, which puts the two features on comparable scales. Each example scores:

| Document | $100\,\alpha - \omega$ | Judgment |
|---|---|---|
| 1 | 4.1 − 2 = 2.1 | relevant |
| 3 | 1.8 − 2 = −0.2 | relevant |
| 5 | 3.0 − 4 = −1.0 | relevant |
| 2 | 3.5 − 6 = −2.5 | nonrelevant |
| 4 | 2.6 − 7 = −4.4 | nonrelevant |
| 6 | 1.2 − 3 = −1.8 | nonrelevant |

The lowest relevant score is $-1.0$, for document 5, and the highest nonrelevant score is $-1.8$, for document 6. So the line $100\,\alpha - \omega = \theta$ separates the two groups exactly when $-1.8 < \theta < -1.0$; for instance $\theta = -1.4$, the midpoint, which leaves a gap of 0.4 on each side. There are infinitely many separating lines, of this slope and of others. That is always the case when one exists: a separating line that touches no point can be moved a little without crossing a point. A method such as the SVM is a rule for choosing one of them.

**Problem 2 (adapted from Exercise 15.9).** Give a training example, with values of $\alpha$ and $\omega$ and a judgment, that makes it impossible to separate the relevant from the nonrelevant examples of Problem 1 by any line. Then suppose the new example is document 8 of a fourth query, D, whose other judged document is document 7, relevant, with $\alpha = 0.045$ and $\omega = 3$. Can one linear score still order every query's pair correctly?

*Solution.* Add document 8 with $\alpha = 0.0295$ and $\omega = 2$, judged nonrelevant. The point $(0.0295, 2)$ is the midpoint of two relevant examples, documents 1 at $(0.041, 2)$ and 3 at $(0.018, 2)$. Suppose some linear score $a\,\alpha + b\,\omega + c$ and threshold $\theta$ put every relevant example above $\theta$. A linear function takes at a midpoint the average of its values at the two ends, so the score of $(0.0295, 2)$ is the average of two numbers above $\theta$ and is itself above $\theta$. Every line that classifies documents 1 and 3 correctly therefore classifies document 8 as relevant, and no line classifies all seven correctly. The argument used only that the new point lies on the segment between two examples of the other class, so any nonrelevant point on a segment between two relevant ones has the same effect, and so does a relevant point between two nonrelevant ones. A simpler but less instructive answer is a copy of an existing example with the opposite judgment.

Ranking asks less. Only pairs within a query are compared, and under $100\,\alpha - \omega$ the four pairs score

| Query | More relevant, score | Less relevant, score | Difference |
|---|---|---|---|
| A | 1: 2.1 | 2: −2.5 | 4.6 |
| B | 3: −0.2 | 4: −4.4 | 4.2 |
| C | 5: −1.0 | 6: −1.8 | 0.8 |
| D | 7: 4.5 − 3 = 1.5 | 8: 2.95 − 2 = 0.95 | 0.55 |

Every difference is positive, so the one score orders every pair correctly, although no line can classify the eight examples. Document 8 outscores relevant documents 3 and 5, which would break a classifier, but those documents answer other queries. Doubling the weights to $200\,\alpha - 2\,\omega$ doubles every difference, to at least 1.1, so the ranking SVM's constraints all hold with zero slack: the difference vectors are separable although the points are not. This is the textbook's remark that ordinal regression weakens the problem, made concrete.

**Problem 3.** For the one usable pair of the textbook's table, the *device driver* documents 2094 (relevant) and 3191 (nonrelevant), take the scores given by $100\,\alpha - \omega$. Compute the slack of the pair in the ranking SVM, and RankNet's probability, loss and gradient with $\sigma = 1$. Then compute the RankNet loss and gradient if the two scores were exchanged, and if they were equal.

*Solution.* The scores are $s_i = 1.0$ for document 2094 and $s_j = -2.3$ for 3191, so $s_i - s_j = 3.3$. This is $\mathbf{w}^{\mathsf{T}}\Phi$ for $\mathbf{w} = (100, -1)$ and $\Phi = (0.003, -3)$, as computed in the section on pairwise learning.

*Ranking SVM.* The constraint is $3.3 \ge 1 - \xi_{i,j}$, which holds with $\xi_{i,j} = 0$. The pair is ordered correctly with room to spare and contributes nothing to the sum of slacks.

*RankNet.* The probability that 2094 should rank above 3191 is $P_{ij} = 1/(1 + e^{-3.3}) = 0.964$. The loss is $\log(1 + e^{-3.3}) = 0.036$, and the gradient is $\lambda_{ij} = -1/(1 + e^{3.3}) = -0.036$: a small push that would raise $s_i$ and lower $s_j$ slightly.

*Exchanged.* If the nonrelevant document had the higher score, $s_i - s_j = -3.3$, the loss would be $\log(1 + e^{3.3}) = 3.336$, close to the 3.3 by which the pair is misordered, and the gradient $-1/(1 + e^{-3.3}) = -0.964$, nearly the largest possible magnitude, $\sigma = 1$.

*Equal.* With $s_i = s_j$ the loss is $\log 2 = 0.693$ and the gradient $-1/2$. The loss falls from 3.336 through 0.693 to 0.036 as the pair moves from misordered to correctly ordered, and the push on the scores weakens as it does. Unlike the SVM's slack, the RankNet loss is never exactly zero.

**Problem 4.** Take the ten-document example of the section on LambdaRank, with relevant documents at ranks 1 and 10, binary gains and nDCG 0.790. Compute the factor $\lvert \Delta \mathrm{NDCG} \rvert$ that LambdaRank attaches to (a) the pair of documents at ranks 1 and 2 and (b) the pair at ranks 9 and 10.

*Solution.* The ideal ranking has the relevant documents at ranks 1 and 2, with discounted gain $1 + 1/\log_2 3 = 1.631$. (a) Swapping ranks 1 and 2 moves a relevant document from rank 1 to rank 2. The discounted gain changes by $1 - 1/\log_2 3 = 0.369$, so $\lvert \Delta \mathrm{NDCG} \rvert = 0.369/1.631 = 0.226$, and nDCG would fall from 0.790 to 0.564. (b) Swapping ranks 9 and 10 moves the other relevant document from rank 10 to rank 9. The discounted gain changes by $1/\log_2 10 - 1/\log_2 11 = 0.3010 - 0.2891 = 0.0120$, so $\lvert \Delta \mathrm{NDCG} \rvert = 0.0120/1.631 = 0.0073$, and nDCG would rise from 0.790 to 0.798. The first factor is about 31 times the second. For equal score differences, RankNet pushes the two pairs equally hard, and LambdaRank pushes the pair at the top 31 times as hard as the pair at the bottom. That is how it moves the gradient toward what a top-weighted measure rewards.

**Problem 5.** Three documents for a query have relevance labels $y = (1, 0, 0)$. Compute the ListNet loss for the model scores $s = (2, 1, 0)$, for the reversed scores $s = (0, 1, 2)$, and the smallest value the loss can take.

*Solution.* ListNet turns a list of numbers into top one probabilities by exponentiating and normalizing. For the labels, $e^1 + e^0 + e^0 = 4.718$, so $P_y = (2.718, 1, 1)/4.718 = (0.576, 0.212, 0.212)$. For the scores $(2, 1, 0)$, $e^2 + e^1 + e^0 = 11.107$, so $P_s = (7.389, 2.718, 1)/11.107 = (0.665, 0.245, 0.090)$. The loss is the cross entropy, with natural logarithms:

$$-\big( 0.576 \log 0.665 + 0.212 \log 0.245 + 0.212 \log 0.090 \big) = 0.235 + 0.298 + 0.510 = 1.043.$$

For the reversed scores $P_s = (0.090, 0.245, 0.665)$ and the loss is $-(0.576 \log 0.090 + 0.212 \log 0.245 + 0.212 \log 0.665) = 1.387 + 0.298 + 0.086 = 1.772$, much higher, since the relevant document is now given the smallest probability of being first. The cross entropy between $P_y$ and $P_s$ is smallest when $P_s = P_y$, by the inequality $\log x \le x - 1$ used for maximum likelihood in [[naive-bayes|Naive Bayes Classification]]. Its value there is the entropy of $P_y$, $-(0.576 \log 0.576 + 2 \times 0.212 \log 0.212) = 0.975$. The scores $s = (1, 0, 0)$ attain it, as do those scores with any constant added. So the loss of 1.043 is 0.068 above its minimum: the scores $(2, 1, 0)$ order the documents correctly but separate the two nonrelevant documents, which the labels do not.

## A learned ranker can weigh only the evidence its features carry

A ranking function can be learned like a classifier, from judged query-document pairs described by features. The loss decides which errors the learned ranker is most willing to make: a pointwise loss counts every pair's label, a pairwise loss only the order within a query, and LambdaRank's gradients weight the order near the top. The features decide what it can tell apart at all. On Cranfield, four losses over eight term-matching features landed within 0.002 of each other in median MAP and within 0.01 of BM25 alone, and scored on their own training queries they did hardly better, so, on the site's reading, neither the choice among these losses nor the number of queries set the ceiling, but the features and the linear form. On query 185 the weights that help on average put a short title that matches half the query above a relevant abstract that matches all of it, because one set of weights must serve every query. The evidence on this page about the loss is mixed: LambdaRank's gain over RankNet was clear on clean artificial data and not significant on 400 intranet queries, and ListNet's lead over pairwise methods was reported without significance tests. BERT, a model that reads the text and learns its own features, led the previous state of the art on MS MARCO by 27% (relative) in MRR@10 with a pointwise loss, and on Cranfield, adding a dense retriever's different evidence raised nDCG@10 by about 0.05 where the learned combinations raised it by under 0.02.

[[features-for-ranking|Features for Ranking]] proves that a linear ranker cannot use features that depend on the query alone, and what normalization within a query can and cannot change. [[ranking-svm|Ranking SVM]] proves the reduction to difference vectors and solves the margin exactly on small cases. [[ranknet|RankNet]] derives the pairwise cross entropy for any target and proves the factorization into one $\lambda$ per document. [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]] derives the Newton step of each boosted tree and computes one boosting round by hand. [[listwise-losses|Listwise Losses]] derives ListNet and ListMLE from the Plackett-Luce model and gives a case where ListNet's minimizer orders two documents against expected nDCG. [[learning-from-clicks|Learning from Clicks]] proves that, under the position-based model of clicks, inverse propensity weighting makes a loss trained on clicks unbiased when every relevant document has positive propensity. [[cross-encoder-reranking|Cross-Encoder Re-ranking]] carries the pointwise loss to a transformer that reads query and passage together.

## References

- Burges, C. J. C. (2010). *From RankNet to LambdaRank to LambdaMART: An overview*. Microsoft Research Technical Report MSR-TR-2010-82.
- Burges, C. J. C., Ragno, R., and Le, Q. V. (2006). Learning to rank with nonsmooth cost functions. In *Advances in Neural Information Processing Systems 19 (NIPS 2006)*, 193–200.
- Burges, C., Shaked, T., Renshaw, E., Lazier, A., Deeds, M., Hamilton, N., and Hullender, G. (2005). Learning to rank using gradient descent. In *Proceedings of ICML 2005*, 89–96.
- Cao, Z., Qin, T., Liu, T.-Y., Tsai, M.-F., and Li, H. (2007). Learning to rank: From pairwise approach to listwise approach. In *Proceedings of ICML 2007*, 129–136. The technical report version, MSR-TR-2007-40, was also consulted, for its §4.2.
- Chapelle, O., and Chang, Y. (2011). Yahoo! Learning to Rank Challenge overview. In *Proceedings of the Learning to Rank Challenge*, PMLR 14, 1–24.
- Fiorini, N., Canese, K., Starchenko, G., Kireev, E., Kim, W., Miller, V., Osipov, M., Kholodov, M., Ismagilov, R., Mohan, S., Ostell, J., and Lu, Z. (2018). Best Match: New relevance search for PubMed. *PLOS Biology*, 16(8), e2005343.
- Joachims, T. (2002). Optimizing search engines using clickthrough data. In *Proceedings of KDD 2002*, 133–142.
- Liu, T.-Y. (2009). Learning to rank for information retrieval. *Foundations and Trends in Information Retrieval*, 3(3), 225–331.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 6.1.2, 15.4 and 15.5. Cambridge University Press. Quotations, section and exercise numbers follow the free online edition (2009).
- Nogueira, R., and Cho, K. (2019). Passage re-ranking with BERT. arXiv:1901.04085. Version 5 (14 April 2020).
- Wu, Q., Burges, C. J. C., Svore, K. M., and Gao, J. (2010). Adapting boosting for information retrieval measures. *Information Retrieval*, 13(3), 254–270.
