---
title: BM25F
summary: Extending BM25 to documents with fields such as title, body and anchor text. Why adding separately saturated per-field BM25 scores lets a term spread across fields escape saturation, argued from eliteness; how BM25F weights and length-normalizes each field's count, adds the counts and saturates once, in its simple and per-field versions; a worked comparison on three two-field documents, with a proof that no reweighting of a sum with one shared saturation ranks them as BM25F does; BM25F traced on this site's search index; how the field weights and k1 are tuned together; and where BM25F is used. Worked problems on pseudo frequencies, the copied-document reading and the rescaling of k1.
tags: information retrieval, probabilistic models, BM25, fields, ranking
parent: probabilistic-retrieval
---

BM25F (Robertson, Zaragoza and Taylor, 2004) extends [[okapi-bm25|BM25]] to documents with fields. It weights and length-normalizes each field's count of a term, adds the counts and saturates the total once, so with a title weight of 3 one title occurrence counts as three body occurrences. Summing separately saturated per-field BM25 scores lets a term spread across fields escape saturation; with one shared $k_1$, no reweighting of that sum ranks three small documents as BM25F does (proved here). On a November 2026 snapshot of this site's index (60 known-item queries, used for tuning; exact-title rule off), BM25F put the target first for 57 queries, per-field summing for 52 and concatenated-field BM25 for 50. Limits: one IDF per term, whose right form for fields is open, and more parameters to tune.

Every record in the Cranfield collection has a title as well as the text of its abstract. Abstract 390, the theoretical paper that [[okapi-bm25|BM25]] ranks fourth for query 185, *experimental studies on panel flutter*, is titled *some panel-flutter studies using piston theory*. The site's Cranfield experiments index title and text together as one bag of words, so a *panel* in that title counts exactly like a *panel* in the text. Yet an author writes a title to say what the paper is about, so a query word there is plausibly stronger evidence. [[zones-and-weighted-zone-scoring|Weighted zone scoring]] gives a title match more weight when the matches are all or nothing. BM25 counts occurrences and saturates them, so giving a title word more weight must not break that saturation; BM25F is the extension of BM25 that Robertson and colleagues proposed for documents with fields.

The obvious answer is to compute a BM25 score for each field and add the scores with weights. Robertson and Zaragoza (2009, §3.6.1) call this "an obvious practical approach", and argue that its assumptions are "a little unreasonable"; Zaragoza and colleagues (2004, §4.1) summarize the earlier finding that combining BM25 scores across fields "can lead to a dangerous over-estimation of the importance of the term". **BM25F**, the alternative that Robertson, Zaragoza and Taylor (2004) proposed, combines a term's occurrences across the fields into one weighted, length-normalized count, its **pseudo term frequency**, and saturates that once. In Robertson and Zaragoza's argument the order matters because the saturation is BM25's model of diminishing returns, and the returns diminish for the document's topic, not for each field separately.

This page assumes [[okapi-bm25|Okapi BM25]] and the eliteness of [[two-poisson-model|The 2-Poisson Model and Eliteness]]. It is the home of BM25F, its pseudo term frequency and the case against summing per-field BM25 scores; [[how-this-search-works|How This Search Works]] describes the site's search engine as it stands. It follows Robertson and Zaragoza (2009, §3.6 and §5.2) and Zaragoza et al. (2004, §4.1). The two-field example and the worked problems are computed by `tools/experiments/search/bm25f_example.py`, the numbers from the site's index by `tools/experiments/search/bm25f_site.py`, and the figures by `tools/figures/bm25f.py`, all in the site's repository.

## Adding field scores lets a term escape saturation

BM25's term frequency component saturates. For a document of average length it is $\frac{\mathit{tf}\,(k_1 + 1)}{\mathit{tf} + k_1}$, which rises steeply over the first few occurrences and then levels off toward $k_1 + 1$. [[okapi-bm25|Okapi BM25]] explains the curve as a design choice shaped after the [[two-poisson-model|2-Poisson model]], in which once a document is clearly about a term's concept, further occurrences add little.

Adding per-field scores applies the saturation separately in each field. Each field's first occurrence then receives the steep early part of its own curve, and the sum can far exceed what any amount of evidence in one field could produce. Take two fields, title weighted 3 and body weighted 1, with $k_1 = 1.2$. Under per-field summing the most a term can contribute is $(3 + 1) \times 2.2 = 8.8$ times its IDF, four times the maximum of 2.2 times the IDF that BM25 allows a term in one field.

A document that mentions a query term once in the title and once in the body is thereby treated as though it held two independent pieces of evidence. Robertson and Zaragoza (2009, §3.6.1) argue that occurrences in different fields are evidence about one question, whether the document is about the term, and so should be combined before the diminishing returns are applied.

### The argument from eliteness

