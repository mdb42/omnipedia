---
title: Query Expansion
summary: Adding words to a query that the searcher did not type. Vocabulary mismatch; interactive and automatic expansion; controlled vocabularies, thesauri and query logs; an association thesaurus built from Cranfield's co-occurrences, its neighbor lists and its failures, and global expansion of all 225 queries from it, which gains nothing on held-out queries; the relevance model derived from query likelihood, and RM3, which raises query likelihood above BM25 and keeps the gain on held-out queries while harming some queries; why local expansion beat global on Cranfield; embeddings and document expansion. Worked problems on co-occurrence matrices, a relevance model in exact fractions, and RM3 weights.
tags: information retrieval, query expansion, relevance feedback, language models
parent: probabilistic-retrieval
---

Query expansion adds words the searcher did not type. On Cranfield's 225 queries, global expansion from an association thesaurus built from the collection's co-occurrences helped little: the best of eighteen settings raised BM25's MAP from 0.307 to 0.320 on the queries it was picked on, and a setting chosen on 112 development queries scored 0.297 on the 113 test queries, BM25's score to three decimals ($p = 0.93$). Local expansion with relevance models (RM3: 10 feedback documents, 10 terms, original-query weight 0.5) raised query likelihood's MAP from 0.284 to 0.330, above BM25 ($p < 0.001$); chosen on development queries, it scored 0.328 on the test queries against BM25's 0.297. The relevance model averages the top documents' word distributions by their shares of the query likelihood. Limits: one small collection; RM3 still harmed 61 queries.

Cranfield query 180 asks *how does scale height vary with altitude in an atmosphere*. The three relevant abstracts that a searcher marked among its top ten results, in [[relevance-feedback|Relevance Feedback]], are about measuring the density of the upper atmosphere from the orbits of satellites, and they use words the query lacks. From those judgments the system learned *orbit*, *perigee*, *satellite* and *density*, and [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]] learned six of the same ten words from the top-ranked abstracts alone. Both methods learn only after a first retrieval, and only from documents the query happened to find. A system could instead know in advance which words go together, and expand any query with them before it runs: scoring candidates against the whole of query 180, a thesaurus computed from Cranfield's co-occurrences proposes *perige*, *orbit* and *satellit*. Whether such query expansion helps on average is settled only by measuring.

**Query expansion** is the general name for adding words to a query that the searcher did not type. It answers the vocabulary mismatch problem: a searcher and an author often use different words for the same thing, and a system that matches words misses the documents that use the other ones. Expansion methods differ in where the new words come from. **Global** methods draw them from a resource prepared before any query is seen: a thesaurus built by editors, one computed from the whole collection, or a log of other searchers' queries. **Local** methods draw them from the documents retrieved for this query, as relevance feedback and pseudo-relevance feedback do. The two words are Xu and Croft's (1996, §1), who used *global* for analysis of the whole collection and *local* for analysis of the top-ranked documents. The wider grouping used here, with editors' thesauri and spelling correction counted as global and relevance feedback as local, follows Manning, Raghavan and Schütze (2008, ch. 9, introduction).

This page assumes [[okapi-bm25|Okapi BM25]], query likelihood with Dirichlet smoothing from [[language-models-for-retrieval|Language Models for Retrieval]], and the two feedback articles, [[relevance-feedback|Relevance Feedback]] and [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]]. It is the home of global query expansion (controlled vocabularies, thesauri, association thesauri and query logs) and of the relevance model and RM3; term-based pseudo-relevance feedback and query drift have their home in Pseudo-Relevance Feedback. It follows Manning, Raghavan and Schütze (2008, ch. 9 and §§9.2.2–9.3), Xu and Croft (1996), Lavrenko and Croft (2001, §3) and Abdul-Jaleel et al. (2004, §3.1.4). Every Cranfield number is computed by `tools/experiments/cranfield/qe_example.py`, and the figure by `tools/figures/query-expansion.py`. The numbers were reproduced on 20 December 2026 with ir_datasets 0.6.3, NLTK 3.10.4 and Python 3.11, and are rounded at the last digit shown.

## Why queries need more words

Vocabulary mismatch was measured early. Manning, Raghavan and Schütze (2008, §9.3) cite an early experiment, from about 1960 and reported by Swanson (1988), in which only 11 of 23 documents properly indexed under the subject *toxicity* used any word containing the stem *toxi*. They also quote Blair and Maron's (1985) conclusion that "it is impossibly difficult for users to predict the exact words, word combinations, and phrases that are used by all (or most) relevant documents and only (or primarily) by those documents" (§9.3). [[what-is-information-retrieval|What Information Retrieval Is]] is the home of the problem and of the naming experiments that measured it. [[stemming-and-lemmatization|Stemming]] handles one small part of it, different forms of the same word, and [[token-normalization|normalization]] leaves synonyms alone on purpose.

Query expansion attacks the rest from the query side, and it trades one kind of error for another. Its usual effect is to raise recall, because documents that use the new words are now matched; the textbook says expansion "generally increases recall" (§9.2.2). Its usual cost is precision, because a new word can bring in documents about something else, "particularly when the query contains ambiguous terms" (§9.2.3). The textbook's example is a query for *interest rate* expanded to *interest rate fascinate evaluate*, where a thesaurus has supplied synonyms for the wrong sense of each word (§9.2.3).

### Interactive and automatic expansion

