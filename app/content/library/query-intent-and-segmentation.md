---
title: Query Intent and Segmentation
summary: Two decisions made about a query before ranking. Intent: Broder's navigational, informational and transactional needs, how often each was counted, classifiers that read the words or the clicked URL, and a proof that acting on a predicted class pays only when the loss it avoids on the queries it skips outweighs the gain it forfeits. Segmentation: grouping a query's words into phrases by pointwise mutual information, by n-gram counts or by known titles, with proofs of what each rule can decide. Measured on 1,000 hand-labeled ORCAS-I queries, on Cranfield with the sequential dependence model and BM25, and on this site's search.
tags: information retrieval, query intent, query classification, query segmentation, navigational queries, pointwise mutual information, term dependence, phrase queries, Cranfield, ORCAS-I
type: article
parent: queries-and-conversations
---

On 1,000 web queries labeled by hand with Broder's three intents (ORCAS-I), Jansen and colleagues' query rules, rebuilt from the examples their paper prints, agree with the labels at macro-F1 0.457, ORCAS-I's rule comparing the query with the clicked domain at 0.552, and logistic regression on the query's words, trained on 500 of the labels, at a median 0.662 over 30 splits; the annotators consulted the clicked page in doubtful cases. A gate that acts only on queries predicted informational is proved to beat acting on every query exactly when the loss it avoids on the navigational queries it skips exceeds the gain it forfeits on the informational ones. On Cranfield's 113 test queries, keeping only word pairs inside Wikipedia-title segments cut the sequential dependence model's pairs from 11.05 to 1.42 per query and lost its gain (MAP 0.2836 against 0.2937, Holm-adjusted $p = 0.0585$), doing no better than random pairs; quoting those segments cut BM25's MAP from 0.2974 to 0.1803. Limits: one collection of long questions, one labeled set.

Among ORCAS-I's labeled queries are *cariboo coffee*, whose searcher clicked a page on cariboucoffee.com, and *best crossbow for deer hunting*, whose searcher clicked a page on crossbowcritic.com. The annotators labeled the first navigational, a search for one site, and the second informational (ORCAS-I's *abstain* remainder, where no more specific informational class fit). A rule that compares the query with the clicked domain gives both a similarity above ORCAS-I's threshold of 0.55 (0.962 and 0.625) and calls both navigational. Cranfield query 1 asks *what similarity laws must be obeyed when constructing aeroelastic models of heated high speed aircraft*. The [[term-dependence-models|sequential dependence model]] scores all 12 adjacent pairs of its analyzed words, (*what*, *similar*) and (*must*, *obei*) among them, while a reader sees a few phrases: *similarity laws*, *aeroelastic models*, *high speed aircraft*. The first two queries need to be read for the kind of answer wanted, and the third for which words belong together.

**Query intent** is the need behind a query, in Broder's (2002, §3) taxonomy navigational (reach one particular site), informational (learn something that is assumed to be on some pages) or transactional (reach a site where something further will be done: a download, a purchase). **Intent classification** assigns a query to one of these classes, from its words alone or with evidence such as the clicked result. **Query segmentation** divides a query's words into contiguous groups, each meant to stand for one concept: *(high speed aircraft) (aeroelastic models)*. Both are decided before ranking, and both are worth only what they change in the ranking: a class decides which treatment a query gets, and a segment decides which words must stand together.

