---
title: K-means in Practice
summary: What k-means leaves to its user, measured on 7,487 Reuters news stories in six categories. Starting centroids and restarts; k-means++ seeding and its bound on expected cost, worked out exactly on a four-point rectangle and on six points; seeding and restarts compared over 30 seeds, where lower RSS went with weaker agreement with the categories; the clusters k-means found, labeled by centroid weight, mutual information and nearest headline; choosing the number of clusters by the RSS curve, a penalty and AIC, derived for k-means; feature scaling; spherical k-means, its convergence proof and its Reuters comparison; four worked problems.
tags: information retrieval, clustering, k-means, experiments
parent: text-clustering
---

On 7,487 Reuters stories in six categories, clustered into six by k-means, the residual sum of squares (RSS) separated different clusterings by little, and the choices k-means leaves open decided among them. Ten random starts ended within about one percent in RSS but ranged in purity from 0.703 to 0.803. k-means++ seeding did not lower RSS (median 6,568 over 150 runs, against 6,567 for random seeds). Keeping the best of five runs lowered median RSS and median NMI, and over 300 runs RSS and NMI were positively correlated (Spearman's $\rho = 0.30$). Neither the RSS curve nor AIC with unit variance points to six clusters. Spherical k-means had the higher NMI in 27 of 30 paired starts. Limits: one collection and representation, plain k-means++, and the editors' categories as the only standard.

Ten runs of k-means on the same news stories can return ten clusterings that the algorithm rates almost equally and that differ a great deal. Take 7,487 Reuters stories and ask each time for six clusters. The residual sum of squares (RSS), the quantity k-means minimizes, ranges only from 6,532.6 to 6,594.7 over the ten runs, about one percent. Yet in one run 80 percent of the stories share their cluster's majority category, and in another 70 percent do. The stories, the algorithm and the number of clusters were the same every time. Only the starting centroids changed, and they decided which of many clusterings with nearly the same RSS the run would reach.

[[k-means|The k-means algorithm]] alternates two steps, assigning each vector to its nearest centroid and moving each centroid to the mean of its members, and it stops at a local minimum of RSS. It is fully specified only once three things are fixed: the **starting centroids** (the seeds), the **number of clusters** $K$, and the **vectors** being clustered. The algorithm makes none of these choices, and each changes its result. They matter because RSS, the only guide when documents carry no labels, can separate clusterings that differ greatly in content by very little.

This page assumes the objective RSS, the two steps, the proof of convergence and the local minima of [[k-means|The k-means Algorithm]], including its six points and its rectangle; purity, normalized mutual information and the Rand index from [[clustering-evaluation|Evaluating Clusterings]]; the adjusted Rand index from [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]]; and mutual information and $\chi^2$ for a term from [[feature-selection|Feature Selection]]. It is the home of k-means++, restarts, cluster labeling, the choice of $K$ for k-means with its AIC penalty, spherical k-means, and the six-category Reuters collection that the other clustering pages measure on. It follows Manning, Raghavan and Schütze (2008, §16.4, §16.4.1 and §17.7), Arthur and Vassilvitskii (2007) and Dhillon and Modha (2001). The scripts behind its numbers are named in the next section. Numbers are rounded as printed.

## The six-category Reuters collection and its vectors

The Reuters stories clustered on this page are the Reuters-21578 newswire collection (Lewis, 1997) of [[text-classification|Text Classification]], in the ApteMod version of 10,788 stories distributed with NLTK, restricted to the stories with exactly one category from six: `earn` (earnings reports), `acq` (acquisitions), `crude` (oil), `trade`, `money-fx` (currency markets) and `interest` (interest rates). That leaves 7,496 stories, from the training and test portions together. The 9 of them that contain none of the feature terms below are set aside, which leaves 7,487. The categories are very unequal in size: 3,918 `earn` stories and 2,292 `acq`, against 271 to 373 for each of the other four.

Each story was lowercased, split into runs of letters, filtered against the 33-word stop list that [[stop-words|Stop Words]] describes plus *said*, with words of one letter dropped, and stemmed with the [[porter-stemmer|Porter stemmer]] (so a one-letter stem such as `v`, from *vs*, remains). The 3,000 terms that occur in the most stories, among those in at least three, became the features. Each was weighted by [[tf-idf|TF-IDF]] with logarithmic term frequency, $(1 + \log_{10} \mathit{tf}) \log_{10}(N/\mathit{df})$ with $N$ and $\mathit{df}$ counted over the 7,496 stories, and each story's vector was scaled to unit length. On unit vectors, squared Euclidean distance is $2 - 2\cos\theta$, so k-means distances between documents follow [[cosine-similarity|cosine similarity]].

The categories play no part in the clustering. They are used afterward to judge it, with purity, normalized mutual information (NMI), the Rand index (RI) and the adjusted Rand index (ARI). The first three range from 0 to 1, higher meaning closer agreement with the categories. The adjusted Rand index is 1 for identical partitions and has expected value 0 for unrelated ones. Purity is the easiest to read: the share of stories that belong to their cluster's majority category.

The Reuters numbers come from `tools/experiments/clustering/reuters_kmeans.py` (the ten-run tables, the contingency table and RSS by $K$), `reuters_restarts.py` (the 30-seed and 150-run measurements, stored in `reuters_restarts.json`) and `reuters_labels.py` (the labels, the single-cluster RSS, the spherical runs and the correlation); the small examples and worked problems come from `lloyd_worked.py` in the same folder of the site repository. The runs are seeded, and equally frequent feature terms are put in a fixed order (by the first story that contains them, then alphabetically), so a rerun reproduces every number here. The order matters more than it might seem. With equally frequent terms in a different order the vectors are the same, but sums are rounded differently, and a story almost equally near two centroids can tip a run into a different local minimum. On 21 December 2026, with Python 3.11, NLTK 3.10.4 and NumPy 2.4.6, `reuters_kmeans.py` reproduced the ten-run tables, the contingency table and the RSS by $K$, and `reuters_labels.py --check` confirmed the stored results.

## Starting centroids decide which local minimum k-means reaches

K-means converges to a local minimum of RSS, and which minimum it reaches depends on where it starts. The simplest initialization picks $K$ documents at random as the starting centroids. On the 7,487 Reuters stories with $K = 6$, ten runs from ten random starts gave:

| Measure | Lowest of 10 runs | Highest of 10 runs |
|---|---|---|
| RSS | 6,532.6 | 6,594.7 |
| Purity | 0.703 | 0.803 |
| NMI | 0.372 | 0.496 |
| Rand index | 0.659 | 0.721 |
| Iterations to converge | 16 | 69 |

RSS varied by about one percent while purity ranged over ten points and NMI over twelve. Many quite different partitions of this collection have nearly the same RSS, and the start decides which one is found.

The standard remedy is **restarts**: run k-means several times from different seeds and keep the result with the lowest RSS. It is sound as far as it goes, because RSS is the quantity k-means minimizes and the only one available when there are no labels. It does not promise the clustering a person would prefer. Of the ten random runs on Reuters, the one with the lowest RSS had purity 0.788, high but not the highest of the ten.

