---
title: Evaluating Embedding Models
summary: How to measure an embedding model as a first-stage retriever and how to choose one for a collection, worked on Cranfield query 185 and on this site's search. Recall at a cutoff against nDCG@10; what the BEIR and MTEB benchmarks measure and five things their scores leave out; two pinned 384-dimension encoders, one described by its card as optimized for retrieval, compared on Cranfield and this site with intervals and paired tests; why the site's pooled judgments cannot rank either against BM25F; how many queries a comparison needs; vectors shortened by truncation, principal components, random projection and Matryoshka training. Statements about models are dated. Four worked problems.
tags: information retrieval, dense retrieval, embeddings, evaluation, benchmarks, MTEB, BEIR, Matryoshka
parent: text-embeddings-and-dense-retrieval
---

A first stage is judged by recall at the depth it hands on, or by nDCG@10 when its list is shown; the two can disagree: for Cranfield query 185 the pair-trained MiniLM's top ten scores 0.290 in nDCG@10 against BM25's 0.807, yet both top-100 lists hold all nine relevant abstracts. That encoder (`all-MiniLM-L6-v2`) and `mxbai-embed-xsmall-v1`, whose card (November 2026) calls it retrieval-optimized, cannot be told apart on Cranfield's 225 queries (nDCG@10 difference +0.001, interval [−0.012, +0.012]) or this site's 200 known items (MRR difference 0.008). On Cranfield both beat BM25 in recall@100 (+0.035, +0.040), not detectably in nDCG@10. Cut to 64 coordinates, both lose about a quarter. Limits: two small collections, 256-piece inputs, and BM25F-pooled site judgments, unable to rank the encoders against BM25F.

This site's search ranks a free-text query by fusing its lexical ranker, BM25F, with a dense ranking from one small encoder: `all-MiniLM-L6-v2` at revision `1110a243fdf4`, reading at most 256 word pieces of each passage, the pair-trained MiniLM of the other articles on text embeddings. A second encoder, Mixedbread's `mxbai-embed-xsmall-v1`, also has six transformer layers and produces vectors of the same 384 dimensions, so it could replace the first without a line of the retrieval code changing. As of November 2026 its model card says it is built on the first, lists "Optimized for retrieval tasks" among its properties, and says it supports Matryoshka representation learning, a way of training a model so that the first coordinates of each vector can serve as a shorter vector. Set beside the MTEB paper's figure for the first model, the scores in its card's metadata put it 0.85 points ahead on a 100-point retrieval average. Whether it would retrieve this site's pages better is a question for the site's own queries, and on them, as on Cranfield's, the two encoders cannot be told apart.

An **embedding model**, on this page, is a bi-encoder used as a first-stage retriever: it maps each passage and each query to one vector, and the passages whose vectors score highest against the query's become the candidates, as [[dense-passage-retrieval|Dense Passage Retrieval]] sets out. **Evaluating** one means choosing the measure that fits the retriever's job, reading public benchmarks for what they test, and comparing candidates on the collection that matters, with enough queries, and judgments complete enough, to tell a difference from noise. A choice is often made from a leaderboard or a model card, and both report results on collections other than the one the model will serve.

This page assumes recall at $k$ and reciprocal rank from [[ranked-retrieval-evaluation|Evaluating Ranked Results]], [[ndcg|Discounted Cumulative Gain and nDCG]], the paired tests of [[significance-testing|Comparing Systems with Significance Tests]], pooling as [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] explains it, and the comparison of the pinned encoder with BM25 and BM25F in [[dense-passage-retrieval|Dense Passage Retrieval]]. It is the site's home of the choice of measure for a first stage, of the BEIR and MTEB benchmarks as tools for choosing a model, of the comparison of two encoders on Cranfield and this site, and of shortened vectors and Matryoshka representation learning. It follows Thakur et al. (2021, §1, §3, §4, §5 and §6) for BEIR, Muennighoff et al. (2023, §3.2 and §4.2) for MTEB, Enevoldsen et al. (2025, §2.4) for its revised English benchmark, and Kusupati et al. (2022, §3, §4.2 and Appendix D) for Matryoshka representation learning. Every number of the experiments and the worked problems is computed by `tools/experiments/dense/evaluating-embedding-models.py` in the site's repository, which fails if a number it checks is missing from the page. Statements about a model rest on its card at the revision the script pins, read on 17 November 2026 and again on 21 December 2026; statements about the benchmark's documentation carry the date they were read.

## Recall at a cutoff and nDCG@10 answer different questions

A first-stage retriever has one of two jobs, and each job has its measure.

If its results go to a second stage, a re-ranker or a language model that reads the top passages, then what matters is whether the relevant passages are in the list at all, since the order within it will be redone. The measure is **recall@$k$**, the share of a query's relevant items found in the top $k$, where $k$ is the number of candidates the second stage will read; the BEIR benchmark, for example, reports recall at 100 beside its main measure (Thakur et al., 2021, Table 9). Recall at that cutoff is a ceiling on everything downstream: a passage the first stage did not return cannot be ranked first by any re-ranker, as [[ranked-retrieval-evaluation|Evaluating Ranked Results]] shows for the ceiling a re-ranker inherits.

If its top results are shown directly to a reader, order matters and so do grades of relevance. The measure is **nDCG@10**, which [[ndcg|Discounted Cumulative Gain and nDCG]] derives: a gain for each of the top ten results, discounted by the logarithm of its rank, divided by the best total the judged documents allow. The authors of BEIR chose it as their single measure for a stated reason (§3.3). In their words, precision and recall "are both rank unaware", mean reciprocal rank and average precision "fail to evaluate tasks with graded relevance judgements", and nDCG@$k$ "provides a good balance suitable for both tasks involving binary and graded relevance judgements". Each measure also assumes a reader who stops somewhere: [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] derives the DCG discount and its alternatives from such models.

**Query 185 by hand.** Cranfield query 185, *experimental studies on panel flutter*, has 9 relevant abstracts: four with gain 3, two with gain 2 and three with gain 1. Cranfield grades run from 1 (a complete answer) to 4 (of minimum interest), and the site's Cranfield experiments give grade $g$ the gain $5 - g$, as [[ndcg|Discounted Cumulative Gain and nDCG]] does. The pinned encoder, `all-MiniLM-L6-v2`, returns these ten abstracts first, with their gains:

| Rank | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Abstract | 658 | 864 | 856 | 1008 | 878 | 857 | 390 | 627 | 948 | 391 |
| Gain | 0 | 0 | 2 | 2 | 0 | 3 | 0 | 0 | 0 | 0 |

Three of the nine relevant abstracts are in the top ten, so recall@10 is $3/9 = 0.333$. All nine are in the top 100, so recall@100 is 1.000. For nDCG@10, the gains at ranks 3, 4 and 6 are discounted by $\log_2 4$, $\log_2 5$ and $\log_2 7$:

$$\mathrm{DCG@10} = \frac{2}{2} + \frac{2}{2.3219} + \frac{3}{2.8074} = 1 + 0.8614 + 1.0686 = 2.9300.$$

The ideal ordering puts the gains $3, 3, 3, 3, 2, 2, 1, 1, 1$ first, for an ideal DCG@10 of 10.1208, so nDCG@10 is $2.9300/10.1208 = 0.2895$.

BM25 on the same query has nDCG@10 0.8071 and recall@10 0.667, and its recall@100 is also 1.000; [[dense-passage-retrieval|Dense Passage Retrieval]] works BM25's list by hand in its second worked problem. As a list to show a reader, the dense list is far worse for this query. As a candidate set of 100 for a re-ranker, the two are equally good, since each contains every relevant abstract. Which system is better on query 185 depends on what its output is for, and each measure registers only the difference its job makes visible.

## What BEIR and MTEB measure

A benchmark asks how a model does on average over many collections. Someone choosing a model asks how it will do on one. The two best-known benchmarks for embedding models answer the first question in different ways.

### BEIR measures transfer to eighteen collections

Thakur, Reimers, Rücklé, Srivastava and Gurevych (2021) assembled BEIR from 18 publicly available English datasets covering nine kinds of retrieval task: fact checking, citation prediction, duplicate-question retrieval, argument retrieval, news retrieval, question answering, tweet retrieval, biomedical retrieval and entity retrieval (§1). The collections range from 3.6 thousand to 15 million documents. The benchmark is **zero-shot**: a system is trained on other data and tested on these 18 without further training. Most of the systems the authors evaluated were trained on MS MARCO, whose results they report and leave out of the zero-shot comparison (§3). Each dataset is scored by nDCG@10, computed through the Python interface of the official TREC evaluation tool (§3.3); the neural models read the first 512 word pieces of each document (§4).

What BEIR measures is therefore transfer: how well a retriever trained mostly on web search questions does on other subjects and other kinds of query. The authors' first finding is that "In-domain performance is not a good indicator for out-of-domain generalization", with BM25 "a strong baseline" (§5), and they report that dense retrievers "perform strongly on certain datasets, while on many other datasets perform significantly worse than BM25". [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] reports their comparison in full.

### MTEB measures eight uses of an embedding

Muennighoff, Tazi, Magne and Reimers (2023) built the Massive Text Embedding Benchmark around a wider question: whether one embedding model serves everything embeddings are used for. Its first version spans 8 tasks, 58 datasets and 112 languages, and the paper evaluates 33 models (abstract). The tasks and their main measures (§3.2):

| Task | What is scored | Main measure |
|---|---|---|
| Retrieval | ranking a corpus for each query | nDCG@10 |
| Reranking | ordering a given list of relevant and irrelevant texts | mean average precision |
| Clustering | mini-batch k-means clusters of the embeddings against labels | V-measure |
| Classification | a logistic regression trained on the embeddings | accuracy |
| Pair classification | deciding whether two texts are duplicates or paraphrases | average precision |
| Semantic textual similarity | agreement of cosine with human similarity ratings | Spearman correlation |
| Summarization | scoring machine summaries against human ones | Spearman correlation |
| Bitext mining | finding each sentence's translation | F1 |

Its retrieval task is BEIR's: the paper states that "MTEB reuses datasets and evaluation from BEIR" (§3.2). Its fifteen retrieval datasets, by the two papers' lists, are fourteen of BEIR's eighteen together with MS MARCO. The clustering measure is the one [[clustering-evaluation|Evaluating Clusterings]] describes.

The paper's headline finding is that "no particular text embedding method dominates across all tasks" (abstract). Its Table 1, the averages over the 56 English datasets, shows how much an overall average can hide. Three rows:

| Model (as named in the paper) | Retrieval, 15 datasets | Semantic similarity, 10 datasets | Average, 56 datasets |
|---|---|---|---|
| MiniLM-L6 | 41.95 | 78.90 | 56.26 |
| ST5-XXL | 42.24 | 82.63 | 59.51 |
| SGPT-5.8B-msmarco | 50.25 | 78.10 | 58.81 |

ST5-XXL has the highest average in the paper's Table 1 and, for retrieval, is level with MiniLM-L6, the paper's name for `all-MiniLM-L6-v2`. SGPT-5.8B-msmarco has the highest retrieval score in that table and a lower average. The authors describe a split between models for retrieval, where a short query is matched to a long document ("asymmetric"), and models for similarity between texts of the same kind ("symmetric"), and report that models geared to similarity "perform badly on retrieval tasks" and retrieval models "perform badly on STS" (§4.2). For choosing a retriever, then, the overall average is the wrong column to read, and the retrieval column is the one that measures the job.

MTEB has since grown. Enevoldsen and colleagues (2025, abstract and §1) describe a community expansion to more than 500 tasks in over 250 languages, from which named benchmarks are assembled. One of these is a revised English benchmark, MTEB(eng, v2), of 41 tasks (their Table 1), which its authors intend "as a zero-shot benchmark, excluding tasks like MS MARCO ... and Natural Questions ..., which are frequently used in fine-tuning" (§2.4). As of 21 December 2026 the benchmark's documentation lists 41 tasks under MTEB(eng, v2), 10 of them retrieval tasks, describes it as prioritizing tasks not commonly used for fine-tuning "to give a more realistic estimate of generalization performance", and keeps the original under MTEB(eng, v1), whose entry says "We recommend using MTEB(eng, v2) instead", giving as reasons that the newer benchmark "resolves a known scoring bug" and "removes common fine-tuning datasets such as MSMARCO". It also lists a retrieval benchmark, RTEB(v1), drawn from legal, finance, code and healthcare domains, which "Includes both open and closed datasets". On 17 November 2026 the same listing named it RTEB(beta).

### Five things a benchmark score does not measure

A public score and the answer for a particular collection are separated by five things. The first three are properties of the benchmarks; the last two are properties of any average.

