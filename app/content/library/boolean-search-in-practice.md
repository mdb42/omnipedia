---
title: Boolean Search in Practice
summary: How exact Boolean search is used and extended outside the textbook model. Westlaw's terms-and-connectors language, read operator by operator on a query about a host's liability for a drunk guest; the evidence comparing expert Boolean queries with ranked natural-language search (Turtle, 1994) and what exact queries miss; the p-norm model of Salton, Fox and Wu, derived from distances in the unit square, its limits proved, five documents ranked at several values of p, and their experiments; Lucene's required, filter, prohibited and optional clauses; and the default conjunction of web search and its relaxations. Worked problems on a truncated query, p-norm rankings with and without query weights, and clause-based queries.
tags: information retrieval, Boolean retrieval, legal search, web search
parent: boolean-retrieval
---

Legal services such as Westlaw extend Boolean queries with truncation (`liab!`), proximity (`/s`, `/p`), fields and phrases; trained searchers keep them because what they retrieve can be stated exactly. In Turtle's (1994) Westlaw experiments, ranked natural-language queries beat expert Boolean queries on average. In Blair and Maron's (1985) study, searches accepted as finding over 75 percent of relevant documents averaged at most 20 percent recall. The p-norm model (Salton, Fox and Wu, 1983) grades Boolean matches: AND and OR both average the weights at $p = 1$ and tend to minimum and maximum as $p$ grows. On three small collections it beat strict Boolean retrieval. Lucene and web search keep Boolean logic as a filter and rank within it. Limits: few comparative studies, small collections, and little published detail on web engines.

Legal research services have long let their users write exact queries. A lawyer looking for court opinions on whether a host is liable for injuries caused by a drunk guest can type `host! /p (responsib! liab!) /p (intoxicat! drunk!) /p guest` into Westlaw. Manning, Raghavan and Schütze (2008, §1.4, Example 1.1, p. 15) give this query for "[c]ases about a host's responsibility for drunk guests", as one of three examples of Westlaw's Boolean search, which the service calls "Terms and Connectors". In 2005 it was still Westlaw's default and used by a large percentage of its users, although ranked natural-language search had been added in 1992 (same page). Every condition in the query is the searcher's, and every case it returns can be explained by the words that matched.

**Boolean search in practice** is the use of exact-match retrieval outside the textbook model of [[boolean-model|The Boolean Retrieval Model]]: in professional query languages, which add operators for word stems, proximity and document fields, and inside ranked engines, which keep a Boolean condition to decide which documents may be returned. It matters because the two uses answer the model's two weaknesses differently. A strict Boolean query returns an unordered set whose size is hard to control, and a document with all but one of the query's terms counts for no more than one with none (Salton, Fox and Wu, 1983, report p. 3). Professional languages accept those costs for control. Ranked engines keep the condition and add an order.

This page assumes [[boolean-model|The Boolean Retrieval Model]], [[phrase-queries|Phrase and Proximity Queries]] for how sentence and paragraph operators are evaluated, and [[wildcard-queries|Wildcard Queries]] for truncation. [[search-in-professional-domains|Search in Professional Domains]] is the home of professional search and of Blair and Maron's study; this page links to it rather than repeating it. This page is the home of the p-norm model and of Lucene's clause kinds. It follows Manning, Raghavan and Schütze (2008, §1.4, §§7.2.3–7.3), the technical report of Salton, Fox and Wu (1983), and Lucene's documentation and source at version 10.0.0. The p-norm scores come from `tools/experiments/boolean/pnorm.py`.

## Reading a terms-and-connectors query

The host-liability query is a Boolean query in four concepts, each written as a set of variants, with every AND tightened to a paragraph:

```text
host! /p (responsib! liab!) /p (intoxicat! drunk!) /p guest
```

Three rules of Westlaw's syntax, as Manning, Raghavan and Schütze (2008, §1.4, p. 15) report them, are enough to read it. A space between words means OR, and it binds more tightly than any other operator. The exclamation mark truncates a word, so `liab!` matches every word that begins with *liab*. `/s`, `/p` and `/k` require their operands in the same sentence, in the same paragraph, or within $k$ words; `&` is AND, and double quotes ask for a phrase.

| Part | Meaning |
|---|---|
| `host!` | any word beginning *host*: host, hosts, hosted, and also hostage and hostile |
| `/p` | the terms on either side must occur in the same paragraph |
| `(responsib! liab!)` | *responsib-* OR *liab-*: responsible, responsibility, liable, liability |
| `(intoxicat! drunk!)` | *intoxicat-* OR *drunk-*: intoxicated, intoxication, drunk, drunken |
| `guest` | the word *guest* |

The truncation `host!` accepts *hostage* and *hostile* too. The paragraph conditions decide what that costs: a passage about a hostage is retrieved only if the same paragraph also has a liability word, an intoxication word and *guest*.

