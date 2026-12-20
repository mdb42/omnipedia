---
title: The Boolean Retrieval Model
summary: Retrieval as exact logical matching, on six of Shakespeare's plays. Documents as sets of terms and queries in AND, OR and NOT, evaluated bitwise on rows of the incidence matrix; a single row kept as a filter; every query on three terms as a choice of Venn-diagram regions, and the count of distinct queries; conjunctive and disjunctive normal forms and the exponential cost, proved, of converting between them; what exactness gives and costs, from feast or famine to satisfaction without relevance; early doubts and extended Boolean models; Boolean conditions inside ranked search. Worked problems on the results a query can return and on a conversion to disjunctive normal form.
tags: information retrieval, Boolean retrieval, retrieval models
parent: boolean-retrieval
---

The Boolean retrieval model represents a document by the set of its terms and retrieves, as an unranked set, the documents that satisfy a query of terms joined by AND, OR and NOT: intersection, union and complement of postings. On six Shakespeare plays, `Brutus AND Caesar AND NOT Calpurnia` returns *Antony and Cleopatra* and *Hamlet*. A query on $n$ terms sees only which of them a document contains, so exactly $2^{2^n}$ logically different queries exist, 256 for three terms. Converting a conjunctive query of $n$ two-term clauses to disjunctive normal form, or the reverse, needs at least $2^n$ clauses (proved). Limits: matches have no degrees, a document can satisfy a query without being about it, and AND and OR tend toward too few or too many results.

Manning, Raghavan and Schütze (2008, §1.1, pp. 3–5) open their textbook with a request about Shakespeare: the plays that contain the words *Brutus* and *Caesar* but not *Calpurnia*. Two plays qualify, *Antony and Cleopatra* and *Hamlet*, and the lines that put them there are worth reading (their Figure 1.2, p. 5). In *Antony and Cleopatra*, Agrippa recalls that Antony wept "When at Philippi he found Brutus slain." In *Hamlet*, Polonius remembers a part he once acted: "I did enact Julius Caesar: I was killed i' the Capitol; Brutus killed me." *Julius Caesar* contains both names too, and it is excluded because it also contains *Calpurnia*. Every play in the answer meets the condition exactly, none is ranked above another, and a play that mentions *Calpurnia* once is excluded as firmly as a play that mentions her on every page.

This is the **Boolean retrieval model**: a model in which a query can be any Boolean expression of terms, combined with AND, OR and NOT, and which, in Manning, Raghavan and Schütze's words, "views each document as just a set of words" (§1.1, p. 4). For three decades, until the early 1990s, systems built on it were the main or only search option offered by large commercial information providers (§1.4, p. 14). It still matters to systems that rank: the conditions a ranked engine applies exactly, such as a date, a language or a required word, are Boolean conditions evaluated as intersections of postings (chapter 6, pp. 109–110; §7.3, p. 148).

This page assumes the term-document incidence matrix of the six plays, postings lists and docIDs from [[inverted-index|The Inverted Index]], and precision and recall from [[precision-and-recall|Precision and Recall]]. It is the home of the model's definition and set semantics, of queries as regions of a Venn diagram and their count, of conjunctive and disjunctive normal forms and the size of converting between them, and of the model's strengths and limits. It follows Manning, Raghavan and Schütze (2008, §§1.1 and 1.3–1.5, with chapter 6 and §7.3), with Salton, Fox and Wu (1983) for extended Boolean retrieval. Every bit vector, count and worked answer on the plays is computed by `tools/experiments/boolean/boolean_model.py`.

## A document as a set of terms, a query as a condition

The Boolean model has three parts, and the first decides most of what follows.

**Documents are sets of terms.** A document is represented only by which index terms it contains. How often a term occurs, where it occurs, and how long the document is are all left out.

**Queries are Boolean expressions.** Terms are combined with three operators, and parentheses group subexpressions, as in `(Brutus OR Cassius) AND Caesar`:

- `A AND B` matches the documents that contain both $A$ and $B$.
- `A OR B` matches the documents that contain $A$, $B$ or both.
- `NOT A` matches the documents that do not contain $A$.

**Retrieval is satisfaction.** For a given document, replace each term of the query by *true* or *false*, according to whether the document contains it. The document is retrieved if and only if the expression is then true.

Each term corresponds to the set of documents that contain it, its postings, so the operators correspond exactly to set operations. Write $D$ for the whole collection and $P(t)$ for the set of documents that contain term $t$. Then

$$P(A \text{ AND } B) = P(A) \cap P(B), \qquad P(A \text{ OR } B) = P(A) \cup P(B), \qquad P(\text{NOT } A) = D \setminus P(A).$$

In words: AND keeps the documents on both lists, OR the documents on either list, and NOT every document missing from the list. The result of any query is therefore built from the postings of its terms by intersection, union and difference, and [[postings-intersection|Intersecting Postings Lists]] gives the algorithms that compute those operations on sorted lists.