A system can expand a query with the searcher's help or without it (Manning, Raghavan and Schütze, 2008, §9.2.2). **Interactive expansion** suggests terms or whole alternative queries and lets the searcher choose; the textbook's example is the related-query suggestions that the Yahoo! web search engine showed in 2006. **Automatic expansion** rewrites the query without asking. The textbook's example is PubMed, which at the time mapped the query *cancer* to `("neoplasms"[TIAB] NOT Medline[SB]) OR "neoplasms"[MeSH Terms] OR cancer[Text Word]`, and it notes that unless the searcher examines the submitted query, they may not realize that expansion happened. Thesaurus-based expansion has the advantage of "not requiring any user input" (§9.2.2), and the textbook adds that query expansion has "the advantage of being much more understandable to the system user" (§9.2.3).

## Where related terms come from

**Controlled vocabularies.** Editors assign each concept a canonical term. The Library of Congress Subject Headings are one example, and in medicine the Unified Medical Language System, used with MEDLINE, is another; the textbook calls controlled vocabularies "quite common for well-resourced domains" (Manning, Raghavan and Schütze, 2008, §9.2.2). The PubMed mapping above uses MEDLINE's Medical Subject Headings (MeSH), and [[search-in-professional-domains|Search in Professional Domains]] shows MeSH used by hand in a medical search.

**Manual thesauri.** Editors record sets of synonymous names for concepts without choosing a canonical one; the thesaurus Statistics Canada maintains also records broader and narrower terms (§9.2.2). For general English, the textbook observed in 2008 that computational work almost always used WordNet (§9.3). Voorhees (1994) expanded TREC queries by following WordNet's synonym sets and typed links. Her abstract reports that expansion made little difference when the original queries were already relatively complete descriptions, even when the concepts to expand were chosen by hand; that less developed queries could be improved significantly by expanding hand-chosen concepts; and that expanding by automatically chosen synonym sets could degrade retrieval. General thesauri also cover specialist vocabulary poorly, so a domain-specific thesaurus is usually needed, and producing and updating one by hand is costly (§9.2.3).

**Automatic thesauri.** Statistics computed over the collection itself can suggest which words are related, at no editorial cost. This is the method built and tested below.

**Query logs.** Searchers reformulate, and a log of their reformulations is a source of related queries. Jones, Rey, Madani and Greiner (2006) took every pair of successive queries issued by one user on one day as a candidate reformulation (§3.1), and, pooling the pairs over users, kept those in which the second query follows the first more often than independence would predict, by a likelihood ratio test (§3.3). From these they generated substitutes for whole queries and for phrases within them, and evaluated them for sponsored search. The textbook notes that such methods need a huge query volume, which suits them to web search (§9.2.2).

## Building a thesaurus from the collection

An association thesaurus rests on co-occurrence: words that appear in the same documents are likely to be related in meaning (Manning, Raghavan and Schütze, 2008, §9.2.3). The idea is old. Xu and Croft (1996, §1) name as one of the earliest studies of this kind that of Sparck Jones (1971), who clustered words by their co-occurrence in documents and used the clusters to expand queries, and they write that consistently positive results from such methods were obtained only in the years just before their own paper.

**The construction.** Build a term-document matrix $A$ whose entry $A_{t,d}$ is a weight for term $t$ in document $d$, and normalize each row to length 1. Then

$$C = A A^{\mathsf{T}}, \qquad C_{u,v} = \sum_{d} A_{u,d} A_{v,d},$$

is the [[cosine-similarity|cosine similarity]] between the rows for terms $u$ and $v$ (§9.2.3). Two terms that occur in the same documents with similar weights score near 1, and two that never share a document score 0. A term's nearest neighbors under $C$ are its thesaurus entry.

For Cranfield, the weight used here is $1 + \log_{10} \mathit{tf}_{t,d}$ for every term that occurs in a document. An IDF factor would make no difference to $C$: it multiplies a whole row, and the row normalization divides it out again. Terms that occur in only one document are left out of the neighbor lists. Some entries, with cosines rounded to three decimals:

| Term | Document frequency | Nearest neighbors |
|---|---|---|
| satellit | 32 | orbit 0.622, perige 0.509, atmospher 0.440, km 0.428, densiti 0.395, eccentr 0.363 |
| nozzl | 80 | exit 0.466, jet 0.368, exhaust 0.365, diverg 0.324, throat 0.303, mach 0.270 |
| heat | 306 | transfer 0.786, temperatur 0.589, rate 0.436, laminar 0.430, layer 0.409, boundari 0.407 |
| flutter | 56 | panel 0.446, piston 0.326, midplan 0.314, aerodynam 0.274, bai 0.267, trend 0.265 |
| model | 177 | test 0.404, tunnel 0.352, number 0.344, were 0.340, from 0.339, mach 0.332 |
| studi | 240 | flow 0.362, made 0.359, effect 0.317, which 0.307, from 0.301, experiment 0.301 |

The first rows are what a thesaurus should offer. The neighbors of *satellit* include *orbit* and *perige*, the words the searcher's judgments supplied for query 180, now found without any query at all. The neighbors of *nozzl* are the parts and flows of a nozzle. *Bai* is the stem of *bay*, as in a panel bay, and *midplan* that of *midplane*; both are real panel-flutter vocabulary.

The later rows show three weaknesses of the method:

- **Generic words.** *Studi* occurs in 240 abstracts, and its neighbors are words that occur everywhere: *made*, *which*, *from*. Cosine rewards frequent co-occurrence, and a frequent word co-occurs with everything. A word that is often found with a query word need not raise the query's relevant documents.
- **One sense wins.** In Cranfield, *model* almost always means a wind-tunnel model, so its neighbors are *test* and *tunnel*, and a query about a mathematical model would be expanded toward wind tunnels. The textbook's version of this problem is a query for *Apple computer* expanded to *Apple red fruit computer* (§9.2.3).
- **Redundancy.** *Flutter* and *panel* are each other's nearest neighbor, and they occur together in 20 abstracts. The textbook observes that because the terms of an automatic thesaurus are highly correlated in documents anyway, expansion from it "may not retrieve many additional documents" (§9.2.3): a neighbor found mostly in documents the query already matches can reorder them but brings in few new ones.

### Expanding a query as a whole

Expanding each query term separately inherits each term's ambiguity. Qiu and Frei (1993) chose expansion terms by their similarity to the concept of the query as a whole, rather than to its individual terms (abstract). Xu and Croft (1996, §1) make the same point about their own global and local methods, which expand "based on all the words in the query", in contrast to a thesaurus that expands individual words, where ambiguity is a problem. The experiments here apply the idea to the cosine thesaurus in the simplest way: a candidate's score is its average cosine with the query's terms. A candidate related to only one of them, in a sense the other terms do not support, scores lower.

For query 185, *experimental studies on panel flutter*, the ten best candidates by this score are *result*, *effect*, *number*, *investig*, *mach*, *made*, *from*, *pressur*, *were* and *theori*. The generic words *experiment* and *studi* dominate the average. Multiplying each candidate's score by its BM25 IDF demotes the generic candidates and gives *midplan*, *suscept*, *bai*, *psf*, *prone*, *unstress*, *aluminium*, *trend*, *transtabl* and *piston*, words much more specific to panel flutter.

**Example (the list that looks worse does better).** Each list is added to the query with weight 0.5 and scored with BM25. Without expansion, query 185's average precision is 0.784. With the generic list it rises to 0.818; with the specific list it falls to 0.721. The script's counts point to a reason. Some generic words occur in nearly all of the nine abstracts judged relevant (*pressur* in all nine, *number* and *mach* in eight), so they reinforce documents BM25 already ranked well: no relevant abstract moves more than three places. The ten specific words occur in 44 abstracts, of which only 6 are among the nine judged relevant, so the specific list can raise the other 38. A list that looks better to a reader is not necessarily better for a given query, which makes it hard to judge an expansion method from examples. It has to be measured on many queries.

## Global expansion on all of Cranfield

Measured on all 225 Cranfield queries, global expansion from the association thesaurus raised BM25's MAP of 0.307 to at most 0.320, and gained nothing on held-out queries. The experiment expands every query with the $n$ best candidates by similarity to the whole query, with and without the IDF factor. It scores documents with BM25 ($k_1 = 1.2$, $b = 0.75$, the IDF $\log(1 + (N - n_t + 0.5)/(n_t + 0.5))$ of [[comparing-ranking-models|Comparing Ranking Models]]), multiplying each added term's contribution by an expansion weight $w$. As there, BM25 alone has a mean average precision (MAP) of 0.307. In the table, $p$ is from a two-sided paired randomization test against BM25 with 20,000 random sign assignments (see [[significance-testing|Comparing Systems with Significance Tests]]), and "improved" and "harmed" count queries whose average precision rose or fell:

| Candidates scored by | Terms $n$ | Weight $w$ | MAP | Improved | Harmed | $p$ |
|---|---|---|---|---|---|---|
| similarity | 10 | 0.25 | 0.309 | 104 | 102 | 0.50 |
| similarity | 20 | 0.5 | 0.287 | 83 | 129 | 0.001 |
| similarity × IDF | 5 | 0.25 | 0.317 | 108 | 101 | 0.032 |
| similarity × IDF | 10 | 0.25 | 0.320 | 121 | 92 | 0.006 |
| similarity × IDF | 10 | 0.5 | 0.317 | 113 | 102 | 0.14 |
| similarity × IDF | 20 | 0.5 | 0.307 | 107 | 112 | 1.00 |

Without the IDF factor, no setting changed MAP significantly except the one that added twenty generic terms at weight 0.5, which did significant harm. With it, the best setting raised MAP from 0.307 to 0.320, the IDF playing the part of a penalty on words that occur everywhere.

Expanding each query term separately, with its own nearest neighbors, gave results like those of the plain similarity score. Each query term contributes its one, two or four nearest neighbors, so a query of five distinct terms gains about 5, 10 or 20 terms:

| Neighbors per query term | Weight $w$ | MAP | Improved | Harmed | $p$ |
|---|---|---|---|---|---|
| 1 | 0.25 | 0.305 | 100 | 113 | 0.73 |
| 1 | 0.5 | 0.305 | 96 | 120 | 0.75 |
| 2 | 0.25 | 0.311 | 107 | 103 | 0.41 |
| 2 | 0.5 | 0.301 | 94 | 123 | 0.40 |
| 4 | 0.25 | 0.308 | 106 | 109 | 0.81 |
| 4 | 0.5 | 0.283 | 85 | 134 | 0.003 |

No term-by-term setting differs significantly from BM25 except the last, which does significant harm.

**Choosing a setting fairly.** The best row of the first table was picked from eighteen settings (six for each of the three ways of choosing terms, with $n$ of 5, 10 or 20 and $w$ of 0.25 or 0.5), on the same queries it is reported on, so its 0.320 is an optimistic figure. To choose fairly, the queries were split as in Comparing Ranking Models into 112 development and 113 test queries, and the six IDF-weighted settings were compared on the development queries. The best of them ($n = 20$, $w = 0.25$) raised development MAP from 0.316 to 0.341. On the test queries it scored 0.297, the same as BM25's 0.297 to three decimals ($p = 0.93$). On held-out queries, global expansion from this thesaurus gained nothing.

