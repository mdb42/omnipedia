# Failure analysis: baseline known-item misses

Ranker: `baseline` (the live search, BM25F with title bonus, spelling correction on), on the site as of
13 November 2026 (651 pages). A miss is a query whose target is not at rank 1. Reproduce with

```text
python tools/search/evaluate.py --set known,legacy --misses
python tools/search/eval/explain.py "<query>" <slug> <slug>     # per-term, per-field score breakdown
```

There are 20 misses: 16 of the 200 new known-item queries (`known_items.tsv`) and the 4 known misses of
the 60 legacy queries (`../queries.tsv`). Each is given one primary cause, the one whose removal would
most plausibly put the target first, and any contributing causes. Scores are BM25F plus title bonus.

## Counts

| Primary cause | New set | Legacy | Total |
|---|---|---|---|
| Near-duplicate or overlapping pages | 12 | 1 | 13 |
|   topic landing page loses to one of its own articles | 9 | 0 | 9 |
|   collection hub (*Anthropic Research*) outranks the note | 2 | 0 | 2 |
|   sibling system cards | 1 | 0 | 1 |
|   same concept in the wiki and the library | 0 | 1 | 1 |
| Vocabulary mismatch | 4 | 0 | 4 |
| Query ambiguity | 0 | 2 | 2 |
| Title-bonus effect | 0 | 1 | 1 |
| Stemming or tokenization | 0 | 0 | 0 |
| Other | 0 | 0 | 0 |
| **Total** | **16** | **4** | **20** |

Contributing causes (a miss can have several): the title *field* weight (12) of the winning page, which
has a specific query term in its title, in all 9 topic-page misses and in K115; stemming or tokenization
in 3 (K162, K175, K176); a short, list-like target page in all 10 topic-page misses (the 9 above and
K162, classed under vocabulary mismatch).

Every miss is at rank 2 to 11, and all but K106 are in the top 6. In 16 of the 20 the target's score is
within 10% of the winner's. Small ranking changes will move these queries in both directions, so a
variant's gains on this set should be read with its losses (`--compare` lists every changed rank).

The title bonus never fires on a new-set miss: by construction no new query contains every title word
of its target, so the bonus is zero for every target. The new set therefore cannot show the bonus
helping or hurting a target; only the legacy set, whose queries are mostly titles, can.

## Near-duplicate or overlapping pages (13)

The target and the winner both cover what the query asks for. Most of these involve a **topic landing
page**, a short page that outlines a course unit and lists its articles. Its summary condenses the
articles' subjects, so a query written from that summary names terms that a child article treats at
length and often has in its title. Topic pages were 16 of the 200 targets and account for 10 of the 16
new-set misses (S@1 0.375 [0.125, 0.625] for topic pages against 0.967 [0.940, 0.989] for articles;
`--by type`).

**K199** `binomial Poisson normal distributions, horse-kick deaths` wants *Theoretical Probability
Distributions* (the unit page); *The Poisson Distribution* wins 19.84 to 18.06. Both pages contain every
query term. The child has *poisson* in its title (field weight 12) and the horse-kick data in its
summary, headings and body (7 body mentions against 2), so the specific terms score higher there. The
query names three distributions to signal the overview, but nothing in BM25F rewards covering all three
evenly over covering one in depth.

**K187** `comparing more than two group means, F test, Tukey, Bonferroni` wants *Analysis of Variance*
(unit page); *Multiple Comparisons and the Bonferroni Correction* wins 9.47 to 7.81. The two rare
terms, *tukey* (df 15) and *bonferroni* (df 14), carry most of the score, and the child has
*Bonferroni* in its title and *Tukey* in a heading and 29 times in its body. The unit page mentions each
in its summary and once or twice in its body. The general words that describe the unit (*comparing*,
*more than two*, *group means*) have an idf near zero.

**K110** `which card covers the first model with computer use, October 2024` wants the Claude 3.5 Haiku
and upgraded Sonnet model card addendum; the collection page *Anthropic Research* wins 4.87 to 4.81.
That page lists every system card with its date, so it contains *card* 60 times, *October* 49 times and
*2024* 73 times, and BM25's length normalization (b = 0.5 on the body) does not offset that against
its length. The same hub wins K060 (`index of what the reading notes say about constitutions and prompts
shaping behavior`, 4.72 to 4.66 over the evidence map, which is itself an index page). A sibling card
also sits at rank 3 for K110 (*Claude 3.5 Sonnet Model Card Addendum*).

