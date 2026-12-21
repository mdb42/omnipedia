---
title: Constraints on Term Weighting
summary: The six formal constraints of Fang, Tao and Zhai (2004) that a reasonable retrieval function should satisfy on any collection (TFC1, TFC2, TDC, LNC1, LNC2 and TF-LNC), with the third term frequency constraint and the relaxed TDC of their 2011 journal version. What the papers' analyses and TREC experiments found for pivoted normalization, Okapi and the Dirichlet prior. Then the vector space schemes checked against every constraint: raw and logarithmic TF-IDF sums, ntc and lnc cosine normalization and pivoted lnc, each verdict proved or refuted on cases built from the running example's car-insurance headline and car review, and tested by a seeded random search.
tags: information retrieval, vector space model, term weighting, axiomatic analysis, ranking
parent: vector-space-model
---

Fang, Tao and Zhai (2004) state six constraints a retrieval function should satisfy: two on term frequency (TFC1, more occurrences score higher; TFC2, with diminishing returns), one on term discrimination (TDC) and three on length (LNC1, LNC2, TF-LNC). Pivoted normalization, Okapi and the Dirichlet prior satisfy some only conditionally: LNC2 caps the pivoted slope, and Okapi trailed both other formulas in 12 of 14 verbose-query runs. With the constraints read as like-for-like edits, each of five vector space schemes fails at least one: the raw sum and all normalized schemes fail TFC2, the log sum the 2004 TDC (incompatible with the later TFC3), lnc cosine LNC2, and no positive pivoted slope satisfies LNC2 for every document. Limits: the constraints are necessary, not sufficient; the vector space verdicts are the site's.

The car review of the running example, written out twice, scores lower than the original under lnc.ltc. The car review $d_2$ has *auto* once, *best* twice and *car* five times, and doubled it has every one of those counts twice as large. For the query `best car insurance` under lnc.ltc, one of the schemes that [[tf-idf-variants|Variants of TF-IDF Weighting]] found to rank the two wanted documents first, its score falls from 0.455 to 0.449. Under ntc.ntc it does not move, and under the raw TF-IDF sum it doubles. The schemes disagree about one document, and the comparison that judged them cannot settle which is wrong: it judged eight schemes only by whether the car-insurance headline $d_1$ and the auto-insurance page $d_3$ came out on top of four documents, not by what a scoring function must do on any collection.

Fang, Tao and Zhai (2004) proposed deciding such questions on paper, before any query is run. They write down, as formal **constraints**, what a retrieval function should do on any collection: statements of the form "if two documents differ in exactly this way, this one must not score lower". One of their six, LNC2, is the doubled review: a document joined end to end with copies of itself must not score lower than the original. Each constraint captures one of the three heuristics behind TF-IDF weighting: term frequency, term discrimination and length normalization. Fang and Zhai (2005) call this an axiomatic approach, and testing a function against the constraints is called here **axiomatic analysis**. A failed constraint points at the part of the formula that misbehaves, and in the 2004 experiments a formula whose parameter lay outside the range in which it satisfied a constraint tended to perform poorly (abstract and §4.2).

This page assumes [[tf-idf|TF-IDF Weighting]], [[cosine-similarity|Cosine Similarity]] and [[tf-idf-variants|Variants of TF-IDF Weighting]], whose four-document running example and SMART notation it uses. It is the library's home of the term-weighting constraints and of their use to test a scoring function. It follows Fang, Tao and Zhai (2004, §§2–4) and their journal version (Fang, Tao and Zhai, 2011, §§2–3 and appendix), with Fang and Zhai (2005, §2.2), and Manning, Raghavan and Schütze (2008, §§6.4.3 and 6.4.4) for the schemes. The statements of the constraints and the findings for pivoted normalization, Okapi and the Dirichlet prior are the papers'. The analysis of the vector space schemes, with its proofs and counterexamples, is the site's, and every number in it is computed by `tools/experiments/vsm/weighting_constraints.py` in the site's repository.

## Documents, queries and the five schemes tested

The constraints treat a document $d$ as a bag of terms, with $c(t, d)$ the number of times term $t$ occurs in it. Its **length** $\lvert d \rvert$ is the total number of term occurrences, $\sum_t c(t, d)$: a length in tokens. That is not the length of a weight vector, $\lvert \vec{V}(d) \rvert$, which cosine normalization divides by, and the difference between the two matters below. A query $q$ is a set of terms, and $f(d, q)$ is the score a retrieval function gives $d$ for $q$. Each term has a discrimination value $\mathit{idf}(t)$, which may be any IDF-like measure.

A constraint compares two or three hypothetical documents for the same query in the same collection. The collection's statistics are therefore fixed, and only the counts in the documents vary. The examples below use the running example's vocabulary and its IDF values: 0.125 for *best* and *car*, 0.301 for *insurance*, *auto* and *rate*, and 0.602 for *loan*. Most start from the headline $d_1$, which is *car insurance rate*, one occurrence each.

Five scoring functions from the vector space articles are tested. In each, a query term occurring once contributes its IDF once, on the query side or on the document side. Where [[cosine-similarity|Cosine Similarity]] and [[tf-idf-variants|Variants of TF-IDF Weighting]] normalized the query, that normalization divides every document's score by the same number. It is left out here, so the cosine scores below are those of the earlier articles multiplied by the query's length.

| Name | SMART scheme | Score of $d$ for $q$ |
|---|---|---|
| raw sum | ntn.bnn | $\sum_{t \in q} c(t, d)\,\mathit{idf}(t)$ |
| log sum | ltn.bnn | $\sum_{t \in q} \big(1 + \log_{10} c(t, d)\big)\,\mathit{idf}(t)$ |
| ntc cosine | ntc.ntc | $\sum_{t \in q} \mathit{idf}(t)\, c(t, d)\,\mathit{idf}(t) \,/\, \lvert \vec{V}(d) \rvert$, with $\vec{V}(d)$ the vector of $c(t, d)\,\mathit{idf}(t)$ |
| lnc cosine | lnc.ltc | $\sum_{t \in q} \mathit{idf}(t)\,\big(1 + \log_{10} c(t, d)\big) \,/\, \lvert \vec{V}(d) \rvert$, with $\vec{V}(d)$ the vector of $1 + \log_{10} c(t, d)$ |
| pivoted lnc | pivoted cosine | the lnc numerator divided by $(1 - s)\,p + s\,\lvert \vec{V}(d) \rvert$ |

A term that does not occur contributes 0 to every sum. For the pivoted function the pivot is $p = 2.310$, the mean lnc length of the running example's four documents, and the slope is $s = 0.75$ unless stated. A term that occurs in every document has IDF 0 and adds nothing to any of these scores or to an ntc vector's length, so the analysis assumes that every term has a positive IDF.