The objection to per-field summing can be put in the terms of the 2-Poisson model. There, a document is either *elite* for a term (it is about the term's concept) or not. The term frequency is evidence about that hidden property, and BM25's saturating curve is shaped to mimic how the evidence from a given frequency levels off.

Robertson and Zaragoza (2009, §3.6.1) point out that scoring each field with its own curve and adding the results amounts to two assumptions:

- that each term has a separate eliteness property in each field, title-eliteness and body-eliteness;
- that these properties are independent given relevance, as BM25 assumes of different terms.

They call this "a little unreasonable". The assumption they propose instead is that eliteness belongs to the term and the document and is shared across fields, while the relationship between eliteness and frequency differs by field. Their illustration is an author who has chosen a topic: they "expect a title to be much denser in topic-specific terms than an average body sentence" (§3.6.1). Under that assumption, the evidence for eliteness should be accumulated over all fields first, the saturation applied once to the total, and only then the terms combined. That is the order BM25F uses.

### What a title occurrence is worth

The difference between the two orders shows in what a single title occurrence is worth in body occurrences. Take the two-field setting above (title weight 3, body weight 1, $k_1 = 1.2$), with IDF 2.0 and every field of average length.

**Example (one title word against any amount of body text).** Under per-field summing, no number of body occurrences scores as much as one title occurrence. The title occurrence scores $3 \times 2.0 \times \frac{1 \times 2.2}{1 + 1.2} = 6.0$. The body's score for $n$ occurrences is $2.0 \times \frac{2.2\,n}{n + 1.2}$, which is below $2.0 \times 2.2 = 4.4$ for every $n$ and approaches 4.4 as $n$ grows without limit (4.348 at 100 occurrences). So under summing, one word in the title outweighs any amount of body text, a ratio that no weight setting chose.

- **BM25F.** One title occurrence adds 3 to the pseudo frequency, so it scores exactly what three body occurrences score, $2.0 \times \frac{3 \times 2.2}{3 + 1.2} = 3.143$. The weight 3 means what it says.
- **A second title occurrence.** On top of the first, it adds 2.250 under summing, more than the first body occurrence earns (2.000), because the title's curve is multiplied by 3. Under BM25F it adds 0.524, since the shared curve is already flattening.

{{figure: score-curves.svg | Score of one term against its number of body occurrences, for documents with no, one, and two title occurrences (title weight 3, IDF 2, all fields of average length). Left: with per-field scores summed, notice that each title occurrence lifts the whole curve, and the curves with a title occurrence lie entirely above the dotted line at 4.4, the most any number of body occurrences could score. Right: with BM25F, all three curves are the same saturating curve shifted by three body occurrences per title occurrence, and all approach the single limit of 4.4.}}

Adding per-field scores also makes the field weights hard to read. The weight multiplies a value that has already been saturated, so it scales the field's maximum contribution along with its first occurrence, and it has no reading in occurrences. In the simple version of BM25F, described next, an integer weight has one: a weight of 3 counts the field as if its text appeared three times (Robertson and Zaragoza, 2009, §3.6.4).

## The BM25F formula

BM25F turns every field's occurrences into body-equivalent occurrences, adds them up, and saturates the total once.

**The formal version.** BM25F first forms a single **pseudo term frequency** for each term in each document, weighting each field's frequency and normalizing it by that field's length:

$$\widetilde{\mathit{tf}}_{t,d} = \sum_{f} w_f \, \frac{\mathit{tf}_{t,f,d}}{B_{f,d}}, \qquad B_{f,d} = (1 - b_f) + b_f\, \frac{l_{f,d}}{\bar{l}_f},$$

where:

- $\mathit{tf}_{t,f,d}$ is the number of occurrences of $t$ in field $f$ of document $d$;
- $w_f$ is the field's weight;
- $l_{f,d}$ is the field's length in $d$, and $\bar{l}_f$ the average length of that field across the collection;
- $b_f$, between 0 and 1, is the field's length normalization parameter.

The score then applies the saturation once:

$$\mathrm{BM25F}(d, q) = \sum_{t \in q} \mathrm{IDF}(t)\, \frac{\widetilde{\mathit{tf}}_{t,d}\,(k_1 + 1)}{\widetilde{\mathit{tf}}_{t,d} + k_1}.$$

In words: a term earns at most $k_1 + 1$ times its IDF however its occurrences are spread over the fields, and each field's occurrences are first converted, by its weight and its own length, into a common currency. Length normalization sits inside the field sum, so each field is normalized by its own typical length; a long body and a long title are long in different senses, and one document-level length would conflate them. Zaragoza and colleagues (2004, §4.1) used this per-field form at TREC, and Robertson and Zaragoza (2009, eqs. 3.19 to 3.21) give it as BM25F. They write the weight as $v_s$ and the field (a *stream*) as $s$, and they omit the $(k_1 + 1)$ factor, which multiplies every score by the same constant and so does not change the ranking (§3.5.1).

**The simple version.** The original proposal (Robertson, Zaragoza and Taylor, 2004) normalized by a single document length; Robertson and Zaragoza (2009, eqs. 3.16 to 3.18, §3.6.3) call it the simple BM25F. It forms a weighted term frequency and a weighted document length,

$$\mathit{tf}'_{t,d} = \sum_f w_f\, \mathit{tf}_{t,f,d}, \qquad L'_d = \sum_f w_f\, l_{f,d}, \qquad L'_{\mathrm{avg}} = \text{the average of } L'_d \text{ over the collection},$$

and applies ordinary BM25 to them with one $b$:

$$\mathrm{IDF}(t)\, \frac{\mathit{tf}'_{t,d}}{\mathit{tf}'_{t,d} + k_1\left(1 - b + b\, L'_d / L'_{\mathrm{avg}}\right)}.$$

Both versions do the same two things in the same order: they add the fields' weighted frequencies into one number per term, and only then apply the saturation, once. They differ only in where the length normalization sits, on the whole document in the simple version and on each field in the other.

### BM25F reduces to BM25

A new formula should give back the old one when there is nothing new to model. Two special cases show that BM25F generalizes BM25 rather than replacing it.

**One field.** With a single field of weight 1, the pseudo frequency is $\mathit{tf}/B_d$, and the term score is

$$\mathrm{IDF}(t)\,\frac{(\mathit{tf}/B_d)(k_1 + 1)}{\mathit{tf}/B_d + k_1} = \mathrm{IDF}(t)\,\frac{\mathit{tf}\,(k_1 + 1)}{\mathit{tf} + k_1 B_d},$$

after multiplying the numerator and denominator by $B_d$. Since $k_1 B_d = k_1\left(1 - b + b\,L_d/L_{\mathrm{avg}}\right)$, this is exactly BM25. Dividing the frequency by $B_d$ before saturating is the same as scaling $k_1$ by $B_d$ inside the saturation, which is how [[okapi-bm25|Okapi BM25]] writes it.

**Integer weights, one shared $b$.** If the weights of the simple version are integers, it is ordinary BM25 applied to a document in which each field's text has been copied $w_f$ times (Robertson and Zaragoza, 2009, §3.6.4). The reason is a count. In the copied document, term $t$ occurs $\sum_f w_f\, \mathit{tf}_{t,f,d}$ times, which is $\mathit{tf}'_{t,d}$. The copied document has $\sum_f w_f\, l_{f,d}$ tokens, which is $L'_d$, and the average of that over the collection is $L'_{\mathrm{avg}}$. BM25 on the copied collection therefore computes exactly the simple formula; Problem 2 below checks one case. Robertson and Zaragoza note that the picture "does not apply directly to the version with variable $b$" (§3.6.4). In this page's reading, the weights there still count occurrences, but occurrences already scaled by their field's own normalizer.

### One IDF over whole documents

BM25F keeps one IDF per term, computed over whole documents: a term's document frequency counts the documents that contain it in any field. Robertson and Zaragoza (2009, §3.6.3) report that computing IDF on the entire collection, disregarding fields, "worked well in practice" in their experiments, and that it "can lead to degenerate cases", such as a field so verbose that it contains most terms for most documents. They leave the proper definition of IDF for fielded documents to "further research".

## Three documents under both methods

The two methods can be set side by side on three small documents. Take two fields: title, with weight 3 and $b = 0.5$, and body, with weight 1 and $b = 0.75$. Let $k_1 = 1.2$ and take a term with IDF 2.0. Three documents contain the term. All their fields are of average length except Z's body, which is twice the average.

**Example (a tie under BM25F, a factor of two under summing).** Document X has one title occurrence and one body occurrence. Document Y has four body occurrences and none in the title. Under BM25F they tie. A title occurrence is worth three body occurrences, as the weights say, so both have a pseudo frequency of 4 and score 3.385. Under per-field summing X scores 8.000, more than twice Y's 3.385, because its single title occurrence and single body occurrence each receive the steep first step of a separate saturation curve.

The table gives both scores for all three documents, with the pseudo frequency that BM25F saturates.

| Document | Title occurrences | Body occurrences | Sum of field scores | Pseudo tf | BM25F |
|---|---|---|---|---|---|
| X | 1 | 1 | 8.000 | 4.000 | 3.385 |
| Y | 0 | 4 | 3.385 | 4.000 | 3.385 |
| Z (body twice the average length) | 1 | 4 | 8.885 | 5.286 | 3.586 |

Z has one more title occurrence than Y, but its body is long, so its four body occurrences are discounted by the length normalization. BM25F ranks it a little above X and Y. Per-field summing ranks it about 11 percent above X and far above Y. So the two methods disagree most about Y, the document whose evidence is all in one field.

The intermediate values, rounded to three decimals, are:

- **X under summing.** Title: $3 \times 2.0 \times \frac{1 \times 2.2}{1 + 1.2} = 6.000$. Body: $2.0 \times \frac{2.2}{2.2} = 2.000$. Sum 8.000.
- **X under BM25F.** Pseudo frequency $3 \times 1/1 + 1 \times 1/1 = 4$. Score $2.0 \times \frac{4 \times 2.2}{4 + 1.2} = 3.385$.
- **Y.** One field only, so both methods give $2.0 \times \frac{4 \times 2.2}{4 + 1.2} = 3.385$. When all the evidence is in one field, summing and BM25F agree.
- **Z.** The body normalizer is $B = 0.25 + 0.75 \times 2 = 1.75$, so the body contributes $4/1.75 = 2.286$ to the pseudo frequency, which is $3 + 2.286 = 5.286$, and BM25F gives $2.0 \times \frac{5.286 \times 2.2}{5.286 + 1.2} = 3.586$. Summing gives the title's 6.000 plus the body's $2.0 \times \frac{4 \times 2.2}{4 + 1.2 \times 1.75} = 2.885$, for 8.885.

### No reweighting repairs a sum with one shared saturation

The comparison of X, Y and Z used the same weights, 3 and 1, in both methods, and a sum of field scores might still be made to rank like BM25F with other weights. When both field scores saturate with the same $k_1$, as here, it cannot, and three documents are enough to prove it.

The plan of the proof: BM25F says that X and Y are equally good and that a document with two title occurrences is better than both, and no pair of weights on the two field scores can say both things at once.

**The formal version.** Let a sum of field scores be $a\, s(\mathit{tf}_{\text{title}}) + c\, s(\mathit{tf}_{\text{body}})$ with any weights $a, c \ge 0$, not both zero, where $s(x) = 2.0 \times \frac{2.2\,x}{x + 1.2}$ is one field's BM25 score for this term at average length. The values needed are $s(1) = 2.000$, $s(2) = 2.750$ and $s(4) = 3.385$. Add a third document W with two title occurrences and none in the body, all fields of average length. Under BM25F, with weights 3 and 1:

| Document | Title occurrences | Body occurrences | Pseudo tf | BM25F |
|---|---|---|---|---|
| W | 2 | 0 | 6 | $2.0 \times \frac{6 \times 2.2}{6 + 1.2} = 3.667$ |
| X | 1 | 1 | 4 | 3.385 |
| Y | 0 | 4 | 4 | 3.385 |

So BM25F ranks W above X, and Y level with X. For the sum to agree, two conditions must hold.

1. *Y is not below X.* That is $c\, s(4) \ge a\, s(1) + c\, s(1)$, or $a \le \frac{s(4) - s(1)}{s(1)}\, c = 0.692\, c$.
2. *W is above X.* That is $a\, s(2) > a\, s(1) + c\, s(1)$, or $a > \frac{s(1)}{s(2) - s(1)}\, c = 2.667\, c$.

The first needs $a \le 0.692\,c$ and the second needs $a > 2.667\,c$. If $c > 0$ these contradict each other. If $c = 0$ the first forces $a \le 0$, so both weights are zero, which was excluded. No weights satisfy both, so no weighted sum of the two field scores orders W, X and Y as BM25F does. The script `bm25f_example.py` also searches every pair of weights from 0 to 20 in steps of 0.01 and finds none.

**Example (what the proof covers).** The argument is a proof for this setting, not a general theorem: both field scores saturate with the same $k_1 = 1.2$, the fields are of average length, and BM25F uses weights 3 and 1. A sum whose body score has its own, much larger $k_1$ can order W, X and Y as BM25F does. With a body $k_1$ of 1,000 and the title's still 1.2, the weights $a = 2.988\,c$ put Y level with X, at 7.976 for $c = 1$, and W above both, at 8.217. Any body $k_1$ above 32 allows this, and none at or below 32 does. The threshold follows from the two conditions with a body score $s_b$ of its own: they can hold together exactly when $\frac{s_b(1)}{0.75} < \frac{s_b(4) - s_b(1)}{2}$, that is $s_b(4) > \frac{11}{3}\, s_b(1)$, where 2.000 and 0.750 are the title's $s(1)$ and $s(2) - s(1)$. For a BM25 curve with constant $k$ the IDF and the factor $k + 1$ cancel, and the inequality becomes $\frac{4}{4 + k} > \frac{11/3}{1 + k}$, or $12(1 + k) > 11(4 + k)$, which is $k > 32$. A very large $k_1$ makes the body score nearly linear in the count, and in the limit where both field scores are linear, the sum with weights 3 and 1 is the pseudo frequency itself, which ranks single-term documents of average length exactly as BM25F does. What the three documents show is that the natural rival of BM25F, a sum of field scores with one shared saturation, cannot be repaired by reweighting.

The same conclusion can be read from one number. Write $F(i, j)$ for the score of a document with $i$ title and $j$ body occurrences. For any function of the form $g(i) + h(j)$, the *mixed difference* $F(1,1) - F(1,0) - F(0,1) + F(0,0)$ is zero, because $g$ and $h$ each appear once with each sign. For BM25F it is $3.385 - 3.143 - 2.000 + 0 = -1.758$. The second occurrence, in whichever field it falls, is worth less because of the first: the fields share one curve. A sum of separate field scores has no term through which one field's count can affect the other's contribution. The counterexample shows more than the mixed difference does, since it concerns the ranking and not only the score values.

## BM25F on this site

The search box of this site ranks its pages with BM25F (`app/search.py`), which makes it a small but complete fielded index with real queries; the Cranfield experiments do not separate the fields. [[how-this-search-works|How This Search Works]] describes the whole engine as it stands and works a current score by hand. This section uses the engine only to compare BM25F with per-field summing. Since 18 November 2026 the site's full search results fuse this BM25F ranking with a dense ranking by reciprocal rank fusion, while the instant results stay BM25F alone; [[hybrid-retrieval|Hybrid Retrieval]] analyzes that kind of combination, and [[dense-passage-retrieval|Dense Passage Retrieval]] compares a dense retriever with this BM25F ranker on the site's passages.

The numbers in this section come from a snapshot of the index taken in November 2026, when it held 152 articles. They shift whenever a page is added or edited, so the exact values, counts and even rankings below may not hold for the site as it stands. The script `tools/experiments/search/bm25f_site.py` rebuilds the index from the current pages and recomputes every one of them. What the section illustrates, the gap between BM25F and per-field summing, does not rest on the exact values.

### The site's fields and parameters

At the time of the snapshot, each article was split into four fields:

| Field | Contents | Weight $w_f$ | $b_f$ | Average length (tokens) |
|---|---|---|---|---|
| title | the article's title | 12 | 0.5 | 3.8 |
| summary | the one-paragraph summary and the tags | 1 | 0.5 | 54.9 |
| headings | all section headings, joined | 4 | 0.5 | 29.1 |
| body | the text, with math and code removed | 1 | 0.5 | 2,117.2 |

A fifth field, *math*, was added after the snapshot. It holds the names of the Greek letters used in a page's formulas, with weight 0.1 and $b_f = 0.5$, so that a search for *lambda* can find a $\lambda$ without letting formulas outrank prose. The other weights, the $b_f$ and $k_1$ are unchanged (`app/search.py`, checked 20 December 2026).

Lengths count stop words, since their positions are kept for phrase queries. The title, summary and headings weights (the body's fixed at 1), $k_1 = 1.2$ and the body's $b$ were chosen by a grid search that maximized mean reciprocal rank on the first half of a list of known-item queries (`tools/search/queries.tsv`, tuned with `tools/search/evaluate.py --tune`) and checked on the second half. In such a list, each query has one article that should come first, and the reciprocal rank of a query is one over the rank at which that article appears. The implementation follows Robertson and Zaragoza (2009, eq. 3.21) closely. It omits the $(k_1 + 1)$ factor, and it uses one IDF over whole pages, Lucene's $\ln\left(1 + \frac{N - \mathit{df} + 0.5}{\mathit{df} + 0.5}\right)$. Its term score is therefore

$$\mathrm{IDF}(t)\,\frac{\widetilde{\mathit{tf}}_{t,d}}{k_1 + \widetilde{\mathit{tf}}_{t,d}},$$

which is at most the IDF itself.

**Example (what a title weight of 12 buys).** A single occurrence in a title of average length earns about 91 percent of a term's maximum score on its own. A title of average length (3.8 tokens) has $B = 1$, so one occurrence there adds 12 to the pseudo frequency, and the saturation factor is $12/13.2 = 0.91$. The weight of 12, which looks large next to the body's 1, makes a single title word nearly saturate the term, which suits a known-item search.

Robertson and Zaragoza (2009, §5.2, eq. 5.1) propose a starting value of $k_1$ for BM25F: BM25's $k_1$ scaled by the ratio of the weighted to the unweighted average document length, "because the stream weights in effect rescale the tf values". For the snapshot the ratio is $\frac{12 \times 3.8 + 54.9 + 4 \times 29.1 + 2{,}117.2}{3.8 + 54.9 + 29.1 + 2{,}117.2} = 1.06$ (rounded), because the body dominates both sums. So the suggested $k_1$ would be about 1.27, close to the 1.2 the tuning chose.

### The term pagerank traced through four fields

For the query *pagerank* in the snapshot, the term occurs in 9 of the 152 articles (this one among them), so its IDF is $\ln(1 + 143.5/9.5) = 2.779$. In the article [[pagerank|PageRank]] it appears in every field:

| Field | tf | Length | $B_f$ | $w_f\,\mathit{tf}/B_f$ |
|---|---|---|---|---|
| title | 1 | 1 | $0.5 + 0.5 \times 1/3.8 = 0.63$ | 19.04 |
| summary | 3 | 72 | 1.16 | 2.60 |
| headings | 2 | 102 | 2.25 | 3.55 |
| body | 48 | 5,445 | 1.79 | 26.88 |

The table's inputs are rounded and its last column is not: the column was computed from the unrounded lengths and averages. The title row shows the difference. With the average title length rounded to 3.8, $B_f = 0.632$ and $12/0.632 = 19.00$. The unrounded average was a little above 3.8. A value of 19.04 is what a total of 583 or 584 title tokens over the 152 articles gives (an average of 3.84 either way, and $B_f = 0.630$); neighboring totals give 19.03 or 19.05.

The pseudo frequency is the sum of the last column, $19.04 + 2.60 + 3.55 + 26.88 = 52.07$, about 52.1, and the saturation factor is $52.1/(1.2 + 52.1) = 0.977$. The term score is $2.779 \times 0.977 = 2.72$, close to the ceiling of 2.78. Per-field summing would instead give each field its own factor, $w_f$ times $x/(1.2 + x)$ for that field's normalized frequency $x$, and add them. That gives a score of 28.3, ten times the ceiling that BM25F respects.

For a one-word query the inflation hardly matters: every article is inflated by the same rule, and both methods put *PageRank* first. It matters when a query has several words and the inflation favors whichever word happens to appear in many fields of one article.

### A query where summing and BM25F disagree

The known-item query *watch a web page for changes* is meant to find [[monitoring-websites|Monitoring Websites]]. After stop-word removal and stemming it has four terms. In the snapshot, *watch* is rare (it occurs in 8 articles), and *web*, *page* and *chang* are common. The figure shows each term's contribution, under both methods, to the article that each method ranks first.

{{figure: site-query.svg | Per-term contributions to the score of two articles for the query "watch a web page for changes", in the November 2026 snapshot of this site's index. Notice that under BM25F (second and fourth bars) the rare word watch contributes the most to Monitoring Websites, which ranks first. Under per-field summing (first and third bars), the common word web, which appears in Web Crawling's title, summary, headings, and body, is scored once per field and swells to about 12, ten times its BM25F contribution, so Web Crawling wins.}}

The article *Web Crawling* contains *web* in all four fields. Under per-field summing each field contributes its own saturated score, weighted by up to 12, so *web*, a common term with IDF about 1.23, contributes about 12.2. Under BM25F the same four fields are pooled into one pseudo frequency of about 38, and the term contributes 1.20, a little under its IDF of about 1.23. In *Monitoring Websites* the rare and specific word *watch* occurs in the summary and the body, and under BM25F it contributes the most of any term and decides the ranking. The totals, from the snapshot's data file (`tools/experiments/search/data/bm25f_site.json`), are 5.34 for *Monitoring Websites* against 4.94 for *Web Crawling* under BM25F, and 8.41 against 16.71 under summing.

One query could be a fluke. Over the whole list of known-item queries (60 at the time of the snapshot), the scoring function makes a visible difference. The comparison below uses three functions with the same parameters, and switches off the search's rule that puts exact title matches first, so that only the scoring differs:

| Scoring | Queries with the target first (of 60) | Mean reciprocal rank |
|---|---|---|
| BM25F, as deployed | 57 | 0.975 |
| Per-field BM25, weighted and summed | 52 | 0.915 |
| BM25 on the four fields concatenated | 50 | 0.904 |

Concatenating the fields throws away the knowledge that a title word matters more than a body word. Summing per-field scores keeps that knowledge but inflates terms spread across fields. BM25F keeps the first without the second. The list is small and was used to tune the weights, so the comparison favors the deployed function somewhat. The per-query failures of the alternatives are of the two kinds the argument above predicts:

- common words that appear in many fields of the wrong article;
- articles whose titles alone should have decided the ranking.

### Saturation and the title bonus

Saturation has a cost of its own, which appeared after the snapshot as the site grew. A term that already saturates in one article's title is near its ceiling of the IDF, and an article that mentions the same term fifty times in its body is near the same ceiling, so a large title weight cannot separate them. In November 2026 the query `bm25` began to rank *Comparing Ranking Models* above *Okapi BM25*.

Since 9 November 2026 the search has added a small bonus, outside the saturation, to a page whose title terms $T$ contain every query term in $Q$. The bonus is $2 \times |Q| / |T|$, counting distinct terms, so it is larger the more of the title the query covers. On the known-item list it fixed `bm25` without costing any other query, and the result was the same for any weight from 0.5 to 8 (`tools/search/evaluate.py`). [[how-this-search-works|How This Search Works]] traces the bonus and the exact-title rule on a current query.

### Why the browser can rank like the server

BM25F combines fields before saturating, but it still adds up over query terms: a document's score is a sum of one contribution per term, and each contribution depends only on the term and the document. The site exploits this. When it starts, it precomputes the BM25F contribution of every pair of a term and a page, the browser receives those numbers, and its instant results only add them up (`app/static/js/search-core.js`). This is the same move as storing precomputed impacts in an index, described in [[implementing-bm25|Implementing BM25]], and it works for BM25F because the pooling happens within each term, never across terms. The same additivity gives every term a largest possible contribution, and [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] uses those per-term bounds to skip postings on this site's BM25F index without changing the top results.

## Tuning the field weights

BM25F has more parameters than BM25: a weight and a length normalization parameter for every field, plus $k_1$ (Robertson and Zaragoza, 2009, chapter 5 introduction). They are set by tuning on queries with relevance judgments. Robertson and Zaragoza describe it as maximizing a retrieval measure (their examples are average precision, precision at $k$, mean reciprocal rank and [[ndcg|discounted cumulative gain]]) over the parameters, and note that such measures are expensive to evaluate, not smooth, and have local maxima and plateaus. Their practical tools (§5.1, §5.2) are a grid of allowed values (in most of their experiments, no finer than the second decimal), a one-parameter "robust line search", and greedy ways of extending it to several parameters.

The weights and $k_1$ cannot be tuned apart, because they live on the same scale. In the form without the $(k_1 + 1)$ factor, multiplying every weight and $k_1$ by the same positive number $c$ multiplies the numerator and denominator of each term's saturation factor by $c$ and leaves every score unchanged; with the factor, every score changes by the same constant. So only the ratios of the weights to $k_1$ matter, one weight can be fixed at 1 (the body's, in both the TREC runs below and this site), and larger weights call for a larger $k_1$. This is the site's derivation; it is the same fact that Robertson and Zaragoza's rescaling of $k_1$ in eq. 5.1 answers.

Robertson and Zaragoza (2009, §5.2.1) suggest a schedule that tunes strongly dependent parameters together:

1. compute the best $k_1$ and $b$ ignoring the fields, that is, with every weight 1 and every $b_f$ equal to $b$;
2. tune the field weights jointly, rescaling $k_1$ by eq. 5.1;
3. tune $k_1$ and each $b_f$ independently.

The schedule may be repeated until performance stops improving. Zaragoza and colleagues (2004, §4.1) followed a related order for their TREC 2004 Web track runs. For each field alone, with the other weights at zero, they tuned $k_1$ and $b$; with all weights at 1 and those $b$ values they tuned $k_1$; then, with the body weight fixed at 1, they tuned the title and anchor weights, adapting $k_1$ to each setting. They used a robust line search optimizing precision at 10 on training topics, and a full optimization run took about three days.

The values can be far from those that suit plain BM25, for which, Robertson and Zaragoza (2009, §3.5) report, experiments suggest that values such as $0.5 < b < 0.8$ and $1.2 < k_1 < 2$ are "reasonably good in many circumstances". Zaragoza and colleagues reported these for the TREC 2003 web tasks (Zaragoza et al., 2004, Table 4; Robertson and Zaragoza, 2009, Table 3.1):

- for the topic distillation task, $k_1 = 27.5$, title weight 38.4, anchor weight 35 and body weight 1, with $b$ of 0.95, 0.6 and 0.7 for title, anchor and body;
- for the named-page task, $k_1 = 4.9$, with title and anchor weights of 13.5 and 11.5.

The large $k_1$ comes with the large weights, as the scale argument leads one to expect; the weights inflate the pseudo frequencies, so $k_1$ must grow with them for the curve to keep its shape (Robertson and Zaragoza, 2009, §5.2). The anchor field in those runs holds "all the anchor text in the collection pointing to a particular document" (Zaragoza et al., 2004, §4.1), and the per-field $b_f$ were introduced there "to take into account fields of extremely different field lengths (such as those of the title and anchor)".

On this site, [[ranknet|RankNet]] learns the field weights from graded judgments with a pairwise cost instead of a grid search; the learned weights fit held-out judgments slightly better than the grid-searched ones, by a margin that chance could produce ($p = 0.18$), and that article states what the experiment can and cannot show. With this many parameters, overfitting is a real risk. The [[test-collections|test collection]] discipline of tuning on development queries and reporting on separate test queries matters more for BM25F than for plain BM25; Zaragoza and colleagues evaluated their tuned BM25F by four-fold cross-validation (§4.1).

## Where BM25F is used

Zaragoza and colleagues (2004, §4.1) compared BM25F with standard BM25 and with the method of Robertson, Zaragoza and Taylor (2004), which Robertson and Zaragoza (2009, §3.6.3) identify as the simple version, by four-fold cross-validation on the TREC 2003 named-page and topic distillation topics (50 topics each) and report that "the resulting performances were significantly better for a range of measures"; the paper names neither the measures nor the test. They used BM25F for the text of all five of their TREC 2004 Web track runs, combined with PageRank or click distance and, in all but one run, URL length (§4.4), and call their final results "very satisfactory" (§5), without a comparison to other groups' runs in the paper.

The idea of combining field frequencies before saturating has reached at least one production search engine. Elasticsearch's `combined_fields` query searches several text fields "as if their contents had been indexed into one combined field". Its documentation says that the scoring is based on the simple BM25F formula of Robertson and Zaragoza (2009), calls the scoring "a best attempt", and warns that "scores will not obey the BM25F model perfectly"; it requires every field to share a search analyzer and every field boost to be at least 1.0 (Elastic, accessed 20 December 2026). Learned rankers can take the fields as separate inputs instead: Robertson and Zaragoza (2009, §5.3) cite a neural network ranker with BM25F as one of its many input features, and the LETOR web collection computes BM25 separately for each of five streams, as [[features-for-ranking|Features for Ranking]] describes; [[learning-to-rank|Learning to Rank]] covers the learners. Entity search is another use: [[entity-oriented-search|Entity-Oriented Search]] ranks 4.6 million entity descriptions of DBpedia-Entity v2 with BM25F and finds it, with a title weight of 12, ahead of BM25 by 0.019 in nDCG@10 (0.343 against 0.324), mostly on queries that name an entity.

## Terms used on this page

- **Field** (Robertson and Zaragoza's *stream*): a labeled part of every document, such as the title, body or anchor text.
- **Per-field summing:** scoring each field with its own BM25 saturation and adding the field scores with weights.
- **Pseudo term frequency:** BM25F's single count of a term in a document, the sum over fields of weight times length-normalized frequency.
- **Length normalizer** $B_{f,d}$: a field's length relative to that field's average, mixed with 1 by $b_f$.
- **Eliteness:** the 2-Poisson model's hidden property of a document being about a term's concept.
- **Known-item query:** a query with one target document that should come first; **mean reciprocal rank** averages one over the target's rank.

## Worked problems

These problems are posed on the two-field example (title weight 3 with $b = 0.5$, body weight 1 with $b = 0.75$, $k_1 = 1.2$, IDF 2.0). The script `tools/experiments/search/bm25f_example.py` checks every number.

**Problem 1 (a long title and a short body).** A document has the term twice in a title that is 1.5 times the average title length, and three times in a body that is half the average body length. Find its pseudo frequency, its BM25F score, and the sum of its per-field scores.

*Solution.* The normalizers are $B_{\text{title}} = 0.5 + 0.5 \times 1.5 = 1.25$ and $B_{\text{body}} = 0.25 + 0.75 \times 0.5 = 0.625$. The title contributes $3 \times 2/1.25 = 4.8$ and the body $1 \times 3/0.625 = 4.8$, so the pseudo frequency is 9.6. Then

$$\mathrm{BM25F} = 2.0 \times \frac{9.6 \times 2.2}{9.6 + 1.2} = 2.0 \times 1.9556 = 3.911.$$

For the sum, the title's normalized frequency is $2/1.25 = 1.6$ and its score is $3 \times 2.0 \times \frac{1.6 \times 2.2}{1.6 + 1.2} = 7.543$. The body's normalized frequency is 4.8 and its score is $2.0 \times \frac{4.8 \times 2.2}{4.8 + 1.2} = 3.520$. The sum is 11.063, about 2.8 times the BM25F score and 2.5 times the ceiling of 4.4 that a single saturation allows.

**Problem 2 (the simple version is BM25 on a copied document).** Use the simple version with weights 3 and 1 and one $b = 0.75$, without the $(k_1 + 1)$ factor. A document has a 4-token title containing the term once and a 96-token body containing it twice. Across the collection the average title has 5 tokens and the average body 120. Compute the simple BM25F score, and check that BM25 gives the same score to the document obtained by writing the title three times before the body.

*Solution.* The weighted frequency is $3 \times 1 + 2 = 5$, the weighted length $3 \times 4 + 96 = 108$, and the weighted average length $3 \times 5 + 120 = 135$. The normalizer is $0.25 + 0.75 \times 108/135 = 0.85$, and the score is

$$2.0 \times \frac{5}{5 + 1.2 \times 0.85} = \frac{10}{6.02} = 1.661.$$

The copied document has $3 \times 4 + 96 = 108$ tokens, of which $3 \times 1 + 2 = 5$ are the term. Every document of the copied collection gains two extra titles, so its average length is $3 \times 5 + 120 = 135$. BM25 therefore sees the same three numbers, 5, 108 and 135, and returns the same 1.661. The script builds the copied token list and confirms that the two scores are equal.

**Problem 3 (rescaling $k_1$).** For the collection of Problem 2, find the $k_1$ that Robertson and Zaragoza's rule (2009, eq. 5.1) suggests for weights 3 and 1 when plain BM25 uses $k_1 = 1.2$.

*Solution.* The rule multiplies $k_1$ by the ratio of the weighted to the unweighted average document length. That ratio is $\frac{3 \times 5 + 120}{5 + 120} = \frac{135}{125} = 1.08$, so the suggested value is $1.2 \times 1.08 = 1.296$. The change is small because the body, whose weight is 1, holds most of the tokens. A weight of 3 on a field that held most of the tokens would nearly triple $k_1$.

**Problem 4 (a short title).** A term occurs once in a title that is half the average title length and nowhere else. Find how many body occurrences it is worth in a body of average length, and how many in a body of twice the average length.

*Solution.* The title's normalizer is $B_{\text{title}} = 0.5 + 0.5 \times 0.5 = 0.75$, so the occurrence adds $3 \times 1/0.75 = 4$ to the pseudo frequency. A body of average length has $B_{\text{body}} = 1$, so four body occurrences add the same 4. A body of twice the average length has $B_{\text{body}} = 0.25 + 0.75 \times 2 = 1.75$, and $n$ occurrences add $n/1.75$, which equals 4 when $n = 7$. Both documents then score $2.0 \times \frac{4 \times 2.2}{4 + 1.2} = 3.385$, the score of documents X and Y in the three-document comparison. A short title raises the worth of its words, and a long body lowers the worth of its own.

## Pool the evidence, then saturate

When several counts are evidence about one hidden property, they should be pooled before the curve that models diminishing returns, because the returns diminish for the property and not for each place the evidence was found. Adding a BM25 score per field asks whether the document is about the term once per field, so a term spread across fields escapes saturation: in this site's snapshot, *web* swelled to ten times its BM25F contribution. BM25F converts each field's occurrences into weighted, length-normalized counts, adds them, and saturates once, so a weight means what it says: a title weight of 3 makes one title occurrence worth three body occurrences. With one shared saturation, no reweighting of summed field scores reproduces that ranking, as documents W, X and Y showed. The price is a set of weights that must be tuned together with $k_1$, and an IDF whose right form for fields is still open.

BM25 and BM25F both treat a query as a flat list of terms, while a searcher may mean something more structured: *panel* and *flutter* together, *experimental* insisted on, one concept counting twice as much as another. [[inference-network-model|Bayesian Inference Networks]] represent that structure explicitly and rank query 185 with it, and [[term-dependence-models|Term Dependence Models]] take up the first of those cases, query words that should occur near each other. BM25F combines evidence from several fields inside one scoring function, before saturation; [[rank-fusion|Rank Fusion]] combines evidence the other way, merging the finished rankings of separate systems after each has scored the documents on its own.

## References

- Elastic (n.d.). *Combined fields*. Elasticsearch query DSL reference. elastic.co/docs/reference/query-languages/query-dsl/query-dsl-combined-fields-query. Accessed 20 December 2026.
- Robertson, S., Zaragoza, H., and Taylor, M. (2004). Simple BM25 extension to multiple weighted fields. In *Proceedings of CIKM 2004*, 42–49. Cited from Robertson and Zaragoza (2009) and Zaragoza et al. (2004).
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Zaragoza, H., Craswell, N., Taylor, M., Saria, S., and Robertson, S. (2004). Microsoft Cambridge at TREC-13: Web and HARD tracks. In *Proceedings of the Thirteenth Text REtrieval Conference (TREC 2004)*. Online version, whose equations correct the printed proceedings (footnote 1).
