---
title: Clustering and the Cluster Hypothesis
summary: What document clustering is and what it is for in retrieval, and how far the assumption behind it holds. Clustering as unsupervised learning, hard and soft, flat and hierarchical; search result clustering, browsing, cluster-based smoothing and cluster pruning; the cluster hypothesis from Jardine and van Rijsbergen to Voorhees's nearest-neighbor test; that test, van Rijsbergen's pair test, k-means clusters and cluster pruning measured on Cranfield, with Cranfield query 82 traced; what published comparisons of clustered and unclustered search found; four worked problems.
tags: information retrieval, clustering, cluster hypothesis
parent: text-clustering
---

The cluster hypothesis (van Rijsbergen, 1979) says closely associated documents tend to be relevant to the same requests. On Cranfield (1,400 abstracts, TF-IDF weights, cosine), a relevant document's five nearest neighbors hold on average 1.33 documents relevant to the same query, 36 times the 0.037 chance gives, yet 31.5% of the 1,606 relevant documents tested have none. Under k-means and cluster pruning (medians of 30 seeds), 44.8% of co-relevant pairs share a cluster at $K = 10$ and 23.0% at $K = 50$, 3.6 and 7.7 times the rate for random pairs. Pruning with 37 random leaders, probing one, scores about 6% of the collection and returns 24.5% of the exhaustive top ten. Limits: one collection, one representation; on four other collections the hypothesis's strength did not predict how clustered search fared (Voorhees, 1985).

Cranfield query 82 asks how two methods of calculating the lift distribution on swept wings, Küchemann's and Multhopp's, compare with each other and with experiment. Five of the collection's 1,400 aerodynamics abstracts are judged relevant to it. Take one of them, document 679 on low speed tests of 45° sweptback wings, and find the five abstracts whose word content is most like its own. Two of those five, documents 205 and 676, are also relevant to query 82, where five abstracts drawn at random would hold 0.014 relevant ones on average. Another of the five relevant abstracts, document 677 on methods for calculating the lift distribution of wings, has no relevant abstract among its five most similar. Abstracts that look alike tend to be useful to the same searcher, often but not always, and how far that tendency holds is what clustering for search depends on.

Grouping documents by similarity, with no list of categories given in advance, is **clustering**. The assumption that makes it useful for search is the **cluster hypothesis**: similar documents tend to be relevant to the same information needs. If it holds, a document's neighbors are evidence about whether the document is relevant, and grouping documents by similarity groups them by relevance. If it fails, clusters organize a collection in a way that has nothing to do with what searchers want.

This page assumes document vectors and cosine similarity as [[vector-space-model|The Vector Space Model]] and [[cosine-similarity|Cosine Similarity]] present them, the Cranfield collection as [[test-collections|Test Collections and the Cranfield Paradigm]] describes it, and, for one section, query-likelihood ranking as [[language-models-for-retrieval|Language Models for Retrieval]] sets it out. It is the home of the cluster hypothesis and its tests, of cluster pruning and cluster-based smoothing, and of the Cranfield measurements of each. The k-means algorithm is used here without derivation; [[k-means|The k-means Algorithm]] explains it. It follows Manning, Raghavan and Schütze (2008, the introduction to chapter 16, §16.1 and §7.1.6), van Rijsbergen (1979, chapter 3) and Voorhees (1985). The Cranfield tests are computed by `tools/experiments/clustering/cluster_hypothesis.py` and `cluster_hypothesis_more.py`; the chance distribution, query 82, the per-query and pooled means, the stored figures of the other two scripts, cluster pruning and the worked problems are checked by `cluster_hypothesis_worked.py` in the same folder; the figures are drawn by `tools/figures/cluster-hypothesis.py`. The scripts were run on 21 December 2026 with Python 3.11, NumPy 2.4.6, SciPy 1.17.1, NLTK 3.10.4 and ir_datasets 0.6.3. Numbers are rounded at the last digit shown.

## Clustering as unsupervised learning

A clustering algorithm takes a set of documents and a measure of similarity or distance and divides the documents into groups, or **clusters**, so that documents in the same cluster are similar to one another and documents in different clusters are not (Manning, Raghavan and Schütze, 2008, introduction to chapter 16). No document carries a label, so no one tells the algorithm what the groups should be. In clustering, in the authors' words, "it is the distribution and makeup of the data that will determine cluster membership". They call the distance measure the "key input": different measures give different clusterings, so a clustering is only as meaningful as the representation and measure behind it.

That is the difference from [[text-classification-problem|classification]]. A classifier is trained to reproduce categories that people defined and labeled. A clustering finds groups that people must then interpret, and the groups need not match any categories a person would have chosen.

Clusterings differ in two ways (Manning, Raghavan and Schütze, 2008, introduction to chapter 16):

- **Hard or soft.** A hard clustering puts each document in exactly one cluster. A soft clustering gives each document a distribution over all clusters, a fractional membership in each, which suits documents that cover several subjects. [[model-based-clustering|Model-Based Clustering and the EM Algorithm]] treats a soft clustering, a mixture model in which each document has a probability of belonging to each cluster, and the [[topic-modeling|topic models]] are soft clusterings of words and documents.
- **Flat or hierarchical.** A flat clustering produces one set of clusters with no relation among them, as [[k-means|k-means]] does. A [[hierarchical-clustering|hierarchical clustering]] produces a tree, from small, tight clusters at the bottom to large, general ones at the top.

## What clustering is for in retrieval

A search system can use clusters to present results, to support browsing, to estimate term statistics and to decide which documents to score. Manning, Raghavan and Schütze (2008, §16.1, Table 16.1) list five applications and add that "they are all based on the basic assumption stated by the cluster hypothesis". With their Scatter-Gather and collection clustering taken together, they are:

