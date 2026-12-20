---
title: Strengths and Limits of the Vector Space Model
summary: What the vector space model's one axis per term buys, where its assumptions fail, and what was tried. One axis per term makes related words unrelated and merges a word's senses, shown on the running example's auto-insurance page and on term vectors read from its count matrix. The model's missing account of relevance, and what probabilistic retrieval and formal constraints supply. The attempts to relate terms, from SMART's thesaurus classes to the generalized vector space model and latent semantic indexing. Rocchio relevance feedback worked on a jaguar query and on the running example, compared with the optimal query, and when feedback fails. The model's descendants, and three worked problems.
tags: information retrieval, vector space model, relevance feedback, Rocchio
parent: vector-space-model
---

The vector space model gives each term its own axis, at right angles to all others, so it credits no relation between words. On the running example the auto-insurance page earns nothing for its three uses of *auto* against the query `best car insurance`, though the documents' own counts give *car* and *auto* a cosine of 0.267. The model has no account of why similarity predicts relevance, so its weights were set by experiment. Rocchio feedback from two relevant judgments and one nonrelevant learns *auto* and widens the cosine gap between the weaker relevant page and the rejected review from 0.091 to 0.323. Limits: feedback learns a missing word only from a relevant document already retrieved through other words, and it works less well when relevant documents form several groups.

A searcher types `best car insurance`, and one of the four short documents in the collection is exactly what they want: an auto-insurance page that says *auto* three times, *insurance* twice and *best* once. It never says *car*. Under TF-IDF weights and cosine similarity its score is 0.516, below a car-insurance headline at 0.686 and only a little above a car review at 0.425 that the searcher does not want. Of everything the page says, only *best* and *insurance* count. Its three uses of *auto* count for nothing, because *auto* and *car* are different words.

That outcome is not a fault of the weights. It follows from the **independence assumption** of the vector space model: each term is a separate dimension, at right angles to every other, so the model treats any two different words as unrelated. Two consequences follow. A document that names the searcher's subject in other words gets no credit for them (**vocabulary mismatch**), and a word with two meanings puts both on one axis (**polysemy**). The remedies for them on this page either move the query toward the words relevant documents use or replace the word axes with something that relates them.

This page assumes [[tf-idf|TF-IDF Weighting]], the home of the four-document running example, and [[cosine-similarity|Cosine Similarity]], whose normalized weights it uses. It is the home of the vector space model's independence assumption, its consequences and the attempts to repair it. [[relevance-feedback|Relevance Feedback]] is the home of feedback methods in general; this page applies Rocchio's update to the running example. It follows Manning, Raghavan and Schütze (2008, §6.3, §9.1, §9.3, §11.3 to §11.4, §14.2 and §18.4), Salton, Wong and Yang (1975) and Deerwester and colleagues (1990). The running-example numbers are computed by `tools/experiments/vsm/running_example.py` in the site repository, and the figure by `tools/figures/vector-space-model-limits.py`.

## What one axis per term buys

The vector space model's strengths all follow from one choice: a text is a point in a space with one axis per term, and a query is a point in the same space. Manning, Raghavan and Schütze (2008, §18.4) list its advantages as the uniform treatment of queries and documents as vectors, a score computed by cosine similarity, the freedom to weight terms differently, and its extension beyond retrieval to clustering and classification. Each comes with its mechanism.

A score is a sum over shared terms, so it is graded. A document that matches two of three query terms still receives a score, ranked below one that matches all three. The [[boolean-model|Boolean model]] instead returns a set, with nothing between a match and a miss.

The weights are a separate, replaceable part of the model, so they can be tested against each other. Salton and Buckley (1988, abstract) report that some twenty years of experiments found appropriately weighted single terms to retrieve better than more elaborate text representations, and that the result depends "crucially" on the choice of weighting. [[tf-idf-variants|Variants of TF-IDF Weighting]] gives the schemes and the tests. One of those tests, pivoted length normalization, raised SMART's average precision on TREC queries by more than a tenth over cosine normalization (Singhal, Buckley and Mitra, 1996, Tables 1 and 2; the figures are on that page).

A score needs only the postings of the query's terms, since a term the query lacks contributes zero to every dot product. [[computing-vector-scores|Computing Vector Scores]] accumulates the scores from the [[inverted-index|inverted index]].