## Term frequency: more occurrences, with diminishing returns

The first heuristic of TF-IDF weighting is that more occurrences of a query term should raise a document's score, by less with each further occurrence. Fang, Tao and Zhai (2004, §2.1) state it as two constraints on a one-term query.

**TFC1.** Let $q = \{w\}$ be a query with one term. Assume $\lvert d_1 \rvert = \lvert d_2 \rvert$. If $c(w, d_1) > c(w, d_2)$, then $f(d_1, q) > f(d_2, q)$.

**TFC2.** Let $q = \{w\}$ be a query with one term. Assume $\lvert d_1 \rvert = \lvert d_2 \rvert = \lvert d_3 \rvert$ and $c(w, d_1) > 0$. If $c(w, d_2) - c(w, d_1) = 1$ and $c(w, d_3) - c(w, d_2) = 1$, then $f(d_2, q) - f(d_1, q) > f(d_3, q) - f(d_2, q)$.

In plain words, TFC1 says that of two documents equally long, the one that uses the query term more scores higher. TFC2 says that each further occurrence adds less than the one before. The paper's illustration is that the step from 1 to 2 should count for more than the step from 100 to 101. The documents are held to equal length so that only the count of $w$ is judged. In the paper's terms, TFC1 asks for a positive first derivative of the score in the term frequency, and TFC2 for a negative second derivative.

**Example (four tokens).** For the query `insurance`, take three documents of four tokens each: *insurance* twice and *rate* twice, then *insurance* three times and *rate* once, then *insurance* four times. TFC1 asks for the scores to rise along the row, and TFC2 for the second rise to be smaller than the first.

| Function | 2 of 4 | 3 of 4 | 4 of 4 | First rise | Second rise |
|---|---|---|---|---|---|
| raw sum | 0.602 | 0.903 | 1.204 | 0.301 | 0.301 |
| log sum | 0.392 | 0.445 | 0.482 | 0.053 | 0.038 |
| lnc cosine | 0.213 | 0.249 | 0.301 | 0.036 | 0.052 |
| pivoted lnc | 0.200 | 0.232 | 0.271 | 0.032 | 0.039 |

All four satisfy TFC1 on this case. Only the log sum satisfies TFC2. The raw sum's rises are equal, because a linear term frequency adds the same amount for every occurrence. Under either normalization the second rise is the larger one: the last replacement removes the only other term, and the normalizer collapses (the section on cosine normalization below gives the mechanism).

A third property concerns queries of more than one term. The 2004 paper (§2.1) says that it follows from TFC2, without printing the derivation, and the journal version (Fang, Tao and Zhai, 2011, §2.1) makes it a constraint in its own right:

**TFC3.** Let $q$ be a query and $w_1, w_2 \in q$ two query terms. Assume $\lvert d_1 \rvert = \lvert d_2 \rvert$ and $\mathit{idf}(w_1) = \mathit{idf}(w_2)$. If $c(w_1, d_1) = c(w_1, d_2) + c(w_2, d_2)$ and $c(w_2, d_1) = 0$, $c(w_1, d_2) \ne 0$, $c(w_2, d_2) \ne 0$, then $f(d_1, q) < f(d_2, q)$.

That is: with the same number of query-term occurrences in all, and query terms equally discriminating, a document that covers two query terms should beat one that repeats a single term.

**Example (TFC2 without TFC3).** TFC2 alone does not force TFC3. A score that depends on the query terms only through their total count, such as the square root of $c(w_1, d) + c(w_2, d)$, rises with each occurrence by less than the one before, so it satisfies TFC1 and TFC2. It gives the two documents of TFC3 the same total and so the same score, and the strict inequality fails. The implication needs more than TFC2 states. For a sum of per-term contributions $g(c)\,\mathit{idf}$, it holds when $g(0) = 0$ and the steps of $g$ shrink from the first occurrence on, as the log sum's do, since TFC2 says nothing about the step from no occurrence to one. This example is the site's. The 2011 article itself states that, apart from TFC1, none of its seven constraints can be derived from the others (§2.4).

## Term discrimination: rarer terms should count for more

The second heuristic of TF-IDF weighting is that a match on a rarer term should count for more than a match on a common one. The 2004 paper (§2.2) states it as follows.

**TDC (2004).** Let $q$ be a query and $w_1, w_2 \in q$ two query terms. Assume $\lvert d_1 \rvert = \lvert d_2 \rvert$ and $c(w_1, d_1) + c(w_2, d_1) = c(w_1, d_2) + c(w_2, d_2)$. If $\mathit{idf}(w_1) \ge \mathit{idf}(w_2)$ and $c(w_1, d_1) \ge c(w_1, d_2)$, then $f(d_1, q) \ge f(d_2, q)$.

In plain words: with a fixed number of query-term occurrences to distribute, the document that puts more of them on the more discriminating term should not score lower. The paper notes that weighting each term by an IDF factor does not by itself ensure this.

The authors later judged this version too strong. The 2011 article (§2.2) says it "might be too strong and overfavor terms with higher term discrimination value", and gives its consequence for the query "SVM tutorial": a document with 99 occurrences of *SVM* and one of *tutorial* would have to outscore one with 50 of each, which they call "somewhat counterintuitive". They replace it by a weaker constraint:

**TDC (2011).** Let $D$ be a document and $q = \{w_1, w_2\}$ a query. Let $D_1$ and $D_2$ be two documents of equal length, where $D_1$ contains only $w_1$ and $D_2$ contains only $w_2$. If $\mathit{idf}(w_1) > \mathit{idf}(w_2)$, then $f(D \cup D_1, q) > f(D \cup D_2, q)$.

Here $D \cup D_1$ is $D$ with the occurrences of $D_1$ appended. The 2011 article derives from this and TFC2 a form with one occurrence added: if $w_1$ and $w_2$ both occur in $D$, $\mathit{idf}(w_1) > \mathit{idf}(w_2)$ and $c(w_1, D) \le c(w_2, D)$, then adding one $w_1$ to $D$ must score higher than adding one $w_2$.

**Example (TFC3 and the 2004 TDC cannot both hold).** For the query `best car`, whose two terms have the same IDF, compare $d_1$ = *car* four times and *rate* once with $d_2$ = *car* twice, *best* twice and *rate* once. Both have five tokens and four query-term occurrences. The pair meets the hypotheses of TFC3 with $w_1$ = *car*, which demands $f(d_1) < f(d_2)$. It also meets the hypotheses of the 2004 TDC, since the IDFs are equal and $c(\textit{car}, d_1) = 4 \ge 2 = c(\textit{car}, d_2)$, which demands $f(d_1) \ge f(d_2)$. No function can do both. With equal IDFs the printed TDC applies in both directions: exchanging the roles of *car* and *best*, and of the two documents, it also demands $f(d_2) \ge f(d_1)$. So with equal IDFs it requires every redistribution of the query-term occurrences to tie, which is what the raw sum does and what TFC3 forbids. The conflict lies entirely in the case $\mathit{idf}(w_1) = \mathit{idf}(w_2)$. With a strict inequality between the IDFs the two constraints never apply to the same pair. This reading of the two printed statements is the site's, not the papers'.