Without the paragraph conditions the query is `host* AND (responsib* OR liab*) AND (intoxicat* OR drunk*) AND guest`, an AND of OR clauses. That is a query in [[boolean-model|conjunctive normal form]], one OR clause per concept gathering its variants. Each `/p` then tightens one AND to co-occurrence within a paragraph. Evaluating it needs a [[phrase-queries|positional index]] that also records paragraph numbers.

**Example (a case the paragraph operator rejects).** A case uses *host* and *guest* only in its opening paragraph and discusses intoxication and liability only in a later one. The query above does not retrieve it, because *host* never shares a paragraph with a liability word, so the first `/p` already fails. With AND in place of each `/p`, the query would retrieve it. [[phrase-queries|Phrase and Proximity Queries]] evaluates `/s` and `/p` on positions step by step.

The same source gives two more Westlaw queries (§1.4, p. 15). For "[i]nformation on the legal theories involved in preventing the disclosure of trade secrets by employees formerly employed by a competing company":

```text
"trade secret" /s disclos! /s prevent /s employe!
```

and for "[r]equirements for disabled people to be able to access a workplace":

```text
disab! /p access! /s work-site work-place (employment /3 place)
```

In the second, `work-site` matches *worksite*, *work-site* and *work site*, and the space before `work-place` is an OR, so the last operand is any of three ways to say *workplace* (same page). Submitted Westlaw queries average about ten words, Manning and colleagues report, and expert queries are "incrementally developed until they obtain what look to be good results to the user" (p. 15).

Each operator is a condition a document either meets or fails, and each needs the index to have recorded something.

| Operator | Condition on a document | What the index must record |
|---|---|---|
| Truncation, `employe!` | contains some word with that prefix | a dictionary searchable by prefix |
| Proximity, `/3` | two terms within three words | word positions |
| Sentence and paragraph, `/s`, `/p` | two terms in the same sentence or paragraph | positions with sentence and paragraph numbers |
| Field, such as a case's title or judge | a term in a named part of the document | which field each occurrence is in |
| Phrase, `"trade secret"` | the words consecutive and in order | word positions |

Truncation puts the searcher in control of conflation in place of a [[stemming-and-lemmatization|stemmer]], and the control is exact. `employe!` matches *employee*, *employees*, *employer* and *employed*. It does not match *employment*, whose seventh letter is *m*, not *e*; the shorter `employ!` takes in all five. The system answers a truncated term through the dictionary. A search tree on the dictionary enumerates every term with the prefix, and the system takes the union of their postings lists (Manning, Raghavan and Schütze, 2008, §3.2, pp. 51–52). [[wildcard-queries|Wildcard Queries]] works that lookup and the indexes for other patterns.

A query of this kind records what was searched, so it can be reported, checked by a second searcher and run again. It does not record what it missed. [[search-in-professional-domains|Search in Professional Domains]] follows that gap through law, medicine and patents.

## What expert Boolean queries achieve against ranked search

Few studies have compared expert Boolean queries directly with ranked retrieval, and the main one favors ranking.

Within Westlaw, a Boolean result is not left unordered. Manning, Raghavan and Schütze (2008, §1.4, p. 15) note that some domains allow an effective way to rank within a Boolean model: Westlaw returns the matching documents in reverse chronological order, newest first, "which is in practice quite effective". The query decides which cases qualify, and the date decides which come first. They also report that in 2007 the majority of law librarians "still seem to recommend terms and connectors for high recall searches", and that most legal users think the operators give them greater control.

Howard Turtle, then a researcher at Westlaw, put the two kinds of query side by side (Turtle, 1994). His abstract reports that "on average a current generation natural language system provides better retrieval performance than expert searchers using a Boolean retrieval system when searching full-text legal materials". Manning and colleagues (§1.4, p. 15) describe the experiments as run on a Westlaw subcollection, with Boolean queries prepared by Westlaw's own reference librarians, and report that free-text queries did better for the majority of the information needs. Locke and Zuccon's (2022, §5.1, pp. 15–16) survey of case law retrieval gives the details. There were two internal Westlaw collections, of 12,000 and 410,000 documents, and 44 queries, evaluated by precision in the top 20 results and by recall.

| Collection | Measure | Boolean | Natural language |
|---|---|---|---|
| 12,000 documents | precision at 20 | 0.423 | 0.57 |
| 12,000 documents | recall | 0.244 | 0.329 |
| 410,000 documents | precision at 20 | 0.611 | 0.759 |
| 410,000 documents | recall | 0.217 | 0.269 |

The figures are as Locke and Zuccon report them, with no variance or significance test given. On both collections and both measures the natural-language queries scored higher. Locke and Zuccon record two reservations. The cutoff of 20 follows Turtle's suggestion that lawyers examine about the first 20 results before reformulating, which, they suggest, may be a low depth for a recall-oriented task. And the comparison was uneven in the Boolean searchers' favor: the natural-language queries were fixed, while the Boolean searchers could take as long as they felt necessary, and their queries still did worse. The collections were data internal to Westlaw, used in its commercial system; the smaller had complete relevance judgments (Locke and Zuccon, 2022, footnote 14). In Locke and Zuccon's view the study is the most comprehensive evaluation of Boolean methods for case law retrieval and, apart from studies run from outside commercial systems, in essence the only one.

