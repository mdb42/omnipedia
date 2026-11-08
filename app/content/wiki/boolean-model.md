---
title: The Boolean Retrieval Model
summary: Retrieval as exact logical matching. Documents as sets of terms, queries as expressions in AND, OR, and NOT, evaluation with the incidence matrix, normal forms, and why the model's precision and predictability come with the problem of too many or too few results.
tags: information retrieval, Boolean retrieval, retrieval models
topic: boolean-retrieval
---

Which of Shakespeare's plays contain *Brutus* and *Caesar* but not *Calpurnia*? Written as a query, the question is

```text
Brutus AND Caesar AND NOT Calpurnia
```

and the answer is a set of plays, every one of which satisfies the condition exactly. There is no "best" match and no ranking, and a play that mentions *Calpurnia* once in passing is excluded as firmly as one about her. This is the **Boolean retrieval model**, the first model in the course and the one that large commercial search services offered as their main or only option for three decades, until the early 1990s (Manning, Raghavan, and Schütze, 2008, §1.4). This article defines the model and its evaluation, then explains why its exactness is both its main strength and its main weakness.

## The model

The model has three parts.

**Documents are sets of terms.** A document is represented only by which index terms it contains. How often a term occurs, where it occurs, and how long the document is are all ignored.

**Queries are Boolean expressions.** Terms are combined with three operators:

- `A AND B` matches documents that contain both $A$ and $B$;
- `A OR B` matches documents that contain $A$, $B$, or both;
- `NOT A` matches documents that do not contain $A$.

Parentheses group subexpressions, as in `(Brutus OR Cassius) AND Caesar`.

**Retrieval is satisfaction.** A document is retrieved if and only if the query expression is true when each term is replaced by *true* or *false* according to whether the document contains it.

Because each term corresponds to the set of documents containing it, the operators correspond exactly to set operations. AND is intersection, OR is union, and NOT is the complement with respect to the whole collection. The result of any query is therefore a set built from the postings lists of its terms by intersection, union, and difference, and the algorithms for computing those operations efficiently are the subject of [[postings-intersection|intersecting postings lists]].

## Evaluating a query with the incidence matrix

The [[inverted-index|term-document incidence matrix]] makes the correspondence concrete. Each term's row is a bit vector with one bit per document. For six plays, ordered *Antony and Cleopatra*, *Julius Caesar*, *The Tempest*, *Hamlet*, *Othello*, *Macbeth*, the rows needed for the query are

| Term | Bit vector |
|---|---|
| Brutus | `110100` |
| Caesar | `110111` |
| Calpurnia | `010000` |

NOT complements a vector, and AND and OR become bitwise operations:

```text
Brutus              110100
Caesar              110111
NOT Calpurnia       101111
AND of all three    100100
```

The 1s in positions 1 and 4 give the answer: *Antony and Cleopatra* and *Hamlet*. *Julius Caesar* contains all three names and is excluded by the NOT. The answer may be surprising, which shows how a Boolean system interprets a query: *Hamlet* is retrieved because Polonius mentions having once played Julius Caesar and been killed by Brutus, not because the play concerns either man. The system reports which documents satisfy the expression, not which are about the subject.

Bitwise evaluation is fast, but as the [[inverted-index|inverted index]] article explains, the matrix is far too large and sparse to store for a real collection. Practical systems evaluate the same set operations on sorted postings lists instead.

## Normal forms

Any Boolean expression can be rewritten in two standard shapes. A **conjunctive normal form** (CNF) query is an AND of OR clauses:

```text
(car OR automobile OR vehicle) AND (insurance OR coverage) AND NOT motorcycle
```

A **disjunctive normal form** (DNF) query is an OR of AND clauses. CNF is the natural form for how expert searchers write queries. Each OR clause gathers the synonyms and variants for one concept of the information need, and the ANDs require every concept to be present. It is also convenient for evaluation, because each clause can be computed once and the clauses intersected in an efficient order, as described in [[boolean-query-optimization|optimizing Boolean queries]]. Converting an arbitrary expression to either normal form can make it exponentially longer, so systems usually evaluate the expression as written, as a tree (see [[parsing-boolean-queries|parsing and evaluating Boolean queries]]).

## Strengths

The Boolean model persisted in commercial systems for decades, and it remains the default for many professional searchers, for these reasons:

- **Control.** The searcher states exactly which documents qualify. Nothing is retrieved for reasons the searcher cannot see.
- **Predictability and reproducibility.** The same query on the same collection always returns the same set. A systematic review can report its search and others can rerun it, as described in [[search-in-professional-domains|search in professional domains]].
- **Explainability.** Every retrieved document can be justified by pointing at the terms that satisfied the query.
- **Efficiency.** Set operations on sorted lists are fast and need only document identifiers in the index, not frequencies or positions.
- **Natural fit for structured conditions.** Restrictions such as a date range, a document type, or a jurisdiction are exact conditions, and search engines apply them as Boolean filters, even when it ranks the text matches.

## Weaknesses

The same exactness creates the model's characteristic problems (Manning, Raghavan, and Schütze, 2008, §1.4).

**Feast or famine.** Boolean queries tend to return either too many results or too few. A query of a few terms joined by AND may match nothing, and relaxing one AND to an OR may match thousands. Because there is no ranking, a large result set must be read in arbitrary order, and the searcher's only remedy is to add terms until the set is small enough. Finding a query that returns a manageable number of relevant documents takes skill and repeated attempts.

**No degrees of match.** A document that satisfies four of five ANDed conditions is excluded as completely as one that satisfies none. A document that contains a query term once is treated the same as one that contains it fifty times.

**All terms count equally.** There is no way to say that one concept matters more than another, except by making it mandatory.

**NOT removes relevant documents.** A document that mentions an excluded term once, in passing, is lost, even if it is otherwise the best match.

**Satisfaction is not relevance.** As the *Hamlet* example shows, a document can satisfy a query without being about its subject, and a relevant document that uses different words fails it. The Boolean model does nothing about the [[what-is-information-retrieval|vocabulary mismatch problem]] beyond what the searcher builds into OR clauses.

William Cooper (1988) argued that these problems are inherent in the model rather than defects of particular systems. Relevance comes in degrees and depends on many weak pieces of evidence, while Boolean logic deals only in strict yes-or-no conditions. Blair and Maron's study of a legal Boolean system, described in [[search-in-professional-domains|search in professional domains]], showed the practical consequence: expert searchers believed they had found most relevant documents while actually finding about a fifth of them.

## The Boolean model inside ranked systems

The model did not disappear when ranked retrieval replaced it as the default. It survives in three roles:

1. **Candidate selection.** Ranked systems first gather candidate documents from the postings of the query terms, then score only those candidates. Web search engines typically require all the terms, an implicit AND, while many other engines accept documents containing any of them, an OR, and rely on ranking to order them. Either way, the operations of this topic produce the candidate set.
2. **Filters and facets.** Structured restrictions are applied exactly, as Boolean conditions on fields.
3. **Explicit operators.** Quotation marks, minus signs, and advanced-search forms on web search engines are Boolean and phrase operators offered to users who want control.

[[boolean-search-in-practice|Boolean search in practice]] describes these uses, and the [[vector-space-model|vector space model]] takes up the alternative: a graded score that ranks every document by how well it matches.

## References

- Blair, D. C., and Maron, M. E. (1985). An evaluation of retrieval effectiveness for a full-text document-retrieval system. *Communications of the ACM*, 28(3), 289–299.
- Cooper, W. S. (1988). Getting beyond Boole. *Information Processing and Management*, 24(3), 243–248.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 1.1, 1.3, and 1.4. Cambridge University Press.