This article assumes [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]], which introduces Broder's taxonomy and what intent changes in a web engine; [[term-dependence-models|Term Dependence Models]] for the sequential dependence model on Cranfield; [[phrase-queries|Phrase and Proximity Queries]]; [[mutual-information|Mutual Information]] for its pointwise form; [[query-performance-prediction|Query Performance Prediction]], whose Theorem 8 on gating is extended here; and, from statistics, [[classification-evaluation|Evaluating Classifiers]], [[measures-of-agreement|Measures of Agreement: Cohen's Kappa]], [[mcnemars-test|McNemar's Test]] and [[permutation-tests|Permutation Tests]]. It is the home of intent classification and of query segmentation. It follows Broder (2002), Jansen, Booth and Spink (2008, §5.2), Alexander, Kusa and de Vries (2022, §5), Hagen et al. (2011, §§4–5) and Saha Roy et al. (2012, §2). Every measured number is computed by `tools/experiments/queries-and-conversations/query-intent-and-segmentation.py`, which checks that each value it shows appears here; its design and predictions were frozen before the first run in `tools/experiments/queries-and-conversations/prereg/query-intent-and-segmentation.md`.

## How often each intent was counted

Broder (2002, §4) estimated the shares at AltaVista two ways, and [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] gives his figures: about a fifth to a quarter of queries navigational (24.5 percent by a pop-up survey, 20 percent by inspecting 400 logged queries), with the log data, in his words, very "soft". Later counts came out lower for navigational queries, and each was counting something different.

Rose and Levinson (2004, §4.2, Table 3) classified three samples of about 500 AltaVista queries by hand, one of them with a tool that also showed the searcher's later clicks and queries (§§4.1–4.2), the other two with an earlier version without them. They counted only the first query of each session and replaced Broder's transactional class with a *resource* class (download, entertainment, interact, obtain). Navigational queries made up 15.3, 11.7 and 13.5 percent of the three samples. They note (§4.2) that navigational sessions are likely to be short, so sampling session-initial queries may if anything overstate the navigational share against Broder's sample of all queries.

Jansen, Booth and Spink (2008) turned the classes into rules. Among other characteristics, navigational queries contain company, organization or people names or domain suffixes, or are shorter than three words; transactional queries contain terms of entertainment, downloading, obtaining or interacting, such as *lyrics*, *download* and *buy*; informational queries are the rest (§5.2, p. 1261). Run over 1,523,793 queries from the Dogpile engine, the rules called 80.6 percent informational, 10.2 percent navigational and 9.2 percent transactional (Table 4, p. 1262). Three evaluators then classified 400 of those queries by hand, and the rules disagreed with them on 25.8 percent; the errors mostly put navigational and transactional queries into the informational class, and corrected for them the authors estimate about 65, 15 and 20 percent (Table 5 and p. 1262). They add that the manual labels assume each query has exactly one intent.

Alexander, Kusa and de Vries (2022, §5.2) labeled 1,000 queries drawn at random from ORCAS, a public sample of Bing queries with clicked documents, with Broder's classes, the informational class split into factual, instrumental and an *abstain* remainder. Two information retrieval specialists labeled every query, used the clicked page "in case of doubt", agreed at Cohen's $\kappa = 0.82$ and resolved their disagreements. The labels give 17.1 percent navigational, 4.3 percent transactional and 78.6 percent informational (Table 10). ORCAS itself kept only queries "typed by k different users, for a high value of k" whose clicked page is in the TREC Deep Learning corpus (Craswell et al., 2020, §3), so its rare queries are missing.

The figures disagree because the samples, the classes and the judges differ: a self-selected survey, session-initial queries, rules that under-assign two of the classes, and a log thinned to frequent queries whose clicked page is in one corpus. None is wrong about what it counted, and none measures the share of navigational queries on the web.

## Reading intent from the words and from the click

A classifier can read the query's words, or the result the searcher clicked, which is evidence available only after the search. Alexander, Kusa and de Vries (2022, §5.1) rebuilt Jansen's rules for ORCAS-I's weak supervision, a set of labeling functions combined by a learned label model. They dropped the length rule, since 35 percent of the queries have fewer than three words and two-word queries such as *allergic rhinitis* are not navigational, and replaced the names rule by a comparison of the query with the clicked URL's domain: a query is navigational when the Levenshtein ratio

$$\frac{|a| + |b| - \mathrm{Lev}(a, b)}{|a| + |b|}$$

between the query $a$ and the domain $b$ is at least 0.55, a threshold they "empirically established". They developed the rules partly by inspecting queries from the AOL log, TREC 2014 Session and MS MARCO (§5.1). With the URL functions, their classifier agreed with the labeled set at accuracy 0.902 and macro-F1 0.822 over the three classes (Table 5); without them, navigational recall fell from 0.73 to 0.35 (§7.2), and their query-only classifier reached macro-F1 0.742 (Table 7).

Accuracy alone says little here: a classifier that calls every query informational is right 78.6 percent of the time. Macro-F1, the unweighted mean of the per-class F1 scores of [[classification-evaluation|Evaluating Classifiers]], and Cohen's $\kappa$ of [[measures-of-agreement|Measures of Agreement]] both give that classifier no credit for the classes it never predicts.

Language models have been tried on the same labeled queries. Alexander and de Vries (2025, §§4–5) prompted LLaMA-3.1 models of 8 and 70 billion parameters with the class definitions, keywords and examples, using the query alone; the ORCAS-I query-only classifier scored macro precision 0.865, recall 0.701 and F1 0.743 on the labeled set (Table 1). The 70-billion-parameter model exceeded its recall, not significantly, and both models were significantly worse in precision (§5.1); an 8-billion-parameter model fine-tuned on weak labels gained recall and still lost precision (§5.2), after just under 12 hours on one A100 GPU against about 10 minutes on a processor for the weak supervision (§6). For conversations with Bing's chat assistant, Shah et al. (2024, §3) used GPT-4 to propose and refine a taxonomy of intents, with classes such as learning and content creation beside information retrieval; two human annotators agreed on it at $\kappa = 0.762$, and GPT-4 agreed with the human majority at 0.721, on 124 conversations.

## What a predicted intent is worth

A label earns its keep only through what a system does with it. Croft, Metzler and Strohman (2010, §7.5, pp. 280–283) report TREC experiments on web pages in which [[pseudo-relevance-feedback|pseudo-relevance feedback]] helped topical searches and hurt navigational ones, and that expansion is generally not used because intent is hard to determine reliably and the benefits are variable. A system could instead expand only the queries it labels informational. Whether that pays depends on the classifier's errors, and the dependence has a simple form.

Take a treatment $T$ (expansion, say) and a gate that applies it exactly to the queries a classifier labels informational. Let $\pi_I$ and $\pi_N$ be the shares of informational and navigational queries, $r$ the share of informational queries the classifier labels informational (their recall), and $f$ the share of navigational queries it labels informational. Suppose $T$ changes a query's effectiveness by a gain with mean $G > 0$ on informational queries and a loss with mean $L > 0$ on navigational ones, and leaves transactional queries unchanged.

**Proposition 1 (when a gate on a predicted class pays).** If, within each class, the classifier's label is independent of the change $T$ makes, then the expected effectiveness of the gate minus that of applying $T$ to every query is

$$\pi_N (1 - f)\, L \;-\; \pi_I (1 - r)\, G,$$

so the gate beats applying $T$ everywhere exactly when

$$\frac{L}{G} \;>\; \frac{\pi_I (1 - r)}{\pi_N (1 - f)}.$$

On a sample of queries the right side is the number of informational queries the gate skips divided by the number of navigational queries it skips.

*Proof.* The two policies differ only on the queries the gate skips, those labeled navigational or transactional. Applying $T$ everywhere gives each such query its change; the gate gives it none. So the gate's advantage is minus the mean change over skipped queries, times their share, which is [[query-performance-prediction|Query Performance Prediction]]'s Theorem 8 with the class label as the signal. A skipped query is informational with probability $\pi_I(1 - r)$ and navigational with probability $\pi_N(1 - f)$; by the independence assumption, the expected change of a skipped informational query is $G$ and of a skipped navigational query $-L$. Summing gives the expression, which (for $f < 1$) is positive exactly when the stated inequality holds. On a sample, $\pi_I(1 - r)$ and $\pi_N(1 - f)$ are the counts of skipped informational and navigational queries divided by the same total. $\square$

A real classifier can violate the independence assumption: one whose errors fall on the informational queries that expansion helps most would do worse than the formula says. The proposition also shows what the classifier must get right. The ratio depends only on the queries the gate skips, so a classifier that labels most navigational queries informational can still pay, provided it skips almost no informational queries. The experiment below computes the ratio for each classifier on ORCAS-I; the gain and loss of an actual treatment were not measured there, so the ratios say how large $L/G$ would have to be, not whether it is.

## Which words belong together

A query of $n$ words has $n - 1$ gaps, and a segmentation either breaks or joins at each, so there are $2^{n-1}$ segmentations (Bergsma and Wang, 2007, §3.1). Their example *two man power saw* shows that the choice can change the meaning: *(two man) (power saw)* is a saw for two people, and *(two) (man power) (saw)* something else (§1). A segment can be used as a quoted phrase that every result must contain, as a unit whose proximity is rewarded in the ranking, or as a unit to replace with a related phrase: Jones et al. (2006, §3.2) segmented queries such as *(britney spears) (mp3s)* to find pairs of queries that differ in one segment.

People do not agree on segmentations much. Bergsma and Wang (2007, §4.1) had annotators segment noun-phrase queries of four or more words, drawn from the AOL query log, with improving search precision in mind. Pairs of annotators agreed on 84.0 to 84.6 percent of the break decisions and on 57.6 to 60.8 percent of whole queries. A gold standard that two people agree on six times in ten is itself uncertain, which matters for how segmenters are scored below.

## Segmenting by association

The simplest segmenter joins two adjacent words when they occur together more often than chance predicts. The **pointwise mutual information** of words $a$ and $b$ compares their joint probability with the product of their separate probabilities; Church and Hanks (1990, §4) estimated it from corpus counts as an "association ratio" with $f(a, b)$ the number of times $a$ precedes $b$ within a window, and observed, as a very rough rule, that pairs above 3 bits "tend to be interesting". For adjacent words in a collection of $|C|$ tokens,

$$\mathrm{PMI}(a, b) = \ln \frac{c(ab)\, |C|}{c(a)\, c(b)},$$

with $c(ab)$ the count of $a$ immediately followed by $b$ and $c(a)$, $c(b)$ the words' counts. Jones et al. (2006, §3.2) joined adjacent query words whose pointwise mutual information exceeded a threshold, which they set to 8.

**Proposition 2 (a threshold rule decides every gap alone).** Let each gap $i$ of a query $w_1 \dots w_n$ have a score $g_i$ that depends only on $w_i$ and $w_{i+1}$, and score a segmentation by the sum of $g_i$ over the gaps it joins. Joining exactly the gaps with $g_i > 0$ maximizes the score (gaps with $g_i = 0$ may go either way), and with $g_i = \mathrm{PMI}(w_i, w_{i+1}) - \theta$ this is the threshold rule. Changing any word other than $w_i$ and $w_{i+1}$ cannot change the decision at gap $i$.

*Proof.* Segmentations correspond one to one to subsets $J$ of the $n - 1$ gaps, the gaps left joined. The score $\sum_{i \in J} g_i$ is a sum of independent terms, one per gap, so it is maximized by including each gap with a positive term and excluding each with a negative one. The decision at gap $i$ reads only $g_i$, which reads only $w_i$ and $w_{i+1}$. $\square$

The proposition is the reason context features exist. In Bergsma and Wang's (2007, §3.2) example *bank loan amoritization schedule*, *loan amoritization* has a strong association, yet a person reads *(bank loan) (amoritization schedule)*; no rule that scores each gap alone can break a strongly associated pair because of its neighbors. With context and corpus-statistics features in a supervised classifier, they raised break-decision accuracy on their test set from 68.0 percent for a mutual-information baseline to 86.3 percent in their best configuration, and whole-query accuracy from 26.6 to 63.8 percent (Table 3). Hagen et al. (2011, §6.3) note that the classifier was trained on one annotator's segmentations and did worse against the other two.

## Segmenting by known phrases

A second family scores whole segments rather than gaps. Hagen et al. (2011, §4) scored a segmentation $S$ by

$$\mathrm{score}(S) = \sum_{s \in S,\ |s| \ge 2} |s|^{|s|}\, \mathrm{freq}(s),$$

with $\mathrm{freq}(s)$ a segment's frequency in the Google web n-grams (n-grams seen more than 40 times), a score of $-1$ for any segmentation containing a multiword segment never seen, and 0 for the unsegmented query. The factor $|s|^{|s|}$ lets a long segment beat its parts, whose frequencies are higher. Their example: *toronto blue jays* occurs 0.8 million times and *blue jays* 1.4 million, so the whole query scores $27 \times 0.8 = 21.6$ million against $4 \times 1.4 = 5.6$ million for *toronto (blue jays)*. (The paper prints 5.2 million for the second; 5.6 is the product of its own numbers, and the comparison comes out the same.)

**Proposition 3 (segment-additive scores are maximized by dynamic programming).** If a segmentation's score is a sum $\sum_{s \in S} v(s)$ of values of its segments, with $v(s) = -\infty$ for segments not allowed (Hagen et al.'s $-1$ for such a segmentation chooses the same, since the unsegmented query scores 0), then with $B(0) = 0$ and

$$B(j) = \max_{0 \le i < j} \big[ B(i) + v(w_{i+1} \dots w_j) \big],$$

$B(n)$ is the best score over all $2^{n-1}$ segmentations, found in time proportional to $n$ times the longest segment allowed. For a three-word query $abc$ under Hagen et al.'s score, the whole query is chosen exactly when $\mathrm{freq}(abc) > 0$ and $27\, \mathrm{freq}(abc) > 4 \max(\mathrm{freq}(ab), \mathrm{freq}(bc))$.

*Proof.* The last segment of a best segmentation of $w_1 \dots w_j$ is some $w_{i+1} \dots w_j$, and what precedes it must be a best segmentation of $w_1 \dots w_i$, since any better one would improve the whole; $B(j)$ tries every $i$. For three words the four segmentations score $27\,\mathrm{freq}(abc)$, $4\,\mathrm{freq}(ab)$, $4\,\mathrm{freq}(bc)$ and 0, the multiword ones only when their segments were seen. $\square$

Hagen et al. (2011, §5) then replaced the factor $|s|^{|s|}$ by Wikipedia: a segment that is a Wikipedia article title is given the largest frequency of its two-word parts (plus its length) in place of its own, and they prove (Lemma 1) that a query that is exactly one title is then kept whole. A title can still be split by its neighbors: in *times square dance*, *times square* and *square dance* are both titles, and their scoring chooses *(times square) dance* (§5). Measured on 496 queries of Bergsma and Wang's corpus, their Wikipedia-based method had the highest query accuracy and segment precision of the methods compared on the 218 queries all three annotators agreed on and when scored against the closest of the three annotators' segmentations; against annotator A, whose segmentations Bergsma and Wang trained on, Bergsma and Wang's classifier was ahead (Table 5). A known title is the same evidence [[entity-linking|Entity Linking]] uses to find names in text.

## Judging a segmentation by what it retrieves

Agreement with an annotator is not the aim; retrieval is. Saha Roy et al. (2012, §2) score a segmentation by its **oracle**: every way of quoting some of its multiword segments is sent to the engine, and the best result, by a retrieval measure, is the segmentation's score. On 500 queries of five to eight words from Bing Australia, with Lucene, the unsegmented query reached nDCG@10 0.701, the segmentation algorithms' oracles 0.704 to 0.768 and the oracle over every quoted version 0.832 (Table 3); through the Bing API, for one segmenter ("Mishra et al. + Wiki" in their tables), the unsegmented query reached 0.882, the query with every segment quoted 0.823, and the oracle 0.989 (Table 7). They found that matching measures against human segmentations ranked the segmenters differently from the retrieval measures (§4.2).

The oracle always looks good, for a reason the next proposition makes exact.

**Proposition 4 (the oracle cannot fall below the unquoted query).** For a segmentation with $m$ multiword segments, the oracle score is the best of $2^m$ quoted versions, one of which quotes nothing; so the oracle is at least the unquoted query's score, for every segmentation, including one drawn at random. If segmentation $A$'s multiword segments include all of $B$'s, the oracle of $A$ is at least that of $B$.

*Proof.* The maximum over a set is at least any of its members, and $B$'s versions are among $A$'s when $B$'s segments are among $A$'s. $\square$

So part of an oracle's advantage over the unquoted query comes from having versions to choose among, whatever the segments are; Saha Roy et al. report the oracle by definition at least the unsegmented score (§4.3), and the Cranfield experiment below measures the part that random segments also get. Quoting is a filter, and filters cost recall: Croft, Metzler and Strohman (2010, §7.5, p. 281) report that only about half of the pages judged relevant in TREC's topical web searches contain all the query terms, and a phrase filter asks for more: the terms in the query's order. Hagen et al. (2011, §6.3) ran the other comparison on 218 queries whose segmentation three annotators agreed on, taking Bing's top 50 results for the annotators' segmentation as the reference rather than judged relevance; the unquoted query recovered 0.553 of them and the two best segmenters 0.844 and 0.836.

## Segments as dependence features

A segment need not filter; it can choose which word pairs the ranking rewards. The sequential dependence model of Metzler and Croft (2005), worked on Cranfield in [[term-dependence-models|Term Dependence Models]], adds to query likelihood an exact-phrase feature and a window feature for every adjacent pair of query terms, weighted 0.85, 0.10 and 0.05 in that article. Keeping only the pairs inside segments gives a model between the two: with no multiword segments it is query likelihood, and with one segment covering the query it is the sequential dependence model. A query of $n$ terms, no two adjacent ones equal, split into $|S|$ segments has $n - |S|$ pairs left. Bendersky, Croft and Smith (2009, §3, Table 3) restricted the dependencies to segments found from the query's syntax and from query logs, on description queries of three TREC collections; CPU time fell by 50 percent against the sequential model while most of its effectiveness gains remained. Bendersky, Metzler and Croft (2010, §§1, 3) went further and learned a weight for every pair from features that include whether the pair is a Wikipedia title: in *civil war battle reenactments* the learned weights favored *war battle* over *civil war*, the segment a segmenter would pick. Their weighted model beat the unweighted one in MAP by 1.6 to 24.1 percent on TREC collections (§4.2).

## Experiments

### Cranfield: segments as pair features and as phrases

**Setup.** Cranfield's 1,400 abstracts and 225 queries, analyzed as in the collection's other articles (33 stop words removed, Porter stemmer), with the development and test halves of [[comparing-ranking-models|Comparing Ranking Models]]: 112 development queries, used only to choose the one tuned setting, and 113 test queries on which every comparison is made. Cranfield queries are full questions of 17.4 words on average, while segmentation was designed for keyword queries of a few words; on these queries the experiment says how much a segmenter keeps of the dependence model, not how it does on web queries. Four segmenters choose which of the sequential model's adjacent analyzed pairs to keep, the ranker unchanged otherwise ($\mu = 200$, window 8):

- *PMI*: join a pair when its pointwise mutual information in Cranfield is at least $\theta$, $\theta$ chosen from 0 to 6 by MAP on the development queries; $\theta = 5$ was chosen.
- *Wikipedia titles*: spans of two to six words that are titles in English Wikipedia's dump of 1 December 2026, starting and ending with a non-stop word, chosen to cover the most words (Proposition 3).
- *naive*: Hagen et al.'s score with Cranfield's own n-gram counts in place of the web's.
- *random*: for each query the same number of pairs as the title segmenter keeps, drawn at random, over 30 seeds.

Tests are paired randomization tests on per-query average precision (20,000 trials), Holm-corrected over the six comparisons of the three segmenters with query likelihood and with the full sequential model.

| Pairs kept | MAP | nDCG@10 | Pairs per query | Holm $p$ against all pairs |
|---|---|---|---|---|
| none (query likelihood) | 0.2843 | 0.3376 | 0 | |
| all adjacent pairs | 0.2937 | 0.3499 | 11.05 | |
| PMI, $\theta = 5$ | 0.2843 | 0.3365 | 0.72 | 0.4985 |
| Wikipedia titles | 0.2836 | 0.3378 | 1.42 | 0.0585 |
| naive, Cranfield counts | 0.2923 | 0.3495 | 4.60 | 1.0000 |

The naive segmenter kept 4.60 pairs per query, 42 percent of the full model's, and 85 percent of its gain in MAP over query likelihood. The other two kept none of it (0.2843 and 0.2836 against query likelihood's 0.2843). No segmenter differed significantly from query likelihood after correction. The title segmenter found a multiword title in 80 of the 113 test queries, 131 of its 149 segments two words long, and kept pairs that did no better than random ones: the random control's median MAP was 0.2848 (quartiles 0.2836 to 0.2865), with 8 of 30 seeds below the title segmenter, and the title segmenter against the random seeds' per-query mean gave $p = 0.6417$. The PMI threshold was chosen high: at $\theta = 5$ even (*panel*, *flutter*) in query 185 is not joined (Worked Problem 3), and the development MAPs over the seven thresholds, from 0.2856 to 0.2898, did not rise or fall steadily with $\theta$.