The set representation is the model's one simplification, and it has a sharp consequence. Two documents that contain the same terms are the same document as far as any query can tell, and a word used once counts the same as a word used a hundred times. The *Calpurnia* who is named once and the *Calpurnia* who fills a play look identical to `NOT Calpurnia`.

## Evaluating queries with rows of the incidence matrix

On a collection as small as the six plays, a Boolean query can be evaluated by bitwise operations on the rows of the term-document incidence matrix. [[inverted-index|The Inverted Index]] gives the matrix for seven terms, from Manning, Raghavan and Schütze (2008, §1.1, Figure 1.1, p. 4). Read down its columns, it gives each play as a set:

| Play | Terms it contains (of the seven) |
|---|---|
| *Antony and Cleopatra* | Antony, Brutus, Caesar, Cleopatra, mercy, worser |
| *Julius Caesar* | Antony, Brutus, Caesar, Calpurnia |
| *The Tempest* | mercy, worser |
| *Hamlet* | Brutus, Caesar, mercy, worser |
| *Othello* | Caesar, mercy, worser |
| *Macbeth* | Antony, Caesar, mercy |

Read along its rows instead, with the plays in the order *Antony and Cleopatra*, *Julius Caesar*, *The Tempest*, *Hamlet*, *Othello*, *Macbeth*, it gives each term as a bit vector with one bit per play:

| Term | Bit vector |
|---|---|
| Antony | `110001` |
| Brutus | `110100` |
| Caesar | `110111` |
| Calpurnia | `010000` |

NOT complements a vector, and AND and OR become bitwise operations, computed one position at a time. For the opening query, [[inverted-index|The Inverted Index]] computes $110100 \text{ AND } 110111 \text{ AND } 101111 = 100100$, where `101111` is the complement of the *Calpurnia* row. The 1s in positions 1 and 4 are *Antony and Cleopatra* and *Hamlet*.

### One changed operator, twice the result

Changing one operator can change the result a great deal. Replacing the first AND of the opening query with OR gives the query Manning, Raghavan and Schütze (2008, §1.3, p. 11) use as an example of a more complicated query:

```text
(Brutus OR Caesar) AND NOT Calpurnia

Brutus                      110100
Caesar                      110111
Brutus OR Caesar            110111
NOT Calpurnia               101111
result                      100111
```

Four plays now qualify: *Antony and Cleopatra*, *Hamlet*, *Othello* and *Macbeth*. *Othello* and *Macbeth* contain *Caesar* but not *Brutus*, so the OR admits them, and one changed operator doubled the result.

A NOT can also apply to a whole subexpression, which is then evaluated from the inside out. The plays that contain *Antony* or *Caesar* and neither *Brutus* nor *Calpurnia* are

```text
(Antony OR Caesar) AND NOT (Brutus OR Calpurnia)

Antony                      110001
Caesar                      110111
Antony OR Caesar            110111
Brutus OR Calpurnia         110100
NOT (Brutus OR Calpurnia)   001011
result                      000011
```

The answer is *Othello* and *Macbeth*. The intermediate `Antony OR Caesar` equals the *Caesar* row, because every one of the six plays that contains *Antony* also contains *Caesar*.

**Example (every AND changed to OR).** `Brutus AND Caesar AND Calpurnia` matches one play and `Brutus OR Caesar OR Calpurnia` matches five. The AND of the three rows is `010000`, *Julius Caesar* alone. Their OR is `110111`, every play except *The Tempest*, which contains none of the three names.

Each line of these traces is one machine operation on a word of bits, so a 64-bit processor combines the bits of 64 documents in one instruction. That is why bitmap evaluation is fast. It does not make the matrix practical: [[inverted-index|The Inverted Index]] shows that a list of postings is smaller than the matrix whenever fewer than one cell in 32 holds a 1, as in every large collection, and practical systems evaluate the same set operations on sorted postings lists.

### A single row as a filter

The matrix as a whole does not scale, but a single row of it can, because a row costs one bit per document however many documents contain the term. A sorted list of docIDs costs a whole number per posting. For a collection of 1,000,000 documents a row takes $1{,}000{,}000 / 8 = 125{,}000$ bytes. A term found in 50,000 documents takes $50{,}000 \times 4 = 200{,}000$ bytes as a list of uncompressed 32-bit docIDs, and a term found in 500 takes 2,000. The row is the smaller form whenever the term occurs in more than one document in 32, here 31,250 documents. Compression ([[index-compression|Index Compression]]) moves this break-even point without removing it.

