---
title: Zones and Weighted Zone Scoring
summary: Using document structure in retrieval. Metadata fields and parametric search; zone indexes, with the zone kept in the dictionary or in the postings; weighted zone scoring, which ranks Boolean matches by the weights of the zones that match, traced as a ZoneScore merge on the query william shakespeare; learning the zone weights from relevance judgments by least squares, with the two-zone optimum derived and read as an estimate of the fraction relevant, then three zones as a regression with the normal equations worked and a constrained case; zones inside term-weighted ranking, including this site's search fields. Worked problems on every possible score, a looser match rule and learning one weight.
tags: information retrieval, vector space model, ranking, zones, machine learning
parent: vector-space-model
---

Weighted zone scoring ranks the documents a Boolean query matches by where they match. Each zone (author, title, body) has a weight between 0 and 1, the weights sum to 1, and a document scores the total weight of the zones a Boolean match condition accepts, so three zones give at most eight distinct scores. Fitted to relevance judgments by least squares, the best title weight with two zones is the share of title-body disagreements in which the title gives the right judgment: 5/7 on ten judged examples. With more zones the fit is a regression through the origin, held to nonnegative weights when it would go negative. Limits: every match is all or nothing, one set of weights serves every query, and judgments are costly to collect.

A paper with *retrieval* in its title is very likely about retrieval. One that mentions *retrieval* once on page twelve may not be. A Boolean query cannot tell the two apart: both documents contain the word, so both match. Documents have structure, such as titles, authors, abstracts and dates, and the place where a query word turns up is evidence about what the document is about. A word found in the title, one of a document's zones, can be made to count for more than the same word found in the body, and how much more can be learned from examples that people have judged.

**Weighted zone scoring** does this. Each free-text part of a document, a **zone** such as the title or the body, gets a weight, and a document's score for a query adds up the weights of the zones in which the query matches. A Boolean match becomes a graded one: a document that matches in heavily weighted zones ranks above one that matches only in lightly weighted ones. Manning, Raghavan and Schütze (2008, chapter 6 introduction, p. 109) present parametric and zone indexes as serving two purposes: indexing and retrieving documents by metadata, such as the language a document is written in, and giving "a simple means for scoring (and thereby ranking) documents".

This page assumes the inverted index and its postings from [[inverted-index|The Inverted Index]], the merge that intersects two sorted postings lists from [[postings-intersection|Intersecting Postings Lists]], and Boolean queries and parametric indexes from [[boolean-model|The Boolean Retrieval Model]]. It is the home of weighted zone scoring, the ZoneScore merge, and learning zone weights from relevance judgments by least squares. It follows Manning, Raghavan and Schütze (2008, §6.1, with §§6.1.1–6.1.3). The traced merge, the learned weights, the errors and the worked problems are computed by `tools/experiments/vsm/zones.py` in the site repository, and the figure by `tools/figures/zones-and-weighted-zone-scoring.py`.

## Fields and parametric search

A digital library's search form usually has a box for the author, one for the date and one for the language, and each box filters the results exactly. Those boxes search **metadata**: data about a document, such as its author, title, date of publication, date of creation and format. Each attribute is a **field**, and Manning, Raghavan and Schütze (2008, §6.1, p. 110) say its possible values "should be thought of as finite", such as the set of all dates of authorship. Fields support **parametric search**, which restricts results by field values; their Figure 6.1 (p. 111) shows such a form, with a zone for the author and a field for the language.

A field is indexed apart from the text, with one **parametric index** for each field. The authors' example query is "find documents authored by William Shakespeare in 1601, containing the phrase alas poor Yorick" (§6.1, p. 110). It is processed as usual by intersecting postings, except that some postings come from the ordinary inverted index and some from the parametric indexes. Some fields take ordered values, such as dates. A search engine may support range queries on them, and for that a structure such as a B-tree may be used for the field's dictionary (p. 110). A parametric condition only selects documents: it decides whether a document is in the result, not where. [[boolean-model|The Boolean Retrieval Model]] shows how such a condition, kept as a single row of bits, sits beside a ranking as one more AND.

Fields hold short values from a fixed vocabulary. The parts of a document that hold free text need another treatment.

## Zones and how they are indexed

Zones are like fields, except that their content is arbitrary free text: a title, an abstract, the body. Manning, Raghavan and Schütze (2008, §6.1, p. 110) contrast the two: a field takes a relatively small set of values, while a zone "can be thought of as an arbitrary, unbounded amount of text". A query can then be restricted to zones, as in their example, "find documents with merchant in the title and william in the author list and the phrase gentle rain in the body". The dictionary of a parametric index comes from a fixed vocabulary, such as the set of languages; the dictionary of a zone index must hold whatever vocabulary the zone's text contains.

The zone can be recorded in either of two places (§6.1, pp. 110–111, Figures 6.2 and 6.3):