The conflict bears on a finding the 2004 paper calls surprising (§3.4): that none of the three formulas it analyzed satisfies TDC unconditionally. Pivoted normalization, the Dirichlet prior and the modified Okapi satisfy TFC3 unconditionally (2011, Table VI), so by the example none of them could satisfy the 2004 TDC at equal IDFs, whatever its parameters. The connection is the site's. The paper's own condition for the pivoted formula, $c(w_1, d_2) \le c(w_2, d_1)$ (its condition C1), agrees: here $c(\textit{car}, d_2) = 2$ and $c(\textit{best}, d_1) = 0$, so the condition fails. The 2011 article replaced the constraint for a different reason, the "SVM tutorial" example.

## Length: extra words should not help, and length alone should not hurt

The third heuristic of TF-IDF weighting is length normalization: a long document should not win by containing more words, nor lose by being long. The 2004 paper (§§2.3 and 2.4) gives three constraints.

**LNC1.** Let $q$ be a query and $d_1$, $d_2$ two documents. If for some word $w' \notin q$, $c(w', d_2) = c(w', d_1) + 1$, but for any query term $w$, $c(w, d_2) = c(w, d_1)$, then $f(d_1, q) \ge f(d_2, q)$.

**LNC2.** Let $q$ be a query. For every $k > 1$, if $d_1$ and $d_2$ are two documents such that $\lvert d_1 \rvert = k \cdot \lvert d_2 \rvert$ and for all terms $w$, $c(w, d_1) = k \cdot c(w, d_2)$, then $f(d_1, q) \ge f(d_2, q)$.

**TF-LNC.** Let $q = \{w\}$ be a query with one term. If $c(w, d_1) > c(w, d_2)$ and $\lvert d_1 \rvert = \lvert d_2 \rvert + c(w, d_1) - c(w, d_2)$, then $f(d_1, q) > f(d_2, q)$.

In plain words, LNC1 says that adding a word the query does not contain must not raise the score. LNC2 says that a document placed end to end with $k$ copies of itself must not score lower than the original, so the penalty for length must not outrun the gain from the larger counts. The paper adds that it makes "the assumption that the redundance issue is not considered". TF-LNC says that adding occurrences of the query term, and nothing else, must raise the score even though the document has grown. The 2011 article (§2.3) restates LNC1 with every other count held equal and restricts LNC2 to documents that contain a query term.

LNC2 is the verbose document of the textbook account of length normalization. Manning, Raghavan and Schütze (2008, §6.4.4) sort long documents into two kinds: verbose documents that "essentially repeat the same content", in which length "does not alter the relative weights of different terms", and documents covering several topics, in which the query terms probably match only small segments. A document repeated $k$ times is the extreme verbose case. Raw counts keep its relative weights exactly, so a cosine over raw counts cannot tell it from the original, which is why [[cosine-similarity|Cosine Similarity]] uses the doubled document to motivate the cosine. A logarithm of the counts does not keep them, and the section on cosine normalization below shows what that costs. The connection between the textbook's two kinds and LNC2 is the site's.

From TF-LNC and LNC1 the 2004 paper derives one more statement: for a one-term query, if $c(w, d_3) > c(w, d_2)$ and $\lvert d_3 \rvert < \lvert d_2 \rvert + c(w, d_3) - c(w, d_2)$, then $f(d_3, q) > f(d_2, q)$. The argument is short. Let $d_1$ be $d_3$ with enough occurrences of non-query words added to reach the length $\lvert d_2 \rvert + c(w, d_3) - c(w, d_2)$. By LNC1, applied once for each added word, $f(d_3, q) \ge f(d_1, q)$, and by TF-LNC $f(d_1, q) > f(d_2, q)$. A document that gains occurrences of the query term and grows by less than they add must therefore score higher.

The 2011 article (§2.4) also notes, without the derivation, that TFC1 can be derived from LNC1 and TF-LNC. A route in two steps, which is the site's, shows what each reading gives. Let $d_1$ have the length of $d_2$ and more occurrences of $w$, and let $D_1$ be $d_1$ with as many non-query tokens added as $d_1$ has extra occurrences of $w$. TF-LNC gives $f(D_1, q) > f(d_2, q)$, and LNC1, applied once for each added token, gives $f(d_1, q) \ge f(D_1, q)$. With TF-LNC as printed, which leaves the other counts free, this reaches any such $d_1$: TFC1 as printed. With TF-LNC read as adding occurrences of $w$ and nothing else, $D_1$ must be $d_2$ plus those occurrences, so $d_1$ can only be $d_2$ with some non-query occurrences replaced by $w$: the replacement form of TFC1, which returns below as the only form a cosine-normalized scheme can satisfy.

Fang and Zhai (2005, §2.2) later recast four of the six in terms of adding one term to a document. Their Constraint 1 says that adding a query term must raise the score, which covers TFC1 and TF-LNC. Constraint 2 says that adding a non-query term must lower it, a strict form of LNC1. Constraint 3 says that the gain from adding a query term must shrink as more are added, a relative of TFC2 in which the document grows. They set LNC2 and TDC aside as not "general enough" for their framework.

## What the constraints predicted for pivoted normalization, Okapi and the Dirichlet prior

Fang, Tao and Zhai (2004, §3) apply the six constraints to one formula from each of three families of retrieval model, taking the first two formulas in the form given by Singhal (2001). All three measure a document's length in tokens, $\lvert d \rvert$, and the first two compare it with the collection's average length, $\mathit{avdl}$.

- **Pivoted normalization**, the vector space formula, in the form $\sum_{w \in q \cap d} \frac{1 + \ln(1 + \ln c(w, d))}{(1 - s) + s\,\lvert d \rvert / \mathit{avdl}} \cdot c(w, q) \cdot \ln\frac{N + 1}{\mathit{df}(w)}$. Its length term is the pivoted form derived in [[tf-idf-variants|Variants of TF-IDF Weighting]], applied to the token length, and its term frequency is dampened by two logarithms.
- **Okapi**, the probabilistic formula of [[okapi-bm25|Okapi BM25]], with the IDF $\ln\frac{N - \mathit{df}(w) + 0.5}{\mathit{df}(w) + 0.5}$ and constants $k_1$ (between 1.0 and 2.0), $b$ (usually 0.75) and $k_3$ (between 0 and 1000).
- **The Dirichlet prior** method of [[language-models-for-retrieval|Language Models for Retrieval]], with smoothing parameter $\mu$.

The paper's summary (Table 5) is that none of the three satisfies all six constraints unconditionally. The table below gives its verdicts in words. A condition on a parameter is one the paper derives as a bound; "conditional" marks a condition on the documents or terms instead.

| Formula | TFCs | TDC | LNC1 | LNC2 | TF-LNC |
|---|---|---|---|---|---|
| Pivoted | yes | conditional | yes | $s$ below a bound | $s$ below a bound |
| Dirichlet prior | yes | $\mu$ above a bound | yes | conditional | yes |
| Okapi | only if IDF ≥ 0 | conditional | only if IDF ≥ 0 | only if IDF ≥ 0 | only if IDF ≥ 0 |
| Okapi, modified IDF | yes | conditional | yes | yes | yes |

The analysis made four predictions, and the paper's experiments tested them on seven document sets built from TREC data, with four kinds of query (short or long, keyword or verbose) and average precision as the measure (§4).

**A bound on the slope.** For the pivoted formula, LNC2 holds only when the slope is below a bound. With $\lvert d_2 \rvert = \mathit{avdl}$, the paper (§3.1) derives $s \le \frac{1}{k - 1}\left(\frac{\mathit{tf}_1}{\mathit{tf}_2} - 1\right)$, where $\mathit{tf}_2 = 1 + \ln(1 + \ln c(w, d_2))$ is the term frequency part for the original document and $\mathit{tf}_1$ the same for the document repeated $k$ times. Evaluating the bound:

| $c(w, d_2)$ | 1 | 2 | 5 | 10 | 30 |
|---|---|---|---|---|---|
| $k = 2$ | 0.527 | 0.225 | 0.120 | 0.087 | 0.059 |
| $k = 3$ | 0.371 | 0.164 | 0.090 | 0.065 | 0.045 |
| $k = 4$ | 0.290 | 0.131 | 0.072 | 0.053 | 0.037 |

The bound tightens as the count or $k$ grows. The formula shows why: repetition multiplies the token length by $k$, while two logarithms let the term frequency part grow only slowly. The paper concludes that a reasonable slope should be small, below 0.4 even for small $k$ (in the table above, only a single occurrence with $k = 2$ allows more), and predicts poor performance for large $s$. TF-LNC also bounds $s$ from above, but the 2011 article (§3.1.1) notes that for small counts it gives no effective bound, since $s$ is at most 1. In the experiments the slope that maximized average precision was between 0.01 and 0.3 in every case reported (2004, Table 7), and performance was "significantly worse" when $s$ was large enough to violate LNC2 (§4.2). The slopes of 0.75 and 0.70 that Singhal, Buckley and Mitra (1996, Tables 1 and 2) found best on TREC were for pivoting the cosine normalization factor, a different quantity from the token length pivoted here, so the two sets of numbers are not in conflict. Pivoting byte size, a length closer to a token count, the same authors found 0.30 best (Table 4), at the top of Fang, Tao and Zhai's range; pivoting the number of distinct terms, 0.25 (Table 3).

**No bound for Okapi's length parameter.** The conditions found for Okapi put no bound on $b$. The paper therefore predicted that Okapi would be less sensitive to its length parameter than pivoted normalization is to $s$, and with $k_1 = 1.2$, $k_3 = 1000$ and $b$ from 0.1 to 1.0 its experiments found it so, in the comparison it plots for one document set (AP) with long keyword queries (§§3.2 and 4.2, Figure 2).

**A lower bound on the Dirichlet prior.** For the Dirichlet prior, the 2004 TDC gives a lower bound on $\mu$ (condition C4). For a term expected to occur once per document, the bound is the average document length times a difference of counts, so for discriminative words with high counts in a document $\mu$ needs to be at least about as large as the average document length (§3.3). In the experiments the best $\mu$ exceeded the average document length in every case reported (Table 8), and in the setting plotted (one document set, long keyword queries; Figure 3) a small $\mu$ performed noticeably worse.

**Negative IDF.** Okapi's IDF is negative for a term in more than half the documents. An extra occurrence of such a term lowers the score, which violates the term frequency and length constraints at once. Such terms are common words, which verbose queries contain, so the paper predicts that Okapi should do worse on verbose queries, and that replacing its IDF by the always-positive $\ln\frac{N + 1}{\mathit{df}(w)}$ should repair it. In the experiments Okapi was worse than the other formulas on verbose queries "in most cases" (below both in 12 of the 14 verbose runs of Table 9, by the site's count; on the Web set it tied or beat pivoted normalization), and the modified formula was significantly better than the original on them, with Wilcoxon signed-rank p-values all below 0.013 (§4.3, Table 9). The clipped probabilistic IDF of the SMART notation (Manning, Raghavan and Schütze, 2008, Figure 6.15) and the IDF that Lucene uses, described in [[okapi-bm25|Okapi BM25]], also keep the weight from going negative.