The conditions that cross that threshold are often not words but restrictions on metadata. Manning, Raghavan and Schütze (2008, §6.1, p. 110) give the query "find documents authored by William Shakespeare in 1601, containing the phrase alas poor Yorick", which is processed by intersecting postings from the ordinary index with postings from a **parametric index**, one for each field, such as the date of creation. When a condition of this kind matches a large share of the collection and recurs across many queries, a bit vector suits it: it is small for a dense set, it can be computed once and kept, and applying it to any result is one more AND, which selects documents without changing their order. That last property is what lets a filter sit beside a ranking. The same restrictions accompany nearest-neighbor search over embeddings, where they are harder to apply: [[vector-search-on-disk-and-with-filters|Vector Search on Disk and with Filters]] measures when filtering before, after or during a graph search fails.

**Example (a row as a filter).** Restricting every search of the six plays to plays that contain *worser*, whose row is `101110`, costs one more bitwise AND per query:

```text
Brutus AND Caesar AND NOT Calpurnia                100100   AND 101110  =  100100
(Brutus OR Caesar) AND NOT Calpurnia               100111   AND 101110  =  100110
(Antony OR Caesar) AND NOT (Brutus OR Calpurnia)   000011   AND 101110  =  000010
```

The first result is unchanged. The second loses *Macbeth* and the third keeps only *Othello*, because *Macbeth* does not contain *worser*. The filter row was computed once and read three times.

Published designs mix the two forms by density. Culpepper and Moffat (2010) represent the longest postings lists of an index as bitmaps and compress the short lists with differential coding; a conjunction intersects the short lists first and then reads the matching bits of the bitmaps (as Lemire, Boytsov and Kurz, 2016, §1, describe the method). Roaring bitmaps (Chambi, Lemire, Kaser and Godin, 2016, §2) make the choice separately for each chunk of $2^{16} = 65{,}536$ consecutive integers: a chunk holding no more than 4,096 values is stored as a sorted array of 16-bit integers, and a fuller one as a bitmap of $2^{16}$ bits. The threshold is the break-even point again, as Chambi et al. (§2) explain it: $4{,}096 \times 16 = 65{,}536$ bits, the size of the bitmap, so no value in an array costs more than 16 bits.

## Every query on three terms chooses regions of a Venn diagram

A Venn diagram shows at once every query that can be written on three terms. Three terms divide the collection into eight regions, one for each combination of *contains* and *does not contain*, and each play falls into exactly one region, fixed by its column of the incidence matrix.

{{figure: venn.svg | The three circles are the plays containing Brutus, Caesar, and Calpurnia. The shaded region, inside Brutus and Caesar but outside Calpurnia, holds the answer to Brutus AND Caesar AND NOT Calpurnia: Antony and Cleopatra and Hamlet. Notice that Julius Caesar sits in the center, inside all three, that The Tempest lies outside every circle, and that four regions are empty for these six plays.}}

The table below is the truth table of `Brutus AND Caesar AND NOT Calpurnia`, with the six plays sorted into its rows.

| Brutus | Caesar | Calpurnia | Plays in the region | Satisfies the query? |
|---|---|---|---|---|
| yes | yes | yes | *Julius Caesar* | no |
| yes | yes | no | *Antony and Cleopatra*, *Hamlet* | **yes** |
| yes | no | yes | none | no |
| yes | no | no | none | no |
| no | yes | yes | none | no |
| no | yes | no | *Othello*, *Macbeth* | no |
| no | no | yes | none | no |
| no | no | no | *The Tempest* | no |

A Boolean query over three terms can do no more than choose a subset of these eight regions, and it retrieves every document in a chosen region. The reason is the set representation: the query's truth value for a document depends only on which of the three terms the document contains, and two documents in one region contain the same ones. There are $2^{8} = 256$ subsets of the eight regions, and every one of them is selected by some query. To build it, write each chosen region as an AND clause, such as `Brutus AND Caesar AND NOT Calpurnia`, and join the clauses with OR; the empty subset is selected by `Brutus AND NOT Brutus`. So exactly 256 logically different queries can be written with three terms, however the operators are arranged.

The count holds for any number of terms. With $n$ terms there are $2^{n}$ regions, and so $2^{2^{n}}$ logically different queries: 16 for two terms, 256 for three, 65,536 for four. A dense retriever faces a question of the same kind with geometry in place of logic: [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] bounds how many sets of top results a fixed dimension can return.

The shape of a query therefore does not matter, only the regions it selects. `(Brutus OR Caesar) AND NOT Calpurnia` selects the three regions that have *Brutus* or *Caesar* and no *Calpurnia*, and the bitwise computation of the previous section is a fast way of collecting the documents in them.

**Example (two plays no query can separate).** No query on *Brutus*, *Caesar* and *Calpurnia* retrieves *Othello* without *Macbeth*. Both plays sit in the region that has *Caesar* alone, and every query on these terms takes or leaves the whole region. Separating them needs another term, such as *worser*, which *Othello* contains and *Macbeth* does not.