1. **The judgments favor the systems that built the pool.** Relevance is judged on documents that some system retrieved, and unjudged documents count as not relevant ([[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] explains pooling). The BEIR authors report that many of their datasets were pooled with lexical retrievers and measured the effect on TREC-COVID (§6, Table 4): 6.4% of BM25's top-ten results had never been judged, against 14.4% for ANCE and 31.8% for TAS-B. When they judged the 980 missing pairs, BM25 rose from 0.656 to 0.668 in nDCG@10 and ANCE from 0.654, slightly below BM25, to 0.735, which the authors put 6.7 points above BM25: completing the pool reversed the comparison. This site's topical judgments are an extreme case, measured below: their pool is the top 20 of a single lexical ranker.
2. **The test sets are public.** A model can be trained on a benchmark's training data, or on data from the same sources as its test sets, and its score then measures something closer to familiarity than to transfer. The MTEB authors attribute the strong reranking results of the MiniLM and MPNet models on one dataset, SciDocsRR, "likely" to "parts of SciDocsRR being included in their training data", and state that they "ignore overlap of MTEB datasets with model training datasets", believing the effect insignificant when enough datasets are averaged (§4.2). The card of `all-MiniLM-L6-v2` lists among its training data MS MARCO triplets, Natural Questions and Quora question triplets, and MS MARCO, NQ and Quora are three of the fifteen retrieval datasets behind its 41.95 (a comparison of the two lists made by the site). By its authors' account, that is why MTEB(eng, v2) leaves out MS MARCO and Natural Questions, and closed datasets, as in RTEB, are another guard. A score is comparable between two models only if both stood in the same relation to the benchmark's data, which a reader of a leaderboard usually cannot check.
3. **The domains are the benchmark's.** BEIR's 18 datasets are a broad sample and still a sample: Cranfield's aeronautics abstracts and this site's pages are in neither benchmark. Averages over them say how a model does on text like theirs.
4. **An average hides the spread.** In BEIR's Table 2, ANCE scores 0.446 in nDCG@10 on NQ, where BM25 scores 0.329, and 0.240 on Touché-2020, where BM25 scores 0.367; the table's summary row puts it 7.4% below BM25 on average. The average says which model is better on average and nothing about a particular collection.
5. **Effectiveness is one of several costs.** A leaderboard row has one effectiveness number. It does not show the time to embed a query on the machine that will serve it, the memory the vectors take, the longest input the model reads, or the license. The card of `all-MiniLM-L6-v2` says that input beyond 256 word pieces is truncated and that its training limited sequences to 128 tokens; 6,721 of this site's 11,264 passages, 59.7%, are longer than 256, as [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] counts. Whether that matters has to be measured too: [[dense-passage-retrieval|Dense Passage Retrieval]] reports that reading 512 word pieces instead changed nothing measurable on this site.

**Example (a common misreading).** "The model at the top of the leaderboard is the best model for my collection." The leaderboard ranks models by an average over other people's collections, with judgments that may favor some kinds of system, on test sets some models may have seen in training. It is the right place to find candidates. The decision needs the candidates run on one's own documents and queries, which the sections below do for two models.

## Two pinned models of the same size

Two models small enough to embed this site's 11,264 passages on a laptop processor are compared below, as of November 2026. Both are pinned by revision in the script, and their cards were read at those revisions.

| | A: `all-MiniLM-L6-v2` | B: `mxbai-embed-xsmall-v1` |
|---|---|---|
| Publisher | sentence-transformers | Mixedbread |
| Revision pinned | `1110a243fdf4` | `e6ac24e5d6ef` |
| Parameters | 22.7 million | 24.1 million |
| Transformer layers | 6 | 6 |
| Dimensions | 384 | 384 |
| Prefix on queries | none | none |
| License on the card | Apache 2.0 | Apache 2.0 |

Model A is the pair-trained MiniLM that this site's search and the other articles on text embeddings use. As of November 2026, its card describes it as "a sentence and short paragraph encoder", fine-tuned with a contrastive objective on more than a billion sentence pairs, with input beyond 256 word pieces truncated. As of November 2026, the card of model B says that it is "built upon" model A and "trained with the AnglE loss and Espresso", lists "Optimized for retrieval tasks" and "4096 context support" among its properties, and says it supports Matryoshka representation learning; the card's metadata names a different base model, `mxbai-embed-mini-v1`, which the text does not mention. To keep the comparison even, both models are run with the same input limit of 256 word pieces, although model B accepts longer input, which gives up one of its stated advantages. Model B's weights are shipped in half precision and are run here in single precision. Every half-precision number is exactly representable in single precision, and computing in single precision rounds less than computing in half precision would, so the change is not expected to alter the comparison; the model was not also run in half precision to confirm it.

There is a public number for the pair. The visible text of model B's card gives no score, but its metadata at the pinned revision lists benchmark results, among them nDCG@10 for the fifteen retrieval datasets of the first MTEB benchmark. Their mean is 42.80. The MTEB paper's figure for model A over its fifteen retrieval datasets is 41.95, and model A's own card lists no scores. If the two sets of fifteen are the same, as their names indicate, the public numbers put model B ahead by 0.85 on the benchmark's scale of 0 to 100, that is, by less than 0.01 in nDCG@10. A reader of model B's card and the MTEB paper would therefore expect a small difference in model B's favor, and the experiments below test that expectation on two collections neither benchmark contains.

The script reads the parameter and layer counts from the loaded models. The two models have the same depth and width and, at 256 word pieces, should cost about the same to run; their running times were not measured. As of November 2026 a third candidate with twelve layers, `bge-small-en-v1.5`, was planned for this comparison and left out, since embedding the site with it on the shared machine these experiments ran on would have taken hours. Cost decided that choice before any effectiveness was measured.

## On Cranfield the two encoders cannot be told apart

Cranfield's 225 queries, with the gains $5 - g$ of the query 185 example, give the first comparison of model A (`all-MiniLM-L6-v2`) and model B (`mxbai-embed-xsmall-v1`). BM25 with $k_1 = 1.2$ and $b = 0.75$, the run of [[comparing-ranking-models|Comparing Ranking Models]], is the lexical reference. Each cell is a mean over queries with a 95% bootstrap interval (10,000 resamples of the queries, seed 20261113, the seed of the site's evaluation tools).