Manning, Raghavan and Schütze (2008, §16.4) name one way a start goes wrong and three remedies. An **outlier**, a document far from all others, chosen as a seed often keeps any other document from joining it, and the run ends with a one-document cluster although a clustering with lower RSS probably exists. Their remedies are to exclude outliers from the seeds, to try several starts and keep the one with the lowest cost, and to take seeds from another method, such as a hierarchical clustering of a small random sample. A further method in the same section seeds each cluster with the centroid of about ten random vectors, which need not be a document at all.

## k-means++: seeds drawn in proportion to squared distance

Choosing better starting points is the other remedy. Random seeds can fall close together, in one dense region, leaving other regions without a centroid. Random seeding also comes with no guarantee: Arthur and Vassilvitskii (2007, §1) point out that the ratio of the RSS k-means reaches to the optimum can be unbounded, with high probability, under random seeding, and the rectangle of [[k-means|The k-means Algorithm]], stretched, shows the ratio growing without limit. **k-means++** (Arthur and Vassilvitskii, 2007, §2.2) spreads the seeds out. It picks the first seed uniformly at random from the documents. Each later seed is drawn at random with probability proportional to $D(x)^2$, the squared distance from a document $x$ to the nearest seed already chosen:

$$P(x \text{ is chosen next}) = \frac{D(x)^2}{\sum_{x'} D(x')^2},$$

where the sum runs over all documents $x'$. Documents far from every existing seed are therefore likely to be picked, and a document that is already a seed has $D(x) = 0$ and cannot be picked again. After the $K$ seeds are drawn, k-means runs from them as usual.

Arthur and Vassilvitskii (2007, Theorem 3.1) prove that for any set of points the expected RSS of this seeding is at most $8(\ln K + 2)$ times the optimum. They prove it of the seeds themselves, before any k-means iteration, and the iterations that follow "can then only decrease" RSS (§3). The bound is on an expectation, taken over the random draws of the seeding. It says nothing about a single run. The logarithmic factor cannot be removed: the authors show that the bound is "tight within a constant factor", since this seeding is "no better than 2(ln k)-competitive" (§4, Theorem 4.1). By their account (§1), Ostrovsky and colleagues had independently proposed much the same seeding and shown it within a constant factor of the optimum on data that meet a separation condition; Arthur and Vassilvitskii's bound holds on all data. On a particular dataset the actual expectation can lie far below the bound. For $K = 2$ the bound is $8(\ln 2 + 2) \approx 21.5$ times the optimum, and on the rectangle below the seeding's expected cost is 2.8 times.

The authors also tested the method, in what they call "preliminary experiments" (§6): 20 trials for each case, on one synthetic dataset of 25 well-separated Gaussian clusters and three real ones (Cloud, Intrusion and Spam, with 1,024 to 494,019 points in 10 to 58 dimensions), for $K$ = 10, 25 and 50. They report that k-means++ "consistently outperformed" random seeding, with lower average and lowest RSS, "in some cases by several orders of magnitude", and faster runs, which they attribute to fewer iterations (§6.3). Their own result tables include one exception to the speed: on the synthetic data at $K = 50$, k-means++ was 1.62 percent slower on average (Table 1). Whether a collection of news stories with six clusters behaves like their datasets is the question the Reuters runs below answer.

### k-means++ worked exactly on a rectangle and on six points

Two small cases from [[k-means|The k-means Algorithm]], where the seeds decide the outcome, can be worked out exactly under k-means++. They show when spreading the seeds helps a great deal and when it barely helps.

**The rectangle.** Four points at $(0, 0)$, $(0, 2)$, $(6, 0)$ and $(6, 2)$, with $K = 2$. K-means ends in the bad top-and-bottom clustering (RSS 36, against 4 for the left-and-right one) exactly when both seeds are on the same side. Random seeding picks two of the four points, and 2 of the 6 possible pairs are on the same side, so it fails with probability $1/3$.

**Example (ten restarts on the rectangle).** Ten runs from random seeds all fail with probability $(1/3)^{10} \approx 1.7 \times 10^{-5}$. One good run is enough, and the lowest RSS picks it out. On the rectangle, restarts work because the two outcomes differ so much in RSS, 36 against 4.

Careful seeding fixes the rectangle in a single run. With k-means++, suppose the first seed is $(0, 0)$. The squared distances to the other points, which are their weights for the second draw, are:

| Candidate | $(0, 2)$ | $(6, 0)$ | $(6, 2)$ | Total |
|---|---|---|---|---|
| $D(x)^2$ | 4 | 36 | 40 | 80 |
| Probability | 0.05 | 0.45 | 0.50 | 1 |

The second seed lands on the same side with probability $4/80 = 0.05$. By symmetry the same holds whichever corner comes first, so k-means++ fails with probability 0.05 instead of $1/3$.

The same table gives the expected RSS of the seeds themselves, before any iteration. If the second seed is on the same side, the two far corners are each at squared distance 36 from their nearest seed, a cost of 72. Otherwise the two corners that are not seeds are each at squared distance 4 from one, a cost of 8. The expectation is $0.05 \times 72 + 0.95 \times 8 = 11.2$, which is 2.8 times the optimum of 4. The guarantee allows 21.5 times.

**Example (a wider rectangle).** Widening the rectangle makes k-means++ fall into the bad clustering less often, although the bad clustering then costs far more. With width $w$ and height 2, the three candidates for the second seed are at squared distances 4, $w^2$ and $w^2 + 4$ from the first, a total of $2w^2 + 8$. Only the first is on the same side, so the failure probability is $4/(8 + 2w^2)$. At $w = 20$ that is $4/808 \approx 0.005$, against 0.05 at width 6, while the bad clustering's RSS, $w^2$, grows from 36 to 400. The seeding is most careful exactly where a mistake would cost most, which is the idea the guarantee rests on.

**The six points.** The six points of [[k-means|The k-means Algorithm]] are $A = (1, 1)$, $B = (1.5, 2)$, $C = (3, 4)$, $D = (5, 7)$, $E = (3.5, 5)$ and $F = (4.5, 5)$, with $K = 2$. Seven of the 15 seed pairs lead to the optimum, $\{A, B\}$ and $\{C, D, E, F\}$ with RSS 7.875, and eight to the local minimum $\{A, B, C\}$ and $\{D, E, F\}$ with RSS 10.67. So random seeding succeeds with probability $7/15 = 0.47$. For k-means++, each row of the next table takes one first seed. It lists the squared distance from that seed to each other point, which is the weight with which the point is drawn as the second seed, and marks in bold the second seeds that lead to the optimum.