Queries and documents are the same kind of object, so the same measure compares two documents. That supports [[document-similarity|finding similar documents]], [[text-clustering|text clustering]] and [[vector-space-classification|vector space classification]].

The same choice that buys these strengths decides what the model cannot see. A score can only reward a relation that the axes encode, and word axes encode no relation between words.

## Orthogonal term axes and vocabulary mismatch

The vector space model makes every pair of distinct terms orthogonal. Geometrically, that says terms are unrelated: *car* is no closer to *automobile* than to *banana*. A query about cars has a cosine of zero with a document that says only *automobile*. Manning, Raghavan and Schütze (2008, §18.4) give the same example: because *car* and *automobile* each get a separate dimension, the computed similarity of a query *car* with a document containing both words "underestimates the true similarity that a user would perceive". This is the [[what-is-information-retrieval|vocabulary mismatch problem]] in geometric form.

The running example has the problem built in. Under TF-IDF weights normalized to unit length, the query `best car insurance` has weights 0.358 on *best* and *car* and 0.862 on *insurance*. The auto-insurance page $d_3$ has weight 0.827 on *auto*, 0.114 on *best* and 0.551 on *insurance*. Its cosine with the query, 0.516, is the sum of products over the shared terms *best* and *insurance* (the normalized table is in [[cosine-similarity|Cosine Similarity]]). The *auto* weight multiplies a query weight of zero. Worse, it is the largest part of $d_3$'s length before normalization, so it shrinks the other two weights when the vector is scaled to length 1: *auto* lowers $d_3$'s score rather than leaving it alone.

**Example (term vectors).** The data contradict the assumption. Read the running example's count matrix by rows instead of columns, so that each term becomes a vector over the four documents: *car* is $(1, 5, 0, 3)$ and *auto* is $(0, 1, 3, 0)$. The cosine of the two term vectors is $(5 \times 1)/(\sqrt{35}\sqrt{10}) = 5/18.71 = 0.267$, not the 0 the model's axes assume, because both words occur in the car review $d_2$. Co-occurrence of this kind is the evidence that the methods below use to relate terms, and Problem 3 shows what it measures and what it does not.

Polysemy is the reverse failure, and the model cannot see it either. *Jaguar* the animal and *Jaguar* the car share one axis, so a query about one matches documents about the other. Manning, Raghavan and Schütze (2008, §18.4) use *charge* and say that for such a term the computed similarity "overestimates the similarity that a user would perceive". Deerwester and colleagues (1990, p. 392) put the two problems side by side: synonyms tend to lower recall, and words with several meanings tend to lower precision.

**Example (two kinds of independence).** "Term independence" names different assumptions, and they are easy to confuse. The one on this page is that distinct terms are unrelated: the axes are orthogonal, so *car* earns nothing for *auto*. The other is the bag of words: a document is its term counts, so *car insurance* and *insurance car* score alike, which [[term-dependence-models|Term Dependence Models]] addresses with features over word positions. Probabilistic retrieval adds a third kind. The Binary Independence Model assumes that terms occur independently of one another given relevance, a statistical assumption Manning, Raghavan and Schütze (2008, §11.4.1 and §11.4.2) call "very far from true in practice", with the pair *Hong* and *Kong* as their example.

Deerwester and colleagues (1990, p. 392) name a third cost of treating each word as independent, in Boolean and coordination-level matching: matching two terms that almost always occur together counts as heavily as matching two that are rarely found in the same document, so the score takes no account of redundancy between query terms.

## A model of similarity, not of relevance

The vector space model says what to compute, a similarity, but not why similarity should predict relevance. The model itself therefore answers none of three questions: how term frequency should be scaled, what form inverse document frequency should take, and how long documents should be treated. Each was settled by trying alternatives on test collections, as [[tf-idf-variants|Variants of TF-IDF Weighting]] recounts.

[[probabilistic-retrieval|Probabilistic retrieval]] starts instead from the probability that a document is relevant, and it supplies a reason for one of the components. In the Binary Independence Model, part of a term's weight is $\log[(1 - u_t)/u_t]$, where $u_t$ is the probability that the term occurs in a nonrelevant document. If relevant documents are a small fraction of the collection, $u_t$ can be estimated by $\mathit{df}_t/N$ over the whole collection of $N$ documents, and the part becomes approximately $\log(N/\mathit{df}_t)$, which Manning, Raghavan and Schütze (2008, §11.3.3) call "a theoretical justification for the most frequently used form of idf weighting". They also observe (§11.4.1) that the difference between vector space and probabilistic systems "is not that great": both are built the same way, and only the scoring formula differs.

