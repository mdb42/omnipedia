# Preregistration: question selection on Qulac and asking against hedging on Cranfield (for `asking-clarifying-questions`)

Written 2026-12-23 before the experiment was run, after the main session's review of the plan. Nothing below changes
after it is frozen; any later change is listed in the writer's memo and marked on the page as made after the run.

Script: `tools/experiments/queries-and-conversations/asking-clarifying-questions.py`, writing
`data/asking-clarifying-questions.json`. No sampled randomness in any policy (every random policy is an exact mean
over its pool); the tests use fixed seeds (randomization test: 20,000 sign flips, seed 1; bootstrap: 10,000
resamples, seed 20261223).

## Numbers seen before these predictions were written

- Cranfield: 205 content bigrams occur in two or more queries (145 in 2, 34 in 3, 26 in 4 to 23). The four queries
  containing `panel flutter` are 111, 185, 190, 191; BM25 nDCG@10 of the two-word query `panel flutter` against each
  query's judgments: 0.376, 0.728, 0.278, 0.549; of each full query: 0.281, 0.807, 0.414, 0.216; their relevant sets
  overlap (191's shares 5, 6 and 5 documents with 111's, 185's and 190's). The five queries containing `creep
  buckling` (132 to 136) with the same two numbers each. Mean over the 205 heads of the facet-averaged nDCG@10: head
  0.154, full queries 0.385.
- Qulac stored evaluation: per topic-facet, mean over facets of the best and worst question's MRR@100 with the answer
  (0.5677, 0.0974) and of the mean over questions (0.3235 with the answer, 0.2415 without); mean best P@1 0.4987, mean
  P@1 over questions 0.2258. Structure: 198 topics with values, evaluated facets per topic 1 (2 topics), 2 (12), 3
  (72), 4 (68), 5 (28), 6 (16); 2,626 of 2,642 (topic, question) pairs have values for every evaluated facet; a
  question's number identifies its text within a topic.

Nothing else (no oracle per topic or head, no policy, no hedge, no coverage, no correlation) was computed.

## A. Qulac: one question per topic

Data: `qulac.json` from github.com/aliannejadi/qulac at commit `89d156280b75b2107bec9d719bfcbab76e54ce96` (MIT),
SHA-256 `da3c775efcb88e0cb48a530445812ee2a896d36b443459c7847cfdcef8024838`; `eval_hist012_dict.tar.gz` from
ciir.cs.umass.edu/downloads/qulac/data/ql_evaluations/ (MIT), SHA-256
`f32a7aaa19c8fbd4a4157c8661b8e90b1a1678eb7bf62d48256ba40947a4488f`, read by an unpickler that refuses every global
except `numpy.core.multiarray.scalar` and `numpy.dtype`. Single-turn keys `topic-facet-question-flag`: flag 1 = with
the answer, 0 = question without answer. Downloaded to the temp folder; derived values cached there; nothing derived
is committed but the JSON of results.

- Topics: those with at least 2 evaluated facets (196). Facets: evaluated facets, weighted equally within a topic;
  topics weighted equally. Questions of a topic: those with values (both flags) for every evaluated facet of the topic.
- Measures: MRR@100 (headline), P@1, nDCG@1, nDCG@5, nDCG@20.
- Policies, one question per topic for all its facets:
  1. Random: exact mean over the topic's questions.
  2. Per-topic oracle: the question with the best facet-averaged value (chosen and scored on the same facets: an upper
     bound, reported descriptively, never tested).
  3. Per-facet oracle (Qulac's BestQuestion: best question for each facet; knows the facet): upper bound, descriptive.
     Also computed over all of each facet's questions to reproduce the paper's 0.5677.
  4. Held-out choice: topics with at least 4 evaluated facets (112). For every split of the facets into a selection set
     of size floor(n/2) and a scoring set (the rest), all splits enumerated, choose the question with the best mean on
     the selection set (ties: lowest question number) and score it on the scoring set; random is scored on the same
     scoring set. Topic value: mean over its splits. Selection uses the same measure that is scored.
  5. Answer entropy: polarity of each facet's answer (token "yes" present: yes; else token "no" present: no; else
     other; tokens = lowercase runs of letters), entropy of the polarity distribution over the topic's facets; the
     question with the largest entropy (ties: lowest question number). Sees every facet's answer, no judgment.
  6. The random question without its answer (flag 0, exact mean).
- Tests (paired randomization over topics, MRR@100, Holm over these three): held-out choice vs random (on the 112
  topics); answer entropy vs random (196 topics); random with answer vs random without (196 topics).
