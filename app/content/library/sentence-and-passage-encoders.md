---
title: Sentence and Passage Encoders
summary: How a transformer's token vectors become one vector for a whole text, and why that vector retrieves well only after the network is trained on pairs of related texts. Query 185 of Cranfield token by token; mean, [CLS] and max pooling, the length of a mean and the padding mask; the bi-encoder against the cross-encoder, counted in encoder passes; three networks as retrievers on Cranfield, where the two not fine-tuned on related pairs score 0.034 and 0.110 in nDCG@10 and give every abstract nearly the same vector; Sentence-BERT's siamese training and objectives; and what one vector does with a long text. Four worked problems.
tags: information retrieval, dense retrieval, embeddings, bi-encoder, pooling, Sentence-BERT, transformers
parent: text-embeddings-and-dense-retrieval
---

Pooling turns a transformer encoder's token vectors into one vector per text, most often their mean over the real tokens, normalized to unit length, which reproduces the pinned MiniLM bi-encoder's output. Whether that vector retrieves depends mostly on training. On Cranfield with mean pooling, the six-block MiniLM scores 0.034 in nDCG@10 before training on pairs of related texts and 0.382 after, level with BM25's 0.368; BERT, whose pretraining never compared two texts' pooled vectors, scores 0.110. The two networks not trained that way give every abstract nearly the same vector, and subtracting the mean vector does not repair them. A bi-encoder embeds each passage once: for 60 queries over 11,264 passages a cross-encoder needs 59.7 times as many passes. Limits: one collection, three checkpoints, one repair tried.

Cranfield query 185 asks for *experimental studies on panel flutter*. A transformer encoder reads it as eight tokens and returns eight vectors, one per token, each a list of 384 numbers. To rank the collection's 1,400 aerodynamics abstracts by cosine, a retrieval system needs one vector for the query and one for each abstract, not eight for the query and a median of 192 for each abstract. The token vectors are combined by a fixed rule called pooling, most often a plain average, and the rule works on any network. Whether the result is any good for retrieval is a separate matter, and on Cranfield it turns on how the network was trained: the same six-block network scores 0.034 in nDCG@10 before it has been trained on pairs of related texts and 0.382 after.

An **encoder** is a function $E$ that maps a text to a vector in $\mathbb{R}^m$, called the text's **embedding**. A **bi-encoder** is a retrieval model that encodes the query and the passage separately, $\vec{q} = E_Q(q)$ and $\vec{p} = E_P(p)$, and scores the pair by a simple function of the two vectors, a dot product or a cosine. The two encoders may be one network, and then we write $E$ for both. The bi-encoder matters because its passage vectors do not depend on the query: they can be computed once, when the collection is indexed, which is what makes a neural first stage affordable over a whole collection.

This page assumes the transformer as [[building-self-attention|Building Self-Attention Step by Step]] and [[assembling-the-transformer-block|Assembling the Transformer Block]] build it, word pieces as [[tokenization|Tokenization]] describes them, and the cosine of [[cosine-similarity|Cosine Similarity]]. It is the site's home of pooling, of the terms encoder, embedding, bi-encoder and cross-encoder as the articles on dense retrieval use them, and of Sentence-BERT's siamese training. It follows Devlin et al. (2019, §3 and §3.1) for BERT, Reimers and Gurevych (2019, §1 and §3 to §6) for Sentence-BERT, and Lin, Nogueira and Yates (2021, §5.4) for the bi-encoder. Every number on Cranfield, on this site's passages and in the worked problems is computed by `tools/experiments/dense/sentence-and-passage-encoders.py` in the site's repository, which is deterministic and fails if a number it checks is missing from the page.

## What a transformer encoder emits for one query

A transformer encoder returns one vector for every token it reads, and each of those vectors depends on the whole text. The library's [[language-models-from-scratch|Language Models from Scratch]] builds a transformer that predicts the next character. Its attention is masked so that each position sees only earlier positions, because at generation time the later ones do not exist. BERT (Devlin et al., 2019, §3) is a stack of the same kind of blocks with that restriction removed: its self-attention is bidirectional, so every position attends to every other position. The blocks are the ones of [[assembling-the-transformer-block|Assembling the Transformer Block]], multi-head attention followed by a feedforward layer, with residual connections and layer normalization.

Three details of the input matter here.

- **Word pieces.** The text is cut into units from a fixed WordPiece vocabulary of 30,000 tokens (Devlin et al., 2019, §3; the configuration files of the three networks used below list 30,522). [[tokenization|Tokenization]] describes the scheme. A common word is one piece; a rare word is several.
- **Two special tokens.** The first token of every input is a classification token, written `[CLS]`, and a separator, `[SEP]`, closes each text (Devlin et al., 2019, §3 and Figure 2).
- **A length limit.** The network has a learned vector for each position up to a fixed maximum, 512 in the configuration files of the three networks used below, and cannot read past it. A model may be set to read fewer.

For a text of $L$ tokens the encoder returns $L$ **token vectors** $\vec{h}_1, \dots, \vec{h}_L$, the outputs of its last block, each in $\mathbb{R}^m$. They are contextual: the vector at a position depends on every token of the text, not only on the token at that position.

The encoder used throughout the articles on dense retrieval is `sentence-transformers/all-MiniLM-L6-v2`, pinned at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. It has six blocks and $m = 384$. The table gives, for each of the eight tokens of query 185, the length of its token vector, its cosine with the mean of the eight, and its cosine with the embedding of abstract 856, *some experimental studies of panel flutter at mach 1.3*, which is judged relevant to the query.

