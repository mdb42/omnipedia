---
title: Bayesian Inference Networks
summary: Retrieval as probabilistic inference in a layered network of documents, terms, query concepts and the information need, after Turtle and Croft. Why observing one document at a time makes ranking a single pass; INQUERY's term belief from its TREC-2 to its TREC-8 form, BM25's term-frequency curve rescaled above a default belief of 0.4; the query operators derived from link matrices and their relation to the p-norm; Cranfield query 185 propagated by hand in two formulations; where the beliefs fall short of probabilities; and the model's descendants in Indri. Worked problems compute a belief, a nested query and the range of a conjunction.
tags: information retrieval, probabilistic models, Bayesian networks, INQUERY
parent: probabilistic-retrieval
---

A Bayesian inference network (Turtle and Croft, 1990) ranks each document by the belief that it satisfies the information need, computed in one pass, one document at a time. Its operators follow from link matrices: `#and` multiplies beliefs and `#or` takes one minus the product of their complements, both assuming independence; the weighted average `#wsum` does not. INQUERY's TREC-8 belief is 0.4 plus 0.6 times a BM25-shaped term frequency times a normalized IDF, so an absent term keeps 0.4 and `#and` is soft. On Cranfield query 185 an `#and` formulation raised average precision from 0.806 to 0.834; over 225 queries a `#sum` reached a mean average precision of 0.311 against BM25's 0.307, a difference not established ($p = 0.12$). Limits: heuristic beliefs rather than estimated probabilities, and one small collection.

Cranfield query 185 asks for *experimental studies on panel flutter*. [[okapi-bm25|Okapi BM25]] ranks abstract 390 fourth, a theoretical paper titled *some panel-flutter studies using piston theory*. It uses three of the four query words in a short text, and nothing in BM25's input says that the searcher requires *experimental* work. The [[binary-independence-model|Binary Independence Model]] and BM25 both read a query as a flat list of terms that contribute independently. A searcher's need often has more shape than that: one word is required, two words are alternatives, a phrase counts for more than its words apart, and one concept matters more than another. A model that ranks by probability has no place to put that shape unless the query itself becomes part of the model.

A **Bayesian inference network**, introduced to retrieval by Howard Turtle and W. Bruce Croft (1990), makes the query part of the model. Documents, index terms, query concepts and the information need become nodes of a directed graph, and ranking becomes inference: for each document, compute the belief that observing it satisfies the need. The query's operators decide how the beliefs of its terms combine, so a required word and an optional one can be told apart. The model was the basis of the INQUERY search engine (Callan, Croft and Harding, 1992) and of WIN, the natural-language search of the commercial Westlaw service (Croft, Metzler and Strohman, 2010, pp. 293–294, citing Pritchard-Schoch, 1993). INQUERY "was used in a number of government and commercial applications" (Strohman, Metzler, Turtle and Croft, 2005, §1), and its query language survives in the Indri search engine.

This page assumes conditional probability and independence as [[probability-for-information-retrieval|Probability for Information Retrieval]] sets them out, and the term weights of the [[binary-independence-model|Binary Independence Model]] and [[okapi-bm25|Okapi BM25]]. It is the home of the inference network model, of the operators derived from link matrices and of INQUERY's term belief function. It follows Turtle and Croft (1990, §§3–4), the INQUERY papers of Callan, Croft and Broglio (1995, §§2.4, 3.2) and Allan, Callan, Feng and Malin (2000, §1.1), and Croft, Metzler and Strohman (2010, §7.4). The Cranfield numbers come from `tools/experiments/cranfield/infnet_example.py`.

## Bayesian networks, and why the retrieval network ranks in one pass

A **Bayesian network** is a directed acyclic graph whose nodes are random variables and whose edges express direct dependence. Each node carries a conditional probability distribution given its parents, and the joint distribution of all the variables factorizes into these local distributions. That lets a complicated distribution be stored compactly and lets the probability of one variable be computed from evidence about others. In general that computation is expensive: Cooper (1990) shows that exact probabilistic inference in such networks is NP-hard.

The retrieval network avoids the general problem by what it asks. Turtle and Croft (1990, §3.3) note that one could look for the subset of documents that together best satisfy the need, but that "a general solution to this best-subset problem is intractable". They consider documents one at a time instead, because that "is computationally simpler" and because it allows comparison with earlier models that rank by the [[probability-ranking-principle|Probability Ranking Principle]], which also judges each document in isolation. With one document observed, every other node's belief is a closed-form function of its parents' beliefs, and the graph is layered from documents up to the information need. Ranking a document is then a single pass up the network.

## The document network and the query network

The retrieval network of Turtle and Croft (1990, §3) has two parts, joined where the concepts of the queries meet the concepts of the index. Every node takes the value true or false.

The **document network** is built once for a collection and does not change while queries are processed (§3.1).

