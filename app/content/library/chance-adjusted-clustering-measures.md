---
title: Clustering Measures Corrected for Chance
summary: The adjusted Rand index and adjusted mutual information subtract from a score what a random clustering of the same sizes would earn. The permutation model and the expected number of same-class pairs derived, the adjusted Rand index shown to be the Rand index corrected as kappa corrects raw agreement, adjusted mutual information and its normalizations, both measures on the textbook's seventeen documents and on a doubled copy, what every external measure makes of singletons, one cluster and random clusterings, and the measures on k-means clusterings of Reuters for 2 to 50 clusters.
tags: information retrieval, clustering, evaluation, adjusted Rand index
parent: text-clustering
---

The adjusted Rand index (ARI) and adjusted mutual information subtract from a clustering's score what a random clustering with the same cluster and class sizes would earn. Both average 0 over these and equal 1 for the classes themselves. On the textbook's seventeen documents they are 0.243 and 0.260, against a Rand index of 0.676 and NMI of 0.365, of which chance earns 0.573 and 0.141. Of the measures tested, only they score both one-document clusters and one cluster 0. On Reuters (medians of 30 k-means runs), purity rises from 0.60 at $K = 2$ to 0.91 at $K = 50$; the ARI peaks at 0.388 at $K = 6$, the category count. Limits: both rest on a chance model and treat the classes as truth; on 7,487 stories the correction changes NMI by under 0.01.

Put each of the seventeen documents of Manning, Raghavan and Schütze's clustering example in a cluster of its own, and the Rand index is 0.676. That is exactly the score of the clustering the textbook examines, which groups the documents sensibly into three. A measure can tell the two apart only if it knows what a clustering earns for nothing. So subtract what a random clustering with the same cluster sizes would score, and report only the excess: measured that way, the singletons score 0 and the textbook's clustering keeps a clear positive score.

A measure **corrected for chance** has two properties. Its expected value is 0 for a clustering unrelated to the classes, and it is 1 when the clusters are the classes. The two in common use are the **adjusted Rand index** and **adjusted mutual information**. They matter whenever clusterings with different numbers or sizes of clusters are compared, because the credit that chance gives changes with the sizes: an unadjusted score can rise with the number of clusters even for clusterings drawn at random (Vinh, Epps and Bailey, 2010, §4).

This page assumes [[clustering-evaluation|Evaluating Clusterings]], the home of the seventeen-document example, the contingency table, purity, normalized mutual information (NMI), the Rand index and the F measure. [[mutual-information|Mutual Information]] shows, taking a large-sample theorem as given, why mutual information computed from counts is too high on average for independent variables, and [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] derives the kappa statistic, whose form the adjusted Rand index shares. This page is the home of the permutation model, the adjusted Rand index and adjusted mutual information, the test of every external measure on degenerate and random clusterings, and the measures on Reuters as the number of clusters grows. It follows Manning, Raghavan and Schütze (2008, §16.3 and §16.6) and Vinh, Epps and Bailey (2010, §2 and §4). The seventeen-document numbers are computed by `tools/experiments/clustering/eval_worked.py` in the site's repository, and the Reuters numbers come from `reuters_restarts.py` in the same folder, whose stored results `reuters_labels.py --check` compares with the values printed here; decimals in tables and derivations are rounded to three places, and prose rounds to two where it says "about" or compares.

## The adjusted Rand index

The adjusted Rand index counts the pairs of documents that a clustering puts together correctly beyond what chance would give. The running example is the one of [[clustering-evaluation|Evaluating Clusterings]]: seventeen documents of Manning, Raghavan and Schütze (2008, §16.3, Figure 16.4) in three classes of 8, 5 and 4 (written x, o and ◇) and three clusters of 6, 6 and 5. Of the $\binom{17}{2} = 136$ pairs of documents, 40 share a cluster and 44 share a class. The pair counts are $TP = 20$ true positives (same cluster, same class), $FP = 20$, $FN = 24$ and $TN = 72$, and the Rand index is $92/136 = 0.676$. The mutual information is $I = 0.3919$ nats, the entropies are $H(\Omega) = 1.0951$ for the clusters and $H(C) = 1.0551$ for the classes, with mean 1.0751, and NMI is 0.365. Purity is 0.706, $F_1$ is 0.476 and $F_5$ is 0.456.