A third route needs no model of relevance. Fang, Tao and Zhai (2004) wrote down formal constraints that any reasonable scoring function should satisfy and checked standard formulas against them. Their constraints (§2) say that more occurrences of a query term should raise a score, each further occurrence by less than the last; that a rarer query term should count for more; that a document padded with words the query lacks should not score higher; and that a document repeated end to end should not score lower. They report that none of the functions they examined satisfies every constraint unconditionally, and that a formula's empirical performance is "tightly related" to how well it satisfies them (abstract). [[term-weighting-constraints|Constraints on Term Weighting]] states the constraints precisely and tests the weighting schemes of the running example against them. Constraints restrict the form of a weighting without deriving one, so the model still has no theory of relevance, but its weights no longer rest on experiment alone.

## Attempts to relate terms

The difficulty was recognized early. Manning, Raghavan and Schütze (2008, §9.3) describe the problem as "variant expression", the words of a query not appearing in a relevant document, and report an experiment from about 1960, cited by Swanson (1988), in which only 11 of 23 documents properly indexed under *toxicity* used any word containing the stem *toxi*. Deerwester and colleagues (1990, p. 392) cite work finding that two people choose the same main key word for a well-known object less than 20% of the time. The attempts to repair it went in two directions: change the query, or change the axes.

**Changing the query (Rocchio, 1971).** The relevance feedback algorithm of J. J. Rocchio was "introduced in and popularized by Salton's SMART system around 1970" (Manning, Raghavan and Schütze, 2008, §9.1.1). It leaves the axes alone and moves the query toward documents the searcher has judged relevant, so that the query acquires the words those documents use. The sections below work it on two examples.

**Merging axes (Salton, Wong and Yang, 1975).** In an article on automatic indexing, built on the density of the document space and the discrimination value of terms, Salton, Wong and Yang represent a document as a vector of term weights, with similarity the inner product or an inverse function of the angle between vectors (p. 613). They judge a term by its discrimination value, how far assigning it spreads the documents apart, and find the best discriminators among terms of medium document frequency (pp. 617–619). Their recommendations included collecting several low-frequency terms "that appear semantically similar" into one thesaurus class, so that rare terms move up to the medium frequencies of good discriminators: each class "necessarily exhibits a higher document frequency than any of the component members that it replaces" (p. 620). A side effect, on this page's reading, is that documents using different members of a class now share an axis. On three test collections of 424 to 450 documents, phrases and thesaurus classes together improved on single terms weighted by term frequency by 18 to 50 percent in the authors' recall-precision comparison (p. 620, Table IV). The authors add that a conclusive proof that their indexing model, built on the space-density analysis, is optimal for retrieval "cannot be furnished" (p. 620).

Thirteen years later the same group judged such tools disappointing. Salton and Buckley (1988, pp. 515 to 516) report that automatically derived term dependencies were mostly valid only in the documents they were extracted from, that phrases improved retrieval by up to 20% on some collections and not at all on others, and that viable procedures for building vocabulary tools of reasonable scope "appear to be completely lacking". Their conclusion was that single-term indexing "will generally be preferred". On this page's reading, a thesaurus class relates its members only by making them one term, so words in different classes stay unrelated, and the classes must be built before any query is seen.

**Correlated axes (Wong, Ziarko and Wong, 1985).** The generalized vector space model attacked the assumption directly. Its authors write that the SMART vector space model "treats the terms as a set of orthogonal vectors", so that "a separate, corrective procedure" is often needed to account for correlations between terms, and they propose to compute term correlations directly from the indexing and use them in existing vector-based systems; they describe their preliminary experimental results as "very encouraging" (abstract). Separately, Raghavan and Wong (1986) evaluated earlier uses of the vector model and identified "certain problems and inconsistencies" in them; the abstract does not say which (abstract).

**Latent axes (Deerwester and colleagues, 1990).** Latent semantic indexing kept orthogonal axes but stopped making them words. It decomposes the term-document matrix by the singular value decomposition into about 100 orthogonal factors and represents terms, documents and queries by their values on those factors (pp. 391 and 395). The method depends on the correlations the independence assumption ignores: "If there were no correlation between the occurrence of one term and another," the authors write, there would be no way to use the matrix to correct it (p. 393). On the MED collection, 1,033 documents and 30 queries, a 100-factor representation had a mean precision over recall levels of 0.51 against 0.45 for plain term matching, which the authors call a 13% improvement (p. 400). The authors describe it as designed mainly for synonymy, and as only a partial answer to polysemy, because each word is still one point in the space: a word such as *bank* sits at the average of its meanings (pp. 400 and 405). [[latent-semantic-indexing|Latent Semantic Indexing]] derives the method and runs it on Cranfield.