- A **document node** $d_j$ stands for the event that document $j$ is observed. Its prior probability is generally one over the size of the collection (§3.1).
- A **text node** stands for the event that one text form of the document is observed, such as its abstract or its full text. With one text per document, as on this page, the text node is true exactly when its document is, and it can be left out (§4.4).
- A **representation node** $r_k$ stands for a concept of the index, such as a word, a phrase or a manually assigned term, being present. Its dependence on the documents carries the indexing weights: the term's frequency in each document and its inverse document frequency (§3.1).

The probability that concept $r_k$ is present when document $d_j$ is observed is the term's **belief** in that document.

The **query network** is built for each information need (§3.2).

- A **query concept node** combines representation nodes, for instance a word and a manually assigned term with the same meaning.
- A **query node** stands for one formulation of the need being satisfied, with a link matrix that depends on the kind of query: Boolean, weighted or probabilistic.
- One **information need node** $I$ combines the formulations.

To rank, the document node of each document in turn is set to true and all others to false, the beliefs are propagated up to compute $P(I \mid d_j)$, and the documents are sorted by that belief (§3.3). Each representation node then depends only on the observed document, so propagation reduces to evaluating the query's operators on the term beliefs.

## Term beliefs

A term's belief in a document is estimated from term statistics, in the manner of [[tf-idf|TF-IDF Weighting]]. INQUERY's estimates have the general form

$$\mathrm{bel}(r_k \mid d_j) = \alpha + (1 - \alpha) \cdot \mathit{ntf}_{k,j} \cdot \mathit{nidf}_k,$$

with a **default belief** $\alpha = 0.4$. Here $\mathit{ntf}$ is a normalized term frequency between 0 and 1, and $\mathit{nidf}$ is the inverse document frequency scaled to lie between 0 and 1.

The default belief means that a term absent from a document still has belief 0.4, not 0. One reading of the choice, this page's and not a source's, is that a missing word is weak evidence that a concept is missing, because a document can express a concept in other words. Its effect on ranking is mechanical: a product of beliefs is lowered, not zeroed, by one missing term, so a conjunction can be partly satisfied. The soft-AND example and query 185 measure how much.

### From the TREC-2 formula to the TREC-8 formula

The normalizations changed between versions of INQUERY. In the version Callan, Croft and Broglio (1995, §2.4, Equation 1) describe for TREC-2, the term-frequency part was $\log(\mathit{tf} + 0.5) / \log(\mathit{max\_tf} + 1)$, scaled by the frequency of the most frequent term in the document and mixed with a default term frequency of 0.4. The default belief was also 0.4, and both defaults could be set by the user.

Scaling by the most frequent term favored long documents (§3.2). A term that occurs 3 times where the most frequent term occurs 6 gets $\log 3.5 / \log 7 = 0.644$. A term that occurs 30 times where the most frequent occurs 60, the same proportion in a longer document, gets $\log 30.5 / \log 61 = 0.831$. The authors judged a slight bias toward long documents reasonable, so that one occurrence in a short document does not sway the system, but "this bias proved too strong for a collection in which document lengths varied greatly". Their remedy lowered the default term frequency for documents whose most frequent term occurs more than 200 times, by the factor $200 / \mathit{max\_tf}$. They call the penalty "effective, if not pleasing theoretically" (§3.2).

By TREC-8, INQUERY (version 3.2) used a different formula, which Allan, Callan, Feng and Malin (2000, §1.1) give as

$$\mathit{ntf}_{t,d} = \frac{\mathit{tf}_{t,d}}{\mathit{tf}_{t,d} + 0.5 + 1.5\, \frac{L_d}{L_{\mathrm{avg}}}}, \qquad \mathit{nidf}_t = \frac{\log \frac{N + 0.5}{\mathrm{df}_t}}{\log (N + 1)},$$

where $L_d$ is the length of document $d$ in words, $L_{\mathrm{avg}}$ the average length, $N$ the number of documents and $\mathrm{df}_t$ the number that contain $t$. The sources read here record the two formulas and do not say why the second replaced the first. The second normalizes by the document's length against the average, not by its most frequent term.

Both parts of the TREC-8 formula can be read in terms of BM25; the readings are this page's arithmetic.

- $\mathit{ntf}$ is the saturating curve $\mathit{tf}/(\mathit{tf} + K)$ of [[okapi-bm25|Okapi BM25]], with $K = 0.5 + 1.5\, L_d / L_{\mathrm{avg}}$. BM25 writes $K = k_1 (1 - b + b\, L_d / L_{\mathrm{avg}})$. Matching the two, $k_1 (1 - b) = 0.5$ and $k_1 b = 1.5$, so $k_1 = 2$ and $b = 0.75$. INQUERY's $\mathit{ntf}$ is BM25's term-frequency factor $\mathit{tf}\,(k_1 + 1)/(\mathit{tf} + K)$ at those values, divided by $k_1 + 1 = 3$, the value that factor approaches as tf grows. $K$ is 2 for a document of average length and more for a longer one.
- $\mathit{nidf}$ is the IDF $\log((N + 0.5)/\mathrm{df}_t)$ divided by $\log(N + 1)$. That divisor is slightly more than the largest IDF any term can have, $\log(N + 0.5)$ for a term in a single document, so $\mathit{nidf}$ stays below 1.