**The revision.** With the relaxed TDC, the 2011 article (Table VI) reports that pivoted normalization, the Dirichlet prior and both forms of Okapi satisfy TDC, and that the modified Okapi satisfies every constraint. The article also adds a fourth family, PL2, which satisfies TDC only when its parameter is above a bound. Its appendix establishes TDC by showing that each score increases with the term's discrimination value when the counts are fixed. With the relaxed TDC the Dirichlet prior satisfies TDC unconditionally, and the 2011 article finds no bound on $\mu$ (§3.1.5) and drops the hypothesis about $\mu$ from its experiments (§3.2.2), so the lower bound of 2004 no longer follows from the constraints.

## The vector space schemes against the constraints

Fang, Tao and Zhai (2004, 2011) analyze formulas normalized by token length. Four of the five vector space functions tested here are different: two have no normalization at all, and two divide by the length of a weight vector. This section tests all five. Each verdict is proved below or refuted by a computed case. In addition `tools/experiments/vsm/weighting_constraints.py` tests every cell on 20,000 random instances drawn with a fixed seed (790), half of them short documents (up to four other terms) and half long ones (up to 60 other terms, with query-term counts up to 120). The search can refute a verdict but cannot prove one, so no cell rests on it alone.

The cosine-normalized schemes raise a point of interpretation first. The constraints fix the token length $\lvert d \rvert$, but a cosine normalizer depends on how the tokens are spread over terms. Twenty tokens of one word give a short lnc vector, and twenty different words a long one. Taken literally, TFC1 can then be defeated by rearranging the words the constraint does not mention.

