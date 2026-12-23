# Memory for Language-Model Agents: a new article with a registered experiment (2026-12-23)

The planned article of the unit Knowledge Stores and Memory for Language Models, written at the owner's request
(2026-12-23). The owner had kept it for their own agent-memory design work. They decided not to pursue that formally
and asked for the page to be orchestrated now, after "a wide and deep search for ideas", because the field moves fast.
Starting source, named by the owner: Anthropic's "The components of agent memory" (Martin, 6 November 2026).

## Method

1. **Research.** Four agents searched in parallel under one brief, each in one area: architectures and write policies;
   scoring, updating and forgetting, with cognitive-science roots; evaluation and datasets; products, practice and
   risks. They read primary sources at stated versions, gave every number with its location, grader and runs, and
   marked what they read only as an abstract or a snippet. During the search the owner added topics from their own
   conversations: spreading activation, power-law forgetting, reconsolidation, metamemory and provenance. The
   memos total about 29,000 words over about 130 works. The site's ten part 17 notes and the Anthropic post counted
   as already covered.
2. **Plan.** An outline, four planned proofs and an experiment design, shown to the owner before any writing. After
   the owner shared a public thread on grep against embeddings, the design gained exact-match baselines,
   link-following at query time (RM3, a second hop) and an arm in which a small model searches its own memory (Q4).
3. **Writing and the experiment in parallel.** A writer drafted the page from the memos, checking each claim against
   its primary source, and left the experiment's numbers as marked gaps. An experiment agent built the script.
4. **Registration before running.** The design, grids, measures, tests and hypotheses were written into a
   registration file before any full run and frozen with its SHA-256 (`4710fdbc...`, 10:55 UTC). The Q4
   registration was frozen the same way (`68abccb0...`, 11:11 UTC). Both are committed unchanged in
   `tools/experiments/knowledge-stores/prereg/`. The first version was revised once before the full run, after the
   reviewer found that LongMemEval places evidence at random and assigns every date. Its hypotheses about recency
   were rewritten, and a control was added: the whole experiment again with each history cut to the simulated
   user's sessions, because entity links can separate evidence from public-chat filler by source alone.
5. **Reviews.** One reviewer read the page three times:
   - after the draft: about 75 claims checked against sources downloaded at the cited versions;
   - after the results: every number recomputed from the results file;
   - after Q4: every Q4 number and both episodes checked against the full cached transcripts.
   The writer checked each must-fix against the source or data before applying it, and disagreed with none.
6. **Final runs.** The main session reran the whole experiment and the cached Q4 from the worktree. Both results files
   were identical to the stored ones apart from timings, and the script's page check passed (321 values for Q1 to Q3,
   135 for Q4).

## What the reviews found

- **Review 1 (16 must-fix, 28 should-fix).**
  - A study's "strict" admission filter compares outputs with the ground truth; it is not a human judge.
  - A segmentation result was credited to segmentation alone, but it included compression denoising.
  - Conditions were dropped, such as sleep-time compute's "up to 2.5 times" under a stated cost weighting.
  - The Anthropic post's run counts were called missing; its Figure 5 gives them.
  - A proposition was false with only two distinct ages.
  - A claim made rank fusion immune to an added memory, which a counterexample disproves.
  - The experiment frame missed how LongMemEval assigns dates.
- **Review 2 (4 must-fix, 11 should-fix).**
  - The running example's explanation was wrong: the encoder already ranked the older fact first, and re-mentions
    only widened the lead.
  - The tuned setting's low newer-first share was credited to re-mentions, but it comes from the encoder.
  - The opening's recency claim lacked its one-access condition.
  - A paper discussed four defenses but tested one.
- **Review 3.** No must-fix. Three wording changes were applied by the main session: verdicts in the registered
  rule's terms; the episode rule marked as set after the run; Q4's conditions (means over 470 questions, one run)
  stated beside its result.

## The experiment's results, by the registered rule

- **H4 (supported).** Exact keyword matching trailed BM25 (recall at 5: 0.846 against 0.925), most on paraphrased
  questions.
- **H3 (supported).** Personalized PageRank added about 0.01, most on multi-session questions, and the multi-session
  gain held in the control.
- **H1 and H2 (nulls that held).** Recency left recall unchanged, and power-law and exponential recency did not
  differ.
- **Q3.** With one access per session, recency put the newer of two conflicting facts first more often (with BM25,
  0.735 against 0.569). Counting re-mentions as uses did the reverse (0.493).
- **Q4.** The main session's guess (a gain on multi-session questions) was not supported. The 4B agent's searches
  reached more evidence than one BM25 search (filled to five: 0.947), but it named 2.35 sessions on average (recall at
  5: 0.767).

## Left for later (open causes, for the audit)

- **Experiments not run:** eviction budgets; Hebbian reinforcement across questions; removing an agent's own
  memory-use notes (metamemory); deletion residue with and without provenance.
- **Causes the experiment did not separate:**
  - an entity rule that skips title-case list headings, since the graph is partly a heading graph;
  - why the walk without division by degree did as well as the fan walk;
  - the mechanism of the re-mention reversal;
  - recency alone scoring above chance, read as a trace of how the benchmark assigns dates.
- **Q4's untested alternatives:** a prompt asking for exactly five sessions, and a larger model.
- **Sources to check:** venues taken from arXiv comments, and Letta's blog posts, which returned 403 and are not cited.