- **Search result clustering.** The documents returned for a query are clustered by subject, so that an ambiguous query's different senses become visible. The book's example is the query `jaguar`, whose three frequent senses on the web are the car, the animal and an Apple operating system. In the panel of clustered results that the Vivísimo search engine showed beside its ranked list, a cluster for the animal appeared although none of the top-ranked results was about it (§16.1, Figure 16.2). Hearst and Pedersen (1996) evaluated Scatter/Gather used this way, on retrieval results; their findings are under "Whether a clustered search beats a search of every document" below.
- **Browsing a collection.** Scatter/Gather, presented by Cutting, Karger, Pedersen and Tukey (1992), clusters a whole collection, lets the user gather the clusters of interest, and clusters the gathered documents again, until a small cluster of interest is found (§16.1, Figure 16.3). Its authors offered it as "information access with non-specific goals", for a user who cannot or does not wish to state a query. A static clustering of a collection, recomputed as the collection changes, serves the same purpose; the book's example is Google News (§16.1).
- **Language modeling.** A document's term statistics are estimated partly from the documents in its cluster, which helps most for terms a document lacks. The formula is in "Cluster-based smoothing" below.
- **Cluster-based retrieval.** A clustering of the whole collection is used when answering a query, in two forms (§16.1). In the first, documents that match the query bring along other documents of their clusters, even ones with low similarity to the query, which can raise recall: a query for *car* can then reach documents that say *automobile*. In the second, the query is compared with one representative of each cluster rather than with every document, and only the documents of the nearest clusters are scored. That saves work, and "Cluster pruning" below describes it.

Manning, Raghavan and Schütze (2008, §16.6) name further applications in information retrieval, among them duplicate detection and novelty detection. Clusters can also stand in for a corpus when a question is about the whole of it. [[from-local-to-global-a-graphrag-approach|GraphRAG]] partitions a graph of entities extracted from the corpus into nested communities and writes a summary of each in advance, so that a question such as "what are the main themes?" is answered from the summaries rather than from a few retrieved passages.

### Cluster-based smoothing

A document too short to say much about a term can borrow evidence first from the documents most like it, and only then from the collection as a whole. That is cluster-based smoothing.

[[language-models-for-retrieval|Language Models for Retrieval]] ranks documents by the probability that a model estimated from each document generates the query. A term absent from the document would get probability zero, so the document's estimate is mixed with the collection's. In Jelinek–Mercer smoothing the mixture is

$$P(t \mid d) = \lambda\, \hat P_{\mathrm{mle}}(t \mid M_d) + (1 - \lambda)\, P(t \mid M_c),$$

where $\hat P_{\mathrm{mle}}(t \mid M_d)$ is the share of the document's tokens that are the term $t$, $P(t \mid M_c)$ is the same share in the whole collection, and $\lambda$, between 0 and 1, is the weight on the document.

Manning, Raghavan and Schütze (2008, §16.1) give the reason to do better: the collection "contains many documents with terms untypical of" the document. Liu and Croft (2004, §3, equation 5) put the document's cluster between the two. The cluster is first smoothed with the collection, and the document is then smoothed with that smoothed cluster:

$$P(t \mid d) = \lambda\, \hat P_{\mathrm{mle}}(t \mid M_d) + (1 - \lambda)\big[\beta\, \hat P_{\mathrm{mle}}(t \mid M_{\mathrm{cl}(d)}) + (1 - \beta)\, P(t \mid M_c)\big].$$

Here $\mathrm{cl}(d)$ is the cluster that holds $d$, and $\hat P_{\mathrm{mle}}(t \mid M_{\mathrm{cl}(d)})$ is the share of the term among all tokens of that cluster's documents, the cluster being treated as one long document. The new weight $\beta$, between 0 and 1, sets how far the cluster is trusted over the collection. With $\beta = 0$ the formula is Jelinek–Mercer smoothing again. Liu and Croft write $\lambda$ and $\beta$ as general symbols for smoothing, which take other forms under other smoothing methods, such as Dirichlet smoothing, whose weight depends on the document's length. Multiplying out, the estimate is a mixture of three sources with weights $\lambda$, $(1 - \lambda)\beta$ and $(1 - \lambda)(1 - \beta)$, which sum to one; Liu and Croft also describe the model as a mixture of the document, its cluster and the collection.

Liu and Croft clustered whole TREC collections with a three-pass k-means on cosine similarity (§4) and ranked by query likelihood. They chose the number of clusters, 2,000, and the smoothing settings on the AP collection (Dirichlet smoothing with $\mu = 1{,}000$ for the document and Jelinek–Mercer with weight 0.1 for the cluster model), then tested on four others, WSJ, FT, SJMN and LA. On all four, they report, the cluster-based document model "performed significantly better" than the document model smoothed with the collection alone (§6.2.1.3; Wilcoxon test at 95% confidence); on LA, average precision rose by 4.94%. Worked problem 4 computes both estimates for one term.

### Cluster pruning

The second form of cluster-based retrieval has a simple version called **cluster pruning** (Manning, Raghavan and Schütze, 2008, §7.1.6). Before any query arrives, $\sqrt{N}$ of the $N$ documents are picked at random as **leaders**, and every other document, a **follower**, is attached to its nearest leader. Each leader then has about $\sqrt{N}$ followers on average. At query time the query is compared with the $\sqrt{N}$ leaders, and exact cosine scores are computed only for the nearest leader and its followers: about $2\sqrt{N}$ comparisons in place of $N$. The authors choose leaders at random because it is fast and likely to follow the density of the documents: a dense region tends to receive several leaders and so a finer partition. Variants attach each follower to its $b_1$ nearest leaders and score the followers of the $b_2$ leaders nearest the query; the basic scheme is $b_1 = b_2 = 1$, and raising either buys a better chance of finding the true top documents "at the expense of more computation" (§7.1.6).

The method is approximate, unlike the dynamic pruning of [[dynamic-pruning-with-maxscore-and-wand|MaxScore and WAND]], which skips a document only when an upper bound shows it cannot enter the top $k$, and so returns exactly the exhaustive ranking. The documents truly nearest the query may be followers of a leader that was not probed, and then they are never scored. Manning, Raghavan and Schütze (2008, §16.1) argue that "the documents matching a query are all similar to each other" and so tend to share clusters, and that "the expected decrease in search quality is small". The section "Cluster pruning measured on Cranfield" below tests that expectation.