- **In the dictionary.** Build a separate inverted index for each zone, or equivalently qualify each term with its zone: `william.abstract`, `william.title`, `william.author`, each with its own postings list.
- **In the postings.** Keep one dictionary entry per term and record, in each posting, which zones of the document contain the term: `william → 2.author, 2.title → 3.author → 4.title → 5.author`.

The authors give two reasons for the second encoding. It reduces the size of the dictionary, which matters when the dictionary must fit in main memory, and it allows weighted zone scores to be computed efficiently (p. 110). The second reason is the subject of the next section: with zones in the postings, every zone in which a term occurs in a document is read at the same posting, so one pass over the postings has what a score over zones needs. [[inverted-index|The Inverted Index]] describes a third way to record zones, lists of the positions where each field starts and ends, and the case that needs it: a phrase that runs from one author's name into the next.

## Weighted zone scoring

Give each zone a share of a total score of 1, and award a document the shares of the zones where the query matches: that is weighted zone scoring in one sentence.

**The formal version.** Manning, Raghavan and Schütze (2008, §6.1.1, p. 112) define it for documents that each have $\ell$ zones, with weights $g_1, \dots, g_\ell$. Each weight lies between 0 and 1, and the weights sum to 1. For a query $q$ and document $d$, let $s_i$ be 1 if the query matches zone $i$ of $d$ and 0 otherwise. "Matches" is any Boolean function of which query terms occur in the zone; for example, $s_i$ can be 1 when the zone contains all the query terms. The score is

$$\text{score}(d, q) = \sum_{i=1}^{\ell} g_i \, s_i.$$

In words: the score is the total weight of the zones in which the query matches. It lies between 0 and 1. It is 1 when the query matches every zone and 0 when it matches none. The authors note that weighted zone scoring is sometimes also called **ranked Boolean retrieval** (p. 112). Nothing in the definition requires every zone to use the same match function: each $s_i$ is a Boolean score for its own zone.

Manning, Raghavan and Schütze (2008, Example 6.1, p. 112) use the weights author 0.2, title 0.3 and body 0.5, chosen for an application in which an author match matters least, a title match more, and a body match most. A one-word query *shakespeare* found in the title and the body, but not the author zone, then scores 0.8. With the same weights, four documents would score:

| Document | Zones matching the query | Score |
|---|---|---|
| $d_1$ | title, body | 0.3 + 0.5 = 0.8 |
| $d_2$ | author | 0.2 |
| $d_3$ | body | 0.5 |
| $d_4$ | author, title, body | 0.2 + 0.3 + 0.5 = 1.0 |

The ranking is $d_4$, $d_1$, $d_3$, $d_2$. A match in the body counts for more than a match in the author field here only because the weights say so. The weights are a statement about how much each zone's evidence is worth, and with the weights 0.2, 0.3 and 0.5 that statement is a designer's judgment. The section on learning the weights replaces it with a measurement.

When a zone matches only if it contains all the query terms, the scores can be computed in one pass over the postings: intersect the query terms' postings document by document, and add $g_i$ for every zone in which all the terms occur. The authors call this "the same postings traversal" as the intersection of two postings lists (§6.1.1, pp. 112–113), the [[postings-intersection|merge algorithm]], except that each document in both lists receives a score instead of joining a result set.

### ZoneScore traced on the query `william shakespeare`

Manning, Raghavan and Schütze (2008, Figure 6.4, p. 113) give this procedure as ZoneScore, for a query of two terms with the match function AND. Here it is applied to the query `william shakespeare`, with the weights author 0.2, title 0.3 and body 0.5. The postings record, for each document, the zones that contain the term:

| Term | Postings: document (zones) |
|---|---|
| william | 1 (author, title), 2 (author), 3 (title, body), 4 (body), 5 (author, body) |
| shakespeare | 1 (title, body), 2 (author, body), 3 (title, body), 5 (body), 6 (title) |

**Example (document 1).** Document 1 contains both words, each in two zones, and it scores only 0.3. The merge walks both lists in docID order and passes over documents 4 and 6, which appear in only one list. For each document in both lists, a zone matches when both terms occur in it:

| Document | Zones with william | Zones with shakespeare | Zones with both | Score |
|---|---|---|---|---|
| 1 | author, title | title, body | title | 0.3 |
| 2 | author | author, body | author | 0.2 |
| 3 | title, body | title, body | title, body | 0.3 + 0.5 = 0.8 |
| 5 | author, body | body | body | 0.5 |

The ranking is 3, 5, 1, 2. Document 1 has both words together only in the title, so it collects only the title's weight. Its *william* in the author field and its *shakespeare* in the body are separate pieces of evidence that this scoring ignores. Document 2 has both words in the author field, perhaps a book by an author named William Shakespeare, and gets the author weight.

Whether a zone should match only when it holds all the query terms, as here, or when it holds any of them, is a design choice, and it decides which documents receive a score at all. Manning, Raghavan and Schütze (2008, §6.1.1, p. 113) note that some literature calls the array of scores a set of **accumulators**, a name that fits once the match function is looser than AND and a document can receive a nonzero score without containing every query term. The second worked problem below scores the same postings under the looser rule. Counting each term's occurrences separately, rather than asking whether a zone matches, leads to the term-weighted scores of [[tf-idf|TF-IDF Weighting]].

