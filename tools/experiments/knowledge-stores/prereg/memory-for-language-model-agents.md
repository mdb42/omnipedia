# Preregistration: retrieval from an agent's memory on LongMemEval_S (for `memory-for-language-model-agents`)

Written 2026-12-23 before any full run. Only smoke runs on 20 questions (the first of each type in turn, file order) were made; their
numbers were used to check the code, not to choose anything. Nothing below changes after "go"; any change is
reported in EXP-MEMO.md with its reason.

Script: `WT/tools/experiments/knowledge-stores/memory-for-language-model-agents.py` with `agentmem.py` (their
docstrings state every rule below in full).

## Data
- Hugging Face `xiaowu0162/longmemeval-cleaned` at revision `98d7416c24c778c2fee6e6f3006e7a073259d48f`, file
  `longmemeval_s_cleaned.json`, 277,383,467 bytes, SHA-256
  `d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442` (MIT). Cached in `%TEMP%\agent-memory-cache\`.
- 470 questions (the 30 `_abs` abstention questions left out): single-session-user 64, single-session-assistant 56,
  single-session-preference 30, multi-session 121, knowledge-update 72, temporal-reasoning 127.
- A memory is a session; a question's candidates are its own haystack sessions (38-62); gold = `answer_session_ids`.
  The query is the question text alone.
- Ages: days at minute resolution from the session's `haystack_dates` entry to `question_date`. 1,305 candidate
  sessions (70 of them gold, all in temporal-reasoning and knowledge-update questions) are dated up to 0.99 days
  after the question's timestamp, on its day; their age is set to 0. Power law uses t = age + 1 day.

## Scorers and grids (fixed)
- Relevance: exact (distinct question words, after the stated stop list, present as whole lowercase words; grep-like),
  BM25 (own implementation, k1 = 1.2, b = 0.75, Porter stems, statistics over the question's haystack), dense
  (site MiniLM; each turn cut into 254-piece windows, a turn's vector the mean of its windows; two variants, the
  session as the mean of its turn vectors or its best turn, chosen on dev per split as one arm "dense").
- Recency: exp 0.5^(age/h), h in {1, 7, 30, 90, 365}; pow1 = ACT-R base level with creation only, ln t^-d; powM =
  ln of the sum of t^-d over creation and each strictly later session of the same haystack sharing a kept entity;
  d in {0.3, 0.5, 0.7}.
- Entities: the deterministic rule in `agentmem.py` (capitalized runs; a single word only off sentence start; leading
  stop words dropped; kept if in 2 to 1% of the 17,599 unique sessions).
- Combination: min-max per question, rel + w * rec; or rank fusion 1/(60 + rank rel) + w/(60 + rank rec); w in
  {0, 0.1, 0.25, 0.5, 1} (w = 0 is relevance alone). The combiner is part of each arm's grid.
- PPR (damping here = probability of following an edge; restart alpha = 1 - damping): graphs entity (shared kept entities, weight = sum of within-question idf ln(N/df)) and knn (5 nearest by cosine
  of session mean vectors, symmetrized); seeds the top m in {3, 5} of the seed ranking, weighted by min-max seed
  score; damping (probability of following an edge) in {0.15, 0.5, 0.85}; fan-normalized (row-stochastic; isolated
  sessions keep their activation) or not (W divided by its largest row sum); final minmax(seed) + beta *
  minmax(PPR), beta in {0.1, 0.25, 0.5, 1}. Seed scorer: each split's dev-best Q1 configuration ("best-q1"); and,
  for the comparison with query-time arms, BM25 alone.
- Query-time: RM3 on BM25 (feedback sessions {5, 10}, terms {10, 20}, original-query weight lambda in {0.3, 0.5,
  0.7}); second hop: BM25 with the question plus the kept entities of the top 1 or 3 first-pass sessions.

## Settings expected to be identical (reported as checks, not findings)
The grid stays as registered, but these settings must give identical results, and the script asserts it:
- pow1 under min-max: -d ln t normalizes to (ln t_max - ln t)/(ln t_max - ln t_min) whatever d is, so the three d
  values of pow1 + mm are one setting (rows asserted equal to 1e-12). With one access, d is inert under min-max.
- Under rank fusion, exp (every h) and pow1 (every d) give the same order of recency, so the same fused ranking for
  every w (rows asserted exactly equal).
- Recency alone: exp, pow1 and age give the same order (asserted per question: strictly decreasing in age, equal
  ages tie).
So pow1 can differ from exp only through min-max with exp's h (the shape of the curve after normalization); powM is
the only rule where d matters for ranking. Dev ties between identical settings fall to grid order (exp listed before
pow1, smaller h/d first).

## Recorded details
- Age offset and same-day sessions: age = (question timestamp - session timestamp) in days at minute resolution,
  clipped at 0 (1,305 candidate sessions, 70 gold, dated up to 0.99 day after the question on its day); power law
  uses t = age + 1 day. Exponential uses the age itself. "Later" for powM accesses means a strictly later
  timestamp; an access's age is clipped the same way.
- Session vectors: both "mean" (cosine with the normalized mean of the session's unit turn vectors) and "best turn"
  (max cosine over turns) are computed; the dense arm picks between them on dev per split. A turn's vector is the
  normalized mean of its 254-piece windows. The knn graph always uses the mean vectors.
- RRF constant: 60; ranks are average ranks for ties.
- PPR: personalization over the top m of the seed ranking (min-max seed scores), weights proportional to those
  scores (uniform if all zero); the m-th place's ties are broken by haystack position. The script's "damping" c is
  the probability of following an edge; the restart probability alpha = 1 - c, so c in {0.15, 0.5, 0.85} is alpha in
  {0.85, 0.5, 0.15} (HippoRAG's 0.5 is in both). Sessions with no edges: fan-normalized walk gives them a self-loop
  (they keep their activation); the unnormalized walk leaves their row zero (activation only from restart).
- Ties in every measure: the expected value over a uniformly random order of tied sessions (Recall@k per gold
  session clip((k - #higher)/#equal, 0, 1); MRR and all-in-top-k exactly by combinatorics; checked against brute
  force enumeration); in Q3 a tie between the newer and older gold counts 1/2. Dev selection ties: MRR, then grid
  order.
- Question counts: single-session-user 64, single-session-assistant 56, single-session-preference 30, multi-session
  121, knowledge-update 72, temporal-reasoning 127 (470). Knowledge-update questions with at least two gold sessions:
  72 of 72 (each has exactly two, no equal timestamps).

## Measures
Recall@5 (primary), Recall@10, MRR of the first gold session, all gold in top 5 and top 10; overall and per type.
Ties are scored as the expectation over a random order of the tied sessions. Q3: on the 72 knowledge-update
questions (two gold sessions each), the probability that the newer gold session ranks above the older (ties at
random: 1/2).

## Tuning
30 splits, seeds 0-29 (`random.Random(seed)` shuffles each type's questions; dev = round-half-up 30% per type: 141
dev, 329 test). Every arm chooses its setting on dev by mean Recall@5 (ties: MRR, then grid order) and is scored on
test. Reported: median and IQR (linear interpolation) of the test means over the 30 splits.
Arms: exact, bm25, dense; each family + exp, + pow1, + powM, + any; best-rel (the dev-best family of the split,
relevance alone) and best-rel + exp / pow1 / powM; best-q1 (all Q1 configurations); recency alone (references);
ppr-fan, ppr-nofan, ppr-any (seeded from best-q1); bm25-ppr (fan, nofan, both); rm3, hop, query-time (both).

## Tests
A question's value in an arm is its mean Recall@5 over the splits where it was a test question; a comparison uses
the per-question differences (470), two-sided paired sign-flip randomization test, 10,000 flips, `default_rng(0)`,
p = (b + 1)/10,001.

Primary family (Holm over these 10, alpha 0.05):
1. bm25 vs exact
2. dense vs bm25
3. best-rel+exp vs best-rel
4. best-rel+pow1 vs best-rel+exp
5. best-rel+powM vs best-rel+exp
6. ppr-fan vs best-q1 (its seed scorer)
7. ppr-nofan vs best-q1
8. rm3 vs bm25
9. hop vs bm25
10. bm25-ppr vs query-time (the dev-best of rm3 and hop): link-following in advance against at query time, both
    from BM25

Per-type family (Holm over these 5): best-rel+exp vs best-rel on knowledge-update, on temporal-reasoning, on
single-session-assistant; ppr-fan vs best-q1 on multi-session; bm25 vs exact on paraphrased questions.
"Paraphrased" = fewer than half of the question's words (after the stop list) appear as whole words in its gold
sessions. Mean differences for every type are reported for each pair, descriptively.
The control (simulated-user pool) repeats both families with the same splits, seeds and grids; Holm is applied
within each family of each run. The comparison of interest across runs (does a gain survive?) is read from the two
runs' estimates, not from a further test.


## How the haystacks were built (what recency and links can exploit)
From the LongMemEval paper (Wu et al., arXiv 2410.10813, sec. 3.2 "History Compilation" and app. A.2) and the
released data, checked here:
- Sources. Each haystack mixes the evidence sessions with filler: simulated user-assistant sessions about the same
  user's other (non-conflicting) attributes, and public user-AI chats from ShareGPT and UltraChat; the paper fixes
  the filler at 25% ShareGPT, 25% UltraChat, 50% simulated. In the cleaned S file the ids say the source: per question
  on average 4.0% `answer_*` (every evidence session, and no other), 45.4% simulated (hex ids), 25.6% `sharegpt_*`,
  25.0% `ultrachat_*` (22,419 candidate sessions over the 470 questions).
- Positions. Evidence sessions are inserted at random positions; when evidence must follow an order (a knowledge
  update: old fact before new) their order is swapped after shuffling. Measured: the mean position of gold sessions
  in the haystack is 0.52 of its length; by date, gold sessions sit at mean date-rank 0.51-0.59 (0 oldest, 1 newest)
  in every type (knowledge-update 0.51, temporal-reasoning 0.56, single-session-assistant 0.56).
- Dates. All timestamps are assigned by the construction, "following their order of the history": evidence sessions
  with predefined dates anchor the filler around them, otherwise dates are random within May 2023; temporal-reasoning
  questions and their evidence got hand-set timestamps. (The README says S haystacks are sorted by timestamp; in the
  cleaned file 271 of 470 are, so the script reads dates and never positions.)
Consequence: an evidence session is not, in general, more recent than filler, so recency has no real signal for
Recall@k except what the construction encodes: the newer of two knowledge-update sessions is later (Q3), and
temporal-reasoning questions whose dates were set by hand. A gain from recency elsewhere would be an artifact of
date assignment, to be explained, not a finding about memory.

Entity links and source. Simulated sessions are about the same simulated user, so they share names and places with
each other and with the evidence; public chats do not. Measured with the kept entities: a session has on average
2.43 entity neighbours in its haystack if it is evidence (0.96 of them evidence, 1.10 simulated, 0.37 public), 1.60
if simulated filler, 0.63 if ShareGPT, 0.46 if UltraChat. So the entity graph can raise evidence partly by source
alone. Control (added before the full run): the whole experiment (every arm, grid, split and test) is run a second
time with each haystack cut to its simulated-user sessions (evidence plus simulated filler; BM25 statistics, idf
and graphs over that pool). The source labels define the pool only; no scorer reads them. A link-following gain that
holds in the full haystack but not in the control is attributed to source separation. The script also reports
the share of sources and the entity degree by source.

## Hypotheses (stated before running; revised before the full run after reading the construction)
- H1. Power differs from exponential only in combination: with one access per session, recency alone gives the same
  order under exp and pow1 (proved on the page; asserted per question), under rank fusion every exp and pow1 setting
  gives identical rankings, and under min-max d is inert (asserted). These are checks, not findings. Prediction:
  test 4 small (|mean difference| < 0.01 Recall@5) and not significant; test 5 (re-mentions as accesses, which adds
  frequency) may differ, direction not predicted. Since re-mentions are counted through entities, powM may carry the
  same source signal as the entity graph (simulated sessions get more accesses); the control shows how much.
- H2. Recency (test 3 and the per-type tests): no gain on single-session-user, -assistant, -preference and
  multi-session questions (dates carry no evidence signal there); any gain there is reported as a construction
  artifact. On knowledge-update, recency raises the newer gold session above the older (Q3) but need not raise
  Recall@5 (it can push the older one down); on temporal-reasoning a small gain is possible where hand-set dates make
  evidence recent. The per-type tests stay two-sided; no direction is predicted for Recall@5. Dev selection is
  expected to choose w = 0 or small w in most splits.
- H3. Spreading activation helps multi-session questions most: the per-type gain of ppr-fan over best-q1 is largest
  on multi-session, and the multi-session test is positive, in the full haystack. Expected weaker in the control; if
  it vanishes there, the gain is source separation.
- H4. Exact match trails BM25 (test 1 positive), more on paraphrased questions (the paraphrased test positive and its
  mean difference larger than on the other questions).
- No direction predicted for tests 2, 8, 9, 10.
- Q3: relevance scorers put the newer of the two knowledge-update sessions first about half the time or less;
  recency arms raise it; recency alone puts it first in every question except where both are dated after the
  question time (age 0 for both: a tie, counted 1/2).
A hypothesis is supported only by a Holm-adjusted p < 0.05 in the predicted direction; all results, nulls included,
are reported, for the full haystack and the control.

## Not run now
Q4 (a small model with search and read tools) waits for a separate go; its design is proposed in EXP-MEMO.md.