## Two standard shapes, and the cost of converting between them

Every Boolean query can be rewritten in two standard shapes, and the Venn regions supply one of them directly. A **disjunctive normal form** (DNF) query is an OR of AND clauses: each fully specified region, such as `Brutus AND Caesar AND NOT Calpurnia`, is an AND clause, and any query is the OR of the regions it selects. A **conjunctive normal form** (CNF) query is an AND of OR clauses:

```text
(car OR automobile OR vehicle) AND (insurance OR coverage) AND NOT motorcycle
```

CNF is the shape of a concept-by-concept search. Each OR clause gathers the variants of one concept, and the ANDs require every concept to be present. The Westlaw query that Manning, Raghavan and Schütze (2008, §1.4, Example 1.1, p. 15) give for cases about a host's responsibility for drunk guests, `host! /p (responsib! liab!) /p (intoxicat! drunk!) /p guest`, has this shape, with a space meaning OR and `/p` a paragraph-level AND (see [[boolean-search-in-practice|Boolean Search in Practice]]). CNF also suits evaluation: for a query such as `(madding OR crowd) AND (ignoble OR strife) AND (killed OR slain)`, a system can estimate the size of each OR clause, conservatively, by the sum of its terms' document frequencies and process the clauses in increasing order of that estimate (§1.3, p. 12). [[boolean-query-optimization|Optimizing Boolean Queries]] develops that ordering.

Converting between the shapes uses the distributive law, $X \wedge (Y \vee Z) = (X \wedge Y) \vee (X \wedge Z)$, and De Morgan's law, $\neg(X \vee Y) = \neg X \wedge \neg Y$. Take the query `(Antony OR Caesar) AND NOT (Brutus OR Calpurnia)` of the previous section. De Morgan's law first turns `NOT (Brutus OR Calpurnia)` into `NOT Brutus AND NOT Calpurnia`. Distributing the remaining AND over the OR then gives

```text
(Antony AND NOT Brutus AND NOT Calpurnia) OR (Caesar AND NOT Brutus AND NOT Calpurnia)

Antony AND NOT Brutus AND NOT Calpurnia    000001
Caesar AND NOT Brutus AND NOT Calpurnia    000011
OR of the two                              000011
```

The answer is the same, *Othello* and *Macbeth*, but the DNF repeats both negations and has more operations to perform.

### How much longer a conversion makes a query

Conversion can make a query exponentially longer. A CNF query of $n$ two-term clauses, $(a_1 \text{ OR } b_1) \text{ AND } \dots \text{ AND } (a_n \text{ OR } b_n)$, has $2n$ term occurrences. Distributing it into DNF produces one AND clause for every way of picking $a_i$ or $b_i$ from each clause, which is $2^n$ clauses of $n$ terms each:

| $n$ | Terms in CNF | Clauses in DNF | Terms in DNF |
|---|---|---|---|
| 1 | 2 | 2 | 2 |
| 2 | 4 | 4 | 8 |
| 3 | 6 | 8 | 24 |
| 4 | 8 | 16 | 64 |
| 5 | 10 | 32 | 160 |
| 6 | 12 | 64 | 384 |

A search with six concepts, each written as a pair of synonyms, becomes 64 conjunctions of six terms.

No cleverer conversion does better, because no DNF of this query is shorter. The idea in one sentence: each way of picking one term per clause is a smallest set of terms that satisfies the query, and every such set needs an AND clause of its own.

**The formal version.** Let $T$ be a set of terms made by picking exactly one of $a_i$, $b_i$ for each $i$. A document containing exactly the terms of $T$ satisfies the CNF query. A document containing only some of them does not, since the clause of a missing term is then false. Now take any DNF equivalent to the query. The document containing exactly $T$ satisfies it, so it satisfies one of its AND clauses, say $C$. Let $P$ be the set of terms that $C$ requires, and note that every term $C$ excludes with NOT lies outside $T$. Then $P \subseteq T$. A document containing exactly the terms of $P$ also satisfies $C$: it has the required terms, and it has none of the excluded ones, which are outside $T$ and so outside $P$. It therefore satisfies the query, which forces $P = T$. So the DNF has a clause that requires exactly the terms of $T$. Different choices of $T$ give different clauses, and there are $2^n$ choices, so every equivalent DNF has at least $2^n$ clauses with at least $n$ terms each. $\blacksquare$