| Position | Token | Length $\lvert \vec{h}_i \rvert$ | Cosine with the mean of the eight | Cosine with the vector of abstract 856 |
|---|---|---|---|---|
| 1 | `[CLS]` | 7.98 | 0.575 | 0.446 |
| 2 | experimental | 4.04 | 0.750 | 0.540 |
| 3 | studies | 3.68 | 0.735 | 0.539 |
| 4 | on | 7.97 | 0.908 | 0.691 |
| 5 | panel | 11.86 | 0.660 | 0.513 |
| 6 | flutter | 12.31 | 0.768 | 0.556 |
| 7 | . | 8.92 | 0.932 | 0.690 |
| 8 | `[SEP]` | 10.51 | 0.927 | 0.703 |

No single token vector stands in well for the query. Each has a cosine between 0.446 and 0.703 with the abstract's vector, while the query's mean-pooled vector, computed by hand in the section on pooling, reaches 0.751. The vectors at the function word *on*, the period and `[SEP]` lie closer to the mean than the vectors at *panel* and *flutter* do. In a contextual encoder the vector at a position is not a vector "of that word": it is whatever the network has written there, and in this network even the punctuation positions hold vectors close to the average of the whole text. A reading the site draws from [[a-mathematical-framework-for-transformer-circuits|A Mathematical Framework for Transformer Circuits]] fits this: that paper describes each block as reading from and adding to a running vector at every position, the residual stream, so the last block's output at a position holds whatever earlier blocks moved there from other positions. Which vector to keep, or how to combine them, is therefore a choice, and it has to be made by a rule.

## Pooling turns token vectors into one vector

**Pooling** is a fixed rule that turns the $L$ token vectors of a text into one vector of the same dimension. Three rules are in use, and Reimers and Gurevych (2019) describe all three (§3) and compare them (§6, Table 6).

- **Mean pooling** averages the token vectors:

$$\vec{e} = \frac{1}{L} \sum_{i=1}^{L} \vec{h}_i .$$

- **[CLS] pooling** takes the vector at the first position, $\vec{e} = \vec{h}_1$. BERT was designed with this use in mind: its authors write that the final vector at `[CLS]` "is used as the aggregate sequence representation for classification tasks" (Devlin et al., 2019, §3).
- **Max pooling** takes, in each of the $m$ coordinates separately, the largest value over the $L$ positions.

Whatever the rule, many retrieval encoders then divide the result by its length, so that the embedding is a unit vector, $\vec{e} / \lvert \vec{e} \rvert$, and a dot product of two embeddings is their cosine. [[similarity-measures-for-embeddings|Similarity Measures for Embeddings]] works out what that normalization keeps and discards. The pinned model is three modules in a row: the transformer, mean pooling, and normalization.

**Query 185 by hand.** The script averages the eight token vectors of the table. The mean vector has length 6.61, and dividing by that length gives the query's embedding. It agrees with the vector the model's own pipeline returns to within $1.6 \times 10^{-8}$ in every coordinate, so nothing else happens between the transformer and the output. The cosine of this embedding with the embedding of abstract 856 is 0.751.

**The length of a mean.** The mean is shorter than its parts: the eight token vectors have a mean length of 8.41, and their average has length 6.61. The shrinkage measures how much the token vectors disagree, and the relation is exact. Expanding the squared length of a sum,

$$\lvert \vec{e} \rvert^2 = \frac{1}{L^2} \sum_{i=1}^{L} \sum_{j=1}^{L} \vec{h}_i \cdot \vec{h}_j ,$$

so the squared length of the mean is the average of all $L^2$ dot products between token vectors, each vector with itself included. The script checks this identity on query 185 to nine decimal places. If the token vectors all pointed the same way, the mean would be as long as their average length; if they were mutually orthogonal and of equal length, it would shrink by a factor of $\sqrt{L}$. For query 185 the mean cosine between two different token vectors is 0.570, between the two extremes. The identity involves the vectors' lengths as well as their directions; worked problem 2 isolates the part due to direction by taking unit vectors, and turns it into a formula.

**The padding mask.** Encoders process texts in batches, and a batch is a rectangular array, so shorter texts are padded with a filler token up to the length of the longest. The network still emits a vector at each padded position, and mean pooling has to leave those out. With a mask $a_i$ that is 1 at real tokens and 0 at padding, the mean that implementations compute is

$$\vec{e} = \frac{\sum_i a_i \vec{h}_i}{\sum_i a_i} .$$

Forgetting the mask makes a text's embedding depend on which other texts share its batch. Worked problem 1 shows the size of the error on a small exact case.

## Bi-encoders store passage vectors; cross-encoders cannot

A transformer can score a query against a passage in two ways, and they differ in what can be computed before the query arrives.

A **cross-encoder** feeds the two texts to the network as one input, the query, a separator, then the passage, and reads a score from the output. Every query token attends to every passage token in every block. This is how BERT handles a pair of sentences, and Reimers and Gurevych (2019, §1) say so in these words: "BERT uses a cross-encoder". Lin, Nogueira and Yates (2021, §5.4) call it "the standard BERT design", and their §3 treats re-ranking with it; [[cross-encoder-reranking|Cross-Encoder Re-ranking]] sets it out as a re-ranker. Its cost is one pass through the network for each query-passage pair, at query time, because the output for a pair cannot be computed before the query is known.