The research community had found ranking better for decades before Turtle's study. Sanderson and Croft (2012, "1960s") write that "despite researchers' consistent demonstration that ranked retrieval was a superior technique, almost all commercial searching systems used Boolean search", until the early to mid-1990s brought Westlaw's natural-language system, WIN, and the web engines.

Blair and Maron's (1985) study shows a different cost of exactness, one that the comparison above does not measure. In a full-text litigation system, paralegals searched for two lawyers until each lawyer stated in writing that more than 75 percent of the relevant documents had been retrieved (section "Conduct of the test"). The authors then estimated, by sampling the unretrieved documents, that recall averaged 20 percent over 40 requests, a figure they describe as a maximum (pp. 292–293). The searchers could state exactly what they had searched for, and nothing in their results showed what they had missed. [[search-in-professional-domains|Search in Professional Domains]] works through the study and its causes.

Manning and colleagues (§1.4, p. 15) explain the persistence of Boolean search by control: a document either matches or it does not, which gives "greater control and transparency over what is retrieved". They add that this does not make Boolean queries more effective, and they name the general difficulty: AND tends to give high precision and low recall, OR the reverse, and it is "difficult or impossible to find a satisfactory middle ground". There are two ways to look for one: grade the match itself, or keep the match exact and rank what it admits.

## Grading a Boolean match: the p-norm model

Strict Boolean evaluation gives a document one of two values, and both of its extremes discard information. Salton, Fox and Wu (1983, report p. 3) put the problem in one pair of cases. For `A OR B OR ... OR Z`, a document with one of the terms counts exactly as much as one with all of them. For `A AND B AND ... AND Z`, a document with all but one of the terms is as useless as one with none.

Take two-term queries over five documents A to E, each with a weight between 0 and 1 for each term, such as a normalized term frequency. Document C has the first term fully ($w_1 = 1$) and lacks the second ($w_2 = 0$). Strict AND rejects it as firmly as a document with neither term, and strict OR ranks it level with a document that has both.

**Fuzzy sets.** One remedy keeps Boolean structure and lets the weights through. In the standard fuzzy-set model, as Salton, Fox and Wu (1983) describe it (report p. 5), a document scores the maximum of its two weights for `A OR B`, the minimum for `A AND B`, and one minus the weight for `NOT A`. With weights of 0 and 1 this is exactly Boolean retrieval. But the score of a document then depends only on its lowest weight for AND and its highest for OR, so the model discriminates among retrieved documents, in their words, "nearly to the same extent" as the Boolean system: for AND, a document with weights 0.6 and 0.6 ties with one with 0.6 and 1.0.

**Distances in the unit square.** Salton, Fox and Wu's own remedy starts from a picture (report pp. 6–7). With two terms, each document is a point $(w_1, w_2)$ in the unit square. For an AND query the ideal point is $(1, 1)$, where both terms are present, so a document should score higher the closer it is to that corner. For an OR query the point to avoid is $(0, 0)$, where both are absent, so a document should score higher the farther it is from that corner. Dividing the Euclidean distances by $\sqrt{2}$, the largest possible, gives scores between 0 and 1:

$$\mathrm{sim}_{\mathrm{OR}} = \sqrt{\frac{w_1^2 + w_2^2}{2}}, \qquad \mathrm{sim}_{\mathrm{AND}} = 1 - \sqrt{\frac{(1 - w_1)^2 + (1 - w_2)^2}{2}}.$$

For C, the OR score is $\sqrt{1/2} \approx 0.707$ and the AND score $1 - \sqrt{1/2} \approx 0.293$, against 1 and 0 under strict Boolean retrieval. A single term present is worth less than both for OR and more than neither for AND (report p. 7).

**The p-norm.** Replacing the Euclidean distance by the distance of order $p$ gives a family of operators (report pp. 9–10). For term weights $w_1, \dots, w_n$ in $[0, 1]$ and a parameter $p \ge 1$, the **p-norm** scores are

$$\mathrm{sim}_{\mathrm{OR}} = \left(\frac{w_1^p + \dots + w_n^p}{n}\right)^{1/p}, \qquad \mathrm{sim}_{\mathrm{AND}} = 1 - \left(\frac{(1 - w_1)^p + \dots + (1 - w_n)^p}{n}\right)^{1/p}.$$

The OR score is a generalized mean of the weights. The AND score is one minus the same mean of the shortfalls $1 - w_i$, how far each term is from fully present. The parameter $p$ sets how strongly the mean attends to its largest value: the best-matched term for OR, the worst-matched for AND. For document C:

| $p$ | AND score | OR score |
|---|---|---|
| 1 | 0.500 | 0.500 |
| 2 | 0.293 | 0.707 |
| 5 | 0.129 | 0.871 |
| 50 | 0.014 | 0.986 |