| First seed | A | B | C | D | E | F | Total | P(optimum) |
|---|---|---|---|---|---|---|---|---|
| A | | **1.25** | **13** | 52 | **22.25** | **28.25** | 116.75 | 0.555 |
| B | **1.25** | | **6.25** | 37.25 | **13** | **18** | 75.75 | 0.508 |
| C | **13** | **6.25** | | 13 | 1.25 | 3.25 | 36.75 | 0.524 |
| D | 52 | 37.25 | 13 | | 6.25 | 4.25 | 112.75 | 0 |
| E | **22.25** | **13** | 1.25 | 6.25 | | 1 | 43.75 | 0.806 |
| F | **28.25** | **18** | 3.25 | 4.25 | 1 | | 54.75 | 0.845 |

For the first row, $(1.25 + 13 + 22.25 + 28.25)/116.75 = 64.75/116.75 = 0.555$. Each first seed has probability $1/6$, so the success probability is the mean of the last column, 0.54. That is only a little better than random seeding's 0.47.

Both figures depend on one tie. Seeded with $A$ and $D$, point $C$ is at squared distance 13 from each, and [[k-means|The k-means Algorithm]] shows that the tie decides the outcome: with $C$ in $A$'s cluster the run ends at the local minimum, with $C$ in $D$'s at the optimum. The script behind both pages breaks a first-step tie in favor of the lower-numbered cluster and numbers the clusters alphabetically by seed, so $C$ goes with $A$. That is the rule behind 7 of 15 and 0.54. If the tie went to the seed drawn first, the pair would succeed when $D$ is drawn first. The $D$ row would then read $52/112.75 = 0.461$, and the k-means++ probability would be 0.62. If the tie always went to $D$, random seeding would succeed for 8 of the 15 pairs, 0.53, and k-means++ with probability 0.69. Under every rule k-means++ does somewhat better than random seeding and far from perfectly.

The gain on the six points is small for a reason the table shows. The bad outcome costs a third more than the optimum (10.67 against 7.875), against nine times more on the rectangle (36 against 4), and seed pairs of both kinds are spread out: the farthest pair, $A$ and $D$, is itself the pair whose result hangs on a tie. Spreading the seeds does not separate good starts from bad ones here. k-means++ protects against seeds bunched in one group, not against every poor start.

### Ten k-means++ runs on Reuters

Reuters could behave like the rectangle, where careful seeding helps greatly, or like the six points, where it barely helps. The same ten runs on the 7,487 stories with $K = 6$, seeded by k-means++, gave:

| Measure | Lowest of 10 runs | Highest of 10 runs |
|---|---|---|
| RSS | 6,528.7 | 6,582.7 |
| Purity | 0.713 | 0.839 |
| NMI | 0.352 | 0.586 |
| Rand index | 0.652 | 0.778 |
| Iterations to converge | 15 | 54 |

In these ten runs k-means++ found a slightly lower RSS than random seeding, both at best and at worst, and needed at most 54 iterations against 69. Its range of purity and NMI was, if anything, wider. Its lowest-RSS run had purity 0.744, NMI 0.382 and Rand index 0.652, lower on all three than the lowest-RSS random run (purity 0.788). The extremes of ten runs are noisy, so the next section repeats the comparison with 30 seeds.

## Thirty seeds: what seeding and restarts change on Reuters

On the 7,487 Reuters stories with $K = 6$, k-means was run from 30 seeds for each seeding method (seeds 0, 5, ..., 145 of 150 stored runs of each kind). The table reports the median and interquartile range (the middle half of the 30 values), with iterations rounded to whole numbers:

| Measure | Random seeds | k-means++ |
|---|---|---|
| RSS | 6,559 (6,549 to 6,575) | 6,571 (6,563 to 6,583) |
| Purity | 0.784 (0.740 to 0.803) | 0.782 (0.741 to 0.828) |
| NMI | 0.459 (0.401 to 0.509) | 0.486 (0.433 to 0.553) |
| Rand index | 0.703 (0.662 to 0.737) | 0.730 (0.700 to 0.763) |
| Adjusted Rand index | 0.305 (0.215 to 0.395) | 0.374 (0.301 to 0.455) |
| Iterations | 28.5 (21 to 39) | 26.5 (21 to 47) |

On this collection, k-means++ did **not** find tighter clusterings than random seeding. Its median RSS over these 30 runs is slightly higher. Over all 150 runs of each kind the two RSS distributions are practically identical: medians 6,567 and 6,568, and a two-sided Mann-Whitney test finds no evidence of a difference ($p = 0.72$). Both methods reached the same lowest RSS, 6,526.9, in some run. So Reuters behaves like the six points rather than the rectangle. The guarantee of Arthur and Vassilvitskii bounds how bad the seeding can be in expectation; it does not promise an improvement where random seeds already do about as well. Why they do so well here, with six clusters and categories of very unequal size, is an open question on this page: no run here compares the two seedings at another $K$ or with other category sizes.

k-means++ had the higher median NMI and adjusted Rand index over these 30 seeds, 0.486 against 0.459 and 0.374 against 0.305 (two-sided Mann-Whitney p = 0.08 for NMI and 0.04 for the adjusted Rand index). Over all 150 runs of each kind the gap nearly vanishes: NMI medians 0.461 and 0.464, adjusted Rand medians 0.324 and 0.336, and two-sided Mann-Whitney tests find no evidence of a difference (p = 0.49 and 0.40). So the 30-seed advantage does not hold up over the larger sample.

**Restarts** were measured the same way. For each of 30 replicates, k-means was run $r$ times from different seeds (replicate $i$ uses seeds $5i$ to $5i + r - 1$) and the lowest-RSS result kept:

| Seeding | Restarts $r$ | RSS | NMI | Adjusted Rand |
|---|---|---|---|---|
| Random | 1 | 6,559 (6,549 to 6,575) | 0.459 (0.401 to 0.509) | 0.305 (0.215 to 0.395) |
| Random | 3 | 6,548 (6,533 to 6,554) | 0.425 (0.397 to 0.490) | 0.276 (0.205 to 0.337) |
| Random | 5 | 6,544 (6,533 to 6,550) | 0.425 (0.397 to 0.479) | 0.273 (0.205 to 0.328) |
| k-means++ | 1 | 6,571 (6,563 to 6,583) | 0.486 (0.433 to 0.553) | 0.374 (0.301 to 0.455) |
| k-means++ | 3 | 6,549 (6,541 to 6,556) | 0.457 (0.404 to 0.503) | 0.293 (0.243 to 0.365) |
| k-means++ | 5 | 6,542 (6,533 to 6,547) | 0.435 (0.397 to 0.474) | 0.286 (0.207 to 0.341) |

**Example (what the best of five buys).** On Reuters, keeping the best of five runs lowered RSS and lowered agreement with the six categories. Restarts did their job on RSS: the median fell by 15.5 with random seeds and 28.6 with k-means++, and its spread narrowed. With either seeding, the best of five had a lower median NMI and adjusted Rand index than a single run.

