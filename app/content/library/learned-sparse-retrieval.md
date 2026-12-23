---
title: Learned Sparse Retrieval
summary: Retrieval that keeps the inverted index and lets a trained model fill it. BM25 as a sparse vector over the vocabulary; DeepCT's learned term weights and their training target; documents expanded by predicted queries (doc2query, docTTTTTquery); SPLADE's weights read from BERT's masked language model head, with log saturation, max pooling and the FLOPS regularizer. Proofs of an exact identity for the postings a query reads, of what the regularizer minimizes and of a bound on quantization error. A pretrained SPLADE run on Cranfield through an ordinary inverted index, its expansion measured and switched off, its weights stored as integers, compared with BM25 and a dense retriever. Five worked problems.
tags: information retrieval, learned sparse retrieval, SPLADE, DeepCT, doc2query, inverted index, document expansion, Cranfield
parent: neural-ranking-and-hybrid-retrieval
---

Learned sparse retrieval keeps BM25's inverted index and lets a trained model set term weights and add terms a text lacks (DeepCT, doc2query, SPLADE). The page proves that the mean number of postings a query reads is exactly the collection size times the mean number of entries a query and a document share, that SPLADE's FLOPS regularizer, for a fixed number of nonzeros, is least when postings are spread evenly, and how far rounding weights to integers can move a score. On Cranfield a pretrained SPLADE read 11.2 times BM25's postings and scored nDCG@10 0.390, against BM25's 0.368 ($p = 0.052$) and a dense retriever's 0.382 (no detectable difference), and recall@100 0.774 against 0.737 ($p = 0.0003$). Limits: one pretrained model on one small collection; MS MARCO results are cited, not rerun.

Cranfield query 185 asks for *experimental studies on panel flutter*. To [[okapi-bm25|BM25]] it is four stemmed terms, *experiment*, *studi*, *panel* and *flutter*, and an abstract earns a score only through those four: one that reports *tests* or *measurements* of a fluttering panel gets nothing for those words. A pretrained SPLADE model turns the same query into 46 weighted entries of its vocabulary of 30,522 word pieces. Four of them are the query's own word pieces; its other two, *on* and the full stop, get weight zero. The other 42 entries include *panels*, *experiment*, *study* and *experiments*, words a relevant abstract might use in place of the query's, and further down *test* and *technique*. All 46 are keys of an ordinary index of postings lists, looked up as BM25's terms are. The model has chosen the entries the query is looked up under and their weights, and the index is the same kind of index as before.

**Learned sparse retrieval** represents a query and a document as vectors with one coordinate per vocabulary entry, most of them zero, whose weights a trained model sets, and scores a document by the dot product of the two vectors, computed through postings lists. Two things can be learned: the weights of the terms a text contains (**term weighting**) and nonzero weights for terms it does not contain (**expansion**). It matters because it attacks the vocabulary mismatch of [[query-expansion|Query Expansion]] while keeping what Formal, Piwowarski and Clinchant (2021, abstract) call the desirable properties of bag-of-words models, "the exact matching of terms and the efficiency of inverted indexes". Its price is paid in postings: every added entry makes a list longer or gives a query one more list to read.

This page assumes [[okapi-bm25|Okapi BM25]], [[inverted-index|The Inverted Index]] and [[sentence-and-passage-encoders|Sentence and Passage Encoders]] for the transformer and its word pieces; the measures and the dense retriever it compares with are those of [[dense-passage-retrieval|Dense Passage Retrieval]]. It is the site's home of learned term weights (DeepCT), documents expanded by predicted queries, SPLADE, the FLOPS regularizer and the cost of a sparse index. It follows Formal, Piwowarski and Clinchant (2021, §3), Formal, Lassance, Piwowarski and Clinchant (2021, §3), Paria et al. (2020, §§3 and 4), Dai and Callan (2019, §3), Nogueira, Yang, Lin and Cho (2019, §§3 and 5) and Lin (2021, §2). Every number of the Cranfield experiment and of the worked problems is computed by `tools/experiments/neural-ranking/learned-sparse-retrieval.py` in the site's repository, which fails if a number it checks is missing from the page.

## BM25 is already a sparse vector over the vocabulary