## Where the weights come from

The weights author 0.2, title 0.3 and body 0.5 were given, not derived. Weights of this kind were already a problem in the Google prototype, whose ranking gave each kind of word occurrence (title, anchor, URL, plain text in a large or small font) its own "type-weight" (Brin and Page, 1998, §4.5.1). Its authors called figuring out the right values for these parameters "something of a black art" (§4.5.2). They described a feedback mechanism: a trusted user could evaluate the results returned, the evaluations were saved, and the effect of a change to the ranking function could then be seen on all the searches already judged. There the saved judgments showed what a change did; the paper does not describe fitting the weights to them.

Judgments can also set the weights. Manning, Raghavan and Schütze (2008, §6.1.2, pp. 113–114) write that the weights could be specified by an expert, or in principle by the user, but that "increasingly" they are learned from training examples that have been judged editorially. Learning from judged examples belongs to a class of methods they call **machine-learned relevance**; weighted zone scoring is its simplest setting, and they defer the full development to chapter 15. They also name its cost: the "labor-intensive assembly" of relevance judgments, especially in a collection that changes frequently, such as the web (p. 114).

### The squared-error criterion for two zones

With two zones, title and body, the score is

$$\text{score}(d, q) = g \cdot s_T(d, q) + (1 - g) \cdot s_B(d, q),$$

with a single weight $g$ to learn (§6.1.2, p. 114, Equation 6.2). Here $s_T$ and $s_B$ are the Boolean matches in the title and the body. The training data is a set of examples. Each consists of a query, a document, the two match values $s_T$ and $s_B$, and a human judgment $r$ that is 1 if the document is relevant to the query and 0 if not. A good $g$ makes the scores close to the judgments, so choose $g$ to minimize the total squared error

$$\varepsilon(g) = \sum_{\text{examples}} \big(r - \text{score}(d, q)\big)^2.$$

The same $g$ serves every query in the training set: the weight is learned per zone, not per query.

### Deriving the optimal weight

The derivation sorts the examples by their pattern of matches, writes the error of each pattern as a function of $g$, and finds the lowest point of the resulting parabola. It follows the outline of Manning, Raghavan and Schütze (2008, §6.1.3, pp. 115–116), with the steps they leave out written in.

Examples in which both zones match score $g + (1 - g) = 1$, and examples in which neither matches score 0. In both cases the score does not depend on $g$, so those examples do not affect the choice. Only two kinds of example matter:

- **Title matches, body does not** ($s_T = 1$, $s_B = 0$): the score is $g$. The error is $(1 - g)^2$ if the document is relevant and $g^2$ if it is not.
- **Body matches, title does not** ($s_T = 0$, $s_B = 1$): the score is $1 - g$. The error is $g^2$ if the document is relevant and $(1 - g)^2$ if it is not.

Let $n_{10r}$ and $n_{10n}$ count the relevant and nonrelevant examples of the first kind, and $n_{01r}$ and $n_{01n}$ those of the second. Grouping terms with the same error,

$$\varepsilon(g) = (n_{10r} + n_{01n})(1 - g)^2 + (n_{10n} + n_{01r})\, g^2 + \text{constant}.$$

The constant is $n_{00r} + n_{11n}$ in the authors' notation (Equation 6.5): each relevant example that matched in neither zone is scored 0 and costs 1, and each nonrelevant example that matched in both is scored 1 and costs 1. The first group of $g$ terms is the examples that would be scored perfectly by putting all the weight on the title. The second is those that would be scored perfectly by putting it all on the body. The error is a parabola in $g$, and the two groups pull its lowest point in opposite directions.

Setting the derivative to zero gives $-2(n_{10r} + n_{01n})(1 - g) + 2(n_{10n} + n_{01r})\, g = 0$. Collecting the terms in $g$ gives $(n_{10r} + n_{01n} + n_{10n} + n_{01r})\, g = n_{10r} + n_{01n}$, so

$$g = \frac{n_{10r} + n_{01n}}{n_{10r} + n_{10n} + n_{01r} + n_{01n}}.$$

This is the authors' Equation 6.6 (p. 116). The second derivative, $2(n_{10r} + n_{01n} + n_{10n} + n_{01r})$, is positive whenever there is at least one example in which the zones disagree. So this point is a minimum, not a maximum. It also lies between 0 and 1 automatically, since the numerator is part of the denominator. If the zones never disagree, the denominator is zero and the training data says nothing about $g$.

The formula can be read directly. The numerator counts the examples in which trusting the title gives the right answer: the title matched and the document was relevant, or only the body matched and the document was not. The denominator counts all examples in which the two zones disagree. The optimal weight on the title is the fraction of disagreements that the title gets right. Examples in which the zones agree carry no information about which zone to trust, which is why they drop out.