The sequence is told here for its logic, not as a claim about why each step was taken. Merged axes, correlated axes and latent axes each bring in relations between words from outside the query. What changed each time was what the axes stand for or how they relate to each other; documents and queries stayed vectors compared by angle or dot product.

## Rocchio relevance feedback

A query may point away from relevant documents because the searcher used other words than those documents do, and **relevance feedback** repairs the query from the searcher's own judgments. The searcher marks some retrieved documents as relevant or not, and the system revises the query from those marks (Manning, Raghavan and Schütze, 2008, §9.1).

**Example (a jaguar query).** A searcher interested in the animal types `jaguar`. Over the four terms *jaguar*, *car*, *cat* and *speed*, the query is $(1, 0, 0, 0)$. The searcher marks two results relevant, $(1, 0, 1, 1)$ and $(1, 0, 1, 0)$, both about the cat, and one nonrelevant, $(1, 1, 0, 1)$, about the car. Rocchio's update keeps the query, adds three quarters of the average of the relevant documents, and subtracts 0.15 of the average of the nonrelevant ones:

| Term | Query | $0.75 \times$ relevant average | $0.15 \times$ nonrelevant average | Revised query |
|---|---|---|---|---|
| jaguar | 1 | 0.75 × 1 = 0.75 | 0.15 × 1 = 0.15 | 1.60 |
| car | 0 | 0 | 0.15 × 1 = 0.15 | −0.15 → 0 |
| cat | 0 | 0.75 × 1 = 0.75 | 0 | 0.75 |
| speed | 0 | 0.75 × 0.5 = 0.375 | 0.15 × 1 = 0.15 | 0.225 |

The revised query keeps *jaguar*, adds *cat* with a substantial weight and gives *speed* a small one. Its weight on *car* would be negative and is clipped to zero. Documents about the animal that never say *jaguar* can now be retrieved through *cat*: Problem 1 gives one such document a cosine of 0.387 where it had 0.

**The formula.** Manning, Raghavan and Schütze (2008, §9.1.1, Equation 9.3) write the update as

$$\vec{q}_m = \alpha\, \vec{q}_0 + \beta\, \frac{1}{\lvert D_r \rvert} \sum_{\vec{d} \in D_r} \vec{d} \;-\; \gamma\, \frac{1}{\lvert D_{nr} \rvert} \sum_{\vec{d} \in D_{nr}} \vec{d},$$

where $\vec{q}_0$ is the original query, $D_r$ and $D_{nr}$ are the sets of documents judged relevant and nonrelevant, and $\alpha$, $\beta$ and $\gamma$ set how much each part counts. Each sum divided by its set's size is a **centroid**, the average vector of the set. The update moves the query toward the centroid of the relevant documents and away from the centroid of the nonrelevant ones, and it sets any negative weight to zero. Manning, Raghavan and Schütze (§9.1.1) suggest $\alpha = 1$, $\beta = 0.75$ and $\gamma = 0.15$ as reasonable values, with $\gamma < \beta$ because positive feedback is "much more valuable than negative feedback". Their account of Rocchio's method is the one this page follows.

**Why centroids.** The centroids are not an arbitrary choice. Take document vectors of unit length and score by dot product. Among queries of unit length, the one that maximizes the mean score over the relevant documents minus the mean score over the nonrelevant ones points along the difference of the two centroids, $\vec{\mu}_r - \vec{\mu}_{nr}$. The reason is short: the objective equals $\vec{q} \cdot (\vec{\mu}_r - \vec{\mu}_{nr})$, which by the Cauchy–Schwarz inequality (proved in [[cosine-similarity|Cosine Similarity]]) is at most $\lvert \vec{\mu}_r - \vec{\mu}_{nr} \rvert$ for a unit $\vec{q}$, with equality only along that difference. [[relevance-feedback|Relevance Feedback]] gives the full proof; it is the optimal query of Manning, Raghavan and Schütze (2008, §9.1.1, Equation 9.2). The optimal query needs every relevant and nonrelevant document, which the system does not know. Rocchio's formula uses the centroids of the few judged documents instead and keeps the original query as an anchor.