The same design is the [[inverted-file-indexes-for-vectors|inverted file index]] of present-day vector search, whose article opens with worked problem 2 below. Jégou, Douze and Schmid (2011, section IV) partition a collection of vectors with [[k-means|k-means]], so that the centroids play the part of the leaders. They store with each centroid the list of vectors assigned to it, in compressed form, and at query time scan only the lists of the $w$ centroids nearest the query.

## The cluster hypothesis and how to test it

Every use of clusters in retrieval listed in "What clustering is for in retrieval" assumes that documents near one another in the representation are relevant to the same requests. Jardine and van Rijsbergen (1971) stated the assumption as "the associations between documents convey information about the relevance of documents to requests" (as quoted by Voorhees, 1985, §1). Clustering had first been used to make search faster, by comparing a query with fewer items; Jardine and van Rijsbergen reasoned that the same structure should make search more effective as well (Voorhees, 1985, §1). Van Rijsbergen (1979, chapter 3) gave the hypothesis its usual form:

> closely associated documents tend to be relevant to the same requests.

Manning, Raghavan and Schütze (2008, §16.1) state it in terms of clusters, "Documents in the same cluster behave similarly with respect to relevance to information needs", and Croft, Metzler and Strohman (2010, §9.2.5) note that van Rijsbergen's statement "doesn't actually mention clusters". It is usually read as a statement about clusters, they explain, because similar documents "will generally be in the same cluster"; the k-means measurement below shows how far that holds on Cranfield. Van Rijsbergen also notes that the hypothesis "refers to given document descriptions". It is a claim about one representation and one measure of association, and it can hold for one representation and fail for another on the same documents (worked problem 1 constructs a case).

### Van Rijsbergen's pair test

Van Rijsbergen (1979, chapter 3) proposed testing the hypothesis with relevance judgments:

1. for each request, compute the association of every pair of documents that are both relevant to it (relevant-relevant, or R-R, pairs);
2. compute it also for every pair of one relevant and one nonrelevant document (R-N pairs; he writes R-N-R);
3. sum over the requests and compare the two distributions.

Where the R-R distribution lies well to the right of the R-N one, the separation is good. On the strength of such a separation he claimed that clustering "can lead to more effective retrieval than say a linear search", with a caution: the conclusion could be verified only "by experimental work on a large number of collections", because even a good clustering gives "no guarantee that a search strategy will infallibly find" the cluster holding the relevant documents.

### Voorhees's nearest-neighbor test

Voorhees (1985, §2.2) ran the pair test on four collections and questioned whether it tests the hypothesis at all. There are always many more R-N pairs than R-R pairs, so the relative frequency of very similar R-N pairs looks small even when their absolute number equals that of very similar R-R pairs. Yet whether the hypothesis holds for a collection depends on the absolute number of nonrelevant documents that are very similar to the relevant ones. She proposed a **nearest-neighbor test**: for each relevant document of each query with more than one relevant document, find its $n$ most similar documents in the collection and count how many are relevant to the same query. She set $n$ to five, "arbitrarily" in her word.

The two tests disagreed. On INSPEC the pair test showed a reasonably good separation, yet 46% of the relevant documents had no relevant document among their five nearest neighbors; the separation, she suggests, "probably results from" the 9% with four or five. Her Table 2 gives the share with none as 8% on MED, 28% on CACM, 38% on CISI and 46% on INSPEC, and she concludes that the hypothesis holds for MED, does not hold for CISI, and "characterizes the other two collections to a limited extent". Croft, Metzler and Strohman (2010, §9.2.5, Figure 9.18) found the two tests disagreeing the other way on two TREC collections: the pair test showed poor separation on both, yet the relevant documents of one (trec12) had high local precision, their name for the nearest-neighbor count.

## The nearest-neighbor test on Cranfield