A common assumption is "lower RSS means a better clustering." On Reuters it fails. Across all 300 runs, RSS and NMI are positively correlated: Spearman's $\rho = 0.30$, with a 95 percent interval of 0.20 to 0.40 by Fisher's transformation and a two-sided p-value of $9 \times 10^{-8}$. A *worse* RSS went with a *better* match to the labels. The site's reading of why: the lowest-RSS clustering of ten k-means++ runs (RSS 6,528.7, shown in the next section) splits the large `earn` category into several tight groups and merges the small categories, and minimizing RSS harder moves toward clusterings of that kind. That reading rests on one clustering's contingency table, not on all 300 runs.

{{figure: rss-vs-nmi.svg | RSS against NMI for 150 runs with random seeds and 150 with k-means++ seeds, K = 6. Notice that the two seeding methods cover the same range of RSS, and that the runs with the lowest RSS, at the left, do not have the highest NMI; if anything the trend runs the other way.}}

None of this makes restarts or k-means++ a mistake. Without labels, RSS is the only guide, and both reliably find low-RSS clusterings. The measurements show what that objective means on this collection: tight clusters, not necessarily the categories a person had in mind.

One widely used library lets k-means++ stand in for restarts by default. In scikit-learn 1.10.0 (documentation accessed 21 December 2026), `KMeans` seeds with k-means++ by default and, since version 1.4, runs it only once by default (`n_init='auto'`), while random seeding gets ten runs with the lowest RSS kept; the documentation still recommends several runs "for sparse high-dimensional problems". Its seeding is not the plain k-means++ measured here but a "greedy k-means++", which makes several trials at each draw and keeps the best (scikit-learn documentation, `sklearn.cluster.KMeans`). Arthur and Vassilvitskii (2007, §7) already reported that k-means++ "generally performed better" when it drew several candidates at each step and greedily kept the best, and added that "our proofs do not carry over to this scenario": the $8(\ln K + 2)$ bound is not proved for that default. The Reuters runs say nothing directly about that variant.

## The lowest-RSS of ten k-means++ runs splits earnings reports and merges the small categories

The lowest-RSS clustering found by ten k-means++ runs on the 7,487 Reuters stories with $K = 6$ (RSS 6,528.7, purity 0.744) shows what a low-RSS clustering of this collection looks like. As a contingency table of clusters against categories:

| Cluster | earn | acq | crude | trade | money-fx | interest |
|---|---|---|---|---|---|---|
| 1 | 413 | 2,069 | 94 | 0 | 2 | 3 |
| 2 | 515 | 0 | 0 | 0 | 0 | 0 |
| 3 | 835 | 0 | 0 | 0 | 0 | 0 |
| 4 | 866 | 1 | 0 | 0 | 0 | 0 |
| 5 | 512 | 0 | 0 | 0 | 0 | 0 |
| 6 | 777 | 222 | 279 | 326 | 305 | 268 |

K-means divided `earn` into four nearly pure clusters. It put all of `trade`, nearly all of `money-fx` and `interest`, and three quarters of `crude` together in one. The highest-weighted terms of each centroid show what separates the four `earn` clusters: dividend announcements (`qtly`, `div`), results reporting a loss (`loss`), results tables marked by `st` and `qtr` (from "1st qtr", once the digits are stripped), and results tables marked by `nine` and `mth` (nine-month figures). These are formulaic notices with distinctive vocabularies. The mixed cluster's top terms include `rate`, `billion`, `bank`, `trade` and `market`, the shared language of economic news.

By its own objective, this is a good clustering. In the site's reading, splitting a large, internally varied category lowered RSS more than separating four small categories with overlapping vocabulary would have; no run here isolates that cause. The clusters are coherent. They are not the categories the Reuters editors chose. Judging a clustering against labels always meets this difficulty, which [[clustering-evaluation|Evaluating Clusterings]] takes up.

The objective also carries an assumption about shape. Each k-means cluster is the part of the collection inside a convex cell around its centroid, as [[k-means|The k-means Algorithm]] proves, and RSS charges every document by its squared distance from one center. So the method favors compact, roughly ball-shaped groups, and a broad category can cost less as several balls than as one. Density-based methods drop the convexity; [[dbscan-outlier-detection|Detecting Outliers Using DBSCAN]] works one by hand.

## Naming the clusters: centroid weights, mutual information and headlines

A clustering is useful to a person only once its clusters have names. Manning, Raghavan and Schütze (2008, §17.7) distinguish two families of labeling methods.

- **Cluster-internal labeling** uses only the cluster itself. Two standard labels are the terms with the highest weights in the centroid, and the title of the document nearest the centroid.
- **Differential labeling** compares the cluster with the others. It scores each term by how strongly its presence is associated with membership in the cluster, using a feature-selection measure such as mutual information or the $\chi^2$ statistic of [[feature-selection|Feature Selection]], with the cluster in the place of the class.

For differential labeling, each term and cluster give a two-by-two table of document counts. Take the stem `qtly` and cluster 2 of the lowest-RSS Reuters clustering, the 515 dividend announcements. Of the 7,487 stories, 426 contain `qtly` and are in the cluster ($N_{11}$), 28 contain it and are not ($N_{10}$), 89 are in the cluster without it ($N_{01}$), and 6,944 are neither ($N_{00}$). The formula of [[feature-selection|Feature Selection]] gives the mutual information as a sum of one term per cell:

$$I = \tfrac{426}{7487} \log_2 \tfrac{7487 \times 426}{454 \times 515} + \tfrac{89}{7487} \log_2 \tfrac{7487 \times 89}{7033 \times 515} + \tfrac{28}{7487} \log_2 \tfrac{7487 \times 28}{454 \times 6972} + \tfrac{6944}{7487} \log_2 \tfrac{7487 \times 6944}{7033 \times 6972},$$

which is $0.2145 - 0.0290 - 0.0146 + 0.0783 = 0.2491$ bits. Its $\chi^2$ statistic is 5,705. Compare the stem `ct` (cents). It occurs in 509 of the cluster's 515 stories, more than `qtly` does, but also in 2,519 of the 6,972 stories outside. Its mutual information is 0.0883 bits. The centroid lists `ct` because it is frequent in the cluster. The differential score ranks it far below `qtly` because it is frequent elsewhere too.

The table gives the eight highest-scoring terms under each method for the six clusters of the contingency table. Terms are Porter stems. A minus sign marks a term that is *less* frequent inside the cluster than outside.

| Cluster | Centroid weight | Mutual information |
|---|---|---|
| 1 (2,581 stories, mostly `acq`) | share, stock, acquir, it, compani, ha, common, inc | v (−), net (−), shr (−), qtr (−), ct (−), rev (−), acquir, note (−) |
| 2 (515, `earn`) | qtly, div, pai, record, prior, april, ct, set | div, qtly, record, pai, prior, april, v, ct |
| 3 (835, `earn`) | loss, v, profit, shr, rev, net, th, ct | loss, shr, v, net, th, rev, ct, qtr |
| 4 (867, `earn`) | v, shr, net, st, ct, qtr, rev, avg | shr, v, net, qtr, st, ct, rev, it (−) |
| 5 (512, `earn`) | rd, nine, mth, v, shr, net, qtr, ct | rd, nine, mth, qtr, shr, v, net, ct |
| 6 (2,177, mixed) | rate, billion, bank, pct, he, trade, from, market | lt (−), he, ct (−), v (−), shr (−), rate, last, rev (−) |