The other direction grows in the same way. A DNF query of $n$ two-term clauses, $(a_1 \text{ AND } b_1) \text{ OR } \dots \text{ OR } (a_n \text{ AND } b_n)$, is converted to CNF with the other distributive law, $X \vee (Y \wedge Z) = (X \vee Y) \wedge (X \vee Z)$. The result has one OR clause for every way of picking $a_i$ or $b_i$ from each AND clause, again $2^n$ clauses of $n$ terms. No CNF is shorter. Suppose some CNF of this query had $m$ clauses. Negating it with De Morgan's law gives a DNF of $m$ clauses for the negated query, and the negated query is $(\text{NOT } a_1 \text{ OR NOT } b_1) \text{ AND } \dots \text{ AND } (\text{NOT } a_n \text{ OR NOT } b_n)$. Replacing every term by its negation throughout turns that DNF into a DNF, still of $m$ clauses, for the CNF query of the table. So $m \ge 2^n$ by the bound proved for the CNF query. The script checks the count of smallest satisfying sets, and the De Morgan identity used here, for $n$ up to 4.

Converting an arbitrary expression to either normal form can therefore make it exponentially longer. Manning, Raghavan and Schütze (2008, §1.3, p. 12) say what an arbitrary Boolean query requires: the answers for its intermediate expressions are evaluated and stored temporarily, with no conversion to a normal form. [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]] turns a query string into the tree whose nodes are those intermediate expressions.

## What exact matching gives the searcher

Exact matching gives a searcher control, because a document either satisfies the expression or it does not. Manning, Raghavan and Schütze (2008, §1.4, p. 15) put it this way: Boolean queries are precise, and this "offers the user greater control and transparency over what is retrieved." They also report that many users, particularly professionals, prefer Boolean query models (p. 15). The properties below follow from the set representation, on this page's reading.

**Reproducible results.** The result depends only on the query and on which documents contain which terms, so the same query on the same collection returns the same set. A systematic review or a legal search can report its query, and someone else can rerun it and get the same documents. [[search-in-professional-domains|Search in Professional Domains]] shows why this property is not completeness: a search that can be rerun exactly can still miss most of what it was meant to find.

**Explained results.** Every retrieved document can be justified by pointing at the terms that satisfied the expression, as Polonius's line justifies *Hamlet*. No hidden weight or score enters.

**Cheap evaluation.** The operations need only docIDs. [[inverted-index|The Inverted Index]] shows that a docID-only posting is enough for Boolean retrieval, while ranking needs term frequencies and phrase queries need positions.

**Exact conditions on structure.** Restrictions such as a date range, a format or an author are exact by nature, and Manning, Raghavan and Schütze (2008, §6.1, p. 110) process them as intersections with the postings of a parametric index. A collection with a useful order of its own can be ranked within a Boolean result: Westlaw returned documents in reverse chronological order, which the same authors call "in practice quite effective" for legal materials (§1.4, p. 15).

## What exact matching costs: no middle ground between too few and too many

The same exactness causes the model's characteristic problems. Manning, Raghavan and Schütze (2008, §1.4, p. 15) state the general one: AND operators tend to produce searches with high precision and low recall, OR operators searches with low precision and high recall, "and it is difficult or impossible to find a satisfactory middle ground." They credit the observation to Lee and Fox (1988) (§1.5, p. 17). The six plays show the swing in miniature: three ANDed names retrieve one play and the same names ORed retrieve five, and changing one operator in the opening query took its answer from two plays to four. On a large collection, the number of documents that match can far exceed the number a person could sift through, and nothing in the model says which to read first (chapter 6, p. 109). This page calls the pattern **feast or famine**. The only remedy inside the model is to rewrite the query, adding or removing terms until the set is a workable size.

**No degrees of match.** A document that satisfies four of five ANDed conditions is excluded as completely as one that satisfies none, and a document that contains a query term once is treated the same as one that contains it fifty times. In the Venn diagram, every region is either fully in or fully out. Manning, Raghavan and Schütze (2008, §1.4, p. 16) name what is missing: a Boolean model records only the presence or absence of a term, where a searcher would often like to accumulate evidence, giving more weight to a document that contains a term several times.

**No weights between concepts.** A query cannot say that one concept matters more than another. The only way to make a concept count for more is to make it mandatory with AND, which turns a preference into a condition.

**NOT removes documents for a single mention.** A document that contains an excluded term once, in passing, is lost, however well it matches the rest of the query. *Julius Caesar* fails the opening query for its *Calpurnia* alone.

**Satisfaction is not relevance.** *Hamlet* satisfies the opening query because of one recollected role, and a relevant document that uses other words fails a query it was meant to meet. Manning, Raghavan and Schütze's example (§1.1, p. 5) is a searcher interested in pipeline leaks, who wants documents whether they say *pipeline leaks* or *pipeline rupture*. The Boolean model does nothing about this [[what-is-information-retrieval|vocabulary mismatch]] beyond what the searcher writes into OR clauses. [[dense-passage-retrieval|Dense Passage Retrieval]] attacks the mismatch from the other side, by comparing learned vectors of the query and the passage instead of their terms.