BM25 scores a document by a dot product, and that is what lets a trained model take over its weights without replacing the index. [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] writes BM25 as the dot product of two vectors in $\mathbb{R}^V$, with one coordinate per vocabulary term and $V$ the size of the vocabulary: the query's vector holds each of its terms' inverse document frequency, and a document's vector holds each term's saturated, length-normalized frequency. On Cranfield, with the analyzer of [[comparing-ranking-models|Comparing Ranking Models]] (a 33-word stop list and NLTK's Porter stemmer, NLTK 3.10.4, original algorithm), $V = 4{,}803$ stems, and an abstract has a nonzero weight for 68.1 of them on average. A document's vector does not depend on the query, so it can be stored in advance as postings. The score is a sum of per-term contributions, so an index of postings lists computes it by reading only the postings of the query's terms. A learned model can keep both properties and change only the numbers.

Lin (2021, §2) proposes a frame in which BM25 is one case of a general design. A retrieval model has a query encoder $\eta_q$, a document encoder $\eta_d$ and a comparison function $\phi$, and the score is $\phi(\eta_q(q), \eta_d(d))$ (his equation 1). In his account of BM25 the whole BM25 weight sits in the document's vector, and the query's vector holds 1 for each term the query contains (§2.1); the split differs from the one above, and the dot product is the same. A dense bi-encoder has the same form, with $\phi$ again the inner product. Following Lin and Ma (2021, §1 and Table 1), Lin separates the encoders along two dimensions (§2.2 and Table 1). The representation is **sparse**, with one dimension per vocabulary entry, or **dense**, a fixed-width vector whose basis the model chooses. The weights are **unsupervised**, computed from term statistics, or **learned** from relevance data. BM25 is sparse and unsupervised, a bi-encoder dense and learned, and latent semantic indexing dense and unsupervised. Learned sparse retrieval is the fourth quadrant: the basis stays the vocabulary, and the weights are learned.

Lin (2021, §2.3) argues that once $\phi$ is fixed to the inner product, existing software for top-$k$ retrieval can be reused, so that "efficient physical retrieval comes 'for free'"; for the sparse quadrant that software is the inverted index. The vectors change; the machinery that reads them does not.

Lin and Ma (2021, §2) add a distinction that organizes the designs below. A learned sparse model has an **expansion** model, which decides which vocabulary entries get a nonzero weight, and a **term weighting** model, which sets the weights. Without expansion, they write, learned sparse representations "cannot address the vocabulary mismatch problem", because "document terms not present in the query cannot contribute any score".

A stored per-term weight is an **impact**: a term's whole contribution to a document's score, stored so that scoring is pure addition. [[implementing-bm25|Implementing BM25]] defines impacts for BM25 itself, and Lin and Ma (2021, §1) call the quantized weights of a learned model "learned impacts" for that reason. This site's instant search results are already an impact index of BM25F ([[how-this-search-works|How This Search Works]]), and every model on this page ends as impacts in postings.

## Learning term weights: DeepCT

The first design learns only the weights. Lin (2021, §2.2) writes that "The first example of learned sparse representations in the 'BERT era' is DeepCT" (Dai and Callan, 2019; 2020). DeepCT fits a regression that predicts, for each word of a passage, how often that word appears in the queries the passage answers, and indexes the passage with the predictions in place of its term frequencies.

The model reads a passage with BERT and maps each word's contextual vector $\vec{T}_{t,c}$ (word $t$ in text $c$) to a scalar by a linear layer, $\hat y_{t,c} = \vec{w} \cdot \vec{T}_{t,c} + b$, and is trained by regression, minimizing the squared error $\sum_{c} \sum_{t} (y_{t,c} - \hat y_{t,c})^2$ (Dai and Callan, 2019, §3.1, equations 1 and 2). For passage retrieval the target is the **query term recall** of the word in the passage (§3.2, equation 3),

$$\mathrm{QTR}(t, d) = \frac{\lvert Q_{d,t} \rvert}{\lvert Q_d \rvert},$$

where $Q_d$ is the set of training queries for which passage $d$ is judged relevant and $Q_{d,t}$ the subset that contains $t$. The assumption, in Dai and Callan's words (§3.2), is that "search queries can reflect the key idea of a document". At indexing time every passage is run through the model, and the predicted weight of each of its terms is scaled to an integer, $\mathit{TF}_{\mathrm{DeepCT}}(t, d) = \mathrm{round}(100\, \hat y_{t,d})$ (§3.2, equation 4), which replaces the term frequency in an ordinary index searched with BM25. Terms with negative predictions are discarded (§3.1), and a term whose scaled prediction rounds to 0 gets term frequency 0, so it is not indexed for that passage. Lin (2021, §2.2) points out what DeepCT therefore learns: only the term frequency component of the weight, with the rest of BM25 kept as it was.

**Example (query term recall on Cranfield).** Cranfield's judgments supply the same signal. Abstract 856, *some experimental studies of panel flutter at mach 1.3*, is judged relevant to three queries: 2 (on structural and aeroelastic problems of high-speed flight), 185 and 191 (on the criterion for true panel flutter). With the analyzer of [[comparing-ranking-models|Comparing Ranking Models]], *flutter* and *panel* appear in two of the three queries, so their target is $2/3$; *experiment*, *studi* and *structur* each appear in one, $1/3$. The abstract has 96 distinct stemmed terms, and the other 91 have target 0, among them *mach*, *tunnel* and *aluminum*, which describe the experiment but appear in none of its queries. Only 830 of Cranfield's 1,400 abstracts are relevant to any query at all, so for the other 570 the target is undefined, and a DeepCT model trained here would learn from fewer than 60% of the abstracts. Dai and Callan trained on MS MARCO, whose training set has approximately half a million pairs of a query and a relevant passage (2019, §4).

Indexed this way and searched with BM25, DeepCT raised MRR@10 on the MS MARCO passage development queries from BM25's 0.184 to 0.243 (Nogueira and Lin, 2019, Table 1, which tabulates both). Its limit is structural, and Lin (2021, §2.2) states it: DeepCT "only assigns weights to terms that are already present in the document, which limits retrieval to exact match". A query that describes panel flutter in other words still finds nothing through those words.

## Adding terms: documents expanded by predicted queries

A model that only reweights a passage's own words cannot match a query that uses other words, so the other half of the design adds words. Expansion by generated text came first in time: doc2query (arXiv, April 2019) preceded DeepCT (arXiv, October 2019). Nogueira, Yang, Lin and Cho (2019, §3) trained a sequence-to-sequence transformer on MS MARCO's pairs of a passage and a query it answers, to produce the query from the passage. At indexing time they predicted 10 queries per passage by top-$k$ random sampling, appended them to the passage with no markup, and indexed the result for BM25. They called it **doc2query**. Queries generated by its T5 successor, described below, are also used elsewhere: DSI-QG trains a generative index on them ([[generative-retrieval|Generative Retrieval: The Model as the Index]]).

The generated queries do two things, and the authors measured each (§5). Excluding stop words, 69% of the predicted words were copied from the passage and 31% were new. The authors read copying as term re-weighting, since it repeats a passage's key words, and the new words as "expansion by synonyms and other related terms". Expanding with the new words alone raised MRR@10 on the development queries from 18.4 to 18.8, with the copied words alone to 19.7, and with both to 21.5. Replacing the transformer with the pretrained T5 model, **docTTTTTquery** (Nogueira and Lin, 2019, Table 1) reached 0.277 with 40 sampled queries per passage, with recall at 1,000 of 0.947 against BM25's 0.853. Nogueira and Lin report that doc2query and docTTTTTquery produce similar proportions of copied and new words, 67% and 33% (10 samples, stop words excluded; p. 2).

The cost is paid at indexing time. Nogueira and Lin report that sampling 5 queries for each of MS MARCO's 8.8 million passages took about 40 hours on one TPU (p. 1). The query side costs nothing extra: queries are searched with plain BM25. Formal, Piwowarski and Clinchant (2021, §2) argue that methods trained to predict queries are limited by that training, "which is indirect in nature", and score every vocabulary entry directly instead. This page does not run document expansion; the SPLADE experiment below measures expansion directly.

## SPLADE: weights and expansion in one forward pass

Scoring every vocabulary entry directly needs a network that already produces a score per entry, and BERT has one. It is pretrained to predict masked words, and its masked language model head turns the contextual vector at each position into a score for every entry of the vocabulary. An earlier model, SparTerm, read those scores as term importances. Formal, Piwowarski and Clinchant (2021, §3.1) describe it and report two problems: its choice of which entries to keep was made by a gate learned beforehand and then fixed, so that "the model cannot be trained end-to-end", and its lexical and expansion variants "do perform almost equally well, questioning the actual benefits of expansion". Their **SPLADE** (§3.2) keeps the head, changes the activation, and adds a sparsity penalty, trained with the rest; their notation is used here.

Let the input have tokens $t_1, \dots, t_N$ with contextual vectors $\vec h_1, \dots, \vec h_N$. The importance of vocabulary entry $j$ for input position $i$ is the head's logit,

$$w_{ij} = \mathrm{transform}(\vec h_i)^{\mathsf{T}} \vec E_j + b_j, \qquad j \in \{1, \dots, \lvert V \rvert\},$$

where $\vec E_j$ is BERT's input embedding of entry $j$, $b_j$ a bias, and $\mathrm{transform}$ a linear layer with GeLU activation and layer normalization (their equation 1). SPLADE pools these over the input positions. The first version summed (their equation 4). SPLADE v2 replaced the sum with a maximum (Formal, Lassance, Piwowarski and Clinchant, 2021, §3.2, equation 6), which they report added almost 2 points of MRR@10 on MS MARCO and of nDCG@10 on TREC DL 2019 (§4.1). The model run below uses the maximum:

$$w_j = \max_{i = 1, \dots, N} \ln\big(1 + \mathrm{ReLU}(w_{ij})\big).$$

The vector $(w_1, \dots, w_{\lvert V \rvert})$ represents the text, a query and a document alike, and the score is the dot product of the two.

Three properties of this weight follow from its form.

**Proposition 1.** Let $w_j = \max_i g(w_{ij})$ with $g(x) = \ln(1 + \mathrm{ReLU}(x))$. (a) $w_j = 0$ exactly when $w_{ij} \le 0$ at every position $i$. (b) $w_j$ is the weight of the single position that gives entry $j$ the largest logit, so with max pooling no number of other positions with lower logits changes it; with sum pooling every position with a positive logit adds to it. (c) If some position gives entry $j$ a positive logit, then $w_j = \ln(1 + \max_i w_{ij})$; since $\ln$ grows slowly, a logit of 20 gives a weight of only $\ln 21 = 3.04$.

*Proof.* The function $g$ is 0 for $x \le 0$ and strictly increasing for $x > 0$, with $g(x) > 0$ there. (a) A maximum of nonnegative numbers is 0 exactly when all of them are 0, that is when every $w_{ij} \le 0$. (b) Since $g$ is nondecreasing, $\max_i g(w_{ij}) = g(\max_i w_{ij})$, which depends only on the largest logit; a sum $\sum_i g(w_{ij})$ instead increases with every position whose logit is positive. (c) By (b), $w_j = g(\max_i w_{ij})$, and $g(x) = \ln(1 + x)$ for $x > 0$. $\square$

Part (a) is where sparsity comes from: the ReLU sets every negative logit to zero, and an entry stays zero unless some position votes for it. Part (c) is the saturation Formal and colleagues introduced, which they relate to the logarithmic term frequency of classical models: it "prevents some terms to dominate" (2021, §3.2). They also report that, in their experiments, the saturation alone gave sparse representations "without any regularization" (§3.2), and their Table 1 shows its size: with an $\ell_1$ penalty in both, a model with expansion and no saturation (their equation 2 in place of 4) cost 4.62 in the measure of shared entries defined in the next section, and SPLADE 0.88, at MRR@10 0.314 and 0.322. Worked problem 2 computes both poolings on a small case.

SPLADE is trained like a bi-encoder, with the contrastive loss of [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]]: one positive passage, a hard negative such as one sampled from BM25's results, and in-batch negatives (their equation 5). What makes it sparse enough to index is a second term in the loss, derived in the next section. The model used below, SPLADE++ in its "CoCondenser-EnsembleDistil" form (Formal, Lassance, Piwowarski and Clinchant, 2022, §§3.2 and 4.1), was further trained by distillation from a cross-encoder with the Margin-MSE loss of [[hard-negatives-and-distillation|Hard Negatives and Distillation]], on negatives mined by BM25 and twelve dense retrievers, starting from a CoCondenser checkpoint. They report an MRR@10 of 38.0 on MS MARCO's development queries (their Table 1); the model card of the released checkpoint gives 38.3.