{{figure: global-vs-local.svg | The change in average precision for each of the 225 queries, sorted. Left: ten IDF-weighted thesaurus terms added to BM25 at weight 0.25. Right: RM3 (10 feedback documents, 10 terms, original query weight 0.5) against the query likelihood ranking it starts from. Notice that the left panel is nearly symmetric, with 92 queries harmed for 121 improved, while on the right the improvements dominate, 152 to 61.}}

## Local expansion with relevance models

Local expansion answers the thesaurus's main weakness: it draws words from documents that the query itself retrieved, so the sense of each word is fixed by the query's whole context. [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]] measures a term-based version on top of BM25. The relevance model is the version built into the language modeling approach. It estimates a word distribution for the documents relevant to the query from the documents that query ranked highest.

### The relevance model

A relevance model is a word distribution for the documents relevant to a query, estimated without any judgments. Lavrenko and Croft (2001, §3.2.1) start from one assumption: the query words and the words of relevant documents are sampled independently from the same unknown unigram distribution. If that holds, the probability that a word is drawn along with the query words estimates its probability in the relevant documents, and that probability can be computed from document language models alone.

**The formal version.** Let $q_1, \dots, q_k$ be the query words, and let $D$ range over a set $\mathcal{R}$ of document language models, in practice those of the top-ranked documents. Suppose a document model $D$ is picked with probability $P(D)$, and the query words and one more word $w$ are drawn from it independently. Then

$$P(w, q_1, \dots, q_k) = \sum_{D \in \mathcal{R}} P(D)\, P(w \mid D) \prod_{i=1}^{k} P(q_i \mid D).$$

This is the first of the two estimation methods in Lavrenko and Croft's paper, which they call i.i.d. sampling (§3.2.1); in later literature it is commonly called RM1, and its mixture with the original query, below, RM3 (Chakraborty et al., 2020, §4.1). Their second method, conditional sampling, draws each query word from a document model chosen given $w$ (§3.2.2). They found it less sensitive to the choice of $\mathcal{R}$ and slightly better in effectiveness, and used it in all their experiments (§3.2.3). RM3 starts from the first method, which is the one derived here. The product is the query likelihood $P(q \mid D)$. The relevance model is the conditional probability of $w$ given the query words, which takes three steps.

