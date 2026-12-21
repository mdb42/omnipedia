---
title: Okapi BM25
summary: Okapi BM25, the ranking function that adds saturating term frequency and document length normalization to the Binary Independence Model. Its construction from the Robertson–Spärck Jones weight in four steps, and which of them the 2-Poisson model motivates; the Okapi experiments that led from BM11 and BM15 to BM25; the saturation curve, the length factor, the IDF and query term frequency; a score for Cranfield query 185 checked by hand, where BM25 breaks the BIM's ties, with a demo of k1 and b; tuning; Lucene's version, BM25L and BM25+; misreadings; BM25 beside neural retrievers; four worked problems.
tags: information retrieval, probabilistic models, ranking
parent: probabilistic-retrieval
---

Okapi BM25 (Robertson and colleagues, 1995) sums over the matching query terms an IDF weight times a term frequency part that rises toward $k_1 + 1$, reaches half of that at $k_1$ occurrences in a document of average length, and rises more slowly in longer documents, as $b$ sets. The curve has the 2-Poisson model's shape but was chosen, not derived; at $k_1 = 0$ BM25 is the Binary Independence Model. On Cranfield query 185 (Lucene's IDF, $k_1 = 1.2$, $b = 0.75$) it breaks the BIM's ties, raising average precision from 0.659 to 0.784. Over 225 Cranfield queries its mean average precision is 0.307, against 0.294 for TF-IDF (not significant) and 0.289 and 0.283 for BM25L and BM25+. Limits: one collection of short abstracts; $k_1$ and $b$ come from experiment, not the model; scores are not probabilities.

Cranfield query 185 asks for *experimental studies on panel flutter*. Abstract 856 uses *panel* 16 times, and abstract 390 uses it five times. To the [[binary-independence-model|Binary Independence Model]] the two are equal on that term, because the BIM sees only whether a term is present. Its top 20 places hold all nine relevant abstracts and eleven others, in groups of tied scores, the largest of them 12 abstracts. Counting occurrences would separate them, but a raw count also rewards an abstract for being long, and [[two-poisson-model|the 2-Poisson model]], fitted to Cranfield's abstracts, finds that the evidence a term's count carries is nearly settled by its second or third occurrence.

**Okapi BM25** ("BM" for best match) is the scoring function that adds those two corrections to the BIM's term weight. It scores a document by summing a weight over the query terms the document contains, and each weight combines how rare the term is in the collection, how often it occurs in the document, and how long the document is relative to the average. Stephen Robertson, Steve Walker and colleagues developed it for the Okapi system at City University, London, and the name first appears in their experiments for the third Text REtrieval Conference, TREC-3, in 1994 (Robertson and colleagues, 1995, §3.2); Robertson and Zaragoza (2009, §3.5.1) cite the 1994 paper of Robertson and Walker as the original BM25. It is the default similarity of the Lucene library and of Elasticsearch, OpenSearch and Solr, which are built on Lucene (Lucene release 10.6.1 and the documentation of the other three, accessed 20 December 2026). The BEIR benchmark of 2021 compared ten retrieval systems, BM25 among them, and reported each one's score relative to BM25's; its authors found BM25 "a robust baseline" (Thakur and colleagues, 2021, abstract and Table 2).

This page assumes the [[binary-independence-model|Binary Independence Model]], whose Robertson–Spärck Jones weight it starts from, and [[two-poisson-model|the 2-Poisson model and eliteness]], whose shape it copies. It is the library's home of the BM25 scoring function, its parameters $k_1$ and $b$, Lucene's form of its IDF, and the variants BM25L and BM25+. Field weighting is on [[bm25f|BM25F]] and a tested implementation on [[implementing-bm25|Implementing BM25]]. The page follows Robertson and Zaragoza (2009, §§3.4–3.5), Robertson and Walker (1994), Robertson and colleagues (1995, §3.2) and Manning, Raghavan and Schütze (2008, §11.4.3). Its Cranfield numbers are computed by `tools/experiments/cranfield/bm25_example.py` in the site's repository, with natural logarithms, and its figures by `tools/figures/okapi-bm25.py`.

## Why term frequency must saturate

The BIM's weight for a term is a log odds ratio of presence, and it is the same whether the term occurs once or sixteen times. Abstract 856, which uses *flutter* 11 times, is more likely to be about flutter than an abstract that uses it once, so the count is evidence the BIM throws away. The obvious way to use it, multiplying the weight by the raw count, gives the eleventh occurrence as much credit as the first.

The 2-Poisson model says how much credit each occurrence deserves. In it, a document is either *elite* for a term, about the concept the term names, or not, and the term's count follows a different Poisson distribution in each group. Fitted to Cranfield, it puts the probability that an abstract is elite for *flutter* at 0.164 after one occurrence and 0.996 after two, and further occurrences barely move it ([[two-poisson-model|The 2-Poisson Model and Eliteness]]). The weight the model then gives a count rises with each occurrence toward a finite limit, close to the log odds ratio that eliteness itself would have if it could be observed (Robertson and Zaragoza, 2009, §3.4.2, eq. 3.8). The bound has a reason: relevance depends on the count only through eliteness, so the most a count can say is that the document is elite, and Robertson and Zaragoza call this behavior **saturation**.

The same analysis says when the bound would vanish. If eliteness coincided with relevance, the limit would be infinite and the weight linear in term frequency, the shape of a traditional TF-IDF weight (Robertson and Zaragoza, 2009, §3.4.3). Saturation is therefore the claim that being about a term is only evidence of relevance, and Robertson and Zaragoza add that a saturating function "has frequently been shown to work better than traditional tf*idf". The full model, though, needs four hidden parameters per term, and Robertson and Walker (1994, §3) report that an earlier attempt to estimate them gained little, which they attribute to problems of estimation. They kept the shape and dropped the parameters.

### Building the formula in four steps