The cost is not only theoretical. Blair and Maron (1985) evaluated IBM's STAIRS, a full-text system that retrieved documents by words in Boolean combinations, as used in the defense of a large corporate lawsuit (p. 290). The lawyers stated in writing that each search had retrieved more than 75 percent of the relevant documents (p. 291); the authors' estimate of recall, which they describe as a maximum value for each request, averaged 20 percent over 40 requests (pp. 292–293). [[search-in-professional-domains|Search in Professional Domains]] describes the study and why recall was so low.

## Early doubts, extended Boolean models, and ranking

Boolean retrieval won its commercial position in the middle of an argument. Manning, Raghavan and Schütze (2008, §1.5, p. 17) date the practical pursuit of computerized retrieval to the late 1940s, recall the 1958 demonstrations of IBM's "auto-indexing" machines, based mainly on the work of H. P. Luhn, and report that commercial interest "quickly gravitated towards Boolean retrieval systems" while the early years saw "a heady debate" over other technologies. Calvin Mooers dissented in 1961: "It is a common fallacy, underwritten at this date by the investment of several million dollars in a variety of retrieval hardware, that the algebra of George Boole (1847) is the appropriate formalism for retrieval system design" (Mooers, 1961, quoted in Manning, Raghavan and Schütze, 2008, p. 17).

The commercial systems kept the model and stretched it. Manning, Raghavan and Schütze (2008, §1.4, pp. 14–15) report that, despite decades of academic research on the advantages of ranked retrieval, Boolean systems were the main or only option of large commercial information providers for three decades until the early 1990s, approximately, they note, the arrival of the World Wide Web. They give the reason those systems went beyond AND, OR and NOT: a strict Boolean expression with an unordered result set is too limited for many information needs, so the systems added operators such as proximity, which requires terms to occur within a number of words of each other or in the same sentence or paragraph.

One research answer was to grade the match itself. Salton, Fox and Wu (1983) begin from two problems of Boolean processing, as their abstract states them: "the amount of output" is "difficult to control", and the retrieved items are not ranked. They introduced an extended Boolean system that, in their abstract's account, keeps the query structure of Boolean retrieval while allowing weighted terms in queries and documents, and ranks the output "in strict similarity order with the user queries"; their laboratory tests indicated better retrieval than either the Boolean or the vector processing system. [[boolean-search-in-practice|Boolean Search in Practice]] derives the p-norm on which the system rests and ranks five documents with it. Manning, Raghavan and Schütze (2008, §7.3, p. 148) note that p-norms can combine Boolean and vector space queries, and add that they "know of no system that makes use of this fact."

Ranked free-text search did reach the professional services, beside Boolean search rather than in place of it. On a subcollection of Westlaw, Turtle (1994) found that free-text queries produced better results than Boolean queries prepared by Westlaw's own reference librarians for the majority of the information needs in his experiments. Westlaw had added ranked natural-language search in 1992, yet in 2005 Boolean search was still its default, and in 2007 the majority of law librarians "still seem to recommend" it for high-recall searches (Manning, Raghavan and Schütze, 2008, §1.4, p. 15, in and after Example 1.1).

## Misreadings of AND, NOT and precedence

Three misreadings of Boolean queries are common enough to name, and each is settled on the six plays.

**Example (AND narrows the result, OR widens it).** In a query, AND requires both terms and shrinks the result, while OR accepts either and grows it. Everyday speech blurs the two: "plays about Brutus and Caesar" may mean plays about either man. On the six plays, `Brutus AND Caesar` matches three plays and `Brutus OR Caesar` five.

**Example (NOT is relative to the whole collection).** `NOT Calpurnia` alone matches five of the six plays, including *The Tempest*, which contains none of the other names. A NOT is useful as a restriction on something already selected, as in `Brutus AND NOT Calpurnia`. Computing the complement first would produce a set nearly as large as the collection whenever the excluded term is rare, so `X AND NOT Y` is evaluated as a difference of two postings lists instead, as [[postings-intersection|Intersecting Postings Lists]] shows.

**Example (precedence is a convention).** `Brutus OR Caesar AND Calpurnia` has two readings, and on the six plays they differ. If AND binds more tightly than OR, the query means `Brutus OR (Caesar AND Calpurnia)`: the rows give `110100` OR `010000`, which is `110100`, three plays (*Antony and Cleopatra*, *Julius Caesar* and *Hamlet*). If OR binds more tightly, it means `(Brutus OR Caesar) AND Calpurnia`: `110111` AND `010000` is `010000`, *Julius Caesar* alone. Systems choose differently. This site's search box binds NOT most tightly, then AND, then OR (`app/query.py`), while in Westlaw's query language the disjunction, written as a space between words, is the tightest-binding operator (Manning, Raghavan and Schütze, 2008, §1.4, Example 1.1, p. 15). Parentheses remove the doubt, and [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]] shows how a parser settles it.

## Boolean conditions inside ranked search