The nearest-neighbor test was run on the Cranfield collection of 1,400 aerodynamics abstracts, with its 225 queries and their relevance judgments (grades 1 to 4 count as relevant). Each abstract was represented by its title and text as a length-normalized TF-IDF vector, with logarithmic term frequency, after the text processing of [[comparing-ranking-models|Comparing Ranking Models]] (Lucene's 33-word stop list and the original Porter stemmer). As Voorhees specifies, the test covers the relevant documents of queries with at least two: 1,606 relevance judgments (query and relevant document pairs) from 219 queries. For each, the five most similar other abstracts were found by [[cosine-similarity|cosine similarity]].

| Measure | Value |
|---|---|
| Relevant documents among the five nearest neighbors, on average | 1.33 |
| The same, expected by chance | 0.037 |
| Relevant documents with at least one relevant neighbor among the five | 68.5% |
| Mean cosine between two documents relevant to the same query, averaged over queries | 0.153 |
| Mean cosine between a relevant and a nonrelevant document, averaged over queries | 0.044 |

A relevant document's nearest neighbors are about 36 times as likely to be relevant to the same query as documents drawn at random. Documents relevant to the same query are, on average, about three and a half times as similar to each other as they are to the rest of the collection. Yet 31.5% of the relevant documents tested have no relevant document among their five nearest neighbors. That share lies between Voorhees's 28% for CACM and 38% for CISI. The comparison is the site's, and it is rough: her collections differ in subject and size, and she indexed them with her own weighting and processing.

**Example (the chance count for one query).** For a query with 8 relevant documents, five documents picked at random from the rest of the collection are expected to include about 0.025 relevant ones. Take one of the 8. Seven of the other 1,399 Cranfield documents are relevant to the same query, each pick is relevant with probability $7/1{,}399$, and five picks give $5 \times 7 / 1{,}399 = 0.025$.

### Where the chance figure comes from

The chance baseline of the nearest-neighbor test on Cranfield is the count a relevant document would get if similarity carried no information about relevance. Take a query with $R$ relevant documents and one of them, $d$. Its five nearest neighbors are five of the other $1{,}399$ documents, and $R - 1$ of those are relevant. If similarity carried no information, the five would be a random sample. Each of the five would be relevant with probability $(R - 1)/1{,}399$, so the expected number of relevant ones is $5(R - 1)/1{,}399$, as in the example. Averaging this over all 1,606 tested documents gives the 0.037 in the table.

The full distribution under chance is **hypergeometric**: five documents drawn without replacement from $1{,}399$, of which $R - 1$ are relevant. The probability that exactly $j$ of the five are relevant counts the ways to choose $j$ of the relevant documents and $5 - j$ of the others, out of all ways to choose five:

$$P(j) = \frac{\binom{R-1}{j}\binom{1{,}400 - R}{5 - j}}{\binom{1{,}399}{5}}, \qquad j = 0, 1, \dots, \min(5, R - 1).$$

**Example (the chance distribution for a query with five relevant documents).** With $R = 5$, a relevant document has no relevant document among five random neighbors with probability 0.9858. Four of the other 1,399 documents are relevant and 1,395 are not, so

$$P(0) = \frac{\binom{1{,}395}{5}}{\binom{1{,}399}{5}} = \frac{1{,}394 \times 1{,}393 \times 1{,}392 \times 1{,}391}{1{,}399 \times 1{,}398 \times 1{,}397 \times 1{,}396} = 0.9858.$$

The remaining probability, 0.0142, is almost all $P(1) = 0.0142$; two or more relevant neighbors have probability $6.1 \times 10^{-5}$. Under chance, then, 98.6 percent of such documents would have no relevant neighbor. Query 82, traced below, is such a query.

Adding these distributions over all 1,606 tested documents gives the counts expected by chance: 1,548.5 documents with no relevant neighbor (96.4 percent), 56.3 with one, 1.2 with two, and less than 0.02 with three or more. The observed counts are nothing like it. They are 506 with none (31.5 percent), 511 with one, 300 with two, and 289 with three or more:

{{figure: neighbour-counts.svg | For each of the 1,606 relevant documents tested, how many of its five nearest neighbors are relevant to the same query, against the counts expected by chance. Notice how far apart the two sets of bars are: chance predicts that almost all would have none, but fewer than a third have none, and 289 have three or more.}}

### Query 82 traced

Cranfield query 82 asks how the methods of Küchemann and Multhopp for calculating lift distributions on swept wings in subsonic flow compare with each other and with experiment. It has five relevant documents. It was chosen as the query with the median neighbor count among the queries with four to six relevant documents, so it is typical rather than flattering. Each row of the table lists the five nearest neighbors of one relevant document, by document number, with the cosine similarity. A neighbor in bold is itself relevant to query 82:

| Relevant document | Its five nearest neighbors (cosine) |
|---|---|
| 205: airfoil section data correlated with loads measured on a 45° sweptback wing | 1290 (0.239), **679** (0.235), 793 (0.229), 204 (0.225), 674 (0.201) |
| 676: a simple method for calculating span and chordwise loading on straight and swept wings | 783 (0.257), 247 (0.249), 203 (0.247), 287 (0.209), 674 (0.207) |
| 677: methods for calculating the lift distribution of wings | 1280 (0.246), 1342 (0.176), 637 (0.167), 204 (0.165), 704 (0.153) |
| 678: the effect of end plates on swept wings | 247 (0.215), 1343 (0.192), **676** (0.187), 794 (0.185), 287 (0.181) |
| 679: low speed tests on 45° sweptback wings | 674 (0.254), **205** (0.235), 513 (0.214), 675 (0.195), **676** (0.184) |

Four of the 25 neighbor slots hold a relevant document. That is an average of 0.8 per document, against a chance expectation of $5 \times 4 / 1{,}399 = 0.014$. Three of the five documents (205, 678 and 679) have at least one relevant neighbor and two (676 and 677) have none. By the chance distribution computed above for a query with five relevant documents, each would have none with probability 0.9858, so chance expects $5 \times 0.9858 = 4.93$ of the five to have none.

Several of the other neighbors, such as 674 and 204, appear in more than one row. They are abstracts about swept wings (674 on the shapes and lift-dependent drag of some sweptback wings, 204 on estimating swept wings' characteristics from airfoil section data) that the judges did not mark relevant to this comparison of two methods. On the site's reading of the table, the relevant documents sit in a neighborhood of related work, not in a tight group of their own: a cluster drawn around them would hold the swept-wing abstracts too, and a search that took the whole cluster would take those as well.

### How large a neighborhood

The choice of five neighbors is Voorhees's, and she calls it arbitrary herself, so the test on Cranfield was repeated with 1, 10 and 20 neighbors.

**Example (widening the neighborhood).** As the neighborhood grows from 1 to 20 documents, the *fraction* of neighbors that are relevant falls, and the share of documents with at least one relevant neighbor rises. The second is certain in advance: a document that has a relevant document among its $k$ nearest also has one among its $k + 1$ nearest. The first is what the measurement shows. A query has only a handful of relevant documents, so a wider neighborhood soon fills with nonrelevant ones. On average a tested document has 10.2 other documents relevant to its query, which is the chance figure for $k = 1$ before rounding, 0.00732, times 1,399.

| $k$ | Relevant among the $k$ nearest | Fraction relevant | Expected by chance | Ratio | At least one relevant |
|---|---|---|---|---|---|
| 1 | 0.382 | 0.382 | 0.007 | 52 | 38.2% |
| 5 | 1.328 | 0.266 | 0.037 | 36 | 68.5% |
| 10 | 2.044 | 0.204 | 0.073 | 28 | 78.6% |
| 20 | 2.965 | 0.148 | 0.146 | 20 | 87.0% |

The single nearest neighbor of a relevant document is itself relevant 38 percent of the time, 52 times the chance rate. Wider neighborhoods catch more relevant documents but dilute them: the fraction relevant falls from 0.38 to 0.15 as $k$ grows from 1 to 20, while staying 20 or more times above chance.

{{figure: neighbourhood-size.svg | The same test with 1 to 20 nearest neighbors. Follow the falling line: the fraction of neighbors that are relevant drops as the neighborhood widens, while the chance that at least one is relevant rises. Notice that both stay far above the chance rate, which is under 0.01 throughout.}}

## Van Rijsbergen's pair test on Cranfield

Van Rijsbergen's pair test, run on Cranfield with the same vectors, pools the cosine similarity of every R-R pair and every R-N pair over the 219 queries with at least two relevant documents.

{{figure: similarity-distributions.svg | Cosine similarity of 8,220 pairs of documents relevant to the same query (solid) and 2.2 million pairs of one relevant and one nonrelevant document (dashed), pooled over the Cranfield queries. Notice that the relevant pairs are shifted to the right, but the two distributions overlap heavily between 0.05 and 0.15.}}

Pooled this way, R-R pairs have mean similarity 0.120 and median 0.105, against 0.045 and 0.039 for R-N pairs. The separation is clearest in the tail: 13.2 percent of R-R pairs have similarity above 0.2, against 0.3 percent of R-N pairs. In absolute numbers the tail runs the other way, which is Voorhees's objection to the test: 0.3 percent of 2.2 million R-N pairs is several times as many pairs as 13.2 percent of 8,220 R-R pairs.

The pooled means differ from the per-query means of the nearest-neighbor table, 0.153 and 0.044, because the table averages each query's mean, so every query counts equally. Pooling counts every pair equally. That gives more weight to queries with many relevant documents, and on Cranfield their relevant documents are less alike. Of the 219 queries with at least two relevant documents, the 95 with more than six (the median) supply 90 percent of the pooled R-R pairs. Their mean R-R similarity, averaged over queries, is 0.134, against 0.168 for the 124 queries with six or fewer.

The large overlap repeats what the third of relevant documents with no relevant neighbor showed: similarity is evidence of shared relevance, not proof of it.

## Co-relevant documents and k-means clusters

Retrieval systems that use clusters see something coarser than a neighborhood: whether two documents fall in the same cluster. To measure that on Cranfield, the same vectors were clustered with [[k-means|k-means]] (k-means++ seeding, Euclidean distance between the unit-length vectors, at most 100 iterations, 30 seeds for each $K$). The table counts how often a pair of documents relevant to the same query, a **co-relevant pair**, ends up in one cluster, compared with a pair of documents chosen at random.

**Example (ten clusters against fifty).** Going from 10 clusters to 50, a co-relevant pair becomes less likely to share a cluster, but its advantage over a random pair grows. Smaller clusters keep any two documents apart more often. In this experiment random pairs lose more from that than co-relevant ones: their share falls by a factor of about four, the co-relevant share by about two.

| Clusters $K$ | Co-relevant pairs in the same cluster | Random pairs in the same cluster | Ratio |
|---|---|---|---|
| 10 | 44.8% (42.5 to 48.3) | 12.6% (11.6 to 13.3) | 3.6 |
| 25 | 33.2% (31.3 to 34.8) | 5.6% (5.3 to 6.4) | 5.8 |
| 50 | 23.0% (22.0 to 24.3) | 3.0% (2.8 to 3.2) | 7.7 |

Values are medians over the 30 runs, with the interquartile range in parentheses, over 6,484 distinct co-relevant pairs. The ratio is the median of the 30 per-run ratios, so it differs slightly from the ratio of the two medians. Worked problem 3 derives the smallest value the random-pair column can take.

Co-relevant documents share a k-means cluster several times as often as random pairs do, and in this experiment the advantage grows with $K$: the ratio rises from 3.6 to 7.7. But even with only ten clusters more than half of the co-relevant pairs are split, and with fifty more than three quarters are. A search confined to the one cluster that best matches a query can return only the relevant documents inside it, and on these figures most pairs of documents relevant to the same query are not in one cluster together.

## Cluster pruning measured on Cranfield

Cluster pruning confines a search to the followers of a few leaders, and on Cranfield its cost can be measured directly. The scheme of Manning, Raghavan and Schütze (2008, §7.1.6) was run as stated there: 37 leaders chosen at random (the integer part of $\sqrt{1{,}400} = 37.4$), every other document attached to its nearest leader by cosine, and each of the 225 queries, weighted and normalized as the documents are, scored against the leaders and then against the followers of the $b_2$ nearest leaders. The reference is exhaustive search, which scores all 1,400 documents and reaches a precision at 10 of 0.211 with these vectors.

| Leaders probed $b_2$ | Collection scored | Exhaustive top 10 found | Precision at 10 |
|---|---|---|---|
| 1 | 5.9% (5.7 to 6.1) | 24.5% (23.0 to 25.5) | 0.101 (0.093 to 0.109) |
| 2 | 9.2% (8.9 to 9.4) | 35.4% (33.9 to 36.6) | 0.133 (0.124 to 0.139) |
| 4 | 15.4% (15.0 to 15.6) | 47.9% (45.6 to 48.7) | 0.156 (0.150 to 0.162) |
| 8 | 27.0% (26.7 to 28.0) | 61.9% (59.8 to 63.1) | 0.180 (0.176 to 0.184) |
| all 37 | 100% | 100% | 0.211 |

Values are averages over the 225 queries, then medians over 30 random choices of leaders, with the interquartile range in parentheses. "Collection scored" counts the 37 leaders and the followers of the probed leaders. "Exhaustive top 10 found" is the share of the ten documents ranked highest by exhaustive search that pruning also returns in its top ten.

With one leader probed, pruning scores 5.9 percent of the collection, near the estimate of $2\sqrt{N}$ documents (74 of 1,400, 5.3 percent), and returns a quarter of the true top ten. The single highest-ranked document is among the documents scored for 31.3 percent of queries (28.1 to 32.9). On this collection, then, the decrease in search quality that Manning, Raghavan and Schütze expect to be small takes the median precision at 10 over 30 random choices of leaders from 0.211 to 0.101, about half its exhaustive value; the interquartile range, 0.093 to 0.109, reaches on both sides of half. Probing eight leaders scores 27 percent of the collection and recovers 62 percent of the top ten, and the parameter $b_2$ trades the saving against the loss. These figures describe sparse TF-IDF vectors of 1,400 short abstracts with randomly chosen leaders, as the book's scheme prescribes; they are a measurement of this setting, not a general property of the method. [[inverted-file-indexes-for-vectors|Inverted File Indexes for Vectors]] measures the same scheme with k-means centroids in place of random leaders.

## Whether a clustered search beats a search of every document

A tempting reading of the Cranfield results is "the hypothesis holds strongly, so a search through clusters will work as well as searching every document." The Cranfield measurements on this page support only the first half. Published comparisons of searches through clusters built in advance with a search of every document found small, variable or negative differences.

**Example (a misreading: "the hypothesis holds, so cluster-based retrieval will work").** On Cranfield the hypothesis holds strongly by the nearest-neighbor test, yet cluster pruning with one leader probed takes the median precision at 10 over 30 random choices of leaders from 0.211 to 0.101, about half its exhaustive value. In Voorhees's (1985, §3.3 and §4) experiments, how well the hypothesis held "seemed to have little effect" on whether a cluster search beat a sequential one.

Voorhees (1985, §3) built single-link hierarchies of her four collections and compared three searches: a sequential search of every document (SEQ), a search that retrieves whole clusters (ENTIRE), and a search that ranks the individual documents inside the best clusters (INDIV). How well any search performed on a collection depended on how similar its relevant documents were to one another; MED, where the hypothesis held best, gave the best precision and recall. But the comparison of clustered with sequential search did not follow the hypothesis. After ten documents INDIV beat SEQ on MED and on CISI, where by her test the hypothesis does not hold, and neither cluster search matched SEQ on CACM or INSPEC. Retrieving whole clusters did worse than retrieving individual documents from them on every collection but one case (CACM after twenty documents). Her suggested explanation (§4) is the single-link method itself, which can place documents fairly similar to one another far apart in the hierarchy. She adds that the collections where cluster search won were smaller than those where it lost, and calls for the effect of size to be studied.

Cutting, Karger, Pedersen and Tukey (1992, introduction) summarized the earlier studies: cluster search strategies are "not markedly superior to near-neighbor search, and, in some situations, can be inferior". Instead of dismissing clustering, they proposed it as an access method in its own right, for browsing. Hearst and Pedersen (1996) then clustered retrieval results instead of the collection. For 49 TREC-4 queries they clustered the top 100, 250, 500 or 1,000 documents into five clusters (§4.2), and the cluster holding the most relevant documents, identified from the judgments, "almost always" held at least half of the relevant documents retrieved; ranked inside that cluster by similarity to the query, its documents gave a significantly higher average uninterpolated precision than the ranked list cut at the same number of documents (Table 2). Whether users could find that cluster was a separate question: in a study with users, the clusters participants selected included that one in 31 of 38 cases, though they were not told to pick the clusters they thought held relevant documents (§5.2). They conjecture two reasons for the difference from earlier work (§2, §6): their collection was very large and largely full text, and, "perhaps the more telling reason", their clusters were "tailored to characteristics of the query". They read their result as support for the hypothesis once a new assumption is added: "the same set of documents may behave differently in different contexts" (§6). Liu and Croft (2004) used clusters of the whole collection again, but to smooth each document's model rather than to choose which documents to search, with the significant gains reported in "Cluster-based smoothing" above.

Croft, Metzler and Strohman (2010, §9.2.5) sum up the evidence as of 2010: retrieving clusters "can yield small but variable improvements", smoothing with clusters "significant and consistent benefits", and the cost of clustering had kept cluster-based techniques out of the ranking of operational search engines; they add that "promising results have recently been obtained using query-specific clustering", with clusters built only from the top-ranked documents. Manning, Raghavan and Schütze (2008, §16.6) likewise find "good evidence that clustering of search results improves user experience and search result quality", citing Hearst and Pedersen (1996) among others. Manning, Raghavan and Schütze (2008, §16.6) find "no consensus that cluster-based retrieval works well consistently across scenarios".

The site's own pages meet the same divide. [[federated-search|Federated Search]] splits Cranfield into ten spherical k-means clusters, each searched by its own BM25 engine, and asking only the three that the CORI method selects from complete descriptions keeps an nDCG@10 of 0.364 against the single index's 0.368 (medians over 30 splits, the engines scoring with shared statistics). [[generative-retrieval|Generative Retrieval: The Model as the Index]] searches by cluster identifiers: on Cranfield query 185, for its model with semantic identifiers, in the clustering of seed 0, all ten of its top results come from one cluster of twelve abstracts, and the three relevant abstracts in other clusters are not retrieved. A related property is used constantly without being called clustering. [[pseudo-relevance-feedback|Pseudo-relevance feedback]], the automatic form of [[relevance-feedback|relevance feedback]], assumes that the top-ranked documents are relevant and retrieves more documents like them; on the site's reading, that is the cluster hypothesis applied to a ranking.

## Terms used on this page

- **Clustering:** dividing documents into groups by similarity, with no categories given in advance.
- **Hard and soft clustering:** each document in exactly one cluster, or a degree of membership in every cluster.
- **Flat and hierarchical clustering:** one set of unrelated clusters, or a tree of nested clusters.
- **Cluster hypothesis:** closely associated documents tend to be relevant to the same requests.
- **Co-relevant pair:** two documents relevant to the same query.
- **R-R and R-N pairs:** pairs of documents both relevant to a query, or one relevant and one not.
- **Nearest-neighbor test:** for each relevant document, the number of documents relevant to the same query among its $n$ most similar documents (Voorhees, 1985); Croft, Metzler and Strohman call it local precision.
- **Cluster-based smoothing:** estimating a document's language model partly from its cluster.
- **Cluster pruning:** scoring only the followers of the leaders nearest the query, with randomly chosen leaders.
- **Leader and follower:** in cluster pruning, a document chosen to represent a cluster, and a document attached to its nearest leader.
- **Search result clustering:** clustering the documents returned for one query.

## Worked problems

Problems 1 and 2 are adapted from Manning, Raghavan and Schütze (2008), Exercises 16.1 and 16.2, and solved here in the site's own words. Problems 3 and 4 are posed on this page's own results: the k-means table and the smoothing formula.

**Problem 1 (adapted from Exercise 16.1: a similarity under which the hypothesis fails).** Call two documents similar if they have at least two proper names, such as Clinton or Sarkozy, in common. Give an information need and two documents for which the cluster hypothesis does not hold under this notion of similarity.

*Solution.* The hypothesis says that similar documents tend to be relevant to the same information needs. It fails for a pair when the two documents are similar and yet one is relevant and the other is not. Take the information need "What did the health care reform plan proposed by the Clinton administration in 1993 contain?" and these two documents:

- Document A describes the provisions of the health care plan that the Clinton administration proposed in 1993, naming President Clinton, and reports Senator Dole's objections to it.
- Document B reports the result of the 1996 presidential election, in which Clinton defeated Dole.

Both documents contain the proper names Clinton and Dole, so they are similar under the definition. Document A is relevant to the information need and document B is not: it says nothing about health care. The hypothesis fails for this pair.

The reason is general. Proper names record who a document mentions, and the same people appear in documents about unrelated subjects, so sharing two names says little about sharing a subject. The definition also misses relationships the hypothesis would need. A third document that explains the plan's employer mandate without naming any person is relevant to the same need, yet under the definition it is similar to neither A nor B. That is not a counterexample to the hypothesis, which speaks only about similar documents. But it means clusters built on this similarity would separate documents that share relevance. The cluster hypothesis is a claim about a particular similarity measure, as van Rijsbergen's remark that it "refers to given document descriptions" says, and it can hold for one measure and fail for another on the same documents.

**Problem 2 (adapted from Exercise 16.2: a one-dimensional case where cluster-based retrieval is inexact).** Construct a one-dimensional example, points on a line, with two clusters in which cluster-based retrieval is inexact: retrieving from the cluster nearest the query does worse than a direct nearest-neighbor search.

*Solution.* Put six documents on the line at 0, 1, 2, 4, 5 and 9, and take the clusters $A = \{0, 1, 2\}$ and $B = \{4, 5, 9\}$. Their centroids are

$$\mu_A = \frac{0 + 1 + 2}{3} = 1, \qquad \mu_B = \frac{4 + 5 + 9}{3} = 6.$$

This is a clustering k-means could return. A point is nearer $\mu_A$ than $\mu_B$ exactly when it lies below their midpoint 3.5; the points 0, 1 and 2 do and the points 4, 5 and 9 do not, so every document is in the cluster of its nearer centroid.

Let the query be at 3.4. Cluster-based retrieval first finds the nearer centroid. The distances are $|3.4 - 1| = 2.4$ and $|3.4 - 6| = 2.6$, so it chooses cluster $A$. Within $A$ the nearest document is the one at 2, at distance $1.4$, and that is what it returns. A direct search over all six documents finds the document at 4, at distance $0.6$. Cluster-based retrieval has returned a document more than twice as far away as the true nearest neighbor, which it never examined.

The same happens for every query strictly between 3 and 3.5, and for no query below 3 or above 3.5. Such a query is nearer $\mu_A$ (it is below 3.5), but nearer the document at 4 than the document at 2 (it is above their midpoint 3). A query below 3 is nearest a document of $A$ and is sent to $A$. A query above 3.5 is sent to $B$, and its nearest document is in $B$, because every document of $A$ is farther from it than the document at 4 is. The error region is the gap between two boundaries: the boundary between the centroids, at 3.5, and the boundary between the nearest documents on either side, at 3. The two differ because the document at 9 pulls $\mu_B$ away from the documents of $B$ that lie near $A$. This is the one-dimensional picture of what the cluster pruning table measures on Cranfield.

**Problem 3 (the chance that two documents share a cluster).** A collection of $N$ documents is partitioned into $K$ clusters of sizes $n_1, \dots, n_K$. Find the probability that two distinct documents chosen at random are in the same cluster, show that it is smallest when the clusters have equal sizes, and compare that minimum with the "Random pairs" column of the k-means table for $N = 1{,}400$.

*Solution.* There are $N(N - 1)$ ordered pairs of distinct documents, and $n_i(n_i - 1)$ of them lie within cluster $i$. The probability is therefore

$$p = \frac{\sum_{i=1}^{K} n_i(n_i - 1)}{N(N - 1)} = \frac{\sum_{i} n_i^2 - N}{N(N - 1)},$$

using $\sum_i n_i = N$. Only $\sum_i n_i^2$ depends on how the documents are divided. Write $n_i = N/K + e_i$, where $e_i$ is the amount by which cluster $i$ exceeds the average size. The $e_i$ sum to zero, because the $n_i$ sum to $N$. Then

$$\sum_i n_i^2 = \sum_i \left(\frac{N}{K}\right)^2 + \frac{2N}{K}\sum_i e_i + \sum_i e_i^2 = \frac{N^2}{K} + \sum_i e_i^2 \ge \frac{N^2}{K},$$

with equality exactly when every $e_i = 0$, that is, when all clusters have size $N/K$. Substituting the minimum,

$$p \ge \frac{N^2/K - N}{N(N - 1)} = \frac{N/K - 1}{N - 1}.$$

For $N = 1{,}400$ the three values of $K$ in the table all divide $N$, so the bound is attained by equal clusters:

| $K$ | Equal cluster size | Smallest possible $p$ | Median $p$ observed |
|---|---|---|---|
| 10 | 140 | $139/1{,}399 = 9.94\%$ | 12.6% |
| 25 | 56 | $55/1{,}399 = 3.93\%$ | 5.6% |
| 50 | 28 | $27/1{,}399 = 1.93\%$ | 3.0% |

The observed values are above the minimum in every row, as they must be, and the excess measures how unequal the k-means clusters are. For comparison, ten clusters of sizes 500 and nine times 100 give

$$p = \frac{500 \times 499 + 9 \times 100 \times 99}{1{,}400 \times 1{,}399} = \frac{338{,}600}{1{,}958{,}600} = 17.3\%.$$

The bound also shows why the "Ratio" column should be read with the random-pair column and not alone. For clusters of roughly equal size, $p$ is close to $1/K$, so the random-pair share falls in proportion as $K$ grows whatever the documents are.

**Problem 4 (cluster-based smoothing of one term).** A document of 50 tokens does not contain the term *lift*. Its cluster holds 1,000 tokens, 30 of them *lift*, and the collection holds 100,000 tokens, 200 of them *lift*. With $\lambda = 0.7$ and $\beta = 0.8$, find the document's probability of *lift* under the cluster-based formula and under Jelinek–Mercer smoothing with the collection alone. Do the same for *wing*, which occurs 2 times in the document, 40 times in the cluster and 1,500 times in the collection.

*Solution.* The maximum-likelihood estimates for *lift* are $0/50 = 0$ in the document, $30/1{,}000 = 0.03$ in the cluster and $200/100{,}000 = 0.002$ in the collection. The cluster smoothed with the collection gives

$$0.8 \times 0.03 + 0.2 \times 0.002 = 0.024 + 0.0004 = 0.0244,$$

and the cluster-based estimate is

$$P(\textit{lift} \mid d) = 0.7 \times 0 + 0.3 \times 0.0244 = 0.00732.$$

With the collection alone, $P(\textit{lift} \mid d) = 0.7 \times 0 + 0.3 \times 0.002 = 0.0006$. The cluster-based estimate is $0.00732 / 0.0006 = 12.2$ times as large. The document does not use the word, but the documents most like it use it fifteen times as often as the collection does ($0.03$ against $0.002$), and the estimate now reflects that. Other things equal, a query containing *lift* will rank this document above a document that also lacks the word and sits in a cluster where the word is rare.

For *wing* the estimates are $2/50 = 0.04$, $40/1{,}000 = 0.04$ and $1{,}500/100{,}000 = 0.015$. The smoothed cluster model gives $0.8 \times 0.04 + 0.2 \times 0.015 = 0.032 + 0.003 = 0.035$, so

$$P(\textit{wing} \mid d) = 0.7 \times 0.04 + 0.3 \times 0.035 = 0.028 + 0.0105 = 0.0385,$$

against $0.7 \times 0.04 + 0.3 \times 0.015 = 0.028 + 0.0045 = 0.0325$ with the collection alone. The change is small, a factor of about 1.2, because the document's own evidence carries weight 0.7 in both formulas. Cluster-based smoothing matters most for the terms a document lacks, which is where the collection-only estimate has nothing but the collection to go on. The three sources have weights $0.7$, $0.3 \times 0.8 = 0.24$ and $0.3 \times 0.2 = 0.06$, which sum to one.

## Similarity is evidence of shared relevance, not a boundary around it

On Cranfield, documents that look alike are far more often relevant to the same query than chance allows: 36 times as often among a relevant document's five nearest neighbors, and several times as often within one k-means cluster. They are also often not: a third of the relevant documents have no relevant neighbor among five, most co-relevant pairs are split between clusters, and cluster pruning with one leader probed returned a quarter of the documents an exhaustive search ranks in its top ten. Similarity predicts shared relevance on average, not for each document. On the site's reading of the evidence here, a cluster is therefore safest used as evidence added to each document's own match with the query, and riskiest used as a boundary that decides which documents a query may reach. Smoothing with clusters, which keeps each document's own match, gained in query-likelihood retrieval on all four of Liu and Croft's test collections; retrieving whole clusters did worse than ranking the documents inside them in Voorhees's experiments, on every collection but one case. A boundary is not always a loss: her ranked search inside the best clusters beat a full sequential search after ten documents on MED and CISI, though not on CACM or INSPEC. Clusters built from one query's results are a different case, for which Croft, Metzler and Strohman report promising results and Manning, Raghavan and Schütze good evidence. On the site's reading, the query has already chosen those documents and the clusters only organize them, though Hearst and Pedersen give the size of their collection as a second reason for their result.

The cluster test used k-means without explaining it. [[k-means|The k-means Algorithm]] defines the quantity it minimizes, the residual sum of squares, and proves that the algorithm stops after finitely many steps, on six points traced by hand. [[k-means-in-practice|K-means in Practice]] shows how the starting points, the number of clusters and the vectors each change what it finds on Reuters. [[model-based-clustering|Model-Based Clustering and the EM Algorithm]] replaces hard clusters with degrees of membership. [[clustering-evaluation|Evaluating Clusterings]] measures how well clusters match classes chosen by people, and [[hierarchical-clustering|Hierarchical Clustering]] builds a tree of clusters in place of a fixed number. [[inverted-file-indexes-for-vectors|Inverted File Indexes for Vectors]] turns cluster pruning into the index of vector search.

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, section 9.2.5 and Figure 9.18. Addison-Wesley. Authors' PDF edition.
- Cutting, D. R., Karger, D. R., Pedersen, J. O., and Tukey, J. W. (1992). Scatter/Gather: A cluster-based approach to browsing large document collections. In *Proceedings of SIGIR 1992*, 318–329.
- Hearst, M. A., and Pedersen, J. O. (1996). Reexamining the cluster hypothesis: Scatter/Gather on retrieval results. In *Proceedings of SIGIR 1996*, 76–84.
- Jardine, N., and van Rijsbergen, C. J. (1971). The use of hierarchic clustering in information retrieval. *Information Storage and Retrieval*, 7, 217–240. Cited from Voorhees (1985).
- Jégou, H., Douze, M., and Schmid, C. (2011). Product quantization for nearest neighbor search. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 33(1), 117–128.
- Liu, X., and Croft, W. B. (2004). Cluster-based retrieval using language models. In *Proceedings of SIGIR 2004*, 186–193.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 7.1.6, the introduction to chapter 16, and sections 16.1 and 16.6. Cambridge University Press. Online edition (2009); table, figure and exercise numbers follow it.
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition, chapter 3. Butterworths. Quotations follow the edition the author published online.
- Voorhees, E. M. (1985). The cluster hypothesis revisited. In *Proceedings of SIGIR 1985*, 188–196.