The construction is a design guided by a model, not a derivation from it, and each step below says which it is. The model supplies three properties of a term's weight: it is zero when the term is absent, it rises with each occurrence, and it is bounded. The particular curve, the weight it multiplies and the form of the length correction are choices; [[two-poisson-model|The 2-Poisson Model and Eliteness]] lists them against the 1994 paper. Here is the plan, in the order Robertson and Zaragoza (2009, §§3.4.4–3.4.5) give it: start from the BIM's weight, make it grow with the count but level off, let long documents need more occurrences for the same credit, and rescale so that one occurrence keeps the weight the BIM gave it.

**The formal version.**

1. **Start from the binary weight.** The BIM gives each matching term the Robertson–Spärck Jones weight $w^{\mathrm{RSJ}}_t$, which without relevance information is an IDF. In the 2-Poisson model the ceiling of a term's weight is approximately the log odds ratio of eliteness (exactly so if an elite document can never lack the term). That ceiling cannot be estimated, because eliteness is hidden, and the RSJ weight of presence is used in its place. This is a substitution of one quantity for another, not a consequence of the model; Robertson and Zaragoza (2009, §3.4.4) call it "an approximation to the asymptotic maximum", and Robertson and Walker (1994, §4.2) "the obvious simple alternative".
2. **Saturate.** Multiply by a function of term frequency that is 0 at $\mathit{tf} = 0$, increases, and approaches 1. The one-parameter function chosen was $\mathit{tf}/(\mathit{tf} + k_1)$, which Robertson and Walker (1994, §4.2) describe as rising to its maximum "in approximately the right fashion" and of whose constant they write that the model "tells us nothing". It gives the early form $\frac{\mathit{tf}}{k_1 + \mathit{tf}}\, w^{\mathrm{RSJ}}_t$ (Robertson and Zaragoza, 2009, eq. 3.11), which approaches the binary weight from below as $\mathit{tf}$ grows.
3. **Normalize length before saturating.** Divide the raw count by a length factor $B = (1 - b) + b \, L_d / L_{\mathrm{avg}}$ to get $\mathit{tf}' = \mathit{tf} / B$, and saturate that instead. Here $L_d$ is the document's length, $L_{\mathrm{avg}}$ the average length over the collection, and $b$ a parameter between 0 and 1. Substituting and multiplying top and bottom by $B$:
$$\frac{\mathit{tf}'}{k_1 + \mathit{tf}'} = \frac{\mathit{tf} / B}{k_1 + \mathit{tf}/B} = \frac{\mathit{tf}}{\mathit{tf} + k_1 B}.$$
Length enters only as a rescaling of $k_1$: a long document ($B > 1$) needs more occurrences to reach the same fraction of the maximum (Robertson and Zaragoza, 2009, eqs. 3.12 to 3.15). The two ends of $b$ come from two hypotheses about why documents differ in length (Robertson and Walker, 1994, §5.1). Under the *verbosity* hypothesis a long document covers the same ground as a short one in more words, so its relevance and eliteness do not depend on its length but its counts do, in proportion. The count comparable with an average document's is then $\mathit{tf} \cdot L_{\mathrm{avg}} / L_d$, which corresponds to $B = L_d / L_{\mathrm{avg}}$, the case $b = 1$. Under the *scope* hypothesis a long document covers more material, in the extreme several unrelated short documents joined together, so its counts are real evidence and no correction is due: $B = 1$, the case $b = 0$. The reading of each hypothesis as one end of $b$ is Robertson and Zaragoza's (2009, §3.4.5), who call the mixture a "soft normalisation". The two ends are motivated by the model. The straight-line mixture and the value of $b$ are empirical.
4. **Rescale so one occurrence keeps the binary weight.** Multiplying by the constant $k_1 + 1$ makes the factor exactly 1 when $\mathit{tf} = 1$ and $L_d = L_{\mathrm{avg}}$. A single occurrence in an average document then scores what the BIM would give it, and the ceiling becomes $k_1 + 1$ times that. The TREC-3 function used this scaling factor (Robertson and colleagues, 1995, §3.2). It is the same for every term and document, so it changes no ranking; Robertson and Zaragoza (2009, §3.5.1) describe it as a common variant included to make the formula "more compatible with the RSJ weight used on its own".

## From BM11 and BM15 to BM25

The parameter $b$ was the Okapi group's answer to a question their 1994 experiments had left open: whether a document's term counts should be corrected for its length at all, and by how much. Robertson and Walker (1994) tested both extremes on the ad hoc task of TREC-2, TREC disks 1 and 2 with topics 101 to 150, and reported average precision (§7, Table 1). Their BM1 was the binary RSJ weight, BM15 the saturating count with no length correction, and BM11 the count with the full correction of the verbosity hypothesis, $\mathit{tf}/(k_1 L_d/L_{\mathrm{avg}} + \mathit{tf})$ (their eq. 10), each with $k_1 = 1$ where it applies and no other component:

| Function | Short queries (titles and concepts) | Long queries (titles, concepts, narrative and description) |
|---|---|---|
| BM1, binary weight | 0.199 | 0.085 |
| BM15, count without length | 0.214 | 0.074 |
| BM11, count with full length correction | 0.300 | 0.263 |

Counting occurrences without regard to length helped the short queries a little and, on the long queries, did worse than ignoring counts altogether. With the full length correction the same counts raised average precision by half on the short queries and roughly tripled it on the long ones. The authors attribute BM11's large lead over BM15 to "the very large variation in document length in the test collection" (§7.4); they give no reason why BM15 fell below the binary weight on the long queries. A separate correction for length, added to the whole score in proportion to the number of query terms and with its own constant $k_2$ (their eq. 13), lifted BM15 from 0.214 to 0.229 on the short queries (Table 3). On the BM11 side they varied $k_1$: average precision on the short queries rose sharply from 0.199 at $k_1 = 0$ to 0.303 at $k_1 = 2$ and then fell gradually, to 0.179 at $k_1 = 50$ (Table 2).

