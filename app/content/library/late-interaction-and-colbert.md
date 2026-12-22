---
title: Late Interaction and ColBERT
summary: Retrieval that keeps one vector per token on both sides and compares query and document only at the end, summing each query vector's best match (MaxSim). ColBERT's encoders and training, ColBERTv2's distillation and residual compression, and five properties of MaxSim proved: one vector a side is a dot product, the mean in place of the maximum is mean pooling, monotonicity in the document's vectors, partial search as a lower bound, and a bound on compression's effect. Cranfield query 185 worked token by token; the pretrained ColBERTv2 against BM25 and a bi-encoder, with query-time variants; arithmetic, index size and compression, reimplemented over 30 seeds. Five worked problems.
tags: information retrieval, late interaction, ColBERT, multi-vector retrieval, MaxSim, compression, Cranfield
parent: neural-ranking-and-hybrid-retrieval
---

ColBERT encodes query and document separately, a vector per token, and scores them by MaxSim, the sum of each query vector's best dot product with a document vector. Proved here: one vector a side makes MaxSim a dot product; the mean in place of the maximum is mean pooling; the score never falls when a document gains vectors; a partial search gives a lower bound; compression moves the score by at most $N_q$ times the largest reconstruction error. On Cranfield ColBERTv2 scored nDCG@10 0.367, not separated by paired tests from BM25 (0.368) or a bi-encoder (0.382); its 16-bit index is 23.6 times the bi-encoder's 32-bit one, and 36-byte compressed vectors left nDCG@10 at 0.368 (median, 30 seeds). Limits: one checkpoint, one small collection outside its training domain.

Cranfield query 185 asks for *experimental studies on panel flutter*. A bi-encoder that turns the whole query into one vector ranks a review of panel flutter, abstract 658, and a status report on it, abstract 864, above abstract 856, *some experimental studies of panel flutter at mach 1.3*, which the judges rated relevant, as [[dense-passage-retrieval|Dense Passage Retrieval]] reports. That page reads the failure, without isolating its cause, as the word *experimental* receiving only a share of one vector's direction. Suppose instead that the query keeps a vector for each of its words and that each word looks for its own best match in the abstract. Then *experimental* finds *experimental* in abstract 856 with a cosine of 0.914, while in abstract 658, a review, its best match scores 0.707, and the sum over the query's vectors puts 856 first, 658 second and 864 third. A model built this way sits between the bi-encoder and the cross-encoder, and it pays for its finer matching with a vector for every token in the index.

**Late interaction** is the design in which a query and a document are encoded separately, each into one vector per token, and are compared only at the end, by a cheap function of the two sets of vectors. The function used by **ColBERT** (Khattab and Zaharia, 2020) sums, over the query's vectors, each one's largest similarity with any of the document's vectors; this is called **MaxSim**. Because the document's vectors do not depend on the query, they are computed once at indexing time, as a bi-encoder's are. Because the comparison keeps each query token separate, a word that a single vector would average away can still decide a match. The design matters because it is a third choice of where a query and a document meet, with its own costs: arithmetic per document that grows with the number of query vectors, and an index that grows with the number of tokens.

This page assumes the bi-encoder and the cross-encoder of [[sentence-and-passage-encoders|Sentence and Passage Encoders]], the dense retriever and the BM25 baseline on Cranfield of [[dense-passage-retrieval|Dense Passage Retrieval]], and the paired tests of [[significance-testing|Comparing Systems with Significance Tests]]. It is the site's home of late interaction, MaxSim and its properties, ColBERT and ColBERTv2, and the residual compression of token vectors. It follows Khattab and Zaharia (2020, §1, §3 and §4) and Santhanam et al. (2022, §1, §3, §5 and Appendices A and B), with the released ColBERT code for what the papers leave open. Every number of the experiments and of worked problem 5 is computed by `tools/experiments/neural-ranking/late-interaction-and-colbert.py` in the site's repository, which fails if a number it checks is missing from the page; values are rounded half up at the last digit shown.

## Late interaction delays the comparison until both texts are encoded

Where a query and a document first meet decides what can be computed before the query arrives. [[sentence-and-passage-encoders|Sentence and Passage Encoders]] sets out the two familiar choices. A **cross-encoder** reads the query and the document as one input, so every query token attends to every document token in every block, and nothing about the document can be computed before the query is known: one pass through the network per pair. A **bi-encoder** reads each text alone and pools its token vectors into one, so documents are encoded in advance and a query costs one pass plus a dot product per document. [[cross-encoder-reranking|Cross-Encoder Re-ranking]] measures what the first buys as a re-ranker, and [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] what the second's pooling costs.

Khattab and Zaharia (2020, §1 and Figure 2) set out the tension between these designs. Models in which query and document terms interact "tend to be superior for IR tasks", they write, while a model that represents each text on its own "makes it possible to precompute document representations offline". Their proposal is to keep both "by retaining yet judiciously delaying the query–document interaction". Lin (2021, §2.1) later described the bi-encoder and the cross-encoder as "the two extreme cases of a single underlying design", which differ only in the **comparison function** that turns the two encoders' outputs into a score: a dot product of two finished vectors at one end, the whole transformer at the other.

Late interaction takes the bi-encoder's separation and drops its pooling. Both texts are still encoded alone, so document vectors are still computed in advance. But the token vectors are kept, all of them, and the query and document meet in a comparison function that looks at every pair of tokens with no attention and no learned parameters. That comparison sees every token, as the cross-encoder's does, but only after encoding, and it costs a few dot products per pair of tokens.

## ColBERT: one shared encoder, two markers and a sum of maxima

### The encoders

Khattab and Zaharia (2020, §3.2) share one BERT network between queries and documents and mark which is which with a special token placed after BERT's `[CLS]`: `[Q]` for a query and `[D]` for a document. (In the released code these are the vocabulary's unused entries `[unused0]` and `[unused1]`.)

