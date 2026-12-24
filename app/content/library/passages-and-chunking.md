---
title: Passages and Chunking
summary: The unit of retrieval when a language model reads the result. Callan's discourse, semantic and window passages, Hearst's TextTiling, and passages for language models, from DPR's titled 100-word passages to propositions and generated context. Proved: what windows cost, which spans overlap keeps whole, and how chunk size limits the pages in a budget. Measured: this site's 679 snapshot pages re-cut into pages, sections, the site's passages, TextTiling segments and windows, ranked by BM25 and the pinned MiniLM encoder on topical and known-item queries: size and the title prefix mattered, overlap did not, and whole pages were best for BM25 on known items and worst for the encoder. Four worked problems.
tags: information retrieval, passage retrieval, chunking, TextTiling, retrieval-augmented generation, dense retrieval, BM25, evaluation
parent: retrieval-augmented-generation
---

Windows of $W$ words started every $S$ words index about $W/S$ times the text, keep every span of up to $W - S + 1$ words whole, and, at $W$ words or more each, fill a budget of $B$ words from at most $\lceil B/W \rceil$ pages (proved here). This site's 679 snapshot pages were re-cut into pages, sections, the site's passages, TextTiling segments and windows of 25 to 400 words, and ranked by best chunk on 60 topical and 200 known-item queries. Size and the title prefix mattered; overlap changed no page ranking detectably; boundaries moved only known-item MRR, by up to 0.046. Whole pages gave BM25 its best known-item MRR (0.932) and worst for an encoder reading 256 word pieces (0.580; the site's passages 0.795). Limits: one snapshot, model-written queries, one small encoder.

A page of this site is long: the median page of the snapshot measured here has 3,189 words. The site's pinned encoder, the MiniLM that [[dense-passage-retrieval|Dense Passage Retrieval]] uses, reads at most 256 word pieces of its input, so a page encoded whole is represented by its opening alone. Asked to find their one target page among 679, the site's 200 known-item queries reach a mean reciprocal rank of 0.580 when each page is a single vector, and 0.795 when each page is ranked by the best of its passages, cut by the site's chunker and encoded by the same model. BM25 gives the opposite verdict on the same pages and queries: whole pages reach 0.932, and the site's passages 0.805. On these queries, the same uncut pages were the best unit for one retriever and the worst for the other.

A **passage**, or **chunk**, is a contiguous piece of a document that is indexed and retrieved as a unit; **chunking** is the rule that cuts documents into passages. In Callan's experiments (1994), a passage was evidence for ranking the document that contained it, and the document was what the system returned. In retrieval-augmented generation the passage is both the unit that is scored and the unit that is read: the retriever ranks passages, and a language model receives their text, paid for by the token. Karpukhin et al. (2020, §2, footnote 3) put the consequence in one sentence: "The ideal size and boundary of a text passage are functions of both the retriever and reader."

This page assumes [[okapi-bm25|Okapi BM25]] for the lexical ranker, [[dense-passage-retrieval|Dense Passage Retrieval]] for the encoder, the snapshot and the site's test sets, the measures of [[ranked-retrieval-evaluation|Evaluating Ranked Results]], and pooling and condensed lists from [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]]. It is the site's home of Callan's three kinds of passage, of TextTiling, of the counting facts about windows, and of the comparison of chunkings on this site's pages. It follows Callan (1994, §1 to §2.3.1 and §4), Hearst (1997, §4.1, §5 and §6.2), Karpukhin et al. (2020, §2 and §4.1), Chen et al. (2024, §2 to §6) and Anthropic (2024). Every number the site computes here comes from `tools/experiments/rag/passages-and-chunking.py` in the site's repository, which fails if a number it checks is missing from the page.

## Callan's three kinds of passage: discourse, semantic and window

Passage retrieval is older than retrieval-augmented generation by decades, and its first motive was the length of documents. Callan (1994) put the problem plainly: an algorithm that "cannot distinguish a few matches scattered across a document from a dense region of matches" has difficulty with long documents and with newswire summaries that cover many subjects (§1). His experiments added passages to the INQUERY retrieval system and asked two questions that every chunking decision still faces: how passages should be defined, and how their evidence should be used.

He sorted the definitions into three classes, which this page keeps (§1):

- **Discourse passages** follow the units a writer made: sentences, paragraphs, sections.
- **Semantic passages** follow the subject of the text, found by an algorithm such as TextTiling.
- **Window passages** are a fixed number of words, regardless of content.

Discourse passages look like the natural choice, and Callan names the expectation: "One might expect discourse passages to be the most effective, because discourse boundaries organize material by content" (§1). His caution was that they depend on the writer's consistency: "If writers are sloppy or rushed, or if discourse boundaries are introduced for visual presentation", dividing documents at those boundaries "may be inappropriate" (§1). In his collections, Wall Street Journal paragraphs were sometimes one sentence long, and Federal Register paragraphs ran from one line to thousands of words (§2.1). Merging short paragraphs into the next and splitting long ones, to between 50 and 200 words, gave **bounded paragraphs** (§2.2).

Bounded paragraphs did not rescue discourse passages. Ranking documents by their single best bounded paragraph lost 2.9% of average precision on 65 megabytes of Federal Register documents from TIPSTER volume 1 (Table 1) and 27.9% on TIPSTER volumes 1 and 2 (Table 2, scored on each system's top 1,000 documents only), while combining document and paragraph evidence gained 1.0% and 4.3% (§2.2). Callan warns that the Federal Register result rests on very few relevant documents per query, about half of the queries having only one. For the large loss on TIPSTER he offers a guess, not a finding: the length rules may have "produced passages that did not sufficiently organize text by content", and reconstructing paragraphs on semantic grounds, with TextTiling, "might yield better results" (§2.2).

Windows did better. Callan started the first window at the first word that matched the query and began a new window every half window length, so that consecutive windows overlapped by half; the overlap "reduces the chance that a small block of relevant text is split among two passages" (§2.3). Ranking each document by its best window was 20.7% better in average precision than whole-document ranking on a Federal Register collection with 300-word windows (Table 3), 3.8% better on legal documents from West with 200-word windows (Table 4), about equal on TIPSTER volume 1 (Table 5) and 3.3% higher on the NPL collection of short physics abstracts with 50-word windows (Table 6), a difference Callan describes as similar results with small differences (§2.3); each at the window size that did best on that collection (§2.3.1); a weighted combination of document and window evidence beat both on all four (§2.3, Tables 3 to 6), with the weight of the window evidence set per collection. Across sizes from 25 to 10,000 words (Table 7 shows 25 to 1,000), Callan reports that windows of 150 to 300 words did best and that "a window of 200 or 250 words provides consistently good results" (§2.3.1). The NPL abstracts are the exception in Table 7: their average precision stays between 29.6 and 30.4 at every size shown. His conclusion was that paragraph passages "were less effective than passages based upon overlapping text windows", for reasons he lists as possibilities (inconsistent paragraphs, no single division right for all queries, or paragraphs too small), and that "it was always best to combine document-level evidence and passage-level evidence" (§4).

Two details of that work recur below. A document is scored by its best passage alone: Callan's preliminary experiments suggested that recording only the best passage's contribution gave the best results (§2). The same rule, under the name **MaxP**, scores pages from passages in [[cross-encoder-reranking|Cross-Encoder Re-ranking]] and in the site's dense ranker. And windows cost about a quarter more time in INQUERY, which cut documents into windows on the fly: ranking passages for 50 queries on TIPSTER volume 1 cost about 25% more than ranking documents (§3). An index of stored chunks, as retrieval-augmented generation builds, pays instead in space, as Proposition 1 below counts.

## TextTiling: boundaries where the vocabulary changes

TextTiling finds semantic passages from the distribution of words alone. Hearst (1997) describes it as dividing expository text into "multi-paragraph units that represent passages, or subtopics" (Abstract); an earlier version, which Callan cites, weighted terms by tf-idf, where the 1997 paper uses their counts within each block (§4.1, §5.2.1). The block version works in five steps (§5):

1. Cut the text into **token-sequences** of $w$ words, a fixed size rather than real sentences, so that the units compared are of equal length. Stop words count toward a sequence's length but not toward similarity (§5.1).
2. At every gap between two sequences, compare the block of $k$ sequences before the gap with the block of $k$ sequences after it by the cosine of their term counts (§5.2.1). A gap inside a subtopic has similar blocks on both sides; a gap between subtopics has dissimilar ones.
3. Smooth the similarities by replacing each with the average of its own value and the $s/2$ values on either side, repeated $n$ times (§5.4).
4. Give each gap a **depth score**: from the gap, climb left to the nearest peak and right to the nearest peak, and add the two climbs (§5.3). Deep valleys are strong changes of vocabulary. Hearst's procedure "assigns a depth score, the depth of the valley (if one occurs), to each token-sequence gap" (§5.3); read literally, the climb gives every gap a score, 0 at a peak. In her evaluation, paragraphs "with a nonpositive depth score are not eligible for boundary assignment" (§6.4).
5. Draw a boundary at gaps whose depth exceeds a cutoff set from the mean $\bar s$ and standard deviation $\sigma$ of the depth scores: $\bar s - \sigma$ for a liberal cutoff and $\bar s - \sigma/2$ for a conservative one (§5.5), at least three sequences apart, moved to the nearest paragraph break where one exists (§5.3, §6.3). The paper does not say whether $\sigma$ is the population or the sample standard deviation.

The defaults were $w = 20$, $k = 10$, $n = 1$ and $s = 2$ (§6.2). Hearst reports that the segmentation "corresponds well to human judgments" of the subtopic boundaries of 12 texts (Abstract), and of her parameter settings she writes: "Because the evaluation collection is very small, these results can be seen only as a suggestion" (§6.2). The depth score uses relative heights, not absolute similarities, so that a gap of middling similarity flanked by tall peaks still counts as a boundary (§5.3). Problem 4 under Worked problems draws a boundary by hand and shows that the two unstated choices, which gaps get a depth and which standard deviation, can change the answer.

## Passages for language models: titles, propositions and generated context

A passage handed to a language model has to be findable by the retriever and readable on its own. A window from the middle of an article does not say what the article is about, and the systems that founded retrieval-augmented generation answered that with the cheapest repair. Dense Passage Retrieval split each Wikipedia article into "disjoint text blocks of 100 words", 21,015,324 passages in all, and prepended to each the title of its article (Karpukhin et al., 2020, §4.1); the RAG models reused those passages (Lewis et al., 2020, §3). Karpukhin et al. report two choices made in preliminary trials: fixed-length passages did better than natural paragraphs "in both retrieval and final QA accuracy" (§2, footnote 3), and overlapping passages were not found advantageous (§4.1, footnote 5). The title is the simplest form of **context added to a passage**.

Two later proposals go further in opposite directions. Chen et al. (2024) index **propositions**, "atomic expressions within text, each encapsulating a distinct factoid and presented in a concise, self-contained natural language format" (Abstract), produced by a model that rewrites passages: their Propositionizer, a Flan-T5-large model fine-tuned on propositions that GPT-4 wrote for 42,000 passages (§3). They report that this finer unit "significantly outperforms passage-level units in retrieval tasks" for dense retrievers (Abstract). The gain has a scope. The retrievers were all trained on passages; the supervised ones kept an advantage on average with propositions, but a smaller one, and were comparable across passages, sentences and propositions on Natural Questions, TriviaQA and WebQuestions, and DPR, on the four datasets it was trained on, did slightly worse with the finer units on three. The clear advantage was on datasets the retriever had not been trained on (§5.1). In prompts for LLaMA-2-7B, with the retrieved text capped at 100 or 500 tokens, propositions raised exact match at 500 tokens by 2.7 to 4.1 points over passages, depending on the retriever (§4.4, §6.1). With GTR as the retriever, the answer appeared within the first retrieved words most often for propositions, with the largest advantage at 100 to 200 words, and the three units converged as the budget grew (§6.2).

An engineering post from Anthropic (2024; reading note: [[contextual-retrieval|Introducing Contextual Retrieval]]), which this page treats as a vendor's report rather than a peer-reviewed study, prepends to every chunk a short "chunk-specific explanatory context" written by a language model (Claude 3 Haiku) that is given the whole document, "usually 50-100 tokens", before both embedding and BM25 indexing. On the authors' own five test sets in four domains (codebases, split into plain and vague questions, fiction, arXiv papers and science papers), averaged over the five sets, with their best embedding model (Gemini Text 004) and the top 20 chunks retrieved, they report that the share of relevant documents missing from the top 20 (one minus recall at 20) fell from 5.7% to 3.7% with contextual embeddings alone (a reduction of 35%), to 2.9% with contextual embeddings and contextual BM25 (49%), and to 1.9% when a re-ranker (Cohere's) chose the 20 from the top 150 (67%). They also note that "adding generic document summaries to chunks" had given "very limited gains" in their experiments. The post gives no repeated runs or intervals. The site's own passages carry the cheap version of the idea: every passage is encoded as "page title. section heading. text".

## What windows cost and what overlap buys

Three exact facts about windows settle the arithmetic before any measurement. Write a page as a stream of $n$ words, cut into windows of $W$ words that start every $S$ words, with $1 \le S \le W$, as the experiment below cuts them: windows start at $0, S, 2S, \dots$, and the last window is the first one that reaches the end of the page, so it may be shorter than $W$. $S = W$ gives disjoint windows; $S = W/2$ gives Callan's half overlap, though his windows started at the first matching word and these start at the page's first word.

**Proposition 1 (how many windows).** A page of $n > W$ words gives $J + 1$ windows, where $J = \lceil (n - W)/S \rceil$, and they hold $JW + (n - JS)$ words in all; a page of $n \le W$ words gives one window. As $n$ grows, the number of words indexed per word of text tends to $W/S$.

*Proof.* The window starting at $jS$ reaches the end when $jS + W \ge n$, that is when $j \ge (n - W)/S$. The first such $j$ is $J = \lceil (n-W)/S \rceil$, so the windows are $j = 0, \dots, J$. Each of the first $J$ has $W$ words, since $jS + W < n$ for $j < J$, and the last runs from word $JS$ to the end, $n - JS$ words. The ratio of indexed words to $n$ is $(JW + n - JS)/n = 1 + J(W - S)/n$. Since $(n - W)/S \le J < (n - W)/S + 1$, $J/n \to 1/S$ as $n \to \infty$, and the ratio tends to $1 + (W - S)/S = W/S$. $\square$

In words: half-overlapping windows double the index, and with it the number of vectors to compute and store.

**Proposition 2 (what overlap guarantees).** Every span of $L$ consecutive words of the page lies entirely inside at least one window if $L \le W - S + 1$, and on a page of at least $W + 1$ words this is the largest such length: some span of $W - S + 2$ words lies in no window. With disjoint windows ($S = W$), a span of $L$ words, $1 \le L \le W$, that starts at a position chosen uniformly among the $W$ positions of a window is split between two windows with probability $(L - 1)/W$ (ignoring the end of the page).

*Proof.* Take a span of words $a, \dots, a + L - 1$ and let $j = \lfloor a/S \rfloor$. If $j \le J$, window $j$ starts at $jS \le a$ and ends after word $jS + W - 1$ (or at the page's end if it is the last window, and the span is inside the page). Since $a \le jS + S - 1$, the span's last word satisfies $a + L - 1 \le jS + S + L - 2$, and $jS + S + L - 2 \le jS + W - 1$ exactly when $L \le W - S + 1$; so the span lies in window $j$. If $j > J$, then $a \ge (J+1)S > JS$ and the last window runs from $JS$ to the end, so it contains the span. For disjoint windows, a span starting at offset $r$ within its window ($0 \le r \le W - 1$) stays inside when $r + L - 1 \le W - 1$, that is for the $W - L + 1$ offsets $r \le W - L$, and is split for the other $L - 1$; this count needs $L \le W$. For the largest length, take a page of $n \ge W + 1$ words, so that there are at least two windows ($J \ge 1$), and the span of words $S - 1, \dots, W$, which has $W - S + 2$ words and lies inside the page. Window 0 covers words $0$ to $W - 1$ and misses the span's last word; every later window starts at word $S$ or later and misses its first word. So the span lies in no window. $\square$

With $W = 100$ and $S = 50$, every span of up to 51 words is whole in some window; with disjoint 100-word windows, a 30-word statement starting at a random place is cut in two with probability $29/100$. The guarantee is about text, not about scores: a whole span inside a window does not make that window the best-scoring one.

**Proposition 3 (budget and pages).** If every chunk handed to a reader has at least $W$ words and the reader's budget is $B$ words, filled with whole chunks in order and the last one cut to fit, the chunks in the budget come from at most $\lceil B/W \rceil$ pages.

*Proof.* Suppose $c$ chunks enter the budget. The first $c - 1$ entered whole and left room for more, so $(c - 1)W < B$, that is $c < B/W + 1$, and $c \le \lceil B/W \rceil$. Each chunk comes from one page. $\square$

Larger chunks therefore bring fewer distinct pages into a fixed context. Most of this site's pages are longer than 1,000 words, so a ranking of whole pages fills a 1,000-word budget from one page or two.

## The experiment: this site's pages, re-cut

The site's own passages are the warehouse's: the chunker in `app/chunker.py` cuts each page at its second- and third-level headings and then into runs of whole Markdown blocks of about 150 to 400 words, never splitting a code block, a display equation, a table or a list item. A section shorter than 150 words stays one shorter passage, and a single block longer than 400 words becomes one longer passage rather than be cut. In Callan's terms these are bounded discourse passages. [[document-delineation|From Bytes to Documents]] discusses what counts as a unit of text in general, and [[how-this-search-works|How This Search Works]] describes the search engine that serves the passages. The experiment asks what the other kinds of passage would have done, with the same retrievers, on the same queries.

**Pages.** The 679 pages of the snapshot that [[dense-passage-retrieval|Dense Passage Retrieval]] uses (commit `643484d`), fixed so that the numbers do not move as the site grows. All chunk sets are cut from the same text: the plain text of each page as the warehouse passages hold it (wiki links replaced by their text; markup, code and mathematics dropped), put back in page order, with each section's heading before its text. Words here are whitespace-separated words of that plain text; the chunker counts the words of the Markdown, which run a little higher, so the site's passages have a median of 198 words on this page and more where the Markdown is counted.

**Chunk sets.**

- *page*: each page whole.
- *section*: each second- or third-level section whole, the text before the first heading as one more section.
- *warehouse*: the site's passages.
- *TextTiling*: Hearst's block algorithm with her defaults ($w = 20$, $k = 10$, one pass of smoothing with $s = 2$), and boundaries at valleys deeper than $\bar s - \sigma/2$ (her conservative cutoff), at least three sequences apart. This implementation departs from Hearst in two ways. It computes depth scores only at the valleys (local minima) of the similarity curve and takes $\bar s$ and the population standard deviation $\sigma$ over those valleys alone, where Hearst scores every gap; and since the plain text has no paragraph breaks, boundaries fall at sequence gaps instead of being moved to paragraph breaks.
- *windows* of $W$ words every $S$ words, written W/S below, over the page's whole word stream, ignoring headings as boundaries.

Every chunk is indexed with a **context prefix**, the page title (and, for sections and warehouse passages, the section heading), as the site's dense vectors already are; sets marked *bare* or "no title" drop the prefix.

**Retrievers.** BM25 with $k_1 = 1.2$, $b = 0.75$, the idf $\ln\big(1 + (N - n_t + 0.5)/(n_t + 0.5)\big)$ and the site's own analyzer (its tokens, [[stop-words|stop words]] and [[porter-stemmer|Porter stems]]), each chunk a document; this idf, which is never negative, is one of the variants that [[implementing-bm25|Implementing BM25]] compares under the same name. And the dense retriever of [[dense-passage-retrieval|Dense Passage Retrieval]], the pinned encoder `sentence-transformers/all-MiniLM-L6-v2` at revision `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, which reads at most 256 word pieces of a chunk and drops the rest. A page's score is its best chunk's score, the MaxP rule. This BM25 is plain BM25 over chunks, not the site's [[bm25f|BM25F]], which weights a page's fields separately before saturating term frequency and adds a title bonus. The dense ranker over the warehouse set is, applied to this snapshot, the ranker that the site's full search results fuse with BM25F.

**Queries and judgments.** Two test sets of the site's evaluation framework (`tools/search/eval/`), read from git as they stood at commit `3dcfc7e` so that later grading cannot move these numbers:

- the 60 **topical queries**, each graded page by page on a scale of 0 to 3 against a stated need. The pages graded were pooled from the top 20 of three rankers (the site's BM25F, the dense ranker of [[dense-passage-retrieval|Dense Passage Retrieval]], and their reciprocal rank fusion) and graded by a model, Claude Sonnet 5.5, in five batches (1,199, 681, 150, 95 and 9 grades; `tools/search/eval/judgment-sets.tsv` describes each, and [[hybrid-retrieval|Hybrid Retrieval]] their checks). The site's owner also graded 150 calibration pairs; the first batch's agreement with those grades was an exact agreement of 0.68 and a quadratic-weighted kappa of 0.85. The framework averages every grade a pair has, so for those 150 pairs the owner's grade and two model grades are averaged; every other pair has one model grade. Judged pages outside the snapshot are dropped from each query's ideal ordering, since no chunk set can retrieve them.
- the 200 **known-item queries**, each written by a model from one page's title, summary and headings, before any search was run, with that page as its one right answer; all 200 targets are in the snapshot.

No query is quoted on this page.

**Measures.** The page rankings are scored with the framework's own measures: nDCG@10 with gain $2^g - 1$ on the topical queries, unjudged pages counted as grade 0, with **J@10**, the share of the top ten that is judged, beside it; **condensed nDCG@10**, the same measure after unjudged pages are removed from the ranking (which removes the penalty for retrieving unjudged pages, but also ignores them when they would have been relevant); and the mean reciprocal rank (MRR) of the target on the known-item queries, which need no pool. A ranker that differs from the three pooled ones meets unjudged pages, and its nDCG@10 is then biased low; J@10 says how much of its top ten that concerns.

The judgments are of pages, and the unit of retrieval here is a chunk. The page rankings sidestep that, since MaxP turns chunk scores into a page ranking. The **context budget** measure does not: it fills a budget of 1,000 words with the best chunks in score order, the last one cut to fit, and reports the share of the budget's words that come from pages graded 2 or more, and the number of distinct pages in it. A chunk inherits its page's grade, with averaged grades of 2 or more counting as relevant, and the share of the budget's words from judged pages is reported beside it. This is an approximation: a chunk of a relevant page may itself be off the subject, and a chunk of an unjudged page counts as not relevant.

**Comparisons.** Two chunk sets are compared query by query: the page gives the mean difference over the queries and, in brackets, a 95% percentile bootstrap interval from 10,000 resamples of the queries. A difference is called detectable here when its interval excludes zero. The page reports many such comparisons, none corrected for multiplicity, so an interval that barely excludes zero is weak evidence on its own. Most comparisons are against the warehouse passages with the same retriever; the prefix and the overlap are compared against the same windows without them.

## Lexical retrieval over chunks: size and the title mattered, overlap did not move the rankings

Every chunk set holds the same text, with one difference in counting: the section and warehouse sets move each heading into the prefix (their bare versions drop the headings altogether), so their chunks' own words total 2,271,270, against 2,301,250 for the page, TextTiling and window sets, which keep headings in the text. The windows cover the 2,301,250 words of the 679 pages once each without overlap and about twice with half overlap: 4,551,050 words for 100-word windows every 50, as Proposition 1 predicts for these pages, and the script checks the count of windows and words page by page for every window set. The table gives BM25's page rankings over each set, all with the prefix.

| Chunk set | Chunks | Topical nDCG@10 | J@10 | Condensed nDCG@10 | Known-item MRR |
|---|---|---|---|---|---|
| page | 679 | 0.692 | 1.000 | 0.692 | 0.932 |
| section | 8,954 | 0.664 | 0.923 | 0.692 | 0.828 |
| warehouse (about 150 to 400 words) | 11,264 | 0.677 | 0.935 | 0.697 | 0.805 |
| TextTiling | 8,556 | 0.688 | 0.948 | 0.703 | 0.844 |
| windows 25/25 | 92,385 | 0.640 | 0.838 | 0.685 | 0.654 |
| windows 50/50 | 46,354 | 0.641 | 0.868 | 0.687 | 0.692 |
| windows 100/100 | 23,338 | 0.683 | 0.895 | 0.713 | 0.739 |
| windows 200/200 | 11,835 | 0.692 | 0.937 | 0.706 | 0.822 |
| windows 400/400 | 6,080 | 0.706 | 0.958 | 0.717 | 0.888 |

The median TextTiling segment has 240 words, the median section 201 and the median warehouse passage 198.

**Size.** For BM25 on the known-item queries, whose target is one page, the mean reciprocal rank rose with every step in the size of the chunk, from 0.654 for 25-word windows to 0.888 for 400-word windows and 0.932 for whole pages. On the topical queries the trend points the same way but is weaker, and part of it comes from the judgments: small windows retrieve pages that no pooled ranker brought up, so J@10 falls to 0.838 for 25-word windows and their nDCG@10 is biased low. Condensed nDCG@10, which drops unjudged pages, spans only 0.685 to 0.717 across the sets of the table. Against the warehouse passages, among the sets with the prefix, only the 25-word and 50-word windows were behind in topical nDCG@10 with intervals that exclude zero ($-0.037$ [$-0.070$, $-0.003$] and $-0.035$ [$-0.062$, $-0.007$]), and only the 400-word windows ($+0.029$ [$+0.005$, $+0.054$]) and the 200-word windows with half overlap ($+0.023$ [$+0.002$, $+0.046$]) ahead; in condensed nDCG@10 every interval of these sets included zero. On the known-item queries the differences were large: the warehouse passages were behind whole pages by 0.127 [0.090, 0.165] in reciprocal rank.

**Why whole pages lead the known-item test for BM25.** The site's reading, which no experiment here isolates, is that the test's queries were written from each page's title, summary and headings, words spread across a page, and a whole page is the one unit that holds all of them, while a small window holds a few of the query's words and competes with every other window that holds the same few. If that reading is right, the direction would not carry over to queries about one fact stated in one place.

**The kind of boundary.** Between the discourse sets (sections and warehouse passages), the semantic set (TextTiling) and windows of similar size (200 words), the topical differences were small and none was detectable: against the warehouse passages, sections $-0.012$ [$-0.027$, $+0.002$], TextTiling $+0.011$ [$-0.010$, $+0.033$], 200-word windows $+0.015$ [$-0.011$, $+0.044$]. On the known-item queries TextTiling was ahead of the warehouse passages by 0.038 [0.002, 0.075] and sections by 0.023 [0.003, 0.044]. Both have larger medians than the warehouse passages (240 and 201 words against 198), so these comparisons do not separate the boundary from the length. On this test, for BM25, the writer's headings gave no advantage over boundaries drawn from the vocabulary; for the dense encoder the known-item comparison went the other way, as the next section reports.

**Overlap.** Half overlap doubled the index and changed no page ranking detectably: for windows of 50, 100 and 200 words, every interval of the overlapped windows against the same windows without overlap included zero, in topical nDCG@10, condensed nDCG@10 and known-item reciprocal rank. The table sets the two side by side.

| Windows | Overlap | Topical nDCG@10 | Known-item MRR | Pages in the 1,000-word budget |
|---|---|---|---|---|
| 50 words | none | 0.641 | 0.692 | 8.68 |
| 50 words | half (every 25) | 0.650 | 0.684 | 7.23 |
| 100 words | none | 0.683 | 0.739 | 5.77 |
| 100 words | half (every 50) | 0.683 | 0.742 | 4.73 |
| 200 words | none | 0.692 | 0.822 | 3.40 |
| 200 words | half (every 100) | 0.699 | 0.815 | 2.90 |

With overlap, fewer pages entered the budget at every size. The site's reading is that neighboring windows of the same page share half their words, score alike and fill the budget together. The guarantee of Proposition 2, that a short span lies whole in some window, did not show up as better ranking.

**The context prefix.** Removing the page title (and the heading) lowered BM25's topical nDCG@10 and the relevant share of the budget for every set where it was tried, and lowered them most for the smallest chunks:

| Chunk set | Topical nDCG@10 with prefix | without | Relevant share of the budget with prefix | without |
|---|---|---|---|---|
| windows 50/50 | 0.641 | 0.588 | 0.670 | 0.510 |
| windows 100/100 | 0.683 | 0.650 | 0.685 | 0.594 |
| windows 200/200 | 0.692 | 0.663 | 0.723 | 0.643 |
| warehouse | 0.677 | 0.654 | 0.717 | 0.640 |

Each of these losses has an interval that excludes zero. For the warehouse passages the loss without the prefix was $-0.022$ [$-0.041$, $-0.006$] in nDCG@10 and $-0.018$ [$-0.035$, $-0.003$] in known-item reciprocal rank; for the windows, the known-item difference was not detectable at any of the three sizes. The site's reading of the mechanism is that a window of 50 words from the middle of a page often does not name the page's subject, the title does, and BM25 then matches it. This is the effect that DPR's prepended titles and Anthropic's generated contexts are meant to produce, measured here in its cheapest form.

{{figure: size-and-prefix.svg | Two panels, topical nDCG@10 and known-item MRR of the page rankings by best chunk, against the size of disjoint windows, for BM25 and the dense encoder, with the page title attached (solid) and without it (dotted, or an open circle for the dense encoder, run without it at 100 words only); stars mark the site's own passages at their median size of 198 words. Notice that on the known-item queries both retrievers gain with every step in window size, that dropping the title lowers BM25's topical nDCG@10 at each size where it was run (50, 100 and 200 words) and changes its known-item MRR by about 0.02 at most, and that on the topical queries, apart from small windows without the title, the curves lie within a few hundredths of the site's passages.}}

## Dense retrieval over chunks: whole pages fail, and the title decides what fills the budget

The pinned encoder reads at most 256 word pieces, and the chunk sets differ in how many of their chunks are longer than that:

| Chunk set | Chunks | Share longer than 256 word pieces |
|---|---|---|
| page | 679 | 1.000 |
| section | 8,954 | 0.618 |
| warehouse | 11,264 | 0.597 |
| warehouse, no title or heading | 11,264 | 0.560 |
| TextTiling | 8,556 | 0.783 |
| windows 50/50 | 46,354 | 0.000 |
| windows 100/100 | 23,338 | 0.013 |
| windows 100/100, no title | 23,338 | 0.011 |
| windows 100/50 | 45,675 | 0.013 |
| windows 200/200 | 11,835 | 0.829 |

The shares are counted with the encoder's own tokenizer, prefix and special tokens included; 8 of the 46,354 50-word windows exceed the limit. A chunk over the limit is represented by its beginning only. The page rankings by best chunk:

| Chunk set | Topical nDCG@10 | J@10 | Condensed nDCG@10 | Known-item MRR |
|---|---|---|---|---|
| page | 0.605 | 0.817 | 0.642 | 0.580 |
| section | 0.684 | 1.000 | 0.684 | 0.792 |
| warehouse | 0.686 | 1.000 | 0.686 | 0.795 |
| TextTiling | 0.679 | 0.932 | 0.693 | 0.749 |
| windows 50/50 | 0.670 | 0.893 | 0.694 | 0.743 |
| windows 100/100 | 0.685 | 0.905 | 0.711 | 0.776 |
| windows 200/200 | 0.690 | 0.925 | 0.706 | 0.785 |
| windows 100/50 | 0.688 | 0.922 | 0.708 | 0.781 |
| windows 100/100, no title | 0.654 | 0.882 | 0.691 | 0.754 |
| warehouse, no title or heading | 0.663 | 0.952 | 0.675 | 0.797 |

The warehouse row is the dense ranker that was pooled for the site's judgments, so every one of its top ten pages is judged (J@10 1.000); the other sets meet unjudged pages and their plain nDCG@10 is biased low. For that reason a comparison that favors the warehouse passages in plain nDCG@10 but not in condensed nDCG@10 is not read here as a difference between the chunkings.

**Whole pages fail.** Encoded whole, pages lost to the warehouse passages by 0.081 [0.042, 0.122] in nDCG@10, by 0.043 [0.010, 0.077] even in condensed nDCG@10, and by 0.215 [0.157, 0.271] in known-item reciprocal rank. A page's vector depends only on its first 256 word pieces, which for a page of 3,000 words is its opening; the site reads the loss as the cost of that blindness to the rest of the page. For BM25, which reads every word, whole pages were the best unit on the known-item queries; for this encoder they were the worst.

**Size.** Among windows, larger was better for known items again (MRR 0.743, 0.776, 0.785 for 50, 100 and 200 words), but the warehouse passages, sections and 200-word windows were within a few hundredths of each other on every measure, and in condensed nDCG@10 the 100-word windows were ahead of the warehouse passages by 0.026 [0.004, 0.047]. The encoder reads 100-word windows whole, while it reads only the beginning of most warehouse passages; on these judged pages that did not translate into a clear difference in the ranking of pages, consistent with [[dense-passage-retrieval|Dense Passage Retrieval]], where reading 512 word pieces of the warehouse passages in place of 256 changed nothing measurable.

**Boundaries.** TextTiling's segments, the longest of the dense sets by median words apart from whole pages, 78.3% of them truncated, were behind the warehouse passages on the known-item queries by 0.046 [0.008, 0.086] and not distinguishable from them on the topical ones. Truncation alone does not account for the gap: 82.9% of the 200-word windows are truncated, yet their known-item MRR, 0.785 against the warehouse passages' 0.795, was not detectably lower. Whether the loss comes from where TextTiling cuts, from how long its segments are, or from both is not separated by this experiment.

**The context prefix.** Without the title and heading, the warehouse passages changed by $-0.023$ [$-0.049$, $+0.002$] in nDCG@10, an interval that barely includes zero, and by nothing detectable in known-item reciprocal rank. The share of the 1,000-word budget that came from pages graded 2 or more fell from 0.757 to 0.655, a difference of $-0.101$ [$-0.152$, $-0.057$], and the budget drew on more pages (4.57 against 3.65). Without the title, then, the page rankings by best passage moved little, while more of the budget came from pages graded below 2 or not judged. For 100-word windows the title mattered more: without it, nDCG@10 fell by 0.031 [0.007, 0.055] and the relevant share of the budget by 0.101 [0.044, 0.160].

**Overlap.** Half-overlapping 100-word windows ranked pages as the disjoint ones did (nDCG@10 $+0.003$ [$-0.010$, $+0.017$], known-item reciprocal rank $+0.005$ [$-0.017$, $+0.027$]) at twice the vectors, 45,675 against 23,338. They raised the relevant share of the budget by 0.028 [0.007, 0.051] while drawing on fewer pages (3.65 against 4.73); as with BM25, the site reads this as neighboring windows of a good page scoring high together. The guarantee of Proposition 2 did not show up as better ranking for this retriever either.

## What fills a 1,000-word context

The page rankings of the two retrievers rank pages, while a reader receives chunks. The budget measure fills 1,000 words with the best chunks in score order:

| Retriever | Chunk set | Pages in the budget | Share from pages graded 2 or more | Share from judged pages |
|---|---|---|---|---|
| BM25 | page | 1.10 | 0.732 | 1.000 |
| BM25 | warehouse | 4.03 | 0.717 | 0.988 |
| BM25 | windows 50/50 | 8.68 | 0.670 | 0.929 |
| BM25 | windows 400/400 | 2.47 | 0.749 | 0.997 |
| dense | page | 1.12 | 0.715 | 0.967 |
| dense | warehouse | 3.65 | 0.757 | 1.000 |
| dense | windows 50/50 | 5.77 | 0.741 | 0.976 |
| dense | windows 200/200 | 3.20 | 0.736 | 0.983 |

Small chunks spread the budget over many pages, as Proposition 3 allows and large chunks forbid: BM25's 50-word windows brought in 8.68 pages on average, its whole pages 1.10. A context of many pages is not automatically a better one; whether it is depends on what the reader does with breadth, which is the question of [[assembling-the-context|Assembling the Context]] and, for repeated material, of [[result-diversification|Result Diversification]]. What the shares say is narrower. Under these judgments, the share of the budget's words from pages graded 2 or more ran from 0.664 to 0.757 for the sets with the prefix and from 0.510 to 0.655 for those without. Passage length also sets the cost of retrieval against the other route, reading everything: [[long-context-versus-retrieval|Long Context versus Retrieval]] derives a break-even collection size that grows with the length of the retrieved prompt, below which a cached collection is cheaper to read whole.

## What is proved here, what is cited, and what the experiment measured

**Proved on the page.** How many windows a page of $n$ words gives for a window $W$ and stride $S$, how many words they hold, and that the index grows by the factor $W/S$ (Proposition 1, also checked page by page on this site); that every span of at most $W - S + 1$ words lies whole in some window, that on pages of more than $W$ words this is the largest guaranteed span, and that disjoint windows split an $L$-word span ($L \le W$) at a random offset with probability $(L - 1)/W$ (Proposition 2, with Problem 2 as an instance); that chunks of at least $W$ words fill a budget of $B$ words from at most $\lceil B/W \rceil$ pages (Proposition 3).

**Cited.** Callan's three kinds of passage, his paragraph and window experiments, their results and his conclusions (Callan, 1994); the TextTiling algorithm, its defaults and its evaluation (Hearst, 1997); DPR's and RAG's 100-word titled passages and DPR's preliminary trials of paragraphs and overlap (Karpukhin et al., 2020; Lewis et al., 2020); propositions as retrieval units and their results (Chen et al., 2024); contextual retrieval and its reported results, as a vendor's report (Anthropic, 2024).

**Measured by the experiment.** On the 679 snapshot pages of this site, with plain BM25 and one small dense encoder, on 60 topical queries judged by a model and 200 known-item queries written by a model: the size of the chunk and the presence of the page title mattered; overlap changed nothing detectable in the page rankings; the kind of boundary (headings, vocabulary, fixed windows of similar size) made no detectable difference on the topical queries and moved known-item MRR by 0.023 to 0.046, upward for BM25 with sections and TextTiling and downward for the dense encoder with TextTiling, in comparisons where boundary and length vary together; whole pages were the best unit for BM25 on the known-item queries and the worst for the dense encoder, which reads only their beginnings. Topical comparisons between chunk sets that retrieve unjudged pages carry the bias that J@10 measures. The causes offered for the known-item lead of whole pages with BM25, their loss with the dense encoder, the effect of the prefix and the effect of overlap on the budget are the site's readings and were not tested separately. None of this decides how the site's search should cut its pages: for free-text queries its full results fuse BM25F over whole pages with fields, which was not varied here, with the dense ranking of the warehouse passages, and no other cut was tried inside that fusion.

## Terms used on this page

- **Passage, chunk:** a contiguous piece of a document indexed and retrieved as a unit. **Chunking:** the rule that cuts documents into passages.
- **Discourse, semantic and window passages:** passages cut at the writer's units, at changes of subject, or every fixed number of words (Callan, 1994). **Bounded paragraphs:** paragraphs merged or split to lie between a minimum and a maximum length.
- **Token-sequence, depth score:** TextTiling's fixed-size unit of $w$ words, and the sum of the climbs from a gap's similarity to the nearest peak on each side.
- **Window W/S:** windows of $W$ words starting every $S$ words; disjoint when $S = W$, half-overlapping when $S = W/2$.
- **Context prefix:** text placed before a chunk when it is indexed, here the page title and, for sections and warehouse passages, the section heading.
- **MaxP:** scoring a page or document by its best passage.
- **Topical and known-item queries:** queries graded page by page against a stated need, and queries written for one target page.
- **J@10, condensed nDCG@10:** the share of the top ten that is judged, and nDCG@10 after unjudged pages are removed from the ranking.
- **Context budget:** the 1,000 words of the best chunks handed to a reader, the last chunk cut to fit.

## Worked problems

The problems are posed on small exact cases. The script recomputes every number and checks Propositions 1 and 2 on them.

**Problem 1 (counting windows).** A page has 1,000 words. How many windows of 100 words does it give with a stride of 50, and with a stride of 100, and how many words does each index hold?

By Proposition 1 with $n = 1{,}000$ and $W = 100$: for $S = 50$, $J = \lceil 900/50 \rceil = 18$, so there are 19 windows holding $18 \times 100 + 1{,}000 - 18 \times 50 = 1{,}900$ words, 1.9 times the page; the limit $W/S = 2$ is approached as pages grow. The count can be checked word by word: the first 50 words (0 to 49) and the last 50 (950 to 999) each lie in one window only, and every other word in two, so $2 \times 1{,}000 - 100 = 1{,}900$. For $S = 100$, $J = 9$, which gives 10 windows and exactly 1,000 words.

**Problem 2 (the overlap that keeps a span whole).** With windows of 100 words, what is the largest stride that keeps every span of 60 consecutive words whole in some window? With disjoint windows, how likely is a 30-word span to be split?

By Proposition 2 a span of $L$ words is always whole when $L \le W - S + 1$, so for $L = 60$ we need $S \le 100 - 60 + 1 = 41$. The bound is tight. With $S = 42$, take the span of words $42j + 41$ to $42j + 100$, inside the page. Window $j$ covers words $42j$ to $42j + 99$ and misses the span's last word; window $j + 1$ starts at word $42j + 42$ and misses its first; earlier windows end earlier and later ones start later. The span lies in no window. With disjoint windows a 30-word span is split for 29 of the 100 possible starting offsets, a probability of $29/100$.

**Problem 3 (pages in a budget).** A reader takes 1,000 words of chunks. At most how many pages can they come from with chunks of at least 400 words, and how many did the 400-word windows of the experiment bring in?

By Proposition 3, at most $\lceil 1{,}000/400 \rceil = 3$ pages: two whole chunks of 400 words leave 200, which the third fills in part. The experiment's 400-word windows brought 2.47 pages on average, below the bound; consecutive chunks in the ranking often come from the same page. A page's last window can be shorter than 400 words, so for these windows the bound holds only approximately.

**Problem 4 (a TextTiling boundary by hand).** After smoothing, the similarities at ten successive gaps are 0.62, 0.55, 0.31, 0.40, 0.58, 0.60, 0.52, 0.45, 0.50 and 0.57. Where do the conservative and the liberal cutoffs put boundaries, under the experiment's reading of the depth rule (depths at valleys only, population standard deviation) and under the readings of Hearst's text?

*The experiment's reading.* The valleys are at gaps 3 (0.31) and 8 (0.45), counting from 1. From gap 3 the curve climbs left to 0.62 and right to 0.60, so its depth is $(0.62 - 0.31) + (0.60 - 0.31) = 0.60$. From gap 8 it climbs left to 0.60 and right to 0.57, a depth of $(0.60 - 0.45) + (0.57 - 0.45) = 0.27$. The two depths have mean $\bar s = 0.435$ and population standard deviation $\sigma = 0.165$. The conservative cutoff is $\bar s - \sigma/2 = 0.3525$: gap 3 exceeds it and becomes a boundary, gap 8 does not. The liberal cutoff is $\bar s - \sigma = 0.27$, which gap 8's depth equals without exceeding, so the liberal rule also draws only the boundary at gap 3.

*Hearst's procedure read literally.* Climbing from every gap gives depths 0, 0.07, 0.60, 0.20, 0.02, 0, 0.08, 0.27, 0.07 and 0: a gap on a slope climbs only on the side that rises. Their mean is 0.131 and their population standard deviation 0.178, so the cutoffs are 0.042 and $-0.047$. Taking gaps deepest first, leaving out gaps of depth 0, and keeping those at least three gaps from a boundary already drawn, both cutoffs give boundaries at gaps 3 and 8. A third reading of "(if one occurs)" gives the valleys their depths and every other gap 0, with the statistics over all ten gaps: mean 0.087, population standard deviation 0.189, cutoffs $-0.008$ and $-0.102$, and again boundaries at gaps 3 and 8. Finally, with the valley depths but the sample standard deviation (0.233), the conservative cutoff is 0.318 and still draws only gap 3, while the liberal cutoff is 0.202, which gap 8 exceeds, so the liberal rule draws two boundaries. Every reading that takes the statistics over all ten gaps gives two boundaries; the answer depends on the reading, which is why the experiment states its own.

## A passage is chosen for a retriever and paid for by a reader

Passages were first a way to score long documents by their best part. Callan found that windows of a few hundred words or fewer, overlapping by half, at the size that did best on each, ranked documents about as well as whole documents did or better on each of four collections, and the two kinds of evidence together better still, while ranking by the best paragraph lost to whole documents, a loss he guessed might come from length rules that did not organize text by content; Hearst gave a way to cut text where its vocabulary changes. For a language model the passage is also what is read, so it must be findable and make sense on its own, and it is paid for by the word. The counting is exact: windows of $W$ words every $S$ words cost about $W/S$ times the text, overlap of $W - S$ words keeps every span of up to $W - S + 1$ words whole, and chunks of at least $W$ words fill a budget of $B$ words from at most $\lceil B/W \rceil$ pages. On this site's 679 snapshot pages, with plain BM25 and one small encoder, the size of the passage and the title attached to it changed retrieval more than overlap did, and the choice between headings, vocabulary shifts and fixed windows was detectable only on the known-item queries. The same whole pages that gave BM25 its best known-item ranking were the worst unit for the encoder, which reads only their opening. On these pages, which unit is right could not be judged apart from the retriever that scores it; Karpukhin et al. (2020, §2, footnote 3) say the same of the retriever and the reader together.

Other pages take the subject on. [[assembling-the-context|Assembling the Context]] arranges what is retrieved for a reader: how many passages, in what order, and which ones fill a token budget, with the top passages proved optimal when lengths are equal and values add. [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] bounds what one vector per passage can hold and returns to the encoder's 256-word-piece window. [[long-context-versus-retrieval|Long Context versus Retrieval]] weighs retrieving passages against reading the whole collection. [[nearest-neighbor-language-models|Nearest Neighbor Language Models]] takes the unit of retrieval to its smallest, a single next token, and sets RETRO's retrieved chunks beside it.

## References

- Anthropic (2024). Introducing Contextual Retrieval. Engineering post, 19 September 2024 (a vendor's report). https://www.anthropic.com/research/contextual-retrieval. Accessed 22 December 2026.
- Callan, J. P. (1994). Passage-level evidence in document retrieval. In *Proceedings of SIGIR 1994*, 302–310. https://doi.org/10.1007/978-1-4471-2099-5_31. Author's copy: https://www.cs.cmu.edu/~callan/Papers/callan794.pdf
- Chen, T., Wang, H., Chen, S., Yu, W., Ma, K., Zhao, X., Zhang, H., and Yu, D. (2024). Dense X retrieval: What retrieval granularity should we use? In *Proceedings of EMNLP 2024*, 15159–15177. https://doi.org/10.18653/v1/2024.emnlp-main.845
- Hearst, M. A. (1997). TextTiling: Segmenting text into multi-paragraph subtopic passages. *Computational Linguistics*, 23(1), 33–64. https://aclanthology.org/J97-1003/
- Karpukhin, V., Oguz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of EMNLP 2020*, 6769–6781. https://doi.org/10.18653/v1/2020.emnlp-main.550. arXiv:2004.04906; section and footnote numbers follow version 3.
- Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., Küttler, H., Lewis, M., Yih, W., Rocktäschel, T., Riedel, S., and Kiela, D. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. In *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*. arXiv:2005.11401.