The verbosity hypothesis that BM11 rests on is one extreme, and the authors judged it likely that real collections mix the two effects: "some of the long TREC news items read exactly as if they are made up of short items concatenated together" (§5.1). For TREC-3 the group "in effect combined BM11 and BM15 into a single function BM25", with $b = 1$ giving BM11 and $b = 0$ giving BM15 (Robertson and colleagues, 1995, §3.2). Their justification was that the verbosity model "might be expected to exaggerate the document length effect". They report that $b < 1$ "can give some improvement" and that values around 0.75 were usually used, sometimes with a higher $k_1$ than for BM11, though the paper gives no evaluation results for BM25 at different parameter values (§3.2). The TREC-3 function also kept that whole-score correction and a saturating weight for query term frequency, though the runs of its Tables 1 and 3 set $k_2 = 0$. It tried, too, the S-shaped curve that Robertson and Walker (1994, eq. 9) had proposed and not tested, raising count and constant to a power $c = 1 + mK$; "Non-zero m was not helpful", and $m = 0$ is assumed unless stated otherwise (§3.2). Robertson and Zaragoza (2009, §3.5.1) report that experiments suggested the query saturation was unimportant and found the whole-score correction unimportant too; the standard form below omits both.

## The scoring function

For a query $q$ and document $d$:

$$\mathrm{BM25}(d, q) = \sum_{t \in q} \mathrm{IDF}(t) \cdot \frac{\mathrm{tf}_{t,d} \, (k_1 + 1)}{\mathrm{tf}_{t,d} + k_1 \left(1 - b + b \, \frac{L_d}{L_{\mathrm{avg}}}\right)}$$

| Symbol | Meaning |
|---|---|
| $\mathrm{tf}_{t,d}$ | Number of times term $t$ occurs in document $d$ |
| $L_d$, $L_{\mathrm{avg}}$ | Length of $d$ and the average document length, in tokens |
| $\mathrm{IDF}(t)$ | Rarity of $t$ in the collection, in one of the forms given below |
| $k_1$ | How quickly term frequency saturates; 1.2 to 2 suggested without tuning |
| $b$ | Strength of length normalization, from 0 to 1; 0.75 suggested without tuning |

The suggested values are those of Manning, Raghavan and Schütze (2008, §11.4.3) for use "in the absence of such optimization"; "Tuning $k_1$ and $b$" below gives the published evidence on them. A sum over the query's terms counts a repeated query term once per occurrence, which is how [[implementing-bm25|Implementing BM25]] and the Cranfield runs treat it.

Terms absent from the document have $\mathrm{tf} = 0$ and contribute nothing. So, as with the BIM, the score can be accumulated directly from the postings lists of an [[inverted-index|inverted index]]. Each term's contribution is bounded, by $(k_1 + 1)\,\mathrm{IDF}(t)$ or more tightly by the largest value in its list, so an engine can skip documents that cannot reach the current top $k$ without changing the results; [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] proves this and measures the savings.

### Term frequency saturation

Saturation in BM25 is the shape of the term frequency part. Write $K = k_1 \left(1 - b + b \, L_d / L_{\mathrm{avg}}\right)$. The part is then $\frac{\mathrm{tf}\,(k_1 + 1)}{\mathrm{tf} + K}$. It is zero when $\mathrm{tf} = 0$ and increases with every additional occurrence. As $\mathrm{tf}$ grows without bound, it approaches $k_1 + 1$. With $k_1 = 1.2$ and a document of average length, where $K = k_1$:

| tf | 1 | 2 | 3 | 5 | 10 | 20 | limit |
|---|---|---|---|---|---|---|---|
| Term frequency part | 1.00 | 1.38 | 1.57 | 1.77 | 1.96 | 2.08 | 2.20 |

The second occurrence adds 0.38, and the tenth adds very little. Repeating a keyword therefore buys little once it has occurred a few times. The parameter $k_1$ sets the curve's shape. At $k_1 = 0$ the part is 1 for any $\mathrm{tf} > 0$, which recovers the binary model. As $k_1$ grows, the curve approaches raw term frequency (Worked problem 4).

{{figure: tf-saturation.svg | The term frequency component for an average-length document against the number of occurrences, for five values of k1, with raw term frequency dotted for comparison. Notice that every curve passes through 1 at tf = 1. At k1 = 0 the component is flat, which is the binary model; at k1 = 5 it still climbs steeply at tf = 10. Each curve levels off toward k1 + 1.}}

**Example (what $k_1$ measures).** In a document of average length, with $k_1 = 1.2$, a term earns half of its maximum possible weight at $\mathrm{tf} = 1.2$, that is, at $\mathrm{tf} = K$. The part is $\mathrm{tf}\,(k_1 + 1)/(\mathrm{tf} + K)$ and its limit is $k_1 + 1$, so it is half the limit exactly when $\mathrm{tf}/(\mathrm{tf} + K) = \tfrac12$, which is $\mathrm{tf} = K$. So $k_1$ has a direct reading: for an average-length document, it is the number of occurrences at which a term earns half its possible weight. With the default 1.2, one occurrence in a typical document earns 45 percent of the ceiling (1.00 of 2.20), two 62.5 percent and ten 89 percent. That is slower than the 2-Poisson weights fitted to Cranfield, which are flat after two or three occurrences, and [[two-poisson-model|The 2-Poisson Model and Eliteness]] finds that a curve that fast ($k_1$ near 0.3) ranks Cranfield worse: mean average precision 0.273 against 0.307 at $b = 0.75$.

The logarithmic term frequency $1 + \log \mathit{tf}$ of [[tf-idf-variants|Variants of TF-IDF Weighting]] also grows more slowly with each occurrence. Robertson and Zaragoza (2009, §3.5) point out the difference: it has a somewhat similar shape but no ceiling, and it grows without bound, more slowly than $\mathit{tf}$ itself. BM25's curve has a ceiling by design, after the 2-Poisson model's bound on what a count can say about relevance.

### Document length normalization

