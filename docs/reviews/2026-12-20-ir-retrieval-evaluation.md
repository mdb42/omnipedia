# Information Retrieval, part 5: Retrieval Evaluation under the revised guide (2026-12-20)

The fifth part of the Information Retrieval collection, the part's page and its ten articles, revised after part 4
([2026-12-20-ir-vector-space-model.md](2026-12-20-ir-vector-space-model.md)). Merged part by part, as the owner approved.

## Method

As in parts 3 and 4, every writer and reviewer was a Claude Opus 5.5 subagent, one writer and one reviewer per page,
with a fix round by the same writer. The brief added part 4's lessons: script paths in the brief, `/library/` in
script docstrings, and no edits to shared scripts by writers.

- **Pages' own scripts.** Each writer added asserts to its page's own scripts in the fix round. Most of these write
  tracked JSON under `tools/experiments/cranfield/data/`; writers ran copies outside the repository and checked that
  the JSON came out byte-identical, so no stored result changed. `pooling.py`, `significance.py`,
  `collection_stats.py`, `interleaving_sim.py`, `online_examples.py` and `user_models.py` now assert every number
  their pages take from them; most had none before.
- **Two shared scripts.** `tools/experiments/eval_measures/worked_examples.py` and `cranfield_measures.py` serve most
  pages. Writers listed the asserts they needed; one agent added them all at the end and retired the textbook-exercise
  checks no page uses any more (Exercises 8.1, 8.8, 8.9 and 8.10). `cranfield_measures.py` now runs every check before it writes its JSON, and a mismatch writes nothing. Writing the checks found one wrong number (below) and one loose one: AP's standard deviation, "about 0.23" for either system, is 0.24 with the stemmer.
- **Sources first.** Writers read the original papers where they were open (the 1966 Cranfield report from NIST's
  transcription, Järvelin and Kekäläinen 2000 and 2002, Chapelle et al. 2009 and 2012, Robertson 2008, Moffat and
  Zobel 2008, Moffat et al. 2017 and 2022, Smucker, Allan and Carterette 2007 and 2009, Urbano et al. 2019, Sakai
  2009, 2014 and 2016, Zobel 1998, Buckley and Voorhees 2004, Joachims 2002 and 2005, Radlinski et al. 2008, Kohavi
  et al. 2009) and the trec_eval source at versions 9.0.8 and 10.0. Works read only in abstract or through another
  work say so in References.

The part page was written alongside the articles, synced to their final text, and reviewed last.

Memos, reviews and diffs are kept in `vault-claude/ir-retrieval-evaluation-2026-12-20/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Retrieval Evaluation | 1,087 | 2,953 |
| Test Collections and the Cranfield Paradigm | 4,777 | 7,783 |
| Precision, Recall, and the F Measure | 5,838 | 8,730 |
| Evaluating Ranked Results | 5,531 | 6,981 |
| Mean Average Precision | 4,581 | 6,167 |
| Discounted Cumulative Gain and nDCG | 4,759 | 6,673 |
| User Models Behind Retrieval Metrics: RBP and ERR | 6,013 | 9,396 |
| Relevance Judgments, Pooling, and Agreement | 7,276 | 10,167 |
| Comparing Systems with Significance Tests | 6,909 | 9,433 |
| Online Evaluation | 6,187 | 8,869 |
| Implementing Evaluation Measures | 4,518 | 6,594 |
| Total | 57,476 | 83,746 |

Every results paragraph is within 130 words. Coursework wording is gone from the pages ("the course text", "this
unit", "the statistics course") and from script comments and docstrings ("/wiki/", "the unit's worked ranking").

## What the reviews found

Strength and scope were again the largest class of error, and most of it sat in sentences about the literature:

- Chapelle et al. (2012) measured **balanced** interleaving against Clicks@1 on Yahoo!; the live page credited
  interleaving in general with "one to two orders of magnitude fewer queries", and one of six pairs went the other way.
- Radlinski, Kurup and Joachims (2008) call the cause of their Christmas–February difference a conjecture and the
  effect "can be of similar magnitude"; the draft stated both as fact.
- Sakai (2009) finds condensed-list measures overestimate systems when one team's runs are left out of the pool; the
  few-team and shallow-pool results are about discriminative power.
- Smucker, Allan and Carterette (2007, 2009) measured agreement between tests; only Urbano et al. (2019) measured error
  rates.
- Van Rijsbergen's E measure is argued for, not derived: his model "does not lead to a unique measure".
- Zobel (1998) found pools "reasonably reliable, particularly for queries with smaller numbers of answers", and asked
  that evaluations "consider" unjudged documents.
- The C/W/L framework does not describe ERR's score; its authors said so in 2022 (0.808 against ERR's 0.922 on the
  page's example).

The reviews also corrected the old pages against their sources:

- Järvelin and Kekäläinen's argument that the logarithm's base cannot change which ranking wins is false for their own
  2002 discount, which leaves rank 1 undivided; nDCG now gives their argument as theirs, with a counterexample.
- The Cranfield report's counts 1,961, 711 and 517 are judgments (question–document pairs), not documents.
- BEIR has 18 datasets with MS MARCO among them, not "18 other datasets".
- trec_eval's interpolation rounds differently in 9.0.8 and 10.0, 10.0 stops on topics missing from a run unless `-c`
  is given, and 9.0.8 reads scores in single precision; the page had described one version.
- Writing `pooling.py`'s asserts found BM25's depth-10 pooled MAP printed as 0.439; it is 0.4385, now 0.438 on both
  pages that state it.
- Mean Average Precision now cites the TREC 2004 Robust track overview, which it read, in place of the SIGIR Forum
  article it had not; the old bibliography id is an alias of the new one, so its URL keeps working.
- Worked problems adapted from the textbook's exercises (Precision and Recall, Mean Average Precision, Relevance
  Judgments, Evaluating Ranked Results) now use new numbers, credited, and the scripts assert them.

## Left for later

- A History of Information Retrieval says six students screened 279 questions (citing Cleverdon 1991); the 1966
  report says five students screened 361 questions, of which 279 survived. Reconcile when Foundations is next revised.
- Dynamic Pruning with MaxScore and WAND, the history page's repetition of Spärck Jones, and three part-2 pages with
  unasserted numbers, as listed in the part-4 record.
- The two part pages from parts 2 and 3 place their sources differently; still for the owner, if it matters.