| System | nDCG@10 | Recall@10 | Recall@100 |
|---|---|---|---|
| BM25 | 0.368 [0.334, 0.403] | 0.397 [0.360, 0.436] | 0.737 [0.703, 0.772] |
| A: `all-MiniLM-L6-v2` | 0.382 [0.347, 0.418] | 0.416 [0.377, 0.456] | 0.772 [0.739, 0.805] |
| B: `mxbai-embed-xsmall-v1` | 0.382 [0.349, 0.417] | 0.416 [0.377, 0.456] | 0.777 [0.744, 0.808] |

The two encoders are level to three decimals in nDCG@10 and recall@10, and both are a little above BM25. Every interval overlaps every other in its column.

Overlapping intervals do not settle a comparison, because the same queries are hard for every model and that shared difficulty cancels in a difference. The right analysis is **paired**: for each query, subtract one model's score from the other's, and ask whether the mean of those differences is distinguishable from zero. [[significance-testing|Comparing Systems with Significance Tests]] develops the tests. The script reports the mean difference with its bootstrap interval, the two-sided randomization test (signs of the differences flipped at random 20,000 times), and the counts of queries won and lost.

| Comparison | Measure | Mean difference [95% interval] | Randomization $p$ | Queries better, worse, equal |
|---|---|---|---|---|
| B minus A | nDCG@10 | +0.001 [−0.012, +0.012] | 0.930 | 88, 81, 56 |
| B minus A | recall@100 | +0.005 [−0.006, +0.015] | 0.393 | 31, 25, 169 |
| A minus BM25 | nDCG@10 | +0.014 [−0.012, +0.040] | 0.316 | 107, 98, 20 |
| A minus BM25 | recall@100 | +0.035 [+0.010, +0.061] | 0.007 | 70, 41, 114 |
| B minus BM25 | nDCG@10 | +0.014 [−0.012, +0.040] | 0.298 | 106, 94, 25 |
| B minus BM25 | recall@100 | +0.040 [+0.017, +0.063] | 0.001 | 72, 36, 117 |

The two encoders cannot be told apart on Cranfield: the difference in nDCG@10 is 0.001, with an interval that straddles zero evenly, and model B is better on 88 queries and worse on 81. They are not the same ranker, since their nDCG@10 differs on 169 of the 225 queries; the differences cancel. The encoders' lead over BM25 in nDCG@10, 0.014, is within the noise. Their lead in recall@100 is not: 0.035 and 0.040, with intervals clear of zero. On this collection a dense first stage delivers more of the relevant abstracts to a second stage than BM25 does, without ordering its own top ten detectably better, which is the distinction between the two measures that query 185 showed, now over a whole collection.

## On this site the judgments cannot rank the encoders against BM25F