- **Query.** The query's word pieces are prefixed with `[CLS] [Q]` and padded with BERT's `[MASK]` token to a fixed length $N_q = 32$ (truncated if longer). The paper calls this **query augmentation** and describes it as "a soft, differentiable mechanism" for learning "to expand queries with new terms or to re-weigh existing terms": the output vectors at the `[MASK]` positions are kept and take part in the score.
- **Document.** The word pieces are prefixed with `[CLS] [D]`; no masks are added. After encoding, the vectors at punctuation tokens are dropped, to reduce the number of vectors stored.
- **Both.** BERT's output at each position passes through a linear layer with no activation that reduces it to $m = 128$ dimensions, and each vector is then scaled to unit length, so that a dot product is a cosine.

In their notation (§3.2, equations 1 and 2), with `#` for the mask tokens,

$$E_q := \mathrm{Normalize}(\mathrm{CNN}(\mathrm{BERT}(\text{"[Q]} q_0 q_1 \dots q_l \#\# \dots \#\text{"}))),$$
$$E_d := \mathrm{Filter}(\mathrm{Normalize}(\mathrm{CNN}(\mathrm{BERT}(\text{"[D]} d_0 d_1 \dots d_n\text{"})))),$$

where the equations write "CNN" for the step the text describes as the linear layer. The released ColBERTv2 checkpoint stores its settings with it: query length 32, document length 180 positions, dimension 128, punctuation masked, and the `[MASK]` positions excluded from attention (`attend_to_mask_tokens` false), so that no real token attends to them while they attend to the real tokens.

### The score and its training

Write the query's vectors as $\vec q_1, \dots, \vec q_{N_q}$ and the document's as $\vec d_1, \dots, \vec d_{L_d}$, all unit vectors in $\mathbb{R}^m$. The late-interaction score (their equation 3, §3.3) is

$$S(q, d) = \sum_{i=1}^{N_q} \max_{j = 1, \dots, L_d} \vec q_i \cdot \vec d_j .$$

Each query vector finds the document vector most like it, and the best similarities are added. The paper's description (§3.1) is that the mechanism "softly searches for each query term ... against the document's embeddings, quantifying the strength of the 'match' via the largest similarity score". The comparison has "no trainable parameters" (§3.3); everything learned is in the encoders.

ColBERT was trained on triples of a query, a relevant passage and a nonrelevant one, with a softmax cross-entropy over the two scores (§3.3), using BERT-base, a learning rate of $3 \times 10^{-6}$ and batches of 32 (§4.1.2). The triples were MS MARCO's official ones, whose negatives, as Santhanam et al. (2022, §3.2) describe them, are sampled from passages that BM25 retrieved and nobody annotated. ColBERTv2 (§3.2) kept the architecture and changed the supervision. Its authors indexed the training passages with a ColBERT model trained on triples as in their own earlier work (§3.2), retrieved the top passages for each training query, scored each query-passage pair with a 22-million-parameter MiniLM cross-encoder, and trained on 64 passages per query with a KL-divergence loss that makes ColBERT's scores match the cross-encoder's distribution, plus in-batch negatives; the procedure was repeated once to refresh the index and the negatives. This is the distillation of [[hard-negatives-and-distillation|Hard Negatives and Distillation]], with a KL-divergence loss. The authors chose it because ColBERT's scores, sums of cosines, have "a restricted scale, which may not align directly with the output scores of the cross-encoder" (§3.2).

## Four properties of MaxSim that hold for any unit vectors

The definition of MaxSim alone settles what the score can and cannot do, before any training. The four propositions below hold for any unit vectors, trained or not, with $N_q$ query vectors and $L_d$ document vectors as in the score above.

**Proposition 1 (one vector each is a dot product).** If $N_q = L_d = 1$, then $S(q, d) = \vec q_1 \cdot \vec d_1$.

*Proof.* With one term in the sum and one in the maximum, the score is the single dot product. $\square$

So a bi-encoder is the special case of late interaction with one vector per text, and late interaction generalizes it by keeping more.

**Proposition 2 (averaging collapses to one vector).** Replace the maximum by the mean over the document's vectors. The resulting score equals $N_q\, \bar{q} \cdot \bar{d}$, where $\bar q$ and $\bar d$ are the means of the query's and the document's vectors; it therefore ranks documents exactly as the dot product of mean-pooled vectors does. And it never exceeds MaxSim:

$$\sum_{i=1}^{N_q} \frac{1}{L_d} \sum_{j=1}^{L_d} \vec q_i \cdot \vec d_j \;=\; N_q\, \bar q \cdot \bar d \;\le\; S(q, d).$$

*Proof.* For the equality, the dot product is linear in each argument: $\sum_i \frac{1}{L_d} \sum_j \vec q_i \cdot \vec d_j = \big(\sum_i \vec q_i\big) \cdot \big(\frac{1}{L_d} \sum_j \vec d_j\big) = N_q \bar q \cdot \bar d$. For a fixed query $N_q \bar q$ is a fixed vector, so the ranking is that of $\bar q \cdot \bar d$. For the inequality, a mean of numbers never exceeds their maximum, so each term $\frac{1}{L_d}\sum_j \vec q_i \cdot \vec d_j \le \max_j \vec q_i \cdot \vec d_j$, and summing over $i$ keeps the inequality. $\square$

In words: averaging the similarities is the same as averaging the vectors first. The paper's ablation [B] trained a model with average similarity in place of the maximum and found it clearly worse (§4.4, Figure 5, a figure without tabulated values). By Proposition 2, whatever its training, that model ranked as a bi-encoder with mean pooling (of vectors not rescaled after pooling) does. Its ablation [A], a single vector of 4,096 dimensions taken at `[CLS]` (as many numbers as $32 \times 128$), was also "considerably less effective" (§4.4). The maximum is what makes the design more than one vector.

**Proposition 3 (bounds and monotonicity).** $-N_q \le S(q, d) \le N_q$. Adding vectors to a document never lowers its score, and removing vectors never raises it.