At $p = 1$ AND and OR are the same, both the average of the weights, which is the inner product of the vector space model with equal query weights (report pp. 10–11). As $p$ grows, AND approaches the strict Boolean answer of 0 for a document missing a term, and OR approaches 1 for a document containing any term. In the limit, the p-norm operators become exactly the minimum and maximum of the fuzzy-set model; with weights of 0 and 1 they are strict Boolean retrieval (report pp. 10–12). Between the two, a document missing one term of a conjunction ranks below one that has both, and above one that has neither.

**The formal version.** The limit follows from a short argument. Let $w_{\max}$ be the largest weight. Every term of the OR sum is at most $w_{\max}^p$, and at least one equals it, so

$$\frac{w_{\max}^p}{n} \le \frac{w_1^p + \dots + w_n^p}{n} \le w_{\max}^p, \qquad\text{hence}\qquad \frac{w_{\max}}{n^{1/p}} \le \mathrm{sim}_{\mathrm{OR}} \le w_{\max}.$$

As $p \to \infty$, $n^{1/p} \to 1$, so $\mathrm{sim}_{\mathrm{OR}} \to w_{\max}$. The AND formula applies the same mean to the shortfalls $1 - w_i$, whose largest value is $1 - w_{\min}$, so $\mathrm{sim}_{\mathrm{AND}} \to 1 - (1 - w_{\min}) = w_{\min}$. Large $p$ makes the mean attend only to the extreme weight, which for AND is the worst-matched term. Salton, Fox and Wu (report p. 13) also state that for every $p$ between 1 and infinity the AND score lies at or below the average of the weights and the OR score at or above it.

### Ranking five documents

The parameter $p$ changes rankings, not only scores. As it grows, a document that matches one term perfectly and the other not at all falls past documents that match both weakly. Take the query `t1 AND t2` and the five documents with these weights:

| Document | $w_1$ | $w_2$ | Strict Boolean | $p = 1$ | $p = 2$ | $p = 5$ | $p = \infty$ |
|---|---|---|---|---|---|---|---|
| A | 1.0 | 1.0 | match | 1.000 | 1.000 | 1.000 | 1.000 |
| B | 0.8 | 0.6 | match | 0.700 | 0.684 | 0.650 | 0.600 |
| C | 1.0 | 0.0 | no match | 0.500 | 0.293 | 0.129 | 0.000 |
| D | 0.5 | 0.5 | match | 0.500 | 0.500 | 0.500 | 0.500 |
| E | 0.3 | 0.2 | match | 0.250 | 0.248 | 0.243 | 0.200 |

Strict Boolean retrieval, treating any positive weight as the term's presence, returns A, B, D and E as an unordered set and drops C, which lacks $t_2$ entirely. The p-norm ranks all five. At $p = 1$, C ties with D: a perfect match on one term and none on the other averages to the same 0.5 as a half match on both. At $p = 2$, C falls below D, and from about $p = 2.44$ on it falls below E as well, a weak match on both terms; the table shows it below E at $p = 5$. The parameter sets how heavily a missing term is penalized, from not at all ($p = 1$) to completely ($p = \infty$).

**Example (equal weights give the same score for every $p$).** Document D, with weight 0.5 on both terms, has an AND score of 0.5 at $p = 50$, as at every other $p$. Both shortfalls are 0.5, so the mean inside the AND formula is $0.5^p$, its $p$-th root is 0.5 for every $p$, and the score is $1 - 0.5 = 0.5$. In general, if every weight equals $w$, the mean of the $p$-th powers of the shortfalls is $(1 - w)^p$, its $p$-th root is $1 - w$, and the AND score is $w$. The OR score is $(w^p)^{1/p} = w$ as well; Salton, Fox and Wu (report p. 13) note the same reduction. That is why D lies on every curve in the figure below.

For `t1 OR t2` the movement is reversed. C rises from 0.500 at $p = 1$ to 0.871 at $p = 5$ and passes B, since one strong match is what OR rewards.

{{figure: pnorm-contours.svg | Curves along which a two-term AND (left) and OR (right) scores exactly 0.5, for p = 1, 2, 5 and infinity, with the five documents placed by their weights. At p = 1 both curves are the same diagonal. As p grows, the AND curve bends toward the corner at (0.5, 0.5), so documents near the axes, such as C, fall below it; the OR curve bends the other way, so C rises above it. D lies on every curve.}}

Points above and to the right of a curve score more than 0.5. P-norm AND rewards balance across terms, and OR rewards the single best term, with $p$ controlling how strongly.

### Query weights

The p-norm model of Salton, Fox and Wu (1983) is more general than the formulas above: each query term can carry a weight of its own, stating its importance relative to the other terms (report p. 10). With query weights $a_1, \dots, a_n$, the two scores become

$$\mathrm{sim}_{\mathrm{OR}} = \left(\frac{a_1^p w_1^p + \dots + a_n^p w_n^p}{a_1^p + \dots + a_n^p}\right)^{1/p}, \qquad \mathrm{sim}_{\mathrm{AND}} = 1 - \left(\frac{a_1^p (1 - w_1)^p + \dots + a_n^p (1 - w_n)^p}{a_1^p + \dots + a_n^p}\right)^{1/p}.$$