A bi-encoder passes each text through the network alone. The passage vectors do not depend on the query, so they are computed once, when the collection is indexed, and stored. At query time the system encodes the query, one pass, and compares its vector with the stored ones. The names come from Humeau et al. (2020, §1 to §3 and §5), who compared the two designs on dialogue and on a Wikipedia article search task. They count as Bi-encoders all models that "map the input and a candidate label separately into a common feature space" and compare them by a dot product, a cosine or a learned function, and their list begins with the [[vector-space-model|vector space model]] and [[latent-semantic-indexing|latent semantic indexing]]; the "major advantage" they name is the "ability to cache the representations of a large, fixed candidate set" (§2). A term vector of the vector space model is a passage vector computed without the query, so a transformer bi-encoder changes the function that writes the vector and keeps the arrangement. Lin, Nogueira and Yates (2021, §5.4) credit the terms to Humeau et al. and adopt them; they also record that Sentence-BERT applied the bi-encoder design to sentence similarity without explicitly examining retrieval.

The difference in cost is a matter of counting passes. Reimers and Gurevych (2019, §1) give the count that made the case. To find the most similar pair among $n = 10{,}000$ sentences with a cross-encoder, every pair must be scored: $n(n-1)/2 = 49{,}995{,}000$ passes, which they put at about 65 hours on a V100 graphics processor. With a bi-encoder the same task needs 10,000 passes to embed the sentences, about 5 seconds by their account, in line with the 2,042 sentences per second they measured on that processor (§7, Table 7), and then about 0.01 seconds of cosines between stored vectors.

The same count for the two collections used on this page, scoring every text for every query:

| Collection | Queries | Texts | Cross-encoder passes (every pair) | Bi-encoder passes |
|---|---|---|---|---|
| Cranfield | 225 | 1,400 abstracts | 315,000 | 1,625 |
| This site | 60 | 11,264 passages | 675,840 | 11,324 |

For the site, scoring every passage against every query with a cross-encoder would take 59.7 times as many passes as embedding everything once. The ratio grows with every further query, since each new query costs the cross-encoder another 11,264 passes and the bi-encoder one. For that reason a cross-encoder is used to [[cross-encoder-reranking|re-rank a short list]] that something cheaper has retrieved, and a neural first stage is a bi-encoder.

What the bi-encoder gives up is the interaction. Its passage vector must be written without knowing what will be asked, and its score is a function of two vectors and nothing else. [[late-interaction-and-colbert|Late Interaction and ColBERT]] keeps a vector for every token and lets each query token find its best match in the passage; its Proposition 2 shows that replacing that best match by an average ranks passages exactly as the dot product of the two texts' mean vectors, before normalization, does. Mean pooling is thus the point where token-level matching is averaged away. [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] is about what that costs.

The pinned model uses one network for both sides, $E_Q = E_P = E$. Its score is then symmetric, $s(q, p) = s(p, q)$: it cannot tell a question from its answer by role, only by content. The retriever of [[dense-passage-retrieval|Dense Passage Retrieval]] uses two separately trained networks.

## Pooled vectors from networks not trained on related pairs retrieve poorly

Pooling defines a vector for any text from any encoder, so the question is whether those vectors are any use for retrieval. The experiment answers it for three networks, of which one is **pair-trained**: fine-tuned on pairs of related texts with a loss computed from their pooled vectors.

- **Pair-trained MiniLM**: the pinned model. Its model card says it was made from the checkpoint below by fine-tuning with a contrastive objective, for 100,000 steps with a batch of 1,024, on pairs of related texts sampled by weight from datasets that hold 1,170,060,424 training tuples in all, with texts cut at 128 tokens. Its training script mean-pools and normalizes before comparing (`train_script.py`). [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]] derives that kind of objective.
- **MiniLM checkpoint**: `nreimers/MiniLM-L6-H384-uncased` at revision `3276f0fac9d818781d7a1327b3ff818fc4e643c0`, the checkpoint the pinned model's card names as its starting point. It has the same six blocks and 384 dimensions; its own card describes it as the 12-block MiniLM with every second block kept. MiniLM was made by distillation: a small network was trained to reproduce the attention distributions, and the relations between the value vectors, in the self-attention of a large pretrained transformer's last block (Wang et al., 2020, §3). That objective matches the teacher inside each input and has no term that compares the vectors of two texts.
- **BERT**: `google-bert/bert-base-uncased` at revision `86b5e0934494bd15c9632b12f734a8a67f723594`, the original 12-block, 768-dimensional model, pretrained on masked-word prediction and next-sentence prediction (Devlin et al., 2019, §3.1) and nothing else.

Each network embeds the 1,400 Cranfield abstracts and the 225 queries, cut at 256 word pieces, under each pooling rule, and the abstracts are ranked by cosine. A fourth rule is included as a control: the mean of the network's input vectors, the output of its embedding layer before any attention block has run. Each input vector is the sum of a vector for the word piece, one for its position and one for its segment, layer-normalized, so it depends on nothing else in the text; their mean is close to a bag of static word-piece vectors. BM25 on the same collection, from [[comparing-ranking-models|Comparing Ranking Models]], scores 0.368 in nDCG@10 and 0.737 in recall@100.

| Network | Pooling | nDCG@10 | Recall@100 |
|---|---|---|---|
| Pair-trained MiniLM | mean | 0.382 | 0.772 |
| Pair-trained MiniLM | [CLS] | 0.316 | 0.695 |
| Pair-trained MiniLM | max | 0.286 | 0.658 |
| Pair-trained MiniLM | input vectors, mean | 0.115 | 0.383 |
| MiniLM checkpoint | mean | 0.034 | 0.168 |
| MiniLM checkpoint | [CLS] | 0.017 | 0.088 |
| MiniLM checkpoint | max | 0.031 | 0.126 |
| MiniLM checkpoint | input vectors, mean | 0.053 | 0.267 |
| BERT | mean | 0.110 | 0.409 |
| BERT | [CLS] | 0.015 | 0.114 |
| BERT | max | 0.093 | 0.353 |
| BERT | input vectors, mean | 0.117 | 0.369 |

