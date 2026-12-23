---
title: Language Models for Retrieval
summary: Ranking documents by the probability that a language model estimated from each document generates the query. The unigram document model and the query likelihood model on Manning, Raghavan and Schütze's two-document example; why the unsmoothed model is Boolean AND; Jelinek–Mercer and Dirichlet smoothing, and the derivation showing that smoothing supplies an IDF-like weight and length normalization; Cranfield query 185 scored by hand against BM25; smoothing swept on all 225 Cranfield queries, where query likelihood trails BM25; where relevance sits in the model; ranking by Kullback–Leibler divergence; extensions; four worked problems.
tags: information retrieval, probabilistic models, language models, ranking
parent: probabilistic-retrieval
---

Query likelihood ranks documents by the probability that a unigram language model estimated from each one generates the query. Unsmoothed, it ranks only documents containing every query term, like Boolean AND, and returns nothing for 216 of 225 Cranfield queries (MAP 0.010). Smoothing with the collection model removes the zeros and also supplies an IDF-like weight and length normalization. On all 225 queries the best Dirichlet ($\mu$ of 200 to 300) and Jelinek–Mercer (document weight 0.2 to 0.3) settings reach MAP 0.284, against 0.307 for BM25 with default settings; $\mu = 2000$, typical of the best values on TREC collections, gives 0.266. Limits: settings were tuned on the reported queries (held out, 0.284 against 0.297); Cranfield is one small collection of abstracts; TREC experiments report query likelihood matching or beating BM25.

A common piece of advice for writing a query is to think of words that a relevant document would contain (Manning, Raghavan and Schütze, 2008, chapter 12, p. 237). Cranfield query 185 asks for *experimental studies on panel flutter*. Abstract 856, one of the nine abstracts judged relevant to it, uses *panel* 16 times and *flutter* 11 times among its 172 tokens after processing: read as a sample of text, it is a likely source of those words. [[okapi-bm25|Okapi BM25]] ranks the abstracts for the query another way, by estimating term by term how much an occurrence says about relevance. The language modeling approach takes the advice literally and ranks each abstract by how probable it makes the query.

The **language modeling approach** to retrieval estimates a *language model*, a probability distribution over strings of words, from each document, and ranks documents by the probability that the document's model generates the query; its basic form is the **query likelihood model** (Manning, Raghavan and Schütze, 2008, §12.2.1). What a query term counts for then follows from how a document's probabilities are estimated. Croft, Metzler and Strohman (2010, §7.3.1, p. 260) summarize: "The problem of coming up with effective term weights is replaced by probability estimation". Ponte and Croft (1998) presented the first experiments with it (Manning, Raghavan and Schütze, 2008, §12.2.3). The textbook calls estimating the document model, "such as choices of how to smooth it effectively", the major issue (§12.3, p. 249). **Smoothing** is the adjustment of a document's estimates for words it does not contain, and the textbook records that its role "was not clear when the models were first proposed" and is now understood to be "essential to the good properties of the models" (§12.2.2, pp. 245–246).

This page assumes Bayes' rule and smoothed estimates from [[probability-for-information-retrieval|Probability for Information Retrieval]], the ranking function of [[okapi-bm25|Okapi BM25]], and the Cranfield setup of [[comparing-ranking-models|Comparing Ranking Models]]. It is the home of the unigram document language model, the query likelihood model, Jelinek–Mercer and Dirichlet smoothing, the rank-equivalent form of the smoothed score, and ranking by Kullback–Leibler divergence; [[query-expansion|Query Expansion]] builds its relevance models on these definitions. It follows Manning, Raghavan and Schütze (2008, chapter 12), Zhai and Lafferty (2001; 2004) and Croft, Metzler and Strohman (2010, §7.3). The Cranfield numbers are computed by `tools/experiments/cranfield/lm_example.py`, and the figure is drawn by `tools/figures/language-models-for-retrieval.py`.

## A document as a source of words

A document can be treated as a bag from which words are drawn at random, with replacement. Abstract 856, one of the nine abstracts relevant to Cranfield query 185, has 172 tokens after stop words are removed and the rest stemmed, and 16 of them are *panel*. Drawing one token at random from it gives *panel* with probability $16/172 \approx 0.093$. A **unigram language model** is exactly this: a probability $P(t \mid M_d)$ for each term $t$ of the vocabulary, summing to 1, where $M_d$ names the model estimated from document $d$. "Unigram" means each word is drawn independently of the words before it, so the probability of a sequence is the product of the probabilities of its words (Manning, Raghavan and Schütze, 2008, §12.1.2).

Under that independence assumption, word order does not matter, and the model is a multinomial distribution over the bag of words (§12.1.3). The textbook notes that, for unigram models, the name "language model" could be viewed as "historical rather than necessary" (§12.1.3, p. 241). Richer models condition each word on the previous one or two, but most language modeling work in retrieval has used unigram models (§12.1.2, p. 240). The textbook gives a reason in terms of data: a retrieval language model is frequently estimated from a single document, so there is little text to estimate anything richer from, and losses from data sparseness "tend to outweigh any gains from richer models" (pp. 240–241). Unigram models are used for the rest of this page.

The simplest estimate is the **maximum likelihood estimate** (MLE): the term's relative frequency in the document,

$$\hat P_{\mathrm{mle}}(t \mid M_d) = \frac{\mathit{tf}_{t,d}}{L_d},$$

where $\mathit{tf}_{t,d}$ is the number of times $t$ occurs in $d$ and $L_d$ is the number of tokens in $d$ (§12.2.2, eq. 12.9). [[maximum-likelihood-estimation|Maximum Likelihood Estimation]] derives estimates of this kind, and treats the case that matters below, an estimate of exactly zero.

## The query likelihood model

A ranking should order documents by how likely each is to be what the searcher wants. The textbook frames this as ranking by $P(d \mid q)$ and applies Bayes' rule (Manning, Raghavan and Schütze, 2008, §12.2.1, p. 242):

$$P(d \mid q) = \frac{P(q \mid d)\, P(d)}{P(q)}.$$

The denominator $P(q)$ is the same for every document and can be dropped. The prior $P(d)$ could encode evidence that a document is generally useful, such as its authority or recency (p. 243). With a uniform prior it drops out too, and documents are ranked by $P(q \mid d)$, the probability of the query under the document's model. This is the **query likelihood model**. With a unigram model, the query's probability is a product over its tokens:

$$P(q \mid M_d) = \prod_{t \in q} P(t \mid M_d).$$

A query term that appears twice contributes its probability twice. The multinomial coefficient, which counts the orders in which the query's words could have been drawn, is $L_q! \big/ \prod_t \mathit{tf}_{t,q}!$ for a query of $L_q$ tokens. It is built only from the query's own counts, so it is the same for every document and is ignored (§12.2.1, eq. 12.8).

The textbook's justification is a story about the searcher: "the user has a prototype document in mind, and generates a query based on words that appear in this document" (p. 243). Ranking by $P(q \mid d)$ then ranks documents by how plausibly each is that document.