The other cases: K130, K141, K169, K172, K175, K190, K192 (unit or topic pages losing to their own
articles, ranks 2 to 6); K115 (`card whose alignment section was reviewed by Mythos Preview, April
2026`: the Opus 4.7 card loses to the Mythos Preview card by 10.15 to 10.04; the query names the
reviewer, which is the other card's title, and the cards share one template of headings); L52 (`k
nearest neighbors classifier` wants *Vector Space Classification*; the library article *K-Nearest
Neighbors*, a defensible answer, wins 5.57 to 5.48).

## Vocabulary mismatch (4)

The query expresses the target's subject in words the target does not use, or uses rarely, while
another page uses them.

**K106** `asking for the bad behavior in training prompts so it does not generalize` wants *Inoculation
Prompting*, which describes "an instruction ... that explicitly requests the unwanted behavior". The
query's most discriminating word, *bad* (df 71, idf 2.21), appears once in the target's body but in the
title of *Reducing Reward Hacking by Localizing Bad Behavior Instead of Penalizing It*, which wins
4.42 to 3.56; the target falls to rank 11. *Asking* and *requests*, *bad* and *unwanted* or
*misbehave*, are the synonym pairs a synonym table or a dense model would join.

**K107** `fine-tuned Sonnet trained to undermine Anthropic research without hiding it, did the audit
notice` wants *Pre-deployment auditing can catch an overt saboteur*. The query's rarest term,
*undermine* (df 27, idf 3.17), is in the summary and a heading of *Sabotage Evaluations for Frontier
Models* ("covertly undermining oversight") but only once in the target's body, which says *sabotage*.
*Openly* for *overt* and *notice* for *catch* also miss. The winner leads 10.56 to 9.93.

**K162** `test collections, precision and recall, MAP, significance: overview` wants the *Retrieval
Evaluation* topic page (rank 6). The word *overview* (df 45, idf 2.66, the rarest in the query) is not on
the page, so pages that happen to say "overview" (*Search Applications*, 1.51 from that word alone) take
the lead. Contributing: *MAP* is folded to *map* (df 215), which also matches maps in other senses; the
topic page is a short outline.

**K176** `integers whose difference is a multiple of n, casting out nines with digit sums` wants
*Congruence Modulo n*, which describes "checking multiplication by digit sums" but never says "casting
out nines". *Cast* (df 15, idf 3.74) instead matches type casting in *Structuring Data*, a data-science
page, which wins 6.50 to 6.26. Contributing: word sense (the query's *casting* and the winner's
*cast* are unrelated).

## Query ambiguity (2)

The query, as written, fits another page at least as well as the target.

**L39** `rocchio algorithm` wants *Relevance Feedback*. *Rocchio* names both the relevance-feedback
algorithm and the Rocchio classifier, and *Vector Space Classification*, which treats the classifier,
wins 3.83 to 3.79. Neither page contains *algorithm*, so the score is the one word's.

**L40** `query likelihood smoothing topic model` wants *Topic Models Beyond LDA*. *Query likelihood*
and *smoothing* are the subject of language-model retrieval, and *Probability for Information
Retrieval* (17 body mentions of *likelihood*) wins 6.17 to 5.81. The query mixes the vocabulary of two
topics.

## Title-bonus effect (1)

**L07** `k-means` wants *The k-means Algorithm*; *K-means in Practice* wins 2.33 to 2.32. Both titles
reduce to three terms of which the query covers two, so both get the same bonus, 2 x 2/3 = 1.33, and
BM25F decides by 0.01. The bonus cannot tell the page *about* k-means from a page about using it, and
the tie-break rule that would favor an exact title match applies only when the query's terms equal the
title's.

## Stemming or tokenization (0 primary, 3 contributing)

No miss is mainly caused by text processing. Three are helped along by it:

- **K175** (`second unit: equivalence relations, integers mod n, clock arithmetic`, rank 2): *mod*
  (df 9) is a different term from *modulo* and *modular*, so it matches one body occurrence in the
  winning page *The Integers Modulo n* and nothing in the target.
- **K162**: case folding makes *MAP* (mean average precision) the common word *map*.
- **K176**: *casting* stems to *cast*, the term for type casting.

Also seen, harmless here: *use* stems to *us* (K110), which is in 646 of 651 pages and scores almost
nothing.

## What this suggests for the next steps

- **Link prior.** Topic pages are where the known-item set fails, and they are link hubs, so a prior
  on in-links could fix several of the 9 topic-page misses. It could equally make K060 and K110 worse,
  where the hub *Anthropic Research* is the wrong winner. Check both groups.
- **Anchor text.** The text of links to a topic page from its course page and articles names the unit
  as a whole ("hypothesis testing", "analysis of variance"), which its own body does not repeat.
- **Synonyms.** K106 and K107 are synonym misses (*bad*/*unwanted*, *undermine*/*sabotage*,
  *overt*/*openly*); K176 needs a phrase-level equivalence (*casting out nines*/*digit sums*), which a
  word list will not supply.
- **Dense reranker.** All four vocabulary misses, and the ambiguous L40, are the cases a semantic
  model is meant for; the overlapping-page misses are not, since both pages are semantically close.