**On Cranfield, training decides most of the score.** With mean pooling the pair-trained network scores 0.382, a little above BM25. The same architecture before pair training scores 0.034. Over the 225 queries the mean difference is 0.348 ($t = 19.7$ on 224 degrees of freedom), and the pair-trained network is ahead on 193 queries and behind on 3. BERT, with twice the blocks and twice the dimensions, scores 0.110 under mean pooling, 0.258 below BM25 ($t = 15.6$). All three of the pair-trained network's output-vector rows score above every row of the other two networks, in nDCG@10 and in recall@100.

**On Cranfield, the [CLS] vectors of the two networks not pair-trained score lowest.** It scores 0.017 for the MiniLM checkpoint and 0.015 for BERT, the two lowest values in the table, in recall@100 as well as in nDCG@10.

**On Cranfield, under mean pooling, the attention blocks of the two other networks added nothing a cosine could detect.** For the MiniLM checkpoint the mean of the input vectors, which involves no attention at all, does better than the mean of the output vectors: 0.053 against 0.034 ($t = 3.44$). For BERT the two cannot be told apart: 0.117 against 0.110 ($t = 0.67$, $p = 0.50$). For the pair-trained network the order is reversed, 0.115 against 0.382, and there the blocks are doing the work.

### Vectors from networks not pair-trained crowd into a narrow cone

The two networks that were not pair-trained give every text nearly the same vector, and what does differ between texts is barely arranged by subject. The script measures this directly. It computes the cosine between every two of the 1,400 abstracts, 979,300 pairs, and averages. It also averages the cosine between a query and each abstract judged relevant to it (1,612 pairs) and between a query and every other abstract. The last column of the table is the quantity that matters for ranking: the difference between a query's mean cosine with its relevant abstracts and with the others, in units of the spread of the others.

| Network, pooling | Mean cosine of two abstracts | Query and relevant abstract | Query and other abstract | Standard deviation of the last | Gap in standard deviations |
|---|---|---|---|---|---|
| Pair-trained, mean | 0.288 | 0.485 | 0.217 | 0.127 | 2.12 |
| Pair-trained, [CLS] | 0.768 | 0.806 | 0.699 | 0.061 | 1.77 |
| MiniLM checkpoint, mean | 0.948 | 0.835 | 0.832 | 0.054 | 0.05 |
| MiniLM checkpoint, [CLS] | 0.998 | 0.994 | 0.994 | 0.002 | −0.05 |
| BERT, mean | 0.881 | 0.788 | 0.757 | 0.065 | 0.46 |
| BERT, [CLS] | 0.809 | 0.651 | 0.641 | 0.092 | 0.11 |

Two abstracts' mean-pooled vectors from the MiniLM checkpoint have a cosine of 0.948 on average. For its [CLS] vectors the average is 0.998, and the least similar pair in the whole collection has a cosine of 0.970. BERT's mean-pooled vectors average 0.881. The vectors occupy a narrow cone. For the pair-trained model with mean pooling a relevant abstract sits 2.12 standard deviations above the rest; for the MiniLM checkpoint it sits 0.05 above, and for BERT 0.46 above. For these two networks, relevance on Cranfield is nearly invisible to the cosine.

{{figure: cosine-separation.svg | Cosines between Cranfield queries and abstracts under mean pooling, for abstracts judged relevant to the query (solid) and all others (dashed), each curve a density. Notice where the curves sit and how far apart they are. In the panel for the MiniLM checkpoint, which is not pair-trained, both curves crowd near 0.83 and nearly coincide. In the panel for the pinned, pair-trained model, the cosines spread over a much wider range and the relevant abstracts move right of the rest.}}

**Example (a high cosine means little by itself).** It is tempting to read a cosine of 0.99 as "nearly the same meaning". Under the MiniLM checkpoint's [CLS] pooling, a query and an abstract have a cosine of 0.994 on average whether the abstract is relevant or not, and the cosines with the other abstracts have a standard deviation of 0.002. A cosine is informative only against the spread of cosines the same encoder gives texts that do not match. Under the pair-trained model's mean pooling, 0.751 for query 185 and abstract 856 is a strong match, because a query and an abstract not judged relevant to it average 0.217, with a standard deviation of 0.127.

Crowding of BERT's token vectors is documented. Ethayarajh (2019, §1 and §4.1) measured the cosines between contextual token vectors of BERT, ELMo and GPT-2 and found that they are "not isotropic" in any layer of the contextualizing model: they occupy a narrow cone, so that the average cosine between randomly sampled words is above zero, and in GPT-2's last layer an "almost perfect cosine similarity" on average. Li et al. (2020, §1) hypothesized that sentence vectors averaged from BERT's token vectors inherit the problem, and reported that mapping the vectors to a smooth, isotropic Gaussian distribution with a normalizing flow, trained without labels, raised their scores on sentence-similarity tasks (§3.2, §4.1).