Query 1 shows what each segmenter sees. Its pairs include (*high*, *speed*) and (*speed*, *aircraft*); Wikipedia's titles join only *high speed* (*high speed aircraft* is not a title), PMI at $\theta = 5$ joins nothing, and the naive score joins *similar law*, *aeroelast model* and *high speed*. Query 185 is *experimental studies on panel flutter*; Wikipedia supplies *experimental studies* (a title) and not *panel flutter*, the query's actual subject.

**Quoting.** With the title segments quoted as phrases on BM25 (each a filter on the abstracts' analyzed positions), test MAP fell from 0.2974 to 0.1803, and 438 of the 551 relevant abstracts of the 80 queries with a quotable segment lacked at least one quoted phrase. Quoting the PMI segments gave 0.2139. The oracle over quoted versions rose to 0.3164 for the title segments, and for random segments of the same lengths to a median 0.3054 (quartiles 0.3033 to 0.3071) over 30 seeds; quoting random segments of those lengths everywhere gave a median 0.1168. The three tests against unquoted BM25 (title segments quoted, their oracle, PMI segments quoted) each gave $p = 0.00005$, the smallest a test of 20,000 trials returns. Compared after the run (not in the registered design) with the random segments' per-query mean, the title segments did better as filters, quoted everywhere ($p = 0.00005$) and by oracle ($p = 0.0040$), above all 30 seeds both times; as choices of pairs for the dependence model they did not.

**Predictions.** Registered before the run: P1 (the full sequential model reproduces MAP 0.2907 on all 225 queries) held. P2 (titles keep at most 3 pairs per query) held. P3 (titles not significantly below the full model and within 0.005 MAP, keeping half its gain) failed: 0.0101 below, keeping none of the gain, Holm $p = 0.0585$. P4 (PMI within 0.005 of the full model) failed: it matched query likelihood. P5 (random pairs at least 0.002 below titles in median, 20 of 30 seeds below) failed: random was above. P6 (the naive score joins 80 percent of occurring pairs and comes within 0.003 MAP of the full model) failed on the first part: it joined 67.1 percent of the 775 test pairs that occur in the collection, and came within 0.0014. P7 (quoting costs at least 0.05 MAP, and at least 30 percent of relevant abstracts fail the filter) held. P8 (the random oracle gains at least half the title oracle's gain) failed: 0.0080 against 0.0190.

### ORCAS-I: intent classifiers against the labels

**Setup.** The 1,000 labeled queries of ORCAS-I (version 1.0.0, CC BY 4.0; only the labeled file is used, not ORCAS-I's rules or weak labels), collapsed to Broder's three classes: 786 informational, 171 navigational and 43 transactional. The annotators consulted the clicked page when in doubt (Alexander, Kusa and de Vries, 2022, §5.2), so a method that reads the clicked URL is partly measuring agreement with how the labels were made, not reading intent from the query. Methods: always informational; Jansen's rules with the examples of terms the paper prints (its term lists are unpublished), with and without the length rule; ORCAS-I's click rule (the domain comparison in place of Jansen's names and length rules, Jansen's suffix, *www* and transactional rules kept) at its published threshold 0.55 (registered as primary), and with the threshold tuned on each training half (registered as secondary); and logistic regression with balanced class weights on word and character n-grams of the query, with and without the words of the clicked URL, over 30 stratified half splits. Deterministic methods are scored on all 1,000 queries, with bootstrap intervals for macro-F1 and exact McNemar tests between them (Holm over three); the regressions on the 30 test halves. The registration did not say what counts as a word for the *www* and *http* test; the table uses the tokenizer the registration uses elsewhere (runs of letters and digits), under which *www.bdo online banking* (labeled transactional) and *www,craiglist* and *www,wellsfargocom* (labeled navigational) all contain the word *www*. A reading chosen after the first run, words separated by spaces, marks none of the three; its results are in the second table.

| Method | Accuracy | Macro-F1 (95% interval) | $\kappa$ | Navigational precision | Navigational recall | Break-even $L/G$ |
|---|---|---|---|---|---|---|
| always informational | 0.786 | 0.293 | 0.000 | | 0.000 | |
| Jansen's rules | 0.624 | 0.457 (0.403 to 0.506) | 0.168 | 0.265 | 0.556 | 2.80 |
| Jansen's rules, no length rule | 0.820 | 0.521 (0.462 to 0.573) | 0.304 | 0.976 | 0.234 | 0.40 |
| click rule, 0.55 | 0.761 | 0.552 (0.494 to 0.604) | 0.379 | 0.437 | 0.649 | 1.31 |

With *www* and *http* read only as words separated by spaces (chosen after the first run):

| Method | Accuracy | Macro-F1 (95% interval) | $\kappa$ | Navigational precision | Navigational recall | Break-even $L/G$ |
|---|---|---|---|---|---|---|
| Jansen's rules | 0.624 | 0.457 (0.403 to 0.506) | 0.167 | 0.265 | 0.556 | 2.80 |
| Jansen's rules, no length rule | 0.818 | 0.516 (0.456 to 0.567) | 0.291 | 1.000 | 0.222 | 0.42 |
| click rule, 0.55 | 0.761 | 0.552 (0.495 to 0.604) | 0.378 | 0.439 | 0.649 | 1.31 |

The length rule called 252 informational queries navigational. Without it almost every query the rules call navigational is navigational (precision 0.976; 1.000 under the reading chosen after the run), and they find only 23.4 percent of the navigational queries (22.2 percent under that reading). The click rule against Jansen's rules was right on 219 queries where they were wrong and wrong on 82 where they were right (Holm-adjusted McNemar $p = 2.9 \times 10^{-15}$); against the rules without the length rule it was right on 71 and wrong on 130 ($p = 3.8 \times 10^{-5}$; 73 and 130, $p = 7.7 \times 10^{-5}$, under the reading chosen after the run), its gain in navigational recall paid for by informational queries whose searchers clicked a site with a similar name, such as *best crossbow for deer hunting*. Over the 30 splits, the click rule with its threshold tuned on the training half (0.65 in 26 splits) reached a median macro-F1 of 0.594, against 0.543 at 0.55 on the same halves (0.597, with 0.65 in 27 splits, under the reading chosen after the run). Logistic regression on the query alone reached a median 0.662 (quartiles 0.640 to 0.693), with navigational recall 0.363 and precision 0.726, and adding the URL's words raised the median to 0.677 (quartiles 0.659 to 0.698) and navigational recall to 0.597; the URL variant was ahead in 20 of 30 splits (Wilcoxon $p = 0.0427$, indicative only, since the splits overlap). Both regressions were above the click rule at 0.55 in all 30 splits. Each split trained on 500 queries, against ORCAS-I's two million weakly labeled ones; its query-only classifier's 0.742 was measured on all 1,000.

The break-even column applies Proposition 1: the gate that treats only queries labeled informational beats treating every query when $L/G$ exceeds the ratio. Jansen's rules skip 266 informational and 95 navigational queries, so expansion would have to cost a navigational query 2.80 times what it gives an informational one before gating on them paid; without the length rule they skip 16 and 40, a ratio of 0.40 (16 and 38, 0.42, under the reading chosen after the run); the click rule 145 and 111, 1.31. The regressions' medians over test halves were 0.43 on the query and 0.82 with the URL. No treatment's $G$ and $L$ were measured on these queries.

**Predictions.** P9 (Jansen's rules: accuracy 0.65 to 0.80, macro-F1 at most 0.60, navigational precision at most 0.35) failed on accuracy, 0.624. P10 (the click rule: navigational recall at least 0.60, macro-F1 at least 0.10 above Jansen's rules, significant) failed by its margin: recall 0.649 and significant, but 0.095 above. P11 (query-only regression median 0.55 to 0.70; with URL words at least 0.70 and ahead in 25 of 30 splits) failed on the second part. P13 (break-even above 1 for every query-only method and below 1 for the click rule) failed on both sides: 0.40 for the rules without length and a median 0.43 for the query-only regression, 1.31 for the click rule. These outcomes, and P9's and P10's, are the same under both readings of *www*. P12, a language-model arm, was dropped before the run.

### This site's search: quoting known phrases

**Setup.** This site's search engine has no segmenter: a multiword phrase in a free-text query is a filter only when the searcher quotes it (or, for a hyphenated word such as *k-means*, marks it with `+` or a field prefix), and a quoted phrase is matched by position, a stop word in it counting as a position that must hold that stop word (`app/query.py` and `_phrase_ok` in `app/search.py`), while its words are still scored as terms. A query with a quoted phrase is ranked by BM25F alone, without the dense ranking fused into other full results (`app/hybrid.py`); the experiment therefore ranks both the unquoted and the quoted queries with BM25F and the title bonus alone, spelling correction off. The 58 known-item queries of `tools/search/queries.tsv`, each with its target page, were segmented by Wikipedia's titles and by this site's own page titles, and every multiword segment quoted.

**Results.** Wikipedia's titles found a segment in 29 of the 58 queries; quoting changed the target's rank for 2 and removed the target from the results for both, lowering the mean reciprocal rank from 0.9626 to 0.9397 ($p = 0.4944$), and the oracle over quoted versions equaled the unquoted query. The two losses were *"rocchio algorithm"*, whose target writes *Rocchio's update*, *Rocchio update* and *Rocchio's formula* and never the quoted phrase, and *watch a "web page" for changes*, whose target writes of *pages* and *websites*. The site's own titles found a segment in 12 queries and changed nothing. P14 (at most 10 changes, mean reciprocal rank within 0.03, no significant change) held; P15 (at least one target filtered out because its page writes the phrase differently, by a hyphen, a plural or a word between) held in part: two were filtered out, both because the pages use other words.

## What is proved here, what is cited, what the experiments show

**Proved here:** the condition under which a gate on a predicted class beats treating every query, and its form as a ratio of skipped queries (Proposition 1); that a threshold on a pairwise score decides each gap alone and maximizes the gap-additive score (Proposition 2); the dynamic program for segment-additive scores and the three-word condition for Hagen et al.'s score (Proposition 3); that the oracle over quoted versions is never below the unquoted query and grows with the segments offered (Proposition 4).

**Cited, not proved:** every published share, agreement and accuracy above; Hagen et al.'s Lemma 1; the definitions of the sequential dependence model (Metzler and Croft, 2005, as described by Bendersky, Metzler and Croft, 2010) and of the methods each section names.

**What the experiments show:** on Cranfield's test queries, which are long questions, segmenting by PMI or by Wikipedia titles kept almost none of the sequential dependence model's gain, and the title segments chose pairs no better than random ones; the naive score with Cranfield counts kept 85 percent of the gain with 42 percent of the pairs; quoting title segments as filters cost BM25 0.117 MAP, though title segments filtered better than random spans (a comparison added after the run). On ORCAS-I's labels, every simple classifier fell below the macro-F1 of 0.822 that ORCAS-I's weak supervision with URL functions reached, the click rule's advantage partly reflects how the labels were made, and the break-even ratios ranged from 0.40 to 2.80. On this site, quoting Wikipedia-title phrases changed 2 of 58 known-item queries, both for the worse, and quoting the site's own titles changed none.

## Questions the experiments leave open

- **Why did the naive score keep the gain when the other segmenters did not?** In this article's reading, it keeps the pairs that occur most often in the collection, which are the pairs whose exact-phrase feature has the most evidence, while a high PMI threshold keeps rare pairs and Wikipedia's titles keep general phrases. Restricting the sequential model to the $k$ most frequent pairs per query, for the same $k$ as each segmenter, would test it.
- **Would segmentation do better on keyword queries?** Cranfield's questions are not what the segmenters were built for. Repeating the first experiment on a collection with short title queries and judgments, such as TREC Robust 2004's titles, would answer it.
- **Does a gate on intent pay for a real treatment?** Proposition 1 needs $L$ and $G$. Measuring the change pseudo-relevance feedback makes on navigational and informational queries of a collection with judged known-item and topical queries, and comparing it with the break-even ratios here, would say whether any classifier above clears the bar.
- **How much of the click rule's agreement comes from the annotation?** Relabeling a sample of ORCAS-I's queries without showing the clicked page, and scoring the click rule against both sets of labels, would separate the two.

## Terms used on this page

- **Query intent**: the need behind a query; in Broder's taxonomy navigational, informational or transactional.
- **Intent classification**: assigning a query to an intent class, from its words or with evidence such as the clicked result.
- **Weak supervision**: training labels produced by rules (labeling functions) combined by a model, in place of hand labels.
- **Levenshtein ratio**: $(|a| + |b| - \mathrm{Lev}(a, b)) / (|a| + |b|)$ for strings $a$ and $b$, with $\mathrm{Lev}$ the edit distance.
- **Break-even ratio**: for a gate that treats queries labeled informational, the ratio of navigational loss to informational gain above which the gate beats treating every query (Proposition 1).
- **Query segmentation**: dividing a query's words into contiguous groups, each meant as one concept.
- **Pointwise mutual information**: $\ln \frac{P(a, b)}{P(a) P(b)}$ for a pair of words, estimated here from adjacent counts.
- **Naive segmentation score**: Hagen et al.'s $\sum |s|^{|s|} \mathrm{freq}(s)$ over multiword segments.
- **Quoted version, oracle**: a query with some of its segments quoted; the best of all quoted versions by a retrieval measure.

## Worked problems

**Problem 1 (a gate on predicted intent).** A collection of 1,000 queries has 700 informational, 200 navigational and 100 transactional ones. A classifier labels 630 of the informational and 50 of the navigational queries informational. Expansion raises average precision by $G = 0.02$ on informational queries and lowers it by $L = 0.03$ on navigational ones, and leaves transactional queries unchanged. Is expanding only the queries labeled informational better than expanding all, and by how much?

*Solution.* By Proposition 1 only the skipped queries matter: the gate skips $700 - 630 = 70$ informational and $200 - 50 = 150$ navigational queries. The break-even ratio is $70 / 150 = 0.467$, and $L/G = 1.5$ exceeds it, so the gate wins. Its advantage in MAP is $(150 \times 0.03 - 70 \times 0.02) / 1{,}000 = (4.5 - 1.4)/1{,}000 = 0.0031$. Against expanding nothing, the gate gains $(630 \times 0.02 - 50 \times 0.03)/1{,}000 = 0.0111$, so expanding all gains $0.0111 - 0.0031 = 0.0080$, which checks: $(700 \times 0.02 - 200 \times 0.03)/1{,}000 = 0.0080$. The classifier keeps three in four navigational queries out of the informational class; one that labeled all of them informational would skip no navigational query and could not beat expanding all.

**Problem 2 (the naive score on a three-word query).** In some corpus *high speed* occurs 300 times, *speed aircraft* 40 times and *high speed aircraft* 50 times. Which segmentation does Hagen et al.'s naive score choose, and how rare can *high speed aircraft* become before the choice changes?

*Solution.* The four segmentations score $27 \times 50 = 1{,}350$ for the whole query, $4 \times 300 = 1{,}200$ for *(high speed) aircraft*, $4 \times 40 = 160$ for *high (speed aircraft)* and 0 for no segments, so the whole query wins. By Proposition 3 it stays whole while $27\,\mathrm{freq} > 4 \times 300 = 1{,}200$, that is while the three-word phrase occurs more than $1{,}200/27 = 44.4$ times, so at 44 or fewer occurrences *(high speed) aircraft* wins. A three-word segment must occur at least $4/27$, about 15 percent, as often as its more frequent two-word part.

**Problem 3 (pointwise mutual information on Cranfield).** Cranfield's analyzed abstracts hold 156,309 tokens; *panel* occurs 231 times, *flutter* 282 times, and *panel* is immediately followed by *flutter* 32 times. Is the pair joined at the experiment's threshold $\theta = 5$?

*Solution.* $\mathrm{PMI} = \ln \frac{32 \times 156{,}309}{231 \times 282} = \ln \frac{5{,}001{,}888}{65{,}142} = \ln 76.78 = 4.34$, about 6.26 bits. The pair occurs 77 times as often as independence predicts, and still falls below $\theta = 5$, so the PMI segmenter does not join the phrase that names query 185's subject. By Proposition 2 nothing else in the query could change that. The threshold was chosen on the development queries, where $\theta = 5$ scored a MAP of 0.2898 against 0.2866 at $\theta = 0$.

**Problem 4 (an oracle on random segments).** A query has two multiword segments $A$ and $B$. Its unquoted average precision is 0.30; quoting $A$ gives 0.25, quoting $B$ 0.40, and quoting both 0.10. A random segmentation of the same query offers one segment $C$, and quoting it gives 0.33. Compare the oracles and the all-quoted scores.

*Solution.* The first segmentation's oracle is $\max(0.30, 0.25, 0.40, 0.10) = 0.40$ and the random one's $\max(0.30, 0.33) = 0.33$; both are at least 0.30, as Proposition 4 requires of any segmentation. Quoting everything gives 0.10 and 0.33. An oracle comparison credits the first segmentation with 0.07 more; an all-quoted comparison credits the random one with 0.23 more. Neither number is the effect of a segmenter a system would run, which must choose one version without the judgments.

## An intent label or a phrase is worth what it changes in the ranking

A predicted intent and a predicted phrase are both decisions about the query made before ranking, and both are judged by what they change. For intent, Proposition 1 reduces the value of a gate to the queries it skips: it pays only when the loss avoided on skipped navigational queries exceeds the gain forfeited on skipped informational ones, and on ORCAS-I's labels the ratio that sets the bar ran from 0.40 to 2.80 across simple classifiers, with no treatment measured. For segmentation, how well segments agree with a person says little about retrieval (Saha Roy et al. found the two rank segmenters differently); on Cranfield's long questions, segments from Wikipedia's titles chose dependence pairs no better than chance, the count-based naive score kept most of the dependence model's gain, and quoting title segments as filters lost more than a third of BM25's MAP while an oracle over quoted versions gains even with random segments.

[[term-dependence-models|Term Dependence Models]] has the model whose pairs the segmenters chose, and [[phrase-queries|Phrase and Proximity Queries]] the positional index that phrase filters run on. [[query-performance-prediction|Query Performance Prediction]] proves the gating identity behind Proposition 1 for a continuous signal, and [[deciding-whether-to-retrieve|Deciding Whether to Retrieve]] applies it to a model's decision to search. [[asking-clarifying-questions|Asking Clarifying Questions]] and [[query-autocompletion|Query Autocompletion]] are the other articles on the query itself.

## In Python

The break-even ratio of Proposition 1 from a classifier's labels, and Hagen et al.'s naive score by the dynamic program of Proposition 3, checked on Worked Problems 1 and 2:

```python
def break_even(gold, predicted):
    """L/G above which treating only queries labeled 'inf' beats treating all (Proposition 1)."""
    skipped_inf = sum(g == 'inf' and p != 'inf' for g, p in zip(gold, predicted))
    skipped_nav = sum(g == 'nav' and p != 'inf' for g, p in zip(gold, predicted))
    return skipped_inf / skipped_nav if skipped_nav else float('inf')

def naive_segmentation(words, freq, longest=5):
    """Best segmentation under sum of |s|^|s| freq(s) over multiword segments; unseen segments not allowed."""
    n = len(words)
    best, cut = [0] * (n + 1), [0] * (n + 1)
    for j in range(1, n + 1):
        best[j], cut[j] = best[j - 1], j - 1                  # word j as a segment of its own
        for size in range(2, min(longest, j) + 1):
            f = freq.get(tuple(words[j - size:j]), 0)
            if f > 0 and best[j - size] + size ** size * f > best[j]:
                best[j], cut[j] = best[j - size] + size ** size * f, j - size
    segments, j = [], n
    while j > 0:
        segments.append(' '.join(words[cut[j]:j]))
        j = cut[j]
    return best[n], segments[::-1]

gold = ['inf'] * 700 + ['nav'] * 200 + ['trans'] * 100
pred = ['inf'] * 630 + ['nav'] * 70 + ['inf'] * 50 + ['nav'] * 150 + ['trans'] * 100
print(round(break_even(gold, pred), 3))                       # 0.467
freq = {('high', 'speed'): 300, ('speed', 'aircraft'): 40, ('high', 'speed', 'aircraft'): 50}
print(naive_segmentation(['high', 'speed', 'aircraft'], freq))  # (1350, ['high speed aircraft'])
freq[('high', 'speed', 'aircraft')] = 44
print(naive_segmentation(['high', 'speed', 'aircraft'], freq))  # (1200, ['high speed', 'aircraft'])
```

## References

- Alexander, D., and de Vries, A. P. (2025). In a few words: Comparing weak supervision and LLMs for short query intent classification. In *Proceedings of SIGIR 2025*. arXiv:2504.21398. Read in the arXiv version (v2).
- Alexander, D., Kusa, W., and de Vries, A. P. (2022). ORCAS-I: Queries annotated with intent using weak supervision. In *Proceedings of SIGIR 2022*, 3057–3066. Read in the arXiv version (v2). Data: TU Wien research data, DOI 10.48436/pp7xz-n9a06, version 1.0.0, CC BY 4.0.
- Bendersky, M., Croft, W. B., and Smith, D. A. (2009). Two-stage query segmentation for information retrieval. In *Proceedings of SIGIR 2009*, 810–811.
- Bendersky, M., Metzler, D., and Croft, W. B. (2010). Learning concept importance using a weighted dependence model. In *Proceedings of WSDM 2010*, 31–40.
- Bergsma, S., and Wang, Q. I. (2007). Learning noun phrase query segmentation. In *Proceedings of EMNLP-CoNLL 2007*, 819–826.
- Broder, A. (2002). A taxonomy of web search. *SIGIR Forum*, 36(2), 3–10.
- Church, K. W., and Hanks, P. (1990). Word association norms, mutual information, and lexicography. *Computational Linguistics*, 16(1), 22–29.
- Craswell, N., Campos, D., Mitra, B., Yilmaz, E., and Billerbeck, B. (2020). ORCAS: 18 million clicked query-document pairs for analyzing search. In *Proceedings of CIKM 2020*, 2983–2989. Read in the arXiv version (2006.05324v2).
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §7.5 (pp. 279–283). Addison-Wesley. Authors' PDF edition; page numbers follow it.
- Hagen, M., Potthast, M., Stein, B., and Bräutigam, C. (2011). Query segmentation revisited. In *Proceedings of WWW 2011*, 97–106.
- Jansen, B. J., Booth, D. L., and Spink, A. (2008). Determining the informational, navigational, and transactional intent of Web queries. *Information Processing & Management*, 44(3), 1251–1266.
- Jones, R., Rey, B., Madani, O., and Greiner, W. (2006). Generating query substitutions. In *Proceedings of WWW 2006*, 387–396.
- Metzler, D., and Croft, W. B. (2005). A Markov random field model for term dependencies. In *Proceedings of SIGIR 2005*, 472–479. Cited from Bendersky, Metzler and Croft (2010).
- Rose, D. E., and Levinson, D. (2004). Understanding user goals in web search. In *Proceedings of WWW 2004*, 13–19.
- Saha Roy, R., Ganguly, N., Choudhury, M., and Laxman, S. (2012). An IR-based evaluation framework for web search query segmentation. In *Proceedings of SIGIR 2012*, 881–890. Read in the arXiv version (1111.1497v4).
- Shah, C., White, R. W., Andersen, R., Buscher, G., Counts, S., Das, S. S. S., Montazer, A., Manivannan, S., Neville, J., Ni, X., Rangan, N., Safavi, T., Suri, S., Wan, M., Wang, L., and Yang, L. (2024). Using large language models to generate, validate, and apply user intent taxonomies. arXiv:2309.13063v3.