## What a sparse index costs

### The cost is postings read

A postings-list index scores a query by reading the postings lists of the query's nonzero entries. Every posting read is one multiplication and one addition into a document's running score, as in the accumulator loop of [[implementing-bm25|Implementing BM25]], which takes the query's terms one after another. So the cost of a query, when every posting is scored (the dynamic pruning of [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] skips some without changing the top $k$), is

$$\mathrm{cost}(q) = \sum_{j \,:\, w_j(q) > 0} \mathit{df}_j,$$

where $\mathit{df}_j$ is the number of documents whose weight for entry $j$ is nonzero, the length of its postings list. Expansion raises it twice: a query with more entries reads more lists, and documents with more entries make every list longer. The weights themselves do not appear; only which of them are nonzero.

Paria et al. (2020, §§3 and 4) turned this count into a quantity a model can be trained against, by noticing that the average cost over many queries depends only on how often each entry is active in queries and in documents.

**Proposition 2 (the cost identity).** Let a collection have $N$ documents and let $Q$ be a set of queries. Write $p_j^D = \mathit{df}_j / N$ for the share of documents with a nonzero weight for entry $j$, and $p_j^Q$ for the share of the queries in $Q$ with a nonzero weight for it. Then the mean number of postings read per query, when every posting is scored, is exactly