Every belief therefore lies between 0.4 and $0.4 + 0.6\, \mathit{nidf}_t$: a common term can never contribute a high belief, however often it occurs. Turtle and Croft (1990, §3.4) found the same structure from the network's side. They show that a weighted-sum link matrix at a representation node yields "a form of tf.idf weight", and that its IDF component "acts to set the maximum belief achievable at a node". The TREC-8 belief is a TF-IDF weight placed into a probability-like band above the default.

**Example (the ceiling on a belief).** On query 185, *panel* has $\mathit{nidf} = 0.475$, so its belief cannot exceed about 0.685 in any abstract, however often the word occurs: $0.4 + 0.6 \times 0.4745 = 0.6847$, with $\mathit{nidf}$ to four decimals, approached as $\mathit{ntf}$ nears 1. Abstract 856, with 16 occurrences, reaches 0.642, as the calculation in the query 185 section shows. For *experiment* the ceiling is only 0.518. Every belief on this query is squeezed into a narrow band above 0.4.

## Query operators from link matrices

The query network combines term beliefs with operators. Each is a canonical form of conditional probability, which avoids storing a table that grows exponentially with the number of parents (Turtle and Croft, 1990, §3.4). For parent beliefs $p_1, \dots, p_n$, the main INQUERY operators are these:

| Operator | Belief | Meaning |
|---|---|---|
| `#and` | $\prod_i p_i$ | all concepts present, treated as independent |
| `#or` | $1 - \prod_i (1 - p_i)$ | at least one concept present |
| `#not` | $1 - p$ | concept absent |
| `#sum` | $\frac{1}{n} \sum_i p_i$ | average evidence |
| `#wsum` | $\sum_i w_i p_i \,/\, \sum_i w_i$ | weighted average |
| `#max` | $\max_i p_i$ | strongest single concept |

The operators `#and`, `#or` and `#not` reduce to Boolean logic when beliefs are restricted to 0 and 1: Turtle and Croft (1990, §3.4) note that the parent values 0 and 1 then force the result to 0 or 1, and they show a network that simulates a conventional Boolean system exactly (§4.3). With graded beliefs the same operators give graded scores, which the authors call "a natural interpretation for Boolean retrieval with weighted indexing" (§3.4). `#sum` and `#wsum` are weighted sums of term weights, the form of score the [[vector-space-model|vector space model]] computes; that resemblance is this page's observation. The authors state that the model "generalizes both the probabilistic and Boolean models" (§4), and they give a network that corresponds to the Binary Independence Model (§4.1). The generality has limits that later work found: Croft (2000, §6.2, pp. 21–22) reports that Greiff, Croft and Turtle (1997) modeled a well-known vector space ranking algorithm in the framework, with "comparable or better effectiveness", and that the effort showed "the difficulty of modeling even relatively simple retrieval algorithms that are not based on a probabilistic approach".

One network can also hold several formulations of the same need. Turtle and Croft (1990, §3.2) argue that "several query specifications taken together may be a better representation than any of the individual queries", and Callan, Croft and Broglio (1995, §1) name the combination of query versions, such as natural-language and Boolean, as one of the primary motivations for the approach. Croft (2000, §3) reports that Turtle and Croft (1991) combined word-based and Boolean queries and improved effectiveness, and that Belkin and colleagues (1993) found the gain depends on the formulations: a weaker one had to carry a lower weight, and a bad one could reduce effectiveness when combined with better ones.

**Example (`#and` is not Boolean AND).** A common misreading takes INQUERY's `#and` for the Boolean AND under another name. Because of the default belief it is not. A document missing one term still has belief 0.4 for it, so the product is lowered, not zeroed, and the document is ranked rather than excluded. "Example (a soft AND)" computes a case.

### Deriving the operators from link matrices

The formulas in the operator table follow from one procedure: write down how likely the query node is to be true for every combination of its parents' states, then average over those combinations, weighting each by its probability. Turtle and Croft (1990, §3.4) call the table of conditional probabilities a **link matrix**, and Croft, Metzler and Strohman (2010, §7.4.1, pp. 271–272) derive `#and` the same way.

**The formal version.** Take a query node $q$ with two parents $a$ and $b$, believed present with probabilities $p_a = 0.55$ and $p_b = 0.48$, and treat the parents as independent. Each of the four combinations of parent states has a probability, and the link matrix says how likely $q$ is to be true in each:

| $a$ | $b$ | Probability of this state | $P(q \mid a, b)$ for `#and` | $P(q \mid a, b)$ for `#or` |
|---|---|---|---|---|
| false | false | $0.45 \times 0.52 = 0.234$ | 0 | 0 |
| false | true | $0.45 \times 0.48 = 0.216$ | 0 | 1 |
| true | false | $0.55 \times 0.52 = 0.286$ | 0 | 1 |
| true | true | $0.55 \times 0.48 = 0.264$ | 1 | 1 |