Equal query weights cancel and give back the unweighted formulas. The weights are relative: because of the denominator, a footnote notes, the restriction of each $a_i$ to $[0, 1]$ is unnecessary (report p. 10). Unequal weights answer a weakness of strict Boolean queries, that every term counts the same (report p. 3). Problem 3 below works an example.

The same report gives a second way to say that some conditions matter more: a different $p$ on each connective of one query (report p. 20). Its example finds computer science items by a given author as `[(computer and(2) science) or(2) (computer and(2) engineering)] and(∞) (author 'Smith')`. The subject is matched loosely at $p = 2$, and the author is compulsory at $p = \infty$. High $p$ makes a condition close to required, and low $p$ makes it close to optional.

### What the experiments found, and what became of the model

Salton, Fox and Wu (1983, report pp. 26–32) tested the model on three collections: Medlars (1,033 biomedical documents), ISI (1,460 highly cited social science items) and Inspec (12,684 items in electrical engineering and computer science). Each query was written first in natural language and then in Boolean form, by graduate students and staff at Cornell for Medlars and ISI and by graduate students at Syracuse for Inspec. Inspec was too large for complete relevance judgments, so only the documents retrieved by nine different searches were judged (report p. 27). The p-norm queries were built from them automatically by putting one value of $p$, 1, 2, 5 or 9, on every connective (report p. 30). Effectiveness was a single figure, the average precision at recall 0.25, 0.50 and 0.75 (report pp. 28–29), compared with the strict Boolean run.

- With term weights of 0 and 1 and $p$ from 1 to 5, the p-norm improved on strict Boolean retrieval by about 50 percent for ISI to about 130 percent for Medlars, with the best values of $p$ between 2 and 5. Against a vector space run it gained only on ISI (report p. 30).
- With document terms weighted by a normalized TF-IDF (report p. 24) and $p$ of 1 or 2, it improved on strict Boolean retrieval by about 60 percent for ISI and up to 170 percent for Medlars; higher values of $p$ gained less, and at $p = \infty$ the weighted run fell 11 percent below strict Boolean retrieval on ISI (report pp. 31, 45).
- The vector space run itself improved on strict Boolean retrieval by 40 percent for ISI to 165 percent for Medlars (report p. 29).

The report gives no variance or significance tests (its Table 7 gives one figure per run), and the largest collection held 12,684 documents. Its authors conclude that the pure Boolean approach "appears to be the worst possible choice" (report p. 32), an interpretation of these three collections.

They also proposed how to run the model on an ordinary system (report p. 34). A conventional inverted-file search, with the query broadened, for instance by turning every AND into OR, would isolate a subset of documents, and the p-norm would then score only that subset. Earlier, the SIRE system had ranked the output of a strict Boolean search by the sum of the weights of the matching terms (Noreault, Koll and McGill, 1977, cited from Salton, Fox and Wu, report p. 4). In both designs a Boolean step decides which documents are considered and a separate step orders them.

The p-norm itself did not spread. Manning, Raghavan and Schütze (2008, §7.3, p. 148) write that it is "in fact possible to invoke so-called p-norms to combine Boolean and vector space queries, but we know of no system that makes use of this fact." The sources read here record that outcome without explaining it.

## Required, filter, prohibited and optional clauses

Lucene, an open-source search library, keeps the Boolean condition and the score apart instead of grading the match: each clause of a query is crisp, and the clauses differ in whether they restrict the set, whether they count toward the score, or both. Its `BooleanQuery` marks each clause with one of four kinds (Apache Software Foundation, 2024, `BooleanClause.Occur`, version 10.0.0):

- **required** (`MUST`): the clause must appear in the matching documents, and its match contributes to the score;
- **filter** (`FILTER`): "Like MUST except that these clauses do not participate in scoring";
- **prohibited** (`MUST_NOT`): the clause must not appear, and it does not contribute to the score; a query of prohibited clauses alone matches nothing;
- **optional** (`SHOULD`): the clause should appear, and adds to the score when it does.

Required, filter and prohibited clauses act as Boolean AND and AND NOT, defining which documents qualify. When a query has at least one required or filter clause, optional clauses do not restrict the set, unless a minimum number of them is set to match (`BooleanQuery.Builder.setMinimumNumberShouldMatch`). Each one that matches adds to the document's score. A query made only of optional clauses behaves like an OR: a document must match at least one of them.

The filter clause is a Boolean condition, evaluated exactly and kept apart from the score. A query can therefore combine an exact filter with a ranked preference: require a product category and exclude out-of-stock items with filter and prohibited clauses, and rank the rest by text relevance with required or optional ones. Set beside Salton, Fox and Wu's mixed values of $p$, this is the site's reading, not a lineage either source draws: a required or filter clause plays the part of a connective at $p = \infty$, and an optional clause that of a low $p$, except that Lucene keeps the two apart instead of blending them in one score.