The simplest repair to try is centering: subtracting the collection's mean vector from every vector before taking cosines, which removes the shared direction ([[similarity-measures-for-embeddings|Similarity Measures for Embeddings]] defines it and reports the published case for it on word vectors). The script subtracts the mean of the abstracts' pooled vectors, before they are normalized, from the abstracts and the queries alike. For the MiniLM checkpoint with mean pooling, nDCG@10 goes from 0.034 to 0.033, a change within noise ($t = -0.56$ on the 225 paired differences); for BERT it goes from 0.110 to 0.109 ($t = -0.27$); for the pair-trained model, from 0.382 to 0.375. Subtracting instead the mean of the normalized vectors gives the pair-trained model a different score, 0.364, reported in [[evaluating-embedding-models|Evaluating Embedding Models]]; the two operations center different vectors. On Cranfield, then, removing the shared direction leaves vectors that still do not order abstracts by relevance. Only this one repair was tried; stronger transformations of the vectors, such as the flow of Li et al., were not.

### What pretraining asks of a pooled vector

The pretraining objectives behind the two networks that are not pair-trained give a reason to expect the failure, though no experiment here isolates it. Masked-word prediction rewards token vectors from which a hidden word can be predicted. Next-sentence prediction trains BERT's [CLS] vector to say whether the second of two sentences packed into one input followed the first (Devlin et al., 2019, §3.1), a judgment made by reading both texts together, as a cross-encoder does. The authors say of that vector: "The vector C is not a meaningful sentence representation without fine-tuning, since it was trained with NSP" (§3.1, footnote 6). Neither objective, and nothing in MiniLM's distillation, rewards two texts on one subject for having nearby pooled vectors. The site reads the crowding and the low scores as the result of that absence; it has not been tested here.

Reimers and Gurevych (2019, §4.1, Table 1) measured the same failure on sentence similarity, without training on any STS data. They scored sentence pairs by the cosine of their vectors and reported Spearman's rank correlation with human similarity judgments, times 100, averaged over seven test sets. Averaged GloVe word vectors, which involve no transformer at all, scored 61.32. BERT's averaged token vectors scored 54.81 and its [CLS] vector 29.19. They conclude that this common practice "yields rather bad sentence embeddings, often worse than averaging GloVe embeddings" (§1). The control rows of the Cranfield table agree in kind: a mean of input vectors does better than the mean of the contextual output vectors for the MiniLM checkpoint, and no worse for BERT.

The vectors do carry information that a fitted classifier can use. On SentEval, where a logistic regression classifier is fitted to the sentence vectors for each task, averaged BERT vectors scored 84.94 and the [CLS] vector 84.66 on average, above averaged GloVe at 81.52 (Reimers and Gurevych, 2019, §5, Table 5). The authors explain the reversal by the setup: "Cosine-similarity treats all dimensions equally", while the classifier lets some dimensions count more than others. They conclude that these vectors are "infeasible to be used with cosine-similarity or with Manhatten / Euclidean distance" (§5). The site reads this together with Table 1: a cosine needs vectors arranged for it, and training on pairs is what arranged them for SBERT-NLI (74.89 against 54.81).

## Siamese training puts related texts near each other: Sentence-BERT

If a pretrained network does not put related texts near each other, it has to be trained to. Sentence-BERT (Reimers and Gurevych, 2019) trained BERT this way for sentence similarity, and the pinned model keeps its design. Take a pair of texts with a known relation, pass each through the *same* network, pool each, compute a loss from the two pooled vectors and the label, and update the network's weights to reduce it. Because the loss is a function of the pooled vectors, the gradient pushes on exactly the quantity that will later be compared. An arrangement in which two inputs pass through two copies of one network with shared weights is called a **siamese** network.

**The gradient with shared weights.** Let the network have weights $\theta$, let the two texts be $a$ and $b$, and let $\vec{u} = E_\theta(a)$ and $\vec{v} = E_\theta(b)$. The loss $\mathcal{L}(\vec{u}, \vec{v})$ depends on $\theta$ through both vectors. By the chain rule, for each weight $\theta_k$,

$$\frac{\partial \mathcal{L}}{\partial \theta_k} = \frac{\partial \mathcal{L}}{\partial \vec{u}} \cdot \frac{\partial \vec{u}}{\partial \theta_k} + \frac{\partial \mathcal{L}}{\partial \vec{v}} \cdot \frac{\partial \vec{v}}{\partial \theta_k} .$$

So the update is the sum of two contributions, one from each pass. There are not two networks to keep in step. There is one, and it receives the gradient from both of its uses.

Reimers and Gurevych (2019, §3) trained with three objectives, chosen by the kind of label available. Write $\vec{u}$ and $\vec{v}$ for the pooled vectors of a pair, of dimension $n$ in their notation.

- **Classification.** For pairs labeled with one of $k$ classes, the two vectors and their element-wise absolute difference are concatenated and passed to a softmax classifier, $o = \mathrm{softmax}(W_t(\vec{u}, \vec{v}, \lvert \vec{u} - \vec{v} \rvert))$ with a trainable matrix $W_t \in \mathbb{R}^{3n \times k}$, trained with cross-entropy.
- **Regression.** For pairs labeled with a similarity score, the cosine of $\vec{u}$ and $\vec{v}$ is trained to match the score with a mean squared error loss.
- **Triplet.** For an anchor text $a$, a positive text $p$ and a negative text $n$, with vectors $\vec{s}_a$, $\vec{s}_p$, $\vec{s}_n$, the loss is $\max(\lVert \vec{s}_a - \vec{s}_p \rVert - \lVert \vec{s}_a - \vec{s}_n \rVert + \epsilon, 0)$, where $\epsilon$ is a margin. It is zero once the positive is closer to the anchor than the negative by the margin; they used Euclidean distance and a margin of 1. Worked problem 4 computes one.