### Rocchio on the running example

Return to the query `best car insurance` and the four documents of the running example. Suppose the searcher marks the car-insurance headline $d_1$ and the auto-insurance page $d_3$ relevant and the car review $d_2$ nonrelevant. Every vector is weighted by TF-IDF and normalized to unit length, and $\alpha = 1$, $\beta = 0.75$, $\gamma = 0.15$.

**Example (what the update changes).** The original query has no weight on *auto*. The revised query gains one from $d_3$, and its weight on *car* falls slightly, because the nonrelevant review is mostly *car*. The table gives each part of the update, rounded to three decimals from unrounded values:

| Term | $\alpha \vec{q}_0$ | $\beta \times$ centroid of $d_1, d_3$ | $\gamma \times d_2$ | $\vec{q}_m$ |
|---|---|---|---|---|
| auto | 0 | 0.310 | 0.061 | 0.249 |
| best | 0.358 | 0.043 | 0.051 | 0.350 |
| car | 0.358 | 0.106 | 0.127 | 0.336 |
| insurance | 0.862 | 0.461 | 0 | 1.323 |
| loan | 0 | 0 | 0 | 0 |
| rate | 0 | 0.254 | 0 | 0.254 |

The revised query has learned *auto* from $d_3$, which is the vocabulary mismatch being repaired. It has strengthened *insurance*, which both relevant documents share. It has also picked up *rate*, which appears in the relevant headline only by accident of its wording. Feedback adds whatever the relevant documents contain, wanted or not.

{{figure: rocchio-plane.svg | The Rocchio update seen in the plane of two of the six terms, insurance and auto (the other four coordinates are not shown). The original query points along insurance. The relevant documents d1 and d3 (circles) have their centroid (plus sign) up and to the left, and the nonrelevant review d2 (cross) lies on the auto axis. Notice that the revised query is pulled toward the relevant centroid, gaining a component on auto that the original query lacked.}}

The cosines of the four documents with the original and the revised query show what the update bought:

| Document | With $\vec{q}_0$ | With $\vec{q}_m$ |
|---|---|---|
| $d_1$ | 0.686 | 0.802 |
| $d_2$ | 0.425 | 0.348 |
| $d_3$ | 0.516 | 0.671 |
| $d_4$ | 0.086 | 0.117 |

Both relevant documents gain and the nonrelevant review loses, which is what the update was built to do. The car-loan page $d_4$ gains a little through *rate*. The ranking itself does not change, since it was already right. The gap between the weaker relevant document and the nonrelevant review widens from 0.091 (0.516 against 0.425) to 0.323 (0.671 against 0.348). The revised query also gives a positive score to any document that says *auto*, including one that shares no word with what the searcher typed, which the original query scored zero.

That repair depended on a condition. The update learned *auto* only because $d_3$ was retrieved, and $d_3$ was retrieved only because it shares *best* and *insurance* with the query. Feedback brings in *auto* only through a document that contains some of the searcher's words as well as the missing one. A page that said only *auto* would have scored zero against the original query, so it could not have been retrieved, judged or learned from.

**The optimal direction, for comparison.** For these three judged documents, the unit vector along the difference of the centroids has a gap of 1.035 between its mean dot product with $d_1$ and $d_3$ and its dot product with $d_2$. The original query, normalized, has a gap of 0.176, and the Rocchio query 0.388. The optimal vector reaches its gap with weights of $-0.272$ on *best* and $-0.683$ on *car*: it rewards a document for not using the car review's words, although both are query terms. Rocchio's small $\gamma$, its retained original query and the clipping of negative weights all hold the query back from that direction. With only three judged documents, the optimal vector fits those judgments so closely that it would push down any document using *car*, the searcher's own word; the retained original query is what keeps the revised query about car insurance.

### When feedback fails

Rocchio's update works when the relevant documents resemble one another and differ from the nonrelevant ones. Manning, Raghavan and Schütze (2008, §9.1.3 and §9.1.4) give the conditions under which it does not:

- **The initial query must land near the relevant documents.** Feedback alone is unlikely to repair a misspelling that no document shares, a query in another language than the documents, or a vocabulary mismatch so complete that no relevant document is retrieved. Their example is a search for *laptop* in a collection that says only *notebook computer*, where feedback is "most likely ineffective". This is the running example's condition from the other side.
- **Relevant documents must form one cluster.** The update models them by a single centroid, so it works less well when they fall into several groups. Their examples are documents using different vocabulary (*Burma* and *Myanmar*), an inherently disjunctive answer set, and instances of a general concept such as *felines*.
- **Searchers must be willing to judge.** Users are often reluctant to give explicit feedback, and the long revised queries are slow to evaluate. On the Excite web search engine, Spink and colleagues (2000) found that only about 4% of query sessions used the feedback option (cited from Manning, Raghavan and Schütze, §9.1.4).

**Pseudo-relevance feedback** removes the searcher by assuming the top few results are relevant, at the risk of drifting toward whatever the top results happen to share (Manning, Raghavan and Schütze, 2008, §9.1.6). [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]] measures that trade on Cranfield, and Problem 2 shows the update without negative judgments on the running example.

## Where the model's ideas went

The vector space model's ingredients were reworked rather than abandoned. Each method below keeps some of them and replaces others: the axes, the weights or the source of the vectors.

**[[latent-semantic-indexing|Latent semantic indexing]]** (Deerwester and colleagues, 1990) replaces word axes with latent factors derived from co-occurrence, so terms that occur in similar documents, such as *car* and *automobile*, can lie close together (Manning, Raghavan and Schütze, 2008, §18.4). Queries and documents are still compared by cosine. It keeps two limits of vector retrieval: Manning, Raghavan and Schütze (§18.4) note that it has no good way to express negation or to enforce Boolean conditions.

**[[okapi-bm25|Okapi BM25]]** keeps the vector space model's ingredients, a dampened term frequency, an inverse document frequency and a tunable length normalization, but was developed as a probabilistic model sensitive to term frequency and document length (Manning, Raghavan and Schütze, 2008, §11.4.3). Its own page shows that its saturating term frequency curve takes the shape of the 2-Poisson model but is a design choice, not a derivation. It answers the second limit of the vector space model in part and leaves the first untouched: its terms are still unrelated.

**Rocchio classification** reuses the centroid outside retrieval. It assigns a document to the class whose centroid is nearest; Manning, Raghavan and Schütze (2008, §14.2) call it a form of Rocchio relevance feedback without the query component. [[vector-space-classification|Vector Space Classification]] shows that it fails for the same reason feedback does, when a class forms several groups.

**[[text-embeddings-and-dense-retrieval|Dense retrieval]]** returns to vectors and cosines with learned representations. A neural encoder maps queries and documents to vectors whose dimensions are learned from data rather than defined as words, so related meanings can lie close together; retrieval is a nearest-neighbor search by dot product or cosine (see [[history-of-information-retrieval|A History of Information Retrieval]]). [[similarity-measures-for-embeddings|Similarity Measures for Embeddings]] proves that the dot product, the cosine and Euclidean distance rank alike exactly when all stored vectors have one length. This site's own full search results fuse BM25F with a dense ranking, which orders pages by the cosine between the query and each page's best passage as 384-dimensional vectors from a MiniLM encoder (`app/hybrid.py`, `app/dense.py`). The geometry is the vector space model's; the axes are not words. What one learned vector per passage cannot hold is the subject of [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]].

**[[learned-sparse-retrieval|Learned sparse retrieval]]** stays with the word axes and the inverted index, and scores by a dot product over the vocabulary as the vector space model does. A trained model sets the weights and may give weight to terms a text does not contain, which addresses vocabulary mismatch without leaving the vocabulary's dimensions.

## Terms used on this page

- **Independence assumption (of the vector space model):** each term is its own dimension, orthogonal to every other, so distinct terms are treated as unrelated.
- **Vocabulary mismatch:** a relevant document uses different words from the query for the same thing.
- **Polysemy:** one word with several meanings, all on one axis.
- **Term vector:** a row of the count matrix, a term's counts across the documents.
- **Relevance feedback:** revising a query from the searcher's judgments of retrieved documents.
- **Centroid:** the average vector of a set of documents.
- **Optimal query:** the unit query along the difference of the centroids of all relevant and all nonrelevant documents, which maximizes the difference of their mean dot products.
- **Pseudo-relevance feedback:** relevance feedback that assumes the top-ranked documents are relevant.

## Worked problems

The three problems use the jaguar query and the running example. Their numbers are computed by `tools/experiments/vsm/running_example.py`.