### Ten judged examples

Take ten training examples:

| $s_T$ | $s_B$ | Relevant? | Count |
|---|---|---|---|
| 1 | 1 | yes | 2 |
| 1 | 0 | yes | 2 |
| 1 | 0 | no | 1 |
| 0 | 1 | yes | 1 |
| 0 | 1 | no | 3 |
| 0 | 0 | no | 1 |

Here $n_{10r} = 2$, $n_{10n} = 1$, $n_{01r} = 1$, and $n_{01n} = 3$, so

$$g = \frac{2 + 3}{2 + 1 + 1 + 3} = \frac{5}{7} \approx 0.714.$$

Evaluating the error at several values of $g$ confirms the minimum (values rounded to three decimals):

| $g$ | 0 | 0.25 | 0.5 | 0.714 | 0.75 | 1 |
|---|---|---|---|---|---|---|
| $\varepsilon(g)$ | 5.000 | 2.938 | 1.750 | 1.429 | 1.438 | 2.000 |

In these ten examples, a title match is the more reliable signal, and the learned weight puts more than two-thirds of the score on it.

{{figure: error-curve.svg | The squared error of the ten training examples as a function of the title weight g. Notice that it is the sum of two parabolas: the error on the five examples that favor the title, which falls to zero at g = 1, and the error on the two that favor the body, which is zero at g = 0. Their sum is lowest at g = 5/7, where the error is 1.429; the dots are the values in the table.}}

Here the constant is 0. The two examples in which both zones matched were relevant, and the one in which neither matched was not, so the score was exactly right for all three whatever $g$ is. With other data the constant can be positive, which raises the whole curve without moving its minimum.

**Example (an eleventh example).** Suppose an eleventh example arrives in which the title matches, the body does not, and the document is relevant. Then $g$ rises from $5/7$ to $6/8 = 0.750$. The new example is a disagreement that the title gets right, so it adds 1 to both the numerator and the denominator: $(5 + 1)/(7 + 1)$.

### The learned scores estimate the fraction relevant

A common reading of $g$ is "how important the title is". The weight means something more specific, and the scores it produces show what. With $g = 5/7$, learned from the ten judged examples, the scoring function gives four possible scores, one for each pattern of matches:

| Title matches | Body matches | Score | Fraction relevant in training |
|---|---|---|---|
| yes | yes | 1 | 2 of 2 |
| yes | no | $g \approx 0.714$ | 2 of 3, 0.667 |
| no | yes | $1 - g \approx 0.286$ | 1 of 4, 0.250 |
| no | no | 0 | 0 of 1 |

For any group of examples given the same score, squared error is minimized by setting that score to the group's fraction of relevant examples. Here is the proof. Let the group have $m$ examples, $k$ of them relevant, and write $p = k/m$. Giving every example the score $c$ costs $k(1 - c)^2 + (m - k)c^2$. Expanding, this is $mc^2 - 2kc + k = m(c - p)^2 + mp(1 - p)$, since $mp^2 + mp(1 - p) = mp = k$. The second term does not depend on $c$, and the first is zero only at $c = p$. For the title-only group ($k = 2$, $m = 3$) the minimum is at $2/3$, and for the body-only group ($k = 1$, $m = 4$) at $1/4$.

If the title-only and body-only scores could be chosen separately, least squares would therefore set them to 0.667 and 0.250, the last column. They cannot, because both depend on the single weight $g$. Title-only examples want $g = 0.667$, and body-only examples want $1 - g = 0.250$, that is, $g = 0.75$.

The learned weight is the compromise: the average of the two wishes, weighted by how many examples hold each, $(3 \times 0.667 + 4 \times 0.75) / 7 = 5/7$. This is the same formula as before, rewritten. It shows what the scores approximate: in the training data, the fraction of documents with a given pattern of matches that are relevant, as closely as one weight per zone allows.

The proof that a group's best common score is its fraction relevant holds for any group, so it holds for any number of zones. The total squared error is the sum, over the patterns of matches, of each pattern's $m(c - p)^2$ plus a part that no weight can change. Least squares therefore picks, among the sets of scores (one per pattern) that the weights can produce, the set closest to the patterns' fractions relevant, in squared distance with each pattern counted by its number of examples. No single pattern need get the score nearest its own fraction: in the ten judged examples, neither disagreement pattern does (0.714 against 0.667, and 0.286 against 0.250).

### The two-zone weight as a regression through the origin

The two-zone closed form extends to three or more zones once the derivation is redone as a regression. Substitute $1 - g$ for the body weight and rearrange the error of one example:

$$r - \big(g\, s_T + (1 - g)\, s_B\big) = (r - s_B) - g\,(s_T - s_B).$$

With $x = s_T - s_B$ and $y = r - s_B$, this is $y - g x$. So minimizing the total squared error is fitting a straight line through the origin, $y = g x$, by least squares. The answer is the familiar $g = \sum x y / \sum x^2$.