Ponte and Croft's original model was slightly different: it treated each vocabulary term as present or absent in the query, a multiple-Bernoulli model in the manner of the [[bernoulli-naive-bayes|Bernoulli event model]]. The multinomial version, developed in several papers of 1998 and 1999 and described by Miller, Leek and Schwartz (1999) as a hidden Markov model, became standard in most later work (Manning, Raghavan and Schütze, 2008, §12.2.3, p. 246; Croft, Metzler and Strohman, 2010, chapter 7, References and Further Reading, p. 293). The textbook also points out that the multinomial query likelihood model is a [[naive-bayes|multinomial Naive Bayes]] model in which every document is its own class (§12.2.1, p. 243).

### The textbook's two-document example

Manning, Raghavan and Schütze (2008, §12.2.2, Example 12.3, p. 246) use two one-line documents:

- $d_1$: *Xyzzy reports a profit but revenue is down*
- $d_2$: *Quorus narrows quarter loss but revenue decreases further*

Each has 8 tokens, so the collection has 16. The query is *revenue down*. By maximum likelihood, $P(\textit{revenue} \mid M_{d_1}) = 1/8$ and $P(\textit{down} \mid M_{d_1}) = 1/8$, so $P(q \mid M_{d_1}) = 1/64$.

**Example (one missing word).** The maximum likelihood model gives $d_2$ a probability of zero. The word *down* does not occur in $d_2$, so $P(\textit{down} \mid M_{d_2}) = 0$, and one zero factor makes the whole product zero. The document is about revenue *decreasing*, which a reader would count as relevant to *revenue down*, and the model rules it out entirely.

## Without smoothing, query likelihood is Boolean AND

Under the maximum likelihood estimate, any document missing any query term receives probability zero. Query likelihood then has what Manning, Raghavan and Schütze (2008, §12.2.2, p. 244) call "a strict conjunctive semantics": only documents containing every query term are ranked at all. That is [[boolean-model|Boolean AND]] with a ranking of the survivors.

Cranfield query 185 shows the effect on a real collection. After processing, its terms are *experiment*, *studi*, *panel* and *flutter*. Only 2 of the 1,400 abstracts contain all four. Both are relevant, so they occupy ranks 1 and 2, and the other seven relevant abstracts are not retrieved; average precision is $(1 + 1)/9 = 0.222$. Over all 225 Cranfield queries, the unsmoothed model returns nothing for 216, and its mean average precision (MAP) is 0.010. Boolean AND in [[comparing-ranking-models|Comparing Ranking Models]] also returns nothing for those 216 queries, as it must, since both retrieve exactly the documents that contain every query term. The two MAPs agree to three decimals (0.0098 and 0.0102) but not exactly, because Boolean AND lists those documents in document order and query likelihood ranks them; the script finds average precision different on two queries.

The textbook treats the zeros as only part of the problem. It leaves open whether conjunctive matching is bad for a searcher, calling that partly a human-computer interface question, but the estimates of words that do occur are poor as well: a word that occurs once in a document has its probability "normally overestimated, since their one occurrence was partly by chance" (p. 244). It then makes a stronger point: smoothing "actually implements major parts of the term weighting component", and "an unsmoothed model works badly because it lacks parts of the term weighting component" (p. 244). The derivation in Smoothing supplies term weighting and length normalization, below, shows how.

## Smoothing with the collection model

The repair for zero estimates is to borrow probability from the collection as a whole. The **collection model** $M_c$ is the relative frequency of each term across all documents:

$$P(t \mid M_c) = \frac{\mathit{cf}_t}{T},$$

where $\mathit{cf}_t$ is the collection frequency of $t$ (its total number of occurrences) and $T$ is the total number of tokens. The textbook's principle is that a term absent from a document should be possible in a query, with a probability "somewhat close to but no more likely than would be expected by chance from the whole collection" (Manning, Raghavan and Schütze, 2008, §12.2.2, p. 245).

**Jelinek–Mercer smoothing** mixes the two models with a fixed weight $\lambda$ between 0 and 1 (§12.2.2, eq. 12.10):

$$P(t \mid d) = \lambda\, \hat P_{\mathrm{mle}}(t \mid M_d) + (1 - \lambda)\, P(t \mid M_c).$$

Here $\lambda$ is the weight on the document, as in the textbook. Zhai and Lafferty (2004, §3, eq. 10) write the same mixture with $\lambda$ on the collection, so their $\lambda$ is our $1 - \lambda$. A smaller document weight means more smoothing. ([[nearest-neighbor-language-models|Nearest Neighbor Language Models]] mix two next-token distributions with a fixed weight in the same way.)

**Dirichlet smoothing** treats the collection model as a prior and the document's counts as evidence (Manning, Raghavan and Schütze, 2008, §12.2.2, eq. 12.11; Zhai and Lafferty, 2004, §3, eq. 12):

$$P(t \mid d) = \frac{\mathit{tf}_{t,d} + \mu\, P(t \mid M_c)}{L_d + \mu}.$$

The parameter $\mu > 0$ acts as a number of imaginary tokens, distributed in proportion to the collection model and added to the document before its relative frequencies are taken. A larger $\mu$ means more smoothing (§12.2.2, p. 246). It is the same idea as the add-one smoothing of [[naive-bayes|Naive Bayes]], with a nonuniform prior. [[probability-for-information-retrieval|Probability for Information Retrieval]] derives that kind of estimate from a Beta prior; the Dirichlet distribution is the Beta's generalization to many outcomes, and the derivation carries over.

**Where the Dirichlet estimate comes from.** Let $\theta_t$ be the document model's unknown probability of term $t$, with $\sum_t \theta_t = 1$. Take as prior a Dirichlet density proportional to $\prod_t \theta_t^{a_t - 1}$ with $a_t = \mu\, P(t \mid M_c)$, so that the pseudo-counts $a_t$ total $\mu$. The document's tokens, drawn independently, have probability proportional to $\prod_t \theta_t^{\mathit{tf}_{t,d}}$. By Bayes' rule the posterior is proportional to the product of the two, $\prod_t \theta_t^{\mathit{tf}_{t,d} + a_t - 1}$, which is again a Dirichlet density, with each count added to its pseudo-count. The mean of coordinate $t$ of a Dirichlet density with parameters $b_t$ is $b_t / \sum_s b_s$. The density is $\prod_s \theta_s^{b_s - 1} / B(\mathbf b)$ with normalizing constant $B(\mathbf b) = \prod_s \Gamma(b_s) / \Gamma(\sum_s b_s)$, so multiplying by $\theta_t$ and integrating gives $E[\theta_t] = B(\mathbf b + \mathbf e_t)/B(\mathbf b)$, where $\mathbf e_t$ adds 1 to coordinate $t$ only; since $\Gamma(x + 1) = x\,\Gamma(x)$, the ratio is $b_t / \sum_s b_s$. For two outcomes this is the Beta mean $a/(a + b)$ proved in [[probability-for-information-retrieval|Probability for Information Retrieval]]. Here $b_t = \mathit{tf}_{t,d} + \mu P(t \mid M_c)$ and $\sum_s b_s = L_d + \mu$, so the posterior mean is the estimate above. Because it is a mean of probability vectors, it sums to 1 over the vocabulary, which the script confirms for abstracts 856 and 1008.

