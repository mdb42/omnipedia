---
title: Relevance Feedback
summary: Improving a query from the searcher's judgments of the first results. Cranfield query 185, where reweighting leaves the three unseen relevant abstracts in place, and query 180, where they lift a relevant abstract from rank 10 to rank 1. Rocchio's vector-space update, derived from the optimal query (the difference of the relevant and nonrelevant centroids) and drawn in a two-term plane with Ide's variants; the Robertson–Spärck Jones weight re-estimated from judged counts; expansion terms chosen by offer weight; evaluation on the residual collection; one round of feedback on all 225 Cranfield queries; why searchers rarely give explicit feedback; five worked problems.
tags: information retrieval, relevance feedback, query expansion, probabilistic models
parent: probabilistic-retrieval
---

Relevance feedback rebuilds a query from judgments of its first results. Rocchio's formula moves a vector-space query toward the centroid of the judged relevant documents and away from that of the nonrelevant ones; under inner-product scoring, the best fixed-length query given every judgment is the difference of the two centroids. The Robertson–Spärck Jones weight is the Binary Independence Model's weight with both probabilities estimated from judged counts. Judging the top 10 of all 225 Cranfield queries and scoring on the residual collection, one round raised residual MAP for every method tried: BM25 from 0.115 to 0.157 by reweighting and to 0.204 with ten expansion terms, TF-IDF from 0.114 to 0.258 by Rocchio. Limits: one collection, one round, test-collection judgments in place of a searcher's; few searchers give explicit feedback.

A searcher who types Cranfield query 185, *experimental studies on panel flutter*, and reads the Binary Independence Model's top ten abstracts finds six of the nine relevant ones there. Recognizing a relevant abstract takes a moment's reading. Writing a query that would find the other three is much harder, because the searcher does not know what words those abstracts use. The six judgments are evidence about exactly that: examples of the vocabulary relevant documents use, which relevance feedback turns into a better query.

**Relevance feedback** is the family of methods that turn such judgments into a better query. The system shows initial results, the searcher marks some of them relevant or nonrelevant, and the system builds a revised query from the marks and searches again (Manning, Raghavan and Schütze, 2008, §9.1). The judged documents supply what the original query lacked, and a searcher who cannot name the missing words can still recognize them in a document. Both families of ranking models have a version: in the vector space model the query is a vector that the judgments move, and in the probabilistic model the judgments re-estimate the probabilities that set each term's weight.

This page assumes [[vector-space-model|The Vector Space Model]] for TF-IDF and cosine scoring, [[binary-independence-model|Binary Independence Model]] for the term weight that feedback re-estimates, [[probability-for-information-retrieval|Probability for Information Retrieval]] for smoothing, and [[retrieval-evaluation|Retrieval Evaluation]] for mean average precision. It is the home of relevance feedback methods: Rocchio's update and its optimal query, Ide's variants, probabilistic reweighting from judgments, the offer weight, and residual-collection evaluation. [[vector-space-model-limits|Strengths and Limits of the Vector Space Model]] applies Rocchio's update to a four-document example. The page follows Manning, Raghavan and Schütze (2008, §9.1 and §11.3.4), Salton and Buckley (1990) and Robertson and Spärck Jones (1994). Its numbers come from two scripts in the site repository: `tools/experiments/feedback/rocchio2d.py` for the two-term plane and `tools/experiments/cranfield/feedback_detail.py` for Cranfield, with the main Cranfield table from `cranfb.py` beside it.

## Reweighting and expansion

Judgments can improve a query in two ways, and Rocchio's update, Ide's variants and the RSJ weight differ mainly in how much of each they do.

**Reweighting** changes the weights of the terms already in the query. A query term found in most of the judged relevant documents should count for more, and one found mostly in nonrelevant documents for less. Reweighting cannot reach a relevant document that shares no word with the query.

**Expansion** adds new terms drawn from the judged relevant documents. Suppose the relevant documents keep using *nozzle* and *thrust* while the query said *rocket engine*. Adding those words lets the query find relevant documents that never use the original ones, which addresses the [[what-is-information-retrieval|vocabulary mismatch]] between searcher and author directly. Robertson and Spärck Jones (1994, §3) put the balance plainly: "The power of relevance feedback comes not so much from reweighting the original query terms, as from expanding the query by adding new search terms to it." The Cranfield runs on this page measure that balance on one collection.

## Rocchio's update in the vector space model

Rocchio's update moves the query toward the average of the documents judged relevant, and a little away from the average of those judged nonrelevant. The method treats the query as a vector in the same space as the documents (Rocchio, 1971). Manning, Raghavan and Schütze (2008, §9.1.1) write the revised query as

$$\vec{q}_m = \alpha\, \vec{q}_0 + \beta\, \frac{1}{\lvert D_r \rvert} \sum_{\vec{d} \in D_r} \vec{d} \;-\; \gamma\, \frac{1}{\lvert D_{nr} \rvert} \sum_{\vec{d} \in D_{nr}} \vec{d},$$

where $\vec{q}_0$ is the original query, $D_r$ and $D_{nr}$ are the sets of documents judged relevant and nonrelevant, and $\alpha$, $\beta$ and $\gamma$ set how much each part counts. Each sum divided by its set's size is a **centroid**, the average vector of the set. Any negative weight in the result is set to zero. The textbook says the method was "introduced in and popularized by Salton's SMART system around 1970"; Salton and Buckley (1990, p. 288) date relevance feedback to the mid-1960s.

The centroids contain every term of the judged documents, so Rocchio's update both reweights and expands. Full expansion makes long queries, which Manning, Raghavan and Schütze (2008, §9.1.3) note are slow to evaluate; they suggest keeping only prominent terms, such as the top 20 by term frequency. Salton and Buckley (1990, p. 293) found full expansion often preferable to expansion by the most common terms, by a modest margin.

### The optimal query and where Rocchio's formula comes from

If every relevant and nonrelevant document were known, the best direction for a query would be the difference of their two centroids. Rocchio's formula is that difference computed from the judged documents only, added to the original query. The derivation below shows the first claim; the second is a matter of three substitutions.