**The problem with the Rand index.** The Rand index (Rand, 1971) gives credit for agreement that would happen anyway. Vinh, Epps and Bailey (2010, §2, p. 2839) note that it "often lies within the narrower range of [0.5,1]" and that its baseline "can be high and does not take on a constant value", the reasons they give for its use mostly in adjusted form. Hubert and Arabie (1985) proposed the adjustment; Manning, Raghavan and Schütze (2008, §16.6) describe it as 0 when clusters and classes agree only by chance, and compare it with the kappa statistic for agreement between relevance assessors. The plan is to count how many true positives a clustering would have by chance, and to report its excess over that count. Leave the clusters as they are, deal the class labels out again at random, and ask how many same-cluster pairs would share a class on average.

**The chance model.** The model fixes both sets of sizes, the cluster sizes $n_k$ and the class sizes $n_j$, and takes every way of dealing the $N$ class labels to the $N$ documents as equally likely; in the example the labels are eight x, five o and four ◇. Vinh, Epps and Bailey (2010, §4.1, p. 2845) call it the permutation model and note that Hubert and Arabie adopted it. It is the hypergeometric model of a contingency table with fixed margins: only the cells $n_{kj}$ vary.

**The expectation.** Take any one pair of documents, and count the $N$ labels as $N$ separate tokens. The two labels dealt to the pair are equally likely to be any of the $\binom{N}{2}$ pairs of tokens, and $\binom{n_j}{2}$ of those pairs are two labels of class $j$. So the pair shares a class with probability

$$\frac{\sum_j \binom{n_j}{2}}{\binom{N}{2}} = \frac{TP + FN}{\binom{N}{2}} = \frac{44}{136},$$

the overall fraction of same-class pairs. TP counts the same-cluster pairs that share a class, and there are always $\sum_k \binom{n_k}{2} = 40$ same-cluster pairs, because the clusters do not change. The expectation of a sum is the sum of the expectations, whether or not the pairs are independent, so

$$E[TP] = \frac{(TP + FP)(TP + FN)}{\binom{N}{2}} = \frac{40 \times 44}{136} = 12.94.$$

The script confirms this in two ways. Under the model, each cell $n_{kj}$ follows a hypergeometric distribution, and summing $\binom{x}{2}$ over those distributions for the nine cells gives 12.94. On a table of five documents, averaging TP over all 120 deals gives the formula's value exactly.

**The index.** The example's 20 true positives exceed the expectation by 7.06. To put this on a scale whose top is 1, divide by the largest excess allowed for. TP cannot exceed either the 40 same-cluster pairs or the 44 same-class pairs. The adjusted Rand index takes the largest TP to be the average of the two, 42:

$$\mathrm{ARI} = \frac{TP - E[TP]}{\tfrac{1}{2}\left[(TP + FP) + (TP + FN)\right] - E[TP]} = \frac{20 - 12.94}{42 - 12.94} = \frac{7.06}{29.06} = 0.243.$$

In words: the ARI is the share of the room between chance and that maximum which the clustering actually covers. Vinh, Epps and Bailey (2010, §2, p. 2839) write the same index from the four pair counts, as $2(TP \cdot TN - FP \cdot FN)$ divided by $(TN + FP)(TP + FP) + (TN + FN)(TP + FN)$. The two forms agree: multiplying the numerator and the denominator above by $2\binom{N}{2}$ turns the numerator into $2(TP \cdot TN - FP \cdot FN)$ and the denominator into that sum of products. In the example the pair-count form gives $2(20 \times 72 - 20 \times 24)/(92 \times 40 + 96 \times 44) = 1920/7904 = 0.243$.

**Why the average of the two maxima.** That choice makes the ARI exactly the Rand index corrected for chance, $(\mathrm{RI} - E[\mathrm{RI}])/(1 - E[\mathrm{RI}])$, the form that Vinh, Epps and Bailey (2010, §4.1, equation 3) give, after Hubert and Arabie, for any index corrected for chance: the index minus its expectation, over its maximum minus its expectation. To see it, write $A = TP + FP$ for the same-cluster pairs, $B = TP + FN$ for the same-class pairs and $T = \binom{N}{2}$. The errors are $FP = A - TP$ and $FN = B - TP$, so

$$\mathrm{RI} = 1 - \frac{FP + FN}{T} = 1 - \frac{A + B - 2\,TP}{T}.$$