This site has two query sets for its search, kept with the evaluation tools in `tools/search/eval/` and not on a page, and both are run here over the 11,264 passages of a fixed snapshot of 679 pages. The first is 200 known-item queries, each with one target page. The targets were drawn at random (seed 20261113), stratified by the site's sections and collections, and a model (Claude) wrote each query from its target's title, summary and headings without running the search, as a reader who remembers the page but not its title might type it. By the evaluation's own notes, on average 89% of a query's terms occur in its target's summary, which makes the queries, in the notes' words, "easier for a lexical ranker than real queries probably are". The second set is 60 topical queries, each with a stated need. Their graded judgments, 1,199 query-page pairs, cover only the pages pooled for each query, which are the top 20 of the site's BM25F ranker. For 1,049 pairs the grade is a model judge's (Claude Sonnet 5.5, 14 November 2026, following the site's judging guide); the other 150, calibration pairs, carry the mean of three grades, this judge's, a second Sonnet 5.5 run that read each page in full, and the site owner's. On those 150 the judge's grade matched the owner's exactly for 0.68 of them (quadratic-weighted kappa 0.85), by the record in `tools/search/eval/judgment-sets.tsv`. Neither set is the 60 known-item queries that [[how-this-search-works|How This Search Works]] uses to tune the ranker. A page's dense score is that of its best passage. The lexical reference is the site's own [[bm25f|BM25F]].

| System | Known items: MRR | Target first | Target in top 10 |
|---|---|---|---|
| BM25F | 0.942 [0.916, 0.966] | 0.905 | 1.000 |
| A: `all-MiniLM-L6-v2` | 0.795 [0.749, 0.841] | 0.705 | 0.950 |
| B: `mxbai-embed-xsmall-v1` | 0.803 [0.757, 0.848] | 0.720 | 0.955 |

| System | Topical: nDCG@10 | Share of its top 10 that is judged | nDCG@10 over judged pages only |
|---|---|---|---|
| BM25F | 0.753 [0.705, 0.796] | 0.978 | 0.760 |
| A: `all-MiniLM-L6-v2` | 0.626 [0.568, 0.682] | 0.610 | 0.788 |
| B: `mxbai-embed-xsmall-v1` | 0.638 [0.578, 0.695] | 0.608 | 0.798 |

**Known items.** On the known-item queries the site's lexical engine is far ahead of both encoders, by 0.147 and 0.139 in mean reciprocal rank, with intervals of [0.102, 0.192] and [0.096, 0.183]. [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] examines those queries one by one. Between the two encoders the difference is 0.008, with an interval of [−0.016, +0.032] and a randomization $p$ of 0.518: model B is better on 23 queries and worse on 26.

**Topical queries.** Scored in the usual way, with unjudged pages counted as not relevant, BM25F leads both encoders by more than 0.11 in nDCG@10. But only 61% of the pages in the encoders' top tens were ever judged, against 98% for BM25F, because the judged pages of each query are the top 20 of BM25F itself (`tools/search/eval/pool.tsv`), as [[dense-passage-retrieval|Dense Passage Retrieval]] sets out for model A. The last column removes unjudged pages from each ranking before scoring, so that each system is scored only on pages someone has judged. Every judged page is in BM25F's own top 20, so this column compares the encoders' re-orderings of BM25F's candidates with BM25F's own order of them, and says nothing about pages BM25F did not retrieve, which is where a dense retriever would differ. On that scoring the order reverses: 0.788 and 0.798 for the encoders against 0.760 for BM25F. Neither reversal is reliable (model A minus BM25F is +0.028 with an interval of [−0.018, +0.074], and model B minus BM25F is +0.038 with [−0.006, +0.080]), and neither would show that an encoder retrieves better than BM25F, only that it might re-order BM25F's twenty no worse.

Neither scoring is right. The first assumes every unjudged page is irrelevant and the second ignores them, and the true value lies wherever the unjudged pages' real grades would put it, which Worked problem 4 shows can lie below both. These judgments cannot rank a dense system against the lexical one. They can compare the two encoders with each other with less bias, since the two are judged to about the same extent, though equal shares of judged pages do not make their unjudged pages equally relevant. In nDCG@10 with unjudged pages counted as not relevant, model B minus model A is +0.013 with an interval of [−0.009, +0.034]; on judged pages only it is +0.010 with [−0.007, +0.026].

On this site, then, as on Cranfield, the encoder whose card describes it, as of November 2026, as optimized for retrieval is not distinguishable from the one it was built on, at an input limit of 256 word pieces. That does not contradict the public numbers, which put it less than a point ahead on a 100-point scale: a difference of that size is well inside the intervals here, and the next section computes how many queries it would take to see it. For the choice between these two encoders on this site, the measurement shows no detectable difference.

## How many queries a comparison needs

A real difference between two systems can fail to show with too few queries. The one reliable difference found on Cranfield is a useful case: the recall@100 of model A, `all-MiniLM-L6-v2`, exceeds BM25's by 0.035 on average, with a standard deviation of the per-query differences of 0.196, so the mean difference is 0.18 standard deviations.

The script draws subsets of the Cranfield queries without replacement, 2,000 subsets of each size (seed 20261117), and applies the paired $t$-test at the 0.05 level to each.

| Queries in the subset | Share of subsets in which the test is significant |
|---|---|
| 25 | 0.099 |
| 50 | 0.210 |
| 100 | 0.406 |
| 150 | 0.665 |
| 225 (all) | 1.000 |

With 50 queries this difference would have been detected about one time in five. With 100 it is still more likely to be missed than found. The last row is not a probability: with all 225 queries there is one subset, and it is significant. The subsets are drawn from the same 225 queries and are not independent samples of new queries, so the table describes how this particular comparison behaves at smaller sizes.

The normal approximation gives the same order of magnitude without simulation. If the per-query differences have mean $\bar{d}$ and standard deviation $s$, a two-sided test at level 0.05 detects the difference with probability 0.8 when the number of queries is about

$$n \approx \left(\frac{(1.960 + 0.842)\,s}{\bar{d}}\right)^2,$$

where 1.960 and 0.842 are the standard normal points with 0.025 and 0.2 above them. [[significance-testing|Comparing Systems with Significance Tests]] applies the same formula to the number of topics, and [[power-and-sample-size-for-a-mean|Power and Sample Size for a Test of a Mean]] derives it. For the recall difference above it gives 244 queries. For model A's lead over BM25 in nDCG@10, a mean of 0.014 against a standard deviation of 0.202, it gives 1,730, far more than Cranfield has, so a lead of that size could not have been confirmed here whether or not it is real. For model B, `mxbai-embed-xsmall-v1`, against model A, whose nDCG@10 differences have a standard deviation of 0.092, a true difference of 0.01 would need about 660 queries to detect, and the observed difference of 0.0005 would need 233,167. The 225 queries and 200 known items used here can rule out a large difference between the two encoders and cannot rule out a small one.

## Shorter vectors: truncation, projections and Matryoshka training

Both encoders compared on this page, model A (`all-MiniLM-L6-v2`) and model B (`mxbai-embed-xsmall-v1`), produce 384 numbers per passage. Storage and the time of a search that compares the query with every vector are proportional to the dimension, so a shorter vector that retrieved nearly as well would be worth having. There are four ways to get one, and they differ in what they need.

**Keep the first $m'$ coordinates.** Truncate each vector and rescale it to unit length. This needs nothing, and for an ordinary model there is no reason to expect it to work well: nothing in ordinary training puts the information in any particular coordinates, so the first 64 may be an arbitrary sixth of it. Kusupati and colleagues (2022, §1) put it that deep learning models "tend to diffuse 'information' across the entire representation vector".

**Project onto principal directions.** Find the directions in which the collection's vectors vary most, by the singular value decomposition that [[latent-semantic-indexing|Latent Semantic Indexing]] uses, and keep the coordinates along the first $m'$. This needs the collection's vectors once, and a matrix to apply to every query.

**Project at random.** There are two versions. One multiplies by a random Gaussian matrix, the map analyzed in [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]], which needs nothing from the data and comes with the guarantees given there. The other rotates the space at random and then keeps the first $m'$ coordinates, a random orthogonal projection. The second distorts no lengths before it cuts, and is the fair comparison for truncation: it is truncation in a basis chosen at random.

**Train the model so that prefixes work.** This is **Matryoshka representation learning**, named after the nested dolls (Kusupati et al., 2022). The idea is to apply the training loss not only to the whole vector but also to each of a set of its prefixes. For a set $\mathcal{M}$ of prefix lengths, such as $\{64, 128, 256, 384\}$, and a loss $\mathcal{L}$ that takes embeddings, the Matryoshka loss is