The length factor $1 - b + b \, L_d / L_{\mathrm{avg}}$ is 1 for a document of average length, greater than 1 for longer documents and less than 1 for shorter ones. It multiplies $k_1$ in the denominator, so a long document needs more occurrences of a term to reach the same score. The parameter $b$ interpolates between no normalization ($b = 0$) and full normalization by length ($b = 1$). For three occurrences of a term with $k_1 = 1.2$ and $b = 0.75$:

| Document length | Half the average | Average | Twice the average |
|---|---|---|---|
| Term frequency part for tf = 3 | 1.76 | 1.57 | 1.29 |

{{figure: length-normalization.svg | The component for three occurrences of a term (k1 = 1.2) against document length relative to the average, for five values of b. Notice that all curves cross at the average length, where the normalization factor is 1. At b = 0 length is ignored; the steeper the curve, the more a long document is discounted. The marked points are the table's 1.76, 1.57 and 1.29 at b = 0.75.}}

Full normalization is right only if every long document is verbose, and Robertson and Walker (1994, §5.1) give two reasons a document may be long. A verbose document says the same thing at greater length, and its counts should be scaled down. A document of broader scope covers more topics, and in it a high count is real evidence. Partial normalization averages the two: if all the length variation in a collection were verbosity, $b = 1$ would be right, and if all of it were scope, $b = 0$. Robertson and Zaragoza (2009, §3.5) report that experiments suggest values of $b$ between 0.5 and 0.8 are "reasonably good in many circumstances". They add that the measure of length matters little, because it enters only relative to the average: characters, words before parsing or distinct terms would, in their words, "still get very similar results" (§3.4.5).

The length factor is a straight line in the document's length that equals 1 at the average. That is the shape of the pivoted normalization of [[tf-idf-variants|Variants of TF-IDF Weighting]], $(1 - s)\,p + s \times \text{old factor}$: divide it by the pivot $p$, put the pivot at the average length and the slope $s$ at $b$, and it becomes $B$ applied to token length. Both tilt a full length correction toward none. This connection is the site's; the sources consulted for this page do not draw it.

### The IDF component

BM25 inherits its IDF from the BIM's weight in the case with no relevance information:

$$\mathrm{IDF}(t) = \log \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}$$

where $N$ is the number of documents and $\mathrm{df}_t$ the number containing $t$. As in the BIM, this is *negative* for terms in more than half of the collection. A document that contains such a query term then scores lower than one that lacks it, and each further occurrence lowers it more, which the term frequency and length constraints of [[term-weighting-constraints|Constraints on Term Weighting]] forbid. Manning, Raghavan and Schütze (2008, §11.4.3) call the negative weight "presumably undesirable", note that a stop list normally prevents it, and suggest a floor of 0. Lucene instead adds 1 inside the logarithm:

$$\mathrm{IDF}_{\text{Lucene}}(t) = \log \left(1 + \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}\right)$$

In a collection of 1,000 documents, a term in 600 of them gets $-0.41$ under the first form and $0.51$ under Lucene's. For rare terms the two are nearly identical (4.55 and 4.56 for a term in 10 documents). The [[binary-independence-model|Binary Independence Model]] plots the forms side by side. When relevance judgments are available, the IDF can be replaced by the full Robertson–Spärck Jones weight, which is how BM25 takes in [[relevance-feedback|relevance feedback]] (Robertson and Zaragoza, 2009, §3.5).

### Query term frequency

A term can occur more than once in a long query, and the original formulation saturated that count too, with a third parameter $k_3$ (Robertson and Walker, 1994, §6):

$$\frac{(k_3 + 1)\,\mathrm{tf}_{t,q}}{k_3 + \mathrm{tf}_{t,q}}$$

The 1994 form had no $k_3 + 1$ in the numerator; the scaled form is the one Manning, Raghavan and Schütze (2008, §11.4.3) give. For short keyword queries, where each term appears once, the factor is 1. It matters when the query is a paragraph or a whole document, as in finding similar documents. Even there, the 1994 experiments favored no saturation: on the long TREC-2 queries, BM11's average precision rose from 0.263 at $k_3 = 0$, which ignores repetition in the query, to 0.360 in the limit of large $k_3$, where the factor becomes linear in the query count (Robertson and Walker, 1994, §7, Table 4). The authors write that the limiting case "appears to be the most effective" (§6). Robertson and Zaragoza (2009, §3.5.1) summarize the experiments as suggesting that query saturation is unimportant, so that repeated query terms can be treated as separate terms. Manning, Raghavan and Schütze (2008, §11.4.3) nonetheless suggest $k_3$ between 1.2 and 2 for long queries. Lucene release 10.6.1 counts a repeated query term linearly; its development branch added an optional $k_3$ in March 2026 (pull request 15818).

## A worked score: Cranfield query 185

On Cranfield query 185, *experimental studies on panel flutter*, the BIM leaves the relevant abstracts in groups of tied scores, and BM25 separates them with term counts and lengths. The numbers below come from `tools/experiments/cranfield/bm25_example.py`. They use Lucene's IDF in natural logs, $k_1 = 1.2$, $b = 0.75$, and lengths counted in tokens after stopping and stemming, so the query's terms are the stems *experiment*, *studi*, *panel* and *flutter*. The 1,400 abstracts average $L_{\mathrm{avg}} = 111.65$ tokens.

| Term | $\mathrm{df}_t$ | $\mathrm{IDF}(t) = \ln\left(1 + \frac{1400 - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}\right)$ |
|---|---|---|
| experiment | 339 | 1.4175 |
| studi | 240 | 1.7622 |
| panel | 45 | 3.4272 |
| flutter | 56 | 3.2107 |

The six highest-scoring abstracts, with the length factor of each:

| Rank | Abstract | Judged | Length $L_d$ | $L_d / L_{\mathrm{avg}}$ | $K = 1.2\,(0.25 + 0.75\, L_d / L_{\mathrm{avg}})$ |
|---|---|---|---|---|---|
| 1 | 856 | relevant | 172 | 1.541 | 1.6865 |
| 2 | 857 | relevant | 175 | 1.567 | 1.7107 |
| 3 | 766 | relevant | 192 | 1.720 | 1.8477 |
| 4 | 390 | not relevant | 90 | 0.806 | 1.0255 |
| 5 | 858 | relevant | 149 | 1.335 | 1.5011 |
| 6 | 1008 | relevant | 58 | 0.519 | 0.7675 |

Each term's contribution is $\mathrm{IDF}(t) \times \frac{2.2\, \mathrm{tf}}{\mathrm{tf} + K}$, shown as "tf: contribution":

| Abstract | experiment | studi | panel | flutter | Score |
|---|---|---|---|---|---|
| 856 | 4: 2.194 | 5: 2.899 | 16: 6.821 | 11: 6.125 | 18.038 |
| 857 | 3: 1.986 | 2: 2.090 | 16: 6.812 | 7: 5.676 | 16.564 |
| 766 | 4: 2.133 | 0: 0 | 14: 6.661 | 10: 5.962 | 14.756 |
| 390 | 0: 0 | 2: 2.563 | 5: 6.257 | 5: 5.861 | 14.681 |
| 858 | 3: 2.078 | 0: 0 | 11: 6.635 | 7: 5.816 | 14.529 |
| 1008 | 1: 1.764 | 0: 0 | 6: 6.685 | 4: 5.926 | 14.375 |

One row by hand, for abstract 1008, the shortest of the six: $K = 1.2 \times (0.25 + 0.75 \times 58 / 111.65) = 0.7675$.

- For *panel*, $\frac{2.2 \times 6}{6 + 0.7675} = 1.9505$, times 3.4272 gives 6.685.
- For *flutter*, $\frac{2.2 \times 4}{4 + 0.7675} = 1.8458$, times 3.2107 gives 5.926.
- For *experiment*, $\frac{2.2 \times 1}{1 + 0.7675} = 1.2447$, times 1.4175 gives 1.764.

The sum is 14.375.

**Example (six occurrences against fourteen).** Abstract 1008 (58 tokens) contains *panel* 6 times, and abstract 766 (192 tokens) contains it 14 times, yet the two get almost exactly the same score from *panel*: 6.685 for abstract 1008 and 6.661 for abstract 766, with the short abstract slightly ahead. Saturation and length normalization both work against the long abstract's extra occurrences, and the table shows each at work.

- **Saturation flattens the rare terms.** *Panel* contributes between 6.26 and 6.82 to every one of these abstracts, whether it occurs 5 times or 16. Its maximum possible contribution is $2.2 \times 3.4272 = 7.54$, and all six are close to it. Once the rare terms are near their ceilings, the common terms *experiment* and *studi* decide the order among these abstracts. That was also true in the BIM, but now their contributions are graded by count and length.
- **Length normalization rescues short documents.** Abstract 1008, at about half the average length, reaches 1.95 of a possible 2.2 for *panel* from six occurrences. Abstract 766, at 1.7 times the average, needs fourteen occurrences for 1.94.
- **Lexical evidence has limits.** Abstract 390, *some panel-flutter studies using piston theory*, ranks fourth. It reports a theoretical study, so it is not relevant to a request for experiments, but it uses three of the four query words in a short text. No weighting of terms can see that it lacks what *experimental* asked for, beyond the absence of one word.

Across all 542 abstracts that contain a query term, the nine relevant ones land at ranks 1, 2, 3, 5, 6, 9, 12, 14 and 15. That is an [[mean-average-precision|average precision]] of 0.784, against 0.659 for the BIM without judgments. Setting $k_1 = 0$ turns BM25 back into the BIM with Lucene's IDF, and the average precision returns to exactly 0.659.

### Moving k1 and b on query 185

The demo scores the same 542 abstracts for query 185 with Lucene's IDF, with $k_1$ from 0 to 3 and $b$ from 0 to 1. Moving $k_1$ reshapes the term frequency curve, and moving $b$ separates the curves for short and long documents; the table shows how the top ten respond.

{{demo: bm25-tuner | BM25 on Cranfield query 185. The sliders set k1 and b. The chart shows the term frequency component for documents of half, average, and twice the average length; the table lists the ten highest-scoring abstracts, with R marking the judged relevant ones and the last column showing how far each has moved since the defaults.}}

Three settings show the two mechanisms on this query:

- The *Binary* preset ($k_1 = 0$) flattens the curve to the BIM's step, and the ranking collapses into ties broken by document number.
- The *No length norm.* preset ($b = 0$) merges the three curves. The short abstracts 1008 and 864 drop, from 6th to 8th and from 8th to 13th, and the long relevant abstract 859 rises from 9th to 7th.
- Raising $k_1$ toward 3 lets abstracts with many occurrences pull ahead.