$A$, $B$ and $T$ are fixed by the model, so $E[\mathrm{RI}] = 1 - (A + B - 2E[TP])/T$. Subtracting,

$$\frac{\mathrm{RI} - E[\mathrm{RI}]}{1 - E[\mathrm{RI}]} = \frac{2\,(TP - E[TP])/T}{(A + B - 2E[TP])/T} = \frac{TP - E[TP]}{\tfrac{1}{2}(A + B) - E[TP]} = \mathrm{ARI}.$$

In the example $E[\mathrm{RI}] = 1 - (84 - 25.88)/136 = 0.5727$, and $(0.6765 - 0.5727)/(1 - 0.5727) = 0.243$ again.

This is the form of the kappa statistic, $(P(A) - P(E))/(1 - P(E))$, with the Rand index as the observed agreement and its expectation under the permutation model as the chance agreement; the identity just derived is the site's, and the comparison with kappa is Manning, Raghavan and Schütze's (2008, §16.6). The two corrections answer the same flaw. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] shows two assessors with 92.5 percent raw agreement whose kappa is only 0.36 when relevance is rare, because agreeing on the many nonrelevant documents costs nothing. Here the 72 true negatives play the part of those documents.

The denominator is positive except in two degenerate cases. Since $A \le T$ and $B \le T$, $E[TP] = AB/T \le \min(A, B) \le \tfrac{1}{2}(A + B)$. Equality throughout needs $A = B$ and $AB/T = A$, that is, $A = B = T$ (one cluster and one class) or $A = B = 0$ (every cluster and every class a single document). In those two cases the ARI is undefined. In every other case the denominator is positive, and three properties follow:

- The ARI is 1 exactly when the Rand index is 1, that is, when the clusters are the classes.
- Its expected value under the chance model is exactly 0, because the numerator has expectation 0 and the denominator is constant.
- It is negative when a clustering has fewer true positives than chance gives.

The value 0.243 is the one scikit-learn's `adjusted_rand_score` returns for this table (version 1.5.2), far below the Rand index of 0.676: most of that index's credit was for the 72 true negatives, which a random clustering of the same sizes would also earn in large numbers, and chance alone earns 0.573.

## Adjusted mutual information

Adjusted mutual information applies the correction of the adjusted Rand index to mutual information, which also gives credit for chance agreement. Manning, Raghavan and Schütze (2008, §16.3) state that the minimum of the mutual information, 0, is reached "if the clustering is random with respect to class membership". That holds for a table in which every cell has exactly the count independence predicts. For the seventeen documents no dealing of the labels can produce such a table, because the counts independence predicts, such as $6 \times 8/17$ for the first cluster and the x class, are not whole numbers. So every random clustering of the seventeen documents scores above 0, and so does their average. [[clustering-evaluation|Evaluating Clusterings]] proves that the mutual information of a table is 0 only when every cell has the count independence predicts.

The seventeen documents have three clusters of 6, 6 and 5 and three classes of 8, 5 and 4, with mutual information $I = 0.3919$ nats. Vinh, Epps and Bailey (2010, §4.1, equation 2) compute the expectation of the mutual information under the permutation model of the adjusted Rand index. Under that model the cell $n_{kj}$ takes the value $x$ with the hypergeometric probability $\binom{n_j}{x} \binom{N - n_j}{n_k - x} / \binom{N}{n_k}$, the chance that a cluster of $n_k$ documents draws $x$ of the $n_j$ labels of class $j$. The expected mutual information $E[I]$ is the sum, over all cells and all values $x \ge 1$, of that probability times the cell's term $\frac{x}{N} \log \frac{N x}{n_k n_j}$. The adjusted measure is

$$\mathrm{AMI} = \frac{I - E[I]}{[H(\Omega) + H(C)]/2 - E[I]},$$

the share of the room between the chance value and the average entropy that the clustering covers. The entropies are fixed by the model, so the numerator averages 0 and the denominator is constant: like the ARI, the AMI averages exactly 0 over random clusterings of the given sizes.