The two methods are closer than they look. Rewriting the Dirichlet estimate,

$$\frac{\mathit{tf}_{t,d} + \mu P(t \mid M_c)}{L_d + \mu} = \frac{L_d}{L_d + \mu} \cdot \frac{\mathit{tf}_{t,d}}{L_d} + \frac{\mu}{L_d + \mu} \cdot P(t \mid M_c),$$

which is Jelinek–Mercer with a document weight $\lambda_d = L_d/(L_d + \mu)$ that depends on the document's length. A long document has more evidence of its own and is smoothed less. The textbook describes the shared idea: in both, a word present in the document gets "a discounted MLE and a fraction of the estimate of its prevalence in the whole collection", and a word absent from it gets only the fraction (§12.2.2, p. 245).

Zhai and Lafferty (2004, §3, eq. 13) study a third method, **absolute discounting**, which subtracts a constant $\delta$ between 0 and 1 from the count of every term the document contains and gives the freed probability to the collection model:

$$P(t \mid d) = \frac{\max(\mathit{tf}_{t,d} - \delta,\ 0)}{L_d} + \frac{\delta\, U_d}{L_d}\, P(t \mid M_c),$$

where $U_d$ is the number of distinct terms in $d$. Each of the $U_d$ distinct terms gives up $\delta / L_d$, so the total removed is $\delta\, U_d / L_d$, exactly the weight placed on the collection model, and the probabilities still sum to 1; the script confirms this at $\delta = 0.7$ for abstracts 856 and 1008. The rest of this page uses the first two methods.