Three observations on this clustering follow from the table.

- **For the small, formulaic clusters the two methods nearly agree.** Clusters 2 to 5 share seven or eight of their eight terms. The $\chi^2$ lists are close to the mutual information lists everywhere: they share six to eight terms in every cluster. Manning, Raghavan and Schütze (2008, §17.7) found almost no difference between the two on their own example, a k-means clustering of the first 10,000 Reuters-RCV1 stories into ten clusters, and omit $\chi^2$ from their table for that reason.
- **Differential labels can name a cluster by what it lacks.** Both scores reward association in either direction, as [[feature-selection|Feature Selection]] shows. For cluster 1, seven of the top eight mutual information terms are earnings-table vocabulary that is *absent* from acquisition stories. For cluster 6, five of eight are absences, among them `lt`, the remnant of the HTML entity `&lt;` that marks company names and ticker symbols in the corpus files. Such terms separate the cluster from the rest very well and tell a reader nothing about its content. Keeping only terms more frequent inside the cluster gives `acquir, it, common, compani, stock, sharehold, acquisit, share` for cluster 1 and `he, rate, last, market, trade, report, see, would` for cluster 6.
- **Centroid labels pick up frequent, uninformative terms.** The centroid lists include `it` (from *its*, since *it* itself is on the stop list), `ha` (from *has*), `inc`, `he` and `from`. Manning, Raghavan and Schütze (2008, §17.7) name this weakness of cluster-internal labeling: it cannot tell a term frequent in the cluster from one frequent in the whole collection. They also report that combining a differential test with a penalty for rare terms "often gives the best labeling results", because rare terms need not represent the cluster as a whole.

The story nearest each centroid gives the third kind of label, its headline. For clusters 1 to 6 these are, with ticker symbols removed: "First Financial bids for Comdata"; "Shawmut Corp sets regulary dividend" (as spelled in the corpus); "Mischer Corp 4th qtr loss"; "Roto-Rooter Inc 1st qtr net"; "Stanadyne Inc 3rd qtr net"; and "IMF, World Bank to meet amid new inflation fears". A headline is easier to read than a term list. It can also mislead, since one story stands for thousands: the headline of cluster 6 is a `trade` story, and the cluster holds five other categories. Manning, Raghavan and Schütze (2008, §17.7) meet the same problem: in their example, the title nearest an oil cluster's centroid is about a hurricane, whose stories joined the cluster only through its effect on oil prices.

A language model can write the label instead. The library's note on [[clio-privacy-preserving-insights|Clio]] reports a system that has Claude 3.5 Sonnet name each k-means cluster of conversation summaries from 50 summaries inside it and 50 nearby summaries outside it, so that the name distinguishes the cluster from its neighbors. Read against the two families above, that is a differential label written in words, which is this page's comparison and not the note's.

## Choosing the number of clusters

Six clusters were asked for because Reuters has six categories. Without labels, $K$ has to come from somewhere else, and on the 7,487 stories neither the RSS curve nor a standard criterion supplies it. K-means needs $K$ in advance, and RSS cannot choose it directly, because the lowest attainable RSS falls as $K$ grows until every distinct document is its own cluster, where it is zero (Problem 1 below proves it; Manning, Raghavan and Schütze, 2008, §16.4.1, state it). The lowest RSS found in five k-means++ runs for each $K$:

| K | 2 | 3 | 4 | 5 | 6 | 8 | 10 | 12 | 15 | 20 |
|---|---|---|---|---|---|---|---|---|---|---|
| RSS | 6,848 | 6,684 | 6,639 | 6,591 | 6,529 | 6,474 | 6,399 | 6,354 | 6,283 | 6,199 |

Repeating this with 30 k-means++ runs for each of nine values of $K$ from 2 to 50 (2, 3, 4, 6, 8, 12, 20, 30 and 50) shows the shape of the curve and how much it varies from run to run. With two clusters all 30 runs reached the same RSS, 6,848.3. With three, 29 runs reached 6,683.6 and one stopped at 6,825.1. From four clusters on, the runs spread out, and the lowest of 30 runs is 20 to 40 below the median.

{{figure: rss-by-k.svg | RSS against the number of clusters K on Reuters, the median of 30 k-means++ runs with its interquartile range as a band, and the lowest of the 30. Notice that RSS falls as K grows, steeply from two to three clusters and then steadily, with no knee and nothing special at six, the number of categories.}}

Manning, Raghavan and Schütze (2008, §16.4.1) give two approaches.

- **Look for a knee.** Plot the lowest RSS of several runs against $K$ and choose the point after which adding clusters helps much less. On the 7,487 Reuters stories the largest drop is from two clusters to three. After that, RSS falls by roughly 15 to 60 per added cluster with no clear knee, and nothing in the curve points to six, the number of categories. Their own example, 1,203 Reuters-RCV1 stories from four categories, has two flattenings, at four and at nine clusters, and they conclude that "there is seldom a single best number of clusters" (§16.4.1, Figure 16.8).
- **Penalize complexity.** Choose the $K$ that minimizes $\mathrm{RSS}(K) + \lambda K$, where the penalty $\lambda$ charges for each additional cluster (their Equation 16.11). Choosing $\lambda$ is then the problem. They suggest that a value that worked on similar data in the past may serve, for example when news stories from one newswire are clustered periodically. The Akaike information criterion gives one principled choice, $\lambda = 2M$ for $M$ dimensions.

**Where $2M$ comes from.** The Akaike information criterion (AIC) chooses the model that minimizes $-2L + 2q$, where $L$ is the model's largest log-likelihood and $q$ its number of free parameters. Manning, Raghavan and Schütze (2008, §16.4.1, Equation 16.12) state the criterion without deriving it, and so does this page; [[akaike-information-criterion|Akaike's Information Criterion, Derived]] derives it. To apply it, read a k-means clustering as a probability model: each document is drawn from a Gaussian centered on its cluster's centroid, with variance 1 in every coordinate. The log-density of a document $\vec{x}$ in cluster $k$, with centroid $\vec{\mu}_k$, is then $-\frac{M}{2} \log 2\pi - \frac{1}{2} \lvert \vec{x} - \vec{\mu}_k \rvert^2$. Summing over the $N$ documents,

$$L = -\frac{NM}{2} \log 2\pi - \frac{1}{2}\, \mathrm{RSS}, \qquad \text{so} \qquad -2L = \mathrm{RSS} + NM \log 2\pi.$$

The last term is the same for every $K$ and drops out of the comparison. The free parameters are the coordinates of the $K$ centroids, $q = KM$. So AIC minimizes $\mathrm{RSS}(K) + 2MK$ (Manning, Raghavan and Schütze, 2008, §16.4.1, Equation 16.13). [[model-based-clustering|Model-Based Clustering and the EM Algorithm]] makes the probability model precise.