Examples in which the zones agree have $x = 0$ and drop out. A title-only example has $x = 1$ and $y = r$, and a body-only example has $x = -1$ and $y = r - 1$. So $\sum xy = n_{10r} + n_{01n}$, and $\sum x^2$ is the number of disagreements, which is the formula again. In the ten judged examples, $\sum xy = 5$ and $\sum x^2 = 7$.

### Three zones and the normal equations

With author, title and body zones, the weights are $g_A$, $g_T$ and $g_B = 1 - g_A - g_T$. The substitution that turned two zones into a regression gives

$$r - s_B = g_A (s_A - s_B) + g_T (s_T - s_B) + \text{error}.$$

This is a linear regression of $y = r - s_B$ on two variables, $x_1 = s_A - s_B$ and $x_2 = s_T - s_B$, again through the origin. Take twenty training examples:

| $s_A$ | $s_T$ | $s_B$ | Relevant? | Count |
|---|---|---|---|---|
| 1 | 1 | 1 | yes | 2 |
| 0 | 1 | 1 | yes | 3 |
| 0 | 1 | 0 | yes | 2 |
| 0 | 1 | 0 | no | 1 |
| 0 | 0 | 1 | yes | 2 |
| 0 | 0 | 1 | no | 4 |
| 1 | 0 | 0 | yes | 1 |
| 1 | 0 | 0 | no | 2 |
| 1 | 0 | 1 | no | 1 |
| 0 | 0 | 0 | no | 2 |

The least-squares weights solve the **normal equations** $\left(\sum \vec{x}\,\vec{x}^{\mathsf{T}}\right) \vec{g} = \sum y\, \vec{x}$, with sums taken over the examples with their counts. They come from setting to zero the two partial derivatives of $\sum (y - g_A x_1 - g_T x_2)^2$. The derivative with respect to $g_A$ is $-2\sum x_1 (y - g_A x_1 - g_T x_2)$, which vanishes when $g_A \sum x_1^2 + g_T \sum x_1 x_2 = \sum x_1 y$. The derivative with respect to $g_T$ is $-2\sum x_2 (y - g_A x_1 - g_T x_2)$, which vanishes when $g_A \sum x_1 x_2 + g_T \sum x_2^2 = \sum x_2 y$. The five sums are built row by row, each row multiplied by its count $n$:

| $s_A$ | $s_T$ | $s_B$ | $r$ | $n$ | $x_1$ | $x_2$ | $y$ | $n x_1^2$ | $n x_1 x_2$ | $n x_2^2$ | $n x_1 y$ | $n x_2 y$ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 0 | 1 | 1 | 1 | 3 | −1 | 0 | 0 | 3 | 0 | 0 | 0 | 0 |
| 0 | 1 | 0 | 1 | 2 | 0 | 1 | 1 | 0 | 0 | 2 | 0 | 2 |
| 0 | 1 | 0 | 0 | 1 | 0 | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| 0 | 0 | 1 | 1 | 2 | −1 | −1 | 0 | 2 | 2 | 2 | 0 | 0 |
| 0 | 0 | 1 | 0 | 4 | −1 | −1 | −1 | 4 | 4 | 4 | 4 | 4 |
| 1 | 0 | 0 | 1 | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 1 | 0 |
| 1 | 0 | 0 | 0 | 2 | 1 | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| 1 | 0 | 1 | 0 | 1 | 0 | −1 | −1 | 0 | 0 | 1 | 0 | 1 |
| 0 | 0 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| | | | | | | | **Sum** | **12** | **6** | **10** | **5** | **7** |

The column sums are the entries of the equations:

$$\begin{pmatrix} 12 & 6 \\ 6 & 10 \end{pmatrix} \begin{pmatrix} g_A \\ g_T \end{pmatrix} = \begin{pmatrix} 5 \\ 7 \end{pmatrix}.$$

The determinant is $12 \times 10 - 6 \times 6 = 84$. So $g_A = (5 \times 10 - 6 \times 7)/84 = 2/21 \approx 0.095$ and $g_T = (12 \times 7 - 6 \times 5)/84 = 9/14 \approx 0.643$, which leaves $g_B = 11/42 \approx 0.262$.

On these twenty examples the total squared error is 3.024 at the learned weights. The weights 0.2, 0.3 and 0.5 of Example 6.1 give 3.900, and equal thirds give 3.778. A search over a grid of all weight triples summing to 1, in steps of 0.005, finds the same minimum. In this data an author match is weak evidence of relevance: only one of the three examples in which the author alone matched was relevant. The learned weights nearly ignore it.

Here the solution happened to fall inside the allowed region, with every weight between 0 and 1. With other data, unconstrained least squares can return a negative weight, and the weights must then be found by least squares subject to the constraints.

### A negative weight and the constrained minimum

**Example (a negative weight).** For the thirteen examples below, unconstrained least squares gives the author zone the weight $-1/27$, and the best allowed weights are author 0, title 0.8 and body 0.2.