**Example (the textbook's documents, smoothed).** Jelinek–Mercer smoothing with $\lambda = 1/2$ and Dirichlet smoothing with $\mu = 8$ give the two documents of Example 12.3 the same probabilities. In the collection of 16 tokens, *revenue* has collection probability $2/16$ and *down* has $1/16$. For $d_1$, $P(\textit{revenue}) = (1/8 + 2/16)/2 = 1/8$ and $P(\textit{down}) = (1/8 + 1/16)/2 = 3/32$, so $P(q \mid d_1) = 3/256$. For $d_2$, $P(\textit{revenue}) = 1/8$ and $P(\textit{down}) = (0 + 1/16)/2 = 1/32$, so $P(q \mid d_2) = 1/256$. These are the textbook's numbers. Dirichlet smoothing with $\mu = 8$ gives exactly the same values, because both documents have $L_d = 8$ and so $\lambda_d = 8/16 = 1/2$. The document $d_2$ now has a nonzero probability, ranked below $d_1$, which contains both words.

## Smoothing supplies term weighting and length normalization

Once the smoothed score is rewritten as a sum over the query terms a document actually contains, the collection probability appears in the denominator of each term's weight, where it acts like an inverse document frequency, and the smoothing parameter leaves behind a per-document factor that acts like length normalization. Zhai and Lafferty (2001, §2; 2004, §2, pp. 182–183) give the general form, for any smoothing method that gives a term the document lacks a probability proportional to its collection probability, $P(t \mid d) = \alpha_d\, P(t \mid M_c)$, with a factor $\alpha_d$ that may depend on the document. All three methods above are of this kind (Zhai and Lafferty, 2004, Table I, p. 185). The general form is derived first, and then worked for Dirichlet and for Jelinek–Mercer smoothing.

**The formal version.** Take logarithms (natural logarithms throughout this page), so the product becomes a sum, and split the query terms by whether the document contains them. For a term with $\mathit{tf}_{t,d} = 0$, the estimate is $\alpha_d P(t \mid M_c)$; for Dirichlet smoothing, setting $\mathit{tf}_{t,d} = 0$ in the formula gives $\alpha_d = \mu/(L_d + \mu)$. So

$$\log P(q \mid d) = \sum_{t \in q,\ \mathit{tf}_{t,d} > 0} \log P(t \mid d) \;+ \sum_{t \in q,\ \mathit{tf}_{t,d} = 0} \log \big(\alpha_d P(t \mid M_c)\big).$$

The second sum runs over the terms the document lacks, which is awkward to compute. Add and subtract $\log(\alpha_d P(t \mid M_c))$ for the matched terms, so that the second sum covers every query term:

$$\log P(q \mid d) = \sum_{t \in q,\ \mathit{tf}_{t,d} > 0} \log \frac{P(t \mid d)}{\alpha_d P(t \mid M_c)} \;+\; n \log \alpha_d \;+\; \sum_{t \in q} \log P(t \mid M_c),$$

where $n$ is the number of query tokens. The last sum is the same for every document, so it can be dropped without changing the ranking. Up to here nothing depended on the smoothing method: this is the general form. For Dirichlet smoothing, the ratio in the first sum simplifies:

$$\frac{(\mathit{tf}_{t,d} + \mu P(t \mid M_c))/(L_d + \mu)}{\mu P(t \mid M_c)/(L_d + \mu)} = 1 + \frac{\mathit{tf}_{t,d}}{\mu\, P(t \mid M_c)}.$$

The rank-equivalent score is therefore

$$\mathrm{score}(q, d) = \sum_{t \in q,\ \mathit{tf}_{t,d} > 0} \log\!\left(1 + \frac{\mathit{tf}_{t,d}}{\mu\, P(t \mid M_c)}\right) + n \log \frac{\mu}{L_d + \mu}.$$

In words: each matched query term adds the logarithm of one plus its count divided by the count the collection model would lend it, and each document pays a penalty that grows with its length. Three familiar components can be read off the formula:

- **Term frequency.** Each matched term's contribution grows with $\mathit{tf}_{t,d}$, logarithmically.
- **An IDF-like weight.** The contribution is larger when $P(t \mid M_c)$ is small, so rare terms count for more. Zhai and Lafferty (2004, §2, p. 183) write that the collection model as a reference distribution "has turned out to play a role very similar to the well-known IDF." It is computed from collection frequency rather than document frequency.
- **Length normalization.** The last term is negative and grows in magnitude with $L_d$. A long document pays a larger penalty, which offsets the higher counts its length gives it. Zhai and Lafferty read the term $n \log \alpha_d$ as "playing the role of document length normalization" (same page).

**Jelinek–Mercer.** For a term the document lacks, the Jelinek–Mercer estimate is $(1 - \lambda)\, P(t \mid M_c)$, so $\alpha_d = 1 - \lambda$ for every document. For a matched term the ratio in the general form is

$$\frac{\lambda\, \mathit{tf}_{t,d}/L_d + (1 - \lambda)\, P(t \mid M_c)}{(1 - \lambda)\, P(t \mid M_c)} = 1 + \frac{\lambda\, \mathit{tf}_{t,d}}{(1 - \lambda)\, L_d\, P(t \mid M_c)}.$$

The term $n \log \alpha_d = n \log(1 - \lambda)$ is now the same for every document and drops out with the other constant, leaving

$$\mathrm{score}_{\mathrm{JM}}(q, d) = \sum_{t \in q,\ \mathit{tf}_{t,d} > 0} \log\!\left(1 + \frac{\lambda}{1 - \lambda} \cdot \frac{\mathit{tf}_{t,d}}{L_d} \cdot \frac{1}{P(t \mid M_c)}\right).$$

The same three components appear, arranged differently. Term frequency enters as the relative frequency $\mathit{tf}_{t,d}/L_d$, so length normalization is inside each term's contribution and not a separate penalty. The factor $1/P(t \mid M_c)$ is the IDF-like weight. The ratio $\lambda/(1 - \lambda)$ sets how much a match counts against the background. The script checks both rank-equivalent forms against the full log probability for all 542 abstracts that contain a term of query 185, at $\mu = 2000$ and $\lambda = 0.5$.

**The amount of smoothing moves the score between AND and OR.** Zhai and Lafferty (2004, §5.1, p. 187) follow the Jelinek–Mercer weight to its limits (their 2001 conference paper had stated the heavy-smoothing limit the other way; the journal version's account is the one given here, and the algebra below agrees with it); in this page's notation, with $\lambda$ the document weight, the argument runs as follows. As $\lambda$ approaches 1 (little smoothing), $\lambda/(1 - \lambda)$ grows without bound and each matched term's contribution is dominated by $\log(\lambda/(1 - \lambda))$, the same for every term, so the score approaches a count of matched terms and favors documents that match the most query terms: a conjunctive reading of the query. As $\lambda$ approaches 0 (heavy smoothing), $\log(1 + x) \approx x$ for small $x$, the score becomes a sum of $\mathit{tf}_{t,d}/(L_d\, P(t \mid M_c))$ scaled by a constant, and it is dominated by the single term with the highest weight: a disjunctive reading. Their curves suggested to them that a short keyword query is best read conjunctively and a long one disjunctively (§5.1, pp. 187–188), and the textbook makes the same recommendation, a small amount of smoothing for short queries and a lot for long ones (Manning, Raghavan and Schütze, 2008, §12.2.2, p. 246). Zhai and Lafferty (2004, §5.2, p. 189) state the same limit for small $\mu$ under Dirichlet smoothing; for large $\mu$ the length term complicates the picture, and they note it is not obvious which terms dominate.

**Example (smoothing is more than a fix for zeros).** Smoothing also supplies the term weighting: at $\mu = 2000$ one occurrence of *flutter* adds 0.245 to an abstract's score for query 185 and one occurrence of *experiment* adds 0.141, while the unsmoothed score $\sum_t \log(\mathit{tf}_{t,d}/L_d)$ treats the two alike. The common reading that smoothing is only a fix for zero probabilities misses this: without the collection model in the denominator there would be no IDF-like weight at all. Smoothing does two jobs, removing the zeros and supplying the term weighting, and the second changes the ranking even among documents that contain every query term.

The rewritten form also makes the model efficient: only documents that contain at least one query term need to be scored, as with an [[inverted-index|inverted index]] and BM25, and Zhai and Lafferty (2004, §3, p. 185) put the cost at that of scoring with a TF-IDF model. As a check on the algebra, for abstract 858 and query 185 with $\mu = 2000$, the full log probability is $-21.870$. The rank-equivalent score is $2.718$, and the dropped constant $\sum_t \log P(t \mid M_c)$ is $-24.588$. They add up to $-21.870$, as they should.

## Query 185 scored by hand

Cranfield query 185, *experimental studies on panel flutter*, can be scored by hand under Dirichlet smoothing. The collection is processed as in [[comparing-ranking-models|Comparing Ranking Models]], with a 33-word stop list and the Porter stemmer, and then has 1,400 abstracts and 156,309 tokens. The collection model for the four query terms:

| Term | Collection frequency | $P(t \mid M_c)$ | Document frequency |
|---|---|---|---|
| experiment | 515 | 0.003295 | 339 |
| studi | 373 | 0.002386 | 240 |
| panel | 231 | 0.001478 | 45 |
| flutter | 282 | 0.001804 | 56 |

With $\mu = 2000$, a single occurrence of *flutter* contributes $\log(1 + 1/(2000 \times 0.001804)) = 0.245$, and a single occurrence of *experiment* contributes 0.141. The rarer term counts for more, as the derivation predicted.

Take abstract 856, with 172 tokens. It contains *experiment* 4 times, *studi* 5, *panel* 16 and *flutter* 11. For *experiment*, $\mu P(t \mid M_c) = 2000 \times 0.003295 = 6.590$, and the contribution is $\log(1 + 4/6.590) = \log 1.607 = 0.474$. The four contributions are 0.474, 0.717, 1.858 and 1.398. The length term is $4 \log(2000/2172) = -0.330$. The score is $4.118$, the highest in the collection.

The table gives the top 10 under Dirichlet smoothing with $\mu = 2000$, with each abstract's rank under BM25 ($k_1 = 1.2$, $b = 0.75$). Values are rounded to three decimals, so a row may not add exactly; R marks the relevant abstracts.

| Rank | Abstract | Length | tf (exp., studi, panel, flutter) | Matched-term sum | Length term | Score | BM25 rank |
|---|---|---|---|---|---|---|---|
| 1 | 856 R | 172 | 4, 5, 16, 11 | 4.447 | −0.330 | 4.118 | 1 |
| 2 | 857 R | 175 | 3, 2, 16, 7 | 3.661 | −0.336 | 3.326 | 2 |
| 3 | 766 R | 192 | 4, 0, 14, 10 | 3.548 | −0.367 | 3.182 | 3 |
| 4 | 859 R | 195 | 0, 0, 16, 9 | 3.109 | −0.372 | 2.737 | 9 |
| 5 | 858 R | 149 | 3, 0, 11, 7 | 3.005 | −0.287 | 2.718 | 5 |
| 6 | 658 | 166 | 1, 0, 13, 6 | 2.806 | −0.319 | 2.488 | 7 |
| 7 | 948 | 142 | 0, 0, 11, 7 | 2.630 | −0.274 | 2.356 | 11 |
| 8 | 390 | 90 | 0, 2, 5, 5 | 2.210 | −0.176 | 2.034 | 4 |
| 9 | 391 | 91 | 0, 0, 6, 7 | 2.187 | −0.178 | 2.009 | 10 |
| 10 | 1008 R | 58 | 1, 0, 6, 4 | 1.996 | −0.114 | 1.882 | 6 |

The two models agree on the top three and on most of the top ten. Their disagreements follow one pattern.

**Example (repetition explains both moves).** Abstract 859 contains neither *experiment* nor *studi*, yet it rises from rank 9 under BM25 to rank 4. Abstract 390 contains three of the four terms and falls from 4 to 8. The way the two scoring functions treat repetition explains both moves. Abstract 859 uses *panel* 16 times, and abstract 390 uses it 5 times. Under query likelihood with $\mu = 2000$, *panel* contributes 0.990 at 5 occurrences and 1.858 at 16, a ratio of 1.88. BM25's term frequency factor, for a document of average length, is 1.774 at 5 occurrences and 2.047 at 16, a ratio of 1.15. BM25 saturates: after a few occurrences, more add little. Query likelihood grows with the logarithm of the count and keeps rewarding repetition. Here that helped, since 859 is relevant, and BM25's extra credit to 390 for a third matching term went to a nonrelevant abstract. Over the whole ranking the two effects nearly cancel: average precision is 0.785 for query likelihood and 0.784 for BM25.

## Smoothing on all 225 Cranfield queries

Query 185 is one query. The experiment below runs query likelihood on all 225 Cranfield queries, with the setup of [[comparing-ranking-models|Comparing Ranking Models]]: the same tokenization, stop list and stemmer, the top 1,000 documents per query, and documents that contain at least one query term. It sweeps the Dirichlet prior $\mu$ over twelve values from 50 to 10,000 and the Jelinek–Mercer document weight $\lambda$ from 0.1 to 0.9 in steps of 0.1.

{{figure: smoothing.svg | Mean average precision on all 225 Cranfield queries as the amount of smoothing changes. Left: Dirichlet smoothing, with the prior mu on a log scale; more smoothing is to the right. Right: Jelinek–Mercer smoothing; more smoothing is to the left. Notice that both curves peak at the same MAP, 0.284, and that the commonly recommended mu of 2000 lies well down the right-hand slope. Neither curve reaches BM25's 0.307, the dashed line.}}

The results for BM25 and five smoothing settings, rounded to three decimals:

| Model | MAP | P@10 | nDCG@10 |
|---|---|---|---|
| BM25 ($k_1 = 1.2$, $b = 0.75$) | 0.307 | 0.234 | 0.368 |
| Dirichlet, $\mu = 300$ | 0.284 | 0.220 | 0.351 |
| Dirichlet, $\mu = 2000$ | 0.266 | 0.200 | 0.320 |
| Jelinek–Mercer, $\lambda = 0.3$ | 0.284 | 0.215 | 0.347 |
| Jelinek–Mercer, $\lambda = 0.5$ | 0.281 | 0.218 | 0.347 |
| Unsmoothed (maximum likelihood) | 0.010 | | |

**Smoothing is not optional on Cranfield.** Without it, the model returns nothing for 216 queries. With any of the settings tried, its MAP lies between the BIM's 0.220 and TF-IDF's 0.294, the figures [[comparing-ranking-models|Comparing Ranking Models]] reports on the same queries.

**The best $\mu$ on Cranfield is far below 2000.** Zhai and Lafferty (2004, §12, p. 212) conclude that on their TREC collections the optimal prior "appears to have a wide range (500–10000) and usually is around 2,000", and Croft, Metzler and Strohman (2010, §7.3.1, p. 259) give 1,000 to 2,000 as the typical best range in TREC experiments. On Cranfield the best values are 200 and 300, with MAP falling steadily as $\mu$ grows beyond 500 (0.266 at 2000, 0.235 at 10,000). Document length is one plausible reason, which this experiment does not test. The parameter $\mu$ is measured in tokens, and a Cranfield abstract averages about 112 tokens after processing. Zhai and Lafferty's five TREC collections had average document lengths of 394 to 980, counted with every word indexed and no stop words removed (2004, §4, Table II, p. 186), so the two lengths are not measured alike, but the TREC documents are several times longer. With $\mu = 2000$, an average abstract gets a document weight $\lambda_d$ of about $112/2112 \approx 0.05$, so its own counts barely register. The same conclusions call a large $\mu$ "safer," especially for verbose queries (§12, p. 212); on Cranfield's sentence-length queries the largest values cost the most, a tension this experiment leaves open. Chosen without any queries, as the value under which the abstracts themselves are most probable, $\mu$ is 114.6, close to that average length, and gives MAP 0.278 ([[choosing-priors|Choosing a Prior]]).

**Jelinek–Mercer wants heavy smoothing for Cranfield's queries.** Zhai and Lafferty (2004, §5.1, p. 187) found the best Jelinek–Mercer setting to depend on query type: a collection weight of about 0.1 for title queries of two or three keywords, and usually about 0.7 for long queries built from a topic's title, description and narrative (51.7 to 57.5 terms on average; §4, Table II, p. 186). In a further experiment, on TREC topics 1 to 150 and three other collections, they separated length from wording and found sensitivity to smoothing "much more correlated with the verbosity of the query than with the length": one-sentence descriptions behaved like the long verbose queries (§8, pp. 195–198). They read this as a second role of smoothing, to "explain" the common, uninformative words of a query (§9, p. 198). Cranfield's queries are one-sentence questions, such as "what similarity laws must be obeyed when constructing aeroelastic models of heated high speed aircraft", with 11.6 distinct terms on average after processing ([[comparing-ranking-models|Comparing Ranking Models]]); the 33-word stop list leaves words such as *what*, *must* and *when* in that one. The best document weights here are 0.2 and 0.3, a collection weight of 0.7 to 0.8, which is in line with their conclusion that for verbose queries the optimal Jelinek–Mercer value "is much larger (around 0.7)" (§12, pp. 211–212); the comparison of query types is this page's.

**Query likelihood trails BM25 on Cranfield.** Even the best settings, chosen on the very queries they are reported on, reach 0.284 against BM25's 0.307 with default settings, and also fall short of TF-IDF's 0.294. With $\mu = 2000$, query likelihood is worse than BM25 on 159 queries and better on 59 (paired randomization test, $p < 0.001$). The spread across smoothing settings, from 0.235 to 0.284 in MAP, is about twice the gap of 0.023 between the best setting and BM25 (this page's arithmetic).

To choose settings fairly, the queries were split as in [[comparing-ranking-models|Comparing Ranking Models]] into 112 development and 113 test queries. The development queries chose $\mu = 200$ and $\lambda = 0.2$. On the test queries both reached a MAP of 0.284, against 0.297 for BM25 with default settings ($p = 0.045$ for the Dirichlet run). The gap is smaller than on the full set, but it does not close.

### What the Cranfield gap does and does not show

The Cranfield gap, a MAP of 0.284 for the best query likelihood settings against 0.307 for BM25 with default settings, does not settle whether the language modeling approach ranks worse than BM25. The sources report it doing as well as the classical weights or better on other collections. Ponte and Croft (1998), as the textbook summarizes them, reported an 11-point average precision of 0.2233 against 0.1868 for the TF-IDF weighting of the INQUERY system, with length normalization, on TREC topics 202 to 250 over TREC disks 2 and 3, with sentence-length queries; the gain was significant by a Wilcoxon signed rank test on average and at recall levels 0.2 to 0.8 (Manning, Raghavan and Schütze, 2008, §12.2.3, Figure 12.4, p. 247). The textbook reports that later work had shown the approach "beating tf-idf and BM25 weights", while adding that there was "perhaps still insufficient evidence" that it so greatly exceeds a well-tuned vector space system "as to justify changing an existing implementation" (§12.3, pp. 249–250). Croft, Metzler and Strohman (2010, §7.3.1, p. 260) state that query likelihood with Dirichlet smoothing "has similar effectiveness to BM25, although it does do better on most TREC collections"; they give no numbers there.

Cranfield is one small collection of short abstracts with sentence-like queries, and it differs from those collections in ways the comparison may be sensitive to. Query 185 points to one candidate explanation, the absence of saturation, which helps some queries and hurts others. Another is the IDF-like component: query likelihood weighs terms by collection frequency, and BM25 by document frequency. This experiment does not separate those effects, and it does not show that either explains the gap.

The score is also useful in combination. [[learning-to-rank|Learning to Rank]] makes query likelihood with $\mu = 200$ one of eight features of a learned ranker. Re-ranking BM25's top 100 candidates on its own, it reaches a MAP of 0.287, behind only BM25, proximity and TF-IDF. Its learned weight there is negative, which that page attributes to its strong correlation with BM25 and TF-IDF, not to a lack of value.

## Where relevance is in query likelihood

The [[probability-ranking-principle|Probability Ranking Principle]] ranks by the probability of relevance, and the [[binary-independence-model|Binary Independence Model]] (BIM) estimates that probability from a model of relevant and nonrelevant documents. Query likelihood mentions no relevance variable at all. A common misreading follows: that the language modeling approach abandons relevance and ranks by something unrelated to it.

The textbook calls the absence of an explicit relevance variable the main apparent difference from the BIM, and adds that "this may not be the correct way to think about things" (Manning, Raghavan and Schütze, 2008, §12.3, p. 249). It cites Lafferty and Zhai (2003) as arguing that a unified account can be given of the probabilistic semantics underlying both approaches (§12.5, p. 252). It also notes that reversing the direction, generating the document from a model of the query, leads with appropriate modeling choices to the BIM (§12.4, p. 250). The query likelihood model's own justification is the prototype-document story: the searcher imagines a document that would satisfy the need and draws query words from it, so ranking by $P(q \mid d)$ ranks documents by how plausibly each is the one the searcher had in mind.

The lack of an explicit relevance variable has a practical cost all the same. The BIM re-estimates its weights directly from judged documents, as in [[relevance-feedback|Relevance Feedback]]. Query likelihood has nothing comparable to re-estimate, so the textbook lists relevance feedback as hard to integrate into the basic model (§12.3, p. 249), and Croft, Metzler and Strohman (2010, §7.3.2, p. 261) name the same difficulty.

## Ranking by divergence between language models

Query likelihood has a second reading, which the extensions below and [[query-expansion|Query Expansion]] rely on: estimate a language model from the query as well as from each document, and rank documents by how little the document's model diverges from the query's. Lafferty and Zhai (2001) proposed comparing a query model with document models; one measure they give for the comparison is the **Kullback–Leibler divergence** (Manning, Raghavan and Schütze, 2008, §12.4, pp. 250–251; Croft, Metzler and Strohman, 2010, §7.3.2, pp. 261–262):

$$\mathrm{KL}(M_q \,\|\, M_d) = \sum_t P(t \mid M_q) \log \frac{P(t \mid M_q)}{P(t \mid M_d)}.$$

The divergence is zero when the two models agree and positive otherwise, so documents are ranked by increasing divergence, that is, by decreasing $-\mathrm{KL}$. The divergence is not symmetric, and the order matters. Croft, Metzler and Strohman (2010, §7.3.2, p. 262) write $\mathrm{KL}(P \,\|\, Q)$ with $P$ the true distribution and $Q$ its approximation, and take the query's model as the true one, which is the formula above. The textbook's equation 12.14 writes the same sum, weighted by the query model, under the label $\mathrm{KL}(M_d \,\|\, M_q)$; this page follows the sum and Croft, Metzler and Strohman's order of the arguments.

**The formal version.** Split the logarithm of the ratio:

$$-\mathrm{KL}(M_q \,\|\, M_d) = \sum_t P(t \mid M_q) \log P(t \mid M_d) \;-\; \sum_t P(t \mid M_q) \log P(t \mid M_q).$$

The second sum is the entropy of the query model. It does not involve the document, so it is the same for every document and can be dropped. What remains, $\sum_t P(t \mid M_q) \log P(t \mid M_d)$, is the ranking function. Now let the query model be the maximum likelihood estimate from the query alone, $P(t \mid M_q) = \mathit{tf}_{t,q} / n$ for a query of $n$ tokens. Then

$$\sum_t \frac{\mathit{tf}_{t,q}}{n} \log P(t \mid M_d) = \frac{1}{n} \sum_{t \in q} \log P(t \mid M_d) = \frac{1}{n} \log P(q \mid M_d),$$

where the middle sum runs over the query's tokens, each term counted as often as it occurs. Dividing by the constant $n$ changes no order. So ranking by divergence from a maximum likelihood query model is exactly ranking by query likelihood, with the same smoothed document model; Croft, Metzler and Strohman (2010, §7.3.2, p. 262) give the same derivation.

For abstract 858 and query 185 with $\mu = 2000$, $\log P(q \mid d) = -21.870$ and the query model gives each of the four terms probability $\tfrac14$, with entropy $\log 4 = 1.386$. The divergence is $21.870/4 - 1.386 = 5.467 - 1.386 = 4.081$, which the script confirms from the definition. For abstract 856 it is 3.731, smaller, as its higher rank requires.

The value of the second reading is that the query model need not be the maximum likelihood one. It can give weight to terms the searcher did not type, for example terms estimated from feedback documents, and the ranking function $\sum_t P(t \mid M_q) \log P(t \mid M_d)$ uses them with no further change. That is how relevance models enter in [[query-expansion|Query Expansion]]. The textbook reports that Lafferty and Zhai present results "suggesting" that model comparison outperforms both query likelihood and document likelihood (§12.4, p. 251). The same divergence, taken between a query model built from the documents that match the query and the collection model, is the clarity score of [[query-performance-prediction|Query Performance Prediction]], which predicts how well a query will be answered.

## Extensions of the basic model

The extensions of the basic model add what the unigram query likelihood model leaves out (Manning, Raghavan and Schütze, 2008, §12.4):

- **Comparing models.** The divergence ranking of Lafferty and Zhai (2001), derived above. With a query model estimated from the query alone, it ranks documents exactly as query likelihood does. Its value is that the query model can be improved, for example from feedback documents.
- **Relevance models.** Lavrenko and Croft (2001) introduced relevance models for query expansion (Croft, Metzler and Strohman, 2010, chapter 7, References and Further Reading, p. 293). In the steps Croft, Metzler and Strohman (2010, §7.3.2, p. 264) give, documents are ranked by query likelihood, a relevance model is estimated from the top-ranked documents, and the documents are ranked again by divergence from it. This brings [[pseudo-relevance-feedback|pseudo-relevance feedback]] into the framework, and its RM3 variant is worked on Cranfield in [[query-expansion|Query Expansion]].
- **Translation models.** Berger and Lafferty (1999) let a document generate a query word it does not contain through a translation probability from a word it does contain (Manning, Raghavan and Schütze, 2008, §12.4, p. 251), such as *decreases* to *down* in the textbook's two documents. This addresses vocabulary mismatch inside the model. [[learned-sparse-retrieval|Learned Sparse Retrieval]] attacks the same mismatch outside it: a trained model sets each document's term weights and adds weighted terms the text lacks, still served from an inverted index.
- **Structured queries.** Metzler and Croft (2004) extended the [[inference-network-model|inference network model]] to estimate its beliefs from language model probabilities, and the extension was implemented as the Indri search engine (Croft, Metzler and Strohman, 2010, §7.4.1, pp. 270–271, and chapter 7, References and Further Reading, p. 294). Indri keeps the inference network's support for structured query operators (Manning, Raghavan and Schütze, 2008, §11.5, p. 235).

The textbook states that translation models, relevance feedback models and model comparison approaches "have all been demonstrated to improve performance over the basic query likelihood LM" (§12.4, pp. 251–252).

The name can mislead a modern reader. "Language model" now usually means a large neural network that predicts the next word from a long context. The models of this page are counts and their ratios, estimated from a single document, with one parameter. They share the name and the central idea, a probability distribution over text, but little else.

## Terms used on this page

- **Language model**: a probability distribution over strings of words.
- **Unigram language model** $M_d$: a language model that draws each word independently, given by one probability $P(t \mid M_d)$ per term.
- **Query likelihood model**: ranking documents by $P(q \mid M_d)$, the probability that the document's model generates the query.
- **Maximum likelihood estimate** (MLE): a term's relative frequency $\mathit{tf}_{t,d}/L_d$ in the document.
- **Collection model** $M_c$: the relative frequency $\mathit{cf}_t/T$ of each term over the whole collection.
- **Smoothing**: adjusting a document's estimates so that terms it lacks get nonzero probability, here by borrowing from the collection model.
- **Jelinek–Mercer smoothing**: a fixed mixture of the document's MLE and the collection model, with document weight $\lambda$.
- **Dirichlet smoothing**: the posterior mean under a Dirichlet prior with $\mu$ pseudo-counts spread in proportion to the collection model.
- **Absolute discounting**: subtracting a constant $\delta$ from each seen term's count and giving the freed mass to the collection model.
- **Rank-equivalent score**: a score that orders documents exactly as another does, here the log probability with document-independent terms dropped.
- **Kullback–Leibler divergence** $\mathrm{KL}(M_q \,\|\, M_d)$: $\sum_t P(t \mid M_q) \log (P(t \mid M_q)/P(t \mid M_d))$, zero when the models agree.

## Worked problems

Problems 1 to 3 are adapted from Manning, Raghavan and Schütze (2008), Exercises 12.6, 12.7 and 12.9, with new texts and counts. Problem 4 is posed on Cranfield query 185, and its numbers are computed by `tools/experiments/cranfield/lm_example.py`. Fractions in the first three problems are exact; decimals are rounded to four places.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 12.6).** A language model is estimated from the training text *a flat panel can flutter when the flow over the panel is fast and the panel is thin*. (a) Under a maximum likelihood unigram model, find $P(\textit{the})$ and $P(\textit{flutter})$. (b) Under a maximum likelihood bigram model, find $P(\textit{is} \mid \textit{panel})$ and $P(\textit{flutter} \mid \textit{the})$.

*Solution.* (a) $P(\textit{the}) = 1/6$ and $P(\textit{flutter}) = 1/18$. The text has 18 tokens. *The* occurs three times and *flutter* once, so $P(\textit{the}) = 3/18 = 1/6 \approx 0.1667$ and $P(\textit{flutter}) = 1/18 \approx 0.0556$.

(b) $P(\textit{is} \mid \textit{panel}) = 2/3$ and $P(\textit{flutter} \mid \textit{the}) = 0$. A bigram model conditions each word on the one before it, and its maximum likelihood estimate is the number of times the pair occurs divided by the number of times the first word occurs. *Panel* occurs three times, followed by *can*, *is* and *is*, so $P(\textit{is} \mid \textit{panel}) = 2/3$. *The* occurs three times, followed by *flow*, *panel* and *panel* and never by *flutter*, so $P(\textit{flutter} \mid \textit{the}) = 0/3 = 0$, although *flutter* is in the text. Both answers show the weakness of unsmoothed estimates from little text: one sentence makes *is* the likely word after *panel* and rules out *flutter* after *the* altogether.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 12.7).** A collection has four documents:

| Document | Text |
|---|---|
| 1 | panel flutter flutter flutter wing tests |
| 2 | flutter flutter wing panel |
| 3 | wing tests |
| 4 | panel panel flutter tests |

Build the query likelihood model with a mixture of the document model and the collection model, each weighted 0.5, both estimated by maximum likelihood. Find the probabilities of the queries *flutter*, *panel* and *flutter panel* for each document, and rank the documents for each query.

*Solution.* For *flutter* the ranking is documents 1 and 2 tied, then 4, then 3; for *panel* it is 4, 2, 1, 3; for *flutter panel* it is 4, 2, 1, 3. The documents have 6, 4, 2 and 4 tokens, 16 in all. *Flutter* occurs $3 + 2 + 0 + 1 = 6$ times and *panel* $1 + 1 + 0 + 2 = 4$ times, so the collection model gives $P(\textit{flutter} \mid M_c) = 6/16 = 3/8$ and $P(\textit{panel} \mid M_c) = 4/16 = 1/4$. Each smoothed probability is $\tfrac12 \cdot \mathit{tf}/L_d + \tfrac12 \cdot P(t \mid M_c)$. For example, for *flutter* in document 1 it is $\tfrac12 \cdot \tfrac36 + \tfrac12 \cdot \tfrac38 = \tfrac14 + \tfrac{3}{16} = \tfrac{7}{16}$, and for *panel* in document 4 it is $\tfrac12 \cdot \tfrac24 + \tfrac12 \cdot \tfrac14 = \tfrac14 + \tfrac18 = \tfrac38$. The query *flutter panel* multiplies the two.

| Query | Doc 1 | Doc 2 | Doc 3 | Doc 4 |
|---|---|---|---|---|
| flutter | 7/16 = 0.4375 | 7/16 = 0.4375 | 3/16 = 0.1875 | 5/16 = 0.3125 |
| panel | 5/24 = 0.2083 | 1/4 = 0.2500 | 1/8 = 0.1250 | 3/8 = 0.3750 |
| flutter panel | 35/384 = 0.0911 | 7/64 = 0.1094 | 3/128 = 0.0234 | 15/128 = 0.1172 |

Document 3 contains neither word and still has a nonzero probability, the product of the two background terms. Documents 1 and 2 tie on *flutter*: document 1 has more occurrences, document 2 a higher share of its shorter length. Document 4 wins the two-word query although document 1 contains *flutter* three times, because document 4 is short, half of it is *panel*, and *panel* is the rarer word in the collection; document 2, with both words in four tokens, comes second.

**Problem 3 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 12.9).** In the mixture model, a term's probability combines its frequency in the document with its frequency in the collection. Explain how this implements a form of term weighting, with a numeric example.

*Solution.* The mixture gives a document credit for a query term according to the *ratio* of the matched probability to the unmatched one, and that ratio is larger for rarer terms. A document that lacks term $t$ gets the background value $(1 - \lambda) P(t \mid M_c)$ for it. A document that contains it gets that plus $\lambda\, \mathit{tf}/L_d$. Since every document receives at least the background value, what separates documents is the factor by which a match multiplies it, $1 + \frac{\lambda\, \mathit{tf}/L_d}{(1 - \lambda) P(t \mid M_c)}$, the quantity inside the logarithm of the Jelinek–Mercer score above. The same match is worth more when $P(t \mid M_c)$ is small. That is the behavior of inverse document frequency, obtained here from collection frequency.

For the example take the collection model of Problem 2, with $\lambda = 0.5$, and two documents of four tokens, one containing *flutter* once and not *panel*, the other containing *panel* once and not *flutter*. A match adds $\tfrac12 \cdot \tfrac14 = \tfrac18$ to the background in each case.

- For *flutter* the background is $\tfrac12 \cdot \tfrac38 = \tfrac{3}{16}$ and the matched value $\tfrac{3}{16} + \tfrac18 = \tfrac{5}{16}$: a match multiplies the probability by $5/3 \approx 1.667$.
- For *panel* the background is $\tfrac12 \cdot \tfrac14 = \tfrac18$ and the matched value $\tfrac18 + \tfrac18 = \tfrac14$: a match multiplies it by 2.

For the query *flutter panel*, the first document scores $\tfrac{5}{16} \times \tfrac18 = \tfrac{5}{128} = 0.0391$ and the second $\tfrac{3}{16} \times \tfrac14 = \tfrac{3}{64} = 0.0469$. Each matched one query word once, at the same length, and the one that matched the rarer word scores $6/5 = 1.2$ times as high.

**Problem 4.** Score abstract 856 for query 185 under Jelinek–Mercer smoothing with $\lambda = 0.5$, using the rank-equivalent form. The abstract has 172 tokens and contains *experiment* 4 times, *studi* 5, *panel* 16 and *flutter* 11; the collection probabilities are in the table of the section on query 185.

*Solution.* The score is 12.419, the highest of any abstract for this query. With $\lambda = 0.5$ the factor $\lambda/(1 - \lambda)$ is 1, so each matched term contributes $\log\bigl(1 + \mathit{tf}_{t,d} / (L_d\, P(t \mid M_c))\bigr)$.

| Term | tf | $L_d\, P(t \mid M_c)$ | Ratio | Contribution |
|---|---|---|---|---|
| experiment | 4 | $172 \times 0.003295 = 0.5667$ | 7.058 | $\log 8.058 = 2.087$ |
| studi | 5 | $172 \times 0.002386 = 0.4104$ | 12.182 | $\log 13.182 = 2.579$ |
| panel | 16 | $172 \times 0.001478 = 0.2542$ | 62.945 | $\log 63.945 = 4.158$ |
| flutter | 11 | $172 \times 0.001804 = 0.3103$ | 35.449 | $\log 36.449 = 3.596$ |

The score is $2.087 + 2.579 + 4.158 + 3.596 = 12.419$, so abstract 856 is first under this smoothing too. The middle column is the number of occurrences the collection model expects in 172 tokens, and each ratio says how many times that expectation the abstract exceeds: 63 times for *panel*. For the whole query, this setting gives an average precision of 0.739, against 0.785 for Dirichlet smoothing with $\mu = 2000$. That is a difference on one query, not a comparison of the methods.

## Smoothing supplies the IDF and length weights

In query likelihood, much of the ranking is decided by how a document's model treats the words the document did not use, and that treatment supplies the IDF-like weight and length normalization that other models build in by hand. Estimated without smoothing, a document gives any missing query word probability zero, and the model collapses into Boolean AND: on Cranfield it returned nothing for 216 of 225 queries. Smoothed with the collection model, the score becomes a sum over matched terms of a weight that grows with term frequency and falls with collection frequency, with the document's length entering either as a separate penalty (Dirichlet) or inside each term's weight (Jelinek–Mercer), so an IDF-like weight and length normalization are derived rather than assumed. The amount of smoothing then moves the score between conjunctive and disjunctive matching, and on Cranfield it moved MAP from 0.235 to 0.284, more than the 0.023 that separated the best setting from BM25's 0.307. On query 185 the smoothed model matched BM25's average precision to within 0.001 while ordering the abstracts differently; that difference comes from the counts rather than the smoothing, since the logarithm of a term's count keeps rewarding repetition where BM25 saturates. A principled model of how queries are generated leaves its ranking to depend on how its probabilities are estimated, for the documents and, in the divergence view, for the query.

Three pages carry the model beyond single terms and the typed query. [[term-dependence-models|Term Dependence Models]] adds exact-phrase and window features for adjacent query terms to query likelihood and measures the change on Cranfield. [[relevance-feedback|Relevance Feedback]] establishes how a searcher's judgments of a few results become a better query, and [[query-expansion|Query Expansion]] estimates a richer query model from the top-ranked documents, the relevance model, and measures it against query likelihood on Cranfield.

## References

- Berger, A., and Lafferty, J. (1999). Information retrieval as statistical translation. In *Proceedings of SIGIR 1999*, 222–229. Cited from Manning, Raghavan and Schütze (2008, §12.4) and Croft, Metzler and Strohman (2010, chapter 7).
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §7.3.1 (pp. 254–261), §7.3.2 (pp. 261–266), §7.4.1 (pp. 268–273) and chapter 7, References and Further Reading (pp. 292–294). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Lafferty, J., and Zhai, C. (2001). Document language models, query models, and risk minimization for information retrieval. In *Proceedings of SIGIR 2001*, 111–119. Cited from Manning, Raghavan and Schütze (2008, §12.4) and Croft, Metzler and Strohman (2010, chapter 7).
- Lafferty, J., and Zhai, C. (2003). Probabilistic relevance models based on document and query generation. In W. B. Croft and J. Lafferty (Eds.), *Language Modeling for Information Retrieval*, 1–10. Kluwer Academic Publishers. Cited from Manning, Raghavan and Schütze (2008, §12.5).
- Lavrenko, V., and Croft, W. B. (2001). Relevance-based language models. In *Proceedings of SIGIR 2001*, 120–127. Cited from Croft, Metzler and Strohman (2010, §7.3.2 and chapter 7) and Manning, Raghavan and Schütze (2008, §12.4).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §11.5 (p. 235) and chapter 12 (pp. 237–252, Figure 12.4, Example 12.3, Exercises 12.6, 12.7 and 12.9). Cambridge University Press. Online edition (2009); page, example and exercise numbers follow it.
- Metzler, D., and Croft, W. B. (2004). Combining the language model and inference network approaches to retrieval. *Information Processing and Management*, 40(5), 735–750. Cited from Croft, Metzler and Strohman (2010, chapter 7).
- Miller, D. R. H., Leek, T., and Schwartz, R. M. (1999). A hidden Markov model information retrieval system. In *Proceedings of SIGIR 1999*, 214–221. Cited from Manning, Raghavan and Schütze (2008, §12.2.3) and Croft, Metzler and Strohman (2010, chapter 7).
- Ponte, J. M., and Croft, W. B. (1998). A language modeling approach to information retrieval. In *Proceedings of SIGIR 1998*, 275–281. Cited from Manning, Raghavan and Schütze (2008, §12.2.3) and Croft, Metzler and Strohman (2010, chapter 7).
- Zhai, C., and Lafferty, J. (2001). A study of smoothing methods for language models applied to ad hoc information retrieval. In *Proceedings of SIGIR 2001*, 334–342.
- Zhai, C., and Lafferty, J. (2004). A study of smoothing methods for language models applied to information retrieval. *ACM Transactions on Information Systems*, 22(2), 179–214.