## The default AND of web search and its relaxations

A web search engine shows a single box, and how the words typed into it combine is a choice the engine makes. Manning, Raghavan and Schütze (2008, §7.3, p. 148) record a change in that choice. Classically, a free-text query retrieved any document containing at least one of its words; web search engines such as Google "popularized the notion" that the words typed carry "the semantics of a conjunctive query that only retrieves documents containing all or most query terms". The conjunction gives a manageable set of candidates. On its own it would bring back the strict AND's flaw, the document with all but one word. The sources describe several relaxations:

- **Anchor text.** A page can match a word it does not contain if the word appears in the text of links pointing to it. Brin and Page (1998, §2.2) describe associating the text of a link with the page it points to as well as the page it is on. Manning and colleagues (2008, §21.1.1, pp. 462–463) give the case: when they wrote, IBM's home page did not contain the word *computer*, while many links to it did, so the postings for *computer* could include it.
- **Variants.** Google's description of its ranking (Google, n.d.-a, accessed 20 December 2026) says that its systems correct spelling mistakes and that its synonym system finds relevant documents "even if they don’t contain the exact words you used", so that a query for *change laptop brightness* can find a page that says *adjust laptop brightness*.
- **Fallback queries.** Manning and colleagues (§7.2.3, pp. 145–146) sketch a query parser that issues a stream of queries for `rising interest rates`: first the whole phrase; if fewer than ten documents contain it, the two two-word phrases; if there are still fewer than ten results, the three words as a vector space query. Each step admits documents the last one excluded.

[[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] follows candidate retrieval and its limits on a real engine's path.

Ranking also changes what the size of the set means. A Boolean system's output size is hard to control, and a query can retrieve a great deal or nothing (Salton, Fox and Wu, 1983, report p. 3). With a ranked list, a user can read "as much or as little output as desired" by stopping at a chosen point (report p. 4). The searcher reads the top of the list, not the whole set, so the [[boolean-model|feast-or-famine]] problem of strict Boolean queries no longer reaches the user in the same way.

Explicit operators remain for those who want them. In December 2026 Google's help pages list quotation marks for an exact word or phrase, a minus sign to leave a word out, and `site:`, among others (Google, n.d.-b, accessed 20 December 2026). Manning and colleagues (§1.4, p. 16) observe that web engines have added at least partial versions of popular extended Boolean operators, liked by expert searchers and "little used by most people".

This site's own search box takes the other classical default. Its free-text queries are read as optional words, like Lucene's optional clauses: a page that contains any of them may match (`app/query.py` and `app/search.py`). A word marked `+`, a quoted phrase and a field-restricted word such as `title:pagerank` are required; a word marked `-` is prohibited. The matching pages are ranked by BM25F, fused with a dense ranking for a plain query of words without operators, as [[how-this-search-works|How This Search Works]] describes. A query with AND, OR or NOT in capitals, or a parenthesis that groups, is parsed as a Boolean expression. That parser never rejects a query: it supplies a missing parenthesis, drops a stray one or a dangling operator, and reports each repair, as [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]] shows.

## Terms used on this page

- **Terms and connectors**: Westlaw's name for its Boolean search language.
- **Truncation**: a trailing wildcard written `!` in Westlaw, matching every word that begins with the given letters.
- **Proximity operator**: a condition that two terms occur close together, within $k$ words (`/k`) or in the same sentence (`/s`) or paragraph (`/p`).
- **Conjunctive normal form**: an AND of OR clauses, one clause per concept of the need.
- **Fuzzy-set retrieval**: Boolean evaluation on weights in $[0, 1]$, with AND as the minimum, OR as the maximum and NOT as one minus the weight.
- **P-norm model**: the extended Boolean model of Salton, Fox and Wu, in which AND and OR are generalized means of the weights or shortfalls, with a parameter $p$ from 1 (averaging) to infinity (minimum and maximum).
- **Shortfall**: on this page, $1 - w_i$, how far a term's weight is from fully present.
- **Required, filter, prohibited and optional clauses**: Lucene's `MUST`, `FILTER`, `MUST_NOT` and `SHOULD`.
- **Anchor text**: the text of a link, indexed with the page the link points to.
- **Precision at 20**: the share of relevant documents among the first 20 results.

## Worked problems

Problem 1 is adapted from Manning, Raghavan and Schütze (2008), Exercise 1.12, with new words. Problems 2 and 3 are posed on the five documents of this page, and Problem 4 on the postings of [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]]. The script computes the scores and checks the set operations of Problem 4.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 1.12).** Write a query in Westlaw syntax that finds any of the words *physician*, *surgeon* or *nurse* in the same sentence as a form of the verb *disclose*.

*Solution.* Under the syntax as Manning and colleagues (§1.4, p. 15) describe it, the exact answer lists the verb's forms:

```text
physician surgeon nurse /s disclose discloses disclosed disclosing
```