1. *The probability of the query words alone.* Summing the joint probability over every word $w$ in the vocabulary, and using $\sum_w P(w \mid D) = 1$ for each document model, gives $P(q_1, \dots, q_k) = \sum_{D \in \mathcal{R}} P(D)\, P(q \mid D)$.
2. *Divide.* $P(w \mid q_1, \dots, q_k) = \frac{P(w, q_1, \dots, q_k)}{P(q_1, \dots, q_k)} = \frac{\sum_{D} P(D)\, P(w \mid D)\, P(q \mid D)}{\sum_{D'} P(D')\, P(q \mid D')}$.
3. *Take the prior to be uniform.* With $P(D) = 1/\lvert \mathcal{R} \rvert$ for every document, the prior cancels from the numerator and the denominator.

The relevance model is therefore

$$P(w \mid R) = \sum_{D \in \mathcal{R}} P(w \mid D)\, \frac{P(q \mid D)}{\sum_{D' \in \mathcal{R}} P(q \mid D')},$$

an average of the top documents' word distributions, each weighted by its share of the query likelihood. This is the form Abdul-Jaleel et al. (2004, eq. 2) use. The weights are positive and sum to 1, and each $P(\cdot \mid D)$ sums to 1 over the vocabulary, so $P(\cdot \mid R)$ is a probability distribution. A document that matches the query strongly contributes most of its vocabulary. The formula also shows what the relevance model does not do: it weights a word by how common it is in the top documents, not by how much more common it is there than in the collection, so words common throughout the collection can rank high. The worked problems compute a relevance model in exact fractions for two short documents. The clarity score of [[query-performance-prediction|Query Performance Prediction]] measures how far a distribution of this form, estimated from all documents that contain a query term, departs from the collection's, to predict how well the query will be answered.

### RM3: keeping the original query

The relevance model replaces the query entirely. Lavrenko and Croft (2001, §5) call their method, "from a traditional IR perspective", "a massive query expansion technique", and note that it "completely replaces the original query with a distribution over the entire vocabulary." The variant run as UMassBaseRM3 at TREC 2004 keeps the original query (Abdul-Jaleel et al., 2004, §3.1.4 and §3.6). It truncates the relevance model to its $m$ most probable words, renormalizes it, and mixes it with the query's own maximum likelihood model:

$$P(w \mid q') = \alpha\, P_{\mathrm{mle}}(w \mid q) + (1 - \alpha)\, P(w \mid R),$$

where $\alpha$ is the weight of the original query (Abdul-Jaleel et al. write $\lambda$ for the weight of the relevance model, so $\alpha = 1 - \lambda$). Documents are then ranked by $\sum_w P(w \mid q') \log P(w \mid d)$, the negative cross entropy of the document model under the query model, which is query likelihood with the query's words replaced by a weighted distribution. Abdul-Jaleel et al. rank by the Kullback–Leibler divergence from the query model (their eq. 1), as [[language-models-for-retrieval|Language Models for Retrieval]] describes; the divergence equals the cross entropy minus the query model's entropy, which is the same for every document, so ranking by the smallest divergence gives the same order.

**RM3 with $\alpha = 1$ is query likelihood.** With $\alpha = 1$ the expanded model is the query's own. The maximum likelihood model of a query of $n$ words gives word $w$ the probability $c(w, q)/n$, where $c(w, q)$ is the number of times $w$ occurs in the query. Then

$$\sum_w P_{\mathrm{mle}}(w \mid q) \log P(w \mid d) = \frac{1}{n}\sum_w c(w, q) \log P(w \mid d) = \frac{1}{n}\sum_{i=1}^{n} \log P(q_i \mid d) = \frac{1}{n} \log P(q \mid d),$$

because a word that occurs $c(w, q)$ times contributes its logarithm that many times to the sum over query positions. Dividing by the constant $n$ does not change the order of the documents. The script confirms it on Cranfield: among the documents that contain a query term, RM3 with $\alpha = 1$ returns the same top 100 as query likelihood for all 225 queries.

**Steps for a builder.** Rank with query likelihood; take the top $k$ documents; compute $P(w \mid R)$ from their smoothed models, weighted by their normalized query likelihoods; keep the $m$ most probable words and renormalize; mix with the query's own model at weight $\alpha$; rank again. The script computes the relevance model over the words that occur in the $k$ feedback documents, with Dirichlet-smoothed document models. Abdul-Jaleel et al.'s baseline RM3 run on a TREC collection used 50 feedback documents, kept the 200 most probable words with a minimum probability of 0.001, gave the original query a weight of 0.6 and smoothed with $\mu = 1000$ (§3.6); on Cranfield's short abstracts, every setting in the table below, with 5 or 10 documents and 10 or 20 words, improved on query likelihood.

### Relevance models on queries 185 and 180

The runs below use Dirichlet smoothing with $\mu = 200$, the setting chosen on the development queries in [[language-models-for-retrieval|Language Models for Retrieval]], 10 feedback documents, 10 relevance-model terms and $\alpha = 0.5$. For query 185, the relevance model's ten most probable words, with probabilities rounded to four decimals, are *panel* (0.0421), *flutter* (0.0277), *were* (0.0225), *effect* (0.0146), *buckl* (0.0145), *studi* (0.0117), *experiment* (0.0114), *mach* (0.0108), *3* (0.0103) and *us* (0.0102).

The relevance model returns the query's own terms near the top and reorders them: *panel* and *flutter* now outweigh *experiment* and *studi*, because the top documents use them far more. It also adds *buckl* (buckling, a related failure of thin panels) and words that say nothing about panel flutter: *were*, *3* and *us*. The ten probabilities sum to 0.1757, so after truncation and renormalization *panel* holds $0.0421/0.1757 = 0.240$ of the relevance model. Each of the four query words has $1/4$ in the query's own model. After mixing, *panel* has $0.5 \times 0.25 + 0.5 \times 0.240 = 0.245$ and *flutter* 0.204, against 0.158 and 0.157 for *studi* and *experiment*. Average precision rises from 0.774 under query likelihood to 0.834.

For query 180, the relevance model's top words include *h*, *height*, *equat*, *constant*, *orbit*, *perige* and *air*, and average precision rises from 0.387 to 0.455. The thesaurus, scoring candidates against the whole query, also proposed *perige*, *orbit* and *satellit* for query 180, and at the figure's setting (ten IDF-weighted terms at weight 0.25) it raised BM25's average precision for the query from 0.392 to 0.500. On this query the two sources agree, and the global one gained more. They part on averages: on held-out queries only RM3 kept a gain.

### Relevance models on all 225 Cranfield queries

Every RM3 setting tried improved on query likelihood by more than 0.035 in MAP, and a setting chosen on development queries kept its gain on the test queries. Results on all 225 queries, against query likelihood ($\mu = 200$, MAP 0.284) and against BM25 (MAP 0.307), with $p$ from the same randomization test:

| Feedback documents | Terms $m$ | Original weight $\alpha$ | MAP | Improved / harmed vs. QL | $p$ vs. BM25 |
|---|---|---|---|---|---|
| 10 | 10 | 0.5 | 0.330 | 152 / 61 | < 0.001 |
| 10 | 20 | 0.5 | 0.333 | 165 / 50 | < 0.001 |
| 5 | 10 | 0.5 | 0.331 | 155 / 60 | < 0.001 |
| 10 | 10 | 0.7 | 0.321 | 163 / 49 | 0.019 |
| 10 | 10 | 0.3 | 0.323 | 139 / 77 | 0.054 |

Against query likelihood, $p < 0.001$ for every setting. The first setting, fixed in advance, takes query likelihood from below BM25 to above it, and above the 0.324 of term-based pseudo-relevance feedback on BM25 in [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]]. Chosen on the 112 development queries ($m = 20$), RM3 reached 0.328 on the 113 test queries, against 0.284 for query likelihood and 0.297 for BM25 ($p < 0.001$ for both). Unlike global expansion, the gain survives on held-out queries. Xu and Croft (1996, §1) recall that results with local feedback on small test collections were not promising, and that more recent results on TREC indicated it can be effective; on Cranfield, a small collection, these settings of RM3 helped.

**Example (a larger average gain is not a safe one).** RM3 does not improve every query. Even the setting with the highest MAP harmed 50 of the 225 queries, and under the default setting in the figure the worst loss exceeds 0.2 in average precision. The query drift described in [[pseudo-relevance-feedback|Pseudo-Relevance Feedback]] applies to relevance models as well: the relevance model is estimated from the top documents, so if they are about the wrong subject, so is the expansion. RM3's gains are larger on average, not free of risk.

## Why local expansion beat global expansion on Cranfield

Xu and Croft (1996) compared the two families and concluded, in their abstract, that "although global analysis has some advantages, local analysis is generally more effective." Their global method was Phrasefinder, which ranks noun-group concepts by the words found near them across the whole collection (§2); their local method was local context analysis. Against an unexpanded baseline, they report Phrasefinder 7.8% better on TREC3 and 3.4% better on TREC4, and local context analysis with the top 100 passages 23.3% and 23.5% better, with Phrasefinder hurting the high-precision end of the ranking on both (§5, Tables 4 and 5). They traced one Phrasefinder failure: for a query about DNA testing and criminal defendants, it added *oil spill*, which co-occurs with many of the query's words but not with *DNA*, the one that mattered (§5).

The Cranfield results agree with their conclusion. The traces on this page suggest three reasons, which are this site's reading of one collection, not a measured cause:

- **Context.** A global neighbor list is the same for every query. It cannot tell that *model* in a query about mathematical models is not the *model* of a wind tunnel. Local feedback draws from documents that already match the query as a whole.
- **Generality.** Cosine over documents ranks frequent words highly, and the IDF correction helped only in part. A relevance model weights words by how strongly the documents that contain them match the query.
- **Redundancy.** Global neighbors tend to co-occur with the query terms in documents already retrieved, as *flutter* and *panel* do.

The relevance model has a generality problem of its own, which the query 185 trace shows with *were* and *us*: it favors what the top documents share, whether or not that is their subject. How much those words cost on Cranfield was not measured separately.

The textbook's overall judgment is consistent with this: query expansion with thesauri "is less successful than relevance feedback, though it may be as good as pseudo relevance feedback" (Manning, Raghavan and Schütze, 2008, §9.2.3). Here, on one small collection, an automatic thesaurus did worse than pseudo-relevance feedback. A manual, domain-specific thesaurus, which Cranfield lacks, was not tested. Global methods keep advantages of their own. They need no first retrieval and no input from the searcher (§9.2.2); their words can be shown to a searcher and understood (§9.2.3); and Xu and Croft (1996, §2) describe Phrasefinder as "relatively robust in that average performance of queries tends to improve" and as a thesaurus-like resource for browsing, while noting that individual queries "can be significantly degraded."

## Embeddings and document expansion

Later work kept the problem and changed the source of related words. Dense word vectors, such as those of word2vec and GloVe, place words with similar contexts close together, which makes them an automatic thesaurus of a newer kind. Diaz, Mitra and Craswell (2016) found that, for query expansion on two TREC newswire collections and a web collection (§5.1), embeddings trained on documents related to the query's topic significantly outperformed embeddings trained globally in every condition they tested (§6). They present this as a case of the wider evidence "that global methods underperform local methods for information retrieval" (§1), the comparison this page measured with an association thesaurus.

Instead of adding words to the query, [[learned-sparse-retrieval|words can be added to documents]] when they are indexed. Nogueira, Yang, Lin and Cho (2019, §3) trained a sequence-to-sequence transformer on pairs of queries and relevant documents to predict queries a document is likely to answer, appended ten predicted queries to each document, and indexed the expanded documents for BM25. On MS MARCO and TREC CAR, document expansion improved BM25, while RM3 query expansion hurt on both datasets, a result the authors call "somewhat surprising" and attribute, as likely, to both tasks being precision oriented (§5). The expansion is paid for once, at indexing time, rather than on every query.

In a conversation the missing words are often in earlier turns, and [[conversational-query-rewriting|Rewriting Questions in a Conversation]] expands or rewrites a follow-up question with them. A language model can also write the added text: HyDE generates a hypothetical answer and averages its dense vector with the query's, which [[retrieval-in-a-loop|Retrieval in a Loop]] proves is score fusion of ordinary dense rankings, query expansion by generated text.

## Terms used on this page

- **Query expansion**: adding words to a query that the searcher did not type.
- **Global expansion**: expansion from a resource prepared before the query is seen, such as a thesaurus or a query log.
- **Local expansion**: expansion from the documents retrieved for the query itself.
- **Controlled vocabulary**: a list in which editors assign each concept one canonical term.
- **Association thesaurus**: a thesaurus computed from co-occurrence in the collection; here, the cosine between term rows of a weighted term-document matrix.
- **Relevance model**: an estimate of the word distribution of the documents relevant to a query, here the top documents' word distributions averaged by their shares of the query likelihood.
- **RM3**: a relevance model truncated to its most probable words and mixed with the query's own maximum likelihood model.
- **Query drift**: expansion that moves the query toward the subject of nonrelevant top documents.
- **Document expansion**: adding words to documents at indexing time instead of to queries.

## Worked problems

Problem 1 is adapted from Exercise 9.7 of Manning, Raghavan and Schütze (2008), answered in general and then checked on the four Arctic sentences of [[inverted-index|The Inverted Index]]. Problem 2 is adapted from the same book's Example 12.3 (§12.2.2), with a different smoothing weight and a relevance model as the question, and Problem 3 uses this page's trace of query 185. The script `tools/experiments/cranfield/qe_example.py` checks every number.

**Problem 1 (a Boolean co-occurrence matrix, adapted from Manning, Raghavan and Schütze (2008), Exercise 9.7).** In the thesaurus construction $C = AA^{\mathsf{T}}$, suppose $A$ is Boolean. The book says "a Boolean cooccurrence matrix"; we read it as the term-document incidence matrix: $A_{t,d} = 1$ if term $t$ occurs in document $d$ and 0 otherwise, with no normalization. Find what the entries of $C$ are.

*Solution.* By the definition of the product, $C_{u,v} = \sum_d A_{u,d} A_{v,d}$. Each summand is 1 when both $u$ and $v$ occur in document $d$ and 0 otherwise. So $C_{u,v}$ is the number of documents in which $u$ and $v$ both occur, and the diagonal entry $C_{u,u}$ is the number of documents containing $u$, its document frequency. $C$ is a matrix of co-occurrence counts.

For a check, take four terms of the Arctic sentences. *Arctic* occurs in sentences 1, 2 and 4; *climat* in 1, 2 and 3; *seabird* in 2 and 4; *warm* in 1 and 2. Then

$$A = \begin{pmatrix} 1 & 1 & 0 & 1 \\ 1 & 1 & 1 & 0 \\ 0 & 1 & 0 & 1 \\ 1 & 1 & 0 & 0 \end{pmatrix}, \qquad C = AA^{\mathsf{T}} = \begin{pmatrix} 3 & 2 & 2 & 2 \\ 2 & 3 & 1 & 2 \\ 2 & 1 & 2 & 1 \\ 2 & 2 & 1 & 2 \end{pmatrix},$$

with rows and columns in the order *arctic*, *climat*, *seabird*, *warm*. The diagonal holds the document frequencies 3, 3, 2, 2. The entry for *climat* and *seabird* is 1, because only sentence 2 contains both.

Raw counts favor frequent terms: *arctic* co-occurs twice with each of the other three, and the counts cannot say which of them it resembles most. Normalizing each row to length 1 first, as the construction on this page does, turns the counts into cosines. *Arctic* and *warm* then score $\frac{2}{\sqrt{3}\sqrt{2}} = 0.816$, and *arctic* and *climat* $\frac{2}{\sqrt{3}\sqrt{3}} = 0.667$: *warm* occurs only where *arctic* does, so it is the closer neighbor although the raw counts are equal.

**Problem 2 (a relevance model in exact fractions, adapted from Manning, Raghavan and Schütze (2008), Example 12.3).** A collection has two documents of eight words each: $d_1$ = *xyzzy reports a profit but revenue is down* and $d_2$ = *quorus narrows quarter loss but revenue decreases further*. Document models are smoothed with weight $\tfrac34$ on the document and $\tfrac14$ on the collection, $P(w \mid d) = \tfrac34\,\frac{c(w, d)}{8} + \tfrac14\,\frac{c(w, \text{collection})}{16}$. For the query *revenue down*, compute the relevance model from both documents, and the RM3 query model with $m = 2$ and $\alpha = \tfrac12$.

*Solution.* *Revenue* occurs once in each document and twice in the collection, so $P(\text{revenue} \mid d_1) = P(\text{revenue} \mid d_2) = \tfrac34 \cdot \tfrac18 + \tfrac14 \cdot \tfrac{2}{16} = \tfrac{3}{32} + \tfrac{1}{32} = \tfrac18$. *Down* occurs once, in $d_1$: $P(\text{down} \mid d_1) = \tfrac34 \cdot \tfrac18 + \tfrac14 \cdot \tfrac1{16} = \tfrac{6}{64} + \tfrac{1}{64} = \tfrac{7}{64}$ and $P(\text{down} \mid d_2) = \tfrac34 \cdot 0 + \tfrac14 \cdot \tfrac1{16} = \tfrac1{64}$. The query likelihoods are

$$P(q \mid d_1) = \tfrac18 \cdot \tfrac{7}{64} = \tfrac{7}{512}, \qquad P(q \mid d_2) = \tfrac18 \cdot \tfrac{1}{64} = \tfrac{1}{512},$$

so the documents' weights are $\tfrac{7}{8}$ and $\tfrac18$. Every word falls into one of three cases:

| Words | $P(w \mid d_1)$ | $P(w \mid d_2)$ | $P(w \mid R) = \tfrac78 P(w \mid d_1) + \tfrac18 P(w \mid d_2)$ |
|---|---|---|---|
| *but*, *revenue* (in both documents) | $\tfrac18$ | $\tfrac18$ | $\tfrac18$ |
| the six other words of $d_1$, *down* among them | $\tfrac{7}{64}$ | $\tfrac{1}{64}$ | $\tfrac{49}{512} + \tfrac{1}{512} = \tfrac{25}{256}$ |
| the six other words of $d_2$ | $\tfrac{1}{64}$ | $\tfrac{7}{64}$ | $\tfrac{7}{512} + \tfrac{7}{512} = \tfrac{7}{256}$ |

The probabilities sum to $2 \cdot \tfrac{32}{256} + 6 \cdot \tfrac{25}{256} + 6 \cdot \tfrac{7}{256} = \tfrac{64 + 150 + 42}{256} = 1$, as they must. The two most probable words are *but* and *revenue*, with $\tfrac18 = \tfrac{32}{256}$ each, ahead of *down* and the other words of $d_1$ at $\tfrac{25}{256}$, which renormalize to $\tfrac12$ each. The query's own model gives *revenue* and *down* $\tfrac12$ each. Mixing with $\alpha = \tfrac12$:

$$P(\text{revenue} \mid q') = \tfrac12 \cdot \tfrac12 + \tfrac12 \cdot \tfrac12 = \tfrac12, \qquad P(\text{down} \mid q') = \tfrac12 \cdot \tfrac12 = \tfrac14, \qquad P(\text{but} \mid q') = \tfrac12 \cdot \tfrac12 = \tfrac14.$$

The expansion term is *but*, a word with no bearing on the query. It ranks first in the relevance model because it is in both documents, and a relevance model favors what the top documents have in common, whether or not that is their subject. *Down*, the word that separates the documents, ends with a smaller share of the relevance model than *but*, and the truncation to two words drops it from the relevance model's part of the mixture. Query 185's relevance model contains words of the same kind, *were* and *us*.

**Problem 3 (the RM3 weights of query 185).** The relevance model's ten most probable words for query 185 are listed above with their probabilities. Compute the weight of *flutter*, of *experiment* and of *buckl* in the RM3 query model with $\alpha = 0.5$.

*Solution.* The ten probabilities sum to 0.1757, so the truncated and renormalized relevance model gives *flutter* $0.0277/0.1757 = 0.158$, *experiment* $0.0114/0.1757 = 0.065$ and *buckl* $0.0145/0.1757 = 0.083$. The query has four distinct words, each with probability $0.25$ in its own model, and *buckl* is not one of them. Mixing:

- *flutter*: $0.5 \times 0.25 + 0.5 \times 0.158 = 0.204$;
- *experiment*: $0.5 \times 0.25 + 0.5 \times 0.065 = 0.157$;
- *buckl*: $0.5 \times 0 + 0.5 \times 0.083 = 0.041$.

All of the expanded query's weights sum to 1: the four query words hold $0.245 + 0.204 + 0.158 + 0.157 = 0.764$ and the six added words the remaining 0.236. An added word such as *buckl* carries about a fifth of the weight of *flutter*, so the original query still dominates the ranking.

## What makes an added word useful

An added word helps a query when the documents it raises are more often relevant than the ones it displaces; how closely it is related to the query's words is only a proxy for that. That reading is this site's, and the examples on this page are consistent with it. For query 185 the specific words were strongly associated with panel flutter, but 38 of the 44 abstracts containing any of them are not among the nine judged relevant, and average precision fell; the generic words only reordered documents BM25 already ranked well. A thesaurus computed from co-occurrence proposes words by their relation to the query's words across the whole collection: it offered *made* and *from*, needed IDF to demote them, and, although it found the right words for query 180, on held-out Cranfield queries it gained nothing on average. The relevance model takes its words from the documents the query itself ranked highest, and on Cranfield it kept its gain on held-out queries. *But* topped Problem 2 because it is in both documents, so it raises neither above the other; and RM3, whose words are only as good as its top documents, still harmed 61 of the 225 queries.

[[implementing-bm25|Implementing BM25]] shows how BM25, the baseline of every comparison here and the ranking the thesaurus expanded, is computed efficiently, and how far the formulas that different systems call "BM25" agree. [[query-performance-prediction|Query Performance Prediction]] tests whether a predictor of a query's difficulty can decide which queries to expand by pseudo-relevance feedback, and finds on Cranfield that no gate it tried beats always expanding in a majority of 30 random splits. [[learned-sparse-retrieval|Learned Sparse Retrieval]] develops document expansion with learned models, and [[retrieval-in-a-loop|Retrieval in a Loop]] expansion by text that a language model writes.

## References

- Abdul-Jaleel, N., Allan, J., Croft, W. B., Diaz, F., Larkey, L., Li, X., Smucker, M. D., and Wade, C. (2004). UMass at TREC 2004: Novelty and HARD. In *Proceedings of TREC 2004*.
- Blair, D. C., and Maron, M. E. (1985). An evaluation of retrieval effectiveness for a full-text document-retrieval system. *Communications of the ACM*, 28(3), 289–299. Cited from Manning, Raghavan and Schütze (2008).
- Chakraborty, A., Ganguly, D., Caputo, A., and Jones, G. J. F. (2020). Kernel density estimation based factored relevance model for multi-contextual point-of-interest recommendation. arXiv:2006.15679. Version 2 (25 November 2021).
- Diaz, F., Mitra, B., and Craswell, N. (2016). Query expansion with locally-trained word embeddings. In *Proceedings of ACL 2016*, 367–377.
- Jones, R., Rey, B., Madani, O., and Greiner, W. (2006). Generating query substitutions. In *Proceedings of WWW 2006*, 387–396.
- Lavrenko, V., and Croft, W. B. (2001). Relevance-based language models. In *Proceedings of SIGIR 2001*, 120–127.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 9 (introduction, §§9.2.2, 9.2.3 and 9.3, Exercise 9.7) and §12.2.2 (Example 12.3). Cambridge University Press. Online edition (2009); quotations and the exercise number follow it.
- Nogueira, R., Yang, W., Lin, J., and Cho, K. (2019). Document expansion by query prediction. arXiv:1904.08375. Version 2 (25 September 2019).
- Qiu, Y., and Frei, H.-P. (1993). Concept based query expansion. In *Proceedings of SIGIR 1993*, 160–169. Abstract only.
- Sparck Jones, K. (1971). *Automatic Keyword Classification for Information Retrieval*. Butterworths. Cited from Xu and Croft (1996).
- Swanson, D. R. (1988). Historical note: Information retrieval and the future of an illusion. *Journal of the American Society for Information Science*, 39(2), 92–98. Cited from Manning, Raghavan and Schütze (2008).
- Voorhees, E. M. (1994). Query expansion using lexical-semantic relations. In *Proceedings of SIGIR 1994*, 61–69. Abstract only.
- Xu, J., and Croft, W. B. (1996). Query expansion using local and global document analysis. In *Proceedings of SIGIR 1996*, 4–11.