**The formal version.** Let $C_r$ and $C_{nr}$ be the sets of all relevant and all nonrelevant documents, with centroids $\vec{\mu}_r = \frac{1}{\lvert C_r \rvert}\sum_{\vec{d} \in C_r} \vec{d}$ and $\vec{\mu}_{nr} = \frac{1}{\lvert C_{nr} \rvert}\sum_{\vec{d} \in C_{nr}} \vec{d}$. Manning, Raghavan and Schütze (2008, §9.1.1, eq. 9.1) ask for the query that maximizes its similarity to the relevant documents minus its similarity to the nonrelevant ones. Take the similarity of a query and a document to be their inner product $\vec{q} \cdot \vec{d}$, with every document vector length-normalized and the query of length 1 (ranking by cosine ignores the query's length). The inner product is then the cosine, the similarity their eq. 9.1 uses. The objective is the average similarity to the relevant documents minus the average similarity to the nonrelevant ones:

$$J(\vec{q}) = \frac{1}{\lvert C_r \rvert}\sum_{\vec{d} \in C_r} \vec{q} \cdot \vec{d} \;-\; \frac{1}{\lvert C_{nr} \rvert}\sum_{\vec{d} \in C_{nr}} \vec{q} \cdot \vec{d}.$$

1. *The objective is one inner product.* The inner product is linear, so the query can be taken outside both sums: $J(\vec{q}) = \vec{q} \cdot \left(\vec{\mu}_r - \vec{\mu}_{nr}\right)$.
2. *An inner product with a unit vector is largest in the direction of the other vector.* By the Cauchy–Schwarz inequality, $\vec{q} \cdot \vec{v} \le \lVert \vec{q} \rVert\, \lVert \vec{v} \rVert = \lVert \vec{v} \rVert$ for a unit vector $\vec{q}$, with equality exactly when $\vec{q} = \vec{v} / \lVert \vec{v} \rVert$ (for $\vec{v} \ne \vec{0}$).
3. *The optimum.* With $\vec{v} = \vec{\mu}_r - \vec{\mu}_{nr}$, the objective is at most $\lVert \vec{\mu}_r - \vec{\mu}_{nr} \rVert$, and the only unit query that reaches it points along the difference of the centroids:

$$\vec{q}_{\mathrm{opt}} \;\propto\; \vec{\mu}_r - \vec{\mu}_{nr} = \frac{1}{\lvert C_r \rvert}\sum_{\vec{d} \in C_r} \vec{d} \;-\; \frac{1}{\lvert C_{nr} \rvert}\sum_{\vec{d} \in C_{nr}} \vec{d}.$$

In words: the best fixed-length query for separating two sets of unit-length documents by average inner product points from the nonrelevant centroid to the relevant one. This is the optimal query of Manning, Raghavan and Schütze (eq. 9.2). Salton and Buckley (1990, p. 289) give the same form, a difference of sums of length-normalized document vectors, as the best query under inner-product scoring and credit it to Rocchio (1966, 1971). If the documents are not length-normalized, the same three steps maximize the difference of average inner products instead, and the optimum is the difference of the centroids of the raw vectors.

The optimal query cannot be used as it stands, because the full set of relevant documents is what the search is trying to find. Rocchio's formula (eq. 9.3 of Manning, Raghavan and Schütze) makes three changes:

- The unknown sets $C_r$ and $C_{nr}$ are replaced by the judged sets $D_r$ and $D_{nr}$, a small sample of each.
- The original query is kept, with weight $\alpha$. Salton and Buckley (1990, p. 289) state that "experience shows that the original query terms should be preserved in a new feedback formulation". On this page's reading the reason is the sample: a handful of judged documents is a small sample of the relevant set, and the query is the only other evidence of what the searcher wants.
- The two centroids get separate weights $\beta$ and $\gamma$. Manning, Raghavan and Schütze (2008, §9.1.1) suggest $\alpha = 1$, $\beta = 0.75$ and $\gamma = 0.15$ as reasonable values, with $\gamma < \beta$ because positive feedback "turns out to be much more valuable than negative feedback". They note that many systems allow only positive feedback, $\gamma = 0$.

**Example (which objective the centroid difference maximizes).** The difference of the centroids is the exact maximizer of $J$, the difference of *average inner products*. It is not in general the maximizer of $\cos(\vec{q}, \vec{\mu}_r) - \cos(\vec{q}, \vec{\mu}_{nr})$, the difference of the cosines with the two centroids. Steps 1 and 2 applied to that objective, which equals $\vec{q} \cdot \left(\vec{\mu}_r / \lVert \vec{\mu}_r \rVert - \vec{\mu}_{nr} / \lVert \vec{\mu}_{nr} \rVert\right)$ for a unit query, give the difference of the *unit-length* centroids. The two directions coincide when the centroids have equal lengths. In the *rocket*–*nozzle* plane of the next section they differ, at 116.6 and 124.2 degrees.

### Rocchio in two dimensions

With only two terms, the whole method can be drawn. Let the axes be the weights of *rocket* and *nozzle*. The searcher typed *rocket*, so $\vec{q}_0 = (1, 0)$. The system returned four documents, and the searcher judged them. Two more documents have not been seen yet:

| Document | rocket | nozzle | Judgment | Cosine with $\vec{q}_0$ |
|---|---|---|---|---|
| R1 | 0.6 | 0.8 | relevant | 0.600 |
| R2 | 0.2 | 0.9 | relevant | 0.217 |
| N1 | 0.9 | 0.1 | nonrelevant | 0.994 |
| N2 | 0.7 | 0.0 | nonrelevant | 1.000 |
| U1 | 0.1 | 0.7 | not yet seen | 0.141 |
| U2 | 0.8 | 0.3 | not yet seen | 0.936 |

The relevant documents are about nozzles; the nonrelevant ones mention rockets and little else. Of the two unseen documents, U1 resembles the relevant ones and U2 the nonrelevant ones, yet the original query ranks U2 far above U1.

The computation, with $\alpha = 1$, $\beta = 0.75$, $\gamma = 0.15$:

1. Relevant centroid: $\frac{1}{2}\left((0.6, 0.8) + (0.2, 0.9)\right) = (0.40, 0.85)$.
2. Nonrelevant centroid: $\frac{1}{2}\left((0.9, 0.1) + (0.7, 0.0)\right) = (0.80, 0.05)$.
3. $\vec{q}_m = (1, 0) + 0.75\,(0.40, 0.85) - 0.15\,(0.80, 0.05) = (1 + 0.30 - 0.12,\; 0 + 0.6375 - 0.0075) = (1.18, 0.63)$.

The revised query points 28.1 degrees above the *rocket* axis.

**Example (one round does not reorder the unseen documents).** After one round of Rocchio's update with these weights, U1 does not overtake U2. Before feedback, U2's cosine with the query is 0.936 and U1's is 0.141. Afterward U1's cosine has risen to 0.591, but U2's has also risen, from 0.936 to 0.991: the query has turned only part of the way. What has changed is that *nozzle*, a word the searcher never typed, now carries 0.63 of weight. A document that uses only *nozzle* is no longer invisible. Problem 4 below finds how large $\beta$ must be for U1 to pass U2.

{{figure: rocchio-plane.svg | Left: the Rocchio update in the rocket–nozzle plane. The original query q0 points along the rocket axis. Adding 0.75 times the relevant centroid (the plus sign near R1 and R2) is the long dashed step; subtracting 0.15 times the nonrelevant centroid (the plus sign near N1 and N2) is the much shorter dashed step after it. The result, qm, is turned 28 degrees toward the relevant documents. Right: Ide dec-hi, which adds the relevant vectors whole and subtracts only the top-ranked nonrelevant document N2, turns the query to 57 degrees, past U2 and toward U1; the Rocchio direction is dotted for comparison.}}

**Only the ratios of the weights matter for ranking.** Documents are ranked by cosine, which ignores the query vector's length. Multiplying $\alpha$, $\beta$ and $\gamma$ by the same positive number changes the length of $\vec{q}_m$ but not its direction, so only $\beta/\alpha$ and $\gamma/\alpha$ affect the results. With $\alpha = 1$, $\beta = 0.5$, $\gamma = 0.5$ the query is $(0.80, 0.40)$, at 26.6 degrees.

**Negative feedback moves this query little.** The nonrelevant centroid lies almost on the original query. Subtracting it mostly shortens the query along the *rocket* axis, which tilts it only slightly: with $\gamma = 0$ the angle is 26.1 degrees instead of 28.1. On this page's reading, the plane shows a general weakness. Two nonrelevant documents can be wrong in different ways, so their centroid need not describe anything the searcher wants to avoid; here it describes only what the query already said.

**Example (the optimal query in the plane).** Treat the four judged documents as the whole of $C_r$ and $C_{nr}$. The difference of the centroids is $(0.40, 0.85) - (0.80, 0.05) = (-0.40, 0.80)$, which points 116.6 degrees from the *rocket* axis and has length 0.894. That length is the largest value $J$ can take, and a search over every direction in steps of 0.01 degree finds the maximum at 116.57 degrees. The original query has $J = (1, 0) \cdot (-0.40, 0.80) = -0.40$: it is more similar to the nonrelevant documents than to the relevant ones. Rocchio's revised query, at 28.1 degrees, has $J = 0.024$, barely above zero. The optimal direction has a negative *rocket* weight. It would rank documents by how little they say about rockets, which separates these four documents and is not what the searcher asked for. Keeping $\alpha\,\vec{q}_0$ and clipping negative weights holds the revised query near the request. For the other objective, the difference of cosines with the centroids, the maximizer is $(0.4258, 0.9048) - (0.9981, 0.0624) = (-0.5723, 0.8424)$, at 124.2 degrees, not 116.6, because the relevant centroid is longer than the nonrelevant one (0.939 against 0.802).

The four document vectors of this example are not of length 1 (their lengths are 1.000, 0.922, 0.906 and 0.700), so $J$ here is the inner-product objective. Scaling each document to length 1 first makes $J$ the average cosine of eq. 9.1. Its optimum is the difference of the centroids of the scaled documents, $(0.4085, 0.8881) - (0.9969, 0.0552) = (-0.5885, 0.8329)$, at 125.2 degrees, where the objective is 1.020. Under that objective Rocchio's revised query scores $-0.127$: it is still closer, on average, to the nonrelevant documents. The conclusion is the same under all three readings. The optimum points away from *rocket*, and the practical form stops well short of it.

{{demo: rocchio-plane | The rocket-nozzle example, live. Change the method, move the α, β, and γ sliders (they apply to Rocchio), or press a document's button to change its judgment, and watch the revised query turn. The readout gives the revised vector, its angle, and the cosine ranking of all six documents, with the unjudged ones starred. With the defaults it shows (1.18, 0.63) at 28.1 degrees.}}

### Ide's variants

Ide's variants add the judged document vectors to the query without dividing by the number of documents, where Rocchio's formula divides each sum by its set's size (Ide, 1971). The two forms below follow the descriptions and names in Salton and Buckley's later review (1990, p. 292 and Table 3).

**Ide regular** adds every judged relevant document and subtracts every judged nonrelevant one: $\vec{q}_m = \vec{q}_0 + \sum_{\vec{d} \in D_r} \vec{d} - \sum_{\vec{d} \in D_{nr}} \vec{d}$.

**Ide dec-hi** adds every judged relevant document and subtracts only $\vec{d}_{\mathrm{top}}$, the highest-ranked nonrelevant one: $\vec{q}_m = \vec{q}_0 + \sum_{\vec{d} \in D_r} \vec{d} - \vec{d}_{\mathrm{top}}$. In Salton and Buckley's words, the single nonrelevant document "provides a definite point in the vector space from which the new feedback query is removed" (p. 292). Manning, Raghavan and Schütze (2008, §9.1.1) describe the variant differently, as Rocchio's formula with only that one nonrelevant document, and note that, in comparisons whose results are "rather inconclusive", some studies have suggested it is "the most effective or at least the most consistent performer".

In the plane, Ide regular gives $(1, 0) + (0.8, 1.7) - (1.6, 0.1) = (0.2, 1.6)$, at 82.9 degrees. Two relevant documents added at full strength overwhelm a query of length 1. Ide dec-hi subtracts only N2, the nonrelevant document the original query ranked first, giving $(1.1, 1.7)$ at 57.1 degrees. Both put U1 above U2. Without the division, the more documents are judged, the less the original query counts, so Ide's methods trust the judgments more than Rocchio's defaults do.

Salton and Buckley (1990) compared twelve feedback methods on six collections, one of them a 1,397-document version of Cranfield with 225 queries, in 72 runs that combined the methods with document weightings and expansion settings. The top 15 documents of each initial search were judged (p. 291), and every method was evaluated on the residual collection, the collection without the documents already seen. They name Ide dec-hi "the best overall relevance feedback method" and call it "computationally very efficient" (p. 293). On Cranfield, with weighted documents and expansion by all terms, it raised average precision at recall 0.25, 0.5 and 0.75 from 0.116 for the initial search to 0.301, a gain of 160 percent, sixth of the 72 runs on that collection (Table 4, p. 294). Ide regular reached 0.251 there.

## Reweighting in the probabilistic model: the RSJ weight

The [[binary-independence-model|Binary Independence Model]] ranks without judgments by guessing how often each query term occurs in relevant documents, and judgments supply an estimate of that rate. The model's Robertson–Spärck Jones (RSJ) term weight (Robertson and Spärck Jones, 1976), derived in that article, is

$$c_t = \ln \frac{(s + \tfrac12) \,/\, (S - s + \tfrac12)}{(\mathrm{df}_t - s + \tfrac12) \,/\, (N - \mathrm{df}_t - S + s + \tfrac12)},$$

where $N$ is the number of documents in the collection, $\mathrm{df}_t$ the number that contain term $t$, $S$ the number of documents judged relevant and $s$ the number of those that contain the term. Robertson and Spärck Jones (1994, §3, formula 3) give it as the relevance weight for every search after the first.

**Where the judgments enter.** The BIM's weight for a query term is a log odds ratio, $c_t = \ln \frac{p_t\,(1 - u_t)}{u_t\,(1 - p_t)}$, where $p_t$ is the probability that a relevant document contains the term and $u_t$ the probability that a nonrelevant one does. Feedback re-estimates both from counts. Of the $S$ judged relevant documents, $s$ contain the term. Every other document, judged nonrelevant or not judged at all, is counted as nonrelevant: there are $N - S$ of them, and $\mathrm{df}_t - s$ contain the term. Adding one half to each count, as [[probability-for-information-retrieval|Probability for Information Retrieval]] derives from a Beta prior, gives

$$p_t = \frac{s + \tfrac12}{S + 1}, \qquad u_t = \frac{\mathrm{df}_t - s + \tfrac12}{N - S + 1}.$$

These are the smoothed estimates of Manning, Raghavan and Schütze (2008, §11.3.4), whose $u_t$ takes the same form in the pseudo-relevance version of the procedure. The complements are $1 - p_t = \frac{S - s + \frac12}{S + 1}$ and $1 - u_t = \frac{N - S - \mathrm{df}_t + s + \frac12}{N - S + 1}$. In each odds the denominators cancel:

$$\frac{p_t}{1 - p_t} = \frac{s + \tfrac12}{S - s + \tfrac12}, \qquad \frac{1 - u_t}{u_t} = \frac{N - \mathrm{df}_t - S + s + \tfrac12}{\mathrm{df}_t - s + \tfrac12}.$$

Their product is the ratio inside the logarithm above. So the RSJ weight is exactly the BIM's weight with $p_t$ and $u_t$ estimated from the judged documents, and nothing else in the model changes.

Without judgments, $S = s = 0$ and the weight reduces to $\ln \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}$, a form of IDF. With judgments, terms that occur in many judged relevant documents gain weight and terms that occur in none lose it. The BIM article works the weight with full knowledge of a query's relevant documents; in feedback the judgments are partial, only what the searcher saw. In [[okapi-bm25|BM25]] the same weight replaces the IDF component (Robertson and Spärck Jones, 1994, §3, formula 5).

### Reweighting leaves query 185's unseen abstracts in place

On query 185 the judged top 10 holds six relevant abstracts, so $S = 6$. *Panel* and *flutter* occur in all six and gain weight, *experiment* in five gains less, and *studi* (the stem of *studies*), in only two, loses some. The three relevant abstracts the searcher has not seen keep their places in the residual ranking, 1st, 6th and 8th, before and after, and their average precision stays at 0.569 (`feedback_detail.py 185`). Every one of the nine relevant abstracts contains both *panel* and *flutter* ([[binary-independence-model|Binary Independence Model]] counts them). On this page's reading, that is why nothing moved: reweighting can only reorder documents by the query's own terms, and the two that matter most are in every relevant abstract, judged or not. A query whose judged documents tell its terms apart shows the mechanism better.

### Reweighting on Cranfield query 180

Query 180 of the Cranfield collection asks "how does scale height vary with altitude in an atmosphere". It analyzes to seven terms, *how*, *doe*, *scale*, *height*, *vari*, *altitud* and *atmospher*. The collection has $N = 1{,}400$ documents, and 7 are relevant to this query. The BIM without judgments ranks them. The searcher judges the top 10 and finds three relevant (documents 617, 616 and 622), so $S = 3$.

**Example (two rare function words lose the most).** Feedback takes 1.948 from the weight of *how* and from that of *doe* (the stem of *does*), the largest loss of any term. Before feedback these two had the highest weights of all, because they are rare words in a collection of technical abstracts. Neither occurs in any of the three judged relevant documents. For each query term, with natural logarithms, rounded to three decimals:

| Term | $\mathrm{df}_t$ | $s$ (of 3) | Weight before | Weight after | Change |
|---|---|---|---|---|---|
| height | 34 | 3 | 3.679 | 5.716 | +2.037 |
| scale | 51 | 3 | 3.266 | 5.272 | +2.006 |
| atmospher | 77 | 3 | 2.838 | 4.823 | +1.985 |
| vari | 144 | 2 | 2.163 | 2.687 | +0.524 |
| altitud | 45 | 1 | 3.394 | 2.904 | −0.490 |
| how | 31 | 0 | 3.772 | 1.824 | −1.948 |
| doe | 46 | 0 | 3.372 | 1.424 | −1.948 |

For *height*, the estimates are $p_t = 3.5/4 = 0.875$ and $u_t = 31.5/1{,}398 = 0.0225$, and the weight is $\ln \frac{3.5/0.5}{31.5/1{,}366.5} = \ln(7 \times 43.38) = \ln 303.7 = 5.716$.

An IDF has no way to tell a rare function word from a rare content word, and the judgments tell them apart. A term in every judged relevant document gains about 2.0, and a term in none loses about 1.9, whatever its document frequency. The change is driven by the first half of the log odds ratio, $\ln \frac{s + 0.5}{S - s + 0.5}$, which with $S = 3$ goes from $\ln 1 = 0$ to $\ln 7 = 1.946$ or $\ln(1/7) = -1.946$. The second half, the odds for nonrelevant documents, barely moves, because three documents are a small part of 1,400: it accounts for $+0.091$ of the $+2.037$ gained by *height* and for $-0.002$ of the $-1.948$ lost by *how*. *Altitud* drops a little, since only one of the three relevant documents uses it.

The effect shows on the documents the searcher has not seen. Of the four remaining relevant documents, document 621 moves from rank 10 to the top of the residual ranking. It stands there in a three-way tie at the highest score with two nonrelevant documents, 799 and 1166. Ties are broken by document number throughout these experiments, which puts 621 first. Average precision over the unseen documents rises from 0.086 to 0.306. Part of that figure is the tie-break: it would be 0.139 with 621 placed last of the three, and it is 0.209 averaged over the three positions. The BIM's scores are sums of a few term weights and tie often, so the same convention is at work in the all-query Cranfield runs.

### Choosing expansion terms by offer weight

Reweighting cannot find a relevant document that shares no words with the query, so expansion needs a way to rank the candidate terms of the judged relevant documents. In Efthimiadis's (1992, §7.4, p. 113) account of Robertson (1990), whatever weight a term is searched with, the decision to include it should rank candidates by $c_t\,(p_t - u_t)$, a term's weight times the difference between its probabilities in relevant and nonrelevant documents, and not by the weight alone. Robertson and Spärck Jones (1994, §3) rank candidates instead by the **offer weight** $s \times c_t$, citing Robertson (1990). They advise adding the top 10 or 20, a number "probably fairly safe" because the useful terms outweigh the "rubbish terms" it will usually include, and they weight each added term by its RSJ weight: the offer weight "is purely for the selection decision". The offer weight combines how strongly a term indicates relevance with how many judged relevant documents contain it.

The offer weight can be read as an approximation of Robertson's value, in two substitutions; the derivation is this page's. Estimate $p_t$ by the fraction $s/S$ of judged relevant documents that contain the term, and neglect $u_t$, which is small for any term that is not common in the collection. Then $c_t\,(p_t - u_t) \approx c_t\, s / S$. Within one query $S$ is the same for every candidate, so ranking by $c_t\, s/S$ is ranking by $s \times c_t$. What the offer weight leaves out is the term $-c_t\,u_t$, which matters only for frequent candidates.

For query 180, the ten best candidates from the three judged relevant documents are:

| Term | $s$ (of 3) | $\mathrm{df}_t$ | $c_t$ | Offer weight $s \times c_t$ |
|---|---|---|---|---|
| km | 3 | 10 | 7.168 | 21.505 |
| perige | 3 | 10 | 7.168 | 21.505 |
| orbit | 3 | 17 | 6.504 | 19.512 |
| satellit | 3 | 32 | 5.783 | 17.349 |
| upper | 3 | 41 | 5.510 | 16.530 |
| densiti | 3 | 88 | 4.677 | 14.031 |
| chang | 3 | 122 | 4.316 | 12.948 |
| 200 | 2 | 7 | 6.045 | 12.090 |
| air | 3 | 184 | 3.848 | 11.545 |
| determin | 3 | 299 | 3.258 | 9.775 |

The judged documents are about measuring the density of the upper atmosphere from satellite orbits, and the candidates say so: *perigee*, *orbit*, *satellite*, *density*. None of these appear in the query. The offer weight favors terms found in all three documents: nine of the ten have $s = 3$. A term in only two needs a much higher weight to compete, as *200* does: it occurs in only 7 documents of the collection, and in both judged documents it belongs to a height (document 622 speaks of "heights above 200 km"). The list also shows the method's weakness. Generic words such as *chang* and *determin* qualify simply by being in every judged document, an accident of a three-document sample.

**Example (the two selection rules on query 180).** Ranking the same candidates by Robertson's $c_t\,(p_t - u_t)$, with $p_t = s/S$ and $u_t = (\mathrm{df}_t - s)/(N - S)$, gives nearly the same list. The first six terms are the same in the same order. Then *200* (value 4.008) moves ahead of *chang* (3.948), *air* stays ninth, and *h* (3.115) takes tenth place from *determin* (2.568). The differences are where the neglected term predicts: *chang*, *air* and *determin* occur in 122, 184 and 299 documents, so their $u_t$ is not negligible, and the full rule marks them down. For *km*, in only 10 documents, $c_t\,s/S = 7.168$ and $c_t\,(p_t - u_t) = 7.133$ hardly differ.

## Evaluating feedback on the residual collection

Feedback must be measured on the documents the searcher has not yet seen, because a judged document ranked again is worth nothing to the searcher. Salton and Buckley (1990, p. 292) give the case: an item first retrieved at rank 7 or 8 and brought back at rank 1 or 2 improves recall and precision, but "a relevant item brought to the user's attention for a second time is of no interest to the user". Measured over the whole collection, feedback therefore looks better than it is. Manning, Raghavan and Schütze (2008, §9.1.5) report that this naive comparison gives "spectacular gains", "on the order of 50% in mean average precision", and call it "cheating", since the gains come partly from the judged relevant documents now ranking higher.

**Residual collection** evaluation removes the judged documents. In the form Salton and Buckley (1990, p. 292) describe, after Chang, Cirillo and Razon (1971), every item the searcher has seen, relevant or not, is removed, and both the initial and the feedback search are evaluated on the reduced collection only. The absolute scores fall, because the easiest relevant documents are gone, but in their words the method "maintains a correct relative difference between initial and feedback runs". Manning, Raghavan and Schütze (2008, §9.1.5) define the residual collection as the collection minus the documents assessed relevant and warn that measured performance can then fall below the original query's, and that comparing performance with and without feedback is hard because the collection and its number of relevant documents change between the two; variants of feedback can still be compared with each other. Evaluating both rankings on the same reduced set, as Salton and Buckley do and as this page does, keeps that comparison on equal terms; only before-and-after comparisons on the same residual collection are meaningful. Manning, Raghavan and Schütze add two other designs: a second collection for the comparison, and user studies that time how fast searchers find relevant documents.

In query 180 the residual collection is the 1,390 documents outside the top 10, with the four relevant documents among them, and the rise from 0.086 to 0.306 is measured there.

## One round of feedback on all 225 Cranfield queries

The Cranfield collection has 1,400 documents and 225 queries with relevance judgments. Each query was run with three models, using the setup of [[comparing-ranking-models|Comparing Ranking Models]]. The judgments for each ranking's top 10 documents were then treated as the searcher's feedback, and the feedback queries were evaluated on the residual collection, with the 10 judged documents removed from both rankings:

| Method | Residual MAP before | Residual MAP after | Queries improved | Queries harmed |
|---|---|---|---|---|
| BIM, reweighted with the RSJ weight | 0.095 | 0.140 | 111 | 32 |
| BM25, with the RSJ weight replacing IDF | 0.115 | 0.157 | 133 | 59 |
| TF-IDF, with Rocchio ($\alpha = 1$, $\beta = 0.75$, $\gamma = 0.15$) | 0.114 | 0.258 | 151 | 45 |

Each of the three changes is significant by a paired randomization test with 20,000 random sign assignments (see [[significance-testing|Comparing Systems with Significance Tests]]), at $p = 0.00005$, the smallest value that many assignments can give. Two details of the setup matter for reading the table. The BM25 baseline uses the IDF $\ln\left(1 + \frac{N - \mathrm{df}_t + 0.5}{\mathrm{df}_t + 0.5}\right)$, so the RSJ weight changes the IDF's form as well as adding the judgments. The Rocchio update adds document vectors with lnc weights times IDF to the original ltc query, and the revised query is scored against lnc document vectors.

{{figure: residual-scatter.svg | Residual average precision of each Cranfield query before (horizontal) and after (vertical) one round of feedback on the top 10. Points above the dashed diagonal improved. Left: BM25 with RSJ reweighting, which changes only the weights of the query's own terms; most points move up a little. Right: Rocchio on TF-IDF, which also adds terms; some queries that started near zero reach 0.3 or more.}}

A second set of runs varies the method within each family, starting from the same initial rankings:

| Method | Residual MAP before | Residual MAP after | Improved | Harmed |
|---|---|---|---|---|
| Rocchio, $\beta = 0.75$, $\gamma = 0$ | 0.114 | 0.258 | 144 | 22 |
| Rocchio, $\beta = 0.5$, $\gamma = 0.5$ | 0.114 | 0.236 | 152 | 44 |
| Ide regular | 0.114 | 0.158 | 84 | 112 |
| Ide dec-hi | 0.114 | 0.247 | 131 | 66 |
| BM25, RSJ reweighting plus 10 offer-weight terms | 0.115 | 0.204 | 128 | 67 |
| BM25, RSJ reweighting plus 20 offer-weight terms | 0.115 | 0.216 | 124 | 72 |

The expansion terms are added with their RSJ weights as BM25 term weights. MAP values are rounded to three decimals, and all the changes are significant at the 0.01 level. Five observations follow:

- **Reweighting alone raises residual MAP.** Without adding any terms, RSJ reweighting raises the BIM's residual MAP by nearly half, from 0.095 to 0.140, and BM25's by more than a third, from 0.115 to 0.157.
- **Within BM25, expansion adds more than reweighting.** Adding the ten best offer-weight terms to the reweighted query raises residual MAP from 0.157 to 0.204 ($p = 0.001$), and twenty terms reach 0.216. Rocchio, which expands with every term of the judged relevant documents, more than doubles TF-IDF's residual MAP. This agrees with Robertson and Spärck Jones's (1994, §3) statement that the power of feedback comes more from expansion than from reweighting. Salton and Buckley (1990, p. 295) found that collections with short queries tend to gain more from feedback, Cranfield's among them, with 9.2 query terms on average in their version; on this page's reading, short queries leave more of the relevant vocabulary for expansion to add.
- **Negative feedback leaves the mean unchanged.** Rocchio with $\gamma = 0$ reaches the same residual MAP, 0.258, as with $\gamma = 0.15$. The difference is in the counts, taken up below.
- **Subtracting every nonrelevant document cancels much of the relevant evidence.** Ide dec-hi, using one nonrelevant document, comes close to Rocchio (0.247 against 0.258); in Salton and Buckley's Table 4 it was slightly ahead on Cranfield, 0.301 against 0.296 for Rocchio with $\beta = 0.75$, $\gamma = 0.25$. Ide regular gains far less (0.158) and harms more queries than it helps, where in Salton and Buckley's Table 4 it rose on Cranfield from 0.116 to 0.251. Here TF-IDF's top 10 holds on average 2.3 relevant documents and 7.7 nonrelevant ones (its precision at 10 is 0.228), and Ide regular subtracts all of the nonrelevant ones at full strength. The two experiments differ in more than the method: Salton and Buckley judged the top 15, not the top 10, weighted terms by their own scheme rather than lnc.ltc, and measured average precision at three recall levels rather than MAP.
- **Feedback needs something to learn from.** For 56 of the 225 queries, the BIM's top 10 contained no relevant document. The RSJ reweighting then has no positive examples, falls back to the IDF weights and leaves the BIM's ranking unchanged, up to the order of tied documents (in three of the 56 the script's floating-point ties fall differently; average precision is the same in all 56).

The $\gamma$ runs show what negative feedback changes. With $\gamma = 0$, a query whose top 10 contains no relevant document (34 of the 225 under TF-IDF) is left unchanged, and 59 queries in all are neither improved nor harmed. With $\gamma = 0.15$, queries are also pushed away from their nonrelevant documents. The counts become 151 improved and 45 harmed, 7 more improved and 23 more harmed, with residual MAP unchanged at three decimals. On Cranfield, moving away from what is known to be wrong changed many queries' rankings and added nothing on average.

## Why searchers rarely give explicit feedback

Explicit relevance feedback is rarely used in practice, despite results like these. Manning, Raghavan and Schütze (2008, §9.1.4) report that the Excite web search engine first offered full relevance feedback and in time dropped it "due to lack of use". In Spink, Jansen and Ozmultu's (2000) study of Excite, as they summarize it, only about 4% of query sessions used the feedback option, mostly through a "More like this" link next to each result, and for those who used it, results improved about two thirds of the time. The textbook gives several reasons (§9.1.3 and §9.1.4). Users are often reluctant to give explicit feedback or to prolong the search. It is harder to understand why a document was retrieved after feedback. The long revised queries are slow to evaluate. And, they suggest, feedback is hard to explain to the average user and mainly raises recall, which web searchers are rarely concerned with.

The idea survived in less demanding forms:

- **Implicit feedback** infers judgments from behavior, such as clicks, rather than asking for them. Manning, Raghavan and Schütze (2008, §9.1.7) call it less reliable than explicit feedback but more useful than pseudo-relevance feedback; [[online-evaluation|Online Evaluation]] takes up what a click means.
- **Interactive query expansion** suggests expansion terms or related queries and lets the searcher choose. [[query-expansion|Query Expansion]] covers it, with expansion from thesauri built before any query is seen.
- **[[pseudo-relevance-feedback|Pseudo-relevance feedback]]** assumes the top results are relevant and applies feedback with no searcher involvement at all.
- **Technology-assisted review** in legal discovery uses reviewers' judgments the same way. In the effort that [[search-in-professional-domains|Search in Professional Domains]] describes, a team trained an active-learning classifier from its reviewers' judgments and estimated from them how far down its ranking to stop.

## Terms used on this page

- **Relevance feedback:** revising a query from the searcher's judgments of retrieved documents.
- **Reweighting:** changing the weights of the query's own terms from the judgments.
- **Expansion:** adding terms from the judged relevant documents to the query.
- **Centroid:** the average vector of a set of documents.
- **Optimal query:** the unit query along the difference of the centroids of all relevant and all nonrelevant documents, which maximizes the difference of their average inner products.
- **Rocchio's update:** the original query plus $\beta$ times the judged relevant centroid minus $\gamma$ times the judged nonrelevant centroid, with negative weights set to zero.
- **Ide regular and Ide dec-hi:** updates that add judged document vectors without dividing by their number; dec-hi subtracts only the highest-ranked nonrelevant document.
- **Robertson–Spärck Jones (RSJ) weight:** the Binary Independence Model's term weight with $p_t$ and $u_t$ estimated, with add-½ smoothing, from the judged counts.
- **Offer weight:** $s \times c_t$, the score by which candidate expansion terms are ranked.
- **Residual collection:** the collection with the documents the searcher has already seen removed, on which feedback is evaluated.
- **Pseudo-relevance feedback:** relevance feedback that assumes the top-ranked documents are relevant.

## Worked problems

Problems 1 and 2 are adapted from Exercises 9.5 and 9.6 of Manning, Raghavan and Schütze (2008) with new data, and Problem 3 from Exercise 9.3 with the site's own counterexample; all are solved in this page's own words. Problems 4 and 5 are posed on this page's two examples, the *rocket*–*nozzle* plane and Cranfield query 180. The scripts `tools/experiments/feedback/rocchio2d.py` and `tools/experiments/cranfield/feedback_detail.py` compute and check the numbers of Problems 1 to 5.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 9.5).** A searcher's query is *cheap flights cheap hotels discount flights*. The searcher judges document $d_1$, *cheap Paris flights cheap flights*, relevant, and document $d_2$, *luxury hotels Paris*, nonrelevant. Weights are raw term frequencies, with no scaling, no document frequency and no length normalization. Find the revised query under Rocchio's formula with $\alpha = 1$, $\beta = 0.75$, $\gamma = 0.25$.

*Solution.* There is one judged document of each kind, so each centroid is that document's vector. Term by term, $\vec{q}_m = \vec{q}_0 + 0.75\,\vec{d}_1 - 0.25\,\vec{d}_2$:

| Term | $\vec{q}_0$ | $\vec{d}_1$ | $\vec{d}_2$ | $\vec{q}_0 + 0.75\,\vec{d}_1 - 0.25\,\vec{d}_2$ | Revised query |
|---|---|---|---|---|---|
| cheap | 2 | 2 | 0 | $2 + 1.5 - 0 = 3.5$ | 3.5 |
| flights | 2 | 2 | 0 | $2 + 1.5 - 0 = 3.5$ | 3.5 |
| hotels | 1 | 0 | 1 | $1 + 0 - 0.25 = 0.75$ | 0.75 |
| discount | 1 | 0 | 0 | 1 | 1 |
| Paris | 0 | 1 | 1 | $0 + 0.75 - 0.25 = 0.5$ | 0.5 |
| luxury | 0 | 0 | 1 | $0 + 0 - 0.25 = -0.25$ | 0 |

The negative weight of *luxury* is set to zero. The revised query has gained *Paris*, although the nonrelevant document contains it too: with $\beta > \gamma$, a word that occurs once in each judged document keeps a positive weight, $0.75 - 0.25 = 0.5$. Its weight on *hotels* has fallen, because only the nonrelevant document contains that word.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 9.6).** A search system applies relevance feedback to the words of result titles only, with term frequency weights and neither length normalization nor IDF. For the query *jaguar speed*, the top three titles are *jaguar top speed cat*, *jaguar cat rainforest habitat* and *jaguar car top speed*. The searcher judges the first two relevant and the third nonrelevant. Find the revised query under Rocchio's formula with $\alpha = \beta = \gamma = 1$, listing the terms in alphabetical order.

*Solution.* The relevant centroid is half the sum of the first two titles: *jaguar* 1, *cat* 1, and 0.5 each for *top*, *speed*, *rainforest* and *habitat*. The nonrelevant centroid is the third title: *jaguar*, *car*, *top* and *speed*, 1 each. Then $\vec{q}_m = \vec{q}_0 + \vec{\mu}_r - \vec{\mu}_{nr}$:

| Term | $\vec{q}_0$ | Relevant centroid | Nonrelevant centroid | Sum | Revised query |
|---|---|---|---|---|---|
| car | 0 | 0 | 1 | −1 | 0 |
| cat | 0 | 1 | 0 | 1 | 1 |
| habitat | 0 | 0.5 | 0 | 0.5 | 0.5 |
| jaguar | 1 | 1 | 1 | 1 | 1 |
| rainforest | 0 | 0.5 | 0 | 0.5 | 0.5 |
| speed | 1 | 0.5 | 1 | 0.5 | 0.5 |
| top | 0 | 0.5 | 1 | −0.5 | 0 |

The revised query is *cat* 1, *habitat* 0.5, *jaguar* 1, *rainforest* 0.5, *speed* 0.5, with *car* and *top* at zero. *Top* occurs in a relevant title, yet it is removed: with $\gamma = \beta$ the single nonrelevant title outweighs the half share it has in the relevant centroid. For the same reason the searcher's own word *speed* drops from 1 to 0.5.

**Problem 3 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 9.3).** State when the revised query $\vec{q}_m$ of Rocchio's formula equals the original query $\vec{q}_0$, and decide whether in every other case $\vec{q}_m$ is closer than $\vec{q}_0$ to the centroid of the relevant documents.

*Solution.* Subtracting $\vec{q}_0$ from the formula gives $\vec{q}_m - \vec{q}_0 = (\alpha - 1)\,\vec{q}_0 + \beta\,\vec{\mu}_r - \gamma\,\vec{\mu}_{nr}$, where the centroids are those of the judged documents. So $\vec{q}_m = \vec{q}_0$ exactly when that vector is zero. With $\alpha = 1$ the condition is $\beta\,\vec{\mu}_r = \gamma\,\vec{\mu}_{nr}$. It holds when $\beta = \gamma = 0$, when no documents are judged (both sums are empty), and in the coincidence that the two weighted centroids are equal, for example $\beta = \gamma$ with relevant and nonrelevant documents that have the same centroid. If negative weights are clipped, $\vec{q}_m$ can also equal $\vec{q}_0$ when the change falls only on terms whose weight is zero in $\vec{q}_0$ and is negative there. For ranking by cosine, only the direction matters, and the direction is unchanged whenever $\vec{q}_m$ is a positive multiple of $\vec{q}_0$, which adds the case $\beta = \gamma = 0$ with any $\alpha > 0$.

The question does not say how closeness is measured. It is measured here by angle (equivalently, by cosine), since ranking ignores a query's length. The answer to the second part is no. The formula moves the query toward the relevant centroid and away from the nonrelevant one, and the second movement can carry it away from the relevant centroid too. In the *rocket*–*nozzle* plane, take $\vec{q}_0 = (1, 0.5)$, the relevant documents R1 and R2 with centroid $(0.40, 0.85)$, one judged nonrelevant document at $(0.1, 0.7)$, and $\alpha = 1$, $\beta = 0.1$, $\gamma = 0.5$. Then

$$\vec{q}_m = (1, 0.5) + 0.1\,(0.40, 0.85) - 0.5\,(0.1, 0.7) = (0.99, 0.235).$$

The original query points at 26.6 degrees and the revised one at 13.4 degrees, while the relevant centroid lies at 64.8 degrees. The cosine with the relevant centroid falls from 0.785 to 0.623. The Euclidean distance to the centroid also grows, from 0.695 to 0.852. A nonrelevant document that lies in the direction of the relevant ones, weighted more heavily than they are, pushes the query the wrong way. With $\gamma = 0$ and $\beta > 0$ this cannot happen in angle: $\vec{q}_0 + \beta\,\vec{\mu}_r$ lies between $\vec{q}_0$ and $\vec{\mu}_r$ in angle whenever the two are not already parallel, since it is a combination of the two with positive coefficients. In Euclidean distance it can: if $\vec{q}_0 = \vec{\mu}_r$, any $\beta > 0$ moves the query away from the centroid.

Two shorter questions of the same chapter (Exercises 9.1 and 9.4) are answered by the body of this page. A "find pages like this one" search corresponds to $\alpha = 0$, $\beta = 1$, $\gamma = 0$, with $D_r$ holding the one chosen page: the page is the whole of the feedback and the typed query is dropped. As for why positive feedback is worth more than negative, the plane shows how little the nonrelevant centroid can tilt a query when it lies along the query itself. Why one nonrelevant document can serve better than several is Salton and Buckley's "definite point" for Ide dec-hi, and on Cranfield Ide dec-hi gained far more than Ide regular, which subtracts every judged nonrelevant document.

**Problem 4 (how strong positive feedback must be).** In the *rocket*–*nozzle* plane, with $\alpha = 1$ and $\gamma = 0.15$, find the values of $\beta$ for which one round of Rocchio's update ranks U1 above U2.

*Solution.* The revised query is $\vec{q}(\beta) = (1, 0) + \beta\,(0.40, 0.85) - 0.15\,(0.80, 0.05) = (0.88 + 0.40\,\beta,\; 0.85\,\beta - 0.0075)$. Its cosines with U1 and U2 are equal when it is perpendicular to the difference of their unit vectors. Those are $(0.1, 0.7)/0.7071 = (0.1414, 0.9899)$ and $(0.8, 0.3)/0.8544 = (0.9363, 0.3511)$, and their difference is $\vec{w} = (-0.7949, 0.6388)$. U1 ranks higher when $\vec{q}(\beta) \cdot \vec{w} > 0$:

$$-0.7949\,(0.88 + 0.40\,\beta) + 0.6388\,(0.85\,\beta - 0.0075) = 0.2250\,\beta - 0.7043 > 0,$$

that is, $\beta > 3.130$. At $\beta = 3.0$ the cosines are 0.8558 for U1 and 0.8646 for U2; at $\beta = 3.2$ they are 0.8625 and 0.8579. The default $\beta = 0.75$ is far below the threshold, which is why one round left U2 ahead. Ide dec-hi reorders the two with less positive weight than that: adding the two relevant vectors whole is $\beta = 2$ on their centroid, and what carries U1 past U2 is the subtraction of N2 at full strength, $(1, 0) + 2\,(0.40, 0.85) - (0.7, 0) = (1.1, 1.7)$.

**Problem 5 (query 180 by hand).** Using the counts in the table for query 180 ($N = 1{,}400$, $S = 3$): (a) compute the weight of *vari* after feedback; (b) the four unseen relevant documents stand at ranks 10, 19, 25 and 200 of the residual ranking before feedback and at ranks 1, 23, 29 and 119 after it; compute the residual average precision in each case; (c) explain from the weights why document 621 rises to rank 1.

*Solution.* (a) *Vari* has $\mathrm{df}_t = 144$ and $s = 2$. The relevant odds are $\frac{2.5}{1.5} = 1.667$. The nonrelevant odds are $\frac{144 - 2 + 0.5}{1{,}400 - 144 - 3 + 2 + 0.5} = \frac{142.5}{1{,}255.5} = 0.1135$. The weight is $\ln(1.667 / 0.1135) = \ln 14.684 = 2.687$, as in the table.

(b) Average precision averages the precision at the rank of each relevant document. Before feedback:

$$\frac{1}{4}\left(\frac{1}{10} + \frac{2}{19} + \frac{3}{25} + \frac{4}{200}\right) = \frac{0.1000 + 0.1053 + 0.1200 + 0.0200}{4} = 0.086.$$

After feedback:

$$\frac{1}{4}\left(\frac{1}{1} + \frac{2}{23} + \frac{3}{29} + \frac{4}{119}\right) = \frac{1.0000 + 0.0870 + 0.1034 + 0.0336}{4} = 0.306.$$

Nearly all of the gain is the first term: one relevant document at rank 1 contributes 0.25 on its own. Two of the other three documents moved down, from 19 to 23 and from 25 to 29.

(c) Document 621 contains two of the query's terms, *height* and *scale*. Before feedback its score is $3.679 + 3.266 = 6.945$. After feedback both weights have risen by about 2, and its score is $5.716 + 5.272 = 10.988$. Nine unseen documents stood above it before feedback. Seven of them matched through *how* or *doe*, each of which lost 1.948; the best of the seven now scores 9.382. The other two contain *altitud*, *atmospher* and *vari*, and rise from 8.395 to 10.414, still below 10.988. So 621 passes all nine. Two nonrelevant documents with the same two terms tie with it at 10.988, and the tie is broken by document number.

## Feedback learns from a small sample of the relevant documents

Every method on this page estimates something about the unseen relevant documents from the few the searcher judged. Rocchio's update replaces the centroid of all relevant documents with the centroid of the judged ones, and the RSJ weight replaces the true rate of a term in relevant documents with a smoothed count from three or six of them. What one round can add is what that sample contains and the query lacks. On query 180 the sample showed that *how* and *doe* are not what relevant abstracts share, and it offered *perigee* and *orbit*; on query 185 reweighting learned only that *panel* and *flutter* matter, which every relevant abstract already shows, and the unseen three stayed where they were. The sample also carries accidents, *chang* and *determin* among the offer-weight candidates, and its nonrelevant half moved many Cranfield rankings without raising their mean. Measured on the residual collection, one round raised Cranfield's residual MAP for every method tried, and within BM25 expansion added more than reweighting.

[[pseudo-relevance-feedback|Pseudo-Relevance Feedback]] takes the sample without a searcher, by assuming that the system's own top results are relevant, and measures on Cranfield which queries gain, which lose, and how a query drifts toward what its top documents happen to share. [[query-expansion|Query Expansion]] draws related terms from a thesaurus or from the collection's statistics, before any judgment, and compares that global approach with local expansion from the top documents. [[vector-space-model-limits|Strengths and Limits of the Vector Space Model]] shows the condition behind both: feedback can learn a missing word only from a relevant document already retrieved through other words.

## References

- Chang, Y. K., Cirillo, C., and Razon, I. (1971). Evaluation of feedback retrieval using modified freezing, residual collection, and test and control groups. In G. Salton (Ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, 355–370. Prentice-Hall. Cited from Salton and Buckley (1990).
- Efthimiadis, E. N. (1992). *Interactive Query Expansion and Relevance Feedback for Document Retrieval Systems*. PhD thesis, City University London. §7.4.
- Ide, E. (1971). New experiments in relevance feedback. In G. Salton (Ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, 337–354. Prentice-Hall. Cited from Salton and Buckley (1990).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §9.1 (pp. 178–189, including Exercises 9.1 and 9.3–9.6) and §11.3.4 (pp. 228–230). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Robertson, S. E. (1990). On term selection for query expansion. *Journal of Documentation*, 46(4), 359–364. Cited from Efthimiadis (1992).
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146. Cited from Salton and Buckley (1990).
- Robertson, S. E., and Spärck Jones, K. (1994). *Simple, proven approaches to text retrieval*. Technical Report UCAM-CL-TR-356, University of Cambridge Computer Laboratory.
- Rocchio, J. J. (1966). *Document Retrieval Systems: Optimization and Evaluation*. PhD thesis, Harvard University. Report ISR-10 to the National Science Foundation. Cited from Salton and Buckley (1990).
- Rocchio, J. J. (1971). Relevance feedback in information retrieval. In G. Salton (Ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, 313–323. Prentice-Hall. Cited from Salton and Buckley (1990).
- Salton, G., and Buckley, C. (1990). Improving retrieval performance by relevance feedback. *Journal of the American Society for Information Science*, 41(4), 288–297.
- Spink, A., Jansen, B. J., and Ozmultu, H. C. (2000). Use of query reformulation and relevance feedback by Excite users. *Internet Research: Electronic Networking Applications and Policy*, 10(4), 317–328. Cited from Manning, Raghavan and Schütze (2008).