Their main model was trained with the classification objective on natural language inference data: the SNLI collection, 570,000 sentence pairs labeled contradiction, entailment or neutral, and MultiNLI, 430,000 pairs. Training ran for one epoch with a batch size of 16 and the Adam optimizer at a learning rate of $2 \times 10^{-5}$, with mean pooling as the default (their §3.1). The classifier $W_t$ is discarded afterward. Only the encoder is kept, and its vectors are compared by cosine.

On the seven sentence-similarity sets where averaged BERT vectors scored 54.81, this model, SBERT-NLI-base, scored 74.89 (their Table 1). The network and the pooling rule are the same in both rows. Only the training differs.

Their ablation (§6, Table 6, on the development set of the STS benchmark, each configuration trained from 10 random seeds and averaged) shows that the pooling rule matters according to the objective. With the classification objective it mattered little: mean 80.78, max 79.07, [CLS] 79.80. With the regression objective it mattered a great deal: mean 87.44, [CLS] 86.62, max 69.92. The element-wise difference $\lvert \vec{u} - \vec{v} \rvert$ was the most important input to the classifier: with $(\vec{u}, \vec{v})$ alone the score was 66.04, and with the difference added, 80.78. The authors' explanation is that the element-wise difference "measures the distance between the dimensions of the two sentence embeddings, ensuring that similar pairs are closer and dissimilar pairs are further apart". The site adds a reading of its own: a classifier that sees only the two vectors side by side can be satisfied without the vectors being near each other, so the difference term is what ties the training to the comparison made afterward.

Sentence-BERT was trained and tested on sentence similarity, not on retrieval. The pinned model keeps its design, one shared network with mean pooling, and changes the objective to a contrastive one over many pairs at once. On Cranfield the pair-trained model, which was trained through mean pooling, also ranks best under it: its mean-pooled vectors beat its own [CLS] vectors by 0.065 in nDCG@10 ($t = 5.58$). One model cannot show that the training is the cause; a checkpoint trained through [CLS] pooling would test it.

## What one vector does with a long text

One vector per text has two consequences for long texts: the encoder's length limit drops the end, and mean pooling gives every token an equal share of what remains.

**Truncation.** The pinned model reads at most 256 word pieces, counting `[CLS]` and `[SEP]`, and silently drops the rest; its card says that it was trained on texts cut at 128 tokens and that it "is intended to be used as a sentence and short paragraph encoder". Cranfield queries are short, with a median of 22 word pieces and a maximum of 59. Abstracts have a median of 192, but 413 of the 1,400 are longer than 256 and the longest has 807. For those abstracts the embedding describes the opening and nothing else. [[dense-passage-retrieval|Dense Passage Retrieval]] measures what raising the limit to 512 does.

**Averaging over subjects.** To see what the vector of a mixed text looks like, the script takes the 266 Cranfield abstracts of 40 to 120 word pieces, pairs the first half of that list with the second half into 133 two-abstract texts joined end to end, and embeds each joined text; at that length none is cut. The pairs were not chosen for being related, and the two abstracts of a pair have a mean cosine of 0.223. Three cosines are averaged over the 133:

- the joined text against the normalized sum of its two abstracts' own vectors: 0.952;
- the joined text against its first abstract, 0.755, and against its second, 0.732;
- the two abstracts against each other: 0.223.

The embedding of the joined text is close to the average of its parts. It is not equal to it, since the network is not linear and each half is read in the presence of the other, but a cosine of 0.952 says the average describes it well. A vector that averages two directions is near neither. Among the joined texts there are 276 cases of a query with a relevant abstract in the pair. The query's cosine with the relevant abstract alone averages 0.501, and its cosine with the joined text averages 0.421; the cosine fell in 235 of the 276 cases. In these cases a text about two subjects was a weaker match for a query about either one than the relevant half alone.

Dense retrieval therefore embeds passages, not whole documents. The experiments on this site's pages use 11,264 passages of the pages at a fixed snapshot, cut as the site's warehouse cuts them: at the pages' second- and third-level headings, then into runs of whole Markdown blocks of about 150 to 400 words. As of December 2026, the site's own search does the same with the pinned model: its dense half compares the query with passage vectors made by masked mean pooling and normalization at 256 word pieces, and scores a page by its best passage's cosine with the query (`app/dense.py`; [[how-this-search-works|How This Search Works]] describes its fusion with BM25F). The cost of going the other way, many short passages each stripped of its context, is taken up in [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]].

## What is proved here, what is cited, and what the experiment shows

**Proved or derived on the page.** The identity for the squared length of a mean vector and the formula for equal cosines in worked problem 2; the gradient of a loss through two uses of shared weights; the pass counts for the two designs.

**Cited.** The architecture and pretraining of BERT (Devlin et al., 2019) and the distillation that made MiniLM (Wang et al., 2020); Sentence-BERT's objectives, training settings and every score quoted from its Tables 1, 5 and 6, and its figures of 65 hours, 5 seconds and 0.01 seconds: the 5 seconds agrees with the encoding speed it measured on a V100 GPU (2,042 sentences per second, §7, Table 7), while the 65 hours and the 0.01 seconds come with no stated measurement; the anisotropy findings of Ethayarajh (2019) and the results of Li et al. (2020); the terms bi-encoder and cross-encoder (Humeau et al., 2020, as Lin, Nogueira and Yates, 2021, record). The description of how the pinned model was trained is from its model card and training script.

**Measured by the experiment, on Cranfield, with these three checkpoints.** That pooled vectors from the two networks not pair-trained retrieve far worse than BM25, and the MiniLM checkpoint's almost nothing; that the network trained on pairs scores slightly above BM25 in nDCG@10, a difference that [[dense-passage-retrieval|Dense Passage Retrieval]] tests and cannot detect ($p = 0.31$); that the vectors of those two networks are crowded into a narrow cone; that subtracting the mean vector does not repair them; that the vector of two joined abstracts is close to the normalized sum of their vectors. None of these is a general law. A different pretrained network, pooling over a different layer, or a different collection could give different numbers, and the Sentence-BERT results quoted above are for sentence similarity, a different task from the one measured here.