*Proof.* Each term is a cosine of unit vectors, between $-1$ and $1$, and there are $N_q$ terms. If the document's set of vectors grows, each maximum is taken over a larger set and cannot fall, so neither can the sum; removing vectors is the same argument reversed. $\square$

Two consequences matter in practice. A longer document has more chances to match each query vector, and nothing in the score corrects for length, unlike the length normalization of [[okapi-bm25|Okapi BM25]]. And a search that looks at only some of a document's vectors gets a score that is too low, never too high, which Proposition 4 makes exact.

**Proposition 4 (partial search is a lower bound).** Let $J_i \subseteq \{1, \dots, L_d\}$ be any nonempty set of the document's vectors examined for query vector $i$, and $\tilde S(q, d) = \sum_i \max_{j \in J_i} \vec q_i \cdot \vec d_j$. Then $\tilde S(q, d) \le S(q, d)$, with equality exactly when, for every $i$, $J_i$ contains a vector at which the full maximum is reached.

*Proof.* For each $i$, the maximum over the subset $J_i$ is at most the maximum over all $j$, with equality exactly when the subset contains a maximizer. Summing over $i$ gives the inequality, and the sum of nonnegative differences is zero exactly when every difference is zero. $\square$

The proposition needs every $J_i$ nonempty. If no vector of a document is examined for some query vector and that term is counted as 0, the sum is still a lower bound only when the true maximum for that query vector is not negative; a cosine can be negative.

Proposition 4, together with the score's split into one term per query vector, is what lets late interaction retrieve from a whole collection and not only re-rank a short list. Lin (2021, §4) observes that a comparison function other than the dot product "may need its own dedicated physical retrieval model", and MaxSim got one. ColBERT's end-to-end retrieval (Khattab and Zaharia, 2020, §3.6) searches, for each of the 32 query vectors, a vector index over all document vectors of the collection, maps the hits back to their documents, and then scores the documents found this way in full. ColBERTv2's candidate generation (Santhanam et al., 2022, §3.5) does the same with its centroids, much as the [[inverted-file-indexes-for-vectors|Inverted File Indexes for Vectors]] page describes: for each query vector it scans the document vectors near its nearest centroids and max-reduces the similarities per document, which, in the paper's words, "computes a lower-bound on the true MaxSim". Proposition 4 is that lower bound, and it says when the bound is exact. (ColBERTv2 computes it on compressed vectors, so it bounds MaxSim over the compressed vectors; Proposition 5 below bounds how far that is from the score over the originals.)

## Query 185: per-token matching separates the experimental study from the review

Query 185 of Cranfield, *experimental studies on panel flutter*, shows MaxSim at work on a real query, scored by a trained model. The pinned model is `colbert-ir/colbertv2.0` at revision `c1e84128e85ef755c096a95bdb06b47793b13acf`, the checkpoint released with the ColBERTv2 paper (MIT license). Its encoder is our transcription of the reference implementation (the ColBERT repository at commit `cc4f3dc`), with the checkpoint's own settings; there is no ColBERT library in the environment to compare against, so the transcription's correctness rests on reading the code and on the results below.

Query 185 becomes 32 vectors: `[CLS]`, `[Q]`, *experimental*, *studies*, *on*, *panel*, *flutter*, the full stop, `[SEP]`, and 23 `[MASK]` positions. Against abstract 856 (*some experimental studies of panel flutter at mach 1.3*, 159 vectors), each query vector's best match is:

| Query vector | Best match in abstract 856 | Cosine |
|---|---|---|
| `[CLS]` | `[CLS]` | 0.706 |
| `[Q]` | *experimental* | 0.902 |
| *experimental* | *experimental* | 0.914 |
| *studies* | *studies* | 0.910 |
| *on* | *the* | 0.697 |
| *panel* | *panel* | 0.904 |
| *flutter* | *flutter* | 0.902 |
| full stop | *flutter* | 0.883 |
| `[SEP]` | `[CLS]` | 0.698 |
| 23 `[MASK]` vectors | *flutter* 9, *panel* 6, *studies* 4, *experimental* 4 | 20.369 in all |