Length normalization does not help this query: with $k_1 = 1.2$ the script measures average precision 0.802 at $b = 0$, 0.784 at the default $b = 0.75$ and 0.780 at $b = 1$. Over the slider range, average precision moves between 0.659 (at $k_1 = 0$) and 0.829 (at $b = 0.7$, for any $k_1$ from 2.5 to the slider's end at 3). One query is far too little to tune on, and [[comparing-ranking-models|Comparing Ranking Models]] tunes the two parameters on half of Cranfield's queries and tests them on the other half.

## Tuning k1 and b

The model gives no values for $k_1$ and $b$; Robertson and Zaragoza (2009, §3.5) call this a limitation of the model and an opportunity for optimization. Without data to tune on, Manning, Raghavan and Schütze (2008, §11.4.3) suggest $k_1$ (and $k_3$) between 1.2 and 2 and $b = 0.75$, and Lucene's defaults are $k_1 = 1.2$ and $b = 0.75$. With a set of queries and relevance judgments, both parameters can be fitted by grid search against a measure such as [[mean-average-precision|MAP]] or [[ndcg|nDCG]], on queries kept apart from those used to report the result.

The published evidence puts the good values in a band. In the 1994 TREC-2 experiments, $k_1$ "around 1–2" seemed about right (Robertson and Walker, 1994, §4.2), and BM11's average precision on the short queries was 0.300 at $k_1 = 1$ and 0.303 at $k_1 = 2$ (Table 2). The automatic ad hoc runs of TREC-3 reported in its Tables 1 and 3 used $k_1 = 2$ with $b = 0.75$ (Robertson and colleagues, 1995). Robertson and Zaragoza (2009, §3.5) give $0.5 < b < 0.8$ and $1.2 < k_1 < 2$ as "reasonably good in many circumstances", report "evidence that optimal values do depend on other factors (such as the type of documents or queries)", and note that a common published combination of $b = 0.5$ and $k_1 = 2$ sits against many experiments that suggest a somewhat lower $k_1$ and a somewhat higher $b$ (§3.5.1). Defaults differ between tools: the BM25 reproducibility study of Kamphuis and colleagues (2020, §3) used the Anserini toolkit's defaults at version 0.6.0, $k_1 = 0.9$ and $b = 0.4$.

One dependence follows from the formula alone. If every document has nearly the average length, then $L_d / L_{\mathrm{avg}}$ is close to 1 for all of them, the length factor is close to 1 whatever $b$ is, and $b$ has little effect on any score. On Cranfield, tuning on 112 queries chose $k_1 = 1.5$ and $b = 0.75$, and on the other 113 queries the tuned setting gained 0.003 in MAP over the defaults ([[comparing-ranking-models|Comparing Ranking Models]]).

## Lucene's BM25 and other variants

"BM25" names a family of functions, and implementations differ in details. Lucene's version, which Kamphuis and colleagues (2020, abstract) take to be the one practitioners most likely mean, differs from the formula above in three ways (release 10.6.1, accessed 20 December 2026; Kamphuis and colleagues, 2020, §2, for version 8):

- **The IDF** has 1 added inside the logarithm, so it is never negative.
- **The factor $k_1 + 1$** is left out of the numerator. It multiplies every score by the same constant, so the ranking is unchanged.
- **Document lengths** are stored in one byte each, so only 256 distinct lengths exist, and the length factor is precomputed for each.

Kamphuis and colleagues (2020) compared eight variants, among them the TREC-3 formulation of Robertson and colleagues (1995) without its $k_2$ and $k_3$ components (their footnote 4), Lucene's with lossy and with exact lengths, and BM25L and BM25+, on three TREC newswire collections (Robust04, Core17 and Core18) with $k_1 = 0.9$ and $b = 0.4$. They found no significant differences between any of them on any collection, by an analysis of variance and Tukey's test (§3, Table 2), and remark that more mundane settings, such as the choice of stopwords, often make larger differences in the literature. They add that a variant that avoids negative scores "might still be worthwhile".

- **[[bm25f|BM25F]]** handles documents with fields such as title, body and anchor text. It combines weighted term frequencies across fields first and saturates once, instead of adding separate per-field scores.
- **BM25L** (Lv and Zhai, 2011a) and **BM25+** (Lv and Zhai, 2011b) address a bias against very long documents. With strong length normalization, a term in a very long document can contribute almost nothing, so a long relevant document may score little above one that lacks the term. Both variants change the term frequency part, and as published they also use IDFs that cannot be negative (Kamphuis and colleagues, 2020, Table 1). The site's experiment keeps Lucene's IDF for all three functions, so that only the term frequency part differs; that is the site's choice, not the authors'. Write $c = \mathrm{tf}/B$ for the length-normalized count, with $B = 1 - b + b\, L_d/L_{\mathrm{avg}}$, so that BM25's part is $\frac{(k_1 + 1)\, c}{k_1 + c}$. For a term that occurs at least once,
$$\text{BM25L:}\quad \frac{(k_1 + 1)\,(c + \delta)}{k_1 + c + \delta}, \qquad\qquad \text{BM25+:}\quad \frac{(k_1 + 1)\, c}{k_1 + c} + \delta,$$
and both are 0 for an absent term. BM25L shifts the normalized count before saturating, and BM25+ adds a constant after. Either way a term that occurs at all contributes at least a fixed positive amount, however long the document. For BM25L, Kamphuis and colleagues (2020, §2) report that its authors used $\delta = 0.5$ for highest effectiveness. For BM25+ the site's script uses $\delta = 1$.

**Example (one occurrence in a very long document).** As a document grows, one occurrence of a term is worth less and less under BM25, and the two variants stop the decline. With $k_1 = 1.2$ and $b = 0.75$:

| Length, in average lengths | 1 | 2 | 5 | 20 | 100 | Limit |
|---|---|---|---|---|---|---|
| BM25 | 1.000 | 0.710 | 0.379 | 0.114 | 0.024 | 0 |
| BM25L, $\delta = 0.5$ | 1.222 | 1.038 | 0.846 | 0.705 | 0.659 | 0.647 |
| BM25+, $\delta = 1$ | 2.000 | 1.710 | 1.379 | 1.114 | 1.024 | 1 |

The limits are read from the formulas with $c \to 0$: 0 for BM25, $\frac{(k_1 + 1)\,\delta}{k_1 + \delta} = \frac{2.2 \times 0.5}{1.7} = 0.647$ for BM25L, and $\delta$ for BM25+. On Cranfield the correction has little to act on, since the longest abstract is 414 tokens, 3.7 times the average. For *panel* in query 185, BM25L changes abstract 766's part from 1.9435 to 1.9554 and abstract 1008's from 1.9505 to 1.9617. Over all 225 queries with the same IDF, the script measures a mean average precision of 0.307 for BM25, 0.289 for BM25L and 0.283 for BM25+. On this collection of short abstracts the variants rank slightly worse. That is one small collection without the very long documents the variants were proposed for, and it says nothing about collections that have them.

## Common misreadings

**Example ("$k_1$ is the maximum contribution").** The maximum of the term frequency part is $k_1 + 1$, and the term's maximum contribution is $(k_1 + 1)\,\mathrm{IDF}(t)$: 7.54 for *panel* in query 185, where $k_1 = 1.2$. $k_1$ is better read as the count at which a term in an average-length document earns half of that.

**Example ("$b = 1$ divides the score by length").** Full normalization divides the *count* by the relative length before saturating, so a document twice as long needs twice the occurrences for the same score (Worked problem 2). It does not divide the score by length: with $b = 0.75$, three occurrences earn 1.29 in a document twice the average length against 1.57 at the average, less than a fifth lower, not half.

**Example ("BM25 scores are probabilities").** BM25 keeps the form of the BIM's retrieval status value, whose derivation dropped the constants that would make it a probability, and it replaces the 2-Poisson weight with a fitted curve. Scores order documents for one query and are not comparable across queries. Ranking needs no more: [[probability-ranking-principle|The Probability Ranking Principle]] asks only for an order that follows the probability of relevance.

## BM25 beside neural retrievers

BM25 has two parameters, needs no training data, and explains its scores term by term. On Cranfield, with default parameters, its mean average precision of 0.307 is the highest of the classical models compared in [[comparing-ranking-models|Comparing Ranking Models]], though its lead of 0.012 over TF-IDF is not significant there ($p = 0.075$). The same page separates its two corrections on that collection: discarding term frequency ($k_1 = 0$) gives 0.225, counting it without length normalization ($b = 0$) 0.271, and the default 0.307, so each correction accounts for a share of the gain over the BIM's 0.220.

In the BEIR benchmark, neural retrievers outperform BM25 on the collection they were trained on. On MS MARCO, the collection most of the systems in the BEIR benchmark were trained on, its authors report that BM25 "heavily underperforms neural approaches by 7-18 points" of nDCG@10 (Thakur and colleagues, 2021, §5). BEIR's 18 zero-shot datasets, from nine tasks, test the same systems without further training, and there its authors found BM25 "a robust baseline", re-ranking and late-interaction models best on average "at high computational costs", and dense and sparse retrievers "often underperform other approaches" (abstract). [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] gives the paper's table and the conditions under which BM25 wins. The best average in that table belongs to BM25 followed by a cross-encoder that re-ranks its top results, 11% above BM25 alone (Table 2). Kamphuis and colleagues (2020, §1) describe the same arrangement as the usual one: learning-to-rank and neural models "are typically deployed as part of a multi-stage reranking architecture" over candidates from a term-matching method, "Often" BM25, and Lucene has become, outside a few commercial search companies, "the de facto foundation for building search applications in industry". The rankings can also be fused: this site's full search results combine a BM25F ranking and a dense ranking by reciprocal rank fusion ([[how-this-search-works|How This Search Works]], [[hybrid-retrieval|Hybrid Retrieval]], [[rank-fusion|Rank Fusion]]). [[learned-sparse-retrieval|Learned Sparse Retrieval]] keeps BM25's inverted index but lets a trained model set the term weights and add related terms; on Cranfield a pretrained SPLADE model reaches an nDCG@10 of 0.390 against BM25's 0.368, a difference on the edge of what 225 queries can detect ($p = 0.052$).

## Terms used on this page

- **Elite**: a document is elite for a term when it is about the concept the term names; a hidden property in the 2-Poisson model.
- **Saturation**: the leveling off of a term's weight as its count grows, toward a ceiling.
- **Robertson–Spärck Jones (RSJ) weight**: the BIM's log odds ratio for a term's presence; without relevance information, an IDF.
- **Length factor** $B = 1 - b + b\, L_d/L_{\mathrm{avg}}$, and $K = k_1 B$: the amounts by which a document's length rescales its counts and the saturation constant.
- **Verbosity and scope**: the two hypotheses about why a document is long; the first calls for full length normalization ($b = 1$), the second for none ($b = 0$).

## Worked problems

These problems are the site's own, posed on query 185 and on the formula itself, one for each part of the function. The script `bm25_example.py` recomputes every number.

**Problem 1.** Abstract 390 has 90 tokens and contains *studi* twice, *panel* five times and *flutter* five times, and it lacks *experiment*. Compute its BM25 score for query 185 with $k_1 = 1.2$, $b = 0.75$ and the IDF values of the worked score above.

The length factor is $K = 1.2 \times (0.25 + 0.75 \times 90/111.65) = 1.2 \times 0.8546 = 1.0255$. Each present term contributes its IDF times $\frac{2.2\,\mathrm{tf}}{\mathrm{tf} + K}$.

- *studi*: $\frac{2.2 \times 2}{2 + 1.0255} = 1.4543$, times 1.7622 gives 2.563.
- *panel*: $\frac{2.2 \times 5}{5 + 1.0255} = 1.8256$, times 3.4272 gives 6.257.
- *flutter*: the same 1.8256, times 3.2107 gives 5.861.
- *experiment*: absent, so 0.

The score is $2.563 + 6.257 + 5.861 = 14.681$, the fourth highest for the query. The abstract is shorter than average, so $K < k_1$ and each count is worth more than it would be at average length.

**Problem 2.** With $k_1 = 1.2$, how many occurrences does a document of twice the average length need in order to earn the same credit as three occurrences in a document of average length, for $b = 0.75$ and for $b = 1$?

The credit is $\frac{(k_1 + 1)\,\mathrm{tf}}{\mathrm{tf} + K}$, which depends on $\mathrm{tf}$ and $K$ only through the ratio $\mathrm{tf}/K$. Equal credit therefore means equal $\mathrm{tf}/K$. At average length $K = 1.2$, and three occurrences give $\mathrm{tf}/K = 2.5$ and a credit of $2.2 \times 3/4.2 = 1.571$. At twice the average length with $b = 0.75$, $B = 0.25 + 0.75 \times 2 = 1.75$ and $K = 2.1$, so the count needed is $2.5 \times 2.1 = 5.25$. With $b = 1$, $B = 2$ and $K = 2.4$, and the count needed is $2.5 \times 2.4 = 6$, exactly double. In general the count needed is multiplied by $B$: full normalization asks for occurrences in proportion to length, and $b = 0.75$ asks for three quarters of the way there.

**Problem 3.** In a collection of 1,000 documents a term occurs in 600. Find its weight under the RSJ form of the IDF and under Lucene's, and the contribution of three occurrences in a document of average length under each.

The RSJ form is $\ln \frac{1000 - 600 + 0.5}{600 + 0.5} = \ln 0.6669 = -0.405$. Lucene's is $\ln(1 + 0.6669) = 0.511$. Three occurrences at average length have term frequency part 1.571 (Problem 2), so the contributions are $-0.405 \times 1.571 = -0.637$ and $0.511 \times 1.571 = 0.803$. Under the RSJ form, a document that contains this query term three times scores 0.637 *less* than one that lacks it, and more occurrences cost more, up to $2.2 \times 0.405 = 0.891$. Lucene's form keeps the contribution positive for every term.

**Problem 4.** Show that BM25 with $k_1 = 0$ is the binary model, and that with $b = 0$ the term frequency part approaches the raw count as $k_1$ grows.

With $k_1 = 0$, $K = 0$ and the part is $\frac{\mathrm{tf} \times 1}{\mathrm{tf} + 0} = 1$ for every $\mathrm{tf} \ge 1$, and 0 for $\mathrm{tf} = 0$. The score is then the sum of the IDF weights of the query terms present, which is the BIM's retrieval status value with that IDF; on query 185 it gives the BIM's average precision of 0.659 again. With $b = 0$, $K = k_1$ and the part is

$$\frac{\mathrm{tf}\,(k_1 + 1)}{\mathrm{tf} + k_1} = \mathrm{tf} \cdot \frac{1 + 1/k_1}{1 + \mathrm{tf}/k_1} \longrightarrow \mathrm{tf} \quad \text{as } k_1 \to \infty,$$

since both $1/k_1$ and $\mathrm{tf}/k_1$ go to 0 for a fixed count. For five occurrences the part is 4.81 at $k_1 = 100$ and 4.998 at $k_1 = 10{,}000$. So $k_1$ moves the function between the BIM at one end and an unnormalized $\mathrm{tf} \times \mathrm{IDF}$ at the other.

## A count is bounded evidence, read against length

A term's count is evidence that a document is about the term, and being about the term is only evidence of relevance. BM25 builds both facts in: the BIM's weight becomes the ceiling a term can earn, and the curve $\mathrm{tf}/(\mathrm{tf} + K)$ approaches it with the 2-Poisson model's shape, at a pace the model does not give: $k_1$ is set by experiment, and on Cranfield the default curve saturates more slowly than the fitted model's and ranks better than a curve as fast as it. How much a document's length should discount its counts depends on why the document is long, which the formula cannot see; $b$ settles it once for a whole collection, and on query 185 no length normalization would have ranked slightly better than the default. On that query these choices break the BIM's ties and raise average precision from 0.659 to 0.784, and over Cranfield's 225 queries the variants that keep a floor under very long documents do not improve on it.

BM25 treats a document as one bag of words, yet a word in a title is stronger evidence than the same word in the body, and adding a BM25 score per field undoes the saturation built here; [[bm25f|BM25F]] shows why and combines the fields before saturating. [[implementing-bm25|Implementing BM25]] gives a tested implementation and the grid of settings behind the Cranfield numbers. [[comparing-ranking-models|Comparing Ranking Models]] tests BM25 against the BIM and TF-IDF with significance tests and tunes it on held-out queries. [[language-models-for-retrieval|Language Models for Retrieval]] reaches an IDF-like weight and a length correction from a different model, by smoothing.

## References

- Apache Software Foundation (2026). Lucene, release 10.6.1: `BM25Similarity.java` and `IndexSearcher.java`; main branch and pull request 15818 (k3, March 2026). https://github.com/apache/lucene. Accessed 20 December 2026.
- Apache Software Foundation (2026). Schema elements: similarity, *Apache Solr Reference Guide* (latest version; source `schema-elements.adoc` on the main branch). https://solr.apache.org/guide/solr/latest/indexing-guide/schema-elements.html. Accessed 20 December 2026.
- Elastic (2026). Similarity settings, *Elasticsearch Reference* (current version; source `similarity.md` on the main branch). https://www.elastic.co/docs/reference/elasticsearch/index-settings/similarity. Accessed 20 December 2026.
- Kamphuis, C., de Vries, A. P., Boytsov, L., and Lin, J. (2020). Which BM25 do you mean? A large-scale reproducibility study of scoring variants. In *Advances in Information Retrieval (ECIR 2020)*, Lecture Notes in Computer Science 12036, 28–34. Authors' preprint.
- Lv, Y., and Zhai, C. (2011a). When documents are very long, BM25 fails! In *Proceedings of SIGIR 2011*, 1103–1104. Cited from Kamphuis and colleagues (2020).
- Lv, Y., and Zhai, C. (2011b). Lower-bounding term frequency normalization. In *Proceedings of CIKM 2011*, 7–16. Cited from Kamphuis and colleagues (2020).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 11.4.3. Cambridge University Press. Online edition (2009).
- OpenSearch Project (2026). Similarity, *OpenSearch Documentation* (latest version; source `_im-plugin/similarity.md` on the main branch). https://docs.opensearch.org/latest/im-plugin/similarity/. Accessed 20 December 2026.
- Robertson, S. E., and Walker, S. (1994). Some simple effective approximations to the 2-Poisson model for probabilistic weighted retrieval. In *Proceedings of SIGIR 1994*, 232–241.
- Robertson, S. E., Walker, S., Jones, S., Hancock-Beaulieu, M., and Gatford, M. (1995). Okapi at TREC-3. In *Overview of the Third Text REtrieval Conference (TREC-3)*, NIST Special Publication 500-225, 109–126.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389.
- Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., and Gurevych, I. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. In *Proceedings of the NeurIPS 2021 Datasets and Benchmarks Track*. arXiv version 4.