## Terms used on this page

- **Encoder, embedding:** a function that maps a text to a vector in $\mathbb{R}^m$; the vector it returns.
- **Token vector:** the output of an encoder's last block at one position of the text.
- **Pooling:** a fixed rule that turns a text's token vectors into one vector: the mean, the vector at `[CLS]`, or the coordinate-wise maximum.
- **Padding mask:** the indicator that is 1 at a text's real tokens and 0 at filler tokens added to make a batch rectangular.
- **Bi-encoder:** a retrieval model that encodes query and passage separately and scores them by a function of the two vectors.
- **Cross-encoder:** a model that reads query and passage as one input and returns a score for the pair.
- **Siamese network:** two inputs passed through the same network, with shared weights, and a loss computed from both outputs.
- **Pair-trained:** fine-tuned on pairs of related texts with a loss on their pooled vectors.
- **Centering:** subtracting the collection's mean vector from every vector.

## Worked problems

These problems are the site's own, posed on small exact cases and on the collections of this page. The script recomputes each number under "Worked problems".

**Problem 1 (masked mean pooling).** A batch holds two texts. Text A has three tokens with token vectors $(1, 2)$, $(3, 0)$, $(2, 4)$. Text B has two tokens with vectors $(4, 0)$, $(0, 2)$ and is padded to length three; at the padded position the network emits $(5, 5)$. Compute the cosine of the two texts' mean-pooled vectors with the padding mask and without it.

*Solution.* The cosine is 0.949 with the mask and 0.992 without it. With the mask, text A's vector is $\frac{1}{3}\big((1,2) + (3,0) + (2,4)\big) = (2, 2)$ and text B's is $\frac{1}{2}\big((4,0) + (0,2)\big) = (2, 1)$. Their cosine is

$$\frac{2 \cdot 2 + 2 \cdot 1}{\sqrt{8}\,\sqrt{5}} = \frac{6}{\sqrt{40}} = \frac{3}{\sqrt{10}} = 0.949 .$$

Without the mask, text B's three positions are averaged: $\frac{1}{3}\big((4,0) + (0,2) + (5,5)\big) = (3, \tfrac{7}{3})$. Its cosine with $(2, 2)$ is

$$\frac{6 + \tfrac{14}{3}}{\sqrt{8}\,\sqrt{9 + \tfrac{49}{9}}} = \frac{\tfrac{32}{3}}{\sqrt{8}\,\tfrac{\sqrt{130}}{3}} = \frac{32}{\sqrt{1040}} = \frac{8}{\sqrt{65}} = 0.992 .$$

The unmasked value is wrong, and it is wrong in a way that depends on the batch: had text B been batched with a two-token text, there would have been no padding and its vector would have been $(2, 1)$. The same text must get the same embedding whatever it is batched with. Only the masked mean guarantees that, provided the network's attention also ignores the padded positions, as the attention mask passed with the batch makes it do.

**Problem 2 (the length of a mean).** Suppose the $L$ token vectors of a text are unit vectors and every two different ones have the same cosine $c$. Find the length of their mean, and evaluate it for $L = 8$ and $L = 256$ with $c = 0.6$ and with $c = 0$.

*Solution.* The length is $\sqrt{1/L + (1 - 1/L)\,c}$. By the identity of the section on pooling, $\lvert \vec{e} \rvert^2$ is the average of the $L^2$ dot products $\vec{h}_i \cdot \vec{h}_j$. Of these, $L$ are a vector with itself and equal 1, and the other $L^2 - L$ equal $c$. So

$$\lvert \vec{e} \rvert^2 = \frac{L + (L^2 - L)\,c}{L^2} = \frac{1}{L} + \Big(1 - \frac{1}{L}\Big) c, \qquad \lvert \vec{e} \rvert = \sqrt{\frac{1}{L} + \Big(1 - \frac{1}{L}\Big) c} .$$

For $c = 0.6$ this is $\sqrt{0.125 + 0.875 \times 0.6} = \sqrt{0.65} = 0.806$ at $L = 8$ and 0.776 at $L = 256$. For $c = 0$ it is $1/\sqrt{8} = 0.354$ at $L = 8$ and $1/\sqrt{256} = 0.063$ at $L = 256$. As $L$ grows the length tends to $\sqrt{c}$: for long texts the mean's length is set by how much the token vectors agree, and with no agreement at all the mean shrinks toward the zero vector. Normalizing the embedding afterward hides its length, which is one of the things [[similarity-measures-for-embeddings|normalization discards]].

**Problem 3 (the cost of a cross-encoder).** A collection has 11,264 passages. How many encoder passes does it take to score every passage for 60 queries with a cross-encoder, and with a bi-encoder whose passage vectors are not yet computed? How many does each further query cost?

*Solution.* The cross-encoder needs one pass per pair, $60 \times 11{,}264 = 675{,}840$. The bi-encoder needs one pass per text, $11{,}264 + 60 = 11{,}324$, a ratio of 59.7. Each further query costs the cross-encoder 11,264 passes and the bi-encoder one pass, followed by 11,264 dot products of 384 numbers each. The passes are not equally expensive: a cross-encoder pass reads the query and passage together and is somewhat longer than a passage alone. But a dot product of 384 numbers costs 384 multiplications, where a pass through a six-block transformer costs many millions, so the comparison step is negligible beside either. For Reimers and Gurevych's 10,000 sentences the same reasoning gives 49,995,000 pair passes against 10,000, a ratio of 4,999.5.