$$\frac{1}{\lvert Q \rvert} \sum_{q \in Q} \mathrm{cost}(q) = N \sum_{j=1}^{\lvert V \rvert} p_j^Q\, p_j^D .$$

*Proof.* Write $\mathbb{1}_j(q)$ for 1 if $w_j(q) > 0$ and 0 otherwise. Then $\mathrm{cost}(q) = \sum_j \mathbb{1}_j(q)\, \mathit{df}_j$, and exchanging the two finite sums,

$$\frac{1}{\lvert Q \rvert} \sum_{q} \sum_j \mathbb{1}_j(q)\, \mathit{df}_j = \sum_j \mathit{df}_j \cdot \frac{1}{\lvert Q \rvert} \sum_q \mathbb{1}_j(q) = \sum_j N p_j^D\, p_j^Q. \qquad \square$$

In words: divided by $N$, the identity says that the postings read per query and per document equal the mean number of vocabulary entries that a query from $Q$ and a document of the collection have in common. Paria and colleagues state the expected form: if queries and documents are drawn independently from one distribution with activation probabilities $p_j$, the expected number of operations to score one document is $\sum_j p_j^2$ (their equations 1 and 2), which they call the mean FLOPs per row. Proposition 2 is the exact version for a fixed query set and collection; it needs no independence, because it is an identity about counts. Formal, Piwowarski and Clinchant (2021, §4) report the per-pair quantity, estimated from about 100,000 development queries, as "FLOPS" in their Table 1: 0.13 for BM25, 0.81 for doc2query-T5 and 0.73 for SPLADE trained with the regularizer below, on MS MARCO.

### What the FLOPS regularizer minimizes

A penalty that keeps this cost low must reward sparsity, and it must also reward postings spread over many lists rather than piled into a few. Paria and colleagues (2020, §3) state that for a fixed amount of sparsity, $\sum_j p_j^2$ is least when every dimension is nonzero with the same probability. The proof is one inequality.

**Proposition 3.** Let documents have, on average, $c = \sum_j p_j$ nonzero entries. Then

$$\sum_{j=1}^{\lvert V \rvert} p_j^2 \;\ge\; \frac{c^2}{\lvert V \rvert},$$

with equality exactly when all $p_j$ are equal.

*Proof.* By the Cauchy–Schwarz inequality applied to the vectors $(p_1, \dots, p_{\lvert V \rvert})$ and $(1, \dots, 1)$, $\big(\sum_j p_j \cdot 1\big)^2 \le \big(\sum_j p_j^2\big)\big(\sum_j 1^2\big)$, that is $c^2 \le \lvert V \rvert \sum_j p_j^2$, with equality exactly when the two vectors are proportional, that is when all $p_j$ are equal. $\square$

The same inequality holds for the mean weights $\bar a_j$ with their sum fixed, which is the form SPLADE trains below: $\sum_j \bar a_j^2 \ge (\sum_j \bar a_j)^2 / \lvert V \rvert$, with equality exactly when all $\bar a_j$ are equal.

So for a fixed number of nonzeros per document, the cost is least when every vocabulary entry is used equally often, and it grows as the postings pile up in a few long lists. An $\ell_1$ penalty $\sum_j p_j$ sees only the total $c$. Formal and colleagues adopt the FLOPS regularizer for this reason (2021, §3.2), citing Paria and colleagues' observation that minimizing the $\ell_1$ norm of the representations does not give the most efficient index, since "nothing ensures that posting lists are evenly distributed", and adding that this is "even more true for standard indexes due to the Zipfian nature of the term frequency distribution". Worked problem 4 gives two indexes with the same $\ell_1$ total and costs that differ by a factor of four.

The activations $p_j$ are counts and have no gradient. Paria and colleagues (2020, §4) replace each by the mean absolute weight, $\bar a_j = \frac{1}{B} \sum_{i=1}^{B} \lvert w_j(d_i) \rvert$ over a batch of $B$ documents, and SPLADE trains with

$$\ell_{\mathrm{FLOPS}} = \sum_{j \in V} \bar a_j^2 = \sum_{j \in V} \Big(\frac{1}{B} \sum_{i=1}^{B} w_j(d_i)\Big)^2,$$