The belief in $q$ is the sum over states of the state's probability times $P(q \mid a, b)$.

- For `#and` only the last row counts, giving $0.264 = p_a p_b$.
- For `#or` every row but the first counts, giving $0.216 + 0.286 + 0.264 = 0.766 = 1 - (1 - p_a)(1 - p_b)$.

**The weighted sum.** In a weighted-sum matrix, $q$'s probability in each state is the share of the total parent weight held by the parents that are true. (Turtle and Croft's general form also multiplies by a weight on the child, at most 1. INQUERY's `#wsum` keeps such a factor, the most the operator can yield, "normally 1.0" (Callan, Croft and Broglio, 1995, §2.4, Equation 2); this page takes it as 1.) With weight 2 on $a$ and 1 on $b$:

| $a$ | $b$ | Probability of this state | $P(q \mid a, b)$ for `#wsum` | Product |
|---|---|---|---|---|
| false | false | 0.234 | $0/3 = 0$ | 0 |
| false | true | 0.216 | $1/3$ | 0.072 |
| true | false | 0.286 | $2/3$ | 0.191 |
| true | true | 0.264 | $3/3 = 1$ | 0.264 |

The belief is $0.072 + 0.191 + 0.264 = 0.527$, and the closed form gives the same: $(2 \times 0.55 + 1 \times 0.48)/3 = 0.527$.

**Any number of parents.** With $n$ parents the table has $2^n$ rows, and the belief is $\sum_{s} P(s)\, P(q \mid s)$ over all states $s$ of the parents, where $P(s)$ is the product of $p_i$ for the parents true in $s$ and $1 - p_i$ for those false. For the canonical matrices the sum collapses to the closed forms of the operator table, so the network never has to store or sum the table.

- `#and`: $P(q \mid s) = 1$ only in the state where every parent is true, and that state has probability $\prod_i p_i$. Every other row contributes 0.
- `#or`: $P(q \mid s) = 1$ in every state but the one where every parent is false, which has probability $\prod_i (1 - p_i)$. The state probabilities sum to 1, so the rest sum to $1 - \prod_i (1 - p_i)$.
- `#not`: one parent, with $P(q \mid \text{true}) = 0$ and $P(q \mid \text{false}) = 1$, giving $1 - p$.
- `#wsum`: $P(q \mid s) = \sum_{i \text{ true in } s} w_i \big/ \sum_i w_i$. Exchange the order of the two sums: parent $i$ contributes $w_i / \sum_j w_j$ in exactly the states where it is true, and the total probability of those states is $p_i$. So the belief is $\sum_i w_i\, p_i \big/ \sum_i w_i$. `#sum` is the case of equal weights.

The `#and` and `#or` collapses use the independence of the parents, through the product form of $P(s)$. That is an assumption, the same kind the Binary Independence Model makes. The weighted sum does not need it: its derivation used only that the states in which parent $i$ is true have total probability $p_i$, which holds whatever the dependence. The script `infnet_example.py` checks all four closed forms against the full sum over $2^n$ states for $n$ up to 6.

### The operators compared on one invented document

The operators behave differently on the same evidence. Take a document with beliefs, chosen for illustration, of 0.62 for *heat*, 0.55 for *transfer* and 0.48 for *flux*, and the query structure *heat* and (*transfer* or *flux*):

| Query | Belief |
|---|---|
| `#or(transfer flux)` | $1 - (1 - 0.55)(1 - 0.48) = 0.766$ |
| `#and(heat #or(transfer flux))` | $0.62 \times 0.766 = 0.475$ |
| `#sum(heat #or(transfer flux))` | $(0.62 + 0.766)/2 = 0.693$ |
| `#wsum(2 heat 1 #or(transfer flux))` | $(2 \times 0.62 + 0.766)/3 = 0.669$ |
| `#max(heat #or(transfer flux))` | 0.766 |

**Example (a soft AND).** A second document contains *heat* with belief 0.62 but neither *transfer* nor *flux*. A Boolean AND would exclude it, and `#and(heat #or(transfer flux))` does not. Both missing terms get the default belief 0.4, so `#or` gives $1 - 0.6 \times 0.6 = 0.64$, and `#and` gives $0.62 \times 0.64 = 0.397$. The document ranks below the first, which matched more of the query, at 0.475, but it is not excluded.

### Softer Boolean operators and the p-norm