**Problem 4 (a triplet loss).** With anchor $\vec{s}_a = (1, 0)$, positive $\vec{s}_p = (0.6, 0.8)$, negative $\vec{s}_n = (0, 1)$, Euclidean distance and margin $\epsilon = 1$, compute the triplet loss. What is the loss if the margin is 0.5?

*Solution.* The loss is 0.480 with margin 1 and 0 with margin 0.5. The distances are $\lVert \vec{s}_a - \vec{s}_p \rVert = \sqrt{0.4^2 + 0.8^2} = \sqrt{0.8} = 0.894$ and $\lVert \vec{s}_a - \vec{s}_n \rVert = \sqrt{2} = 1.414$, so the positive is closer, by 0.520. With $\epsilon = 1$ the loss is $\max(0.894 - 1.414 + 1, 0) = 0.480$: the positive is closer but not by the full margin, so the network is still pushed. With $\epsilon = 0.5$ the loss is $\max(0.894 - 1.414 + 0.5, 0) = 0$, since the gap of 0.520 already exceeds the margin, and this triplet contributes no gradient at all. A triplet loss stops teaching as soon as the triplet is satisfied. The loss derived in [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]] never reaches exactly zero, but its gradient also shrinks as negatives become easy, which is the starting point of [[hard-negatives-and-distillation|Hard Negatives and Distillation]].

## A pooled vector serves the comparison it was trained for

Pooling makes one vector from any network's token vectors, and its arithmetic is exact: the mean of query 185's eight token vectors, normalized, is the pinned model's output. How well that vector retrieves depends on what the network was trained to do with it. On Cranfield, pair training took one network's nDCG@10 from 0.034 to 0.382, more than switching among mean, [CLS] and max pooling changed it for any of the three networks. The two networks that were not pair-trained gave abstracts nearly identical vectors, under mean pooling their output vectors retrieved no better than the mean of their input vectors, and centering did not help. Sentence-BERT's numbers make the same contrast on sentence similarity, and on SentEval, where a classifier is fitted to the vectors, BERT's averaged vectors scored above averaged GloVe (84.94 against 81.52), which its authors explain by the cosine treating all dimensions equally. A pooled vector serves a cosine only as well as its training prepared it for that comparison, and for the pair-trained model the pooling rule that ranked best on Cranfield was the one it had been trained through. The evidence is one collection of 1,400 aerodynamics abstracts, three checkpoints and one attempted repair, with Sentence-BERT's results on sentence similarity beside it.

Other pages take the subject further. [[contrastive-training-for-retrieval|Contrastive Training for Retrieval]] derives the loss that trains a bi-encoder to tell one relevant passage from many others, with its gradient worked by hand and the role of batch size and temperature. [[dense-passage-retrieval|Dense Passage Retrieval]] sets out a retriever with two separately trained encoders and tests the pinned model against BM25 and BM25F. [[hard-negatives-and-distillation|Hard Negatives and Distillation]] shows why easy negatives stop teaching and how a cross-encoder's scores are distilled into a bi-encoder. [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] bounds what one vector per passage can hold, and [[late-interaction-and-colbert|Late Interaction and ColBERT]] keeps a vector for every token.

## References

- Devlin, J., Chang, M.-W., Lee, K., and Toutanova, K. (2019). BERT: Pre-training of deep bidirectional transformers for language understanding. In *Proceedings of NAACL-HLT 2019*, Volume 1, 4171–4186.
- Ethayarajh, K. (2019). How contextual are contextualized word representations? Comparing the geometry of BERT, ELMo, and GPT-2 embeddings. In *Proceedings of EMNLP-IJCNLP 2019*, 55–65.
- Humeau, S., Shuster, K., Lachaux, M.-A., and Weston, J. (2020). Poly-encoders: Architectures and pre-training strategies for fast and accurate multi-sentence scoring. In *International Conference on Learning Representations (ICLR 2020)*. arXiv:1905.01969; section numbers follow version 4 of the arXiv paper.
- Li, B., Zhou, H., He, J., Wang, M., Yang, Y., and Li, L. (2020). On the sentence embeddings from pre-trained language models. In *Proceedings of EMNLP 2020*, 9119–9130.
- Lin, J., Nogueira, R., and Yates, A. (2021). *Pretrained Transformers for Text Ranking: BERT and Beyond*. Synthesis Lectures on Human Language Technologies, 14(4). Morgan & Claypool (reissued by Springer, 2022). Preprint: arXiv:2010.06467; section numbers here follow version 3 of the preprint.
- Reimers, N. (n.d.). *nreimers/MiniLM-L6-H384-uncased*. Model card at revision `3276f0fac9d818781d7a1327b3ff818fc4e643c0`. https://huggingface.co/nreimers/MiniLM-L6-H384-uncased (accessed 21 December 2026).
- Reimers, N., and Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using siamese BERT-networks. In *Proceedings of EMNLP-IJCNLP 2019*, 3982–3992.
- sentence-transformers (n.d.). *sentence-transformers/all-MiniLM-L6-v2*. Model card and `train_script.py` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2 (accessed 21 December 2026).
- Wang, W., Wei, F., Dong, L., Bao, H., Yang, N., and Zhou, M. (2020). MiniLM: Deep self-attention distillation for task-agnostic compression of pre-trained transformers. In *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*, 5776–5788. arXiv:2002.10957; section numbers follow version 2 of the arXiv paper.