A shorter query with truncation, `physician surgeon nurse /s disclos!`, finds every form too, but also the nouns *disclosure* and *disclosures*.

Three rules of the syntax produce both. A space between words means OR, so `physician surgeon nurse` matches any one of the three. The space binds more tightly than the connectors: Manning and colleagues call it "the tightest binding operator" (§1.4, p. 15), and their query `disab! /p access! /s work-site work-place (employment /3 place)` relies on it. The three words, and the four verb forms, therefore form single operands without parentheses. `/s` requires its two operands in the same sentence.

The truncation has to be chosen with care. The tempting `disclose!` matches *disclose*, *discloses* and *disclosed*, but not *disclosing*, which drops the final *e*: its eighth letter is *i*. `disclos!` reaches *disclosing* and, with it, the nouns, which the problem does not ask for. Truncation cannot separate the verb's forms from the noun here, so the exact answer names the four forms. On the other side, `nurse!` would add *nurses* and *nursed*, and also *nursery*, but not *nursing*, which begins *nurs-i*.

**Problem 2.** Score and rank the five documents A to E for the query `t1 OR t2` at $p = 1$, 2, 5 and $\infty$. At which value of $p$ does C overtake B?

*Solution.* C ties B at $p = 2$ and is above it for every larger $p$. The scores, from $\mathrm{sim}_{\mathrm{OR}} = \left((w_1^p + w_2^p)/2\right)^{1/p}$ and the maximum at $p = \infty$, rounded to three decimals:

| Document | $w_1$ | $w_2$ | $p = 1$ | $p = 2$ | $p = 5$ | $p = \infty$ |
|---|---|---|---|---|---|---|
| A | 1.0 | 1.0 | 1.000 | 1.000 | 1.000 | 1.000 |
| B | 0.8 | 0.6 | 0.700 | 0.707 | 0.727 | 0.800 |
| C | 1.0 | 0.0 | 0.500 | 0.707 | 0.871 | 1.000 |
| D | 0.5 | 0.5 | 0.500 | 0.500 | 0.500 | 0.500 |
| E | 0.3 | 0.2 | 0.250 | 0.255 | 0.268 | 0.300 |

One entry in full, B at $p = 2$: $\sqrt{(0.8^2 + 0.6^2)/2} = \sqrt{(0.64 + 0.36)/2} = \sqrt{0.5} \approx 0.707$. For C at any $p$ the score is $\left((1 + 0)/2\right)^{1/p} = 2^{-1/p}$, which is $\sqrt{0.5}$ at $p = 2$ as well.

So C overtakes B exactly at $p = 2$, where the two tie. For $p < 2$ the ranking is A, B, C, D, E, with C and D tied at $p = 1$. For $p > 2$ it is A, C, B, D, E, and at $p = \infty$ C ties with A. The movement is the mirror image of the AND table, where C sank as $p$ grew. OR rewards the single best term, and C's best term is a perfect match.

**Problem 3.** Under the weighted p-norm with $p = 2$, score document C, with $w_1 = 1$ and $w_2 = 0$, for `t1 AND t2` when the query weights are (a) $a_1 = 2$, $a_2 = 1$ and (b) $a_1 = 1$, $a_2 = 2$. Compare with the unweighted score.

*Solution.* (a) 0.553, (b) 0.106, against 0.293 unweighted. The weighted AND score is

$$1 - \sqrt{\frac{a_1^2 (1 - w_1)^2 + a_2^2 (1 - w_2)^2}{a_1^2 + a_2^2}}.$$

For C the shortfalls are $1 - w_1 = 0$ and $1 - w_2 = 1$, so only the second term of the numerator survives, and the score is $1 - \sqrt{a_2^2 / (a_1^2 + a_2^2)}$.

- (a) $1 - \sqrt{1/5} \approx 1 - 0.447 = 0.553$.
- (b) $1 - \sqrt{4/5} \approx 1 - 0.894 = 0.106$.
- Unweighted, $a_1 = a_2$: $1 - \sqrt{1/2} \approx 0.293$, the value in the AND table.

C contains $t_1$ fully and lacks $t_2$. When the query says $t_1$ matters twice as much, the missing term costs less and C's score nearly doubles. When it says $t_2$ matters twice as much, the missing term is the important one and the score falls to about a third. A strict Boolean AND rejects C in all three cases. The strict model can state that one concept matters more than another only by making it mandatory.

**Problem 4.** A collection has five documents, with the postings `paper` → {1, 2}, `date` → {2, 3} and `book` → {3, 4}. Which documents does a Lucene-style clause query return, and which optional clauses does each returned document match, for (a) filter `date`, optional `paper`, optional `book`; (b) the same with prohibited `book` instead of optional; (c) optional `paper` and optional `book` only?