The two defaults that Manning, Raghavan and Schütze (2008, §7.3, p. 148) describe for a free-text query are both Boolean conditions: classically, at least one of the query terms had to be present in a retrieved document, an OR, while web search engines such as Google popularized the reading of a typed query as a conjunction that retrieves only documents containing all or most of its terms. Either way, on this page's reading, a set operation on postings chooses the documents that the ranking then orders. The same section gives the asymmetry between the two kinds of index: an index built for vector space ranking can answer Boolean queries, as long as a term's weight is nonzero wherever it occurs, but a Boolean index keeps no weights and cannot rank.

Explicit operators survive at the edges. Web search engines added at least partial implementations of popular extended Boolean operators, phrase search above all; Manning, Raghavan and Schütze (2008, §1.4, p. 16) add that these options are liked by expert searchers and little used by most people. This site's search box works the same way. A query without operators is free text, in which any word may match, and its full results are ranked by fusing BM25F with a dense ranking (`app/hybrid.py`). A query with AND, OR, NOT or parentheses is parsed and evaluated as a Boolean expression (`app/query.py`), and so is ranked by BM25F alone; so is a free-text query with a quoted phrase, `+word` or `-word`, conditions that every result must satisfy. [[boolean-search-in-practice|Boolean Search in Practice]] describes the clause kinds of Lucene, in which an exact filter and a ranked preference sit in one query, and the implicit AND of web search. The [[vector-space-model|vector space model]] takes up the alternative: a graded score for every document.

## Terms used on this page

- **Boolean retrieval model**: a model in which a query is a Boolean expression of terms and a document, represented as the set of its terms, is retrieved exactly when it satisfies the expression.
- **Postings** of a term: the set of documents that contain it, stored as a sorted list of docIDs ([[inverted-index|The Inverted Index]]).
- **Bit vector**: a row of the incidence matrix, one bit per document, set where the document contains the term.
- **Parametric index**: an index over a metadata field, such as a date, used to restrict a query to the documents with a given value.
- **Region**: the set of documents with one combination of *contains* and *does not contain* for the query's terms.
- **Conjunctive normal form (CNF)**: an AND of clauses, each an OR of terms or negated terms.
- **Disjunctive normal form (DNF)**: an OR of clauses, each an AND of terms or negated terms.
- **Precision** and **recall**: the share of retrieved documents that are relevant, and the share of relevant documents that are retrieved ([[precision-and-recall|Precision and Recall]]).
- **Extended Boolean model**: a model that keeps the structure of a Boolean query and grades how well a document satisfies it, such as the p-norm model of Salton, Fox and Wu (1983).

## Worked problems

Problem 1 is posed here on the six plays. Problem 2 is adapted from Manning, Raghavan and Schütze (2008), Exercises 1.5 and 1.6, with a new query evaluated on the six plays. The rows used are *Antony* `110001`, *Brutus* `110100`, *Caesar* `110111`, *Calpurnia* `010000` and *Cleopatra* `100000`, with the plays in the order *Antony and Cleopatra*, *Julius Caesar*, *The Tempest*, *Hamlet*, *Othello*, *Macbeth*.

**Problem 1 (the results a query can return).** The six plays have $2^6 = 64$ subsets. How many of them can be the result of a query that uses only the terms *Brutus*, *Caesar* and *Calpurnia*? How many of the 256 logically different queries return each of those results?

*Solution.* Sixteen subsets can be returned, each by sixteen queries. A query selects a set of the eight regions of the Venn diagram, and its result is the set of plays in the selected regions. By the table of regions, only four regions hold any plays:

- *Julius Caesar* (all three terms);
- *Antony and Cleopatra* and *Hamlet* (*Brutus* and *Caesar* only);
- *Othello* and *Macbeth* (*Caesar* only);
- *The Tempest* (none of the three).

A result is therefore a union of some of these four groups, and there are $2^4 = 16$ such unions. The other $64 - 16 = 48$ subsets cannot be retrieved by any query on these terms, because each of them splits one of the two-play groups. Two queries return the same result exactly when they select the same occupied regions and differ only on the four empty ones, so each result comes from $2^4 = 16$ of the 256 queries, and $16 \times 16 = 256$. The script confirms the count of 16 by running through all 256 subsets of regions.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercises 1.5 and 1.6).** Evaluate `(Antony OR Brutus) AND NOT (Calpurnia OR Cleopatra)` on the six plays. Rewrite it in disjunctive normal form, evaluate that, and compare the number of bitwise operations. Does the comparison depend on the collection?

*Solution.* The result is *Hamlet* and *Macbeth*. Working from the inside out:

```text
Antony OR Brutus              110101
Calpurnia OR Cleopatra        110000
NOT (Calpurnia OR Cleopatra)  001111
result                        000101
```

The 1s are in positions 4 and 6, *Hamlet* and *Macbeth*.