The penalty $2M$ rests on the variance being fixed at 1. With variance $\sigma^2$ in every coordinate, $-2L = \mathrm{RSS}/\sigma^2 + NM \log(2\pi\sigma^2)$, and AIC minimizes $\mathrm{RSS}(K) + 2M\sigma^2 K$. Unit-length TF-IDF vectors in 3,000 dimensions vary far less than 1 per coordinate. Around the single mean of the 7,487 Reuters stories the variance per coordinate is $7{,}135.7/(7{,}487 \times 3{,}000) \approx 3.2 \times 10^{-4}$, so a variance of 1 overstates the penalty about three thousandfold. The count $q = KM$ also leaves out the cluster assignments, which the model fits as well. Manning, Raghavan and Schütze make the same two simplifications: they take $L(K) = -\tfrac{1}{2}\mathrm{RSS}_{\min}(K)$ "modulo a constant", which holds only with the variance fixed at 1 (the site's arithmetic), and $q(K) = KM$ (§16.4.1). They add that AIC's derivation assumes, among other things, independent and identically distributed data, which holds only approximately in information retrieval, so that AIC "can rarely be applied without modification in text clustering". The Gaussian picture fits text clusters loosely in another way too: on 13,297 NSF grant abstracts in eight clusters, Dhillon and Modha (2001, §3.5, Examples 2.D and 2.E) found most documents at a cosine of 0.4 or less from their cluster's normalized centroid, and judged a Gaussian around the mean "hardly a tenable model".

**Example (AIC on Reuters).** With $M = 3{,}000$ features and the variance fixed at 1, AIC chooses a single cluster for the 7,487 stories. That outcome is a consequence of the variance assumption, not a finding about the collection. The penalty is $\lambda = 6{,}000$ per cluster, and no step in the table of RSS by $K$ lowers RSS by anything close to that, so within the table the choice is $K = 2$. Below the table it is $K = 1$. One cluster has RSS 7,135.7, so going to two clusters, at the lowest RSS found for $K = 2$, lowers RSS by 287 and costs 6,000. Three or more clusters could never win: with unit vectors the RSS of one cluster is at most $N = 7{,}487$, less than the 12,000 that two extra clusters cost. Manning, Raghavan and Schütze (2008, §16.4.1) report the same outcome on their RCV1 example, where $M$ is about 50,000 and AIC chooses $K = 1$ although four clusters match the categories. Problem 2 below finds the values of $\lambda$ that would select each $K$ on Reuters.

With labels available, the external measures can be plotted against $K$ as well. On the 7,487 stories the median adjusted Rand index over 30 k-means++ runs peaks at $K = 6$, the number of categories ([[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]] shows the curves). But labels are exactly what clustering usually lacks, and a measure that needs them cannot choose $K$ for an unlabeled collection. The silhouette, a label-free measure that can compare clusterings with different $K$, is defined and worked in [[clustering-evaluation|Evaluating Clusterings]]; the Reuters runs were not scored with it.

Sometimes the application sets $K$. Manning, Raghavan and Schütze (2008, §16.2.1) write that $K$ is often "nothing more than a good guess based on experience or domain knowledge", and that an application can constrain it: the Scatter-Gather browsing interface could show no more than about ten clusters per layer on the monitors of the early 1990s.

## Feature scaling: Euclidean distance weighs features by their units

K-means uses Euclidean distance, which adds up the squared differences in every feature, so a feature measured in large units outweighs one measured in small units whatever their importance. [[gaussian-mixture-models|Gaussian Mixture Models]] works a four-point case. Four points at $(0, 0)$, $(0, 1)$, $(10, 0)$ and $(10, 1)$, the second coordinate in meters, are best split by the first coordinate (RSS 1, against 100 for the split by the second). With the second coordinate in centimeters, the same points are best split by the second (RSS 100, against 10,000). The data did not change, only the units.

TF-IDF vectors largely avoid the problem. Every coordinate is a term weight in the same units. The differences in scale that IDF introduces are intended: a rare term is meant to count for more. And length normalization removes differences in document length.

Objects described by features in different units need a decision that text vectors do not. One remedy is **standardizing** each feature: subtracting its mean and dividing by its standard deviation, so that every feature has the same spread. That is itself a choice of weights, since it gives a feature that varies little the same influence as one that varies a great deal. A Gaussian mixture with full covariance matrices needs no such step: [[gaussian-mixture-models|Gaussian Mixture Models]] proves that, from correspondingly transformed starting values, its fit follows any change of units exactly (Theorem 4), so standardizing changes nothing.

## Spherical k-means: clustering by direction

TF-IDF vectors of unit length are already on one scale, but standard k-means still uses the lengths of its centroids. For text, the direction of a document vector usually carries the content and its length does not, which is why the vectors are normalized. Standard k-means on unit vectors produces centroids shorter than unit length, since the mean of unit vectors that point in different directions is shorter than 1.

**Spherical k-means** (Dhillon and Modha, 2001, §3.4) normalizes each centroid back to unit length after the update step and assigns each document to the centroid with the highest cosine similarity. Dhillon and Modha call the normalized centroids **concept vectors** (§3.2). The method maximizes the total cosine similarity between documents and their centers (their Equation 5), a problem they note is NP-complete to solve exactly. Standard k-means on unit vectors assigns a document by its Euclidean distance to centroids of varying length, which is not the same as assigning by cosine. Dhillon and Modha (2001, §3.6) show the difference in the boundaries: between two spherical clusters the boundary is a hyperplane through the origin, while between two standard clusters it is a hyperplane that in general misses the origin. So the two methods can produce different clusterings of the same vectors.

**Why it converges.** The argument mirrors the one for k-means, with a quantity that rises instead of one that falls. The objective is the total cosine $\sum_k \sum_{\vec{x} \in \omega_k} \vec{x} \cdot \vec{c}_k$, where the documents $\vec{x}$ and the centers $\vec{c}_k$ are unit vectors and $\omega_k$ is cluster $k$. Dhillon and Modha (2001, Lemma 3.1) prove that it never decreases from one iteration to the next, by the first two steps below; the third is the site's, following [[k-means|The k-means Algorithm]].

- *The assignment step cannot lower it.* With the centers fixed, each document contributes its dot product with its own center, and the step moves a document only to a center with a larger dot product.
- *The update step cannot lower it.* With the assignment fixed, cluster $k$ contributes $\sum_{\vec{x} \in \omega_k} \vec{x} \cdot \vec{c} = \vec{s}_k \cdot \vec{c}$, where $\vec{s}_k$ is the sum of its documents. By the [[probability-inequalities|Cauchy-Schwarz inequality]], $\vec{s}_k \cdot \vec{c} \le \lvert \vec{s}_k \rvert\, \lvert \vec{c} \rvert = \lvert \vec{s}_k \rvert$ for every unit vector $\vec{c}$, with equality exactly when $\vec{c} = \vec{s}_k / \lvert \vec{s}_k \rvert$. So the normalized sum, which is the normalized mean, is the best unit center, and the cluster's contribution becomes $\lvert \vec{s}_k \rvert$.
- *It stops.* There are finitely many assignments, each with one value of the objective. If the assignment changes only when the objective strictly rises and ties are broken consistently, no assignment recurs, exactly as in [[k-means|The k-means Algorithm]]. Dhillon and Modha themselves prove only that the objective converges, being nondecreasing and at most the number of documents (Corollary 3.1); they break ties at random.

The update needs $\vec{s}_k \ne \vec{0}$, which holds for nonempty clusters of TF-IDF vectors, whose coordinates are never negative.

A two-dimensional example shows how much shorter centroids get and why it matters. The mean of two orthogonal unit vectors, $(1, 0)$ and $(0, 1)$, is $(0.5, 0.5)$, of length 0.707. A cluster whose members point in many directions has a centroid shorter still. For a unit document $\vec{x}$ and a centroid $\vec{\mu}$ at angle $\theta$ from it,

$$\lvert \vec{x} - \vec{\mu} \rvert^2 = 1 + \lvert \vec{\mu} \rvert^2 - 2 \lvert \vec{\mu} \rvert \cos\theta,$$

which depends on the centroid's length as well as its direction.

**Example (a short centroid loses a document).** Standard k-means can assign a document to a centroid 35° away in preference to one pointing exactly along it. Take the document $\vec{x} = (1, 0)$, a short centroid $\vec{\mu}_1 = (0.3, 0)$ pointing exactly along it, and a unit-length centroid $\vec{\mu}_2$ at 35°. By cosine, $\vec{\mu}_1$ is the better match, 1 against 0.819. By squared distance, $\vec{\mu}_2$ is nearer, 0.362 against 0.490 (rounded to three decimals). Standard k-means sends the document to $\vec{\mu}_2$, and spherical k-means to $\vec{\mu}_1$. The formula says when this happens: the document goes to the centroid with the smaller $\lvert\vec{\mu}\rvert^2 - 2\lvert\vec{\mu}\rvert\cos\theta$ (the squared distance minus 1, here $0.490 - 1$ against $0.362 - 1$), so length counts as well as angle. At a fixed angle that quantity falls as the length grows toward $\cos\theta$, so among centroids shorter than $\cos\theta$, standard k-means prefers the longer, which belongs to the tighter cluster, over a looser one pointing the same way.

**The two measured on Reuters.** Spherical k-means was run on the 7,487 stories with $K = 6$ from the same 30 random starts as the standard runs of the 30-seed table, with the same seed documents. Values are medians with interquartile ranges, iterations rounded to whole numbers. The RSS of a spherical clustering is computed from the means of its clusters, so the two columns are comparable.

| Measure | Standard k-means | Spherical k-means |
|---|---|---|
| RSS | 6,559 (6,549 to 6,575) | 6,585 (6,578 to 6,600) |
| Purity | 0.784 (0.740 to 0.803) | 0.807 (0.783 to 0.825) |
| NMI | 0.459 (0.401 to 0.509) | 0.505 (0.471 to 0.543) |
| Rand index | 0.703 (0.662 to 0.737) | 0.737 (0.703 to 0.752) |
| Adjusted Rand index | 0.305 (0.215 to 0.395) | 0.381 (0.306 to 0.414) |
| Iterations | 28.5 (21 to 39) | 22.5 (17 to 29) |

Spherical k-means ended with a higher RSS in all 30 paired starts. That is expected but not guaranteed: RSS is not what spherical k-means optimizes, while each standard run stops at a local minimum of RSS that a different partition could in principle beat. It ended with a higher NMI in 27 of the 30 and a higher adjusted Rand index in 25. So on this collection, assigning by direction alone gave clusterings closer to the categories, at a slightly worse RSS. The site reads the difference as the effect of the short centroids of loose clusters, which the example above shows; the runs do not isolate that cause.

## Terms used on this page

- **Residual sum of squares (RSS):** the sum over all documents of the squared distance to their cluster's centroid; the quantity that neither step of k-means can raise.
- **Local minimum:** a clustering at which k-means stops because neither step changes it; it need not have the lowest RSS.
- **Seeds:** the starting centroids of a k-means run.
- **Restarts:** several runs from different seeds, keeping the one with the lowest RSS.
- **k-means++:** seeding in which each new seed is drawn with probability proportional to its squared distance from the nearest seed already chosen.
- **Purity, NMI, Rand index, adjusted Rand index:** external measures of agreement between a clustering and given categories, defined in Evaluating Clusterings and Clustering Measures Corrected for Chance.
- **Cluster-internal labeling:** naming a cluster from the cluster alone, by its heaviest centroid terms or the title of the document nearest its centroid.
- **Differential labeling:** naming a cluster by the terms most associated with membership in it, scored against the other clusters.
- **Akaike information criterion (AIC):** a model-selection rule that minimizes $-2L + 2q$; for k-means with unit variance, $\mathrm{RSS}(K) + 2MK$.
- **Standardizing:** subtracting a feature's mean and dividing by its standard deviation.
- **Spherical k-means:** k-means that assigns by cosine similarity and normalizes each centroid to unit length; its normalized centroids are **concept vectors**.

## Worked problems

Problems 1 and 4 are adapted from Exercises 16.13 and 16.4 of Manning, Raghavan and Schütze (2008, §16.7 and §16.4.1), restated and solved in our own words; Problem 4 adds a computed case of its own. Problems 2 and 3 are posed here on this page's data.

**Problem 1 (more clusters never cost more).** *Let $\mathrm{RSS}_{\min}(K)$ be the lowest RSS of any clustering of the collection into $K$ clusters. Prove that it decreases as $K$ grows.*

We prove that $\mathrm{RSS}_{\min}(K + 1) < \mathrm{RSS}_{\min}(K)$ whenever $\mathrm{RSS}_{\min}(K) > 0$ and $K$ is less than the number of documents. Once the minimum reaches zero it stays there.

Take a clustering into $K$ clusters with the lowest RSS, and suppose that RSS is positive. Then some cluster has a member $\vec{x}$ that differs from the cluster's mean $\vec{m}$, and that cluster has at least two members. Make $\vec{x}$ a cluster of its own. That is a clustering into $K + 1$ clusters, and the new singleton costs nothing. The members left behind, measured from the old mean $\vec{m}$, cost the old cluster's RSS minus $\lvert \vec{x} - \vec{m} \rvert^2$. Measured from their own mean they cost no more, because the mean minimizes the sum of squared distances to a set of points, as the update step of [[k-means|The k-means Algorithm]] shows. So the new clustering's RSS is at most $\mathrm{RSS}_{\min}(K) - \lvert \vec{x} - \vec{m} \rvert^2 < \mathrm{RSS}_{\min}(K)$, and the best clustering into $K + 1$ clusters has an RSS at least as low.

If $\mathrm{RSS}_{\min}(K) = 0$, every document coincides with its cluster's mean. Splitting any cluster with two or more members into two keeps the RSS at zero, so $\mathrm{RSS}_{\min}(K + 1) = 0$ as well. The complete statement is therefore: $\mathrm{RSS}_{\min}$ falls strictly until $K$ equals the number of distinct documents, and is zero from then on. The six points of [[k-means|The k-means Algorithm]] show the strict fall: 36.71, 7.875, 2.458, 1.125, 0.5 and 0 for $K = 1$ to 6. The result concerns the true minimum. The RSS that k-means actually finds can rise with $K$ in a single run, since each run ends at a local minimum.

**Problem 2 (which penalty selects which K).** *For the table of RSS by $K$ on Reuters, find the values of $\lambda$ for which the criterion $\mathrm{RSS}(K) + \lambda K$ selects six clusters, and the $K$ selected for every other $\lambda$.*

Six clusters are selected for $32.5 \le \lambda \le 51.67$. $K = 6$ beats a smaller $j$ when $\mathrm{RSS}(6) + 6\lambda \le \mathrm{RSS}(j) + j\lambda$, that is, when $\lambda \le (\mathrm{RSS}(j) - 6{,}529)/(6 - j)$. For $j = 5, 4, 3, 2$ the bounds are $62$, $110/2 = 55$, $155/3 = 51.67$ and $319/4 = 79.75$. The smallest is 51.67. $K = 6$ beats a larger $j$ when $\lambda \ge (6{,}529 - \mathrm{RSS}(j))/(j - 6)$. For $j = 8, 10, 12, 15, 20$ the bounds are $55/2 = 27.5$, $130/4 = 32.5$, $175/6 = 29.17$, $246/9 = 27.33$ and $330/14 = 23.57$. The largest is 32.5.

Repeating the comparison for every $K$ in the table gives the full picture:

| $\lambda$ | 0 to 16.8 | 16.8 to 23.2 | 23.2 to 32.5 | 32.5 to 51.67 | 51.67 to 164 | above 164 |
|---|---|---|---|---|---|---|
| $K$ selected | 20 | 15 | 10 | 6 | 3 | 2 |

Only six of the ten values of $K$ are ever selected. The others, 4, 5, 8 and 12, lie above the lower convex hull of the RSS curve and lose to a neighbor for every $\lambda$. The table uses RSS rounded to integers, the best of five runs each, and it stops at $K = 2$ and $K = 20$, so the end intervals describe the table and not the collection. The interval for six clusters is narrow, and nothing in the data singles it out in advance.

**Problem 3 (the spherical update).** *A cluster holds the unit vectors $(1, 0)$, $(0, 1)$ and $(0.6, 0.8)$. Find the unit center that maximizes the total cosine and the value it reaches. Compare the member $(0.6, 0.8)$ as a center.*

The best center is $(0.6644, 0.7474)$, with total cosine 2.4083. The sum of the three vectors is $\vec{s} = (1.6, 1.8)$, of length $\sqrt{1.6^2 + 1.8^2} = \sqrt{5.8} = 2.4083$. By the Cauchy-Schwarz argument of the convergence proof, the best unit center is $\vec{s} / \lvert \vec{s} \rvert = (0.6644, 0.7474)$, and the total cosine it reaches is $\lvert \vec{s} \rvert = 2.4083$. With the member $(0.6, 0.8)$ as center, the total is $0.6 + 0.8 + 1 = 2.4$, slightly less. The mean of the three vectors, $(0.5333, 0.6)$, points the same way as the best center but has length $2.4083/3 = 0.8028$. That shortfall from 1 is what standard k-means carries into its distances.

**Problem 4 (synonyms in one cluster).** *Why are documents that use different terms for the same concept, such as* car *and* automobile*, likely to end up in the same k-means cluster?*

Because a centroid pools the vocabulary of all its members, and documents about one subject share their other terms. A document is compared with centroids, never directly with another document. A small computed case shows the mechanism. Take five terms, *car*, *automobile*, *engine*, *wheel* and *bank*, and unit-length documents with equal weights on their terms. Two documents, {*car*, *engine*, *wheel*} and {*automobile*, *engine*, *wheel*}, have cosine $2/3$ through the two terms they share, so they cluster together. Their centroid is $(0.2887, 0.2887, 0.5774, 0.5774, 0)$: it has weight on both *car* and *automobile*. Now take two documents with no term in common, {*car*, *engine*} and {*automobile*, *wheel*}. Their cosine is 0. Each is at squared distance 0.6086 from that centroid, and at squared distance 2 from a centroid about *bank*. Both join the same cluster, although they share nothing with each other. In a real collection the shared context terms play the part of *engine* and *wheel*.

## Where clusterings nearly tie on RSS, the choices decide

K-means minimizes RSS, and RSS settles a choice only where the candidates differ in it by a margin that matters. On the rectangle the two outcomes cost 36 and 4, and on the six points 10.67 and 7.875, so restarts pick the optimum on both, even where k-means++ barely raises the odds of reaching it. On the 7,487 Reuters stories, clusterings within about one percent of each other in RSS differed by ten points of purity; k-means++ left RSS unchanged, and keeping the lowest RSS of five runs lowered median agreement with the editors' categories. RSS cannot choose $K$ at all, and AIC chooses it only through an assumed variance. Where the objective barely separates the candidates, the seeds, $K$ and the representation decide what the clustering contains, and the labeling method decides what a reader is told about it, so each choice has to be judged against what the clusters are for.

[[model-based-clustering|Model-Based Clustering and the EM Algorithm]] replaces the centroids with probability distributions, derives the EM algorithm and recovers k-means as the limit of a shrinking variance, the probability model this page's AIC derivation assumes. [[clustering-evaluation|Evaluating Clusterings]] defines purity, NMI and the Rand index step by step on a seventeen-document example and shows what each rewards. [[chance-adjusted-clustering-measures|Clustering Measures Corrected for Chance]] derives the adjusted Rand index and tests every measure on clusterings that should score badly, including the Reuters runs for 2 to 50 clusters, where the median purity of 30 k-means++ runs rises with $K$ while the adjusted Rand index peaks at six. [[hierarchical-clustering|Hierarchical Clustering]] builds a tree of clusters in place of a fixed $K$ and compares it with k-means on samples of the same stories.

## References

- Arthur, D., and Vassilvitskii, S. (2007). k-means++: The advantages of careful seeding. In *Proceedings of the Eighteenth Annual ACM-SIAM Symposium on Discrete Algorithms (SODA)*, 1027–1035. Authors' version; section, theorem and table numbers follow it.
- Dhillon, I. S., and Modha, D. S. (2001). Concept decompositions for large sparse text data using clustering. *Machine Learning*, 42(1–2), 143–175. Authors' version; section, lemma, equation and example numbers follow it.
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 16.2.1, 16.4, 16.4.1, 16.7 and 17.7. Cambridge University Press. Online edition (2009); equation, figure and exercise numbers follow it.
- scikit-learn documentation. `sklearn.cluster.KMeans`, version 1.10.0. https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html. Accessed 21 December 2026.