*Solution.* (a) Documents 2 and 3. The filter clause decides the set: the documents of `date`. Here a filter clause counts as a required clause. The documentation of `BooleanQuery.Builder` says that by default no optional clause has to match "unless there are no required clauses". The documentation of `SHOULD` mentions only `MUST` clauses, which read literally would demand an optional match here. Lucene's 10.0.0 source settles it: `BooleanScorerSupplier` treats a query as a pure disjunction of its optional clauses only when it has neither `MUST` nor `FILTER` clauses. So the optional clauses do not restrict the set, which is {2, 3}. Document 2 matches the optional `paper` and document 3 the optional `book`, so each has one optional match to score, and the filter adds nothing to either score.

(b) Document 2. The filter gives {2, 3}, and the prohibited clause removes the documents of `book`, {3, 4}, leaving {2}. This is `date AND NOT book`. Document 2 matches the optional `paper`.

(c) Documents 1, 2, 3 and 4. With no clause that must match, a document qualifies if it matches at least one optional clause, so the set is the union {1, 2} ∪ {3, 4}. This is `paper OR book`. Each of the four matches exactly one of the two clauses, and document 5 matches neither.

## Which documents qualify and which come first are separate decisions

A Boolean query does one thing exactly: it decides which documents qualify. It says nothing about which of them matter most, and the systems on this page differ in where they put that second decision. Westlaw ordered its Boolean results by date. SIRE ranked a strict Boolean match by the sum of its term weights, and Salton, Fox and Wu proposed a broadened Boolean search followed by p-norm scoring. Lucene's filter clauses restrict the set and its scoring clauses order it, and web engines rank the candidates their conjunction admits. The p-norm alone merges the two decisions into one graded score, and no system known to Manning and colleagues adopted it. Read together, and this is the site's synthesis, the sources describe practice that kept the qualifying condition crisp and moved the grading into a separate score. The cost the professions meet is on the first side: an exact condition cannot report what it excludes, as Blair and Maron's lawyers found.

[[search-in-professional-domains|Search in Professional Domains]] shows how lawyers, systematic reviewers and patent searchers try to measure what their exact queries miss. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] follows a query from the conjunction that finds candidates to the learned ranking that orders them. [[vector-space-model|The Vector Space Model]] builds the graded score from first principles, representing documents and queries as weighted vectors and ranking by their similarity. Its first step, [[zones-and-weighted-zone-scoring|Zones and Weighted Zone Scoring]], lets a match in a document's title count for more than one in its body.

## References

- Apache Software Foundation (2024). *Apache Lucene 10.0.0 API documentation*: `BooleanClause.Occur` and `BooleanQuery.Builder`. https://lucene.apache.org/core/10_0_0/core/org/apache/lucene/search/BooleanClause.Occur.html. Source: `lucene/core/src/java/org/apache/lucene/search/BooleanScorerSupplier.java` at tag `releases/lucene/10.0.0`, https://github.com/apache/lucene.
- Blair, D. C., and Maron, M. E. (1985). An evaluation of retrieval effectiveness for a full-text document-retrieval system. *Communications of the ACM*, 28(3), 289–299.
- Brin, S., and Page, L. (1998). The anatomy of a large-scale hypertextual Web search engine. *Computer Networks and ISDN Systems*, 30(1–7), 107–117.
- Google (n.d.-a). How does Google determine ranking results. Google Search: How Search Works. https://www.google.com/search/howsearchworks/how-search-works/ranking-results/. Accessed 20 December 2026.
- Google (n.d.-b). Refine Google searches. Google Search Help. https://support.google.com/websearch/answer/2466433. Accessed 20 December 2026.
- Locke, D., and Zuccon, G. (2022). Case law retrieval: problems, methods, challenges and evaluations in the last 20 years. arXiv:2202.07209. Version 1 (15 February 2022), whose PDF is headed "Case law retrieval: accomplishments, problems, methods and evaluations in the past 30 years"; page numbers follow it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §1.4 (pp. 14–16, including Example 1.1 and Exercise 1.12), §3.2 (pp. 51–52), §§7.2.3–7.3 (pp. 145–148) and §21.1.1 (pp. 462–463). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Noreault, T., Koll, M., and McGill, M. J. (1977). Automatic ranked output from Boolean searches in SIRE. *Journal of the American Society for Information Science*, 28(6), 333–339. Cited from Salton, Fox and Wu (1983).
- Salton, G., Fox, E. A., and Wu, H. (1983). Extended Boolean information retrieval. *Communications of the ACM*, 26(11), 1022–1036. Consulted as Cornell University Computer Science technical report TR 82-511 (August 1982); quotations and "report p." numbers follow the report.
- Sanderson, M., and Croft, W. B. (2012). The history of information retrieval research. *Proceedings of the IEEE*, 100 (Special Centennial Issue), 1444–1451. Section names follow the authors' version.
- Turtle, H. (1994). Natural language vs. Boolean query evaluation: A comparison of retrieval performance. In *SIGIR '94: Proceedings of the 17th Annual International ACM SIGIR Conference*, 212–220. Springer. Abstract only. The collections, queries and figures are cited from Locke and Zuccon (2022); the authorship of the Boolean queries from Manning, Raghavan and Schütze (2008, §1.4).