{{figure: maxsim-query-185.svg | The cosine of each of query 185's 32 vectors (rows) with each of abstract 856's 159 vectors (columns, in text order), with each row's maximum circled. Notice that the 23 [MASK] rows are not blank: they light up in the same few columns as the content words above them, so each acts as another vote for one of the query's words, and that all but one row's best match lies among the first 27 vectors: the title, which the abstract's text repeats, and the opening words of its first sentence, all of which repeat the query's words.}}

The nine vectors of real tokens contribute 7.516 and the 23 mask vectors 20.369, a total of $S = 27.885$. Nearly three quarters of the score comes from the augmentation. Every one of the 23 mask vectors takes its best match at one of the query's four content words, so in the sum each counts as another copy of that word. Against this abstract, then, augmentation plays the second of the two roles the paper names, re-weighing the query's own terms, and adds no new ones; against abstract 658, two mask vectors take their best match at *review*, a word the query does not contain.

Against abstract 658, the review of panel flutter (164 vectors), *panel* and *flutter* match about as well as in abstract 856 (0.910 and 0.881), but *experimental* finds only 0.707 and *studies* finds *review* at 0.342. The total is 23.203. Against abstract 864, a status report of 58 vectors that is the dense retriever's second result, *experimental* and *studies* find nothing better than *results* (0.226 and 0.390), and the total is 21.037. MaxSim puts the relevant experimental study first, and its lead over the review comes mostly from *experimental*, the word that, on the reading of Dense Passage Retrieval, a single vector diluted, and from *studies*. Of the 4.682 by which abstract 856 beats 658, 4.042 comes from the query vectors whose best match in 856 is *experimental* or *studies*: the two words themselves (0.775), the `[Q]` marker (0.228) and the mask vectors that copy them (3.039). Over all 1,400 abstracts, ColBERTv2's top ten for query 185 are 856, 857, 1008, 390, 766, 15, 858, 627, 658 and 948, with an nDCG@10 of 0.732, against 0.807 for BM25 and 0.290 for the dense retriever.

## On Cranfield, ColBERTv2 is level with BM25 and the bi-encoder

The pretrained ColBERTv2 was run on all of Cranfield to see whether per-token matching that helps one query helps the collection. Each of the 1,400 abstracts of Cranfield ([[test-collections|Test Collections and the Cranfield Paradigm]] describes the collection) was encoded once, and every one of the 225 queries was scored against all of them by MaxSim, with no approximation. The baselines are those of [[dense-passage-retrieval|Dense Passage Retrieval]]: the BM25 of [[comparing-ranking-models|Comparing Ranking Models]] ($k_1 = 1.2$, $b = 0.75$, with stemming and stop-word removal) and the pair-trained MiniLM bi-encoder (`all-MiniLM-L6-v2`) with one vector per abstract. nDCG@10 uses gain $5 - \text{grade}$, and recall counts any graded abstract as relevant.

| Ranker | nDCG@10 | Recall@10 | Recall@100 | Recall@1000 |
|---|---|---|---|---|
| BM25 | 0.368 | 0.397 | 0.737 | 0.952 |
| Dense (bi-encoder, one vector) | 0.382 | 0.416 | 0.772 | 0.989 |
| ColBERTv2 (exhaustive MaxSim) | 0.367 | 0.394 | 0.749 | 0.977 |

On this collection late interaction is not ahead of either baseline. Against BM25 the difference in nDCG@10 is $-0.001$ ($t = -0.11$, $p = 0.91$; better on 99 queries, worse on 91; 95% bootstrap interval $[-0.024, 0.021]$), and in recall@100 $+0.012$ ($p = 0.28$). Against the dense retriever it is $-0.015$ ($p = 0.26$; interval $[-0.041, 0.011]$) and in recall@100 $-0.024$ ($p = 0.065$). With 225 queries the paired tests of [[significance-testing|Comparing Systems with Significance Tests]] cannot tell any of these differences from chance.

**Example (a stronger model is not stronger everywhere).** ColBERTv2's authors report it ahead of every other system in their Table 4 on MS MARCO's development queries, the domain it was trained in, with an MRR@10 of 39.7, and the best of the systems they compared on 22 of 28 tests outside that domain (§1 and Table 5). One might expect it to lead on Cranfield too. It does not. Cranfield's abstracts on aerodynamics are neither MS MARCO nor any of those 28 tests, and [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] reports that on the BEIR benchmark the original ColBERT was above BM25 on 9 of 18 datasets, a sign that outside the training domain the order of a model and BM25 changes from one collection to the next. One cause on Cranfield can be measured. The checkpoint reads at most 180 positions of a document, which leaves 177 word pieces once `[CLS]`, `[D]` and `[SEP]` are placed, and 756 of the 1,400 abstracts are longer: more than half are cut, and late interaction never sees their ends. Read up to 512 positions, which leaves only 23 abstracts cut, the index holds 270,397 vectors in place of 198,189, and nDCG@10 rises to 0.380 (+0.013, $p = 0.035$) while recall@100 barely moves, from 0.749 to 0.752 ($p = 0.62$). The cut accounts for part of the shortfall at the top of the list, and even with nearly whole abstracts late interaction does not pull ahead of the dense retriever's 0.382 here. (The configuration stored with the checkpoint, which names its training run, cuts documents at 180 positions; reading further is something it was not trained for, and it helped anyway.)

### Changing the scoring at query time: the masks add 0.019, the mean loses 0.148

The trained ColBERTv2 can be scored differently without retraining, which tests which parts of the design carry its result on Cranfield. These variants change only the scoring of the same trained model; they are not the paper's ablations, which retrained a model for each.

| Variant (same trained model) | nDCG@10 | Difference from full | $p$ |
|---|---|---|---|
| Full MaxSim, 32 query vectors | 0.367 | | |
| The `[MASK]` vectors left out of the sum | 0.348 | −0.019 | 0.0003 |
| Mean in place of the maximum (Proposition 2) | 0.219 | −0.148 | < 0.0001 |

Cranfield's queries are long for a 32-position query: the median query leaves room for only 9 `[MASK]` positions (query 185, with 23, is one of the shortest), 43 queries have none, and 38 are longer than the 29 word pieces that fit and are cut. Leaving out the mask vectors costs 0.019. Encoding the queries with no `[MASK]` padding at all gives exactly the same vectors for the real tokens, because the masks are excluded from attention; the script checks that the two variants give identical vectors to within the stored precision and the same top ten for every query. So on this collection the augmentation helps, as the paper's ablation [C] found on MS MARCO, and for this checkpoint it helps only by adding vectors to the sum. Replacing the maximum by the mean, which by Proposition 2 turns the model into a mean-pooled single vector, loses 0.148 and falls far below the dense retriever. Our reading, which no experiment here isolates, is that this model's token vectors were trained to be matched one at a time and lose their information when averaged.

**Late interaction on vectors not trained for it.** The opposite experiment takes the pair-trained MiniLM, which was trained to be mean-pooled, and scores Cranfield by MaxSim over its token vectors (each scaled to unit length). It scores 0.383 in nDCG@10, against 0.382 for the same network's pooled vector ($p = 0.89$). Keeping the token vectors of a network trained for one pooled vector neither helped nor hurt here. Whether training the token vectors for MaxSim is what gives late interaction its gains is not tested by this comparison, since ColBERTv2 and MiniLM also differ in size, training data and objective.

## The cost: arithmetic per document and a vector per token in the index

Late interaction pays for its per-token matching twice: once in the arithmetic of every score, and once, more heavily, in the size of the index.

### Arithmetic grows with the number of query vectors

Scoring one query against one document by MaxSim takes $N_q \times L_d$ dot products of $m$ numbers, that is $N_q L_d m$ multiply-adds. On Cranfield the abstracts keep 141.6 vectors on average, so one pair costs $32 \times 141.6 \times 128 \approx 580{,}000$ multiply-adds, and one query against the whole collection

$$32 \times 198{,}189 \times 128 = 811{,}782{,}144$$

multiply-adds, where 198,189 is the total number of stored vectors. The bi-encoder needs $1{,}400 \times 384 = 537{,}600$, about 1,510 times fewer. Scoring all 225 queries exhaustively took seconds on the laptop that ran the script (the script prints the timing; it varies with the machine's load and is not asserted).

A cross-encoder costs far more, for a reason Khattab and Zaharia (2020, §3.5) give: to re-rank $k$ documents it runs BERT on $k$ inputs, each as long as the query and a document together, with attention whose cost grows with the square of the length, while ColBERT runs BERT once, on the short query, and the stored document vectors do the rest. Their Table 1 estimates 97 trillion floating-point operations per query to re-rank the 1,000 BM25 results of an MS MARCO query with BERT-base, against 7 billion for ColBERT, which the table gives as 13,900 times as many, and reports 61 milliseconds of re-ranking latency on one GPU against 10,700.

### Storage: the index was the objection

The heavier price is the index, because each document stores a vector per token. On Cranfield, at 16 bits per number,

$$198{,}189 \times 128 \times 2 = 50{,}736{,}384 \text{ bytes},$$

50.7 megabytes, against 2,150,400 bytes for the bi-encoder's one 384-number vector per abstract at 32 bits: 23.6 times as much, and twice that ratio if the bi-encoder's vectors were also stored at 16 bits.

At the scale of MS MARCO's 8.8 million passages the index runs to between 143 and 286 GiB at full dimension. ColBERT's own Table 4 (Khattab and Zaharia, 2020) gives 286 GiB at 4 bytes per number for re-ranking, 154 GiB at 2 bytes for end-to-end retrieval and 143 GiB at 2 bytes for re-ranking with L2 distance, and as little as 27 GiB with 24 dimensions at 2 bytes, at an MRR@10 of 33.9 against 34.9 for the 286 GiB setting. Lin and Ma (2021, §4) set the 154 GB beside 26 GB for the single-vector dense model TCT-ColBERTv2 and 1.3 GB for the Lucene index of the learned sparse model uniCOIL ([[learned-sparse-retrieval|Learned Sparse Retrieval]]). Lin (2021, §4) put it beside 660 MB for an inverted index and argued that, with quality, space, time and cost all considered, "it is difficult to see ColBERT as a practical solution for real-world problems".

ColBERTv2 (Santhanam et al., 2022) addresses the same problem. Its authors write that late interaction "inflates the space footprint of these models by an order of magnitude" (abstract) and add a second worry: single-vector models trained with distillation and mined negatives "sometimes perform on-par or even better than 'vanilla' late interaction models" (§1). Their answer to the second was the supervision described above, and the model, searched through its 2-bit compressed index, reached an MRR@10 of 39.7 on MS MARCO's development queries against 36.0 for the original ColBERT (their Table 4). Their answer to the first was residual compression: the MS MARCO index fell from 154 GiB to 16 GiB at 1 bit per dimension or 25 GiB at 2 bits, including 4.5 GiB of inverted lists, a reduction of 6 to 10 times; they set this beside a little over 25 GiB for one 768-dimension vector per passage at 4 bytes per number (§5.3). Unless stated otherwise, their results use the 2-bit index (§5).

### Residual compression stores a centroid and a few bits per coordinate

ColBERTv2 (§3.3) reduces each token vector to a few bytes. Its authors hypothesize that ColBERT's vectors "cluster into regions that capture highly-specific token semantics", and they report evidence in their Appendix A: clustering the nearly 600 million token vectors of MS MARCO, with $2^{18}$ clusters, roughly 90% of clusters held at most 16 distinct non-stopword tokens, against less than half for random vectors with the same distribution of tokens. If vectors of the same word in similar contexts lie close together, a vector is well described by the nearest of a set of centroids plus a small correction.

Choose centroids $\vec C_1, \dots, \vec C_K$ with [[k-means|k-means]] over the collection's vectors. Store each vector $\vec v$ as the index $t$ of its nearest centroid and its **residual** $\vec r = \vec v - \vec C_t$ quantized coordinate by coordinate to $b$ bits, that is to one of $2^b$ values. The reconstruction is $\tilde{\vec v} = \vec C_t + \tilde{\vec r}$. The paper counts $\log_2 K + b m$ bits per vector and in practice stores 4 bytes for the centroid index and 16 or 32 bytes for the residual at $b = 1$ or 2, so 20 or 36 bytes per vector against 256 bytes at 16 bits. The authors call the scheme "a natural extension of product quantization to multi-vector representations" (§3.3). Encoding a vector as its offset from the nearest centroid is also the residual coding of IVFADC, which [[product-quantization|Product Quantization]] derives with a product quantizer in place of ColBERTv2's per-coordinate bits; that connection is ours.

The paper sets the number of centroids "proportionally to the square root" of the number of vectors (§3.4), and its footnote 3 gives $16\sqrt{n}$ rounded to a power of two, in words ("round down to the nearest power of two larger than") that leave the direction unclear. The released code (`collection_indexer.py` and `residual.py` at commit `cc4f3dc`) rounds down and fixes the rest:

- **Centroids.** The number is $2^{\lfloor \log_2(16 \sqrt{n}) \rfloor}$ for an estimated $n$ vectors, and k-means is trained on the vectors of a sample of passages (for a collection the size of Cranfield, all of them), minus a held-out 5% (at most 50,000 vectors).
- **Cutoffs.** The $2^b - 1$ cutoffs between quantization levels are the quantiles $1/2^b, \dots, (2^b - 1)/2^b$ of the residual values of the held-out vectors, pooled over all coordinates, and each level is reconstructed as the quantile at the middle of its range.
- **Three steps the paper's formula does not show.** After k-means the code scales the centroids to unit length, it assigns each vector to the centroid of largest dot product (with unit centroids, the nearest by angle), and it scales each reconstruction $\vec C_t + \tilde{\vec r}$ back to unit length.

How far compression can move a score is bounded by how far each reconstructed vector lies from its original, as Proposition 5 shows.

**Proposition 5 (compression moves the score by a bounded amount).** Let every document vector $\vec d_j$ be replaced by $\tilde{\vec d}_j$, and let $\tilde S$ be MaxSim over the replacements, with the $N_q$ query vectors unit vectors and unchanged. Then

$$\lvert S(q, d) - \tilde S(q, d) \rvert \;\le\; \sum_{i=1}^{N_q} \max_j \lvert \vec q_i \cdot (\vec d_j - \tilde{\vec d}_j) \rvert \;\le\; N_q \max_j \lvert \vec d_j - \tilde{\vec d}_j \rvert .$$

*Proof.* First a fact about maxima: for numbers $a_1, \dots, a_L$ and $b_1, \dots, b_L$, $\lvert \max_j a_j - \max_j b_j \rvert \le \max_j \lvert a_j - b_j \rvert$. To see it, let $a_k$ be the largest $a$; then $\max_j a_j - \max_j b_j \le a_k - b_k \le \max_j \lvert a_j - b_j \rvert$, and exchanging the roles of $a$ and $b$ bounds the difference the other way. Apply this with $a_j = \vec q_i \cdot \vec d_j$ and $b_j = \vec q_i \cdot \tilde{\vec d}_j$ for each $i$, and sum over $i$ with the triangle inequality: that is the first inequality. For the second, the Cauchy-Schwarz inequality gives $\lvert \vec q_i \cdot (\vec d_j - \tilde{\vec d}_j) \rvert \le \lvert \vec q_i \rvert \lvert \vec d_j - \tilde{\vec d}_j \rvert = \lvert \vec d_j - \tilde{\vec d}_j \rvert$, since $\vec q_i$ is a unit vector. $\square$

In words: no score can move by more than the number of query vectors times the worst reconstruction error among the document's vectors.

**The scheme measured on Cranfield.** The script reimplements the scheme on Cranfield's 198,189 vectors: $K = 2^{\lfloor \log_2(16\sqrt{198{,}189}) \rfloor} = 4{,}096$ centroids. To keep each run to under a minute, k-means is fitted on a random sample of 65,536 of the vectors for 10 iterations, where the reference indexer, for a collection this small, would use every vector except the held-out 5%, and the checkpoint's stored setting is 20 iterations. The rest follows the code: unit centroids, assignment by largest dot product, quantized residuals and renormalized reconstructions. The held-out 5% for the cutoffs is drawn from the vectors outside the sample. The random parts (sample, starting centroids, held-out set) are seeded, with 30 seeds, 0 to 29; the table gives medians with interquartile ranges in brackets. The queries are not compressed.

| Stored vector | Bytes per vector | nDCG@10 | Recall@100 | Mean distance from the original | Queries with the same top ten |
|---|---|---|---|---|---|
| 16-bit numbers, uncompressed | 256 | 0.367 | 0.749 | 0 | 225 |
| Centroid index only | 4 | 0.343 [0.340, 0.345] | 0.754 [0.752, 0.757] | 0.448 | 0 [0, 0] |
| Centroid and 1-bit residual | 20 | 0.363 [0.361, 0.364] | 0.755 [0.753, 0.758] | 0.296 | 1 [0, 1] |
| Centroid and 2-bit residual | 36 | 0.368 [0.366, 0.369] | 0.754 [0.752, 0.755] | 0.192 | 8.5 [7, 10] |

On this collection compression costs almost nothing in the measures, and the residual is what makes it cheap. The centroid alone, 4 bytes in place of 256, moves the unit-length vectors by 0.448 on average and costs 0.024 in median nDCG@10; it was below the uncompressed 0.367 on all 30 seeds, at most 0.353. One bit per coordinate recovers most of that and two bits all of it: at 36 bytes per vector, a seventh of the 16-bit size, the median nDCG@10 is 0.368 against 0.367 uncompressed, with seeds on both sides of it (0.361 to 0.372), and recall@100 is 0.754 (0.750 to 0.759 over the 30 seeds), slightly above the uncompressed 0.749 on every seed. These are comparisons of medians and ranges over seeds; no paired test over queries was run between the compressed and uncompressed rankings. ColBERTv2's paper reports the same pattern on MS MARCO (its Appendix B): a ColBERT model with an MRR@10 of 36.2 kept 36.2 at 2 bits and fell to 35.5 at 1 bit, and recall@50 went from 82.1 to 82.3 and 81.6.

The rankings themselves do move: at 2 bits, a median of only 8.5 of the 225 queries keep exactly the same top ten. Proposition 5 allows far more movement than occurs. The farthest any compressed vector lies from its original is 0.870 (median over seeds, at 2 bits), so for a document holding that vector the bound allows a 32-vector query's score to move by up to 27.8, about a whole score. Reaching it would need every query vector's best match to be among the worst-compressed vectors with every error pointing the same way. The scores actually move by much less, enough to swap close neighbors in many top tens and, on these measures, too little to change effectiveness. Why the scores move so much less than the bound was not measured across the collection; worked problem 5 takes one case apart. The script checks the bound for every abstract on 15 queries at each setting of seed 0.

## What is proved here, what is cited, and what the experiment measured

**Proved on this page.** Propositions 1 to 5: that MaxSim with one vector a side is a dot product; that averaging in place of the maximum is exactly a mean-pooled single-vector score, and never exceeds MaxSim; the bounds and the monotonicity of the score in the document's vectors; that a search over part of the vectors gives a lower bound, exact when it contains each maximizer; and the bound on the effect of compressing the document vectors. The arithmetic of cost and storage.

**Cited.** ColBERT's architecture, training, settings, ablations, costs, index sizes and MS MARCO results (Khattab and Zaharia, 2020); ColBERTv2's supervision, residual compression, centroid rule, candidate generation, index sizes and results, and the clustering evidence for compression (Santhanam et al., 2022), with the details of the released code; the comparison-function frame and the critique of ColBERT's index size (Lin, 2021); the index sizes compared by Lin and Ma (2021).

**Measured, for one checkpoint on one small collection outside its training domain.** ColBERTv2 with exhaustive MaxSim could not be told apart from BM25 or from the pair-trained MiniLM bi-encoder on Cranfield. On query 185 its per-token matching put the experimental study above the review and the status report, where the single vector did not. The `[MASK]` vectors add 0.019 in nDCG@10; replacing the maximum with the mean loses 0.148. MaxSim over a bi-encoder's token vectors changed nothing measurable. The index of 16-bit token vectors is 23.6 times the bi-encoder's index of 32-bit single vectors, and residual compression, reimplemented as the released code does it with k-means on a sample, to 36 bytes per vector left median nDCG@10 where it was and recall@100 slightly above while changing most queries' top ten.

## Terms used on this page

- **Late interaction.** Encoding query and document separately into one vector per token and comparing the two sets only at the end, by a function with no learned parameters.
- **MaxSim.** The late-interaction score: the sum over query vectors of each one's largest dot product with a document vector.
- **Comparison function.** The function that turns the outputs of the query and document encoders into a score (Lin, 2021): a dot product for a bi-encoder, MaxSim for ColBERT, the whole transformer for a cross-encoder.
- **$N_q$, $L_d$, $m$.** The number of query vectors (32 for ColBERT), the number of a document's stored vectors, and their dimension (128).
- **`[Q]`, `[D]`.** The marker tokens that tell the shared encoder whether it reads a query or a document.
- **Query augmentation.** Padding the query with `[MASK]` tokens to $N_q$ positions and keeping their output vectors in the score.
- **Mean pooling.** Averaging a text's token vectors into one vector.
- **Exhaustive MaxSim.** Scoring every document of the collection with every one of its vectors, with no index.
- **Candidate generation.** Finding, through a vector index, the documents with vectors near some query vector, before scoring them in full.
- **Centroid, residual, $b$-bit residual.** A k-means center of the token vectors; a vector minus its centroid; the residual with each coordinate replaced by one of $2^b$ levels.
- **Reconstruction error.** The distance between a vector and its compressed reconstruction.

## Worked problems

These problems are posed on small exact cases and on Cranfield. Problems 1 to 4 are exact arithmetic, whose main values the script asserts; problem 5's numbers come from the stored compression run of seed 0.

**Problem 1 (MaxSim by hand).** A query has two unit vectors in the plane, $\vec q_1 = (1, 0)$ and $\vec q_2 = (0.6, 0.8)$. Document A has vectors $(0.8, 0.6)$ and $(0, 1)$; document B has the single vector $(0.96, 0.28)$. Compute both scores, and compare with the bi-encoder that mean-pools and normalizes each side.

*Solution.* MaxSim ties the two documents, and the bi-encoder strongly prefers B. For A: $\vec q_1$ matches $(0.8, 0.6)$ with 0.8 and $(0, 1)$ with 0, so its best is 0.8; $\vec q_2$ matches them with $0.48 + 0.48 = 0.96$ and 0.8, so its best is 0.96. $S(q, A) = 0.8 + 0.96 = 1.76$. For B: $\vec q_1 \cdot (0.96, 0.28) = 0.96$ and $\vec q_2 \cdot (0.96, 0.28) = 0.576 + 0.224 = 0.8$, so $S(q, B) = 1.76$. With mean pooling, $\bar q = (0.8, 0.4)$, of length $\sqrt{0.8} = 0.894$; A's mean is $(0.4, 0.8)$, of the same length; B's is itself. The cosines are $\cos(\bar q, \bar A) = (0.32 + 0.32)/0.8 = 0.8$ and $\cos(\bar q, B) = (0.768 + 0.112)/0.894 = 0.984$. B's single vector lies between the query's two directions, which pooling rewards; MaxSim credits A for matching each query vector with a different one of its own.

**Problem 2 (counting the work).** A collection has 10,000 passages of 60 stored vectors each, $m = 128$, and queries of $N_q = 32$ vectors. How many multiply-adds does exhaustive MaxSim take per query, and how many does a bi-encoder of dimension 768 take? How many bytes does each index take at 2 bytes per number?

*Solution.* MaxSim: $32 \times 10{,}000 \times 60 \times 128 = 2{,}457{,}600{,}000$, about 2.5 billion. Bi-encoder: $10{,}000 \times 768 = 7{,}680{,}000$, which is 320 times fewer. Storage: $10{,}000 \times 60 \times 128 \times 2 = 153{,}600{,}000$ bytes for late interaction, $10{,}000 \times 768 \times 2 = 15{,}360{,}000$ for the bi-encoder, ten times less: the ratio is $60 \times 128 / 768 = 10$. The compute ratio is larger by the factor $N_q = 32$, since every query vector is compared, where the bi-encoder compares one.

**Problem 3 (the average rule).** For the query and documents of Problem 1, compute the average-similarity score $\sum_i \frac{1}{L_d}\sum_j \vec q_i \cdot \vec d_j$ for both documents and check Proposition 2.

*Solution.* The scores are 1.28 for A and 1.76 for B. For A, the four dot products are 0.8, 0, 0.96 and 0.8, and the score is $(0.8 + 0)/2 + (0.96 + 0.8)/2 = 0.4 + 0.88 = 1.28$. By Proposition 2 it equals $N_q \bar q \cdot \bar A = 2 \times (0.8 \times 0.4 + 0.4 \times 0.8) = 2 \times 0.64 = 1.28$. For B, with one vector, it is $0.96 + 0.8 = 1.76$, and $2 \times (0.8 \times 0.96 + 0.4 \times 0.28) = 2 \times 0.88 = 1.76$. Both are at most their MaxSim, 1.76, with equality for B, whose single vector makes mean and maximum the same.

**Problem 4 (candidate generation).** In Problem 1, suppose a vector index returns, for $\vec q_1$, only document A's vector $(0, 1)$, and for $\vec q_2$, only A's vector $(0.8, 0.6)$. What lower bound does Proposition 4 give for $S(q, A)$, and when would the bound have been exact?

*Solution.* The bound is 0.96. $\tilde S = \vec q_1 \cdot (0, 1) + \vec q_2 \cdot (0.8, 0.6) = 0 + 0.96 = 0.96 \le 1.76$. The bound is exact only if each query vector's set contains its maximizer: $\vec q_1$'s best in A is $(0.8, 0.6)$, which was not returned for it, so the bound is short by 0.8. This is why the documents found by candidate generation are scored in full before the final ranking.

**Problem 5 (the compression bound).** At 2 bits with seed 0, no compressed vector of abstract 856 lies farther than 0.391 from its original. Query 185 has 32 vectors. How far can the abstract's score for query 185 move, and how far did it move?

*Solution.* By Proposition 5, by at most $32 \times 0.391 \approx 12.5$. The score moved from 27.885 to 27.623, by 0.263, about a fiftieth of the bound. The measurement shows where the slack lies. Each term $\max_j \lvert \vec q_i \cdot (\vec d_j - \tilde{\vec d}_j) \rvert$ equals the largest error's length only if that error points along $\vec q_i$; here, over all 32 × 159 pairs of a query vector and an abstract vector, the cosine between the query vector and the error averages 0.094 in absolute value, and the sum of the 32 terms, the middle expression of Proposition 5, is 3.30, not 12.5. Each of those terms also takes the worst error over all 159 of the abstract's vectors, while a best match moves only with the errors of the vectors that compete for it: the 32 best matches moved by 0.282 in all. Their signs barely cancel (29 of the 32 fell), so the net change is 0.263. The bound is a guarantee, not an estimate: compression cannot reverse the order of two abstracts unless their scores were within the sum of their two bounds.

## The form of the score decides what can be stored, searched and compressed

Late interaction keeps a vector per token on both sides and compares them only at the end: each query vector takes its best match in the document, and the matches are summed. Everything this page proves follows from that form. Because the document's vectors do not depend on the query, they can be computed and stored in advance. Because the score is a sum of maxima, one vector a side reduces it to a bi-encoder, and the mean in place of the maximum reduces it to mean pooling; the maximum is what lets one query word find its own evidence, as *experimental* did in query 185. Because each query vector's term depends only on its own best match, a vector index can find candidates one query vector at a time, as ColBERT does; and because a maximum over fewer vectors can only be lower, the partial scores of those candidates bound the true ones from below, which is how ColBERTv2 ranks them before scoring in full. And because each term is a dot product with a unit query vector, compressing the document's vectors moves the score by at most $N_q$ times the worst reconstruction error. The same form sets the costs: per document, MaxSim's arithmetic exceeds a bi-encoder's by $N_q$ times the ratio of the two indexes' sizes at equal precision, and the index stores a vector per token, which ColBERTv2 cuts to 20 or 36 bytes per vector with centroids and quantized residuals. The form alone does not make a model more effective: on Cranfield, outside its training domain, the pretrained ColBERTv2 could not be told apart from BM25 or from a bi-encoder with one vector per abstract, although replacing its maximum by the mean cost 0.148.

Other pages take the subject further. [[learned-sparse-retrieval|Learned Sparse Retrieval]] keeps the detail that one vector loses in another way: it keeps the vocabulary as the basis and learns a weight for each term, so the comparison stays a dot product and an inverted index can serve it. [[cross-encoder-reranking|Cross-Encoder Re-ranking]] and [[multi-stage-ranking|Multi-Stage Ranking]] place the expensive comparison after a cheap first stage, with the ceiling that stage sets. [[hybrid-retrieval|Hybrid Retrieval]] measures what fusing a lexical and a learned list gains over each.

## References

- Khattab, O., and Zaharia, M. (2020). ColBERT: Efficient and effective passage search via contextualized late interaction over BERT. In *Proceedings of SIGIR 2020*, 39–48. https://doi.org/10.1145/3397271.3401075. Section, table and figure numbers and quotations follow arXiv:2004.12832, version 2.
- Lin, J. (2021). A proposed conceptual framework for a representational approach to information retrieval. *SIGIR Forum*, 55(2), 1–29. https://doi.org/10.1145/3527546.3527552. Section numbers and quotations follow arXiv:2110.01529, version 2.
- Lin, J., and Ma, X. (2021). A few brief notes on DeepImpact, COIL, and a conceptual framework for information retrieval techniques. arXiv:2106.14807, version 1.
- Santhanam, K., Khattab, O., Saad-Falcon, J., Potts, C., and Zaharia, M. (2022). ColBERTv2: Effective and efficient retrieval via lightweight late interaction. In *Proceedings of NAACL 2022*, 3715–3734. https://doi.org/10.18653/v1/2022.naacl-main.272. Section, table and appendix numbers and quotations follow arXiv:2112.01488, version 3.
- Stanford Future Data Systems (2025). *ColBERT* (software), commit `cc4f3dc91c0b45d2d08c251d9d95178285c65f1c`: `colbert/modeling/colbert.py`, `colbert/modeling/tokenization/`, `colbert/indexing/codecs/residual.py`, `colbert/indexing/collection_indexer.py`, `colbert/infra/config/settings.py`. https://github.com/stanford-futuredata/ColBERT
- colbert-ir (n.d.). *colbert-ir/colbertv2.0*. Model card and `artifact.metadata` at revision `c1e84128e85ef755c096a95bdb06b47793b13acf`. https://huggingface.co/colbert-ir/colbertv2.0 (accessed 18 November 2026; rechecked 22 December 2026).