**Problem 1 (what the jaguar update bought).** For the jaguar query, compute the cosine of the original and of the revised query with each of the three judged documents, and with a fourth document $(0, 0, 1, 1)$ that mentions *cat* and *speed* but never *jaguar*.

*Solution.* The revised query raises the two cat documents from 0.577 and 0.707 to 0.835 and 0.933, barely moves the car document, and gives the unseen cat document 0.387 where it had 0. The original query $(1, 0, 0, 0)$ has length 1, so its cosine with a document is the document's *jaguar* weight over the document's length: $1/\sqrt{3} = 0.577$, $1/\sqrt{2} = 0.707$, $1/\sqrt{3} = 0.577$ and 0. The revised query $(1.6, 0, 0.75, 0.225)$ has length $\sqrt{2.56 + 0.5625 + 0.0506} = \sqrt{3.1731} \approx 1.781$:

| Document | Dot product with $\vec{q}_m$ | Length | Cosine with $\vec{q}_m$ | Cosine with $\vec{q}_0$ |
|---|---|---|---|---|
| $(1, 0, 1, 1)$, cat | 1.6 + 0.75 + 0.225 = 2.575 | 1.732 | 2.575 / (1.781 × 1.732) = 0.835 | 0.577 |
| $(1, 0, 1, 0)$, cat | 1.6 + 0.75 = 2.35 | 1.414 | 0.933 | 0.707 |
| $(1, 1, 0, 1)$, car | 1.6 + 0.225 = 1.825 | 1.732 | 0.592 | 0.577 |
| $(0, 0, 1, 1)$, unseen | 0.75 + 0.225 = 0.975 | 1.414 | 0.387 | 0 |

Before feedback the first cat document and the car document tied at 0.577. After it they are separated by 0.243. The fourth row is the repair of vocabulary mismatch in numbers: a document sharing no term with what the searcher typed now has a positive score.

**Problem 2 (feedback without negative judgments).** Repeat the Rocchio update on the running example with $\gamma = 0$, so that only the relevant documents $d_1$ and $d_3$ are used, and compare the cosines with those of the full update.

*Solution.* The revised query is the sum of the first two columns of the update table, and it separates the relevant documents from the car review less well than the full update does. Adding $\alpha \vec{q}_0$ and $\beta$ times the centroid of $d_1$ and $d_3$:

| Term | $\alpha \vec{q}_0$ | $\beta \times$ centroid | $\vec{q}_m$ with $\gamma = 0$ |
|---|---|---|---|
| auto | 0 | 0.310 | 0.310 |
| best | 0.358 | 0.043 | 0.401 |
| car | 0.358 | 0.106 | 0.464 |
| insurance | 0.862 | 0.461 | 1.323 |
| loan | 0 | 0 | 0 |
| rate | 0 | 0.254 | 0.254 |

| Document | With $\vec{q}_0$ | With $\vec{q}_m$, $\gamma = 0$ | With $\vec{q}_m$, $\gamma = 0.15$ |
|---|---|---|---|
| $d_1$ | 0.686 | 0.794 | 0.802 |
| $d_2$ | 0.425 | 0.433 | 0.348 |
| $d_3$ | 0.516 | 0.682 | 0.671 |
| $d_4$ | 0.086 | 0.128 | 0.117 |

With $\gamma = 0$ the car review's cosine rises slightly, from 0.425 to 0.433, because the relevant documents themselves contain *best*, *car* and *auto*. The negative term is what pushes it down to 0.348. The gap between the weaker relevant document and the car review is $0.682 - 0.433 = 0.249$ without the negative judgment and $0.671 - 0.348 = 0.323$ with it. This is the setting of pseudo-relevance feedback, which has no negative judgments to use.

**Problem 3 (which terms the data relates).** Reading the count matrix by rows, compute the cosine between the term vectors of *car* and *insurance*, *auto* and *insurance*, *car* and *loan*, and *loan* and *insurance*.

*Solution.* The cosines are 0.076, 0.849, 0.507 and 0. The rows are *car* $(1, 5, 0, 3)$, *auto* $(0, 1, 3, 0)$, *insurance* $(1, 0, 2, 0)$ and *loan* $(0, 0, 0, 4)$, with lengths $\sqrt{35} \approx 5.916$, $\sqrt{10} \approx 3.162$, $\sqrt{5} \approx 2.236$ and 4.