- Predictions:
  - A1 (descriptive): the per-topic oracle's MRR is between 0.38 and 0.48, and closes less than half of the gap between
    random and the per-facet oracle.
  - A2: the held-out choice beats random (Holm-adjusted p < 0.05) but recovers less than a third of the per-topic
    oracle's margin over random on the same 112 topics.
  - A3: answer entropy is not detectably better than random (Holm-adjusted p > 0.05).
  - A4 (descriptive): the per-topic oracle's relative gain over random is larger at P@1 than at nDCG@20.
  - A5: the answer helps: random with answer beats random without (Holm-adjusted p < 0.01).

## B. Cranfield: asking against hedging

Data: Cranfield through ir_datasets with `../cranfield/cranexp.py` (analyzer, BM25 k1 = 1.2, b = 0.75, nDCG@10 with
gain 5 - grade; judged grades below 1 count as nonrelevant).

- Heads: every pair of adjacent query stems (after cranexp's analyzer) that occurs in two or more of the 225 queries,
  where neither stem is in cranexp's stop list or in the list `what which who how can could do does did have has been
  being made make given anyon ha investig avail paper deal us possibl doe there are is any`, and neither contains a
  digit (205 heads). Facets: the queries containing the pair; prior uniform. Head query: the two stems.
- Success@k for a facet: at least one document judged relevant (grade >= 1) to it in the top k.
- B1 (judgments only): for k = 1, 3, 10, the best hedged list's facet-averaged success@k (maximum coverage by k
  documents among those relevant to some facet), solved exactly by branch and bound with a 60-second limit per head
  and k (past the limit: the greedy value and the bound are reported, and the page says so). V_k = 1 - that value. Also
  the one-facet-per-document formula 1 - min(k, |F|)/|F|.
- B2 (BM25 and simulated questions). Pool: the 20 stems with the largest clarity contribution
  p log2(p / P_c) in the head's query model over its top 10 BM25 documents (Jelinek-Mercer document weight 0.6, as
  `query_performance_prediction.py`), excluding head stems, stop and listed function stems, and stems with a digit;
  ties by stem. Question: "Are you interested in <term>?"; the facet answers yes iff the stem is among its query's stems.
  Yes: BM25(head + stem); no: BM25(head). Policies: none (head); random term (exact mean over the pool); most probable
  term (largest query-model probability); most balanced term (share of the top 10 documents containing it nearest 1/2;
  ties by larger query-model probability); predicted gain (that share times WIG@5(head + stem) - WIG@5(head));
  held-out choice (leave one facet out: for each facet, the term with the best mean nDCG@10 over the head's other facets,
  ties by pool order, scored on the left-out facet); per-head oracle (best facet-averaged nDCG@10, chosen and scored on
  the same facets: an upper bound, descriptive); five-option pane (the five most probable terms; the facet picks the
  first, in pane order, among its query's stems, else none); revealing reference (BM25 on the facet's full query).
  Hedge (no question): xQuAD over the head's top 100 BM25 documents, aspects = the five most probable pool terms,
  P(a|q) = their shares of the top 10 normalized to sum 1, P(d|q) and P(d|a) = BM25 scores of head and head + term
  divided by their maximum over the 100 candidates, lambda = 0.5 (not tuned). Measures per facet: nDCG@10, success@1,
  success@3, success@10; facet-averaged per head.
- B3: Kendall's tau-b between the head's clarity score (bits; query model over every document containing a head
  term, as the main Clarity of `query_performance_prediction.py`) and the gain in facet-averaged nDCG@10 over the head
  alone of (i) the per-head oracle, (ii) the predicted-gain policy, (iii) the held-out choice; bootstrap 95% intervals
  over heads.
- Tests: paired randomization over the 205 heads (they are not independent: one query is a facet of several heads,
  which the page says), Holm over six: predicted gain vs random, most balanced vs random, held-out vs random (nDCG@10);
  pane vs predicted gain (nDCG@10); predicted gain vs hedge at success@1 and at success@10. The same six also over
  queries (each query's mean, over the heads it belongs to, of the per-facet difference), reported beside.
- Predictions:
  - B1: median V_1 over heads with at least 3 facets is above 0 and below the one-facet formula's median; V_10 = 0
    for at least 80% of heads.
  - B2a (descriptive): the per-head oracle raises mean nDCG@10 from 0.154 to at least 0.20, below the full queries'
    0.385.
  - B2b: predicted gain beats random (Holm p < 0.05); most balanced does not (p > 0.05).
  - B2c: the held-out choice beats random (Holm p < 0.05).
  - B2d: the pane beats predicted gain (Holm p < 0.05).
  - B2e: predicted gain's advantage over the hedge is larger at success@1 than at success@10, and at success@10 it
    is not significantly above the hedge.
  - B2f: among (head, facet) pairs answering yes under the predicted-gain policy, at least 10% lose nDCG@10.
  - B3: tau with the predicted-gain gain between -0.25 and 0 with the interval's upper end below 0; tau with the
    oracle gain reported beside it.

Run time: estimated under 10 minutes on the CPU.
