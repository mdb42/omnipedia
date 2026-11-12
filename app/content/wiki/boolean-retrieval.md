---
title: Boolean Retrieval
summary: Exact-match retrieval with AND, OR, and NOT. The Boolean model, intersecting postings lists, skip pointers, query optimization, phrase and proximity queries with positional indexes, parsing query expressions, and where Boolean search is still used.
tags: information retrieval, Boolean retrieval, query processing
type: topic
course: csc-790
---

At the end of [[text-processing-and-indexing|Text Processing and Indexing]], the four Arctic sentences had an index, and `seabird AND warm` returned document 2 by intersecting two short lists. Which of Shakespeare's plays mention *Brutus* and *Caesar* but not *Calpurnia*? Which court opinions discuss a host's liability for a drunk guest? Each is a question about which documents satisfy a logical condition. How does a system answer such questions exactly, and fast, over millions of documents?

**Boolean retrieval** answers them. A query is a logical expression of terms joined by AND, OR, and NOT, and a document is retrieved if and only if it satisfies the expression. There are no scores and no ranking, only a set of matching documents. It is the oldest retrieval model still in everyday use, and the simplest. It was the basis of the first large commercial search services. Its precision and predictability keep it in use wherever searchers must control exactly what is retrieved:

- legal research and patent searching;
- systematic reviews of the medical literature;
- the filters on nearly every product search page.

This topic is also where the [[inverted-index|inverted index]] is first put to work. Answering a Boolean query is a matter of combining postings lists, and ranked retrieval gathers its candidate documents with the same algorithms. Positional indexes, introduced here for phrase queries, also supply the proximity features that later ranking functions use.

First the topic defines the model and works queries by hand on six of Shakespeare's plays. Then it makes the set operations fast, extends the index with word positions, and turns query strings into trees. Finally it looks at where Boolean search is used today, and at its limit: a Boolean query tends to retrieve either too many documents or too few. The [[vector-space-model|vector space model]], the next topic, replaces the yes-or-no decision with a graded score.

## Articles

### The model

- [[boolean-model|The Boolean retrieval model]]: when does a document satisfy a query? Queries as logical expressions and documents as sets of terms, evaluation with the incidence matrix worked row by row, queries as regions of a Venn diagram, normal forms and their exponential blow-up, and the strengths and weaknesses of exact matching.

### Processing queries

- [[postings-intersection|Intersecting postings lists]]: how are two sorted lists combined in one pass? The linear merge for AND, the corresponding merges for OR and AND NOT, their costs, and intersection by binary or galloping search when one list is much shorter, measured against the merge.
- [[skip-pointers|Skip pointers]]: can an intersection jump over entries that cannot match? Shortcuts stored in postings lists, the square-root rule for placing them derived as a cost trade-off and tested by experiment, and skipping in compressed indexes.
- [[boolean-query-optimization|Optimizing Boolean queries]]: in what order should a query's terms be combined? Processing terms by increasing document frequency, estimating the size of OR clauses on a real collection, where to apply NOT, rewriting queries with Boolean identities, and every plan for a three-term query measured.
- [[phrase-queries|Phrase and proximity queries]]: how can an index tell *warming climate* from *climate warms*? Biword indexes and their false positives, positional indexes, and the positional merge and window algorithms traced on positions.
- [[parsing-boolean-queries|Parsing and evaluating Boolean queries]]: how does a query string become something an index can evaluate? A grammar with operator precedence, a recursive-descent parser traced call by call, query trees, the parser behind this site's search box, and lessons from my course assignment.

### In practice

- [[boolean-search-in-practice|Boolean search in practice]]: who still writes Boolean queries, and how has the model been extended? Professional query languages, the evidence comparing Boolean and ranked search, extended Boolean models that grade matches, and the implicit AND of web search.

## Related topics

- [[inverted-index|The inverted index]] and [[index-compression|index compression]] describe the structures these algorithms operate on.
- [[search-in-professional-domains|Search in professional domains]] explains why lawyers, patent examiners, and systematic reviewers continue to prefer Boolean queries.
- [[vector-space-model|The vector space model]] introduces ranked retrieval.

## Course materials

My Boolean query processor for the course is [HW02 on GitHub](https://github.com/mdb42/information-retrieval/tree/main/HW02). It parses queries with AND, OR, NOT, and parentheses, evaluates them against an extended version of the HW01 inverted index, and orders the matching documents by TF-IDF.

## References

- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, section 7.1. Addison-Wesley.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 1 and sections 2.3–2.4. Cambridge University Press.