- *car*, *insurance*: the rows share only $d_1$, so the dot product is $1 \times 1 = 1$, and $1/(5.916 \times 2.236) = 0.076$.
- *auto*, *insurance*: they share $d_3$, $3 \times 2 = 6$, and $6/(3.162 \times 2.236) = 0.849$.
- *car*, *loan*: they share $d_4$, $3 \times 4 = 12$, and $12/(5.916 \times 4) = 0.507$.
- *loan*, *insurance*: no document contains both, so the cosine is 0.

In this collection the term most like *insurance* is *auto*, at 0.849, and *car* is far from it. Co-occurrence finds related terms without a dictionary, which is the evidence [[latent-semantic-indexing|latent semantic indexing]] builds on. But it measures occurring together, not meaning the same: *auto* and *insurance* are not synonyms, and *auto* and *car*, which nearly are, score only 0.267, since the car review is the only document that uses both.

## Relations between words must come from outside the model

The vector space model rewards exactly the relations its representation encodes, and with one axis per word it encodes none between words. That one choice gives it graded scores, testable weights, fast scoring from an inverted index and a single measure for queries and documents alike. It also leaves the auto-insurance page unrewarded for *auto* and puts both jaguars on one axis. Nothing in the model says which relations matter for relevance, so every repair brings them in from somewhere else: a searcher's judgments (Rocchio), a thesaurus (SMART's classes), co-occurrence (the generalized vector space model and latent semantic indexing) or a trained encoder (dense and learned sparse retrieval). Each source has its own errors. Feedback learned *rate* along with *auto*, and co-occurrence in four documents makes *auto* closer to *insurance* than to *car*.

[[relevance-feedback|Relevance Feedback]] develops Ide's variants and probabilistic reweighting, and measures one round of feedback on the Cranfield collection. [[latent-semantic-indexing|Latent Semantic Indexing]] proves the Eckart–Young theorem and tests latent axes on Cranfield. [[okapi-bm25|Okapi BM25]] builds its weighting on the 2-Poisson model's shape and measures it against the classical models on Cranfield, and [[term-dependence-models|Term Dependence Models]] drops the bag of words. Every comparison on this page asked whether two documents out of four came out on top; [[retrieval-evaluation|Retrieval Evaluation]] and [[test-collections|Test Collections and the Cranfield Paradigm]] measure whether one ranking is better than another on collections too large to inspect.

## References

- Deerwester, S., Dumais, S. T., Furnas, G. W., Landauer, T. K., and Harshman, R. (1990). Indexing by latent semantic analysis. *Journal of the American Society for Information Science*, 41(6), 391–407.
- Fang, H., Tao, T., and Zhai, C. (2004). A formal study of information retrieval heuristics. In *Proceedings of SIGIR 2004*, 49–56.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 6.3, 9.1, 9.3, 11.3, 11.4, 14.2 and 18.4. Cambridge University Press. Section numbers follow the print edition; consulted in the free online edition (2009).
- Raghavan, V. V., and Wong, S. K. M. (1986). A critical analysis of vector space model for information retrieval. *Journal of the American Society for Information Science*, 37(5), 279–287. Abstract only.
- Rocchio, J. J. (1971). Relevance feedback in information retrieval. In G. Salton (Ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, 313–323. Prentice-Hall. Cited from Manning, Raghavan and Schütze (2008).
- Salton, G., and Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. *Information Processing and Management*, 24(5), 513–523.
- Salton, G., Wong, A., and Yang, C. S. (1975). A vector space model for automatic indexing. *Communications of the ACM*, 18(11), 613–620.
- Singhal, A., Buckley, C., and Mitra, M. (1996). Pivoted document length normalization. In *Proceedings of SIGIR 1996*, 21–29.
- Spink, A., Jansen, B. J., and Ozmultu, H. C. (2000). Use of query reformulation and relevance feedback by Excite users. *Internet Research: Electronic Networking Applications and Policy*, 10(4), 317–328. Cited from Manning, Raghavan and Schütze (2008).
- Swanson, D. R. (1988). Historical note: Information retrieval and the future of an illusion. *Journal of the American Society for Information Science*, 39(2), 92–98. Cited from Manning, Raghavan and Schütze (2008).
- Wong, S. K. M., Ziarko, W., and Wong, P. C. N. (1985). Generalized vector spaces model in information retrieval. In *Proceedings of SIGIR 1985*, 18–25. Abstract only.