For the DNF, De Morgan's law turns `NOT (Calpurnia OR Cleopatra)` into `NOT Calpurnia AND NOT Cleopatra`, and the distributive law spreads the AND over `Antony OR Brutus`:

```text
(Antony AND NOT Calpurnia AND NOT Cleopatra) OR (Brutus AND NOT Calpurnia AND NOT Cleopatra)

Antony AND NOT Calpurnia AND NOT Cleopatra    000001
Brutus AND NOT Calpurnia AND NOT Cleopatra    000100
OR of the two                                 000101
```

Each clause contributes one play, *Macbeth* from the first and *Hamlet* from the second, and their OR is the same answer, as it must be. The original form takes four operations: two ORs, one NOT and one AND. The DNF uses both negations in both clauses. Written out as two separate clauses, with each complement computed once and reused, it takes two NOTs, four ANDs and one OR, seven operations. Sharing the common part `NOT Calpurnia AND NOT Cleopatra` brings it to six, still more than four. On bit vectors the comparison depends only on the form of the query, so it holds on any collection. On postings lists the time of each operation also depends on the lengths of the lists, which depend on the words and the collection, so the operation count alone does not settle which form is faster there; [[boolean-query-optimization|Optimizing Boolean Queries]] treats those costs.

## A set of terms decides membership, not degree

A Boolean query sees a document only as the set of terms it contains. Everything this page has found follows from that. The answer is exact, repeatable and explained term by term, because nothing but term membership enters it; a single row can be kept as a filter and applied with one AND; and no query on three terms can separate *Othello* from *Macbeth*, because each contains *Caesar* and neither of the other two. The same reduction is the model's limit. It cannot say that one match is better than another, so AND and OR swing between too few results and too many, a single *Calpurnia* removes a play, and *Hamlet* satisfies a query about Brutus and Caesar on the strength of one remembered role. Extended Boolean models keep the structure of the query and replace its yes-or-no decision with a degree, and ranked models replace it with a score.

The pages that follow take the model further. [[postings-intersection|Intersecting Postings Lists]] computes AND, OR and AND NOT on sorted lists in one pass and proves the costs, and [[skip-pointers|Skip Pointers]] lets the merge jump over entries that cannot match. [[boolean-query-optimization|Optimizing Boolean Queries]] orders the terms and clauses of a query by document frequency. [[phrase-queries|Phrase and Proximity Queries]] adds word positions to the index, so that a query can ask for words in order or near each other, as the proximity operators of commercial Boolean systems do. [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]] turns a query string into the tree that is evaluated. [[boolean-search-in-practice|Boolean Search in Practice]] shows professional query languages, the evidence comparing Boolean and ranked search, and the p-norm that grades a Boolean match, and the [[vector-space-model|vector space model]] ranks every document by a graded score.

## References

- Blair, D. C., and Maron, M. E. (1985). An evaluation of retrieval effectiveness for a full-text document-retrieval system. *Communications of the ACM*, 28(3), 289–299.
- Chambi, S., Lemire, D., Kaser, O., and Godin, R. (2016). Better bitmap performance with Roaring bitmaps. *Software: Practice and Experience*, 46(5), 709–719. Authors' preprint (arXiv:1402.6407v10); sections follow it.
- Culpepper, J. S., and Moffat, A. (2010). Efficient set intersection for inverted indexing. *ACM Transactions on Information Systems*, 29(1), article 1. Cited from Lemire, Boytsov and Kurz (2016).
- Lee, W. C., and Fox, E. A. (1988). Experimental comparison of schemes for interpreting Boolean queries. Technical report TR-88-27, Computer Science, Virginia Polytechnic Institute and State University. Cited from Manning, Raghavan and Schütze (2008).
- Lemire, D., Boytsov, L., and Kurz, N. (2016). SIMD compression and the intersection of sorted integers. *Software: Practice and Experience*, 46(6), 723–749. Authors' preprint (arXiv:1401.6399v11); sections follow it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §§1.1–1.5 (pp. 3–17, including Exercises 1.5 and 1.6), the introduction to chapter 6 and §6.1 (pp. 109–110), and §7.3 (pp. 147–148). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Mooers, C. (1961). From a point of view of mathematical etc. techniques. In R. A. Fairthorne (Ed.), *Towards Information Retrieval*, xvii–xxiii. Butterworths. Cited from Manning, Raghavan and Schütze (2008).
- Salton, G., Fox, E. A., and Wu, H. (1983). Extended Boolean information retrieval. *Communications of the ACM*, 26(11), 1022–1036. Abstract only, from the technical report version (Cornell University, TR 82-511, 1982).
- Turtle, H. (1994). Natural language vs. Boolean query evaluation: A comparison of retrieval performance. In *Proceedings of SIGIR 1994*, 212–220. Cited from Manning, Raghavan and Schütze (2008).