For the example the script evaluates the sum and finds $E[I] = 0.1517$ nats, so $\mathrm{AMI} = (0.3919 - 0.1517)/(1.0751 - 0.1517) = 0.260$. The script's exact sum agrees with scikit-learn's value, and on a five-document table it equals the average of $I$ over all 120 deals. Because the entropies are fixed by the model, the expected NMI of a random clustering with these sizes is $0.1517/1.0751 = 0.141$. Chance alone accounts for more than a third of the example's NMI of 0.365. [[mutual-information|Mutual Information]] approximates the same bias by $(r - 1)(c - 1)/(2N) = 4/34 = 0.118$ nats from a large-sample theorem; the exact expectation under the permutation model, 0.1517, is what the AMI subtracts.

**Which denominator.** Vinh, Epps and Bailey (2010, Table 2) define four versions, whose denominators use the maximum, the arithmetic mean, the geometric mean or the minimum of the two entropies. The version above uses the arithmetic mean and matches the NMI of [[clustering-evaluation|Evaluating Clusterings]]. Implementations differ in their defaults: scikit-learn's `adjusted_mutual_info_score` used the maximum until version 0.22 (the change was announced in the release notes for version 0.20) and uses the arithmetic mean in later versions (1.5.2, used here, and the 1.10.0 documentation, accessed 21 December 2026). For the example the maximum gives $0.2403/(1.0951 - 0.1517) = 0.255$ in place of 0.260, so an AMI is comparable with another only when both name their denominator. Vinh, Epps and Bailey list each version's range as 0 to 1 "in a stochastic sense"; a single clustering can fall below 0, as at least half of 30 random clusterings of the seventeen documents do (their median AMI is −0.032).

**Both adjusted measures depend on the size of the collection.** [[clustering-evaluation|Evaluating Clusterings]] works a problem that replaces each of the seventeen documents by identical copies; with two copies, purity and NMI are unchanged and the Rand index and $F_5$ rise. The chance-adjusted measures also change. The AMI rises from 0.260 to 0.323 for a reason of its own. $I$ and both entropies are unchanged, but the expected mutual information falls from 0.152 to 0.066 nats among the 34 documents. Vinh, Epps and Bailey (2010, §4.2, Corollary 1) prove the limit behind this: with the numbers of clusters and classes fixed, the expected mutual information tends to 0 as the number of documents grows, and the adjusted measures tend toward the normalized ones. The ARI rises from 0.243 to 0.291 for two reasons at once: the 17 copy pairs raise the Rand index from 0.676 to 0.686, and the expected Rand index falls from 0.573 to 0.558. Either change alone would raise it to about 0.27. The adjusted measures answer the question "how far beyond chance", and how far a clustering of fixed proportions sits beyond chance does depend on how many documents it holds.

## Degenerate and random clusterings

Three clusterings of the seventeen documents (three classes of 8, 5 and 4, clustered by the textbook into 6, 6 and 5) should score badly, and feeding them to every external measure shows what each measure rewards:

- every document in its own cluster (**singletons**);
- all documents in **one cluster**;
- **random** clusterings that keep the three cluster sizes 6, 6 and 5 but assign documents to them at random.

**Example (which measures rate the singletons at least as highly as the real clustering).** Three of purity, NMI, the Rand index and the adjusted Rand index do. Purity gives singletons a perfect 1, NMI rates them higher than the example, and the Rand index ties them with it. Only the adjusted Rand index scores them at chance level.

The table gives the values for the textbook's clustering, the two degenerate clusterings and the random ones. The random row gives the median over 30 seeded shuffles.

| Clustering | Purity | NMI | RI | ARI |
|---|---|---|---|---|
| The example | 0.706 | 0.365 | 0.676 | 0.243 |
| Singletons | 1 | 0.543 | 0.676 | 0 |
| One cluster | 0.471 | 0 | 0.324 | 0 |
| Random, same sizes | 0.529 | 0.114 | 0.574 | 0.002 |

The interquartile ranges of the random clusterings are 0.471 to 0.632 for purity, 0.050 to 0.228 for NMI, 0.544 to 0.618 for the Rand index, and −0.067 to 0.105 for the ARI. The second table gives the F measures of the first three clusterings. For the singletons no pair shares a cluster, so precision is $0/0$. We take it, and hence $F_1$ and $F_5$, to be 0, since recall is $0/44 = 0$ and no same-class pair is found.

| Clustering | $F_1$ | $F_5$ |
|---|---|---|
| The example | 0.476 | 0.456 |
| Singletons | 0 | 0 |
| One cluster | 0.489 | 0.926 |

Each measure has a blind spot, and each blind spot has a cause:

- **Purity** gives the singletons a perfect 1, because every cluster of one document is pure, as [[clustering-evaluation|Evaluating Clusterings]] shows.
- **NMI** also prefers the singletons, 0.543, to the actual clustering, 0.365. The normalization reduces the reward for fragmentation but does not remove it. For singletons $I = H(C)$ and $H(\Omega) = \log N$, both shown in the NMI section of [[clustering-evaluation|Evaluating Clusterings]], so NMI is $H(C) / \tfrac{1}{2}[\log N + H(C)] = 2H(C)/(H(C) + \log N)$. Here that is $2 \times 1.0551/(1.0551 + 2.8332) = 2.1102/3.8883 = 0.543$. With the class sizes held in proportion, $H(C)$ stays fixed while $\log N$ grows without bound, so the value falls toward 0 as $N$ grows. With 17 documents and three classes it is still large. Random clusterings also score above 0, a median of 0.114; their exact expected NMI is 0.141, from the section on adjusted mutual information.
- **The Rand index** gives the singletons exactly the same score as the example, 92/136 = 0.676. The singletons get every one of the 92 different-class pairs right by never putting anything together. The example earns the same 92 correct decisions a different way, 20 true positives plus 72 true negatives.
- **The adjusted Rand index** gives both degenerate clusterings exactly 0 (Problem 1 below proves it for any classes) and random clusterings about 0, as it was designed to, while keeping a clear positive score for the example. The random clusterings' median Rand index, 0.574, sits at the expected value 0.573 that the ARI subtracts.
- **Adjusted mutual information** behaves like the ARI: 0.260 for the example and exactly 0 for both degenerate clusterings. For the singletons every deal of the labels gives $I = H(C)$, so $E[I] = H(C) = I$. For one cluster every deal gives $I = 0$, so $E[I] = 0 = I$. Over the same 30 shuffles its median is −0.032, with interquartile range −0.106 to 0.101.
- **$F_5$**, which weights recall heavily, gives its best score of the table, 0.926, to the single cluster, because putting everything together finds every same-class pair. A heavily recall-weighted F measure rewards lumping in the same way that purity rewards splitting. Even $F_1$ rates the single cluster, 0.489, slightly above the example, 0.476.

None of the measures is wrong; each answers a narrower question than "is this a good clustering". A high Rand index reported alone says little, as the singletons show by matching the example's 0.676 without grouping anything. Purity and $F_\beta$ with large $\beta$ compare fairly only clusterings with the same number of clusters, since one is maximized by splitting and the other by lumping. When the number of clusters differs, the site's reading of these results is that the ARI and the AMI are the safer choice, because only they gave 0 to both degenerate clusterings and about 0 to random ones here. For the information-theoretic measures, Vinh, Epps and Bailey (2010, §6) stress correction for chance "especially when the number of data points is relatively small compared with the number of clusters", and they advocate the normalized information distance as a "general purpose" measure, noting that it can be used without adjustment when the number of points is large compared with the number of clusters.

## The measures on Reuters

On a collection of thousands of stories, the question is whether the blind spots found on seventeen documents still matter when the number of clusters varies. The collection is the six-category Reuters collection of [[k-means-in-practice|K-means in Practice]]: 7,487 stories of Reuters-21578 as distributed with NLTK (library version 3.10.4), clustered by k-means. [[clustering-evaluation|Evaluating Clusterings]] reads the purity and NMI of its six-cluster runs. Here the same collection was clustered with nine values of $K$ from 2 to 50 (2, 3, 4, 6, 8, 12, 20, 30 and 50), with 30 k-means++ runs for each (seeds 0 to 29). Every clustering was also compared with a random clustering of the same cluster sizes, made by shuffling its assignments.