| $s_A$ | $s_T$ | $s_B$ | Relevant? | Count |
|---|---|---|---|---|
| 1 | 0 | 0 | no | 3 |
| 0 | 1 | 0 | yes | 3 |
| 0 | 1 | 0 | no | 1 |
| 0 | 0 | 1 | yes | 1 |
| 0 | 0 | 1 | no | 2 |
| 1 | 0 | 1 | no | 2 |
| 1 | 1 | 0 | yes | 1 |

Building the five sums row by row, as for the twenty examples, gives the normal equations $7 g_A + 4 g_T = 3$ and $4 g_A + 10 g_T = 8$. The determinant is $70 - 16 = 54$, so $g_A = (30 - 32)/54 = -1/27$ and $g_T = (56 - 12)/54 = 22/27$, which leaves $g_B = 6/27$. The error there is $43/27 \approx 1.593$. An author match is never followed by relevance in this data unless the title matches too, so the fit pushes the author weight below zero.

A negative weight is not allowed, so the minimum must be found inside the triangle $g_A \ge 0$, $g_T \ge 0$, $g_A + g_T \le 1$. The error is a convex function of $(g_A, g_T)$, being a sum of squares of linear expressions. Its unconstrained minimum $\vec{g}^*$ is unique, since the determinant is not zero, and lies outside the triangle. So the minimum over the triangle lies on the boundary. Suppose instead it were at an interior point $\vec{z}$. Then $\varepsilon(\vec{g}^*) < \varepsilon(\vec{z})$, and for $0 < t \le 1$ convexity gives

$$\varepsilon\big(\vec{z} + t(\vec{g}^* - \vec{z})\big) \le (1 - t)\,\varepsilon(\vec{z}) + t\,\varepsilon(\vec{g}^*) < \varepsilon(\vec{z}).$$

For small $t$ the point $\vec{z} + t(\vec{g}^* - \vec{z})$ is still inside the triangle and has a smaller error, a contradiction. Each edge of the triangle sets one weight to zero and leaves a two-zone problem, which the closed form solves:

| Edge | Best weights (author, title, body) | Error |
|---|---|---|
| author weight 0 | 0, 4/5, 1/5 | 8/5 = 1.600 |
| title weight 0 | 3/7, 0, 4/7 | 47/7 ≈ 6.714 |
| body weight 0 | 1/9, 8/9, 0 | 17/9 ≈ 1.889 |

On the first edge, the author column is ignored and only title and body remain. The title then matches alone in five examples, four of them relevant (rows 2, 3 and 7), and the body matches alone in five, one of them relevant (rows 4, 5 and 6). The closed form gives $g_T = (n_{10r} + n_{01n})/10 = (4 + 4)/10 = 4/5$. No example has both of these zones matching, and the three examples with neither (row 1) are not relevant, so the constant is 0 and the error is $8(1 - g_T)^2 + 2g_T^2 = 8/25 + 32/25 = 8/5$.

With the title weight zero, only author and body remain. The author matches alone in four examples, one of them relevant (rows 1 and 7), and the body alone in three, one relevant (rows 4 and 5), so $g_A = (1 + 2)/7 = 3/7$. The constant is 5: rows 2 and 3 match neither zone and three of their four examples are relevant, and the two examples of row 6 match both and are not relevant. The error is $3(1 - g_A)^2 + 4g_A^2 + 5 = 12/7 + 5 = 47/7$.

With the body weight zero, the author matches alone in five examples, none relevant (rows 1 and 6), and the title alone in four, three relevant (rows 2 and 3), so $g_A = (0 + 1)/9 = 1/9$. Row 7 matches both and is relevant, an error of 0, and rows 4 and 5 match neither, with one of their three examples relevant, an error of 1. The error is $(1 - g_A)^2 + 8g_A^2 + 1 = 8/9 + 1 = 17/9$.

The smallest of the three errors is 1.600, on the edge where the author weight is zero. A search over a grid of all allowed weight triples, in steps of 0.005, finds the same minimum. The constrained error, 1.600, is only slightly above the unconstrained 1.593. The constraint sets the author weight to zero, which is as little as an allowed weight can trust a zone whose matches, in these thirteen examples, never come with relevance on their own.

The same fit applies to features that are not Boolean. With a TF-IDF score per zone in place of each $s_i$, the substitution and the normal equations go through unchanged, though the scores are no longer confined to the interval from 0 to 1. The fit on this page compares each query-document pair's score with that pair's own judgment. [[learning-to-rank|Learning to Rank]] develops the general case: many features for each pair, and objectives that compare the documents of one query with each other.

## Zones inside term-weighted ranking

Weighted zone scoring uses only whether each zone matches. Scores based on how often each term occurs and how informative it is begin with [[tf-idf|TF-IDF Weighting]], and zones combine with them in two ways:

- **Score each zone, then combine.** Compute a TF-IDF or BM25 score per zone and add the zone scores with weights.
- **Combine the counts, then score.** Weight and add each term's frequencies from the different zones, then compute a single score from the total, as [[bm25f|BM25F]] does. BM25F is the extension of BM25 to multiple weighted fields by Robertson, Zaragoza and Taylor (2004). That page shows why the order matters for BM25: adding separately saturated zone scores lets a term spread across zones escape the saturation that limits repeated evidence.

The Google prototype took the first route with counts. It counted a word's occurrences of each type, converted each count to a weight that "quickly taper[s] off", and took the dot product of those count weights with the type-weights (Brin and Page, 1998, §4.5.1). In this page's reading, that tapers each zone's evidence separately, the arrangement that, as [[bm25f|BM25F]] shows, lets a term spread across fields escape saturation. Feature sets for learned rankers can keep the zones as separate inputs: in the LETOR benchmark, the term frequency, IDF, BM25 and language model features of its web collection are computed separately for each of five streams (the body, the anchor text of incoming links, the title, the URL and the whole document), as [[features-for-ranking|Features for Ranking]] describes. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] describes the title, anchor text and other parts of a page as sources of ranking evidence on the web, and [[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]] an intranet engine that kept titles and anchor text in indexes of their own.

This site's search engine takes the second route. In `app/search.py`, each page has five fields: title, summary, headings, body, and the names of Greek letters in its mathematics. A term's count in each field is length-normalized, multiplied by the field's weight, and summed over the fields before BM25's saturation is applied. The weights are title 12, headings 4, summary 1, body 1 and Greek-letter names 0.1. A comment in the code records that they were tuned on the first half of the site's list of known-item queries with `tools/search/evaluate.py --tune`, a grid search over the title, summary and headings weights (the body's fixed at 1), together with BM25's $k_1$ and the body's length normalization $b$, that maximizes mean reciprocal rank on that half, not a least-squares fit; the Greek-letter weight is set apart from it. One part of the score is a zone match in the sense of this page: a page whose title contains every query term receives a bonus outside the saturation, 2 times the share of the title's distinct terms that the query covers. [[how-this-search-works|How This Search Works]] traces the engine in full. These are the BM25F scores; the full results that the search page returns fuse the BM25F ranking with a dense ranking for queries without operators (`app/hybrid.py`).

## Terms used on this page

- **Metadata**: data about a document, such as its author, title, date and format.
- **Field**: a metadata attribute whose values come from a limited set, such as a date or a language.
- **Parametric search**: restricting results by field values, using one parametric index per field.
- **Zone**: a part of a document that holds free text, such as a title, an abstract or the body.
- **Weighted zone scoring** (also called ranked Boolean retrieval): scoring a document by the sum of the weights of the zones in which a Boolean query matches.
- **Accumulator**: the score kept for each document while postings are read.
- **Machine-learned relevance**: setting the parameters of a scoring function from examples whose relevance people have judged.
- **Normal equations**: the linear equations whose solution minimizes a sum of squared errors in a linear model.

## Worked problems

The three problems are posed on this page's own data: new weights (author 0.1, title 0.4, body 0.5), the postings for `william shakespeare` with the weights of the traced example, and a new set of judged examples. Their numbers are computed by `tools/experiments/vsm/zones.py`.

**Problem 1 (every possible score).** Adapted from Manning, Raghavan and Schütze (2008), Exercise 6.2, with new weights. With the weights author 0.1, title 0.4 and body 0.5, find every score a document can receive, and the patterns of matching zones that produce each.

*Solution.* There are seven distinct scores from the eight patterns. Each zone either matches or not, so there are $2^3 = 8$ patterns, and the score of a pattern is the sum of the weights of its matching zones:

| Matching zones | Score |
|---|---|
| none | 0 |
| author | 0.1 |
| title | 0.4 |
| body | 0.5 |
| author, title | 0.1 + 0.4 = 0.5 |
| author, body | 0.1 + 0.5 = 0.6 |
| title, body | 0.4 + 0.5 = 0.9 |
| author, title, body | 1.0 |

The values are 0, 0.1, 0.4, 0.5, 0.6, 0.9 and 1.0. The score 0.5 arises twice: a match in the body alone ties with a match in both the author and the title, because $0.1 + 0.4 = 0.5$. Any weights in which one zone's weight equals the sum of the other two produce such a tie; the weights author 0.2, title 0.3 and body 0.5 of the traced example have one too. In general, weighted zone scoring with $\ell$ zones gives at most $2^\ell$ distinct scores, one per pattern, and fewer when sums of weights coincide.

**Problem 2 (a looser match).** Score the postings of the traced example for `william shakespeare` again, with the weights author 0.2, title 0.3 and body 0.5, when a zone matches if it contains at least one of the two terms. Rank the documents.

*Solution.* The ranking is 1, 3, then 2 and 5 tied, then 4, then 6. Under this rule a document needs only one of the terms, so all six documents in either list are scored, and a document's matching zones are the union of the zones recorded in its two postings:

| Document | Zones with william | Zones with shakespeare | Zones with either | Score |
|---|---|---|---|---|
| 1 | author, title | title, body | author, title, body | 1.0 |
| 2 | author | author, body | author, body | 0.7 |
| 3 | title, body | title, body | title, body | 0.8 |
| 4 | body | none | body | 0.5 |
| 5 | author, body | body | author, body | 0.7 |
| 6 | none | title | title | 0.3 |

Document 1, which scored 0.3 when both terms had to share a zone, now has the maximum score, since between them its two terms cover every zone. The merge is a union of the two lists and no longer an intersection, and documents 4 and 6, which contain only one term each, now receive accumulators. Requiring every term in a zone left documents 4 and 6 unscored; the looser rule ranks them last. Neither rule is right in general: the AND rule gives document 1 only its title's weight, ignoring its other matches, and the OR rule ranks it above document 3, whose title and body each hold both words.

**Problem 3 (learning one weight).** Adapted from Manning, Raghavan and Schütze (2008), Exercise 6.5, with new examples. Fifteen judged examples have these patterns. Find the title weight $g$ that minimizes the squared error, and the error there, at $g = 0$, at $g = 1/2$ and at $g = 1$.

| $s_T$ | $s_B$ | Relevant? | Count |
|---|---|---|---|
| 1 | 1 | yes | 3 |
| 1 | 1 | no | 1 |
| 1 | 0 | yes | 1 |
| 1 | 0 | no | 3 |
| 0 | 1 | yes | 4 |
| 0 | 1 | no | 1 |
| 0 | 0 | no | 2 |

*Solution.* The best weight is $g = 2/9 \approx 0.222$, with error $23/9 \approx 2.556$. The counts of the disagreements are $n_{10r} = 1$, $n_{10n} = 3$, $n_{01r} = 4$ and $n_{01n} = 1$, so

$$g = \frac{n_{10r} + n_{01n}}{n_{10r} + n_{10n} + n_{01r} + n_{01n}} = \frac{1 + 1}{9} = \frac{2}{9}.$$

The error is $\varepsilon(g) = (n_{10r} + n_{01n})(1 - g)^2 + (n_{10n} + n_{01r})\,g^2 + \text{constant} = 2(1 - g)^2 + 7g^2 + 1$. The constant is 1, from the one example in which both zones matched and the document was not relevant: its score is 1 whatever $g$ is, so its error is always 1. The three relevant examples with both zones matching and the two nonrelevant ones with neither contribute 0. Then:

| $g$ | $2(1 - g)^2$ | $7g^2$ | $\varepsilon(g)$ |
|---|---|---|---|
| 0 | 2 | 0 | 3 |
| 2/9 | 98/81 | 28/81 | 23/9 ≈ 2.556 |
| 1/2 | 1/2 | 7/4 | 13/4 = 3.25 |
| 1 | 0 | 7 | 8 |

At $g = 2/9$ the first two terms add to $126/81 = 14/9$, and $14/9 + 1 = 23/9$. In this data the body is the more reliable zone: it is right in 7 of the 9 disagreements, so the title receives the remaining $2/9$ of the weight. The regression form gives the same value, $\sum xy / \sum x^2 = 2/9$.

## A zone weight measures how far a match there can be trusted

Fields filter exactly, and zones let a score reward a match by where it falls. Weighted zone scoring adds the weights of the matching zones, and the weights carry the whole judgment of how much each zone's evidence is worth. Set by hand, as in Example 6.1, they state a designer's belief. Fitted to judgments by least squares, they become a measurement: with two zones, the title's weight is the share of title-body disagreements in which the title was right; with more zones, the weights come from a regression through the origin, held to the allowed weights. In each case the learned scores estimate, as closely as one weight per zone allows, the fraction of judged documents with each pattern of matches that are relevant. The estimate is only as good as the judgments behind it, and it is one set of weights for every query.

Every match here is still all or nothing. A document that says *insurance* five times scores the same as one that says it once, and a match on a common word counts as much as one on a rare word. [[tf-idf|TF-IDF Weighting]] brings a term's count and its rarity into the score. [[bm25f|BM25F]] combines counts from several fields before saturating them, and [[learning-to-rank|Learning to Rank]] learns the combination of many such scores from judged queries.

## References

- Brin, S., and Page, L. (1998). The anatomy of a large-scale hypertextual Web search engine. *Computer Networks and ISDN Systems*, 30(1–7), 107–117. Section numbers follow the authors' copy.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, the introduction to chapter 6 and §6.1 (§§6.1.1–6.1.3, pp. 109–116, including Example 6.1, Figures 6.1–6.4 and Exercises 6.2 and 6.5), and §11.5 (p. 235). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Robertson, S., Zaragoza, H., and Taylor, M. (2004). Simple BM25 extension to multiple weighted fields. In *Proceedings of CIKM 2004*, 42–49. Cited from Manning, Raghavan and Schütze (2008, §11.5, p. 235).