added to the ranking loss with separate weights for queries and documents (Formal, Piwowarski and Clinchant, 2021, §3.2 and equation 6; SPLADE's weights are nonnegative, so the absolute value can be dropped). Its gradient shows how it works. For a document weight $w_j(d_i) > 0$,

$$\frac{\partial \ell_{\mathrm{FLOPS}}}{\partial w_j(d_i)} = 2\, \bar a_j \cdot \frac{1}{B} .$$

The push toward zero on one document's weight for entry $j$ is proportional to how much the whole batch uses entry $j$. A common term is pressed hard everywhere and a rare term barely at all. An $\ell_1$ penalty $\sum_j \bar a_j$ has gradient $1/B$ for every positive weight, the same for every entry, and so gives no extra push to the entries that make lists long. In Formal and colleagues' Table 1 the two penalties reached the same MRR@10, 0.322, at 0.88 shared entries per pair with $\ell_1$ and 0.73 with FLOPS, and the authors report that across their sweep "for the same level of efficiency, performance of the latter [$\ell_1$] is always lower" (§4 and Figure 1).

## SPLADE on Cranfield

The pinned model is `naver/splade-cocondenser-ensembledistil` at revision `49cf4c7b0db5b870a401ddf5e2669993ef3699c7`, a 12-block BERT with its masked language model head, released under a CC BY-NC-SA 4.0 license. Each of Cranfield's 1,400 abstracts (title and text; [[test-collections|Test Collections and the Cranfield Paradigm]] describes the collection) and 225 queries is read up to 256 word pieces, the length the model card gives for reproducing its evaluation, and turned into its vector of max-pooled weights as defined above. The weights go into a plain inverted index, a dictionary from vocabulary entry to a list of (abstract, weight), and each query is scored with one accumulator per abstract, query entry after query entry. Nothing is approximated, and nothing about the model was trained on Cranfield: it was trained on MS MARCO.

The SPLADE index is larger than BM25's on every count, most of all in what a query reads.

| Index | Postings | Vocabulary entries used | Mean entries per abstract | Mean entries per query | Mean postings read per query |
|---|---|---|---|---|---|
| BM25 (stemmed terms) | 95,362 | 4,803 | 68.1 | 11.4 | 2,071 |
| SPLADE | 229,434 | 8,830 | 163.9 | 76.0 | 23,148 |

The SPLADE index has 2.4 times as many postings, and a query reads 11.2 times as many. By Proposition 2, the second ratio is the ratio of the mean number of entries a query and an abstract share: 16.5 for SPLADE against 1.48 for BM25, with the identity asserted in exact rational arithmetic on both indexes. The postings also pile up. Twenty-five of SPLADE's lists cover more than half the collection; the longest, for *experiment*, has 1,238 of the 1,400 abstracts. With abstracts in both roles, $\sum_j (p_j^D)^2$ is 28.5 for SPLADE, against a floor of $c^2/\lvert V \rvert = 0.88$ from Proposition 3 had its 163.9 entries per abstract been spread evenly over the vocabulary. For BM25 the same numbers are 7.97 and 0.97, a pile-up that, in the site's reading, is the one Formal and colleagues (2021, §3.2) attribute to the Zipfian distribution of term frequencies.

### Effectiveness

| Ranker | nDCG@10 | Recall@10 | Recall@100 | Recall@1000 |
|---|---|---|---|---|
| BM25 | 0.368 | 0.397 | 0.737 | 0.952 |
| Dense (the pair-trained MiniLM) | 0.382 | 0.416 | 0.772 | 0.989 |
| SPLADE | 0.390 | 0.432 | 0.774 | 0.986 |

The measures are those of [[dense-passage-retrieval|Dense Passage Retrieval]], whose pair-trained MiniLM bi-encoder is the dense row, with the paired tests of [[significance-testing|Comparing Systems with Significance Tests]]: nDCG@10 with gain $5 - \text{grade}$, recall with any graded abstract counted as relevant. Against BM25, SPLADE is ahead by 0.022 in nDCG@10, with $t = 1.95$ and $p = 0.052$ (randomization $p = 0.053$; 95% bootstrap interval $[0.000, 0.045]$; better on 106 queries, worse on 87), a difference that 225 queries do not establish at the 0.05 level. At depth the difference is clear: recall@100 is higher by 0.037 ($t = 3.68$, $p = 0.0003$; higher on 66 queries, lower on 27). Against the dense retriever, no difference is detectable: $+0.009$ in nDCG@10 ($p = 0.49$) and $+0.001$ in recall@100 ($p = 0.91$).

### What SPLADE indexed

**Query 185.** Its 46 entries, by weight, begin *flutter* 2.843, *panel* 2.377, *experimental* 1.378, *panels* 1.297, *studies* 1.255, *experiment* 1.157 and *study* 1.134. The query's own word pieces and their morphological variants carry the top of the list: the site reads this as the stemming that BM25 does by rule, done by the model, and Formal and colleagues describe the same effect on MS MARCO as "implicitly adding stemming effects" (2021, §4). Further down, at weights between 0.29 and 0.66, come *wave*, *research*, *theory*, *model*, *test* and *technique*, related words that an abstract on the subject might use. Among them are entries that have nothing to do with panel flutter: *inhibitor* 0.493, *mutation* 0.407, *crash* 0.302 and *tumor* 0.292. The model was trained on web questions, and a plausible reading, which the experiment does not test, is that these are what "experimental studies" are usually about in its training data.

**Abstract 856** has 204 entries. Its top weights are *flutter* 2.68, *mach* 2.205, *panel* 1.977 and then *buckle* 1.726, which the abstract does not contain (it says *buckled* and *buckling*), followed by *rectangular*, *tunnel*, *stab* (the first word piece of *stabilizing*), *buckled*, *magnesium* and *brass*. Its score for query 185 is the sum over the 32 entries the two vectors share. The largest products are *flutter* $2.843 \times 2.68 = 7.62$, *panel* $2.377 \times 1.977 = 4.70$, *panels* $1.297 \times 1.383 = 1.79$, *experimental* 1.70 and *studies* 1.42, and the total is 22.56. The query's expansion entry *panels* matches a word the abstract really contains; its entry *inhibitor* matches an expansion of the abstract's, at a product of 0.149. SPLADE's top ten for query 185 are abstracts 856, 857, 1008, 390, 766, 627, 658, 858, 948 and 15, with an nDCG@10 of 0.720, between BM25's 0.807 and the dense retriever's 0.290 on the same query.

**Over the collection.** Of the entries in an abstract's vector, 64.5% on average are not among its own word pieces, and they carry 37.4% of its total weight. In the other direction, 35.9% of an abstract's own word pieces get weight 0: the model drops them, as DeepCT drops terms whose prediction rounds to zero. Formal and colleagues report the same two movements for the FLOPS-regularized SPLADE of their Table 1 on 10,000 MS MARCO passages, on average 20 terms dropped and 32 expansion terms added per document (2021, §4). For queries the expansion is larger: 83.0% of a query's entries are not its own word pieces. Two of Cranfield's abstracts, 471 and 995, have no text at all; each still receives 126 entries, from the special tokens alone.

### Switching the expansion off

The trained model can be asked at query time to give up its expansion, by keeping only the entries that are a text's own word pieces, and that measures how much of this model's effectiveness its expansion carries. It is not the same as a model trained without expansion, which Formal and colleagues compared in their own Table 1 (a lexical-only SparTerm trained with their pipeline).

| Variant (same trained model) | nDCG@10 | Difference | $p$ | Recall@100 | Difference | $p$ |
|---|---|---|---|---|---|---|
| Full | 0.390 | | | 0.774 | | |
| Abstracts limited to their own word pieces | 0.373 | −0.018 | 0.004 | 0.757 | −0.016 | 0.006 |
| Queries limited to their own word pieces | 0.371 | −0.020 | 0.001 | 0.753 | −0.021 | 0.013 |
| Both limited | 0.363 | −0.027 | 0.0004 | 0.731 | −0.043 | 0.0001 |

The $p$ values are from paired $t$-tests over the 225 queries against the full model. Removing expansion on either side cost about 0.02 in nDCG@10, and removing both cost 0.027, about as much as the full model's lead of 0.022 over BM25; recall@100 fell by 0.043, to 0.731, below BM25's 0.737. What remains, the model's own weights on the texts' own word pieces, is in the site's reading a DeepCT-like term weighting, and on this collection it scored close to BM25: 0.363 against 0.368, a difference the script does not test.

## Running on an ordinary inverted index

A learned sparse model needs no new search machinery. Its document vectors are postings lists with a weight per posting, and its query is a short list of (entry, weight) pairs. Two engineering choices remain: how to store the weights, and where the query is encoded.

**Integer impacts.** Indexes store integers. DeepCT multiplied its weights by 100 and rounded; uniCOIL, a later learned sparse model, quantized its document and query weights to 8 bits (Lin and Ma, 2021, §3). Rounding changes scores by a bounded amount.

**Proposition 4.** Let query weights be nonnegative and unchanged. If every document weight is replaced by the nearest multiple of $1/s$ (and dropped if that is 0), the score of every document for query $q$ changes by at most $\frac{1}{2s} \sum_j w_j(q)$.

*Proof.* Each rounded weight $\hat w_j(d)$ satisfies $\lvert w_j(d) - \hat w_j(d) \rvert \le 1/(2s)$, including those rounded to 0. The change in score is $\sum_j w_j(q) \big(w_j(d) - \hat w_j(d)\big)$, whose absolute value is at most $\sum_j w_j(q) \cdot \frac{1}{2s}$ by the triangle inequality, since query weights are nonnegative. Entries of the query that the document lacks contribute 0 before and after. $\square$

On Cranfield, with $s = 100$ and query weights left unrounded, 2,329 postings round to 0 and disappear, nDCG@10 is 0.390 to three decimals (0.3895 against 0.3904 unrounded), and 196 of the 225 queries keep exactly the same top ten. Storing 8 bits, with 255 standing for the largest document weight, 3.248, gives the same nDCG@10 and 187 unchanged top tens. The script checks Proposition 4's bound for every query and abstract under both schemes; the largest error observed is about a third of the bound (0.333 of it with hundredths, 0.342 with 8 bits). Rounding moved the scores by little; it changed the cost only through the postings it set to zero.

**This site.** The site's engine keeps positional postings per field and computes BM25F at query time, but its browser copy is already an impact index: for every pair of a term and a page, the server precomputes the term's contribution to the page's score, rounded to four decimals, and the instant results only add those numbers and a title bonus (`SearchIndex.export` in `app/search.py`; [[how-this-search-works|How This Search Works]]). For free-text queries the full results page fuses BM25F with a dense ranking, for which the server encodes each query with the pinned MiniLM and compares it with every stored passage vector (`app/hybrid.py`, `app/dense.py`, as of 22 December 2026; [[hybrid-retrieval|Hybrid Retrieval]]). In the site's reading, a learned sparse model's document vectors would fit the browser's format with no change to its arithmetic, but its queries would not: a query must be encoded by the model before its entries are known, which the browser cannot do without the model, and the server would need a second encoder beside the dense one. Formal, Lassance, Piwowarski and Clinchant (2021, §3.3) describe a document-only variant, SPLADE-doc, with no query expansion or query term weighting, whose score is the sum of the document's weights for the query's tokens; they report it reaching the first SPLADE model's effectiveness on MS MARCO and outperforming doc2query-T5 there (§4.2). Nothing of this was run on the site's pages.

## What is proved here, what is cited, and what the experiment measured

**Proved on this page.** Proposition 1, the zero set, max-pooling behavior and saturation of SPLADE's weight. Proposition 2, the exact identity between the mean number of postings read and $N \sum_j p_j^Q p_j^D$. Proposition 3, that for a fixed number of nonzeros the FLOPS cost is least when postings are spread evenly (stated by Paria and colleagues). The gradient of the FLOPS regularizer and of the $\ell_1$ penalty. Proposition 4, the quantization error bound. BM25 as a sparse dot product is shown in [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]].

**Cited.** The designs and every result on MS MARCO: DeepCT (Dai and Callan); doc2query and docTTTTTquery (Nogueira, Yang, Lin and Cho; Nogueira and Lin); SparTerm's limits as Formal and colleagues report them; SPLADE, SPLADE v2 and SPLADE++ (Formal and colleagues); the FLOPS regularizer and its expectation (Paria and colleagues); the conceptual frame and the expansion and weighting decomposition (Lin; Lin and Ma); the training of the pinned model, from its paper and model card.

**Measured in the experiment, for one pretrained model on one small collection.** SPLADE's index is 2.4 times as large as BM25's, and a query reads 11.2 times as many postings. Its nDCG@10 is ahead of BM25's by an amount 225 queries do not establish ($p = 0.052$), its recall@100 clearly ahead, and it is indistinguishable from the dense retriever on both. On average 64.5% of an abstract's entries are expansion, carrying 37.4% of its weight. Switching expansion off at query time costs 0.018 to 0.027 in nDCG@10. Integer impacts change almost nothing.

## Terms used on this page

- **Learned sparse retrieval.** Retrieval by the dot product of vectors over the vocabulary whose weights a trained model sets, computed through postings lists.
- **Term weighting, expansion.** Learning the weights of the terms a text contains; giving nonzero weight to terms it does not contain.
- **Impact.** A term's whole contribution to a document's score, stored in the postings so that scoring is addition.
- **Query term recall (QTR).** The share of a passage's relevant training queries that contain a term; DeepCT's regression target.
- **Word piece.** An entry of BERT's vocabulary of 30,522 whole words, word fragments and special tokens; SPLADE's dimensions.
- **Masked language model head.** The layer that turns BERT's contextual vector at a position into a score for every vocabulary entry; SPLADE's source of weights.
- **Max pooling, sum pooling.** Combining a vocabulary entry's per-position weights by their maximum or their sum.
- **Postings read, $\mathrm{cost}(q)$.** The total length of the postings lists of a query's nonzero entries.
- **Activation share, $p_j^D$, $p_j^Q$.** The share of documents, or of queries, with a nonzero weight for entry $j$.
- **FLOPS regularizer.** The penalty $\sum_j \bar a_j^2$ on the squared mean weight of each entry over a batch.

## Worked problems

These problems are posed on Cranfield and on small exact cases. The script recomputes each number under "Worked problems".

**Problem 1 (query term recall).** Abstract 856 is relevant to Cranfield queries 2, 185 and 191, whose stemmed terms are: query 2, *what, structur, aeroelast, problem, associ, flight, high, speed, aircraft*; query 185, *experiment, studi, panel, flutter*; query 191, *what, criterion, true, panel, flutter, oppos, small, amplitud, vibrat, aris, from, acoust, disturb*. Compute DeepCT's target for *flutter*, *panel*, *structur* and *mach* in this abstract, and the integer DeepCT would index if its model predicted the targets exactly.

*Solution.* $\lvert Q_d \rvert = 3$. *flutter* is in queries 185 and 191, so $\mathrm{QTR} = 2/3$; the same for *panel*. *structur* is only in query 2: $1/3$. *mach* is in none: 0. With exact predictions, $\mathit{TF}_{\mathrm{DeepCT}} = \mathrm{round}(100 \times 2/3) = 67$ for *flutter* and *panel*, $\mathrm{round}(100/3) = 33$ for *structur*, and 0 for *mach*, which therefore leaves the index for this abstract although the abstract's title contains it. The target rewards the words that the abstract's queries happened to use, and Cranfield's queries ask about panels and flutter, not about the Mach number of the test.

**Problem 2 (sum and max pooling).** A text has three positions, and the head's logits for three vocabulary entries $A$, $B$, $C$ are $(3, 1, -2)$ at position 1, $(0.5, 2, -1)$ at position 2 and $(3, -0.5, 0)$ at position 3. Compute the weights under sum pooling and under max pooling.

*Solution.* Apply $g(x) = \ln(1 + \mathrm{ReLU}(x))$: $g(3) = \ln 4 = 1.386$, $g(1) = \ln 2 = 0.693$, $g(0.5) = \ln 1.5 = 0.405$, $g(2) = \ln 3 = 1.099$, and $g$ of a nonpositive logit is 0. Sum pooling: $A = 1.386 + 0.405 + 1.386 = 3.178$, $B = 0.693 + 1.099 + 0 = 1.792$, $C = 0$. Max pooling: $A = 1.386$, $B = 1.099$, $C = 0$. Entry $A$ has its highest logit at two positions; the sum counts it twice and the maximum once, as Proposition 1(b) says. $C$ has no positive logit and is zero either way, Proposition 1(a).

**Problem 3 (the cost identity).** A collection of four documents has postings $t_1$: documents 1, 2, 3, 4; $t_2$: 1, 2; $t_3$: 3. Query $q_1$ has entries $t_1, t_2$ and query $q_2$ has $t_2, t_3$. Compute the mean postings read per query directly and by Proposition 2.

*Solution.* Directly: $q_1$ reads $4 + 2 = 6$ postings and $q_2$ reads $2 + 1 = 3$, a mean of $9/2$. By the identity: $p^D = (1, 1/2, 1/4)$ and $p^Q = (1/2, 1, 1/2)$ for $t_1, t_2, t_3$, so $N \sum_j p_j^Q p_j^D = 4\,(1/2 + 1/2 + 1/8) = 4 \times 9/8 = 9/2$. The same.

**Problem 4 (same $\ell_1$, different cost).** Two indexes over four documents and four vocabulary entries each give every document exactly one entry with weight 1. In index I every document uses entry 1; in index II document $i$ uses entry $i$. Compare the $\ell_1$ penalty, the FLOPS regularizer and the expected cost.

*Solution.* Mean weights: I has $\bar a = (1, 0, 0, 0)$, II has $(1/4, 1/4, 1/4, 1/4)$. The $\ell_1$ penalties $\sum_j \bar a_j$ are both 1. The FLOPS regularizers $\sum_j \bar a_j^2$ are 1 and $4 \times 1/16 = 1/4$. Here $p_j = \bar a_j$, so the expected number of entries a random query from the same distribution shares with a random document is $\sum_j p_j^2$: 1 for I, where every query reads the one list of length 4, and $1/4$ for II, where every query reads a list of length 1. The $\ell_1$ penalty cannot tell the indexes apart; the FLOPS regularizer prefers II by a factor of 4, and II meets the floor $c^2/\lvert V \rvert = 1/4$ of Proposition 3. Its gradient on a document's weight is $2 \bar a_j / B$ with $B = 4$ documents in the batch: $1/2$ in I and $1/8$ in II.

**Problem 5 (quantization error).** For query 185 the SPLADE weights sum to $\sum_j w_j(q) = 20.98$. Bound the change in the score of any abstract when document weights are rounded to hundredths, and compare with the actual change for abstract 856.

*Solution.* By Proposition 4 with $s = 100$, the bound is $20.98/200 = 0.105$. Abstract 856's score is 22.5632 unrounded and 22.5614 with rounded weights, a change of 0.0018, 1.74% of the bound. The bound assumes every rounding error has its largest size and the same sign; in fact the errors are spread over $[-0.005, 0.005]$ and cancel in part, and only the 32 entries the query and abstract share contribute.

## Which entries are nonzero sets the cost; the weights set the ranking

Learned sparse retrieval keeps BM25's machinery, a vector over the vocabulary scored by a dot product through postings lists, and learns what goes into the vector. That division runs through every design here. When every posting is scored, the cost of a query depends only on which entries are nonzero, exactly $N \sum_j p_j^Q p_j^D$ postings on average, whatever values the nonzero weights take; those values decide the order. DeepCT changed weights and dropped the terms whose prediction rounded to zero; doc2query added terms through generated text; SPLADE decides both in one pass, with a ReLU that keeps most entries at zero and a FLOPS penalty that presses hardest on the entries a batch of documents uses most. On Cranfield a pretrained SPLADE, trained on web questions, read 11.2 times BM25's postings, found more relevant abstracts at a depth of one hundred, and showed no detectable difference from a dense retriever; masking its expansion on both sides cost about as much nDCG@10 as its lead over BM25, and rounding its weights to integers moved its rankings little and its cost only through the postings that became zero.

Other pages take the subject further. [[late-interaction-and-colbert|Late Interaction and ColBERT]] keeps a whole vector per token in place of one weight per term, compares them at query time by MaxSim, and runs a pretrained ColBERTv2 on the same Cranfield queries. [[multi-stage-ranking|Multi-Stage Ranking]] proves that a first stage's recall at its depth caps every later stage, which is where a learned sparse retriever's higher recall@100 would count. [[hybrid-retrieval|Hybrid Retrieval]] combines a lexical ranker and a dense retriever into one first stage, measures how differently they err on Cranfield, and compares the combinations on this site's judged queries.

## References

- Dai, Z., and Callan, J. (2019). Context-aware sentence/passage term importance estimation for first stage retrieval. arXiv:1910.10687. Section and equation numbers follow version 2.
- Dai, Z., and Callan, J. (2020). Context-aware term weighting for first stage passage retrieval. In *Proceedings of SIGIR 2020*, 1533–1536. https://doi.org/10.1145/3397271.3401204. Abstract only.
- Formal, T., Piwowarski, B., and Clinchant, S. (2021). SPLADE: Sparse lexical and expansion model for first stage ranking. In *Proceedings of SIGIR 2021*, 2288–2292. https://doi.org/10.1145/3404835.3463098. Section, equation and table numbers and quotations follow arXiv:2107.05720v1.
- Formal, T., Lassance, C., Piwowarski, B., and Clinchant, S. (2021). SPLADE v2: Sparse lexical and expansion model for information retrieval. arXiv:2109.10086. Section and equation numbers follow version 1.
- Formal, T., Lassance, C., Piwowarski, B., and Clinchant, S. (2022). From distillation to hard negative sampling: Making sparse neural IR models more effective. In *Proceedings of SIGIR 2022*, 2353–2359. https://doi.org/10.1145/3477495.3531857. Section and table numbers follow arXiv:2205.04733v2.
- Lin, J. (2021). A proposed conceptual framework for a representational approach to information retrieval. *SIGIR Forum*, 55(2), 1–29. https://doi.org/10.1145/3527546.3527552. Section numbers and quotations follow arXiv:2110.01529v2.
- Lin, J., and Ma, X. (2021). A few brief notes on DeepImpact, COIL, and a conceptual framework for information retrieval techniques. arXiv:2106.14807. Section numbers follow version 1.
- Naver (n.d.). *naver/splade-cocondenser-ensembledistil*. Model card and configuration at revision `49cf4c7b0db5b870a401ddf5e2669993ef3699c7`. https://huggingface.co/naver/splade-cocondenser-ensembledistil (accessed 22 December 2026).
- Nogueira, R., and Lin, J. (2019). From doc2query to docTTTTTquery. Unpublished report, version 2, 7 December 2019. https://cs.uwaterloo.ca/~jimmylin/publications/Nogueira_Lin_2019_docTTTTTquery-v2.pdf
- Nogueira, R., Yang, W., Lin, J., and Cho, K. (2019). Document expansion by query prediction. arXiv:1904.08375. Section numbers follow version 2.
- Paria, B., Yeh, C.-K., Yen, I. E.-H., Xu, N., Ravikumar, P., and Póczos, B. (2020). Minimizing FLOPs to learn efficient sparse representations. In *International Conference on Learning Representations (ICLR 2020)*. arXiv:2004.05665. Section and equation numbers follow version 1.