Turtle and Croft (1990, §4.3) also proposed relaxing the Boolean link matrices themselves, so that the number of true parents shapes the belief, and they tied the result to the p-norm model of Salton, Fox and Wu, whose home is [[boolean-search-in-practice|Boolean Search in Practice]]. For a node with $n$ parents and a parameter $c$ with $n \le c \le \infty$, they let `and` be true with probability 1 when all $n$ parents are true, $1 - (n - k)/c$ when $k$ of them are (for $0 < k < n$), and 0 when none is; `or` is true with probability 1 when all are true, $k/c$ when $k$ are, and 0 when none is. At $c = \infty$ both are the strict Boolean operators. At $c = n$, Turtle and Croft note, "the distinction between and and or has disappeared and the link matrices for both operators are the same": both give $k/n$, the share of parents that are true. That is the equal-weight weighted-sum matrix, so both operators become `#sum` (this page's arithmetic, from the weighted-sum derivation in "Deriving the operators from link matrices"). The authors state that the two families are "equivalent when $c = n$ and $p = 1$ and when $c = p = \infty$" (§4.3, p. 18). Both describe a range from averaging the evidence to strict logic, with a parameter that sets where a query sits.

## Query 185 propagated through the network

Query 185, *experimental studies on panel flutter*, has four terms after stemming and stop-word removal, and it can be written in two natural formulations:

- $q_1$ = `#sum(experiment studi panel flutter)`, the natural-language form, which averages the evidence;
- $q_2$ = `#and(experiment panel flutter)`, a structured form for a searcher who requires experiments and drops the vague *studies*;
- $I$ = `#sum(q1 q2)`, the information need, combining both formulations as Turtle and Croft (1990, §3.2) propose.

The numbers below are computed by `tools/experiments/cranfield/infnet_example.py` over the 1,400 Cranfield abstracts, with the TREC-8 belief formula. Each abstract's title and text are tokenized, stop words removed and the rest stemmed with NLTK's Porter stemmer (version 3.10.4, original algorithm). Lengths are in tokens after stopping ($L_{\mathrm{avg}} = 111.65$), logarithms are natural, and values are rounded to three decimals. The normalized IDFs are 0.196 for *experiment*, 0.243 for *studi*, 0.475 for *panel* and 0.444 for *flutter*.

**One belief by hand.** Abstract 856 has 172 tokens and contains *panel* 16 times. Then:

- $\mathit{ntf} = 16 / (16 + 0.5 + 1.5 \times 172/111.65) = 16 / 18.811 = 0.851$;
- $\mathit{nidf} = \ln(1400.5/45) / \ln 1401 = 3.438 / 7.245 = 0.475$;
- the belief is $0.4 + 0.6 \times 0.851 \times 0.475 = 0.642$.

{{figure: network-query-185.svg | The inference network for Cranfield query 185 with abstract 856 observed. The document node sets the four representation nodes to their beliefs, computed from term frequency, length and IDF. Notice how the two formulations treat the same four beliefs: query node q1 averages all four (0.554), q2 multiplies the beliefs of experiment, panel and flutter (0.184), and the information need node averages the two formulations (0.369).}}

Propagation for abstract 856 is three operator evaluations. $q_1 = (0.469 + 0.494 + 0.642 + 0.612)/4 = 0.554$. $q_2 = 0.469 \times 0.642 \times 0.612 = 0.184$. $I = (0.554 + 0.184)/2 = 0.369$.

**Example (abstract 390 under the structured query).** Abstract 390, the theoretical paper, contains *studi* twice but never *experiment*. Under the natural-language $q_1$ it ranks fifth among the 542 abstracts that contain a query term. Under $q_2$, which drops *studi* and multiplies, it falls to eleventh. The same network, evaluated with each abstract observed in turn, gives these beliefs:

| Abstract | Judged | tf (experiment, studi, panel, flutter) | Beliefs | $q_1$ | $q_2$ | $I$ |
|---|---|---|---|---|---|---|
| 856 | relevant | 4, 5, 16, 11 | 0.469, 0.494, 0.642, 0.612 | 0.554 | 0.184 | 0.369 |
| 390 | not relevant | 0, 2, 5, 5 | 0.400, 0.479, 0.612, 0.599 | 0.522 | 0.147 | 0.335 |
| 1008 | relevant | 1, 0, 6, 4 | 0.452, 0.400, 0.635, 0.602 | 0.522 | 0.173 | 0.347 |
| 864 | not relevant | 0, 0, 5, 3 | 0.400, 0.400, 0.638, 0.601 | 0.510 | 0.154 | 0.332 |
| 859 | relevant | 0, 0, 16, 9 | 0.400, 0.400, 0.638, 0.598 | 0.509 | 0.153 | 0.331 |

Under the natural-language $q_1$, abstract 390 ranks fifth, immediately above relevant abstract 1008. It lacks *experiment*, but its *studi* belief makes up for that in the average. Under $q_2$ the missing *experiment* leaves 390 at the default belief 0.4, against 0.452 for the single mention in 1008, and nothing in a product makes up for that. So 390 falls to eleventh and 1008 rises to fifth. Combining the formulations puts 390 seventh. Across all 542 abstracts that contain a query term, the nine relevant abstracts land at these ranks:

| Formulation | Ranks of the 9 relevant abstracts | Average precision |
|---|---|---|
| $q_1$ = `#sum(experiment studi panel flutter)` | 1, 2, 3, 4, 6, 9, 12, 14, 15 | 0.806 |
| $q_2$ = `#and(experiment panel flutter)` | 1, 2, 3, 4, 5, 8, 12, 14, 15 | 0.834 |
| $I$ = `#sum(q1 q2)` | 1, 2, 3, 4, 5, 9, 12, 14, 15 | 0.825 |

On this query the structured formulation helps, and the combination lands between its two parts. BM25 ($k_1 = 1.2$, $b = 0.75$) reached 0.784 on the same 542 abstracts, as [[okapi-bm25|Okapi BM25]] computes.

The beliefs are compressed. Every belief in the table lies between 0.4 and 0.65, because the default belief sets the floor and the normalized IDF the ceiling. The ranking is decided by small differences above 0.4, and the operators decide how those differences combine:

- an average lets a strong term make up for a missing one;
- a product lets a missing term, held at 0.4, pull the whole score down.

The belief formula also works as a plain ranking function. Over all 225 Cranfield queries, each turned into a `#sum` of its terms (a repeated query term counted each time, as BM25 counts it), it reaches a [[mean-average-precision|mean average precision]] of 0.311, against 0.307 for BM25 with $k_1 = 1.2$ and $b = 0.75$. It is better on 136 queries and worse on 69. A paired randomization test gives $p = 0.12$, so on this collection the difference is not established in either direction; [[comparing-ranking-models|Comparing Ranking Models]] runs the same kind of test for the classical models.

## What the model combines well and where it falls short

The inference network was designed to combine evidence. Callan, Croft and Broglio (1995, §1) list what INQUERY combined: different text representations, "such as words, phrases, paragraphs, or manually assigned keywords", and different versions of the query, "such as natural language and Boolean". They add that, as a consequence of representing structure in the query network, "complex Boolean queries can be evaluated as easily as natural language queries to produce ranked output". In their TREC-2 work, TIPSTER topics were turned automatically into structured queries that weighted terms by the topic field they came from (§3.1), and the INQUERY group's TREC-8 runs formed each query as a `#wsum` with weight 1.0 for terms from a topic's title and description and 0.3 for terms from its narrative (Allan, Callan, Feng and Malin, 2000, §1.3). A searcher, or a program that writes queries, can state that one source of evidence is trusted more than another and still receive a ranking.

Its limits come from the same design.

- **Independence.** The basic model assumes no dependence between documents, texts, representation concepts, query concepts or queries, and Turtle and Croft (1990, §5.2) say that "it is widely recognized that the assumptions are unrealistic". They propose adding dependencies between representation concepts, for example from dependence trees or a thesaurus, while keeping the graph acyclic (§5.2). In INQUERY's operators the independence appears in the product forms of `#and` and `#or`, whose derivation from link matrices uses the independence of the parents. So the operators model the structure of the query, not the dependence between its terms.
- **Beliefs that are not probabilities.** Croft (2000, §6.2, p. 22) writes that the outputs "do not correspond well to real probabilities", because of the heuristic estimation formulas (such as TF-IDF), the lack of knowledge of prior probabilities, and the lack of training data. The default belief of 0.4 and the constants 0.5 and 1.5 are settings of the formula, not estimates from data, and the TREC-2 length penalty was a correction its authors did not find theoretically pleasing.
- **Structure written, not learned.** The network's shape comes from the query language. Croft (2000, §6.2, p. 22) reports that one approach to changing the structure to accommodate learning "was difficult to implement in the INQUERY system", and that relevance feedback could improve rankings without making the scores closer to probabilities.

## Descendants: Indri, term dependence and collection ranking

The query language and the idea of combining evidence outlived INQUERY's belief formula. Metzler and Croft (2004) combined the inference network with [[language-models-for-retrieval|language models for retrieval]], so that structured queries like INQUERY's are evaluated "using language modeling estimates within the network, rather than tf.idf estimates" (Strohman, Metzler, Turtle and Croft, 2005, §2). Croft, Metzler and Strohman (2010, p. 294) record that this extension was implemented as the **Indri** search engine. In it, a representation node's belief is a smoothed estimate, $(f_{r,D} + \mu P(r \mid C)) / (|D| + \mu)$, where $f_{r,D}$ counts the feature in document $D$, $P(r \mid C)$ is its probability in the collection and $\mu$ is the smoothing parameter (§7.4.1, p. 271).

Indri keeps "the most popular operators from Inquery" and adds operators for document structure (Strohman, Metzler, Turtle and Croft, 2005, §3). Its `#combine` is "similar in usage" to INQUERY's `#sum` but "mathematically" "corresponds to the #and operator from Inquery" (§3.1), and with single words as evidence a weighted `#and` "gives the same ranking as query likelihood" (Croft, Metzler and Strohman, 2010, §7.4.1, p. 273). This page notes a parallel: in Indri the conjunction is still a product, and it is still soft, because the smoothed estimate of a word absent from a document is $\mu P(r \mid C)/(|D| + \mu)$, above zero; without smoothing a parent probability could be "zero" (Croft, Metzler and Strohman, 2010, §7.4.1, p. 272). In that sense smoothing does the work the default belief did in INQUERY.

Indri's ordered- and unordered-window operators (Strohman, Metzler, Turtle and Croft, 2005, Table 1) express proximity, the same kinds of evidence, "single terms, ordered phrases, and unordered phrases", that the Markov random field model of Metzler and Croft (2005, abstract) uses to model term dependence; [[term-dependence-models|Term Dependence Models]] treats that model. Ranking functions whose combination of evidence is learned from judged examples are the subject of [[learning-to-rank|Learning to Rank]]. The network has also been applied to whole collections in place of documents: the CORI method, which [[federated-search|Federated Search]] describes, ranks the engines to send a query to with the same network, a collection taking the place of a document.

The inference network is not the only Bayesian-network model of retrieval. Ribeiro-Neto and Muntz (1996) introduce a belief network model "derived from probabilistic considerations over a clearly defined sample space", which, by their account, subsumes the classical models and generalizes the inference network model of Turtle and Croft. The two are distinct models, although their names are sometimes used interchangeably.

## Terms used on this page

- **Belief**: the probability the network assigns to a node being true; for a representation node, the term's belief in the observed document.
- **Default belief**: the belief a term keeps in a document that lacks it, 0.4 in INQUERY.
- **Document network**: the part of the network built once for a collection, from document nodes through text nodes to representation nodes.
- **Information need node**: the single node whose belief, given one observed document, ranks that document.
- **Link matrix**: the table giving a node's probability of being true for every combination of its parents' states.
- **$\mathit{ntf}$, $\mathit{nidf}$**: INQUERY's normalized term frequency and normalized inverse document frequency, each between 0 and 1.
- **Query network**: the part built for each information need, from query concept nodes through query nodes to the information need node.
- **Representation node**: a node for one concept of the index, such as a word or phrase, being present.

## Worked problems

The problems use query 185 and the operators; `infnet_example.py` recomputes every number in them.

**Problem 1.** Abstract 856 has 172 tokens and contains *flutter* 11 times. *Flutter* occurs in 56 of the 1,400 abstracts, and the average length is 111.65 tokens. Compute the belief of *flutter* in abstract 856.

The length term is $1.5 \times 172 / 111.65 = 2.3108$, so

$$\mathit{ntf} = \frac{11}{11 + 0.5 + 2.3108} = \frac{11}{13.8108} = 0.7965, \qquad \mathit{nidf} = \frac{\ln (1400.5 / 56)}{\ln 1401} = \frac{3.2192}{7.2449} = 0.4443.$$

The belief is $0.4 + 0.6 \times 0.7965 \times 0.4443 = 0.612$, the value in the table for abstract 856. Its ceiling, reached as $\mathit{ntf} \to 1$, is $0.4 + 0.6 \times 0.4443 = 0.667$.

**Problem 2.** Evaluate the query `#wsum(3 #and(panel flutter) 1 #or(experiment studi))` for abstract 856 (beliefs 0.469, 0.494, 0.642, 0.612 for *experiment*, *studi*, *panel*, *flutter*) and for abstract 390 (0.400, 0.479, 0.612, 0.599), and say which ranks higher.

Evaluate from the inside out. For abstract 856:

- `#and(panel flutter)` $= 0.642 \times 0.612 = 0.393$;
- `#or(experiment studi)` $= 1 - (1 - 0.469)(1 - 0.494) = 1 - 0.531 \times 0.506 = 0.731$;
- `#wsum` $= (3 \times 0.393 + 1 \times 0.731)/4 = 0.478$.

For abstract 390:

- `#and(panel flutter)` $= 0.612 \times 0.599 = 0.367$;
- `#or(experiment studi)` $= 1 - 0.600 \times 0.521 = 0.687$;
- `#wsum` $= (3 \times 0.367 + 0.687)/4 = 0.447$.

Abstract 856 ranks higher, 0.478 against 0.447. (The script, working from unrounded beliefs, gives 0.4777 and 0.4467.) Abstract 390 lacks *experiment*, yet the `#or` still gives it 0.687, because *studi* is present and the absent term keeps its default belief of 0.4. An alternative inside `#or` is satisfied by either word.

**Problem 3.** Find the least and the greatest value that $q_2$ = `#and(experiment panel flutter)` can take on any Cranfield abstract.

Each belief lies between the default 0.4, for an absent term, and its ceiling $0.4 + 0.6\,\mathit{nidf}_t$. The ceilings are 0.5175 for *experiment*, 0.6847 for *panel* and 0.6666 for *flutter*. A product of positive factors is least when each factor is least and greatest when each is greatest, so

$$0.4^3 = 0.064 \;\le\; q_2 \;<\; 0.5175 \times 0.6847 \times 0.6666 = 0.236.$$

An abstract with none of the three terms scores exactly 0.064, not 0, and so is ranked, last and tied with all the others of its kind. The upper bound is never reached, since $\mathit{ntf} < 1$. The highest value on any abstract is 0.184, for abstract 856. All the discrimination of this query happens between 0.064 and 0.184.

**Problem 4.** Show that the operators satisfy De Morgan's law: `#or(a b)` equals `#not(#and(#not(a) #not(b)))` for all beliefs.

Let the beliefs be $p_a$ and $p_b$. Then `#not(a)` is $1 - p_a$ and `#not(b)` is $1 - p_b$. Their `#and` is the product $(1 - p_a)(1 - p_b)$. The outer `#not` gives $1 - (1 - p_a)(1 - p_b)$, which is the formula for `#or(a b)`. The same steps with $n$ parents give $1 - \prod_i (1 - p_i)$. So the soft operators keep this law of Boolean logic exactly, at every belief and not only at 0 and 1. For the document of the soft-AND example, with both terms absent, both sides are $1 - 0.6 \times 0.6 = 0.64$.

## A query's structure decides how weak evidence combines

On a collection, almost every belief an inference network computes sits in a narrow band above the default, so the ranking turns on how the query's operators combine small differences. An average lets a strong term make up for a weak one; a product lets one weak term pull the whole score down; and the default belief decides how far down, which is what keeps a conjunction from becoming a filter. On query 185, requiring *experiment* with `#and` sent abstract 390 from fifth to eleventh and raised average precision from 0.806 to 0.834, while the default belief kept the abstract in the ranking. The same choice runs from Turtle and Croft's relaxed link matrices and the p-norm, which span averaging to strict logic, to Indri, where smoothing keeps the product soft. What the operators do not model is dependence between terms: their products assume it away.

[[language-models-for-retrieval|Language Models for Retrieval]] ranks by a different probability, that of the document's word distribution generating the query, and supplies the estimates Indri uses at the representation nodes. [[term-dependence-models|Term Dependence Models]] adds the proximity evidence the operators leave out. [[boolean-search-in-practice|Boolean Search in Practice]] develops the p-norm model, and [[federated-search|Federated Search]] the CORI network for choosing collections.

## References

- Allan, J., Callan, J., Feng, F.-F., and Malin, D. (2000). INQUERY and TREC-8. In *Proceedings of the Eighth Text REtrieval Conference (TREC-8)*, NIST Special Publication 500-246, 637–643. Sections follow the copy on the TREC site (trec.nist.gov).
- Belkin, N. J., Cool, C., Croft, W. B., and Callan, J. P. (1993). The effect of multiple query representations on information retrieval system performance. In *Proceedings of SIGIR 1993*, 339–346. Cited from Croft (2000).
- Callan, J. P., Croft, W. B., and Broglio, J. (1995). TREC and TIPSTER experiments with INQUERY. *Information Processing and Management*, 31(3), 327–343. Authors' preprint (8 July 1994); sections follow it.
- Callan, J. P., Croft, W. B., and Harding, S. M. (1992). The INQUERY retrieval system. In *Proceedings of the Third International Conference on Database and Expert Systems Applications (DEXA)*, 78–83. Cited from Croft, Metzler and Strohman (2010).
- Cooper, G. F. (1990). The computational complexity of probabilistic inference using Bayesian belief networks. *Artificial Intelligence*, 42(2–3), 393–405. Abstract only.
- Croft, W. B. (2000). Combining approaches to information retrieval. In W. B. Croft (Ed.), *Advances in Information Retrieval: Recent Research from the Center for Intelligent Information Retrieval*, 1–36. Kluwer. Author's copy from the CIIR publications site; sections and pages follow it.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, section 7.4 and its References and Further Reading. Addison-Wesley. Pages follow the PDF the authors distribute.
- Greiff, W., Croft, W. B., and Turtle, H. (1997). Computationally tractable probabilistic modeling of Boolean operators. In *Proceedings of SIGIR 1997*, 119–128. Cited from Croft (2000).
- Metzler, D., and Croft, W. B. (2004). Combining the language model and inference network approaches to retrieval. *Information Processing and Management*, 40(5), 735–750. Cited from Croft, Metzler and Strohman (2010) and Strohman, Metzler, Turtle and Croft (2005).
- Metzler, D., and Croft, W. B. (2005). A Markov random field model for term dependencies. In *Proceedings of SIGIR 2005*, 472–479. Abstract only.
- Pritchard-Schoch, T. (1993). WIN—WESTLAW goes natural. *Online*, 17(1), 101–103. Cited from Croft, Metzler and Strohman (2010).
- Ribeiro-Neto, B., and Muntz, R. (1996). A belief network model for IR. In *Proceedings of SIGIR 1996*, 253–260. Abstract only.
- Strohman, T., Metzler, D., Turtle, H., and Croft, W. B. (2005). Indri: A language-model based search engine for complex queries (extended version). Center for Intelligent Information Retrieval, University of Massachusetts Amherst. Copy from the CIIR publications site.
- Turtle, H., and Croft, W. B. (1990). Inference networks for document retrieval. In *Proceedings of SIGIR 1990*, 1–24. Sections and pages follow the copy on the CIIR publications site.
- Turtle, H., and Croft, W. B. (1991). Evaluation of an inference network-based retrieval model. *ACM Transactions on Information Systems*, 9(3), 187–222. Abstract only; its experiments are cited from Croft (2000).