**Example (TFC1 as stated fails under cosine normalization).** For the query `insurance`, let $d_2$ have *insurance* once and one other word 19 times, and $d_1$ have *insurance* twice and 18 other words once each. Both have 20 tokens and $d_1$ has more occurrences of the query term. The lnc vector of $d_2$ has length $\sqrt{1 + 2.279^2} = 2.489$ and that of $d_1$ has length $\sqrt{1.301^2 + 18} = 4.438$. The lnc cosine scores are 0.121 for $d_2$ and 0.088 for $d_1$, and the pivoted scores 0.123 and 0.100. The document with fewer occurrences wins. (For ntc the roles reverse, because raw counts make the concentrated document's vector the long one: *insurance* twice with one other word 18 times scores 0.033, below *insurance* once with 19 other words once each, 0.067.)

That failure says something true about cosine normalization: it measures a different length from the one the constraints have in mind. The papers' own explanations describe the comparisons they intend. For TFC1, "the only difference between two documents is the occurrences of the query term". For TF-LNC, "$d_1$ is generated by adding more occurrences of the query term to $d_2$". For LNC1, the score should fall "if we add one extra occurrence" of a word not in the query (Fang, Tao and Zhai, 2004, §§2.1, 2.3 and 2.4). The constraints that leave other counts free are therefore read below in that like-for-like form:

- **TFC1 and TFC2.** $d_1$ is $d_2$ with occurrences of non-query words *replaced* by occurrences of $w$, as in the four-token example.
- **TFC3 and TDC.** The two documents agree on every term other than $w_1$ and $w_2$.
- **TF-LNC.** $d_1$ is $d_2$ with occurrences of $w$ added and nothing else changed.
- **LNC1.** It is taken in its 2011 form, with every other count held equal.

Read as printed, TF-LNC and the 2004 LNC1 fail under cosine normalization by the same rearrangement as TFC1.

**Example (TF-LNC and LNC1 as printed).** For TF-LNC, let $d_2$ have *insurance* once and one other word 19 times, and $d_1$ have *insurance* twice and 19 other words once each. Then $d_1$ has one more occurrence of the query term and is one token longer, as the constraint asks, but the lnc score falls from 0.121 to 0.086 and the pivoted score from 0.123 to 0.098. (For ntc the arrangement is again the opposite one, and the score falls from 0.067 to 0.032.) For the 2004 LNC1, let $d_1$ have *insurance* once and 19 other words once each, and let $d_2$ have *insurance* once and the first of those words twice. One non-query word has one more occurrence in $d_2$ and the query term's count is equal, so the constraint demands $f(d_1) \ge f(d_2)$. The scores are 0.067 and 0.183 under lnc, 0.067 and 0.135 under ntc, and 0.077 and 0.166 pivoted.

The unnormalized sums are not affected by the distinction, since they involve no count other than those of the query terms. In the table, a verdict for a cosine or pivoted scheme is for the like-for-like form.

| Constraint | Raw sum | Log sum | ntc cosine | lnc cosine | Pivoted lnc |
|---|---|---|---|---|---|
| TFC1 | holds | holds | holds | holds | holds |
| TFC2 | fails (equal steps) | holds | fails | fails | fails |
| TFC3 | fails (tie) | holds | holds | holds | holds |
| TDC (2004) | holds | fails | fails | fails | fails |
| LNC1 (2011 form) | holds, as an equality | holds, as an equality | holds | holds | holds |
| LNC2 | holds | holds | holds, as an equality | fails | fails for every fixed $s > 0$; a given document satisfies it only below a slope bound of its own |
| TF-LNC | holds | holds | holds, except for a document that is only $w$ | holds, with the same exception | holds |

No column is clean. Two of the failures are weaknesses the running example has already shown. The raw sum's equal steps are what let the car review win on five occurrences of *car* in [[tf-idf|TF-IDF Weighting]], and the sums' indifference to added words is the missing length normalization.

### The unnormalized sums

The raw and log sums score a document by $\sum_{t \in q} g(c(t, d))\,\mathit{idf}(t)$, where $g$ is the term frequency part: $g(c) = c$ for the raw sum and $g(c) = 1 + \log_{10} c$ (with $g(0) = 0$) for the log sum. The score involves no count other than those of the query terms, so the equal-length hypotheses play no part.

- **TFC1 and TF-LNC.** Both ask that a larger count of $w$ give a larger score. Both forms of $g$ are strictly increasing, with $g(0) = 0 < g(1) = 1$, and $\mathit{idf}(w) > 0$. Both constraints hold for both sums.
- **TFC2.** The raw sum's two steps are both $\mathit{idf}(w)$, so the strict inequality fails. For the log sum, the steps are $\mathit{idf}(w)\log_{10}\frac{c + 1}{c}$ and $\mathit{idf}(w)\log_{10}\frac{c + 2}{c + 1}$, and the first is larger because $(c + 1)^2 = c(c + 2) + 1 > c(c + 2)$.
- **TFC3.** With equal IDFs and counts $a, b \ge 1$, the raw sum gives both documents $(a + b)\,\mathit{idf}$, a tie. The log sum gives the concentrated document $1 + \log_{10}(a + b)$ and the spread one $2 + \log_{10}(ab)$, in units of the common IDF. The second is larger when $a + b < 10ab$, which always holds, since $a + b \le 2ab$ for $a, b \ge 1$.
- **TDC (2004).** For the raw sum, $f(d_1) - f(d_2) = \mathit{idf}(w_1)\big(c(w_1, d_1) - c(w_1, d_2)\big) + \mathit{idf}(w_2)\big(c(w_2, d_1) - c(w_2, d_2)\big)$. The totals are equal, so the second difference is minus the first, and $f(d_1) - f(d_2) = \big(c(w_1, d_1) - c(w_1, d_2)\big)\big(\mathit{idf}(w_1) - \mathit{idf}(w_2)\big) \ge 0$. The constraint holds. The log sum satisfies TFC3 and so, by the `best car` example, cannot satisfy this one. It also fails where the IDFs differ. For `car insurance`, take two documents that each contain *rate* once. The one with *insurance* three times scores 0.445, and the one with *insurance* twice and *car* once scores 0.517, although the first has more of the rarer term. (The raw sum gives them 0.903 and 0.727, as the constraint requires.)
- **LNC1.** Adding a non-query word changes neither sum. The constraint holds as an equality, which means these scores do not penalize length at all. Both fail the strict form of Fang and Zhai (2005).
- **LNC2.** Repeating a document $k$ times multiplies the raw sum by $k$ and adds $\log_{10} k$ times the IDFs of the matched terms to the log sum. Neither goes down. For the raw sum this is the flaw of [[tf-idf|TF-IDF Weighting]] seen from the other side: the constraint asks only that a longer document not be over-penalized, and says nothing against rewarding it $k$-fold.

The relaxed TDC of 2011 holds for the raw sum, since adding $k$ occurrences of $w_1$ and not $w_2$ changes the score by $k\big(\mathit{idf}(w_1) - \mathit{idf}(w_2)\big) > 0$. For the log sum it fails as printed, for an arbitrary $D$. If $D$ has *insurance* ten times and no *car*, adding one more *insurance* gives 0.615 and adding *car* gives 0.727: the first occurrence of the commoner term is worth more than the eleventh of the rarer one. It holds in the derived form, where $1 \le c(w_1, D) \le c(w_2, D)$. Then $\log_{10}\frac{c(w_1, D) + 1}{c(w_1, D)} \ge \log_{10}\frac{c(w_2, D) + 1}{c(w_2, D)}$, and multiplying the left side by the larger IDF and the right by the smaller keeps the inequality and makes it strict.

The same kind of case bears on the papers' own pivoted formula, which the 2011 article reports satisfies its TDC. Its term frequency part is 2.195 for a count of 10 and 2.223 for 11, a gain of 0.028 from unrounded values, against 1 for the first occurrence of a new term, and the two enlarged documents have the same length. Adding the commoner term therefore wins unless the rarer one's discrimination value is more than about 35 times larger, so the printed statement fails for that formula too. The appendix's test shows that the score increases with a term's discrimination value when the counts are fixed. For a formula in which each matched term contributes its discrimination value times a concave function of its count, that test together with TFC2 yields the derived form, where $c(w_1, D) \le c(w_2, D)$. It does not yield the statement for an arbitrary $D$, which the 2011 article prints. The derived form is the one the appendix's argument supports, and it is the form this page checks. This reading of the 2011 statement is the site's.

### Cosine normalization

For a one-term query, the cosine-normalized schemes (ntc and lnc) can be studied through one function. Write $x$ for the weight of $w$ in the document before normalization and $R$ for the sum of the squares of all the other weights. The cosine-normalized score is $\mathit{idf}(w)\,h(x, R)$ with

$$h(x, R) = \frac{x}{\sqrt{x^2 + R}}.$$

Three properties of $h$ settle five of the seven rows: it rises with the query term's own weight, falls as other terms gain weight, and rises by less at each step.

**Lemma.** For $x > 0$ and $R > 0$, $h$ is strictly increasing in $x$, strictly decreasing in $R$, and strictly concave in $x$. For $R = 0$, $h = 1$ whatever $x$ is.

**Proof.** Differentiating, $\partial h/\partial x = R\,(x^2 + R)^{-3/2} > 0$ and $\partial h/\partial R = -\tfrac{1}{2}x\,(x^2 + R)^{-3/2} < 0$. Differentiating the first again, $\partial^2 h/\partial x^2 = -3Rx\,(x^2 + R)^{-5/2} < 0$. If $R = 0$ then $h = x/\sqrt{x^2} = 1$.

- **TFC1, by replacement.** Replacing occurrences of other words by $w$ raises $x$ and lowers $R$. By the lemma the score rises. If the replacement leaves no other word, the score becomes $\mathit{idf}(w)$, its largest possible value.
- **TF-LNC.** In the like-for-like form, adding occurrences of $w$ raises $x$ and leaves $R$ alone, so the score rises when $R > 0$. If the document consists of $w$ only, the score is $\mathit{idf}(w)$ before and after, a tie.
- **LNC1.** In the 2011 form, adding a non-query word raises $R$ and leaves every query term's weight alone, so each term of the score falls. (This argument is per query term, with $x$ and $R$ taken for that term, and so covers queries of any size.)
- **TFC3.** With equal IDFs, let the unnormalized weights of the two terms in the spread document be $g_a$ and $g_b$ and that of the single term in the concentrated one be $g_{a+b}$, where $g_{a+b} \le g_a + g_b$ for both forms of $g$. Let $R$ be the squared weights of the remaining terms. The concentrated document scores $u\,g_{a+b}/\sqrt{g_{a+b}^2 + R}$ for a common factor $u$, and the spread one $u\,(g_a + g_b)/\sqrt{g_a^2 + g_b^2 + R}$. Since $g_a^2 + g_b^2 < (g_a + g_b)^2$, the second exceeds $u\,h(g_a + g_b, R)$, which is at least $u\,h(g_{a+b}, R)$ by the lemma. So the spread document scores strictly higher, even under ntc, where the two numerators are equal and the whole difference comes from the normalizer.
- **TDC (2004).** It fails, because TFC3 holds. With unequal IDFs the lnc scores of the two `car insurance` documents of the log-sum case are 0.249 and 0.269, and the ntc scores 0.286 and 0.288, the wrong way round again.
- **TFC2.** It fails even by replacement. In the four-token example the lnc steps are 0.036 and then 0.052: the last replacement removes the only other term, $R$ drops to 0, and the score jumps to its maximum. For ntc, take *insurance* once, *rate* once and *loan* 100 times, then replace *rate*, then one *loan*. The scores are 0.00151, 0.00301 and 0.00456, with steps of 0.00151 and 0.00155. What does hold, for a document that contains some term other than $w$, is the version in which the document grows, Constraint 3 of Fang and Zhai (2005): adding occurrences of $w$ with $R > 0$ fixed gives shrinking steps, because $h$ is concave in $x$ and $x$ grows by equal or shrinking amounts. A document consisting of $w$ alone scores $\mathit{idf}(w)$ at every count, so both steps are 0 and the strict constraint fails by a tie, the same exception as for TF-LNC.
- **LNC2.** Under ntc, repeating a document multiplies every weight by $k$ and the cosine does not change, which is the property the model was built for. Under lnc it adds $L = \log_{10} k$ to every nonzero weight, which changes the vector's direction. Write $g_i$ for the weights of the document's distinct terms, $x$ for that of $w$, and $\varphi(L) = (x + L)/\sqrt{\sum_i (g_i + L)^2}$. The derivative $\varphi'(L)$ has the sign of $\sum_i (g_i + L)^2 - (x + L)\sum_i (g_i + L) = \sum_i (g_i + L)(g_i - x)$. If $w$ is the document's most frequent term and not every term has the same count, every term of that sum is zero or negative and one is negative, so the score falls for every $k > 1$ and LNC2 fails. If $w$ is its least frequent term, the score rises. For *insurance* nine times and *rate* once, doubling lowers the score from 0.268 to 0.261. For the headline, whose counts are all equal, it stays at 0.174.

So the logarithm that repairs TFC2 for the unnormalized sum breaks LNC2 under cosine normalization. Adding the same amount to every weight evens them out, and the vector turns away from its dominant term. A document that is mostly about the query term is penalized for saying everything twice, which is what happened to the car review.

### Pivoted normalization and the cap on the slope

Pivoted lnc normalization divides the lnc numerator by $a + s\,\lvert \vec{V}(d) \rvert$ instead of the vector length, with $a = (1 - s)\,p > 0$. For a one-term query its score is $\mathit{idf}(w)\,x / (a + s\sqrt{x^2 + R})$, with $x$ and $R$ as for the cosine. Its derivative in $x$ is

$$\frac{a + sR/\sqrt{x^2 + R}}{\big(a + s\sqrt{x^2 + R}\big)^2},$$

which is positive even when $R = 0$. The numerator does not increase with $x$ and the denominator increases, so the derivative is decreasing and the score is strictly concave in $x$. It is decreasing in $R$, since $R$ appears only in the denominator. The arguments for TFC1, LNC1, TFC3 and the growing-document form of TFC2 therefore go through as for the cosine, with $a + s\sqrt{\cdot}$ in place of the square root. TF-LNC now holds without exception: a document consisting only of the query term scores 0.227 with one occurrence and 0.276 with five. The growing-document form needs no exception either. At $R = 0$ the derivative is $a/(a + sx)^2$, still strictly decreasing, and the document of *insurance* alone scores 0.227, 0.252 and 0.264 at counts 1, 2 and 3, with steps of 0.025 and 0.012. TFC2 by replacement still fails (the four-token example), and so does the 2004 TDC.

The one row that changes is LNC2. The constant $a$ in the divisor does not grow when the document is repeated, so the larger numerator can win. Whether it does depends on the slope and on the document.

**Example (a bound on the slope).** For *insurance* nine times and *rate* once, the weight of *insurance* is $x = 1.954$ and the vector's length is $n = 2.195$. Doubled, they are $x' = 2.255$ and $n' = 2.604$. The doubled document scores at least as high when $x'(a + sn) \ge x(a + sn')$, that is, when

$$\frac{(1 - s)\,p}{s} \ge \frac{x n' - x' n}{x' - x} = 0.456.$$

With $p = 2.310$ this is $s \le 0.835$. At $s = 0.75$ the score rises from 0.2645 to 0.2683. At $s = 1$, which is the lnc cosine, it falls from 0.2680 to 0.2608.

This is the same kind of result as the paper's bound for its own pivoted formula: LNC2 caps the slope, and the cap depends on the document. For this document the cap is high. It is not high in general, and no fixed slope above 0 satisfies LNC2 for every document.

**Example (long documents lower the cap).** A document with *insurance* ten times and 50 other words once each violates LNC2 at $s = 0.5$: its score for `insurance` is 0.1247, and 0.1175 when it is doubled. Its cap is $s \le 0.253$. A document with *insurance* 100 times and 100 other words once each violates it at $s = 0.25$: the score falls from 0.2080 to 0.1953, and the cap is $s \le 0.107$.

**Proposition.** For every slope $s$ with $0 < s \le 1$ there is a document that violates LNC2 under pivoted lnc normalization.

**Proof.** Take a one-term query $w$ and a document with $w$ occurring $c \ge 2$ times and $m$ other words once each, repeated $k$ times. Write $L = \log_{10} k$ and $x = 1 + \log_{10} c > 1$. Before repetition the weights are $x$ and $m$ ones, so the length is $n = \sqrt{x^2 + m}$. After it they are $x' = x + L$ and $m$ weights of $1 + L$, so $n' = \sqrt{(x + L)^2 + m(1 + L)^2}$. As in the example, the repeated document scores at least as high exactly when $(1 - s)\,p/s \ge (x n' - x' n)/(x' - x)$. For large $m$, $n = \sqrt{m} + O(1/\sqrt{m})$ and $n' = (1 + L)\sqrt{m} + O(1/\sqrt{m})$, so

$$x n' - x' n = \sqrt{m}\,\big[x(1 + L) - (x + L)\big] + O(1/\sqrt{m}) = \sqrt{m}\,L\,(x - 1) + O(1/\sqrt{m}).$$

Dividing by $x' - x = L$, the right-hand side of the condition is $\sqrt{m}\,(x - 1) + O(1/\sqrt{m})$, which grows without limit as $m$ does, while the left-hand side is fixed by $s$. So for $m$ large enough the condition fails. The cap on the slope is $p/(p + \text{right-hand side})$, and it tends to 0. For *insurance* ten times it is 0.190 with 100 other words, 0.023 with 10,000 and 0.002 with a million.

The condition $c \ge 2$ matters. A query term that occurs once among words that occur once has the same weight as all of them before and after repetition, and its score cannot fall.

So the contrast with the paper's formula is one of degree, not of kind. Both caps tend to 0, the paper's as the count of the query term grows and this one as the number of other words grows. Under repetition the token length grows by the factor $k$, while the lnc length grows by at most the factor $1 + \log_{10} k$, since every lnc weight is at least 1. The cap depends on how far the vector length outgrows the query term's weight: little on a short document dominated by the query term, so the cap is high there, and in proportion to $\sqrt{m}$ when $m$ single words each gain $\log_{10} k$, as the proof shows. Whether it is also why Singhal, Buckley and Mitra's tuned slopes for the cosine factor were so much larger than Fang, Tao and Zhai's for the token length, neither paper tests. The seeded search shows the same dependence on document size. Restricted to short documents (at most six terms) it finds no violation in 20,000 cases at slopes 0.25 and 0.5 and 100 at 0.75. With long documents included it finds 504, 3,919 and 8,402 at the three slopes. A search over short documents alone would have suggested, wrongly, that small slopes are safe.

## Terms used on this page

- **Constraint**: a statement that, for two or three documents differing in a stated way, one must not score lower than another. A necessary condition on a retrieval function, not a sufficient one.
- **Axiomatic analysis**: testing a scoring function against such constraints by algebra and counterexample, before any query is run.
- **TFC1, TFC2, TFC3**: the term frequency constraints (more occurrences score higher; with diminishing returns; two query terms covered beat one repeated).
- **TDC**: the term discrimination constraint, in its 2004 and relaxed 2011 forms.
- **LNC1, LNC2, TF-LNC**: the length constraints (added non-query words must not help; a repeated document must not lose; added query-term occurrences must help).
- **Token length** $\lvert d \rvert$: the number of term occurrences in a document. **Vector length** $\lvert \vec{V}(d) \rvert$: the Euclidean length of its weight vector, the divisor of cosine normalization.
- **Like-for-like reading**: a constraint read as an edit to one document (replace, add or repeat occurrences) with every other count held equal.
- **Pivot** $p$ and **slope** $s$: the parameters of pivoted normalization, which divides by $(1 - s)\,p + s$ times the old normalizer.

## Worked problems

The four problems are the site's own, posed on the vector space schemes and the running example. Their numbers are computed by `tools/experiments/vsm/weighting_constraints.py`.

**Problem 1 (Boolean term frequency).** The scheme bnc gives every term that occurs the weight 1 before cosine normalization. Decide whether it satisfies TFC1 in the replacement form, using the query `insurance` and three-token documents.

*Solution.* It does not: the constraint's strict inequality fails with a tie. Take *insurance* once and *rate* twice, and replace one *rate* by *insurance*. Both documents have the same two distinct terms, so both have the vector $(1, 1)$ of length $\sqrt{2}$, and both score $0.301/\sqrt{2} = 0.213$. A weight that ignores counts cannot reward a count. This is the tie between $d_1$ and $d_3$ in the eight-scheme table of [[tf-idf-variants|Variants of TF-IDF Weighting]], stated as a failed constraint.

**Problem 2 (augmented term frequency).** The augmented weight is $0.5 + 0.5\,c(t, d)/c_{\max}(d)$, with $c_{\max}(d)$ the largest count in the document. Without normalization, decide whether it satisfies TFC1 for the query `insurance` on five-token documents.

*Solution.* It fails whenever the query term is the most frequent term of both documents. With *insurance* three times and *rate* twice, the weight is $0.5 + 0.5 \times 3/3 = 1$ and the score 0.301. With *insurance* four times and *rate* once it is $0.5 + 0.5 \times 4/4 = 1$ and the score is again 0.301. The most frequent term always has weight 1, whatever its count. When the query term is not the most frequent, the constraint's conclusion does hold in these documents: *insurance* once of five scores $0.301 \times (0.5 + 0.5 \times 1/4) = 0.188$, and twice of five $0.301 \times (0.5 + 0.5 \times 2/3) = 0.251$.

**Problem 3 (the car review doubled).** Under lnc.ltc, decide whether the running example's car review $d_2$ (*auto* 1, *best* 2, *car* 5) satisfies LNC2 with $k = 2$ for the query `best car insurance`.

*Solution.* It violates it: the score falls from 0.455 to 0.449. The weights $1 + \log_{10} c$ are 1.000, 1.301 and 1.699, with length 2.362. Doubling the counts adds $\log_{10} 2 = 0.301$ to each, giving 1.301, 1.602 and 2.000, with length $\sqrt{1.693 + 2.567 + 4.000} = 2.874$. The document's matched terms are *best* and *car*, each with query weight 0.358 after the query's normalization:

- original: $0.358 \times (1.301 + 1.699)/2.362 = 0.358 \times 1.270 = 0.455$;
- doubled: $0.358 \times (1.602 + 2.000)/2.874 = 0.358 \times 1.253 = 0.449$.

The matched terms are the document's two most frequent, and the unmatched *auto* is its least frequent. Adding the same 0.301 to all three weights moves the vector toward *auto*, away from the query. The fall is small, but it is in the wrong direction, and it is on a document of the running example itself.

**Problem 4 (the slope that repairs it).** For the query `car` and the same doubled car review, find the slopes $s$ for which pivoted lnc normalization with $p = 2.310$ satisfies LNC2.

*Solution.* For this document it is satisfied for $s \le 0.814$. The weight of *car* is $x = 1.699$ with length $n = 2.362$, and after doubling $x' = 2.000$ with $n' = 2.874$. As in the example of a bound on the slope, the doubled document scores at least as high when

$$\frac{(1 - s)\,p}{s} \ge \frac{x n' - x' n}{x' - x} = \frac{1.699 \times 2.874 - 2.000 \times 2.362}{0.301} = \frac{4.883 - 4.724}{0.301} = 0.527,$$

from unrounded values. Solving for $s$ gives $s \le p/(p + 0.527) = 0.814$. The slope of 0.75 used in the vector space articles satisfies it, and the cosine, $s = 1$, does not.

## A failed constraint locates a fault; a passed one guarantees nothing

Each constraint compares documents that differ in one stated way (an occurrence more, a word more, occurrences moved between terms, the whole document repeated) and asks only which way the score moves. A failure therefore names the edit a formula mishandles and the part responsible: the raw sum's linear term frequency, which gives the hundredth occurrence as much as the first; a logarithm under cosine normalization, which turns a repeated document away from its dominant term; Okapi's IDF below zero. Where the papers tested such failures on TREC data, they marked where a formula did worse: Okapi on verbose queries in most of their runs, and pivoted normalization at slopes large enough to violate LNC2. A pass guarantees nothing. The constraints are necessary conditions, and the authors stress that satisfying all of them does not guarantee good performance. The site's random search has the same asymmetry: it can find a violation but can only fail to find one, and over short documents alone it found no violation of LNC2 by pivoted normalization at slopes 0.25 and 0.5, where a search that included long documents found 504 and 3,919. Under cosine normalization even the passes depend on reading the constraints as edits to one document, since as printed they leave the other words free to be rearranged, and no vector space scheme here satisfies every constraint.

None of this replaces measurement. [[retrieval-evaluation|Retrieval Evaluation]] explains the test collections and measures, average precision among them, on which such predictions are checked. [[okapi-bm25|Okapi BM25]] gives the saturating term frequency, the length parameter $b$ on which the constraints put no bound, and the IDF with 1 added inside the logarithm that Lucene uses to keep the weight positive. [[language-models-for-retrieval|Language Models for Retrieval]] shows how Dirichlet smoothing supplies an IDF-like weight and length normalization, and measures its $\mu$ on Cranfield. [[document-similarity|Finding Similar Documents]] returns to the cosine and uses it to compare every document of a collection with every other.

## References

- Fang, H., Tao, T., and Zhai, C. (2004). A formal study of information retrieval heuristics. In *Proceedings of SIGIR 2004*, 49–56.
- Fang, H., Tao, T., and Zhai, C. (2011). Diagnostic evaluation of information retrieval models. *ACM Transactions on Information Systems*, 29(2), Article 7.
- Fang, H., and Zhai, C. (2005). An exploration of axiomatic approaches to information retrieval. In *Proceedings of SIGIR 2005*, 480–487.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 6.4.3 and 6.4.4. Cambridge University Press. Online edition (2009); section and figure numbers follow it.
- Singhal, A. (2001). Modern information retrieval: a brief overview. *Bulletin of the IEEE Computer Society Technical Committee on Data Engineering*, 24(4), 35–43. Cited from Fang, Tao, and Zhai (2004).
- Singhal, A., Buckley, C., and Mitra, M. (1996). Pivoted document length normalization. In *Proceedings of SIGIR 1996*, 21–29.