$$\mathcal{L}_{\text{MRL}} = \sum_{m' \in \mathcal{M}} c_{m'}\,\mathcal{L}\!\left(\vec{z}_{1:m'}\right),$$

where $\vec{z}_{1:m'}$ is the first $m'$ coordinates of each embedding and the weights $c_{m'}$ are all 1 in the authors' experiments. The authors state it for classification, with a separate linear classifier on each prefix (§3, their equation 1), and note that for contrastive learning it "is applied to both the embeddings that are being contrasted with each other", with normalization handled separately for each prefix length (§3). The gradient is the sum of the gradients of the individual losses, so nothing new needs deriving: the contrastive gradient of [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]] applies to each prefix. Coordinates near the front receive gradient from every term of the sum and coordinates near the end from one, which is, on the site's reading of the loss, how the front of the vector comes to carry the most. The authors choose prefix lengths by repeated halving, so there are at most about $\log_2$ of the dimension of them, and report that lengths between the trained ones also work (§3 and §4.2). Their experiments are mostly on images; the first result their abstract lists is a vector up to 14 times smaller "for ImageNet-1K classification at the same level of accuracy". They also compare it with three of the methods above applied to an ordinarily trained image model, its first coordinates, a singular value decomposition and a random projection, and report that these "perform very poorly at lower dimensions" in nearest-neighbor classification on ImageNet-1K, poorly beside the Matryoshka model; among themselves, the decomposition is far above the first coordinates (Appendix D, Table 2).

As of November 2026, model B's card says it supports Matryoshka representation learning and gives one figure: "A 33% reduction in vector size still leaves 96.2% of model performance". Model A makes no such claim, which makes the pair a natural experiment. The two tables give Cranfield nDCG@10 and the site's known-item mean reciprocal rank with the vectors cut to $m'$ dimensions. The principal directions are fitted on each collection's own passage vectors of model A, after subtracting their mean. The two random projections are each run with 30 seeds (1 to 30) and reported as a median, with quartiles for the orthogonal one.

| $m'$ | A, first coordinates | B, first coordinates | A, principal components | A, random orthogonal | A, random Gaussian |
|---|---|---|---|---|---|
| 16 | 0.120 | 0.124 | 0.246 | 0.125 [0.114, 0.134] | 0.124 |
| 32 | 0.200 | 0.203 | 0.307 | 0.208 [0.198, 0.218] | 0.204 |
| 64 | 0.283 | 0.285 | 0.337 | 0.286 [0.280, 0.293] | 0.273 |
| 128 | 0.346 | 0.351 | 0.360 | 0.338 [0.336, 0.341] | 0.323 |
| 256 | 0.368 | 0.374 | 0.364 | 0.371 [0.368, 0.373] | 0.350 |
| 384 | 0.382 | 0.382 | 0.364 | | |

*Cranfield, nDCG@10. The Gaussian column's quartiles at 64, 128 and 256 dimensions are [0.267, 0.283], [0.319, 0.327] and [0.346, 0.355].*

| $m'$ | A, first coordinates | B, first coordinates | A, principal components | A, random orthogonal | A, random Gaussian |
|---|---|---|---|---|---|
| 16 | 0.163 | 0.180 | 0.342 | 0.202 [0.189, 0.213] | 0.186 |
| 32 | 0.369 | 0.371 | 0.531 | 0.414 [0.398, 0.431] | 0.393 |
| 64 | 0.577 | 0.579 | 0.649 | 0.611 [0.596, 0.624] | 0.578 |
| 128 | 0.717 | 0.701 | 0.741 | 0.716 [0.711, 0.726] | 0.697 |
| 256 | 0.782 | 0.776 | 0.782 | 0.775 [0.770, 0.782] | 0.745 |
| 384 | 0.795 | 0.803 | 0.789 | | |

*This site, known-item mean reciprocal rank.*

Four observations follow, each for these two collections only.

**Model B's prefixes are no better than model A's.** At 256 dimensions, the reduction of a third that model B's card describes, model B keeps 97.8% of its full nDCG@10 on Cranfield and 96.6% of its full reciprocal rank on the site, in line with the card's 96.2%. Model A, with no Matryoshka training claimed, keeps 96.4% and 98.3%. At 64 dimensions both keep about three quarters. The front of model B's vectors does not carry more than its share of their length, either: the first 64 of its 384 coordinates hold 17.1% of the squared length of the site's passage vectors, against 16.6% for model A and 16.7% for an even spread.

**On Cranfield, truncating either model does about what truncating in a random basis does.** Model A's first coordinates score 0.120, 0.200, 0.283, 0.346 and 0.368 at 16 to 256 dimensions, and the random orthogonal projection 0.125, 0.208, 0.286, 0.338 and 0.371: within 0.008 of each other at every size, on either side. For this collection the coordinates of the model behave like an arbitrary basis. On the site the first coordinates do somewhat worse than a random basis at small sizes (0.163 against 0.202 at 16 dimensions, 0.577 against 0.611 at 64) and about the same from 128 up. The Gaussian projection behaves differently. On Cranfield it falls below both from 64 dimensions on (0.273 at 64, where truncation has 0.283 and the orthogonal projection 0.286; 0.350 at 256, against 0.368 and 0.371). On the site it is below the orthogonal projection at every size, but against truncation it is above at 16 and 32 dimensions (0.186 against 0.163, 0.393 against 0.369), level at 64 (0.578 against 0.577) and below only from 128 on (0.697 against 0.717). The site's reading, not tested here, is that the gap to the orthogonal projection comes from the Gaussian matrix stretching some directions and shrinking others, where a rotation preserves every length.

**Principal components are much better at small sizes.** At 64 dimensions they score 0.337 on Cranfield where truncation scores 0.283, and at 16 dimensions about twice what truncation does on both collections. The first 64 principal directions hold 66.5% of the variance of the site's passage vectors. The price is a projection fitted to one collection. The Matryoshka authors' own baselines show the same ordering. In their Table 2 (Appendix D; nearest-neighbor accuracy on ImageNet-1K, ResNet-50), at 16 dimensions the first coordinates of the ordinarily trained model reach 12.06% and its singular value decomposition 46.02%, against 67.91% for the Matryoshka model; at 64 dimensions, 49.91%, 67.04% and 70.17%. Their "perform very poorly" describes the baselines beside the Matryoshka model; principal components far above truncation at small sizes is the ordering found there and here.

**At full length the principal-component projection is not neutral.** At 384 dimensions it scores 0.364 on Cranfield, below the 0.382 of the vectors as shipped. A full rotation preserves every inner product, so the whole change comes from subtracting the collection's mean from documents and queries before the cosine is taken, which changes the ranking. [[sentence-and-passage-encoders|Sentence and Passage Encoders]] reports 0.375 for a related repair, which subtracts the mean of the pooled vectors before they are normalized; the two operations center different vectors and so give different scores, and [[similarity-measures-for-embeddings|Similarity Measures for Embeddings]] sets out what centering does to cosines.

The first observation is a finding about one model at one revision on two small collections, as of November 2026, with input cut to 256 word pieces. It does not test the Matryoshka method, whose authors report clear gains from training with the nested loss, and it does not show that the card is wrong: the card's one figure is reproduced. It shows that the figure, given without a comparison, does not distinguish this model from an ordinary one here, which a reader of the card could not have known without running both.

{{figure: shorter-vectors.svg | Notice that the two solid lines, models A and B cut to their first coordinates, lie on top of each other in both panels. The random orthogonal projection of model A (dash-dotted, with its quartile band) runs with them on Cranfield and a little above them at small sizes on the site, and the Gaussian projection (dotted) falls below them from 64 dimensions on Cranfield; on the site it stays below the orthogonal projection throughout but drops below truncation only from 128 on. The dashed line, principal components fitted to the collection, is well above all of them below 128 dimensions and joins them above.}}

**The storage arithmetic.** A vector of $m$ single-precision numbers takes $4m$ bytes. This site's 11,264 passages at 384 dimensions take $11{,}264 \times 384 \times 4 = 17.3$ million bytes, and at 128 dimensions 5.8 million. At this size the saving is of no practical interest. For a collection of 10 million passages the same two figures are 15.4 and 5.1 gigabytes. How to search such a collection without comparing the query with every vector is the subject of [[vector-search|Vector Search]], whose article on [[product-quantization|Product Quantization]] compresses vectors much further than truncation can.

## A procedure for choosing a model

The measurements on this page amount to a procedure for choosing an embedding model for one collection.

1. **State the job.** If the retriever feeds a re-ranker or a language model, the measure is recall at the number of candidates passed on. If its list is shown to a person, it is nDCG@10 or, for known-item search, the reciprocal rank.
2. **Shortlist from the retrieval column of a public benchmark,** and read the cards of the candidates for what an average omits: the longest input, the training data and its overlap with the benchmark, any query prefix, the license, the size.
3. **Assemble test queries for the collection itself,** with judgments. A few hundred known-item queries are cheap to write and free of pooling bias, though queries written from the pages' own summaries favor a lexical ranker. Graded topical judgments are worth more and must be pooled over every candidate, or the candidates that did not contribute to the pool will be undercounted. [[test-collections|Test Collections and the Cranfield Paradigm]] sets out the rules for building and using such a collection.
4. **Run every candidate and a lexical baseline on the same queries,** with the candidates' recommended prefixes, and record the cost of each: time per query, bytes per vector.
5. **Compare in pairs, per query,** with an interval or a test, and check that the number of queries could have shown a difference of the size that would matter.
6. **Read the failures.** The queries on which the winner lost say more about what will go wrong than the third decimal of a mean.

## What is derived here, what is cited, and what the experiments show

**Derived on this page.** Little needs proving: the measures are defined on the pages linked, the Matryoshka loss is a sum of losses whose gradient is the sum of their gradients, and a full rotation preserves inner products. The worked problems carry out the computations exactly.

**Cited.** The composition of BEIR and MTEB and the statements quoted from their papers, with the section or table named. The definition of the Matryoshka loss and its authors' reported results. The statements about models A and B, including model B's benchmark scores, each from its model card or the card's metadata at the pinned revision, as of November 2026. The statements about MTEB(eng, v2) and RTEB, from the benchmark's documentation on the dates given. The construction of the site's query sets and judgments, from the evaluation's records in `tools/search/eval/`.

**Shown by the experiments, for these two models, these two collections and these queries.** Every number in the comparison tables, the paired tests, the queries-needed simulation and the shortened-vector tables. The site's queries were written by a model from the pages' summaries, the only pages judged for the topical queries are the top 20 of the site's BM25F ranker, and both encoders were limited to 256 word pieces. The comparison ranks the models under those conditions.

## Terms used on this page

- **First-stage retriever:** the part of a search system that selects candidates from the whole collection, for a person to read or for a second stage to re-order.
- **Recall@$k$:** the share of a query's relevant items found in the top $k$ results.
- **nDCG@10:** discounted cumulative gain of the top ten results divided by the best achievable value.
- **Known-item query:** a query written for one target page, scored by where that page ranks.
- **Topical query:** a query with a stated need and graded judgments of many pages.
- **Pool:** the set of documents judged for a query, gathered from some systems' top results; unjudged documents count as not relevant.
- **Judged share:** the fraction of a system's top ten that has a judgment.
- **Paired test:** a test on the per-query differences between two systems on the same queries.
- **Zero-shot benchmark:** a benchmark on whose collections the evaluated models were not trained.
- **Matryoshka representation learning:** training with the loss applied to several prefixes of the vector, so that each prefix can serve as a shorter vector.

## Worked problems

The problems are the site's own: small exact cases and one calculation on the site's own numbers, each recomputed by the script. Problems 1 and 4 use the gain $2^g - 1$ of the site's topical judgments, where the query 185 example used Cranfield's $5 - g$.

**Problem 1 (recall and nDCG of one list).** A system returns five documents for a query, in order $a, b, c, d, e$. Their relevance grades on a 0 to 3 scale are 3, 0, 2, 0, 1. Two other relevant documents, with grades 3 and 1, were not returned. Compute recall@5, counting any grade above 0 as relevant, and nDCG@5 with gain $2^g - 1$.

*Solution.* There are five relevant documents, of which the list holds three, so recall@5 is $3/5 = 0.6$. The gains of the list are $7, 0, 3, 0, 1$ and the discounts $1/\log_2(r + 1)$ for ranks 1 to 5 are $1$, $0.6309$, $0.5$, $0.4307$, $0.3869$, so

$$\mathrm{DCG@5} = 7 + 0 + 1.5 + 0 + 0.3869 = 8.8869.$$

The ideal list orders all relevant documents by grade, 3, 3, 2, 1, 1, with gains $7, 7, 3, 1, 1$:

$$\mathrm{IDCG@5} = 7 + 4.4165 + 1.5 + 0.4307 + 0.3869 = 13.7340.$$

So nDCG@5 is $8.8869/13.7340 = 0.6471$. The two measures answer different questions here. Recall says three fifths of the relevant documents were found. nDCG is higher than that because the best document found is at the top, and lower than 1 mainly because a grade-3 document is missing.

**Problem 2 (an exact randomization test).** Two models are compared on six queries. Model Y's nDCG@10 exceeds model X's by $0.12$, $0.05$, $-0.02$, $0.09$, $0.01$ and $0.07$. Carry out the two-sided randomization test exactly.

*Solution.* The mean difference is $0.32/6 = 0.0533$. Under the hypothesis that the two models are interchangeable, each difference is as likely to have had the opposite sign, so there are $2^6 = 64$ equally likely sign assignments. The test counts those whose total is at least as large as the observed 0.32 in absolute value. The largest possible total is $0.36$, with every difference positive. Each flipped difference of size $x$ lowers the total by $2x$, so a total of at least 0.32 allows the flipped differences to sum to at most 0.02: flipping nothing gives 0.36, flipping only the 0.01 gives 0.34, and flipping only the 0.02 gives 0.32. Flipping both gives 0.30, which is too small, and so does any flip of a larger difference. That is 3 assignments with a total of at least $+0.32$, and by symmetry 3 with a total of at most $-0.32$. The p-value is $6/64 = 0.094$.

Five of six queries favor Y and the test still does not reach 0.05. With six queries the smallest p-value this test can give is $2/64 = 0.031$, and only a clean sweep achieves it.

**Problem 3 (storage).** Compute the storage of this site's passage vectors at 384, 256, 128 and 64 dimensions, and of 10 million passages at each.

*Solution.* Each number takes 4 bytes. For 11,264 passages: $11{,}264 \times 384 \times 4$, which is 17,301,504 bytes (17.30 megabytes), then 11.53, 5.77 and 2.88 megabytes. For 10 million passages: $10^7 \times 384 \times 4 = 15.36$ gigabytes, then 10.24, 5.12 and 2.56. Halving the dimension halves the storage and, for a search that compares the query with every vector, the time.

**Problem 4 (an unjudged page, three ways).** A system's top three results for a query are a page judged grade 2, a page nobody judged, and a page judged grade 1. One other page was judged, with grade 0. Compute nDCG@3 with gain $2^g - 1$ (a) counting the unjudged page as grade 0, (b) removing it from the ranking first, and (c) supposing its true grade is 3.

*Solution.* The gains of the judged pages are 3, 1 and 0, and the discounts for ranks 1 to 3 are $1$, $0.6309$ and $0.5$. (a) The ranking's gains are $3, 0, 1$, so $\mathrm{DCG@3} = 3 + 0 + 0.5 = 3.5$. The ideal ordering of the judged pages has gains $3, 1, 0$ and $\mathrm{DCG@3} = 3 + 0.6309 = 3.6309$. So nDCG@3 is $3.5/3.6309 = 0.9639$. (b) Without the unjudged page the ranking is the grade-2 page, the grade-1 page and whatever follows, and the fourth judged page has gain 0, so the gains are $3, 1, 0$, the ideal ones, and nDCG@3 is 1. (c) If the unjudged page has grade 3, its gain is 7. The ranking's gains are $3, 7, 1$ and $\mathrm{DCG@3} = 3 + 4.4165 + 0.5 = 7.9165$. The ideal ordering now starts with that page, gains $7, 3, 1$, with $\mathrm{DCG@3} = 7 + 1.8928 + 0.5 = 9.3928$. So the true nDCG@3 would be $7.9165/9.3928 = 0.8428$.

The three answers are 0.964, 1 and 0.843. Counting the unjudged page as irrelevant charged the system for a result that was in fact its best, and still scored it too high, because the missing judgment also made the ideal ranking too easy to reach. Removing the page scored it higher still. Neither convention recovers the true value, and the direction of the error depends on what the unjudged page is. That is why the topical comparison of the encoders with BM25F on this site is left undecided: the only cure for a hole in the judgments is a judgment.

## A comparison decides only what its measure, queries and judgments can see

Each comparison on this page was settled, or left open, by what its measure registered, how many queries it had and which pages had been judged. A first stage is judged by its job: on Cranfield query 185 the two lists held the same nine relevant abstracts in their top 100 while BM25's top ten was far better, and over the whole collection the encoders found more relevant abstracts in their top 100 than BM25 without ordering their top ten detectably better. A public score shortlists and does not decide, because its judgments, test sets, domains and averaging belong to other collections and it leaves cost out. A figure given without a comparison, like the card's 96.2% at a third fewer coordinates, does not distinguish a model: two encoders of the same size, one described by its card, as of November 2026, as optimized for retrieval and as supporting Matryoshka representation learning, could not be told apart by any paired test at full length, and their vectors cut to the same length scored within 0.02 of each other at every size tried (no paired test was run on the shortened vectors). A difference smaller than the queries can resolve stays open: 225 queries could not have shown one of the size the two models' public scores suggest. And pooled judgments cannot rank a system that did not contribute to the pool: on this site's topical queries four in ten of the encoders' results had never been judged.

The vectors here, 1,400 for Cranfield and 11,264 for this site, were searched by comparing the query with every one, which is exact and, at this size, fast. [[vector-search|Vector Search]] takes up collections too large for that, beginning with [[nearest-neighbor-search-in-high-dimensions|Nearest Neighbor Search in High Dimensions]], and [[product-quantization|Product Quantization]] compresses vectors much further than truncation. [[hybrid-retrieval|Hybrid Retrieval]] fuses the dense and lexical lists into one first stage, and [[cross-encoder-reranking|Cross-Encoder Re-ranking]] is the second stage whose ceiling the first stage's recall sets.

## References

- Enevoldsen, K., Chung, I., Kerboua, I., Kardos, M., Mathur, A., Stap, D., and others (2025). MMTEB: Massive multilingual text embedding benchmark. In *Proceedings of ICLR 2025*. arXiv:2502.13595; section and table numbers follow version 4 of the arXiv paper.
- Kusupati, A., Bhatt, G., Rege, A., Wallingford, M., Sinha, A., Ramanujan, V., Howard-Snyder, W., Chen, K., Kakade, S., Jain, P., and Farhadi, A. (2022). Matryoshka representation learning. In *Advances in Neural Information Processing Systems 35* (NeurIPS 2022), 30233–30249. arXiv:2205.13147; section and appendix numbers follow version 4 of the arXiv paper.
- Mixedbread (n.d.). *mixedbread-ai/mxbai-embed-xsmall-v1*. Model card, including its metadata, at revision `e6ac24e5d6efb8782b59de1647b3ececb4ece94e`. https://huggingface.co/mixedbread-ai/mxbai-embed-xsmall-v1 (accessed 17 November 2026 and 21 December 2026).
- MTEB documentation (n.d.). *Available benchmarks*: the entries MTEB(eng, v1), MTEB(eng, v2) and RTEB. https://docs.mteb.org/overview/available_benchmarks/ (accessed 17 November 2026 and 21 December 2026).
- Muennighoff, N., Tazi, N., Magne, L., and Reimers, N. (2023). MTEB: Massive text embedding benchmark. In *Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics*, 2014–2037. Section and table numbers follow arXiv:2210.07316, version 3.
- sentence-transformers (n.d.). *sentence-transformers/all-MiniLM-L6-v2*. Model card and `train_script.py` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 (accessed 17 November 2026 and 21 December 2026).
- Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., and Gurevych, I. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. In *Proceedings of the NeurIPS 2021 Datasets and Benchmarks Track*. arXiv:2104.08663; section numbers follow version 4 of the arXiv paper, whose Table 2 agrees with the published version.