**Example (the purity of a random clustering of Reuters).** A random clustering of Reuters scores a purity of about 0.52 for every $K$ in this range. The `earn` category holds 3,918 of the 7,487 stories, 52 percent. The next-largest category, `acq`, has 2,292 stories, 31 percent, so in a random cluster of any reasonable size `earn` is almost always the majority (the site's inference, not counted cluster by cluster), so about 52 percent of the stories match their cluster's majority category, whatever the clusters are.

{{figure: measures-by-k.svg | Four external measures against the number of clusters on Reuters, the median of 30 k-means runs with the interquartile range as a band. Follow each line from left to right: purity keeps rising with K, the Rand index and NMI flatten and then fall slowly, and the adjusted Rand index peaks at six clusters, the number of categories. Dotted lines are random clusterings of the same sizes: purity 0.52, NMI and ARI near 0.}}

The table gives six of the nine values of $K$, as medians of 30 runs.

| $K$ | Purity | NMI | Rand index | Adjusted Rand |
|---|---|---|---|---|
| 2 | 0.601 | 0.268 | 0.521 | 0.081 |
| 4 | 0.744 | 0.439 | 0.706 | 0.347 |
| 6 | 0.796 | 0.496 | 0.736 | 0.388 |
| 12 | 0.863 | 0.493 | 0.697 | 0.249 |
| 20 | 0.885 | 0.454 | 0.670 | 0.160 |
| 50 | 0.912 | 0.402 | 0.647 | 0.078 |

Purity rises at every step of the nine, from 0.60 to 0.91. Manning, Raghavan and Schütze (2008, §16.3) give the reason: high purity "is easy to achieve when the number of clusters is large". By $K = 50$ the clustering has carved the collection into small, nearly pure pieces, and purity says it is the best yet. The adjusted Rand index says the opposite. It peaks at $K = 6$ and falls to 0.08 at $K = 50$. At that value the Rand index of a typical run sits less than a tenth of the way from its chance value to 1. The site's reading, not tested by any experiment here, is that fifty clusters split most pairs of stories that share a category, so the true positives fall toward what chance gives.

The unadjusted pair and information measures do not fail here the way they failed on seventeen documents. The Rand index also peaks at $K = 6$, at 0.736, and falls more slowly than the ARI after it, to 0.647 at $K = 50$. NMI is also highest at six clusters, but nearly flat from 6 to 12, 0.496 against 0.493, and falls slowly after. Its normalization does on this collection what the textbook says it does (Manning, Raghavan and Schütze, 2008, §16.3): assigning each of the 7,487 stories its own cluster would score an NMI of only 0.24, far below the real clusterings; on the seventeen documents the singletons' 0.543 beat the real clustering. That 0.24 is the singleton formula $2H(C)/(H(C) + \log N)$ with $\ln 7487 = 8.92$ in the denominator, computed by the Reuters script.

The chance baselines are small for every measure but purity. Random NMI rises slightly with $K$, from 0.0002 to 0.007, and random ARI stays at 0. With 7,487 stories, even fifty clusters average about 150 stories each, in the range where Vinh, Epps and Bailey (2010, §4.2, p. 2846) observed the expected mutual information to be "fairly close to zero" ($N/K \ge 100$). On this collection, then, the chance NMI that an adjustment would subtract is below 0.01 at every $K$, too small to change the shape of the NMI curve, its peak at six clusters and its fall after. On the seventeen documents chance was more than a third of the NMI.

A low external score can also mean that the classes, not the algorithm, are the wrong yardstick. The clustering may have found a different and equally sensible structure, as [[k-means-in-practice|K-means in Practice]] shows when its lowest-RSS clustering splits `earn` into four groups by their wording. Reading the contingency table, and the terms that characterize each cluster, tells more about such a clustering than any one number.

## Terms used on this page

- **Corrected for chance.** Said of a measure whose expected value is 0 for clusterings unrelated to the classes and which is 1 when the clusters are the classes.
- **Permutation model.** The chance model that keeps the cluster sizes and class sizes fixed and deals the class labels to the documents at random, every deal equally likely (Vinh, Epps and Bailey's name; the hypergeometric model of a table with fixed margins).
- **Pair counts (TP, FP, FN, TN).** Pairs of documents in the same cluster and class, same cluster only, same class only, and neither.
- **Expected true positives, $E[TP]$.** The average number of same-cluster pairs that share a class under the permutation model: same-cluster pairs times same-class pairs over all pairs.
- **Adjusted Rand index (ARI).** The Rand index minus its expectation, over 1 minus its expectation.
- **Expected mutual information, $E[I]$.** The average mutual information of a clustering's table under the permutation model.
- **Adjusted mutual information (AMI).** Mutual information minus its expectation, over a denominator built from the two entropies minus that expectation; four denominators are in use.
- **Singletons.** The clustering that puts every document in a cluster of its own.
- **Kappa.** Agreement between two judges corrected for the agreement their rates of each answer would give by chance.
- **Normalized information distance (NID).** One minus mutual information divided by the larger of the two entropies; Vinh, Epps and Bailey's recommended general-purpose measure.

## Worked problems

The problem is the site's own, posed on the seventeen-document example. The script `eval_worked.py` checks every number in it. Exercises on the unadjusted measures are solved in [[clustering-evaluation|Evaluating Clusterings]].

**Problem 1 (the ARI of the degenerate clusterings).** Show that the adjusted Rand index of the single cluster, and of the singletons, is exactly 0 for any classes, provided there are at least two classes and some class has at least two documents.

*Solution.* Write $S$ for the number of same-class pairs and $T = \binom{N}{2}$ for the number of all pairs. At least two classes means $S < T$, and a class of two or more documents means $S > 0$.

*One cluster.* Every pair is a same-cluster pair, so $TP + FP = T$ and $TP = S$. The expectation is $E[TP] = T \cdot S / T = S$, equal to TP, so the numerator $TP - E[TP]$ is 0. The denominator is $\tfrac{1}{2}(T + S) - S = \tfrac{1}{2}(T - S) > 0$. So the ARI is 0. In the example $TP = E[TP] = 44$ and the denominator is $\tfrac{1}{2}(136 + 44) - 44 = 46$.

*Singletons.* No pair shares a cluster, so $TP + FP = 0$, $TP = 0$ and $E[TP] = 0 \cdot S / T = 0$. The numerator is 0 and the denominator is $\tfrac{1}{2}(0 + S) - 0 = S/2 > 0$. So the ARI is 0. In the example the denominator is $44/2 = 22$.

Both clusterings leave nothing to chance: once the sizes are fixed, every deal of the labels gives the same pair counts, so the observed count is the expected count.

## A score means its excess over chance

A score for a clustering means something only against what the same cluster and class sizes would earn by chance. The Rand index of 0.676 for the seventeen documents is 0.104 above its chance value of 0.573. The singletons earn the same 0.676 with nothing above chance, and the adjusted Rand index, 0.243 against 0, tells them apart where the Rand index cannot. The same correction turns an NMI of 0.365, of which 0.141 is chance, into an AMI of 0.260.

How large the chance credit is depends on the sizes: more than a third of the NMI on seventeen documents, less than 0.01 on 7,487 stories. There the chance value that matters is purity's, 0.52, which leaves a purity of 0.60 at two clusters only 0.08 above chance. Subtracting chance removes only the credit that the sizes alone earn. Purity's rise to 0.91 at fifty clusters is not chance credit, since its chance value stays at 0.52; it is the reward for splitting, and subtracting a chance value that stays at 0.52 for every $K$ leaves it intact. And no correction settles what a good clustering is, which still depends on the classes chosen as the answer.

[[hierarchical-clustering|Hierarchical Clustering]] leaves flat clusterings with $K$ fixed in advance, builds a tree of clusters by repeatedly merging the two closest, and compares it with k-means on samples of the same Reuters stories. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] applies a correction of the same form, kappa, to the agreement of two relevance assessors, with chance agreement computed from each assessor's rate of saying "relevant" rather than from a permutation model.

## References

- Hubert, L., and Arabie, P. (1985). Comparing partitions. *Journal of Classification*, 2(1), 193–218. Cited from Vinh, Epps and Bailey (2010) and Manning, Raghavan and Schütze (2008, §16.6).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 16.3 and 16.6. Cambridge University Press. Online edition (2009) consulted.
- Rand, W. M. (1971). Objective criteria for the evaluation of clustering methods. *Journal of the American Statistical Association*, 66(336), 846–850. Cited from Manning, Raghavan and Schütze (2008, §16.6).
- scikit-learn developers (2026). `sklearn.metrics.adjusted_mutual_info_score`, scikit-learn 1.10.0 documentation. https://scikit-learn.org/stable/modules/generated/sklearn.metrics.adjusted_mutual_info_score.html. Accessed 21 December 2026.
- scikit-learn developers (2018). Release history, version 0.20: `metrics.adjusted_mutual_info_score`, change of the default `average_method`. https://scikit-learn.org/stable/whats_new/v0.20.html. Accessed 21 December 2026.
- Vinh, N. X., Epps, J., and Bailey, J. (2010). Information theoretic measures for clusterings comparison: Variants, properties, normalization and correction for chance. *Journal of Machine Learning Research*, 11, 2837–2854.
